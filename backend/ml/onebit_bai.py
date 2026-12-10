"""Chọn phim tốt nhất trong K phim ứng viên khi mỗi người dùng chỉ trả lời một câu có/không.

Bài toán: hệ thống cần chọn phim có điểm trung bình cao nhất trong K phim mới để đẩy lên hàng "Phim mới nổi bật".
Mỗi lần hiển thị cho một người dùng, hệ thống chỉ nhận về 1 bit. So sánh:

    full            UGapE nhận cả điểm sao (mốc trên, cần người dùng chấm điểm)
    full_v          UGapE-V (cận Bernstein) nhận cả điểm sao
    like            UGapE trên bit "thích" = 1{điểm >= 4} (dữ liệu nhị phân thông thường, ngưỡng cố định)
    restart_like    RestartPhasedClip-1BitBAI chạy trên chính bit "thích" (dữ liệu vốn đã nhị phân)
    fixedclip       FixedClip-1BitBAI, ngưỡng ngẫu nhiên quanh anchor
    restart         RestartPhasedClip-1BitBAI
    reuse           ReusePhase-1BitBAI
    reuse_global    ReusePhase với anchor là trung bình toàn cục thay cho anchor dự đoán từ nội dung

Môi trường: mỗi phim là một arm, mỗi lần kéo arm lấy ngẫu nhiên một điểm của phim đó trong MovieLens (từ 2020).
Đúng/sai được tính theo điểm trung bình thật. Các thuật toán BAI lấy từ mã nguồn kèm theo bài báo
(thư mục truyền qua --algo-dir). Hằng số exploration của mỗi phương pháp được hiệu chỉnh trên tập instance riêng:
chọn giá trị nhỏ nhất đạt tỉ lệ epsilon-đúng >= 1 - delta, rồi đánh giá trên tập instance mới.

    python -m ml.onebit_bai --algo-dir <supplementary> --ratings ../data/raw/ml-32m/ratings.csv \
        --data ../data/processed/ml32m_2020 --out artifacts/experiments/onebit
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

K = 5
EPS = 0.1
DELTA = 0.05
SIGMA = 1.25           # phân vị 99% độ lệch chuẩn điểm theo phim
LIKE = 4.0
CAP = 60_000
MIN_RATINGS = 300
ONE = [0.003, 0.005, 0.01, 0.02, 0.05, 0.1]
GRID = {
    "full": [0.002, 0.005, 0.01, 0.02, 0.05, 0.1],
    "full_v": [0.005, 0.01, 0.02, 0.05, 0.1, 0.2],
    "like": [0.002, 0.005, 0.01, 0.02, 0.05, 0.1],
    "restart_like": ONE,
    "fixedclip": ONE,
    "restart": ONE,
    "reuse": ONE,
    "reuse_global": ONE,
}
LIKE_METHODS = ("like", "restart_like")

G: dict = {}           # trạng thái dùng chung cho worker (fork)


def load(args) -> None:
    items = pd.read_csv(Path(args.data) / "items.csv")
    r = pd.read_csv(args.ratings, usecols=["movieId", "rating", "timestamp"],
                    dtype={"movieId": "int32", "rating": "float32", "timestamp": "int64"})
    r = r[(r.timestamp >= pd.Timestamp(f"{args.since}-01-01").timestamp()) & r.movieId.isin(items.movieId)]
    stats = r.groupby("movieId").rating.agg(["count", "mean", "std"])
    idx = dict(zip(items.movieId, items.idx))

    # anchor từ nội dung: ridge từ 326 đặc trưng (thể loại, thập kỷ, tag) sang điểm trung bình, cross-fit 5 phần
    F = np.load(Path(args.data) / "features.npy")
    fit = stats[stats["count"] >= 20]
    X = np.c_[F[[idx[m] for m in fit.index]], np.ones(len(fit))]
    y = fit["mean"].to_numpy()
    w8 = np.sqrt(np.minimum(fit["count"].to_numpy(), 500))
    fold = np.random.default_rng(0).integers(0, 5, len(fit))
    pred = np.empty(len(fit))
    for f in range(5):
        tr = fold != f
        A = X[tr] * w8[tr, None]
        beta = np.linalg.solve(A.T @ A + 1.0 * np.eye(X.shape[1]), A.T @ (y[tr] * w8[tr]))
        pred[~tr] = X[~tr] @ beta
    content = pd.Series(pred, index=fit.index)
    glob = float(r.rating.mean())
    G["glob_like"] = float((r.rating >= LIKE).mean())

    pool = stats[stats["count"] >= MIN_RATINGS].index.to_numpy()
    G["ratings"] = {int(m): g.to_numpy(np.float32) for m, g in r[r.movieId.isin(pool)].groupby("movieId").rating}
    G["pool"] = pool
    G["mean"] = stats["mean"].to_dict()
    G["like"] = {m: float((a >= LIKE).mean()) for m, a in G["ratings"].items()}
    G["content"] = content.to_dict()
    G["glob"] = glob
    err_c = np.abs(content[pool] - stats["mean"][pool])
    err_g = np.abs(glob - stats["mean"][pool])
    G["setup"] = {
        "since": args.since, "n_pool": int(len(pool)), "min_ratings": MIN_RATINGS, "K": K, "eps": EPS, "delta": DELTA,
        "sigma": SIGMA, "like_threshold": LIKE, "cap": CAP, "global_mean": glob,
        "std_quantiles": {q: float(stats["std"][pool].quantile(q)) for q in (0.5, 0.9, 0.99)},
        "anchor_mae": {"content": float(err_c.mean()), "global": float(err_g.mean())},
        "anchor_within_sigma": {"content": float((err_c <= SIGMA).mean()), "global": float((err_g <= SIGMA).mean())},
    }


def instances(regime: str, n: int, seed: int) -> list[list[int]]:
    rng = np.random.default_rng(seed)
    pool = G["pool"]
    means = np.array([G["mean"][m] for m in pool])
    out = []
    while len(out) < n:
        if regime == "random":
            arms = rng.choice(pool, K, replace=False)
        else:  # close: 5 phim có điểm trung bình trong cửa sổ +-0,15 quanh một phim ngẫu nhiên
            c = means[rng.integers(len(pool))]
            cand = pool[np.abs(means - c) <= 0.15]
            if len(cand) < K:
                continue
            arms = rng.choice(cand, K, replace=False)
        out.append([int(a) for a in arms])
    return out


def make_env(arms: list[int], kind: str, anchor: str, seed: int):
    from bai_env import BAIEnvironment

    class RatingEnv(BAIEnvironment):
        def __init__(self):  # không gọi lớp cha: dữ liệu thật có thể vi phạm nhẹ |mu - c| <= sigma
            self.means = np.array([G["mean"][a] for a in arms], dtype=float)
            self.sigma = 0.5 if kind == "like" else SIGMA
            src = {"content": G["content"], "global": {a: G["glob"] for a in arms},
                   "like_global": {a: G["glob_like"] for a in arms}}[anchor]
            self.anchors = np.array([src[a] for a in arms], dtype=float)
            self.data = [G["ratings"][a] for a in arms]
            self.seed = seed
            self.rng = np.random.default_rng(seed)

        @property
        def support_bounds(self):
            return (0.0, 1.0) if kind == "like" else (0.5, 5.0)

        def sample_reward(self, arm: int) -> float:
            d = self.data[arm]
            x = float(d[self.rng.integers(len(d))])
            return float(x >= LIKE) if kind == "like" else x

    return RatingEnv()


def run_one(job) -> dict:
    method, expl, regime, i, arms, seed = job
    from algorithms.one_bit_bai import FixedClip_OneBitBAI, RestartPhase_OneBitBAI, ReusePhase_OneBitBAI
    from algorithms.ugape import UGapE, UGapEV

    kind = "like" if method in LIKE_METHODS else "rating"
    anchor = {"reuse_global": "global", "restart_like": "like_global"}.get(method, "content")
    env = make_env(arms, kind, anchor, seed)
    common = dict(epsilon=EPS, delta=DELTA, sigma=env.sigma, anchors=env.anchors, exploration=expl, seed=seed,
                  max_total_queries=CAP)
    if method in ("full", "like"):
        algo = UGapE(epsilon=EPS, delta=DELTA, c=expl, max_total_queries=CAP)
    elif method == "full_v":
        algo = UGapEV(epsilon=EPS, delta=DELTA, c=expl, max_total_queries=CAP)
    elif method == "fixedclip":
        algo = FixedClip_OneBitBAI(**common)
    elif method in ("restart", "restart_like"):
        algo = RestartPhase_OneBitBAI(**common)
    else:
        algo = ReusePhase_OneBitBAI(**common)
    res = algo.run(env)
    rec = res.recommended_arms[0]
    likes = np.array([G["like"][a] for a in arms])
    eps_ok = int(res.epsilon_optimal)
    like_eps_ok = int(likes[rec] >= likes.max() - EPS)
    return {"own_ok": like_eps_ok if method in LIKE_METHODS else eps_ok, "like_eps_ok": like_eps_ok,
            "method": method, "expl": expl, "regime": regime, "inst": i, "seed": seed,
            "eps_ok": int(res.epsilon_optimal), "exact": int(res.correct_best_arm),
            "queries": int(sum(res.queries_per_arm)), "cap": int(res.hit_query_cap),
            "gap_best": float(env.means.max() - env.means[rec]),
            "like_best": int(rec == int(np.argmax(likes)))}


def init_worker(algo_dir: str) -> None:
    sys.path.insert(0, algo_dir)


def summarize(df: pd.DataFrame) -> dict:
    return {"n": int(len(df)), "eps_correct": float(df.eps_ok.mean()), "exact": float(df.exact.mean()),
            "queries_mean": float(df.queries.mean()), "queries_median": float(df.queries.median()),
            "queries_p90": float(df.queries.quantile(0.9)), "cap_rate": float(df.cap.mean()),
            "mean_gap_to_best": float(df.gap_best.mean()), "like_eps_correct": float(df.like_eps_ok.mean()),
            "like_exact": float(df.like_best.mean())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--algo-dir", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", type=int, default=2020)
    ap.add_argument("--n-calib", type=int, default=150)
    ap.add_argument("--n-test", type=int, default=500)
    ap.add_argument("--workers", type=int, default=mp.cpu_count())
    ap.add_argument("--methods", default=",".join(GRID))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    algo_dir = str(Path(args.algo_dir).resolve())
    sys.path.insert(0, algo_dir)

    t0 = time.time()
    load(args)
    print(json.dumps(G["setup"], indent=1, ensure_ascii=False), flush=True)
    methods = args.methods.split(",")
    regimes = ("random", "close")
    ctx = mp.get_context("fork")
    with ctx.Pool(args.workers, initializer=init_worker, initargs=(algo_dir,)) as pool:
        # 1) hiệu chỉnh exploration trên instance riêng (seed 1000+), trộn hai chế độ
        calib = [(r, i, a) for r in regimes for i, a in enumerate(instances(r, args.n_calib, 1000 + len(r)))]
        jobs = [(m, e, r, i, a, 10_000 + i) for m in methods for e in GRID[m] for r, i, a in calib]
        cdf = pd.DataFrame(pool.map(run_one, jobs, chunksize=4))
        cdf.to_csv(out / "calibration.csv", index=False)
        chosen = {}
        for m in methods:
            s = cdf[cdf.method == m].groupby("expl").agg(own_ok=("own_ok", "mean"), eps_ok=("eps_ok", "mean"),
                                                         q=("queries", "mean"))
            okay = s[s.own_ok >= 1 - DELTA]
            chosen[m] = float(okay.index.min()) if len(okay) else float(s.own_ok.idxmax())
            print(f"[{time.time() - t0:.0f}s] hiệu chỉnh {m}: {s.round(3).to_dict('index')} -> {chosen[m]}", flush=True)

        # 2) đánh giá trên instance mới (seed 1..)
        test = [(r, i, a) for r in regimes for i, a in enumerate(instances(r, args.n_test, len(r)))]
        jobs = [(m, chosen[m], r, i, a, i) for m in methods for r, i, a in test]
        tdf = pd.DataFrame(pool.map(run_one, jobs, chunksize=4))
    tdf.to_csv(out / "test.csv", index=False)

    summary = {"setup": G["setup"], "exploration": chosen, "results": {}}
    for r in regimes:
        summary["results"][r] = {m: summarize(tdf[(tdf.regime == r) & (tdf.method == m)]) for m in methods}
    # tỉ lệ instance mà phim có tỉ lệ "thích" cao nhất không phải phim có điểm trung bình cao nhất
    disagree = {r: float(np.mean([int(np.argmax([G["like"][x] for x in a]) != int(np.argmax([G["mean"][x] for x in a])))
                                  for rr, i, a in test if rr == r])) for r in regimes}
    summary["like_vs_mean_disagree"] = disagree
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in regimes:
        print(f"== {r} (phim thích nhiều nhất khác phim điểm cao nhất ở {disagree[r]:.1%} instance)")
        for m in methods:
            s = summary["results"][r][m]
            print(f"  {m:13s} eps-đúng {s['eps_correct']:.3f}  đúng tuyệt đối {s['exact']:.3f}  câu hỏi TB {s['queries_mean']:8.0f}"
                  f"  trung vị {s['queries_median']:7.0f}  chạm trần {s['cap_rate']:.3f}")
    print(f"xong sau {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
