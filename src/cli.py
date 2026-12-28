"""Command line interface for the Lingua Tungga transitive closure study."""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import time
from pathlib import Path
from typing import Any

from .closure_iterative import closure_iterative
from .closure_recursive import closure_recursive
from .correctness import run_correctness
from .generator import generate
from .graph import graph_stats, load_graph, save_graph

DEFAULT_SEED = 103042580006  # sum of NIMs; update if group members change
CSV_COLUMNS = [
    "timestamp",
    "scenario",
    "algorithm",
    "n_nodes",
    "n_edges",
    "param_d",
    "param_w",
    "seed",
    "repetition",
    "time_ms",
    "op_count",
    "edge_checks",
    "max_recursion_depth",
    "result_size",
    "output_hash",
]


def _hash_nodes(nodes: list[str]) -> str:
    return hashlib.sha256(",".join(nodes).encode("utf-8")).hexdigest()[:16]


def _run_algorithm(algorithm: str, roots: list[str], adjacency: dict[str, list[str]], timeout_s: float | None):
    if algorithm == "recursive":
        return closure_recursive(roots, adjacency, timeout_s=timeout_s)
    if algorithm == "iterative":
        return closure_iterative(roots, adjacency, timeout_s=timeout_s)
    raise ValueError(f"unknown algorithm: {algorithm}")


def cmd_generate(args: argparse.Namespace) -> int:
    kwargs: dict[str, Any] = {"seed": args.seed, "noise": args.noise, "width": args.width}
    if args.scenario == "diamond":
        kwargs["depth"] = args.depth
    else:
        kwargs["n"] = args.n
    roots, adjacency, metadata = generate(args.scenario, **kwargs)
    save_graph(args.out, roots, adjacency, metadata)
    print(f"saved {args.out}: nodes={len(adjacency)} edges={graph_stats(adjacency)[1]}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    roots, adjacency, _metadata = load_graph(args.input)
    result = _run_algorithm(args.algorithm, roots, adjacency, timeout_s=args.timeout)
    print(f"algorithm={args.algorithm} result_size={len(result.nodes)}")
    print(f"time_ms={result.time_ms:.4f} ops={result.op_count} edges={result.edge_checks} depth={result.max_recursion_depth}")
    print("result=" + ",".join(result.nodes))
    return 0


def cmd_correctness(args: argparse.Namespace) -> int:
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
    rows, ok = run_correctness(args.seed)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"saved {out}")
    for row in rows:
        status = "OK" if row["match"] else "MISMATCH"
        print(f"{row['case']:22s} nodes={row['n_nodes']:4d} edges={row['n_edges']:4d} result={row['result_size']:4d} {status}")
    print("ALL PASS" if ok else "FAILED")
    return 0 if ok else 1


def _measure(
    *,
    scenario: str,
    algorithm: str,
    roots: list[str],
    adjacency: dict[str, list[str]],
    metadata: dict[str, Any],
    seed: int,
    repeats: int,
    timeout_s: float,
    param_d: int | str = "",
    param_w: int | str = "",
    timestamp: str = "",
) -> list[dict[str, Any]]:
    nodes, edges = graph_stats(adjacency)
    rows: list[dict[str, Any]] = []
    for repetition in range(1, repeats + 1):
        try:
            result = _run_algorithm(algorithm, roots, adjacency, timeout_s=timeout_s)
        except TimeoutError:
            print(
                f"WARNING timeout: scenario={scenario} {algorithm} n={nodes} e={edges} "
                f"repetition={repetition} (> {timeout_s}s), skipping rest",
                file=sys.stderr,
            )
            break
        rows.append(
            {
                "timestamp": timestamp,
                "scenario": scenario,
                "algorithm": algorithm,
                "n_nodes": nodes,
                "n_edges": edges,
                "param_d": param_d,
                "param_w": param_w,
                "seed": seed,
                "repetition": repetition,
                "time_ms": f"{result.time_ms:.6f}",
                "op_count": result.op_count,
                "edge_checks": result.edge_checks,
                "max_recursion_depth": result.max_recursion_depth,
                "result_size": len(result.nodes),
                "output_hash": _hash_nodes(result.nodes),
            }
        )
    return rows


def cmd_benchmark(args: argparse.Namespace) -> int:
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
    repeats = args.repeats
    timeout_s = args.timeout
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S")

    if args.quick:
        diamond_depths = [4, 8, 12]
        chain_sizes = [50, 100, 200]
        random_sizes = [100, 500, 1000]
        repeats = 1
    else:
        diamond_depths = [6, 8, 10, 12, 14, 16, 18, 19, 20, 21, 22]
        if args.max_depth is not None:
            diamond_depths = [d for d in diamond_depths if d <= args.max_depth]
        chain_sizes = [50, 100, 200, 300, 500, 700, 1000, 1300, 1600, 2000]
        random_sizes = [100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]

    # Warm-up so import/allocation noise does not dominate the smallest cases.
    warm_roots, warm_adj, _ = generate("diamond", seed=args.seed, depth=4, width=2, noise=0.0)
    closure_recursive(warm_roots, warm_adj)
    closure_iterative(warm_roots, warm_adj)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        f.flush()

        def emit(new_rows: list[dict[str, Any]]) -> None:
            writer.writerows(new_rows)
            f.flush()
            rows.extend(new_rows)

        # Scenario 1: layered diamond (worst case for recursive, both algorithms).
        for depth in diamond_depths:
            roots, adjacency, metadata = generate(
                "diamond", seed=args.seed, depth=depth, width=2, noise=0.0
            )
            for algorithm in ("recursive", "iterative"):
                print(f"[diamond] d={depth} {algorithm}")
                emit(
                    _measure(
                        scenario="diamond",
                        algorithm=algorithm,
                        roots=roots,
                        adjacency=adjacency,
                        metadata=metadata,
                        seed=args.seed,
                        repeats=repeats,
                        timeout_s=timeout_s,
                        param_d=depth,
                        param_w=2,
                        timestamp=timestamp,
                    )
                )

        # Scenario 2: chain (best case, both algorithms).
        for n in chain_sizes:
            roots, adjacency, metadata = generate("chain", seed=args.seed, n=n)
            for algorithm in ("recursive", "iterative"):
                print(f"[chain] n={n} {algorithm}")
                emit(
                    _measure(
                        scenario="chain",
                        algorithm=algorithm,
                        roots=roots,
                        adjacency=adjacency,
                        metadata=metadata,
                        seed=args.seed,
                        repeats=repeats,
                        timeout_s=timeout_s,
                        timestamp=timestamp,
                    )
                )

        # Scenario 3: random layered DAG, supplementary linear scaling (iterative).
        for n in random_sizes:
            roots, adjacency, metadata = generate("random", seed=args.seed, n=n)
            print(f"[random] n={n} iterative")
            emit(
                _measure(
                    scenario="random",
                    algorithm="iterative",
                    roots=roots,
                    adjacency=adjacency,
                    metadata=metadata,
                    seed=args.seed,
                    repeats=repeats,
                    timeout_s=timeout_s,
                    timestamp=timestamp,
                )
            )

    print(f"saved {out_path}: {len(rows)} rows")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transitive dependency closure on Lingua Tungga package graphs"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_gen = sub.add_parser("generate", help="generate a pseudo-random graph")
    p_gen.add_argument("--scenario", choices=["diamond", "chain", "random"], default="diamond")
    p_gen.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p_gen.add_argument("--depth", type=int, default=12)
    p_gen.add_argument("--width", type=int, default=2)
    p_gen.add_argument("--noise", type=float, default=0.0)
    p_gen.add_argument("--n", type=int, default=1000)
    p_gen.add_argument("--out", required=True)
    p_gen.set_defaults(func=cmd_generate)

    p_run = sub.add_parser("run", help="run one algorithm on a graph file")
    p_run.add_argument("--input", required=True)
    p_run.add_argument("--algorithm", choices=["recursive", "iterative"], required=True)
    p_run.add_argument("--timeout", type=float, default=None)
    p_run.set_defaults(func=cmd_run)

    p_corr = sub.add_parser("correctness", help="run correctness checks")
    p_corr.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p_corr.add_argument("--out", default="results/correctness.csv")
    p_corr.set_defaults(func=cmd_correctness)

    p_bench = sub.add_parser("benchmark", help="run timing benchmark and write raw CSV")
    p_bench.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p_bench.add_argument("--repeats", type=int, default=5)
    p_bench.add_argument("--timeout", type=float, default=60.0)
    p_bench.add_argument("--out", default="results/raw_measurements.csv")
    p_bench.add_argument("--max-depth", type=int, default=None)
    p_bench.add_argument("--quick", action="store_true", help="small smoke-test run")
    p_bench.set_defaults(func=cmd_benchmark)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
