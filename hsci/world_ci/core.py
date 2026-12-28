"""Domain-neutral conceptual worlds. No neural model or chess dependency required."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Hashable, Protocol

@dataclass(frozen=True)
class Entity:
    id: str
    kind: str

@dataclass(frozen=True)
class Relation:
    predicate: str
    arguments: tuple[Hashable, ...]

@dataclass(frozen=True)
class State:
    key: Hashable
    entities: frozenset[Entity]
    relations: frozenset[Relation]

@dataclass(frozen=True)
class Transition:
    action: Hashable
    before: State
    after: State
    added: frozenset[Relation]
    removed: frozenset[Relation]

    @classmethod
    def between(cls, action, before, after):
        return cls(action, before, after, after.relations - before.relations,
                   before.relations - after.relations)

class World(Protocol):
    def actions(self, state: State): ...
    def transition(self, state: State, action) -> State: ...
    def actor(self, state: State): ...

@dataclass(frozen=True)
class Concept:
    name: str
    predicate: str
    arity: int
    dependencies: tuple[str, ...] = ()

    def holds(self, state, *arguments):
        if len(arguments) != self.arity:
            raise ValueError("concept arity mismatch")
        return Relation(self.predicate, tuple(arguments)) in state.relations

@dataclass
class ConceptStore:
    concepts: dict[str, Concept] = field(default_factory=dict)

    def register(self, concept):
        if concept.name in self.concepts:
            raise ValueError("duplicate concept")
        if any(d not in self.concepts for d in concept.dependencies):
            raise ValueError("unknown dependency")
        self.concepts[concept.name] = concept

@dataclass(frozen=True)
class Proof:
    winning: bool
    complete: bool
    witness: tuple
    expanded: int

def prove_reachability(world, state, goal, protagonist, depth):
    """Bounded adversarial reachability. Goal is tested before expansion.
    Assumes deterministic alternating turns; adapter defines terminal goals.
    """
    if depth < 0:
        raise ValueError("negative depth")
    cache = {}
    expanded = 0
    def visit(s, remaining):
        nonlocal expanded
        if goal(s):
            return True, ()
        key = (s.key, remaining)
        if key in cache:
            return cache[key]
        if remaining == 0:
            return False, ()
        actions = tuple(world.actions(s))
        if not actions:
            return False, ()
        expanded += 1
        if world.actor(s) == protagonist:
            result = (False, ())
            for action in actions:
                child = world.transition(s, action)
                ok, trace = visit(child, remaining - 1)
                if ok:
                    result = (True, (action,) + trace)
                    break
        else:
            result = (True, ())
            for action in actions:
                child = world.transition(s, action)
                ok, trace = visit(child, remaining - 1)
                if not ok:
                    result = (False, ())
                    break
                if not result[1] or len(trace) > len(result[1]) - 1:
                    result = (True, (action,) + trace)
        cache[key] = result
        return result
    won, trace = visit(state, depth)
    return Proof(won, True, trace, expanded)
