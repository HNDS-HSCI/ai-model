"""Chess adapter. Install python-chess separately to use this module."""
import chess
from hsci.world_ci.core import Entity, Relation, State

class ChessWorld:
    def state(self, board):
        entities = frozenset(Entity(chess.square_name(s), "square") for s in chess.SQUARES)
        facts = set()
        for square, piece in board.piece_map().items():
            name = chess.square_name(square)
            color = "white" if piece.color else "black"
            facts.add(Relation("occupies", (color, piece.symbol().lower(), name)))
            for target in board.attacks(square):
                facts.add(Relation("attacks", (name, chess.square_name(target))))
        facts.add(Relation("check", (board.turn,)) if board.is_check()
                  else Relation("not_check", (board.turn,)))
        return State((board.fen(), tuple(board.move_stack)), entities, frozenset(facts))

    def board(self, state):
        b = chess.Board()
        for move in state.key[1]:
            b.push(move)
        return b

    def initial(self, fen=chess.STARTING_FEN):
        board = chess.Board(fen)
        state = self.state(board)
        self._initial = board.copy(stack=False)
        return State((fen, ()), state.entities, state.relations)

    def board(self, state):
        b = chess.Board(state.key[0])
        for move in state.key[1]:
            b.push(move)
        return b

    def actions(self, state):
        b = self.board(state)
        return () if b.is_game_over(claim_draw=False) else tuple(b.legal_moves)

    def actor(self, state):
        return self.board(state).turn

    def transition(self, state, action):
        b = self.board(state)
        if action not in b.legal_moves:
            raise ValueError("illegal move")
        b.push(action)
        return self.state_from_history(state, b)

    def state_from_history(self, state, board):
        fresh = self.state(board)
        return State((state.key[0], tuple(board.move_stack)), fresh.entities, fresh.relations)

    def checkmated(self, state, player):
        b = self.board(state)
        return b.turn == player and b.is_checkmate()
