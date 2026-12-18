"""Connect Four - modern Tkinter GUI.  Run:  python main.py"""
import tkinter as tk
from tkinter import ttk
from game import ConnectFour, ROWS, COLS, EMPTY, P1, P2
from ai import make_ai, compare_algorithms, ALGORITHMS

# ---------- design tokens ----------
BG, PANEL, PANEL2 = "#0b1020", "#151b2f", "#202a4a"
TEXT, MUTED = "#e8ecf8", "#8b95b5"
BOARD, BOARD_DARK, SHADOW = "#2f4bd6", "#233aa8", "#05080f"
ACCENT, ACCENT_H, SOFT_H = "#6c7bff", "#8793ff", "#2c3a68"
OK, ERR = "#6df0b0", "#ff7a90"
PIECE = {P1: ("#ff4d6d", "#ff9db0", "#c01d45"),     # face, gloss, rim
         P2: ("#ffd23f", "#fff2b0", "#d9a400")}
NAMES = {P1: "Red", P2: "Yellow"}
FONT = "Segoe UI"
CELL, MARGIN = 80, 16
R = CELL * 0.4
MODES = [("Human vs AI", "You vs AI"), ("AI vs AI", "AI vs AI"), ("Human vs Human", "2 Players")]


def rounded_rect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class FlatButton(tk.Label):
    """A flat button made from a Label, so it looks the same on every OS."""

    def __init__(self, parent, text, command, bg=PANEL2, hover=SOFT_H, **kw):
        super().__init__(parent, text=text, bg=bg, fg=TEXT, padx=12, pady=8,
                         font=(FONT, 10, "bold"), cursor="hand2", **kw)
        self.base, self.hover_color, self.command = bg, hover, command
        self.bind("<Enter>", lambda e: self.configure(bg=self.hover_color))
        self.bind("<Leave>", lambda e: self.configure(bg=self.base))
        self.bind("<Button-1>", lambda e: self.command())

    def set_selected(self, selected):
        self.base = ACCENT if selected else PANEL2
        self.hover_color = ACCENT_H if selected else SOFT_H
        self.configure(bg=self.base)


class App:
    def __init__(self, root):
        self.root = root
        root.title("Connect Four")
        root.configure(bg=BG)
        root.resizable(False, False)
        self.game = ConnectFour()
        self.types = {P1: "human", P2: "ai"}
        self.busy, self.anim, self.hover = False, None, None
        self.gen = 0                      # lets us cancel pending callbacks on New Game
        self.scores, self.scored = {P1: 0, 0: 0, P2: 0}, False
        self.mode = tk.StringVar(value="Human vs AI")
        self.depth = tk.IntVar(value=5)
        self.ai_first = tk.BooleanVar(value=False)
        self.algo = {P1: tk.StringVar(value="Minimax + Alpha-Beta"),
                     P2: tk.StringVar(value="Minimax + Alpha-Beta")}
        self.setup_style()
        self.build_ui()
        self.new_game()

    # ================= UI construction =================
    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TCombobox", fieldbackground=PANEL2, background=PANEL2,
                        foreground=TEXT, arrowcolor=TEXT, bordercolor=PANEL2,
                        lightcolor=PANEL2, darkcolor=PANEL2, padding=5)
        style.map("Dark.TCombobox", fieldbackground=[("readonly", PANEL2)],
                  foreground=[("readonly", TEXT)], selectbackground=[("readonly", PANEL2)],
                  selectforeground=[("readonly", TEXT)])
        self.root.option_add("*TCombobox*Listbox.background", PANEL2)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)

    def card(self, parent, pady=(0, 10)):
        f = tk.Frame(parent, bg=PANEL, padx=14, pady=12)
        f.pack(fill="x", pady=pady)
        return f

    def small(self, parent, text):
        return tk.Label(parent, text=text, bg=PANEL, fg=MUTED, font=(FONT, 8, "bold"), anchor="w")

    def build_ui(self):
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(padx=22, pady=20)
        self.canvas = tk.Canvas(outer, width=COLS * CELL + 2 * MARGIN,
                                height=(ROWS + 1) * CELL + 2 * MARGIN, bg=BG, highlightthickness=0)
        self.canvas.grid(row=0, column=0)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Leave>", self.on_leave)

        side = tk.Frame(outer, bg=BG)
        side.grid(row=0, column=1, sticky="n", padx=(22, 0))
        tk.Label(side, text="CONNECT FOUR", bg=BG, fg=TEXT, font=(FONT, 22, "bold"),
                 anchor="w").pack(fill="x")
        tk.Label(side, text="Greedy  ·  Minimax  ·  Alpha-Beta", bg=BG, fg=MUTED,
                 font=(FONT, 9), anchor="w").pack(fill="x", pady=(0, 12))

        # status card
        c = self.card(side)
        row = tk.Frame(c, bg=PANEL)
        row.pack(fill="x")
        self.dot = tk.Label(row, text="●", bg=PANEL, fg=MUTED, font=(FONT, 20))
        self.dot.pack(side="left", padx=(0, 10))
        self.status = tk.Label(row, text="", bg=PANEL, fg=TEXT, font=(FONT, 11, "bold"),
                               justify="left", anchor="w", wraplength=240, height=2)
        self.status.pack(side="left", fill="x", expand=True)

        # scoreboard
        c = self.card(side)
        c.columnconfigure((0, 1, 2), weight=1, uniform="s")
        self.score_lbl = {}
        for i, (key, name, color) in enumerate(((P1, "RED", PIECE[P1][0]), (0, "DRAWS", MUTED),
                                                (P2, "YELLOW", PIECE[P2][0]))):
            tk.Label(c, text=name, bg=PANEL, fg=color, font=(FONT, 8, "bold")).grid(row=0, column=i)
            self.score_lbl[key] = tk.Label(c, text="0", bg=PANEL, fg=TEXT, font=(FONT, 20, "bold"))
            self.score_lbl[key].grid(row=1, column=i)

        # settings card
        c = self.card(side)
        self.small(c, "MODE").pack(fill="x")
        seg = tk.Frame(c, bg=PANEL)
        seg.pack(fill="x", pady=(4, 10))
        self.mode_btns = {}
        for key, label in MODES:
            b = FlatButton(seg, label, lambda k=key: self.set_mode(k))
            b.pack(side="left", expand=True, fill="x", padx=2)
            self.mode_btns[key] = b
        for p in (P1, P2):
            self.small(c, f"{NAMES[p].upper()} AI ALGORITHM").pack(fill="x")
            cb = ttk.Combobox(c, textvariable=self.algo[p], state="readonly", width=28,
                              style="Dark.TCombobox", values=ALGORITHMS)
            cb.pack(fill="x", pady=(4, 10))
            cb.bind("<<ComboboxSelected>>", lambda e: e.widget.selection_clear())
        self.small(c, "SEARCH DEPTH").pack(fill="x")
        d = tk.Frame(c, bg=PANEL)
        d.pack(fill="x", pady=(4, 8))
        FlatButton(d, "−", lambda: self.change_depth(-1)).pack(side="left")
        tk.Label(d, textvariable=self.depth, bg=PANEL, fg=TEXT, width=4,
                 font=(FONT, 14, "bold")).pack(side="left")
        FlatButton(d, "+", lambda: self.change_depth(1)).pack(side="left")
        tk.Checkbutton(c, text="AI plays first", variable=self.ai_first, command=self.new_game,
                       bg=PANEL, fg=TEXT, selectcolor=PANEL2, activebackground=PANEL,
                       activeforeground=TEXT, highlightthickness=0, bd=0,
                       font=(FONT, 10)).pack(anchor="w")

        # last AI move
        c = self.card(side)
        self.small(c, "LAST AI MOVE").pack(fill="x")
        self.stats = tk.Label(c, text="—", bg=PANEL, fg=TEXT, font=(FONT, 10), justify="left",
                              anchor="w", wraplength=270, height=2)
        self.stats.pack(fill="x", pady=(4, 0))

        # buttons
        btns = tk.Frame(side, bg=BG)
        btns.pack(fill="x")
        btns.columnconfigure((0, 1), weight=1, uniform="b")
        FlatButton(btns, "New Game", self.new_game, bg=ACCENT, hover=ACCENT_H).grid(
            row=0, column=0, sticky="ew", padx=(0, 5))
        FlatButton(btns, "Compare", self.compare).grid(row=0, column=1, sticky="ew", padx=(5, 0))

    # ================= settings / flow =================
    def set_mode(self, key):
        self.mode.set(key)
        self.new_game()

    def change_depth(self, delta):
        self.depth.set(max(1, min(7, self.depth.get() + delta)))

    def new_game(self):
        self.gen += 1
        self.busy, self.anim, self.scored = False, None, False
        self.game = ConnectFour()
        m = self.mode.get()
        if m == "Human vs AI":
            self.types = ({P1: "ai", P2: "human"} if self.ai_first.get()
                          else {P1: "human", P2: "ai"})
        elif m == "AI vs AI":
            self.types = {P1: "ai", P2: "ai"}
        else:
            self.types = {P1: "human", P2: "human"}
        for key, b in self.mode_btns.items():
            b.set_selected(key == m)
        self.after_move()

    def turn_status(self):
        p = self.game.player
        extra = " — click a column" if self.types[p] == "human" else ""
        self.set_status(f"{NAMES[p]}'s turn{extra}", player=p)

    def set_status(self, text, kind="info", player=None):
        self.status.configure(text=text, fg={"info": TEXT, "error": ERR, "win": OK}[kind])
        self.dot.configure(fg=PIECE[player][0] if player else MUTED)

    def record_result(self, key):
        if not self.scored:
            self.scored = True
            self.scores[key] += 1
            self.score_lbl[key].configure(text=str(self.scores[key]))

    def after_move(self):
        g = self.game
        self.draw()
        if g.winner:
            self.record_result(g.winner)
            self.set_status(f"{NAMES[g.winner]} wins!", "win", g.winner)
            return
        if g.is_draw():
            self.record_result(0)
            self.set_status("It's a draw — the board is full.")
            return
        p = g.player
        if self.types[p] == "ai":
            self.busy = True
            self.set_status(f"{NAMES[p]} AI is thinking…", player=p)
            gen = self.gen
            self.root.after(250, lambda: self.ai_move(gen))
        else:
            self.turn_status()

    def ai_move(self, gen):
        if gen != self.gen:
            return
        p, name = self.game.player, self.algo[self.game.player].get()
        col, st = make_ai(name, self.depth.get()).choose_move(self.game)
        self.stats.configure(text=f"{NAMES[p]} · {name}\nColumn {col + 1}  ·  "
                                  f"{st['nodes']:,} nodes  ·  {st['time']:.3f}s")
        self.make_move(col)

    def make_move(self, col):
        player = self.game.player
        self.game.play(col)                       # raises ValueError if the move is invalid
        self.animate_drop(self.game.history[-1][0], col, player)

    # ================= input =================
    def col_at(self, x):
        c = int((x - MARGIN) // CELL)
        return c if 0 <= c < COLS else None

    def on_motion(self, e):
        col = self.col_at(e.x)
        if col != self.hover:
            self.hover = col
            if not self.busy:
                self.draw()

    def on_leave(self, _e):
        self.hover = None
        if not self.busy:
            self.draw()

    def on_click(self, e):
        g = self.game
        if self.busy or g.is_terminal():
            return
        if self.types[g.player] != "human":
            self.set_status("Please wait — the AI is playing.", "error")
            return
        col = self.col_at(e.x)
        if col is None:
            return
        try:
            self.make_move(col)
        except ValueError as err:
            self.set_status(f"Invalid move: {err}", "error", g.player)

    # ================= drawing =================
    def animate_drop(self, row, col, player):
        self.busy = True
        gen = self.gen
        x = MARGIN + col * CELL + CELL / 2
        target = MARGIN + CELL + row * CELL + CELL / 2
        st = {"y": MARGIN + CELL / 2, "v": 0.0}

        def step():
            if gen != self.gen:
                return
            st["v"] += 2.6
            st["y"] += st["v"]
            if st["y"] >= target:
                self.anim, self.busy = None, False
                self.after_move()
                return
            self.anim = (row, col, player, x, st["y"])
            self.draw()
            self.root.after(16, step)
        step()

    def draw_piece(self, cx, cy, p, r=R):
        face, gloss, rim = PIECE[p]
        c = self.canvas
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=rim, outline="")
        c.create_oval(cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3, fill=face, outline="")
        c.create_oval(cx - r * .62, cy - r * .62, cx + r * .62, cy + r * .62, outline=rim, width=2)
        c.create_oval(cx - r * .5, cy - r * .58, cx - r * .05, cy - r * .2, fill=gloss, outline="")

    def draw(self):
        c, g = self.canvas, self.game
        c.delete("all")
        x0, y0 = MARGIN, MARGIN + CELL
        bw, bh = COLS * CELL, ROWS * CELL

        # ghost piece above the hovered column
        if (self.hover is not None and not self.busy and not g.is_terminal()
                and self.types[g.player] == "human" and g.heights[self.hover] < ROWS):
            cx, cy = x0 + self.hover * CELL + CELL / 2, MARGIN + CELL / 2
            c.create_oval(cx - R, cy - R, cx + R, cy + R, outline=PIECE[g.player][0], width=3)

        # board
        rounded_rect(c, x0 - 8, y0 - 2, x0 + bw + 8, y0 + bh + 14, 26, fill=SHADOW)
        rounded_rect(c, x0 - 8, y0 - 8, x0 + bw + 8, y0 + bh + 8, 26, fill=BOARD,
                     outline=BOARD_DARK, width=3)
        hidden = (self.anim[0], self.anim[1]) if self.anim else None
        for r in range(ROWS):
            for col in range(COLS):
                cx, cy = x0 + col * CELL + CELL / 2, y0 + r * CELL + CELL / 2
                c.create_oval(cx - R - 3, cy - R - 3, cx + R + 3, cy + R + 3,
                              fill=BOARD_DARK, outline="")
                c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=BG, outline="")
                p = g.board[r][col]
                if p != EMPTY and (r, col) != hidden:
                    self.draw_piece(cx, cy, p)

        # falling piece
        if self.anim:
            _, _, p, x, y = self.anim
            self.draw_piece(x, y, p)

        # highlight the winning four
        for r, col in g.winning_cells:
            cx, cy = x0 + col * CELL + CELL / 2, y0 + r * CELL + CELL / 2
            c.create_oval(cx - R - 4, cy - R - 4, cx + R + 4, cy + R + 4, outline="white", width=4)

    # ================= comparison window =================
    def compare(self):
        g = self.game
        if self.busy or g.is_terminal():
            return
        self.set_status("Comparing algorithms…")
        self.root.update_idletasks()
        rows = compare_algorithms(g, self.depth.get())
        self.turn_status()
        win = tk.Toplevel(self.root)
        win.title("Algorithm comparison")
        win.configure(bg=BG, padx=22, pady=18)
        win.resizable(False, False)
        tk.Label(win, text="Algorithm comparison", bg=BG, fg=TEXT,
                 font=(FONT, 15, "bold")).grid(row=0, column=0, columnspan=4, sticky="w")
        tk.Label(win, text=f"Same position  ·  search depth {self.depth.get()}", bg=BG, fg=MUTED,
                 font=(FONT, 9)).grid(row=1, column=0, columnspan=4, sticky="w", pady=(0, 12))
        for j, h in enumerate(("ALGORITHM", "MOVE", "NODES SEARCHED", "TIME")):
            tk.Label(win, text=h, bg=BG, fg=MUTED, font=(FONT, 8, "bold")).grid(
                row=2, column=j, sticky="w", padx=(0, 18))
        biggest = max(r[2] for r in rows)
        for i, (name, move, nodes, t) in enumerate(rows, start=3):
            tk.Label(win, text=name, bg=BG, fg=TEXT, font=(FONT, 10, "bold")).grid(
                row=i, column=0, sticky="w", padx=(0, 18), pady=6)
            tk.Label(win, text=f"Col {move}", bg=BG, fg=TEXT, font=(FONT, 10)).grid(
                row=i, column=1, sticky="w", padx=(0, 18))
            cell = tk.Frame(win, bg=BG)
            cell.grid(row=i, column=2, sticky="w", padx=(0, 18))
            bar = tk.Canvas(cell, width=120, height=10, bg=PANEL2, highlightthickness=0)
            bar.create_rectangle(0, 0, max(3, int(120 * nodes / biggest)), 10, fill=ACCENT, outline="")
            bar.pack(side="left")
            tk.Label(cell, text=f"{nodes:,}", bg=BG, fg=TEXT, font=(FONT, 10)).pack(side="left", padx=8)
            tk.Label(win, text=f"{t * 1000:.1f} ms", bg=BG, fg=TEXT, font=(FONT, 10)).grid(
                row=i, column=3, sticky="w")
        FlatButton(win, "Close", win.destroy, bg=ACCENT, hover=ACCENT_H).grid(
            row=3 + len(rows), column=0, columnspan=4, sticky="e", pady=(14, 0))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
