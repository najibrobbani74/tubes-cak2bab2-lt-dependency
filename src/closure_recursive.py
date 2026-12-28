"""Recursive naive transitive dependency closure.

Important: this version only prevents infinite recursion on cycles by keeping
the nodes on the current path (`active`).  It does NOT use a global visited set
to prune shared subgraphs, so a node reachable through many paths is explored
once per path.  That is the property being compared with the iterative version.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from .graph import Graph


@dataclass
class ClosureResult:
    nodes: list[str]
    op_count: int          # number of recursive calls to visit()
    edge_checks: int       # number of edges examined
    max_recursion_depth: int
    time_ms: float


def closure_recursive(
    roots: list[str],
    adjacency: Graph,
    *,
    timeout_s: float | None = None,
) -> ClosureResult:
    start = time.perf_counter()
    deadline = None if timeout_s is None else start + timeout_s
    result: set[str] = set()
    active: set[str] = set()
    calls = 0
    edge_checks = 0
    max_depth = 0
    # Check the timeout periodically rather than on every call.
    next_deadline_check = 4096

    def visit(node: str, depth: int) -> None:
        nonlocal calls, edge_checks, max_depth, next_deadline_check
        calls += 1
        if depth > max_depth:
            max_depth = depth
        if timeout_s is not None and calls >= next_deadline_check:
            next_deadline_check = calls + 4096
            if time.perf_counter() > deadline:  # type: ignore[operator]
                raise TimeoutError(f"recursive closure exceeded {timeout_s}s")
        if node in active:
            return
        active.add(node)
        result.add(node)
        for nxt in adjacency.get(node, []):
            edge_checks += 1
            visit(nxt, depth + 1)
        active.remove(node)

    for root in roots:
        visit(root, 1)

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return ClosureResult(
        nodes=sorted(result),
        op_count=calls,
        edge_checks=edge_checks,
        max_recursion_depth=max_depth,
        time_ms=elapsed_ms,
    )
