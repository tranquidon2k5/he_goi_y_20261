"""Lấy ảnh ngang có in tên phim từ TMDB (/movie/{id}/images) vào cột title_backdrop_path.

    uv run python -m scripts.enrich_tmdb_images                  # mọi phim đã có ảnh TMDB, chưa thử
    uv run python -m scripts.enrich_tmdb_images --limit 500      # 500 phim phổ biến nhất chưa thử

Backdrop gắn ngôn ngữ trên TMDB thường in sẵn tên phim; backdrop không gắn ngôn ngữ là ảnh trơn
(đã có ở cột backdrop_path). Ưu tiên tiếng Việt, rồi tiếng Anh; trong cùng ngôn ngữ chọn ảnh 16:9
được bình chọn cao nhất. Không có ảnh nào thì ghi "" để lần sau không gọi lại.
"""

from __future__ import annotations

import argparse
import asyncio
import sys

import httpx
from sqlalchemy import select, update

from app.db import SessionLocal, init_db
from app.models import Movie
from scripts.enrich_tmdb import API, client_args

LANGS = ("vi", "en")
CHUNK = 500


def pick_title_backdrop(backdrops: list[dict]) -> str:
    """Đường dẫn ảnh ngang có chữ tốt nhất, "" nếu không có."""
    for lang in LANGS:
        cands = [b for b in backdrops if b.get("iso_639_1") == lang and abs((b.get("aspect_ratio") or 0) - 16 / 9) < 0.05]
        if cands:
            best = max(cands, key=lambda b: (b.get("vote_average") or 0, b.get("vote_count") or 0, b.get("width") or 0))
            return best["file_path"]
    return ""


async def fetch(client: httpx.AsyncClient, tmdb_id: int, tries: int = 5) -> str | None:
    """None = lỗi tạm thời, để lần sau chạy lại."""
    for i in range(tries):
        try:
            r = await client.get(f"{API}/movie/{tmdb_id}/images", params={"include_image_language": ",".join(LANGS)})
        except httpx.TransportError:
            await asyncio.sleep(2 * (i + 1))
            continue
        if r.status_code == 404:
            return ""
        if r.status_code == 429 or r.status_code >= 500:
            await asyncio.sleep(2 * (i + 1))
            continue
        r.raise_for_status()
        return pick_title_backdrop(r.json().get("backdrops", []))
    return None


def save(results: dict[int, str]) -> None:
    if not results:
        return
    with SessionLocal() as db:
        db.execute(update(Movie), [{"id": k, "title_backdrop_path": v} for k, v in results.items()])
        db.commit()


async def run(limit: int | None, concurrency: int) -> None:
    try:
        headers, params = client_args()
    except RuntimeError as e:
        raise SystemExit(str(e)) from e
    init_db()

    with SessionLocal() as db:
        stmt = (select(Movie.id, Movie.tmdb_id)
                .where(Movie.tmdb_id.is_not(None), Movie.title_backdrop_path.is_(None),
                       Movie.poster_path.is_not(None) | Movie.backdrop_path.is_not(None))  # phim đã làm giàu
                .order_by(Movie.rating_count.desc()))
        todo = list(db.execute(stmt.limit(limit) if limit else stmt))
    print(f"{len(todo):,} phim cần lấy ảnh ngang có chữ", flush=True)

    sem = asyncio.Semaphore(concurrency)
    found = failed = done = 0
    pending: dict[int, str] = {}

    async with httpx.AsyncClient(headers=headers, params=params, timeout=20) as client:
        async def one(mid: int, tid: int) -> None:
            nonlocal found, failed, done
            async with sem:
                try:
                    path = await fetch(client, tid)
                except httpx.HTTPError as e:
                    print(f"  lỗi movieId={mid}: {e}", flush=True)
                    path = None
            done += 1
            if path is None:
                failed += 1
                return
            found += bool(path)
            pending[mid] = path

        for i in range(0, len(todo), CHUNK):  # ghi theo lô để dừng giữa chừng không mất kết quả
            await asyncio.gather(*(one(m, t) for m, t in todo[i: i + CHUNK]))
            save(pending)
            pending.clear()
            print(f"  {done:,}/{len(todo):,} · có ảnh {found:,} · lỗi {failed:,}", flush=True)

    print(f"xong: {found:,}/{done:,} phim có ảnh ngang in tên phim, {failed:,} lỗi (chạy lại để thử tiếp)")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--concurrency", type=int, default=8)
    a = ap.parse_args()
    asyncio.run(run(a.limit, a.concurrency))


if __name__ == "__main__":
    main()
