# Connect Four AI

Connect Four with a modern Tkinter interface and three AI opponents you can compare side by side: **Greedy Best-First**, **Minimax** and **Minimax with Alpha-Beta pruning**.

<p align="center">
  <img src="assets/board.svg" alt="Connect Four board: Yellow wins" width="420">
  <br>
  <sub>A real game played by the project's AIs: Greedy (red) against Minimax with Alpha-Beta at depth 5 (yellow).</sub>
</p>

## Features

- Three modes: **Human vs AI**, **AI vs AI** and **Human vs Human**
- Pick the algorithm for each side, and the search depth from 1 to 7
- Option to let the AI play first
- **Compare** button: runs all three algorithms on the current position and shows the move, nodes searched and time
- After every AI move, the panel shows the algorithm, column, nodes searched and time
- Falling-piece animation, hover preview, winning four highlighted, running scoreboard
- Clear error messages for invalid moves (full column, game over)

## Run it

Requires Python 3 with Tkinter. No other packages are needed.

```bash
git clone https://github.com/3bdelrahmanyasser/Connect-four-AI.git
cd Connect-four-AI
python main.py
```

Tkinter comes with the standard Python installer on Windows. On Debian or Ubuntu: `sudo apt install python3-tk`.

## The algorithms

| Algorithm | How it chooses a move |
| --------- | --------------------- |
| **Greedy Best-First** | Looks one move ahead and picks the position with the best heuristic score. No search tree. |
| **Minimax** | Searches to a fixed depth, assuming both players play their best, and scores the leaves with the heuristic. |
| **Minimax + Alpha-Beta** | The same search, but skips branches that cannot change the result. Columns are tried from the centre outward so cut-offs happen sooner. |

```mermaid
flowchart TD
    A[choose_move] --> B[Try each legal column, centre first]
    B --> C[play move]
    C --> D{Win, draw<br/>or depth 0?}
    D -- win or draw --> E[Return score]
    D -- depth 0 --> F[Heuristic evaluation]
    D -- no --> G[Opponent replies:<br/>recurse one level down]
    G --> D
    E --> H[undo move]
    F --> H
    H --> I{alpha >= beta?}
    I -- yes --> J[Prune remaining columns]
    I -- no --> B
    J --> K[Pick the best column]
    B --> K
```

### Heuristic

The board has 69 windows of four cells in a row (24 horizontal, 21 vertical and 24 diagonal). Each window is scored from the AI's point of view, and windows containing both colors are ignored.

| Window contents (for the AI) | Score |
| ---------------------------- | ----- |
| 3 own pieces and 1 empty     | +5    |
| 2 own pieces and 2 empty     | +2    |
| 3 opponent pieces and 1 empty | -6   |
| 2 opponent pieces and 2 empty | -2   |
| Each own piece in the centre column | +3 |
| Each opponent piece in the centre column | -3 |

A win scores 1,000,000, adjusted by the remaining depth so the AI prefers faster wins and slower losses.

### How much does pruning save?

Nodes searched from the same position (after the opening moves in columns 4, 4 and 3), measured with this code:

| Search depth | Minimax | Minimax + Alpha-Beta | Fewer nodes |
| ------------ | ------- | -------------------- | ----------- |
| 3            | 399     | 124                  | 3.2x        |
| 4            | 2,800   | 425                  | 6.6x        |
| 5            | 18,346  | 1,407                | 13.0x       |

Greedy searches 7 nodes at any depth, one per column. Use the **Compare** button in the app to run the same test on any position.

## Code structure

```mermaid
flowchart LR
    M[main.py<br/>Tkinter interface] --> A[ai.py<br/>search and heuristic]
    M --> G[game.py<br/>rules and state]
    A --> G
```

| File | Responsibility |
| ---- | -------------- |
| [`game.py`](game.py) | Board as a 6x7 grid, legal moves, `play` and `undo` (so the search needs no board copies), win and draw detection |
| [`ai.py`](ai.py) | `MinimaxAI` and `GreedyAI`, the heuristic, move ordering, `compare_algorithms` |
| [`main.py`](main.py) | The interface: drawing, animation, input, settings and the comparison window |

The rules (`game.py`) know nothing about the AI or the interface, which keeps each part easy to test and change.
