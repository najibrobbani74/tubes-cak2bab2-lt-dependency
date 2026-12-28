"""Graph model and JSON I/O for the Lingua Tungga dependency case study.

Graph format (JSON):
{
  "roots": ["pkg_a"],
  "adjacency": {
    "pkg_a": ["pkg_b", "pkg_c"],
    "pkg_b": []
  },
  "metadata": { ... optional ... }
}
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


Graph = dict[str, list[str]]


def normalize_graph(roots: list[str], adjacency: dict[str, list[str]]) -> tuple[list[str], Graph]:
    """Return a graph where every node appears as a key and roots are unique."""
    adj: Graph = {}
    for node, neighbors in adjacency.items():
        adj[str(node)] = [str(n) for n in neighbors]
    for root in roots:
        adj.setdefault(str(root), [])
    for neighbors in list(adj.values()):
        for nxt in neighbors:
            adj.setdefault(nxt, [])
    unique_roots: list[str] = []
    seen: set[str] = set()
    for root in roots:
        root = str(root)
        if root not in seen:
            seen.add(root)
            unique_roots.append(root)
    return unique_roots, adj


def graph_stats(adjacency: Graph) -> tuple[int, int]:
    """Return (number of nodes, number of edges)."""
    return len(adjacency), sum(len(neighbors) for neighbors in adjacency.values())


def save_graph(path: str | Path, roots: list[str], adjacency: Graph, metadata: dict[str, Any] | None = None) -> None:
    roots, adjacency = normalize_graph(roots, adjacency)
    payload: dict[str, Any] = {
        "roots": roots,
        "adjacency": adjacency,
    }
    if metadata:
        payload["metadata"] = metadata
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_graph(path: str | Path) -> tuple[list[str], Graph, dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    roots, adjacency = normalize_graph(data.get("roots", []), data.get("adjacency", {}))
    return roots, adjacency, data.get("metadata", {})


def reference_closure(roots: list[str], adjacency: Graph) -> list[str]:
    """Independent BFS oracle used only for correctness testing."""
    from collections import deque

    seen: set[str] = set()
    queue = deque(roots)
    while queue:
        node = queue.popleft()
        if node in seen:
            continue
        seen.add(node)
        for nxt in adjacency.get(node, []):
            if nxt not in seen:
                queue.append(nxt)
    return sorted(seen)
