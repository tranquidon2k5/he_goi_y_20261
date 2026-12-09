"""Thí nghiệm cold-start phía phim: mô hình có gợi ý được phim chưa từng xuất hiện trong dữ liệu huấn luyện không?

Chọn ngẫu nhiên 10% phim (phân tầng theo thập phân vị độ phổ biến) làm "phim mới": xoá mọi tương tác của chúng
khỏi train + val, không dùng chúng làm mẫu âm, và khi chấm test đặt embedding ID của chúng bằng 0, đúng như cách
ứng dụng thêm một phim mới. Tương tác của chúng trong cửa sổ test được giữ nên chúng vẫn có thể là phim đích.
Mọi biến thể dùng siêu tham số của gSASRec, học từ đầu trên train + val với cùng số epoch.

    gsasrec         chỉ embedding ID (phim mới có biểu diễn 0)
    cg_gate         \\ours: embedding ID + nội dung qua cổng
    cg_gate_iddrop  \\ours, khi huấn luyện ẩn ngẫu nhiên embedding ID của 10% danh mục ở mỗi bước
    content_only    chỉ nội dung (không có embedding ID)

    python -m ml.coldstart --data ../data/processed/ml32m_2020 --results results_v2 --variants gsasrec,cg_gate
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from scipy import stats

from ml.data import Dataset
from ml.models import SeqRec
from ml.train import EvalCtx, _logger, _loop, make_windows, pad_last

VARIANTS = {
    "gsasrec": {"content": False, "fuse": None, "id_drop": 0.0},
    "cg_gate": {"content": True, "fuse": "gate", "id_drop": 0.0},
    "cg_gate_iddrop": {"content": True, "fuse": "gate", "id_drop": 0.1},
    "content_only": {"content": True, "fuse": "content", "id_drop": 0.0},
}
SEEDS = (0, 1, 2)
COLD_FRAC = 0.1
COLD_SEED = 2024
EPOCHS = 40


def device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() and torch.cuda.device_count() > 0 else "cpu")


def cold_items(ds: Dataset) -> np.ndarray:
    """10% phim trong mỗi thập phân vị độ phổ biến (đếm trên train + val), chọn ngẫu nhiên với seed cố định."""
    pop = np.bincount(ds.item[ds.split <= 1], minlength=ds.n_items + 1)[1:]
    order = np.argsort(-pop, kind="stable") + 1
    rng = np.random.default_rng(COLD_SEED)
    cold = [rng.choice(dec, size=max(1, round(COLD_FRAC * len(dec))), replace=False) for dec in np.array_split(order, 10)]
    return np.sort(np.concatenate(cold))


def without(ds: Dataset, cold: np.ndarray) -> Dataset:
    """Bản sao bỏ tương tác train + val của phim mới (split = 9 nằm ngoài mọi truy vấn split <= 1 và split < 2)."""
    split = ds.split.copy()
    split[np.isin(ds.item, cold) & (split <= 1)] = 9
    return replace(ds, split=split)


def gbce(model: SeqRec, h: torch.Tensor, pos: torch.Tensor, n_neg: int, t: float, allowed: torch.Tensor) -> torch.Tensor:
    """gBCE với mẫu âm chỉ lấy từ danh mục lúc huấn luyện (phim mới chưa tồn tại nên không thể là mẫu âm)."""
    m = pos > 0
    h, pos = h[m], pos[m]
    W = model.item_repr()
    sp = (h * W[pos]).sum(-1)
    neg = allowed[torch.randint(len(allowed), (len(pos), n_neg), device=pos.device)]
    sn = torch.einsum("pd,pkd->pk", h, W[neg]).masked_fill(neg == pos[:, None], -1e4)
    alpha = n_neg / (len(allowed) - 1)
    beta = alpha * (t * (1 - 1 / alpha) + 1 / alpha)
    return (-beta * F.logsigmoid(sp) - F.logsigmoid(-sn).sum(-1)).mean()


def run(variant: str, hp: dict, ds: Dataset, cold: np.ndarray, seed: int, log):
    v = VARIANTS[variant]
    torch.manual_seed(seed)
    np.random.seed(seed)
    dev = device()
    ctx = EvalCtx(ds, "test", dev)
    L = hp["maxlen"]
    X, Y = make_windows(ds.sequences(1), L)
    X, Y = torch.as_tensor(X, device=dev), torch.as_tensor(Y, device=dev)
    model = SeqRec(ds.n_items, d=hp["d"], blocks=hp["blocks"], heads=hp["heads"], drop=hp["dropout"], maxlen=L,
                   features=torch.as_tensor(ds.features) if v["content"] else None, fuse=v["fuse"] or "add").to(dev)
    warm = torch.ones(ds.n_items + 2, device=dev)
    warm[torch.as_tensor(cold, device=dev)] = 0.0
    allowed = torch.nonzero(warm[1: ds.n_items + 1]).squeeze(1) + 1
    opt = torch.optim.AdamW(model.parameters(), lr=hp["lr"], weight_decay=hp["wd"])
    eval_in = torch.as_tensor(pad_last(ctx.hist, L), device=dev)
    bs = hp["batch"]

    def step_epoch():
        model.train()
        perm = torch.randperm(len(X), device=dev)
        tot, nb = 0.0, 0
        for i in range(0, len(X), bs):
            idx = perm[i: i + bs]
            if v["id_drop"] > 0:  # cùng một mặt nạ cho đầu vào và cho bước chấm điểm trong bước này
                model.id_mask = warm * (torch.rand(ds.n_items + 2, device=dev) >= v["id_drop"]).float()
            loss = gbce(model, model.encode(X[idx]), Y[idx], hp["n_neg"], hp["t"], allowed)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            tot += loss.item()
            nb += 1
        return tot / nb

    _loop(step_epoch, lambda: 0.0, model, EPOCHS, EPOCHS, EPOCHS, log, None)
    model.eval()
    model.id_mask = warm  # phim mới: embedding ID = 0
    return model, ctx, eval_in


@torch.no_grad()
def ranks(model: SeqRec, ctx: EvalCtx, eval_in: torch.Tensor, cold: np.ndarray, batch: int = 512) -> dict[str, np.ndarray]:
    """Hạng (0 = đầu) của phim đích trên toàn danh mục và trong riêng nhóm phim mới, cùng tỉ lệ phim mới trong top-10.

    Thế hoà được phá ngẫu nhiên: với gSASRec mọi phim mới có điểm đúng bằng 0, nên đếm "số phim có điểm lớn hơn" như bộ
    đánh giá chung sẽ xếp phim đích mới lên trước cả nhóm hoà một cách lạc quan."""
    dev = eval_in.device
    gen = torch.Generator(device=dev).manual_seed(0)
    cold_t = torch.as_tensor(cold, device=dev)
    is_cold = torch.zeros(ctx.ds.n_items + 1, dtype=torch.bool, device=dev)
    is_cold[cold_t] = True
    n = len(ctx.users)
    out = {"full": np.zeros(n, np.int64), "within_cold": np.zeros(n, np.int64), "cold_share_top10": np.zeros(n)}
    for st in range(0, n, batch):
        idx = np.arange(st, min(n, st + batch))
        s = model.score_all(eval_in[torch.as_tensor(idx, device=dev)]).float()
        s = s + 1e-6 * s.abs().amax(1, keepdim=True) * torch.rand(s.shape, generator=gen, device=dev)
        s[:, 0] = float("-inf")
        lens = [len(ctx.hist[i]) for i in idx]
        rows = torch.as_tensor(np.repeat(np.arange(len(idx)), lens), device=dev)
        cols = torch.as_tensor(np.concatenate([ctx.hist[i] for i in idx]).astype(np.int64), device=dev)
        s[rows, cols] = float("-inf")
        tgt = torch.as_tensor(ctx.targets[idx].astype(np.int64), device=dev)
        ts = s.gather(1, tgt[:, None])
        out["full"][idx] = (s > ts).sum(1).cpu().numpy()
        out["within_cold"][idx] = (s[:, cold_t] > ts).sum(1).cpu().numpy()
        out["cold_share_top10"][idx] = is_cold[s.topk(10, dim=1).indices].float().mean(1).cpu().numpy()
    return out


def metrics(r: np.ndarray) -> dict:
    hit = r < 10
    return {"ndcg@10": float(np.where(hit, 1 / np.log2(r + 2), 0).mean()), "recall@10": float(hit.mean()),
            "median_rank": float(np.median(r + 1))}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--results", default="results_v2")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--summarize-only", action="store_true")
    a = ap.parse_args()
    root = Path(a.results)
    out = root / "coldstart"
    out.mkdir(parents=True, exist_ok=True)
    hp = json.loads((root / "gsasrec" / "best.json").read_text(encoding="utf-8"))["hp"]
    full = Dataset.load(a.data)
    cold = cold_items(full)
    ds = without(full, cold)
    users, targets = ds.eval_cases("test")
    is_cold = np.isin(targets, cold)
    info = {"n_cold_items": int(len(cold)), "n_items": int(ds.n_items), "n_cases": int(len(targets)),
            "n_cold_cases": int(is_cold.sum()), "removed_interactions": int((ds.split == 9).sum()), "epochs": EPOCHS,
            "hp": hp}
    (out / "setup.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    np.save(out / "cold_items.npy", cold)
    for variant in a.variants.split(","):
        vd = out / variant
        vd.mkdir(exist_ok=True)
        log = _logger(vd / "run.log")
        log(f"=== {variant}: {VARIANTS[variant]} · {info['n_cold_items']} phim mới, {info['n_cold_cases']} ca có phim đích mới")
        for seed in ([] if a.summarize_only else [int(s) for s in a.seeds.split(",")]):
            model, ctx, eval_in = run(variant, hp, ds, cold, seed, log)
            torch.save({"state_dict": {k: t.detach().cpu() for k, t in model.state_dict().items()}, "spec": VARIANTS[variant],
                        "hp": hp, "epochs": EPOCHS}, vd / f"model_seed{seed}.pt")
            R = ranks(model, ctx, eval_in, cold)
            np.savez_compressed(vd / f"ranks_seed{seed}.npz", **R)
            res = {"all": metrics(R["full"]), "cold": metrics(R["full"][is_cold]), "warm": metrics(R["full"][~is_cold]),
                   "cold_within_cold": metrics(R["within_cold"][is_cold]),
                   "cold_share_top10": float(R["cold_share_top10"].mean())}
            (vd / f"test_seed{seed}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
            log(f"seed {seed}: tất cả {res['all']['ndcg@10']:.4f} · phim đích mới {res['cold']['ndcg@10']:.4f} "
                f"(recall@10 {res['cold']['recall@10']:.3f}; trong nhóm phim mới {res['cold_within_cold']['recall@10']:.3f}) · "
                f"phim đích cũ {res['warm']['ndcg@10']:.4f} · phim mới chiếm {res['cold_share_top10']:.3f} top-10")
            del model
            torch.cuda.empty_cache()

    # tóm tắt mọi biến thể đã đủ 3 seed
    summ = {"setup": info, "variants": {}}
    pus = {}
    for variant in VARIANTS:
        vd = out / variant
        if not all((vd / f"test_seed{s}.json").exists() for s in SEEDS):
            continue
        runs = [json.loads((vd / f"test_seed{s}.json").read_text(encoding="utf-8")) for s in SEEDS]
        rk = [np.load(vd / f"ranks_seed{s}.npz")["full"] for s in SEEDS]
        pus[variant] = np.mean([np.where(r < 10, 1 / np.log2(r + 2), 0) for r in rk], 0)
        row = {}
        for grp in ("all", "cold", "warm", "cold_within_cold"):
            for k in ("ndcg@10", "recall@10", "median_rank"):
                xs = [r[grp][k] for r in runs]
                row[f"{grp}_{k}"] = [float(np.mean(xs)), float(np.std(xs))]
        xs = [r["cold_share_top10"] for r in runs]
        row["cold_share_top10"] = [float(np.mean(xs)), float(np.std(xs))]
        summ["variants"][variant] = row
    tests = {}
    for x, y in [("cg_gate", "gsasrec"), ("cg_gate_iddrop", "cg_gate"), ("cg_gate_iddrop", "gsasrec"),
                 ("content_only", "cg_gate_iddrop")]:
        if x in pus and y in pus:
            for grp, msk in (("cold", is_cold), ("warm", ~is_cold)):
                t, p = stats.ttest_rel(pus[x][msk], pus[y][msk])
                tests[f"{x} - {y} ({grp})"] = {"mean_diff": float((pus[x][msk] - pus[y][msk]).mean()), "t": float(t), "p": float(p)}
    summ["tests"] = tests
    (out / "summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
