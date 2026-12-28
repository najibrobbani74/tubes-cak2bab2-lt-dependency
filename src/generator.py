"""Pseudo-random dependency graph generators.

All generators are deterministic for a given (seed, scenario, size) triple.
The assignment seed is the sum of all group member NIMs.  Each size gets its
own derived seed so that a size can be regenerated independently.

Scenarios:
- diamond: layered DAG with width 2 and depth d.  It contains 2^d paths from
  the root when noise=0 (worst case for the naive recursive algorithm).
- chain: a linear chain of n packages (best case for both algorithms).
- random: a layered random DAG with n packages (supplementary scaling
  scenario, mainly for the iterative algorithm).
"""

from __future__ import annotations

import random
import string
from typing import Any

from .graph import Graph, normalize_graph


def _rng(seed: int, scenario: str, key: str) -> random.Random:
    # random.Random(str) is deterministic across Python versions (version=2).
    return random.Random(f"{seed}:{scenario}:{key}")


def _random_names(count: int, rng: random.Random) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    alphabet = string.ascii_lowercase + string.digits
    while len(names) < count:
        suffix = "".join(rng.choice(alphabet) for _ in range(8))
        name = f"pkg_{suffix}"
        if name not in seen:
            seen.add(name)
            names.append(name)
    return names


def generate_diamond(
    depth: int,
    width: int = 2,
    seed: int = 0,
    noise: float = 0.0,
    shuffle_names: bool = True,
) -> tuple[list[str], Graph, dict[str, Any]]:
    """Layered diamond DAG: one root, `depth` transitions, `width` nodes/layer.

    Layer 0 has one root, layers 1..depth have `width` nodes each.  Initially
    every node in layer i points to every node in layer i+1.  When noise > 0,
    some edges are removed with that probability while keeping at least one
    outgoing edge per non-final node and one incoming edge per non-root node.
    Node labels and adjacency order are seeded.
    """
    if depth < 1:
        raise ValueError("depth must be >= 1")
    if width < 1:
        raise ValueError("width must be >= 1")

    rng = _rng(seed, "diamond", f"{depth}:{width}")
    structural: list[list[int]] = [[0]]
    next_id = 1
    for _layer in range(1, depth + 1):
        layer = list(range(next_id, next_id + width))
        next_id += width
        structural.append(layer)

    edges: set[tuple[int, int]] = set()
    potential_edges: list[tuple[int, int]] = []
    for layer_index in range(depth):
        for source in structural[layer_index]:
            for target in structural[layer_index + 1]:
                edges.add((source, target))
                potential_edges.append((source, target))

    if noise > 0:
        rng.shuffle(potential_edges)
        for source, target in potential_edges:
            if rng.random() >= noise:
                continue
            out_degree = sum(1 for s, _ in edges if s == source)
            in_degree = sum(1 for _, t in edges if t == target)
            if out_degree > 1 and in_degree > 1:
                edges.remove((source, target))

    node_count = next_id
    if shuffle_names:
        names = _random_names(node_count, rng)
    else:
        names = [f"pkg_{i:04d}" for i in range(node_count)]

    adjacency: Graph = {names[i]: [] for i in range(node_count)}
    for source, target in sorted(edges):
        adjacency[names[source]].append(names[target])
    for node in adjacency:
        rng.shuffle(adjacency[node])

    root = names[0]
    metadata: dict[str, Any] = {
        "scenario": "diamond",
        "depth": depth,
        "width": width,
        "noise": noise,
        "seed": seed,
        "nodes": node_count,
        "edges": len(edges),
        "path_count_bound": width**depth,
        "note": "1 root + depth layers of width; complete layered DAG before noise",
    }
    return [root], normalize_graph([root], adjacency)[1], metadata


def generate_chain(n: int, seed: int = 0) -> tuple[list[str], Graph, dict[str, Any]]:
    """Linear chain of n packages: best case for both algorithms."""
    if n < 1:
        raise ValueError("n must be >= 1")
    rng = _rng(seed, "chain", str(n))
    names = _random_names(n, rng)
    adjacency: Graph = {names[i]: [] for i in range(n)}
    for i in range(n - 1):
        adjacency[names[i]].append(names[i + 1])
    metadata: dict[str, Any] = {
        "scenario": "chain",
        "seed": seed,
        "nodes": n,
        "edges": max(0, n - 1),
    }
    return [names[0]], adjacency, metadata


def generate_random_dag(n: int, seed: int = 0, layers: int = 4) -> tuple[list[str], Graph, dict[str, Any]]:
    """Random layered DAG with n packages, directed from layer i to i+1.

    Each node has 1..3 outgoing edges to the next layer, and every non-root node
    is guaranteed at least one incoming edge so it is reachable from the root.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    rng = _rng(seed, "random", str(n))
    names = _random_names(n, rng)

    if n == 1:
        adjacency = {names[0]: []}
        metadata = {"scenario": "random", "seed": seed, "nodes": 1, "edges": 0, "layers": 1}
        return [names[0]], adjacency, metadata

    layer_count = max(2, min(layers, n))
    # Layer 0 has one root; remaining nodes are distributed across later layers.
    remaining = n - 1
    layer_sizes: list[int] = [1]
    base = remaining // (layer_count - 1)
    extra = remaining % (layer_count - 1)
    for i in range(layer_count - 1):
        layer_sizes.append(base + (1 if i < extra else 0))
    # Filter empty layers (possible when n < layer_count, already capped above).
    layer_ids: list[list[str]] = []
    cursor = 0
    for size in layer_sizes:
        if size == 0:
            continue
        layer_ids.append(names[cursor:cursor + size])
        cursor += size

    adjacency = {name: [] for name in names}
    for layer_index in range(len(layer_ids) - 1):
        current = layer_ids[layer_index]
        nxt = layer_ids[layer_index + 1]
        for source in current:
            degree = rng.randint(1, min(3, len(nxt)))
            targets = rng.sample(nxt, degree)
            adjacency[source].extend(targets)
        # Ensure every target in the next layer has at least one incoming edge.
        incoming = {target for source in current for target in adjacency[source]}
        for target in nxt:
            if target not in incoming:
                source = rng.choice(current)
                adjacency[source].append(target)
        for source in current:
            rng.shuffle(adjacency[source])

    root = layer_ids[0][0]
    # Keep only nodes reachable from root in adjacency? All should be reachable.
    metadata: dict[str, Any] = {
        "scenario": "random",
        "seed": seed,
        "nodes": n,
        "edges": sum(len(v) for v in adjacency.values()),
        "layers": len(layer_ids),
    }
    return [root], adjacency, metadata


def generate(scenario: str, seed: int, **kwargs: Any) -> tuple[list[str], Graph, dict[str, Any]]:
    if scenario == "diamond":
        return generate_diamond(
            depth=int(kwargs.get("depth", 12)),
            width=int(kwargs.get("width", 2)),
            seed=seed,
            noise=float(kwargs.get("noise", 0.0)),
        )
    if scenario == "chain":
        return generate_chain(n=int(kwargs.get("n", 100)), seed=seed)
    if scenario == "random":
        return generate_random_dag(n=int(kwargs.get("n", 1000)), seed=seed)
    raise ValueError(f"unknown scenario: {scenario}")
