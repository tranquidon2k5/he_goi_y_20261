"""Xuất dữ liệu đã làm giàu từ TMDB (mô tả, poster, trailer, ...) ra CSV để máy khác nạp lại không cần khoá TMDB.

    uv run python -m scripts.export_tmdb                      # → ../data/tmdb/movies_tmdb.csv + meta.json
    uv run python -m scripts.export_tmdb --out ../data/tmdb

Nạp lại: `scripts/migrate_tmdb.py`. Ảnh không được tải về: chỉ xuất đường dẫn (`poster_path`, `backdrop_path`),
web ghép thành URL `https://image.tmdb.org/t/p/w342<poster_path>` (app/schemas.py).

Xuất mọi phim đã gọi TMDB (overview khác NULL), kể cả phim TMDB không có dữ liệu (overview = ""):
`enrich_tmdb` dùng dấu này để không gọi lại, nên máy nạp vào cũng không gọi lại.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import select

from app.db import engine
from app.models import Movie

COLUMNS = ["overview", "poster_path", "backdrop_path", "title_backdrop_path", "trailer_key", "runtime",
           "directors", "cast"]
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "data" / "tmdb"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    stmt = (select(Movie.id.label("movieId"), Movie.tmdb_id.label("tmdbId"), Movie.title, Movie.year,
                   *[getattr(Movie, c) for c in COLUMNS])
            .where(Movie.overview.is_not(None)).order_by(Movie.id))
    df = pd.read_sql(stmt, engine)
    for c in ("tmdbId", "year", "runtime"):
        df[c] = df[c].astype("Int64")
    path = a.out / "movies_tmdb.csv"
    df.to_csv(path, index=False, encoding="utf-8")

    filled = {c: int((df[c].notna() & (df[c].astype(str) != "")).sum()) for c in COLUMNS}
    meta = {"exported_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rows": len(df),
            "tried_but_empty": int((df["overview"] == "").sum()), "filled": filled,
            "source": "TMDB API (scripts/enrich_tmdb.py) — ghi nguồn TMDB theo điều khoản của TMDB"}
    (a.out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(df):,} phim → {path} ({path.stat().st_size / 1e6:.1f} MB)")
    print(json.dumps(filled, ensure_ascii=False))


if __name__ == "__main__":
    main()
