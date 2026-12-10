"""Ablation có đối chứng cho các thành phần của mô hình đề xuất (gSASRec + nội dung ghép bằng gate + khởi tạo ấm).

Mọi biến thể giữ nguyên siêu tham số của gSASRec (lr, dropout, wd, số mẫu âm, t); chỉ thay một thành phần:
    gsasrec_continue  khởi tạo ấm từ gSASRec, học tiếp với optimizer mới, KHÔNG có nhánh nội dung
                      (đối chứng: phần tăng có phải chỉ do học thêm?)
    cg_add_warm       nội dung ghép cộng r = e + W f (W khởi tạo 0), khởi tạo ấm
    cg_gate_scratch   nội dung ghép bằng gate, khởi tạo ngẫu nhiên
    cg_add_scratch    nội dung ghép cộng, khởi tạo ngẫu nhiên
    gsasrec_long      gSASRec huấn luyện từ đầu, dừng sớm với kiên nhẫn 10, tối đa 80 epoch
                      (đối chứng: gSASRec gốc có bị dừng quá sớm với kiên nhẫn 4?)
Mô hình đầy đủ (gate + khởi tạo ấm) đã có trong results/proposed_v2.

Số epoch chọn bằng dừng sớm trên val (seed 0, tối đa 40 epoch, kiên nhẫn 4 — như khi tune); sau đó huấn luyện lại trên
train + val với 3 seed và chấm test một lần mỗi seed.

    python -m ml.ablate_content --data ../data/processed/ml32m_2020 --results results_v2 --variants gsasrec_continue,cg_gate_scratch
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy import stats

from ml.data import Dataset
from ml.models import SeqRec, seq_loss
from ml.train import (GATE_BIAS, EvalCtx, _logger, _loop, evaluate, make_windows, pad_last, recency_score,
                      reranked, train)

VARIANTS = {
    "gsasrec_continue": {"content": False, "fuse": None, "warm": True},
    "cg_add_warm": {"content": True, "fuse": "add", "warm": True},
    "cg_gate_scratch": {"content": True, "fuse": "gate", "warm": False},
    "cg_add_scratch": {"content": True, "fuse": "add", "warm": False},
    "gsasrec_scratch": {"content": False, "fuse": None, "warm": False},  # gSASRec không trần thời gian, cùng luật dừng
    "gsasrec_long": {"content": False, "fuse": None, "warm": False, "max_epochs": 80, "patience": 10},
    "cg_gate_long": {"content": True, "fuse": "gate", "warm": False, "max_epochs": 80, "patience": 10},
}
SEEDS = (0, 1, 2)
RERANK = (30, 0.5)  # (số ngày, w) mà mô hình đề xuất chọn trên validation; áp nguyên cho mọi biến thể


def device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() and torch.cuda.device_count() > 0 else "cpu")


def base_state(root: Path, ds: Dataset, hp: dict, phase: str, seed: int, log) -> dict:
    """Trọng số gSASRec cùng phase + seed: test = checkpoint cuối của `final`; val = huấn luyện trên train (lưu cache)."""
    if phase == "test":
        return torch.load(root / "gsasrec" / f"model_seed{seed}.pt", map_location="cpu", weights_only=False)["state_dict"]
    p = root / "_base" / f"gsasrec_val_s{seed}.pt"
    lock = p.with_suffix(".lock")
    while lock.exists() and not p.exists():  # một tiến trình khác đang huấn luyện
        time.sleep(20)
    if p.exists():
        return torch.load(p, map_location="cpu")
    p.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text("1")
    best = json.loads((root / "gsasrec" / "best.json").read_text(encoding="utf-8"))
    log(f"  huấn luyện gSASRec gốc (val, seed {seed}, {best['best_epoch']} epoch)")
    m, *_ = train("gsasrec", best["hp"], ds, "val", seed, fixed_epochs=best["best_epoch"], log=lambda s: None)
    sd = {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}
    torch.save(sd, p)
    lock.unlink(missing_ok=True)
    return sd


def fit(variant: str, hp: dict, ds: Dataset, root: Path, phase: str, seed: int, fixed_epochs: int | None, log):
    v = VARIANTS[variant]
    torch.manual_seed(seed)
    np.random.seed(seed)
    dev = device()
    ctx = EvalCtx(ds, phase, dev)
    L = hp["maxlen"]
    X, Y = make_windows(ds.sequences(0 if phase == "val" else 1), L)
    X, Y = torch.as_tensor(X, device=dev), torch.as_tensor(Y, device=dev)
    feats = torch.as_tensor(ds.features) if v["content"] else None
    model = SeqRec(ds.n_items, d=hp["d"], blocks=hp["blocks"], heads=hp["heads"], drop=hp["dropout"], maxlen=L,
                   features=feats, fuse=v["fuse"] or "add").to(dev)
    if v["warm"]:
        model.load_state_dict(base_state(root, ds, hp, phase, seed, log), strict=False)
        with torch.no_grad():
            if v["fuse"] == "gate":
                model.gate.weight.zero_()
                model.gate.bias.fill_(GATE_BIAS)
            elif v["fuse"] == "add":
                model.proj.weight.zero_()  # r = e lúc bắt đầu: trùng gSASRec
    opt = torch.optim.AdamW(model.parameters(), lr=hp["lr"], weight_decay=hp["wd"])
    eval_in = torch.as_tensor(pad_last(ctx.hist, L), device=dev)
    bs = hp["batch"]

    def step_epoch():
        model.train()
        perm = torch.randperm(len(X), device=dev)
        tot, nb = 0.0, 0
        for i in range(0, len(X), bs):
            idx = perm[i: i + bs]
            loss = seq_loss(model, model.encode(X[idx]), Y[idx], "gbce", hp["n_neg"], hp["t"])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            tot += loss.item()
            nb += 1
        return tot / nb

    def scores(idx):
        return model.score_all(eval_in[torch.as_tensor(idx, device=dev)])

    def eval_fn():
        model.eval()
        return evaluate(scores, ctx, full=False)["ndcg@10"]

    best, best_ep, sec = _loop(step_epoch, eval_fn, model, v.get("max_epochs", 40), v.get("patience", 4), fixed_epochs, log,
                               None, eval_first=v["warm"])
    model.eval()
    return model, ctx, scores, best, best_ep, sec


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--results", default="results_v2")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--test-only", action="store_true", help="bỏ pha val, lấy số epoch từ summary.json đã có")
    ap.add_argument("--seeds", default="0,1,2", help="seed chạy ở tiến trình này (gộp tóm tắt khi đủ cả 3)")
    ap.add_argument("--summarize-only", action="store_true", help="chỉ gộp tóm tắt từ các file seed đã có")
    a = ap.parse_args()
    root = Path(a.results)
    ds = Dataset.load(a.data)
    hp = json.loads((root / "gsasrec" / "best.json").read_text(encoding="utf-8"))["hp"]
    ref = {m: np.mean([np.load(root / m / f"per_user_ndcg10_seed{s}.npy") for s in SEEDS], 0) for m in ("gsasrec", "proposed_v2")}
    for variant in a.variants.split(","):
        out = root / "ablation_content" / variant
        out.mkdir(parents=True, exist_ok=True)
        log = _logger(out / "run.log")
        log(f"=== {variant}: {VARIANTS[variant]} · siêu tham số gSASRec {json.dumps(hp)}")
        if a.test_only or a.summarize_only:
            old = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            best_v, best_ep = old["val_ndcg@10"], old["best_epoch"]
            log(f"chỉ chạy test: dùng val ndcg@10 {best_v:.4f}, {best_ep} epoch")
        else:
            _, _, _, best_v, best_ep, sec = fit(variant, hp, ds, root, "val", 0, None, log)
            log(f"val ndcg@10 {best_v:.4f} tại epoch {best_ep} ({sec:.1f}s/epoch)")
        rec = recency_score(ds, "test", RERANK[0])
        for seed in ([] if a.summarize_only else [int(x) for x in a.seeds.split(",")]):
            model, ctx, scores, *_ = fit(variant, hp, ds, root, "test", seed, best_ep, log)
            res = evaluate(scores, ctx, item_emb=model.item_repr()[: ds.n_items + 1].detach())
            per_user = res.pop("_per_user_ndcg10")
            np.save(out / f"per_user_ndcg10_seed{seed}.npy", per_user)
            rr = evaluate(reranked(scores, rec, RERANK[1]), ctx)
            np.save(out / f"per_user_ndcg10_rr_seed{seed}.npy", rr.pop("_per_user_ndcg10"))
            res["rerank"] = {"days": RERANK[0], "w": RERANK[1], "ndcg@10": rr["ndcg@10"], "recall@10": rr["recall@10"],
                             "coverage@10": rr["coverage@10"], "novelty@10": rr["novelty@10"]}
            torch.save({"state_dict": {k: t.detach().cpu() for k, t in model.state_dict().items()}, "spec": VARIANTS[variant],
                        "hp": hp, "epochs": best_ep}, out / f"model_seed{seed}.pt")
            (out / f"test_seed{seed}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
            log(f"test seed {seed}: ndcg@10 {res['ndcg@10']:.4f} recall@10 {res['recall@10']:.4f} cov {res['coverage@10']:.3f}")
            del model
            torch.cuda.empty_cache()
        if not all((out / f"test_seed{s}.json").exists() for s in SEEDS):
            log("chưa đủ 3 seed, chưa gộp tóm tắt")
            continue
        runs = [json.loads((out / f"test_seed{s}.json").read_text(encoding="utf-8")) for s in SEEDS]
        pu = np.mean([np.load(out / f"per_user_ndcg10_seed{s}.npy") for s in SEEDS], 0)
        summ = {"variant": variant, "spec": VARIANTS[variant], "val_ndcg@10": best_v, "best_epoch": best_ep}
        for k in ("ndcg@10", "recall@10", "mrr", "coverage@10", "novelty@10"):
            summ[k] = [float(np.mean([r[k] for r in runs])), float(np.std([r[k] for r in runs]))]
        if all("rerank" in r for r in runs):
            summ["rerank"] = {k: [float(np.mean([r["rerank"][k] for r in runs])), float(np.std([r["rerank"][k] for r in runs]))]
                              for k in ("ndcg@10", "recall@10", "coverage@10", "novelty@10")}
            summ["rerank"]["config"] = list(RERANK)
            pu_rr = np.mean([np.load(out / f"per_user_ndcg10_rr_seed{s}.npy") for s in SEEDS], 0)
            for m in ("gsasrec", "proposed_v2"):
                f = [root / m / f"rerank_per_user_ndcg10_seed{s}.npy" for s in SEEDS]
                if all(x.exists() for x in f):
                    arr = np.mean([np.load(x) for x in f], 0)
                    t, p = stats.ttest_rel(pu_rr, arr)
                    summ["rerank"][f"vs_{m}_rr"] = {"t": float(t), "p": float(p), "mean_diff": float((pu_rr - arr).mean())}
        summ["by_target_popularity"] = {b: float(np.mean([r["by_target_popularity"][b]["ndcg@10"] or 0 for r in runs]))
                                        for b in runs[0]["by_target_popularity"]}
        for m, arr in ref.items():
            t, p = stats.ttest_rel(pu, arr)
            summ[f"vs_{m}"] = {"t": float(t), "p": float(p), "mean_diff": float((pu - arr).mean())}
        (out / "summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
        log(f"=== {variant}: test ndcg@10 {summ['ndcg@10'][0]:.4f} ± {summ['ndcg@10'][1]:.4f} · "
            f"so với gSASRec p = {summ['vs_gsasrec']['p']:.3g} · so với đề xuất p = {summ['vs_proposed_v2']['p']:.3g}")


if __name__ == "__main__":
    main()
