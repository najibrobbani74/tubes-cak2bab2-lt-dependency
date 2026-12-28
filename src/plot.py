"""Generate plots from results/raw_measurements.csv using matplotlib."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _median(values: list[float]) -> float:
    values = sorted(values)
    n = len(values)
    if n == 0:
        return float("nan")
    mid = n // 2
    return values[mid] if n % 2 else (values[mid - 1] + values[mid]) / 2


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _group_median(rows: list[dict[str, str]], scenario: str, algorithm: str, x_key: str) -> tuple[list[float], list[float]]:
    buckets: dict[float, list[float]] = defaultdict(list)
    for row in rows:
        if row["scenario"] != scenario or row["algorithm"] != algorithm:
            continue
        x = float(row[x_key])
        buckets[x].append(float(row["time_ms"]))
    xs = sorted(buckets)
    ys = [_median(buckets[x]) for x in xs]
    return xs, ys


def plot_all(csv_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = load_rows(csv_path)

    # 1. Running time on diamond, both algorithms.
    fig, ax = plt.subplots(figsize=(8, 5))
    plotted = False
    for algorithm in ("recursive", "iterative"):
        xs, ys = _group_median(rows, "diamond", algorithm, "param_d")
        if xs:
            ax.plot(xs, ys, marker="o", label={"recursive": "rekursif", "iterative": "iteratif"}[algorithm])
            plotted = True
    if plotted:
        ax.set_xlabel("Kedalaman graf diamond (d)")
        ax.set_ylabel("Waktu median (ms)")
        ax.set_title("Waktu berjalan vs kedalaman — skenario diamond")
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(out_dir / "running_time_diamond.png", dpi=150)
    plt.close(fig)

    # 2. Log-scale comparison with theoretical 2^d curve for recursive.
    fig, ax = plt.subplots(figsize=(8, 5))
    xs, ys = _group_median(rows, "diamond", "recursive", "param_d")
    if xs and ys:
        ax.plot(xs, ys, marker="o", label="rekursif (empiris)")
        # Scale 2^d to the smallest measured point so the shape is comparable.
        scale = ys[0] / (2 ** xs[0])
        theory = [scale * (2 ** x) for x in xs]
        ax.plot(xs, theory, linestyle="--", label="kurva teoretis O(2^d)")
        ax.set_yscale("log")
        ax.set_xlabel("Kedalaman graf diamond (d)")
        ax.set_ylabel("Waktu median (ms, skala log)")
        ax.set_title("Rekursif vs kurva teoretis 2^d (skala log)")
        ax.legend()
        ax.grid(True, which="both", alpha=0.3)
        fig.tight_layout()
        fig.savefig(out_dir / "log_theory_diamond.png", dpi=150)
    plt.close(fig)

    # 3. Operation count on diamond.
    fig, ax = plt.subplots(figsize=(8, 5))
    for algorithm in ("recursive", "iterative"):
        buckets: dict[float, list[float]] = defaultdict(list)
        for row in rows:
            if row["scenario"] == "diamond" and row["algorithm"] == algorithm:
                buckets[float(row["param_d"])].append(float(row["op_count"]))
        xs = sorted(buckets)
        ys = [_median(buckets[x]) for x in xs]
        if xs:
            ax.plot(xs, ys, marker="o", label={"recursive": "rekursif", "iterative": "iteratif"}[algorithm])
    ax.set_yscale("log")
    ax.set_xlabel("Kedalaman graf diamond (d)")
    ax.set_ylabel("Jumlah operasi dasar (skala log)")
    ax.set_title("Jumlah operasi dasar vs kedalaman — diamond")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_dir / "ops_diamond.png", dpi=150)
    plt.close(fig)

    # 4. Iterative scaling on random DAG (log-log).
    fig, ax = plt.subplots(figsize=(8, 5))
    xs, ys = _group_median(rows, "random", "iterative", "n_nodes")
    if xs and ys:
        ax.plot(xs, ys, marker="o", label="iteratif (DAG acak)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Jumlah paket n (skala log)")
        ax.set_ylabel("Waktu median (ms, skala log)")
        ax.set_title("Skala iteratif pada DAG acak")
        ax.legend()
        ax.grid(True, which="both", alpha=0.3)
        fig.tight_layout()
        fig.savefig(out_dir / "scaling_iterative_random.png", dpi=150)
    plt.close(fig)

    # 5. Chain best case, both algorithms.
    fig, ax = plt.subplots(figsize=(8, 5))
    plotted = False
    for algorithm in ("recursive", "iterative"):
        xs, ys = _group_median(rows, "chain", algorithm, "n_nodes")
        if xs:
            ax.plot(xs, ys, marker="o", label={"recursive": "rekursif", "iterative": "iteratif"}[algorithm])
            plotted = True
    if plotted:
        ax.set_xlabel("Jumlah paket (n)")
        ax.set_ylabel("Waktu median (ms)")
        ax.set_title("Kasus terbaik — graf rantai")
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(out_dir / "running_time_chain.png", dpi=150)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot benchmark CSV")
    parser.add_argument("--csv", default="results/raw_measurements.csv")
    parser.add_argument("--outdir", default="results/plots")
    args = parser.parse_args()
    plot_all(Path(args.csv), Path(args.outdir))
    print(f"plots written to {args.outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
