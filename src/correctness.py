"""Correctness checks: both versions must produce identical canonical output."""

from __future__ import annotations

import hashlib
from typing import Any

from .closure_iterative import closure_iterative
from .closure_recursive import closure_recursive
from .generator import generate_chain, generate_diamond, generate_random_dag
from .graph import Graph, normalize_graph, reference_closure


def _hash(nodes: list[str]) -> str:
    return hashlib.sha256(",".join(nodes).encode("utf-8")).hexdigest()[:16]


def _cases(seed: int) -> list[tuple[str, list[str], Graph]]:
    cases: list[tuple[str, list[str], Graph]] = []

    def add(name: str, roots: list[str], adjacency: dict[str, list[str]]) -> None:
        r, a = normalize_graph(roots, adjacency)
        cases.append((name, r, a))

    add("empty", [], {})
    add("single_node", ["A"], {"A": []})
    add("single_self_loop", ["A"], {"A": ["A"]})
    add("two_node_cycle", ["A"], {"A": ["B"], "B": ["A"]})
    add("cycle_with_tail", ["A"], {"A": ["B"], "B": ["C"], "C": ["B"], "C": ["D"]})
    add("diamond_small", ["A"], {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []})
    add("multi_root_overlap", ["A", "X"], {"A": ["B"], "B": ["C"], "X": ["C"], "C": []})
    add("disconnected", ["A"], {"A": ["B"], "B": [], "C": ["D"], "D": []})

    roots, adj, _ = generate_chain(12, seed)
    cases.append(("chain_12", roots, adj))

    roots, adj, _ = generate_diamond(depth=7, width=2, seed=seed, noise=0.05)
    cases.append(("diamond_7", roots, adj))

    for n in (20, 50, 100):
        roots, adj, _ = generate_random_dag(n, seed)
        cases.append((f"random_{n}", roots, adj))

    return cases


def run_correctness(seed: int) -> tuple[list[dict[str, Any]], bool]:
    rows: list[dict[str, Any]] = []
    all_ok = True
    for name, roots, adjacency in _cases(seed):
        expected = reference_closure(roots, adjacency)
        rec = closure_recursive(roots, adjacency)
        it = closure_iterative(roots, adjacency)
        ok = rec.nodes == it.nodes == expected
        all_ok = all_ok and ok
        rows.append(
            {
                "case": name,
                "n_nodes": len(adjacency),
                "n_edges": sum(len(v) for v in adjacency.values()),
                "result_size": len(expected),
                "recursive_ops": rec.op_count,
                "iterative_ops": it.op_count,
                "recursive_depth": rec.max_recursion_depth,
                "match": ok,
                "output_hash": _hash(expected),
            }
        )
    return rows, all_ok
