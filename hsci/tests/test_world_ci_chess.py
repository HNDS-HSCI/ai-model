import unittest
try:
    import chess
except ImportError:
    chess = None
from hsci.world_ci.core import Transition, prove_reachability

@unittest.skipIf(chess is None, "python-chess not installed")
class ChessTests(unittest.TestCase):
    def test_mate_and_delta(self):
        from hsci.world_ci.environments.chess import ChessWorld
        w = ChessWorld()
        s = w.initial("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1")
        a = chess.Move.from_uci("d1d8")
        t = w.transition(s, a)
        self.assertTrue(w.checkmated(t, chess.BLACK))
        self.assertTrue(Transition.between(a, s, t).added)
        self.assertEqual(w.board(t).peek(), a)
        p = prove_reachability(w, s, lambda x: w.checkmated(x, chess.BLACK), chess.WHITE, 1)
        self.assertTrue(p.winning)
        self.assertIn(p.witness[0], w.actions(s))
    def test_illegal(self):
        from hsci.world_ci.environments.chess import ChessWorld
        w = ChessWorld()
        s = w.initial()
        with self.assertRaises(ValueError):
            w.transition(s, chess.Move.from_uci("e2e5"))

if __name__ == "__main__": unittest.main()
