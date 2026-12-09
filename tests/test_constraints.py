import pytest
from src.qmigrate.constraints import (
    DependencyGraph, InvalidDependencyGraph, ResourceAllocator,
)


def test_dependency_graph_rejects_cycle():
    with pytest.raises(InvalidDependencyGraph):
        DependencyGraph.from_edges(
            task_ids=["A", "B", "C"],
            edges=[("A", "B"), ("B", "C"), ("C", "A")],
        )


def test_dependency_graph_accepts_dag():
    g = DependencyGraph.from_edges(
        task_ids=["A", "B", "C"],
        edges=[("A", "B"), ("A", "C")],
    )
    assert g.predecessors["B"] == {"A"}
    assert g.predecessors["C"] == {"A"}
    assert g.ready_tasks(completed=set()) == {"A"}
    assert g.ready_tasks(completed={"A"}) == {"B", "C"}


def test_dependency_graph_unknown_task():
    with pytest.raises(KeyError):
        DependencyGraph.from_edges(task_ids=["A"], edges=[("X", "A")])


def test_allocator_capacity_invariant():
    alloc = ResourceAllocator(capacity=3)
    alloc.allocate("t1", 2)
    assert alloc.used == 2
    assert alloc.available == 1
    assert not alloc.can_allocate(2)
    with pytest.raises(RuntimeError):
        alloc.allocate("t2", 2)
    alloc.allocate("t3", 1)
    assert alloc.used == 3
    assert alloc.available == 0


def test_allocator_release_frees_capacity():
    alloc = ResourceAllocator(capacity=2)
    alloc.allocate("t1", 2)
    alloc.release("t1")
    assert alloc.available == 2
    alloc.allocate("t2", 2)  # should succeed


def test_allocator_double_allocate_rejected():
    alloc = ResourceAllocator(capacity=3)
    alloc.allocate("t1", 1)
    with pytest.raises(ValueError):
        alloc.allocate("t1", 1)
