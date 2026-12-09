"""Tổng hợp ablation nội dung / ngân sách huấn luyện (ml.ablate_content) thành một bảng so sánh.

Đọc mảng NDCG@10 theo từng ca của các mô hình chính (results_v2/<model>) và của các biến thể ablation
(results_v2/ablation_content/<variant>), rồi tính:
  * paired t-test theo ca (NDCG@10 trung bình 3 seed) cho các cặp so sánh có kiểm soát;
  * số ca trúng (phim đích vào top-10) theo nhóm độ phổ biến của phim đích;
  * với các ca mà đề xuất trúng còn gSASRec trượt ở cả 3 seed: biến thể nào cũng trúng các ca đó.

    python -m ml.ablate_report --data ../data/processed/ml32m_2020 --results results_v2
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from scipy import stats

from ml.data import Dataset
from ml.train import EvalCtx

SEEDS = (0, 1, 2)
BUCKETS = ("head", "mid", "tail")
MAIN = ("gsasrec", "proposed_v2", "sasrec_ce")
PAIRS = [  # (a, b): a - b
    ("proposed_v2", "gsasrec"),
    ("gsasrec_continue", "gsasrec"),
    ("proposed_v2", "gsasrec_continue"),
    ("cg_add_warm", "gsasrec_continue"),
    ("proposed_v2", "cg_add_warm"),
    ("cg_gate_scratch", "gsasrec"),
    ("cg_add_scratch", "gsasrec"),
    ("cg_gate_scratch", "cg_add_scratch"),
    ("gsasrec_scratch", "gsasrec"),
    ("cg_gate_scratch", "gsasrec_scratch"),
    ("cg_add_scratch", "gsasrec_scratch"),
    ("gsasrec_long", "gsasrec"),
    ("cg_gate_long", "gsasrec_long"),
    ("cg_gate_long", "proposed_v2"),
    ("gsasrec_long", "proposed_v2"),
    ("proposed_v2+rr", "gsasrec+rr"),
    ("gsasrec_long+rr", "gsasrec+rr"),
    ("proposed_v2+rr", "gsasrec_long+rr"),
    ("cg_gate_long+rr", "gsasrec_long+rr"),
    ("gsasrec_continue+rr", "proposed_v2+rr"),
    ("sasrec_ce", "gsasrec"),
    ("sasrec_ce", "proposed_v2"),
    ("sasrec_ce", "gsasrec_long"),
    ("cg_gate_long", "sasrec_ce"),
    ("sasrec_ce+rr", "proposed_v2+rr"),
]


def load(root: Path, name: str) -> np.ndarray | None:
    """(3, n_ca) NDCG@10 theo ca; tên kết thúc bằng '+rr' là bản có xếp hạng lại."""
    rr = name.endswith("+rr")
    base = name[:-3] if rr else name
    if base in MAIN:
        files = [root / base / (f"rerank_per_user_ndcg10_seed{s}.npy" if rr else f"per_user_ndcg10_seed{s}.npy") for s in SEEDS]
    else:
        files = [root / "ablation_content" / base / (f"per_user_ndcg10_rr_seed{s}.npy" if rr else f"per_user_ndcg10_seed{s}.npy")
                 for s in SEEDS]
    if not all(f.exists() for f in files):
        return None
    return np.stack([np.load(f) for f in files])


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--results", default="results_v2")
    ap.add_argument("--cases", default="", help="danh sách chỉ số ca (phân tách bằng dấu phẩy) cần in hạng trong top-10")
    a = ap.parse_args()
    root = Path(a.results)
    ds = Dataset.load(a.data)
    ctx = EvalCtx(ds, "test", torch.device("cpu"))
    tb = ctx.pop_bucket[ctx.targets]

    names = sorted({x for p in PAIRS for x in p})
    data = {n: load(root, n) for n in names}
    res: dict = {"n_cases": int(len(ctx.targets)), "cases_per_bucket": {b: int((tb == i).sum()) for i, b in enumerate(BUCKETS)}}

    res["models"] = {}
    for n, arr in data.items():
        if arr is None:
            continue
        hit = arr > 0
        res["models"][n] = {
            "ndcg@10": [float(arr.mean(1).mean()), float(arr.mean(1).std())],
            "hits_per_seed": float(hit.sum(1).mean()),
            "hits_per_seed_by_bucket": {b: float((hit & (tb == i)).sum(1).mean()) for i, b in enumerate(BUCKETS)},
        }

    res["pairs"] = {}
    for x, y in PAIRS:
        if data.get(x) is None or data.get(y) is None:
            continue
        ax, ay = data[x].mean(0), data[y].mean(0)
        t, p = stats.ttest_rel(ax, ay)
        res["pairs"][f"{x} - {y}"] = {"mean_diff": float((ax - ay).mean()), "t": float(t), "p": float(p)}

    # các ca đề xuất trúng còn gSASRec trượt ở cả 3 seed: biến thể khác có trúng không?
    hv, hg = data["proposed_v2"] > 0, data["gsasrec"] > 0
    stable = np.where(hv.all(0) & ~hg.any(0))[0]
    res["stable_v2_wins"] = {"n": int(len(stable)), "bucket": {b: int((tb[stable] == i).sum()) for i, b in enumerate(BUCKETS)},
                             "share_also_hit": {}}
    for n, arr in data.items():
        if arr is None or n in ("proposed_v2", "gsasrec") or n.endswith("+rr"):
            continue
        res["stable_v2_wins"]["share_also_hit"][n] = float((arr[:, stable] > 0).mean())
    res["stable_v2_wins"]["cases"] = [int(c) for c in stable]

    # hạng của phim đích trong top-10 cho các ca được chọn (NDCG@10 = 1/log2(hạng + 1); 0 nghĩa là ngoài top-10)
    if a.cases:
        res["cases"] = {}
        for c in (int(x) for x in a.cases.split(",")):
            res["cases"][c] = {n: [int(round(2 ** (1 / v) - 1)) if v > 0 else None for v in arr[:, c]]
                               for n, arr in data.items() if arr is not None}

    out = root / "ablation_content" / "report.json"
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "stable_v2_wins"} | {"stable_v2_wins": {
        k: v for k, v in res["stable_v2_wins"].items() if k != "cases"}}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
