"""Iterative worklist transitive dependency closure with a visited set."""

from __future__ import annotations

import time
from dataclasses import dataclass

from .graph import Graph


@dataclass
class ClosureResult:
    nodes: list[str]
    op_count: int          # number of nodes popped and processed
    edge_checks: int       # number of edges examined
    max_recursion_depth: int  # always 0 for the iterative version
    time_ms: float


def closure_iterative(
    roots: list[str],
    adjacency: Graph,
    *,
    timeout_s: float | None = None,
) -> ClosureResult:
    start = time.perf_counter()
    deadline = None if timeout_s is None else start + timeout_s
    visited: set[str] = set()
    stack = list(reversed(roots))
    processed = 0
    edge_checks = 0

    while stack:
        if timeout_s is not None and processed and processed % 4096 == 0:
            if time.perf_counter() > deadline:  # type: ignore[operator]
                raise TimeoutError(f"iterative closure exceeded {timeout_s}s")
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        processed += 1
        for nxt in adjacency.get(node, []):
            edge_checks += 1
            if nxt not in visited:
                stack.append(nxt)

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return ClosureResult(
        nodes=sorted(visited),
        op_count=processed,
        edge_checks=edge_checks,
        max_recursion_depth=0,
        time_ms=elapsed_ms,
    )
