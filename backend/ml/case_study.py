"""Phân tích theo từng ca trên tập test: gSASRec so với mô hình đề xuất (v2), có và không có xếp hạng lại.

Dùng các checkpoint cuối của `ml.train final` (train + val, 3 seed) để:
  1. tái lập NDCG@10 của từng seed (kiểm tra checkpoint khớp số đã báo cáo);
  2. đếm các ca chỉ một trong hai mô hình đưa được phim đích vào top-10, kiểm định McNemar;
  3. tách theo nhóm độ phổ biến của phim đích và độ dài lịch sử;
  4. đo tác động lên danh sách: tỉ lệ phim ngoài nhóm phổ biến nhất trong top-10, độ trùng danh sách giữa hai người dùng;
  5. trích các ca tiêu biểu (thắng ổn định qua cả 3 seed) kèm lịch sử, phim đích, thứ hạng, top-10 và phim giải thích;
  6. phát lại luồng (ml.replay) cho cả hai mô hình, 3 seed.

    python -m ml.case_study --data ../data/processed/ml32m_2020 --results results_v2 --out results_v2/case_study
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from scipy import stats

from ml.data import Dataset
from ml.finetune import build_model
from ml.train import EvalCtx, pad_last, recency_score

MODELS = {"gsasrec": "gSASRec", "proposed_v2": "Đề xuất"}
SEEDS = (0, 1, 2)
BUCKETS = ["head", "mid", "tail"]
HIST_BINS = [6, 21, 51]
HIST_NAMES = ["1-5", "6-20", "21-50", ">50"]


def mcnemar(b: int, c: int) -> float:
    """Kiểm định McNemar chính xác (nhị thức) cho b, c ca bất đồng."""
    n = b + c
    return float(stats.binomtest(min(b, c), n, 0.5).pvalue) if n else 1.0


@torch.no_grad()
def rank_all(model, ctx: EvalCtx, dev, rerank: tuple[int, float] | None, ds: Dataset, k: int = 10):
    """Thứ hạng (0 = đứng đầu) của phim đích và top-k cho mọi ca test; tuỳ chọn xếp hạng lại (số ngày, w)."""
    L = model.maxlen
    x_all = torch.as_tensor(pad_last(ctx.hist, L), device=dev)
    rec = recency_score(ds, "test", rerank[0]).to(dev) if rerank else None
    ranks, tops = [], []
    for st in range(0, len(x_all), 512):
        idx = np.arange(st, min(len(x_all), st + 512))
        s = model.score_all(x_all[idx]).float()
        if rerank:
            s = (s - s.mean(1, keepdim=True)) / (s.std(1, keepdim=True) + 1e-9) + rerank[1] * rec
        s[:, 0] = float("-inf")
        lens = [len(ctx.hist[i]) for i in idx]
        rows = torch.as_tensor(np.repeat(np.arange(len(idx)), lens), device=dev)
        cols = torch.as_tensor(np.concatenate([ctx.hist[i] for i in idx]).astype(np.int64), device=dev)
        s[rows, cols] = float("-inf")
        tgt = torch.as_tensor(ctx.targets[idx].astype(np.int64), device=dev)
        ranks.append((s > s.gather(1, tgt[:, None])).sum(1).cpu().numpy())
        tops.append(s.topk(k, dim=1).indices.cpu().numpy())
    return np.concatenate(ranks), np.concatenate(tops)


def ndcg(r: np.ndarray) -> np.ndarray:
    return np.where(r < 10, 1 / np.log2(r + 2), 0.0)


@torch.no_grad()
def item_repr(model) -> torch.Tensor:
    return model.item_repr()[: model.n_items + 1].detach()  # gSASRec trả thẳng tham số embedding


@torch.no_grad()
def gate_values(model) -> np.ndarray:
    e = model.item.weight[: model.n_items + 1]
    c = model.proj(model.features[: model.n_items + 1])
    return torch.sigmoid(model.gate(torch.cat([e, c], -1))).mean(-1).cpu().numpy()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--results", default="results_v2")
    ap.add_argument("--out", default="results_v2/case_study")
    ap.add_argument("--n-cases", type=int, default=40, help="số ca tiêu biểu ghi ra mỗi loại")
    ap.add_argument("--skip-replay", action="store_true")
    a = ap.parse_args()
    root, out = Path(a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ds = Dataset.load(a.data)
    ctx = EvalCtx(ds, "test", dev)
    items = pd.read_csv(Path(a.data) / "items.csv").set_index("idx")
    fmeta = json.loads((Path(a.data) / "feature_meta.json").read_text(encoding="utf-8"))
    n_g = len(fmeta["genres"])
    n_dec = ds.features.shape[1] - n_g - len(fmeta["tags"])
    tag_names = fmeta["tags"]
    tag_off = n_g + n_dec
    pop = ctx.pop  # số tương tác trong train + val (dữ liệu mô hình cuối đã thấy)
    bucket = ctx.pop_bucket
    hist_bucket = np.digitize(ctx.hist_len, HIST_BINS)
    n = len(ctx.users)

    rerank_cfg = {m: json.loads((root / m / "rerank.json").read_text(encoding="utf-8")) for m in MODELS}
    variants = [(m, None) for m in MODELS] + [(m, (rerank_cfg[m]["days"], rerank_cfg[m]["w"])) for m in MODELS]
    R: dict[str, list[np.ndarray]] = {}
    T: dict[str, list[np.ndarray]] = {}
    reported = {}
    models0 = {}
    for m, rr in variants:
        key = m + ("+rr" if rr else "")
        R[key], T[key] = [], []
        for seed in SEEDS:
            ck = torch.load(root / m / f"model_seed{seed}.pt", map_location="cpu", weights_only=False)
            model = build_model(ck, ds.features, drop=0.0).to(dev).eval()
            r, t = rank_all(model, ctx, dev, rr, ds)
            R[key].append(r)
            T[key].append(t)
            if seed == 0 and rr is None:
                models0[m] = model
        if rr is None:
            reported[key] = [json.loads((root / m / f"test_seed{s}.json").read_text(encoding="utf-8"))["ndcg@10"] for s in SEEDS]
        else:
            reported[key] = [t["ndcg@10"] for t in rerank_cfg[m]["test"]]
        print(key, "tái lập", [round(float(ndcg(r).mean()), 4) for r in R[key]], "báo cáo", [round(x, 4) for x in reported[key]])

    res: dict = {"n_cases": int(n), "reproduce": {k: {"ours": [float(ndcg(r).mean()) for r in R[k]], "reported": reported[k]}
                                                 for k in R}}

    # ---------------------------------------------------------------- thắng / thua theo hit@10
    def compare(a_key: str, b_key: str) -> dict:
        per_seed = []
        for s in range(len(SEEDS)):
            ha, hb = R[a_key][s] < 10, R[b_key][s] < 10
            only_a, only_b = int((ha & ~hb).sum()), int((~ha & hb).sum())
            per_seed.append({"both": int((ha & hb).sum()), "only_" + a_key: only_a, "only_" + b_key: only_b,
                             "neither": int((~ha & ~hb).sum()), "mcnemar_p": mcnemar(only_a, only_b),
                             "by_bucket": {bn: {"only_" + a_key: int((ha & ~hb & (bucket[ctx.targets] == i)).sum()),
                                                "only_" + b_key: int((~ha & hb & (bucket[ctx.targets] == i)).sum()),
                                                "hits_" + a_key: int((ha & (bucket[ctx.targets] == i)).sum()),
                                                "hits_" + b_key: int((hb & (bucket[ctx.targets] == i)).sum()),
                                                "n": int((bucket[ctx.targets] == i).sum())} for i, bn in enumerate(BUCKETS)},
                             "by_history": {hn: {"only_" + a_key: int((ha & ~hb & (hist_bucket == i)).sum()),
                                                 "only_" + b_key: int((~ha & hb & (hist_bucket == i)).sum()),
                                                 "n": int((hist_bucket == i).sum())} for i, hn in enumerate(HIST_NAMES)}})
        # ổn định qua seed: trúng ở cả 3 seed với mô hình này và trượt ở cả 3 seed với mô hình kia
        ha_all = np.all([R[a_key][s] < 10 for s in range(len(SEEDS))], 0)
        hb_all = np.all([R[b_key][s] < 10 for s in range(len(SEEDS))], 0)
        ma_all = np.all([R[a_key][s] >= 10 for s in range(len(SEEDS))], 0)
        mb_all = np.all([R[b_key][s] >= 10 for s in range(len(SEEDS))], 0)
        # điểm trung bình 3 seed theo người dùng (như kiểm định t trong báo cáo)
        nda = np.mean([ndcg(r) for r in R[a_key]], 0)
        ndb = np.mean([ndcg(r) for r in R[b_key]], 0)
        t, p = stats.ttest_rel(nda, ndb)
        return {"per_seed": per_seed,
                "mean_only_" + a_key: float(np.mean([d["only_" + a_key] for d in per_seed])),
                "mean_only_" + b_key: float(np.mean([d["only_" + b_key] for d in per_seed])),
                "stable_only_" + a_key: int((ha_all & mb_all).sum()), "stable_only_" + b_key: int((hb_all & ma_all).sum()),
                "ttest_ndcg10": {"t": float(t), "p": float(p), "mean_diff": float((nda - ndb).mean())},
                "median_rank": {a_key: float(np.median(np.mean(R[a_key], 0))), b_key: float(np.median(np.mean(R[b_key], 0)))}}

    res["v2_vs_gsasrec"] = compare("proposed_v2", "gsasrec")
    res["v2rr_vs_gsasrec"] = compare("proposed_v2+rr", "gsasrec")
    res["v2rr_vs_gsasrecrr"] = compare("proposed_v2+rr", "gsasrec+rr")

    # ---------------------------------------------------------------- tác động lên danh sách gợi ý
    rng = np.random.default_rng(0)
    pa, pb = rng.integers(0, n, 20000), rng.integers(0, n, 20000)
    keep = pa != pb
    pa, pb = pa[keep], pb[keep]
    lists = {}
    for key in R:
        share, jac, uniq = [], [], []
        for s in range(len(SEEDS)):
            top = T[key][s]
            b = bucket[top]
            share.append([float((b == i).mean()) for i in range(3)])
            A, B = np.sort(top[pa], 1), np.sort(top[pb], 1)
            inter = np.array([len(np.intersect1d(x, y, assume_unique=True)) for x, y in zip(A, B)])
            jac.append(float((inter / (20 - inter)).mean()))
            uniq.append(int(len(np.unique(top))))
        lists[key] = {"share_head_mid_tail": np.mean(share, 0).tolist(), "jaccard_pairs": float(np.mean(jac)),
                      "distinct_items": float(np.mean(uniq)), "median_pop_in_top10": float(np.median(pop[T[key][0]]))}
    res["lists"] = lists

    # ---------------------------------------------------------------- ca tiêu biểu
    g0, v0 = models0["gsasrec"], models0["proposed_v2"]
    rep_v = F.normalize(item_repr(v0), dim=-1)
    rep_g = F.normalize(item_repr(g0), dim=-1)
    gate = gate_values(v0)

    def title(i: int) -> str:
        return str(items.loc[int(i), "title"])

    def genres(i: int) -> str:
        return str(items.loc[int(i), "genres"])

    def top_tags(i: int, k: int = 8) -> list[str]:
        v = ds.features[int(i), tag_off:]
        j = np.argsort(-v)[:k]
        return [tag_names[x] for x in j if v[x] > 0]

    def case(ci: int) -> dict:
        h = ctx.hist[ci]
        tgt = int(ctx.targets[ci])
        hv = torch.as_tensor(h.astype(np.int64), device=dev)
        sims_v = (rep_v[hv] @ rep_v[tgt]).cpu().numpy()
        sims_g = (rep_g[hv] @ rep_g[tgt]).cpu().numpy()
        hist_tags = set(t for x in h[-15:] for t in top_tags(x, 12))
        return {
            "case": int(ci), "user_index": int(ctx.users[ci]), "movielens_user": None,
            "hist_len": int(len(h)), "history_last": [{"title": title(x), "genres": genres(x)} for x in h[-10:]],
            "target": {"title": title(tgt), "genres": genres(tgt), "train_count": int(pop[tgt]), "bucket": BUCKETS[bucket[tgt]],
                       "gate": float(gate[tgt]), "tags": top_tags(tgt), "tags_shared_with_history": [t for t in top_tags(tgt) if t in hist_tags]},
            "rank": {k: [int(R[k][s][ci]) + 1 for s in range(len(SEEDS))] for k in R},
            "top10_seed0": {k: [title(x) for x in T[k][0][ci]] for k in R},
            "top10_seed0_buckets": {k: [BUCKETS[bucket[x]] for x in T[k][0][ci]] for k in R},
            "explain_v2": {"title": title(h[int(np.argmax(sims_v))]), "cos": float(sims_v.max())},
            "explain_gsasrec": {"title": title(h[int(np.argmax(sims_g))]), "cos": float(sims_g.max())},
        }

    rv = np.array(R["proposed_v2"])  # (3, n)
    rg = np.array(R["gsasrec"])
    win = np.all(rv < 10, 0) & np.all(rg >= 10, 0)
    loss = np.all(rg < 10, 0) & np.all(rv >= 10, 0)
    order_w = np.argsort(rv.mean(0) - rg.mean(0))  # v2 tốt hơn nhiều nhất trước
    res["cases_v2_wins"] = [case(int(i)) for i in order_w if win[i]][: a.n_cases]
    order_l = np.argsort(rg.mean(0) - rv.mean(0))
    res["cases_gsasrec_wins"] = [case(int(i)) for i in order_l if loss[i]][: a.n_cases // 2]
    rvr = np.array(R["proposed_v2+rr"])
    win_rr = np.all(rvr < 10, 0) & np.all(rg >= 10, 0) & np.all(rv >= 10, 0)
    order_rr = np.argsort(rvr.mean(0))
    res["cases_rerank_wins"] = [case(int(i)) for i in order_rr if win_rr[i]][: a.n_cases // 2]
    res["gate_quantiles"] = {q: float(np.quantile(gate[1:], q)) for q in (0.1, 0.5, 0.9)}

    (out / "case_study.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(out / "ranks.npz", **{k.replace("+", "_"): np.array(v) for k, v in R.items()},
                        users=ctx.users, targets=ctx.targets, hist_len=ctx.hist_len)
    print(json.dumps({k: res[k] for k in ("v2_vs_gsasrec", "v2rr_vs_gsasrec", "v2rr_vs_gsasrecrr")}, indent=1)[:4000])
    print(json.dumps(res["lists"], indent=1))

    # ---------------------------------------------------------------- phát lại luồng cho cả hai mô hình
    if not a.skip_replay:
        from ml.replay import run as replay_run
        rep = {}
        for m in MODELS:
            rep[m] = []
            for seed in SEEDS:
                ck = torch.load(root / m / f"model_seed{seed}.pt", map_location="cpu", weights_only=False)
                r = replay_run(ds, ck, chunks=4, epochs=2, seed=seed, log=lambda s: None)
                rep[m].append(r)
                print(m, seed, round(r["weighted_static_ndcg@10"], 4), "->", round(r["weighted_updated_ndcg@10"], 4))
        (out / "replay.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
