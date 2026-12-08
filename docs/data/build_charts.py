"""Sinh biểu đồ thống kê MovieLens 32M cho chương Dữ liệu của báo cáo.

    uv run --no-project --with pandas --with matplotlib python docs/data/build_charts.py data/raw/ml-32m

Ra: docs/data/hinh_rating_theo_nam.{png,pdf}, hinh_phan_bo_diem.{png,pdf}, hinh_duoi_dai.{png,pdf}
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

OUT = Path(__file__).parent
BLUE, GRAY = "#257de0", "#c2c2c2"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": AXIS, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "savefig.dpi": 200,
})


def vn(x: float, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def millions(x, _):
    return vn(x / 1e6, 2).rstrip("0").rstrip(",") + " tr" if x else "0"


def save(fig, name: str) -> None:
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    raw = Path(sys.argv[1])
    r = pd.read_csv(raw / "ratings.csv", usecols=["movieId", "rating", "timestamp"],
                    dtype={"movieId": "int32", "rating": "float32", "timestamp": "int64"})

    # Hình 1: số rating theo năm, tô đậm giai đoạn được dùng để huấn luyện
    years = pd.to_datetime(r["timestamp"], unit="s", utc=True).dt.year
    by_year = years.value_counts().sort_index()
    by_year = by_year[by_year.index >= 1996]  # năm 1995 chỉ có 4 rating
    fig, ax = plt.subplots(figsize=(8, 3.6))
    colors = [BLUE if y >= 2020 else GRAY for y in by_year.index]
    ax.bar(by_year.index, by_year.values, width=0.8, color=colors)
    ax.yaxis.set_major_formatter(FuncFormatter(millions))
    ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(5e5))
    ax.set_xticks(range(1996, 2024, 3))
    ax.set_xlim(1995.3, 2023.7)
    ax.tick_params(axis="both", length=0)
    ax.set_xlabel("Năm")
    ax.set_ylabel("Số lượt đánh giá")
    ax.text(2021.5, by_year.loc[2020] + 0.08e6, "Giai đoạn dùng\nđể huấn luyện", ha="center", va="bottom",
            fontsize=9, color=INK)
    save(fig, "hinh_rating_theo_nam")

    # Hình 2: phân bố điểm, tô đậm các mức được coi là tương tác dương
    dist = r["rating"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.bar(dist.index, dist.values, width=0.4, color=[BLUE if v >= 4 else GRAY for v in dist.index])
    ax.yaxis.set_major_formatter(FuncFormatter(millions))
    ax.set_xticks(dist.index, [vn(v, 1) for v in dist.index])
    ax.tick_params(axis="both", length=0)
    ax.set_xlabel("Điểm đánh giá")
    ax.set_ylabel("Số lượt đánh giá")
    share = (r["rating"] >= 4).mean()
    ax.text(4.5, dist.max() * 1.05, f"Tương tác dương: {vn(share * 100, 1)}%", ha="center", fontsize=9)
    ax.set_ylim(0, dist.max() * 1.15)
    save(fig, "hinh_phan_bo_diem")

    # Hình 3: đuôi dài, số rating của từng phim xếp giảm dần, trục log
    per_movie = np.sort(r.groupby("movieId").size().to_numpy())[::-1]
    rank = np.arange(1, len(per_movie) + 1)
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(rank, per_movie, color=BLUE, lw=2)
    ax.set_yscale("log")
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlim(0, len(per_movie))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: vn(x)))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: vn(x)))
    ax.grid(True, axis="both", which="major")
    ax.tick_params(axis="both", length=0)
    ax.set_xlabel("Thứ hạng phim theo số lượt đánh giá")
    ax.set_ylabel("Số lượt đánh giá, thang log")
    k = int(len(per_movie) * 0.01)
    ax.axvline(k, color=INK2, lw=0.8, ls="--")
    ax.text(k + 900, per_movie[0] / 3, f"1% phim được đánh giá nhiều nhất chiếm {vn(per_movie[:k].sum() / per_movie.sum() * 100, 1)}%"
            " tổng số lượt đánh giá", fontsize=9, va="center")
    ax.axhline(10, color=INK2, lw=0.8, ls=":")
    ax.text(len(per_movie) * 0.98, 13, f"{vn((per_movie < 10).mean() * 100)}% phim có dưới 10 lượt",
            fontsize=9, ha="right")
    save(fig, "hinh_duoi_dai")
    print("ok")


if __name__ == "__main__":
    main()
