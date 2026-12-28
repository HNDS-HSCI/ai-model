import unittest
from hsci.world_ci import Entity, Relation, State, Transition, Concept, ConceptStore, prove_reachability

class Graph:
    edges = {"s": ("bad", "win"), "bad": ("escape",), "win": ("m1", "m2")}
    def actions(self, s): return self.edges.get(s.key, ())
    def actor(self, s): return s.key != "win"
    def transition(self, s, a): return State(a, frozenset(), frozenset())

def state(k): return State(k, frozenset(), frozenset())

class Tests(unittest.TestCase):
    def test_delta(self):
        r = Relation("at", ("a", 1))
        a = State("a", frozenset(), frozenset([r]))
        b = state("b")
        d = Transition.between("move", a, b)
        self.assertEqual(d.removed, frozenset([r]))
        self.assertFalse(d.added)
    def test_concept(self):
        store = ConceptStore()
        store.register(Concept("at", "at", 2))
        with self.assertRaises(ValueError): store.register(Concept("bad", "x", 0, ("missing",)))
        self.assertTrue(store.concepts["at"].holds(State("s", frozenset(), frozenset([Relation("at", ("a", 1))])), "a", 1))
    def test_adversarial(self):
        p = prove_reachability(Graph(), state("s"), lambda s: s.key.startswith("m"), True, 2)
        self.assertTrue(p.winning)
        self.assertEqual(p.witness[0], "win")
        self.assertFalse(prove_reachability(Graph(), state("s"), lambda s: s.key.startswith("m"), True, 1).winning)
    def test_zero_depth(self):
        p = prove_reachability(Graph(), state("m1"), lambda s: s.key.startswith("m"), True, 0)
        self.assertTrue(p.winning)
        self.assertEqual(p.expanded, 0)

if __name__ == "__main__": unittest.main()
