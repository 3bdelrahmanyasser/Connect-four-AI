"""Minimax AI: depth limit + heuristic evaluation + Alpha-Beta pruning + move ordering."""
import math
import time
from game import ROWS, COLS, EMPTY, P1, P2

WIN = 1_000_000


def _build_windows():
    """All 69 groups of 4 consecutive cells (horizontal, vertical, 2 diagonals)."""
    wins = []
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                er, ec = r + 3 * dr, c + 3 * dc
                if 0 <= er < ROWS and 0 <= ec < COLS:
                    wins.append([(r + i * dr, c + i * dc) for i in range(4)])
    return wins


WINDOWS = _build_windows()


class MinimaxAI:
    def __init__(self, depth=5, alpha_beta=True, move_ordering=True):
        self.depth = depth
        self.alpha_beta = alpha_beta
        self.move_ordering = move_ordering
        self.nodes = 0
        self.me = P2

    # ---------- heuristic evaluation (from the AI's point of view) ----------
    def evaluate(self, game):
        b, me = game.board, self.me
        opp = P1 + P2 - me
        score = 0
        for r in range(ROWS):                       # prefer the centre column
            mid = b[r][COLS // 2]
            score += 3 if mid == me else -3 if mid == opp else 0
        for w in WINDOWS:
            vals = [b[r][c] for r, c in w]
            m, o, e = vals.count(me), vals.count(opp), vals.count(EMPTY)
            if m and o:
                continue
            if m == 3 and e == 1: score += 5
            elif m == 2 and e == 2: score += 2
            elif o == 3 and e == 1: score -= 6
            elif o == 2 and e == 2: score -= 2
        return score

    # ---------- move ordering: centre columns first (they cause more cut-offs) ----------
    def _order(self, moves):
        if not self.move_ordering:
            return moves
        return sorted(moves, key=lambda c: abs(c - COLS // 2))

    # ---------- Minimax (with optional Alpha-Beta) ----------
    def _search(self, game, depth, alpha, beta, maximizing):
        self.nodes += 1
        if game.winner is not None:                 # the player who just moved has won
            bonus = depth                           # faster wins / slower losses are better
            return WIN + bonus if game.winner == self.me else -WIN - bonus
        moves = game.legal_moves()
        if not moves:
            return 0                                # draw
        if depth == 0:
            return self.evaluate(game)

        best = -math.inf if maximizing else math.inf
        for m in self._order(moves):
            game.play(m)
            v = self._search(game, depth - 1, alpha, beta, not maximizing)
            game.undo()
            if maximizing:
                best = max(best, v)
                alpha = max(alpha, best)
            else:
                best = min(best, v)
                beta = min(beta, best)
            if self.alpha_beta and alpha >= beta:
                break                               # prune the remaining branches
        return best

    def choose_move(self, game):
        """Return (best_column, stats_dict) for the player currently to move."""
        self.me = game.player
        self.nodes = 0
        start = time.perf_counter()
        best_move, best_val, alpha = None, -math.inf, -math.inf
        for m in self._order(game.legal_moves()):
            game.play(m)
            v = self._search(game, self.depth - 1, alpha, math.inf, False)
            game.undo()
            if v > best_val:
                best_val, best_move = v, m
            if self.alpha_beta:
                alpha = max(alpha, best_val)
        return best_move, {"nodes": self.nodes, "time": time.perf_counter() - start,
                           "value": best_val}


class GreedyAI(MinimaxAI):
    """Greedy Best-First: looks only ONE move ahead and picks the move whose resulting
    position has the best heuristic value (no search tree, no opponent reply)."""

    def choose_move(self, game):
        self.me = game.player
        self.nodes = 0
        start = time.perf_counter()
        best_move, best_val = None, -math.inf
        for m in self._order(game.legal_moves()):
            game.play(m)
            self.nodes += 1
            v = WIN if game.winner is not None else self.evaluate(game)
            game.undo()
            if v > best_val:
                best_val, best_move = v, m
        return best_move, {"nodes": self.nodes, "time": time.perf_counter() - start,
                           "value": best_val}


ALGORITHMS = ["Greedy Best-First", "Minimax", "Minimax + Alpha-Beta"]


def make_ai(name, depth):
    if name == "Greedy Best-First":
        return GreedyAI(1, False, True)
    if name == "Minimax":                       # plain: depth limit + heuristic only
        return MinimaxAI(depth, alpha_beta=False, move_ordering=False)
    return MinimaxAI(depth, alpha_beta=True, move_ordering=True)


def compare_algorithms(game, depth):
    """Run the 3 algorithms on the same position (nodes examined and time)."""
    rows = []
    for name in ALGORITHMS:
        move, st = make_ai(name, depth).choose_move(game)
        rows.append((name, move + 1, st["nodes"], st["time"]))
    return rows
