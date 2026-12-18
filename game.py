"""Game rules and state representation for Connect Four (no AI code here)."""

ROWS, COLS = 6, 7
EMPTY, P1, P2 = 0, 1, 2


class ConnectFour:
    """State = 6x7 grid (row 0 is the top), whose turn it is, and the winner (if any).
    Action = the column index (0..6) where the current player drops a piece."""

    def __init__(self):
        self.board = [[EMPTY] * COLS for _ in range(ROWS)]
        self.heights = [0] * COLS          # pieces already in each column
        self.player = P1                   # player to move
        self.winner = None
        self.winning_cells = []
        self.history = []                  # for undo (used by the AI search)

    # ---------- actions ----------
    def legal_moves(self):
        return [c for c in range(COLS) if self.heights[c] < ROWS]

    def play(self, col):
        """Apply a move. Raises ValueError with a clear message if it is invalid."""
        if self.is_terminal():
            raise ValueError("The game is over. Start a new game.")
        if not isinstance(col, int) or not 0 <= col < COLS:
            raise ValueError(f"Invalid column. Choose a column between 1 and {COLS}.")
        if self.heights[col] >= ROWS:
            raise ValueError(f"Column {col + 1} is full. Choose another column.")
        row = ROWS - 1 - self.heights[col]
        self.board[row][col] = self.player
        self.heights[col] += 1
        self.history.append((row, col, self.winner, self.winning_cells))
        line = self._winning_line(row, col)
        if line:
            self.winner, self.winning_cells = self.player, line
        self.player = P1 + P2 - self.player

    def undo(self):
        row, col, self.winner, self.winning_cells = self.history.pop()
        self.board[row][col] = EMPTY
        self.heights[col] -= 1
        self.player = P1 + P2 - self.player

    # ---------- terminal tests ----------
    def is_draw(self):
        return self.winner is None and not self.legal_moves()

    def is_terminal(self):
        return self.winner is not None or not self.legal_moves()

    def _winning_line(self, row, col):
        p = self.board[row][col]
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            cells = [(row, col)]
            for sign in (1, -1):
                r, c = row + sign * dr, col + sign * dc
                while 0 <= r < ROWS and 0 <= c < COLS and self.board[r][c] == p:
                    cells.append((r, c))
                    r, c = r + sign * dr, c + sign * dc
            if len(cells) >= 4:
                return cells
        return []
