"""Nạp dữ liệu TMDB đã xuất (scripts/export_tmdb.py) vào CSDL — không cần khoá TMDB.

    uv run python -m scripts.migrate_tmdb                               # đọc ../data/tmdb/movies_tmdb.csv
    uv run python -m scripts.migrate_tmdb --file ../data/tmdb/movies_tmdb.csv --overwrite
    uv run python -m scripts.migrate_tmdb --dry-run                     # chỉ đếm, không ghi

Chạy SAU `scripts.load_movielens` (phim phải có sẵn trong bảng movies). Khớp theo movieId; nếu tmdbId trong file
khác tmdbId trong CSDL thì bỏ qua dòng đó. Mặc định chỉ điền trường đang trống; `--overwrite` ghi đè.
Chạy lại nhiều lần cho cùng kết quả. Dùng được cho cả SQLite và PostgreSQL.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import select, update

from app.db import SessionLocal, init_db
from app.models import Movie

COLUMNS = ["overview", "poster_path", "backdrop_path", "title_backdrop_path", "trailer_key", "runtime",
           "directors", "cast"]
DEFAULT_FILE = Path(__file__).resolve().parents[2] / "data" / "tmdb" / "movies_tmdb.csv"
CHUNK = 5_000


def empty(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path, default=DEFAULT_FILE)
    ap.add_argument("--overwrite", action="store_true", help="ghi đè cả trường đã có giá trị")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not a.file.exists():
        raise SystemExit(f"Không thấy {a.file} — chạy scripts.export_tmdb trên máy có dữ liệu rồi chép file sang")

    # overview = "" là dấu "đã gọi TMDB, không có dữ liệu" → phải giữ chuỗi rỗng, không đọc thành NaN
    df = pd.read_csv(a.file, dtype={"overview": str, "poster_path": str, "backdrop_path": str, "title_backdrop_path": str, "trailer_key": str,
                                    "directors": str, "cast": str}, keep_default_na=False, na_values={"runtime": [""], "tmdbId": [""]})
    if "title_backdrop_path" not in df:  # file xuất trước khi có cột này
        df["title_backdrop_path"] = ""
    for c in ("poster_path", "backdrop_path", "title_backdrop_path", "trailer_key", "directors", "cast"):
        df[c] = df[c].replace("", None)
    df["runtime"] = df["runtime"].astype("Int64")
    df["tmdbId"] = df["tmdbId"].astype("Int64")
    init_db()

    with SessionLocal() as db:
        cur = {r.id: r for r in db.execute(select(Movie.id, Movie.tmdb_id, *[getattr(Movie, c) for c in COLUMNS]))}

    rows, missing, mismatch, unchanged = [], 0, 0, 0
    for rec in df.to_dict("records"):
        old = cur.get(int(rec["movieId"]))
        if old is None:
            missing += 1
            continue
        if not empty(rec["tmdbId"]) and old.tmdb_id is not None and int(rec["tmdbId"]) != old.tmdb_id:
            mismatch += 1
            continue
        upd = {}
        for c in COLUMNS:
            v = rec[c]
            if empty(v):
                continue
            v = int(v) if c == "runtime" else v
            o = getattr(old, c)
            # overview "" chỉ là dấu đã thử: không đè lên mô tả thật
            if c == "overview" and v == "" and o:
                continue
            if (a.overwrite or o is None or o == "") and o != v:
                upd[c] = v
        if upd:
            rows.append({"id": old.id} | upd)
        else:
            unchanged += 1

    print(f"{len(df):,} dòng trong file · cập nhật {len(rows):,} · không đổi {unchanged:,} · "
          f"không có trong CSDL {missing:,} · lệch tmdbId {mismatch:,}")
    if a.dry_run or not rows:
        return
    with SessionLocal() as db:
        for i in range(0, len(rows), CHUNK):
            db.execute(update(Movie), rows[i: i + CHUNK])
        db.commit()
    print("xong")


if __name__ == "__main__":
    main()
