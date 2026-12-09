"""
Q-Migrate Constraints v0.1

Hard precedence constraints and exclusive resource allocation.

Design:
- Dependencies are hard: a task cannot start until all its predecessors
  are COMPLETED.
- Resources are exclusive: one unit of capacity can be held by at most
  one RUNNING task at any time.
- No partial sharing of resources in v0.1.
- Cycles in the dependency graph are an invalid input and raise
  InvalidDependencyGraph explicitly (not silently ignored).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Set, Tuple


class InvalidDependencyGraph(ValueError):
    """Raised when the dependency graph is invalid (e.g., contains a cycle)."""


# ============================================================
# Dependency graph
# ============================================================

@dataclass
class DependencyGraph:
    """Directed acyclic graph of hard precedence constraints.

    edges: mapping task_id -> set of predecessor task_ids.
           (i.e., predecessors[v] = {u : u must finish before v})
    """
    predecessors: Dict[str, Set[str]] = field(default_factory=dict)
    successors:   Dict[str, Set[str]] = field(default_factory=dict)

    @classmethod
    def from_edges(
        cls,
        task_ids: Iterable[str],
        edges: Iterable[Tuple[str, str]],
    ) -> "DependencyGraph":
        """Build graph from (predecessor, successor) pairs."""
        ids = list(task_ids)
        preds: Dict[str, Set[str]] = {tid: set() for tid in ids}
        succs: Dict[str, Set[str]] = {tid: set() for tid in ids}

        for u, v in edges:
            if u not in preds:
                raise KeyError(f"Unknown predecessor task_id: {u}")
            if v not in preds:
                raise KeyError(f"Unknown successor task_id: {v}")
            preds[v].add(u)
            succs[u].add(v)

        g = cls(predecessors=preds, successors=succs)
        g.validate()
        return g

    def validate(self) -> None:
        """Raise InvalidDependencyGraph if a cycle exists (Kahn's algorithm)."""
        # In-degree based on predecessors
        in_deg = {tid: len(preds) for tid, preds in self.predecessors.items()}
        queue = [tid for tid, d in in_deg.items() if d == 0]
        visited = 0
        while queue:
            u = queue.pop()
            visited += 1
            for v in self.successors[u]:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    queue.append(v)
        if visited != len(self.predecessors):
            raise InvalidDependencyGraph(
                "Dependency graph contains a cycle; topological order does not exist."
            )

    def ready_tasks(self, completed: Set[str]) -> Set[str]:
        """Tasks whose predecessors are all in `completed`."""
        return {
            tid for tid, preds in self.predecessors.items()
            if tid not in completed and preds.issubset(completed)
        }


# ============================================================
# Resource allocator (exclusive)
# ============================================================

@dataclass
class ResourceAllocator:
    """Exclusive resource allocator.

    Tracks how many capacity units each task holds.
    Invariants enforced:
    - sum(allocations.values()) <= capacity
    - a task either holds 0 or its declared required units (no partial)
    """
    capacity: int
    allocations: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.capacity < 0:
            raise ValueError("capacity must be non-negative")

    @property
    def used(self) -> int:
        return sum(self.allocations.values())

    @property
    def available(self) -> int:
        return self.capacity - self.used

    def can_allocate(self, units: int) -> bool:
        if units < 0:
            raise ValueError("units must be non-negative")
        return self.available >= units

    def allocate(self, task_id: str, units: int) -> None:
        if task_id in self.allocations:
            raise ValueError(f"Task {task_id} already holds resources")
        if not self.can_allocate(units):
            raise RuntimeError(
                f"Cannot allocate {units} units to {task_id}: "
                f"available={self.available}"
            )
        self.allocations[task_id] = units

    def release(self, task_id: str) -> None:
        self.allocations.pop(task_id, None)

    def reset(self) -> None:
        self.allocations.clear()
