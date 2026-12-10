"""Dữ liệu demo cho phần cá nhân hoá và vòng học liên tục.

Tạo các tài khoản @demo.cinerec.vn (mật khẩu chung, mặc định demo1234):

- Người dùng theo nhóm sở thích (5 nhóm × --per-persona người): mỗi người có 15–30 phim chấm 4–5 sao trong
  nhóm thể loại của mình, vài phim chấm thấp ngoài nhóm và vài phim "xem sau". Thời điểm rải trong 3 ngày gần
  nhất và sau lúc phiên bản đang live được triển khai, nên trang Lab đếm chúng là "tương tác mới chờ học".
- trinhdien@demo.cinerec.vn: tài khoản trống, chưa onboarding, để trình diễn từ đầu.
- ganxong@demo.cinerec.vn: đã chọn thể loại Animation, Comedy và chấm (ngưỡng cold-start − 1) phim hoạt hình,
  tức còn đúng 1 phim nữa là được cá nhân hoá. Ngưỡng đọc từ CINEREC_COLD_START_THRESHOLD.

Chạy lại script thì dữ liệu demo cũ bị xoá rồi tạo lại (tất định theo --seed). Dữ liệu ngoài @demo.cinerec.vn
không bị động tới.

    uv run python -m scripts.seed_demo                        # tạo / tạo lại
    uv run python -m scripts.seed_demo --reset                # chỉ xoá dữ liệu demo
    uv run python -m scripts.seed_demo --simulate-new-movies  # khán giả demo xem các phim quản trị vừa thêm

Sau khi chạy, khởi động lại backend để dịch vụ gợi ý nạp lại thống kê phim.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from sqlalchemy import delete, select

from app.auth import hash_password, next_user_id
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.models import (Event, ModelVersion, Movie, NotInterested, Rating, Tag, User, UserGenre, Watched,
                        WatchlistItem)
from app.stats import recompute_movie_stats

DOMAIN = "@demo.cinerec.vn"
BACKEND_DIR = Path(__file__).resolve().parents[1]

# (mã, tên hiển thị, phim phải có ít nhất một thể loại này, thể loại chọn lúc onboarding)
PERSONAS = [
    ("hoathinh", "Mê hoạt hình", {"Animation"}, ["Animation", "Children", "Comedy"]),
    ("kinhdi", "Fan kinh dị", {"Horror"}, ["Horror", "Thriller"]),
    ("vientuong", "Mê viễn tưởng", {"Sci-Fi"}, ["Sci-Fi", "Action"]),
    ("langman", "Mê lãng mạn", {"Romance"}, ["Romance", "Drama"]),
    ("hinhsu", "Mê hình sự", {"Crime"}, ["Crime", "Thriller"]),
]
POOL_SIZE = 150  # số phim phổ biến nhất của mỗi nhóm được đưa vào lựa chọn


def vocab_ids(db) -> set[int] | None:
    """movieId trong từ điển của mô hình đang live (chỉ những phim này đi vào chuỗi của mô hình tuần tự)."""
    live = db.scalar(select(ModelVersion).where(ModelVersion.status == "live"))
    art = (live.config or {}).get("artifact_dir") if live else None
    if not art:
        return None
    p = Path(art) if Path(art).is_absolute() else BACKEND_DIR / art
    return {int(x) for x in np.load(p / "item_ids.npy")} if (p / "item_ids.npy").exists() else None


def demo_user_ids(db) -> list[int]:
    return list(db.scalars(select(User.id).where(User.email.like(f"%{DOMAIN}"))))


def reset(db) -> int:
    ids = demo_user_ids(db)
    if ids:
        for model in (Rating, Tag, Event, WatchlistItem, NotInterested, Watched, UserGenre):
            db.execute(delete(model).where(model.user_id.in_(ids)))
        db.execute(delete(User).where(User.id.in_(ids)))
        db.commit()
    return len(ids)


def window(db, now: int) -> tuple[int, int]:
    """Khoảng thời gian rải tương tác: 3 ngày gần nhất, nhưng sau lúc bản live được triển khai."""
    live = db.scalar(select(ModelVersion).where(ModelVersion.status == "live"))
    start = now - 3 * 86400
    if live and (live.deployed_at or live.created_at):
        start = max(start, (live.deployed_at or live.created_at) + 60)
    return start, now - 600


def add_user(db, email: str, name: str, pw_hash: str, genres: list[str], onboarded: bool) -> User:
    u = User(id=next_user_id(db), email=email, password_hash=pw_hash, display_name=name,
             is_admin=False, onboarded=onboarded, created_at=int(time.time()))
    db.add(u)
    db.flush()
    for g in genres:
        db.add(UserGenre(user_id=u.id, genre=g))
    return u


def rate(db, uid: int, mid: int, r: float, ts: int) -> None:
    # giống POST /ratings: chấm sao ngầm định là đã xem
    db.add(Rating(user_id=uid, movie_id=mid, rating=r, timestamp=ts, source="app"))
    db.add(Watched(user_id=uid, movie_id=mid, timestamp=ts))


def seed(db, per_persona: int, password: str, rng: np.random.Generator) -> dict:
    vocab = vocab_ids(db)
    rows = db.execute(select(Movie.id, Movie.genres, Movie.rating_count)
                      .where(Movie.source == "movielens", Movie.rating_count >= 50)
                      .order_by(Movie.rating_count.desc(), Movie.id)).all()
    rows = [r for r in rows if vocab is None or r.id in vocab]
    genres_of = {r.id: set((r.genres or "").split("|")) for r in rows}
    count_of = {r.id: r.rating_count for r in rows}

    def pool(required: set[str]) -> np.ndarray:
        return np.array([r.id for r in rows if genres_of[r.id] & required][:POOL_SIZE])

    now = int(time.time())
    t0, t1 = window(db, now)
    pw_hash = hash_password(password)
    stats = {"users": 0, "ratings": 0, "watchlist": 0}

    for code, label, required, onboard in PERSONAS:
        inside = pool(required)
        outside = np.array([r.id for r in rows[:600] if not genres_of[r.id] & required])
        p = np.sqrt([count_of[m] for m in inside])
        p = p / p.sum()
        for k in range(1, per_persona + 1):
            u = add_user(db, f"{code}{k:02d}{DOMAIN}", f"{label} {k:02d}", pw_hash, onboard, True)
            n_pos, n_neg, n_wl = int(rng.integers(15, 31)), int(rng.integers(2, 6)), int(rng.integers(2, 5))
            liked = rng.choice(inside, size=n_pos + n_wl, replace=False, p=p)
            disliked = rng.choice(outside, size=n_neg, replace=False)
            # thứ tự xen kẽ phim thích / phim không thích như một lịch sử thật, thời điểm tăng dần
            acts = [("pos", int(m)) for m in liked[:n_pos]] + [("neg", int(m)) for m in disliked]
            acts = [acts[i] for i in rng.permutation(len(acts))] + [("wl", int(m)) for m in liked[n_pos:]]
            ts = np.sort(rng.integers(t0, t1, size=len(acts)))
            for (kind, mid), t in zip(acts, ts.tolist()):
                if kind == "pos":
                    rate(db, u.id, mid, float(rng.choice([4.0, 4.5, 5.0], p=[0.35, 0.3, 0.35])), t)
                    stats["ratings"] += 1
                elif kind == "neg":
                    rate(db, u.id, mid, float(rng.choice([1.5, 2.0, 2.5, 3.0])), t)
                    stats["ratings"] += 1
                else:
                    db.add(WatchlistItem(user_id=u.id, movie_id=mid, timestamp=t))
                    db.add(Event(event_id=f"demo-{u.id}-{mid}-wl", user_id=u.id, type="watchlist_add", timestamp=t,
                                 movie_id=mid, payload={"seed": "demo"}))
                    stats["watchlist"] += 1
            stats["users"] += 1

    # tài khoản trình diễn
    add_user(db, f"trinhdien{DOMAIN}", "Trình Diễn", pw_hash, [], False)
    u = add_user(db, f"ganxong{DOMAIN}", "Gần Xong", pw_hash, ["Animation", "Comedy"], True)
    anim = pool({"Animation"})[: max(0, get_settings().cold_start_threshold - 1)]
    for i, mid in enumerate(anim.tolist()):
        rate(db, u.id, mid, 5.0 if i % 2 == 0 else 4.5, now - 3600 + i * 60)
    db.commit()
    stats["users"] += 2
    stats["ganxong_rated"] = [db.get(Movie, int(m)).title for m in anim]
    return stats


def simulate_new_movies(db, rng: np.random.Generator) -> list[dict]:
    """Khán giả demo có thể loại onboarding trùng với phim mới sẽ xem và chấm cao các phim quản trị vừa thêm."""
    ids = demo_user_ids(db)
    out = []
    now = int(time.time())
    for m in db.scalars(select(Movie).where(Movie.source == "app")):
        genres = set(m.genre_list)
        fans = [uid for uid in ids if genres & set(db.scalars(select(UserGenre.genre).where(UserGenre.user_id == uid)))]
        fans = [uid for uid in fans if not db.scalar(select(User.email).where(User.id == uid)).startswith(("trinhdien", "ganxong"))]
        chosen = [uid for uid in fans if rng.random() < 0.6]
        n = 0
        for uid in chosen:
            if db.get(Rating, (uid, m.id)) is None:
                if db.get(Watched, (uid, m.id)) is not None:
                    db.execute(delete(Watched).where(Watched.user_id == uid, Watched.movie_id == m.id))
                rate(db, uid, m.id, float(rng.choice([4.0, 4.5, 5.0])), now - int(rng.integers(60, 1800)))
                n += 1
        out.append({"movie": m.title, "id": m.id, "fans": len(fans), "new_ratings": n})
    db.commit()
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="chỉ xoá dữ liệu demo")
    ap.add_argument("--simulate-new-movies", action="store_true", help="khán giả demo chấm các phim quản trị đã thêm")
    ap.add_argument("--per-persona", type=int, default=8)
    ap.add_argument("--password", default="demo1234")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    init_db()
    with SessionLocal() as db:
        if a.simulate_new_movies:
            res = simulate_new_movies(db, rng)
            for r in res:
                print(f"{r['movie']} (id {r['id']}): {r['new_ratings']}/{r['fans']} khán giả cùng gu đã chấm cao")
            if not res:
                print("Chưa có phim nào do quản trị thêm (source = app).")
        else:
            print(f"Đã xoá {reset(db)} tài khoản demo cũ")
            if not a.reset:
                s = seed(db, a.per_persona, a.password, rng)
                print(f"Tạo {s['users']} tài khoản demo, {s['ratings']} lượt chấm, {s['watchlist']} phim xem sau")
                print("ganxong đã chấm: " + "; ".join(s["ganxong_rated"]))
        info = recompute_movie_stats(db)
        print(f"Đã tính lại thống kê phim (Thịnh hành tính từ {time.strftime('%d/%m/%Y', time.gmtime(info['trending_since']))})")
    print("Khởi động lại backend để dịch vụ gợi ý nạp lại thống kê.")


if __name__ == "__main__":
    main()
