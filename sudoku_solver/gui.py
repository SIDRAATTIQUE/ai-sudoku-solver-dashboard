"""
gui.py - Complete Tkinter GUI for the AI Sudoku Solver.
Provides: main grid, algorithm/difficulty selection, performance panel,
comparison dashboard, competitive mode, and step-by-step animation.
"""

import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import threading
import copy
import time

from generator import generate_puzzle, get_fallback_puzzle
from backtracking import BacktrackingSolver
from informed import InformedSolver
from local_search import SimulatedAnnealingSolver
from forward_checking import ForwardCheckingSolver
from dashboard import Dashboard, ALGORITHMS, DIFFICULTIES

# ============================================================
# Color palette
# ============================================================
BG          = "#1e1e2e"
PANEL_BG    = "#2a2a3d"
ACCENT      = "#7c5cbf"
ACCENT2     = "#5cb8bf"
TEXT        = "#e0e0f0"
TEXT_DIM    = "#8888aa"
CELL_EMPTY  = "#2e2e44"
CELL_FIXED  = "#1a1a2e"
CELL_SOLVED = "#1e3a2e"
CELL_ACTIVE = "#3a2e50"
CELL_ERR    = "#3a1e1e"
FG_FIXED    = "#c0c0e0"
FG_SOLVED   = "#66ffaa"
FG_USER     = "#7ec8e3"
FG_ACTIVE   = "#ffcc55"
BORDER_BOX  = "#7c5cbf"
BORDER_CELL = "#3a3a55"
GREEN       = "#44cc88"
RED         = "#cc4444"
YELLOW      = "#cccc44"
GRAY        = "#555577"


def _solver_class(name):
    """Map algorithm display name to solver class."""
    mapping = {
        "Backtracking": BacktrackingSolver,
        "Informed (AC-3+MRV)": InformedSolver,
        "Simulated Annealing": SimulatedAnnealingSolver,
        "Forward Checking": ForwardCheckingSolver,
    }
    return mapping[name]


# ============================================================
# Main Application Window
# ============================================================

class SudokuApp(tk.Tk):
    """Root application window."""

    def __init__(self):
        super().__init__()
        self.title("AI Sudoku Solver — Multi-Strategy Evaluation Tool")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.minsize(900, 680)

        # State
        self.puzzle   = [[0]*9 for _ in range(9)]
        self.solution = [[0]*9 for _ in range(9)]
        self.fixed    = set()   # (row, col) of pre-filled cells
        self.metrics  = {}

        # Step-by-step state
        self.step_states     = []
        self.step_index      = 0
        self.step_playing    = False
        self.step_speed      = 100   # ms between steps

        self._build_ui()
        self._load_puzzle("Easy")

    # ------------------------------------------------------------------ #
    # UI Construction
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        # Top bar
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(top, text="🧩 AI Sudoku Solver",
                 bg=BG, fg=ACCENT, font=("Helvetica", 20, "bold")).pack(side="left")
        tk.Label(top, text="Multi-Strategy Evaluation Tool",
                 bg=BG, fg=TEXT_DIM, font=("Helvetica", 11)).pack(side="left", padx=12)

        # Main body
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=4)

        # Left: grid + controls
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)

        self._build_grid(left)
        self._build_controls(left)
        self._build_step_controls(left)

        # Right: side panel
        right = tk.Frame(body, bg=PANEL_BG, bd=0)
        right.pack(side="right", fill="y", padx=(10, 0))
        self._build_side_panel(right)

    def _build_grid(self, parent):
        """Build the 9x9 Sudoku Entry grid."""
        outer = tk.Frame(parent, bg=BORDER_BOX, bd=3, relief="solid")
        outer.pack(pady=(4, 8))

        self.cells = []
        self._cell_vars = []
        for r in range(9):
            row_cells = []
            row_vars  = []
            for c in range(9):
                var = tk.StringVar()
                var.trace_add("write", lambda *a, row=r, col=c: self._on_cell_edit(row, col))

                pad_left  = 3 if c in (3, 6) else 1
                pad_top   = 3 if r in (3, 6) else 1

                entry = tk.Entry(
                    outer, textvariable=var, width=2,
                    font=("Helvetica", 18, "bold"),
                    justify="center", bd=0, relief="flat",
                    bg=CELL_EMPTY, fg=FG_USER,
                    insertbackground=FG_USER,
                    selectbackground=ACCENT,
                    highlightthickness=1,
                    highlightbackground=BORDER_CELL,
                    highlightcolor=ACCENT,
                )
                entry.grid(row=r, column=c,
                           padx=(pad_left, 1), pady=(pad_top, 1),
                           ipadx=6, ipady=6)
                entry.bind("<FocusIn>",
                           lambda e, rr=r, cc=c: self._on_focus(rr, cc))
                entry.bind("<Key>", self._validate_key)

                row_cells.append(entry)
                row_vars.append(var)
            self.cells.append(row_cells)
            self._cell_vars.append(row_vars)

    def _build_controls(self, parent):
        """Difficulty, algorithm selectors and action buttons."""
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="x", pady=4)

        # Row 1: difficulty + algorithm
        row1 = tk.Frame(frame, bg=BG)
        row1.pack(fill="x", pady=2)

        tk.Label(row1, text="Difficulty:", bg=BG, fg=TEXT,
                 font=("Helvetica", 10, "bold")).pack(side="left", padx=(0, 4))
        self.diff_var = tk.StringVar(value="Easy")
        diff_menu = ttk.Combobox(row1, textvariable=self.diff_var, width=10,
                                 values=DIFFICULTIES, state="readonly")
        diff_menu.pack(side="left", padx=(0, 16))

        tk.Label(row1, text="Algorithm:", bg=BG, fg=TEXT,
                 font=("Helvetica", 10, "bold")).pack(side="left", padx=(0, 4))
        self.algo_var = tk.StringVar(value="Informed (AC-3+MRV)")
        algo_names = [a[0] for a in ALGORITHMS]
        algo_menu = ttk.Combobox(row1, textvariable=self.algo_var, width=22,
                                 values=algo_names, state="readonly")
        algo_menu.pack(side="left")

        # Row 2: buttons
        row2 = tk.Frame(frame, bg=BG)
        row2.pack(fill="x", pady=4)

        btn_style = dict(bg=ACCENT, fg="white", font=("Helvetica", 10, "bold"),
                         relief="flat", cursor="hand2", padx=10, pady=5)

        tk.Button(row2, text="▶  Solve",
                  command=self._solve, **btn_style).pack(side="left", padx=2)
        tk.Button(row2, text="↺  New Puzzle",
                  command=self._new_puzzle,
                  bg=ACCENT2, fg="white",
                  font=("Helvetica", 10, "bold"),
                  relief="flat", cursor="hand2",
                  padx=10, pady=5).pack(side="left", padx=2)
        tk.Button(row2, text="✕  Clear",
                  command=self._clear_solution,
                  bg="#555577", fg="white",
                  font=("Helvetica", 10, "bold"),
                  relief="flat", cursor="hand2",
                  padx=10, pady=5).pack(side="left", padx=2)
        tk.Button(row2, text="⚡ Compare All",
                  command=self._open_dashboard,
                  bg="#886622", fg="white",
                  font=("Helvetica", 10, "bold"),
                  relief="flat", cursor="hand2",
                  padx=10, pady=5).pack(side="left", padx=2)
        tk.Button(row2, text="🏁 Race Mode",
                  command=self._open_race,
                  bg="#225566", fg="white",
                  font=("Helvetica", 10, "bold"),
                  relief="flat", cursor="hand2",
                  padx=10, pady=5).pack(side="left", padx=2)

    def _build_step_controls(self, parent):
        """Step-by-step animation controls."""
        frame = tk.LabelFrame(parent, text=" Step-by-Step Mode ",
                              bg=BG, fg=TEXT_DIM,
                              font=("Helvetica", 9), bd=1)
        frame.pack(fill="x", pady=(4, 0))

        row = tk.Frame(frame, bg=BG)
        row.pack(fill="x", padx=6, pady=4)

        btn_s = dict(bg=PANEL_BG, fg=TEXT, font=("Helvetica", 9),
                     relief="flat", cursor="hand2", padx=8, pady=3)

        tk.Button(row, text="⟨⟨ Start",
                  command=self._step_start, **btn_s).pack(side="left", padx=2)
        tk.Button(row, text="⟨ Prev",
                  command=self._step_prev, **btn_s).pack(side="left", padx=2)
        self.step_play_btn = tk.Button(row, text="▶ Play",
                                       command=self._step_toggle_play, **btn_s)
        self.step_play_btn.pack(side="left", padx=2)
        tk.Button(row, text="Next ⟩",
                  command=self._step_next, **btn_s).pack(side="left", padx=2)
        tk.Button(row, text="End ⟩⟩",
                  command=self._step_end, **btn_s).pack(side="left", padx=2)
        tk.Button(row, text="⟳ Record",
                  command=self._step_record,
                  bg=ACCENT, fg="white",
                  font=("Helvetica", 9), relief="flat",
                  cursor="hand2", padx=8, pady=3).pack(side="left", padx=8)

        speed_row = tk.Frame(frame, bg=BG)
        speed_row.pack(fill="x", padx=6, pady=(0, 4))
        tk.Label(speed_row, text="Speed:", bg=BG, fg=TEXT_DIM,
                 font=("Helvetica", 9)).pack(side="left")
        self.speed_slider = tk.Scale(speed_row, from_=10, to=500,
                                     orient="horizontal", bg=BG, fg=TEXT,
                                     troughcolor=PANEL_BG, highlightthickness=0,
                                     length=150, showvalue=False,
                                     command=self._speed_changed)
        self.speed_slider.set(100)
        self.speed_slider.pack(side="left", padx=4)

        self.step_label = tk.Label(speed_row, text="Step 0 / 0",
                                   bg=BG, fg=TEXT_DIM, font=("Helvetica", 9))
        self.step_label.pack(side="left", padx=8)

    def _build_side_panel(self, parent):
        """Performance metrics panel."""
        tk.Label(parent, text="Performance", bg=PANEL_BG, fg=ACCENT,
                 font=("Helvetica", 13, "bold")).pack(pady=(14, 4), padx=16)

        self.perf_vars = {}
        metrics = [
            ("Algorithm",       "algo"),
            ("Status",          "status"),
            ("Time (ms)",       "time_ms"),
            ("Nodes Explored",  "nodes_explored"),
            ("Backtracks",      "backtracks"),
        ]
        for label, key in metrics:
            row = tk.Frame(parent, bg=PANEL_BG)
            row.pack(fill="x", padx=16, pady=2)
            tk.Label(row, text=label + ":", bg=PANEL_BG, fg=TEXT_DIM,
                     font=("Helvetica", 9), width=16, anchor="w").pack(side="left")
            var = tk.StringVar(value="—")
            tk.Label(row, textvariable=var, bg=PANEL_BG, fg=TEXT,
                     font=("Helvetica", 9, "bold")).pack(side="left")
            self.perf_vars[key] = var

        ttk.Separator(parent, orient="horizontal").pack(fill="x", padx=16, pady=10)

        # Legend
        tk.Label(parent, text="Legend", bg=PANEL_BG, fg=ACCENT,
                 font=("Helvetica", 11, "bold")).pack(pady=(0, 4))
        legends = [
            (CELL_FIXED,  FG_FIXED,  "Fixed (given)"),
            (CELL_SOLVED, FG_SOLVED, "Solved by AI"),
            (CELL_EMPTY,  FG_USER,   "User input"),
            (CELL_ACTIVE, FG_ACTIVE, "Active (step)"),
        ]
        for bg, fg, text in legends:
            row = tk.Frame(parent, bg=PANEL_BG)
            row.pack(fill="x", padx=16, pady=1)
            swatch = tk.Label(row, text=" ", bg=bg, width=2)
            swatch.pack(side="left", padx=(0, 6))
            tk.Label(row, text=text, bg=PANEL_BG, fg=TEXT_DIM,
                     font=("Helvetica", 9)).pack(side="left")

        # Status bar at bottom of panel
        self.status_var = tk.StringVar(value="Ready. Load a puzzle and solve!")
        tk.Label(parent, textvariable=self.status_var,
                 bg=PANEL_BG, fg=ACCENT2, font=("Helvetica", 9, "italic"),
                 wraplength=200, justify="left").pack(pady=16, padx=16)

    # ------------------------------------------------------------------ #
    # Puzzle Loading
    # ------------------------------------------------------------------ #

    def _load_puzzle(self, difficulty):
        """Load a fallback puzzle for the given difficulty."""
        self.step_playing = False
        self.step_states = []
        self.step_index  = 0
        puzzle, solution = get_fallback_puzzle(difficulty)
        self._set_puzzle(puzzle, solution)

    def _set_puzzle(self, puzzle, solution):
        self.puzzle   = puzzle
        self.solution = solution
        self.fixed    = {(r, c) for r in range(9) for c in range(9)
                         if puzzle[r][c] != 0}
        self._render_puzzle()
        self._clear_metrics()

    def _render_puzzle(self):
        """Display the current puzzle in the grid."""
        for r in range(9):
            for c in range(9):
                val = self.puzzle[r][c]
                entry = self.cells[r][c]
                entry.config(state="normal")
                self._cell_vars[r][c].trace_info()   # suppress trace
                entry.delete(0, "end")
                if val != 0:
                    entry.insert(0, str(val))
                    entry.config(bg=CELL_FIXED, fg=FG_FIXED, state="disabled",
                                 disabledbackground=CELL_FIXED,
                                 disabledforeground=FG_FIXED)
                else:
                    entry.config(bg=CELL_EMPTY, fg=FG_USER, state="normal")

    # ------------------------------------------------------------------ #
    # Control actions
    # ------------------------------------------------------------------ #

    def _new_puzzle(self):
        diff = self.diff_var.get()
        self.status_var.set(f"Generating {diff} puzzle…")
        self.update()

        def gen():
            try:
                puzzle, solution = generate_puzzle(diff)
            except Exception:
                puzzle, solution = get_fallback_puzzle(diff)
            self.after(0, lambda: self._set_puzzle(puzzle, solution))
            self.after(0, lambda: self.status_var.set(f"{diff} puzzle loaded."))

        threading.Thread(target=gen, daemon=True).start()

    def _solve(self):
        """Run the selected algorithm in a background thread."""
        puzzle = self._read_grid()
        algo_name = self.algo_var.get()
        AlgoClass = _solver_class(algo_name)

        self.status_var.set(f"Solving with {algo_name}…")
        self._clear_metrics()
        self.update()

        def run():
            solver = AlgoClass()
            result, metrics = solver.solve(copy.deepcopy(puzzle), timeout=30)
            self.after(0, lambda: self._on_solved(result, metrics))

        threading.Thread(target=run, daemon=True).start()

    def _on_solved(self, result, metrics):
        """Called on the main thread after solving finishes."""
        self.metrics = metrics
        if result:
            self._render_solution(result)
            self.status_var.set("✔ Solved!")
        else:
            self.status_var.set("✘ Could not solve within timeout.")
            messagebox.showwarning("Unsolvable",
                                   "The algorithm could not solve this puzzle within 30 s.\n"
                                   "Try a different algorithm or difficulty.")
        self._update_metrics(metrics)

    def _clear_solution(self):
        """Remove solved cells, keeping fixed cells."""
        self.step_playing = False
        self.step_states  = []
        for r in range(9):
            for c in range(9):
                if (r, c) not in self.fixed:
                    self.cells[r][c].config(bg=CELL_EMPTY, fg=FG_USER, state="normal")
                    self.cells[r][c].delete(0, "end")
        self._clear_metrics()
        self.status_var.set("Cleared. Ready to solve.")

    # ------------------------------------------------------------------ #
    # Grid rendering helpers
    # ------------------------------------------------------------------ #

    def _render_solution(self, grid):
        for r in range(9):
            for c in range(9):
                if (r, c) not in self.fixed:
                    val = grid[r][c]
                    entry = self.cells[r][c]
                    entry.config(state="normal")
                    entry.delete(0, "end")
                    if val != 0:
                        entry.insert(0, str(val))
                    entry.config(bg=CELL_SOLVED, fg=FG_SOLVED, state="disabled",
                                 disabledbackground=CELL_SOLVED,
                                 disabledforeground=FG_SOLVED)

    def _render_step_grid(self, grid, active_cell=None):
        for r in range(9):
            for c in range(9):
                entry = self.cells[r][c]
                val   = grid[r][c]
                if (r, c) == active_cell:
                    bg, fg = CELL_ACTIVE, FG_ACTIVE
                elif (r, c) in self.fixed:
                    bg, fg = CELL_FIXED, FG_FIXED
                elif val != 0:
                    bg, fg = CELL_SOLVED, FG_SOLVED
                else:
                    bg, fg = CELL_EMPTY, TEXT_DIM

                entry.config(state="normal")
                entry.delete(0, "end")
                if val != 0:
                    entry.insert(0, str(val))
                entry.config(bg=bg, fg=fg,
                             disabledbackground=bg, disabledforeground=fg,
                             state="disabled")

    def _read_grid(self):
        """Read current grid state from Entry widgets."""
        grid = [[0]*9 for _ in range(9)]
        for r in range(9):
            for c in range(9):
                text = self.cells[r][c].get().strip()
                if text.isdigit() and 1 <= int(text) <= 9:
                    grid[r][c] = int(text)
        return grid

    # ------------------------------------------------------------------ #
    # Cell interaction
    # ------------------------------------------------------------------ #

    def _on_cell_edit(self, row, col):
        pass   # validation handled in _validate_key

    def _on_focus(self, row, col):
        if (row, col) not in self.fixed:
            self.cells[row][col].config(bg=CELL_ACTIVE)

    def _validate_key(self, event):
        widget = event.widget
        if event.keysym in ("BackSpace", "Delete", "Tab", "Return",
                             "Left", "Right", "Up", "Down"):
            return
        if event.char and event.char in "123456789":
            widget.delete(0, "end")
            return
        # Block everything else
        return "break"

    # ------------------------------------------------------------------ #
    # Metrics panel
    # ------------------------------------------------------------------ #

    def _update_metrics(self, metrics):
        self.perf_vars["algo"].set(metrics.get("algorithm", "—"))
        status = "✔ Solved" if metrics.get("solved") else "✘ Failed"
        self.perf_vars["status"].set(status)
        self.perf_vars["time_ms"].set(str(metrics.get("time_ms", "—")))
        self.perf_vars["nodes_explored"].set(str(metrics.get("nodes_explored", "—")))
        self.perf_vars["backtracks"].set(str(metrics.get("backtracks", "—")))

    def _clear_metrics(self):
        for v in self.perf_vars.values():
            v.set("—")

    # ------------------------------------------------------------------ #
    # Step-by-step recording
    # ------------------------------------------------------------------ #

    def _step_record(self):
        """Run the selected algorithm while capturing intermediate states."""
        puzzle = self._read_grid()
        algo_name = self.algo_var.get()

        self.step_states  = []
        self.step_index   = 0
        self.step_playing = False
        self.step_play_btn.config(text="▶ Play")
        self.step_label.config(text="Recording…")
        self.status_var.set(f"Recording steps for {algo_name}…")
        self.update()

        def capture_backtrack(grid_ref):
            """Instrument a backtracking-style solver to record states."""
            states = []
            work = copy.deepcopy(puzzle)

            # We'll run a lightweight instrumented solver inline
            fixed_set = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}

            def is_valid(g, row, col, num):
                if num in g[row]: return False
                if num in [g[r][col] for r in range(9)]: return False
                br, bc = (row//3)*3, (col//3)*3
                for rr in range(br, br+3):
                    for cc in range(bc, bc+3):
                        if g[rr][cc] == num: return False
                return True

            def find_empty(g):
                for rr in range(9):
                    for cc in range(9):
                        if g[rr][cc] == 0: return rr, cc
                return None

            def bt(g, depth=0):
                if len(states) > 3000: return True   # cap recording
                pos = find_empty(g)
                if pos is None:
                    states.append((copy.deepcopy(g), None))
                    return True
                row, col = pos
                states.append((copy.deepcopy(g), (row, col)))
                for num in range(1, 10):
                    if is_valid(g, row, col, num):
                        g[row][col] = num
                        if bt(g, depth+1):
                            return True
                        g[row][col] = 0
                return False

            bt(work)
            return states

        def run():
            states = capture_backtrack(puzzle)
            self.after(0, lambda: self._step_loaded(states))

        threading.Thread(target=run, daemon=True).start()

    def _step_loaded(self, states):
        self.step_states = states
        self.step_index  = 0
        total = len(states)
        self.step_label.config(text=f"Step 1 / {total}")
        self.status_var.set(f"Recorded {total} steps. Use controls to navigate.")
        if states:
            grid, cell = states[0]
            self._render_step_grid(grid, cell)

    def _step_show(self, idx):
        if not self.step_states: return
        idx = max(0, min(idx, len(self.step_states) - 1))
        self.step_index = idx
        grid, cell = self.step_states[idx]
        self._render_step_grid(grid, cell)
        self.step_label.config(text=f"Step {idx+1} / {len(self.step_states)}")

    def _step_start(self):
        self.step_playing = False
        self.step_play_btn.config(text="▶ Play")
        self._step_show(0)

    def _step_end(self):
        self.step_playing = False
        self.step_play_btn.config(text="▶ Play")
        self._step_show(len(self.step_states) - 1)

    def _step_next(self):
        self._step_show(self.step_index + 1)

    def _step_prev(self):
        self._step_show(self.step_index - 1)

    def _step_toggle_play(self):
        if not self.step_states:
            messagebox.showinfo("No Steps", "Click '⟳ Record' first.")
            return
        self.step_playing = not self.step_playing
        self.step_play_btn.config(text="⏸ Pause" if self.step_playing else "▶ Play")
        if self.step_playing:
            self._step_autoplay()

    def _step_autoplay(self):
        if not self.step_playing: return
        if self.step_index >= len(self.step_states) - 1:
            self.step_playing = False
            self.step_play_btn.config(text="▶ Play")
            return
        self._step_next()
        self.after(self.step_speed, self._step_autoplay)

    def _speed_changed(self, val):
        # slider 10→500; map to delay 500→10 ms (inverted)
        self.step_speed = 510 - int(val)

    # ------------------------------------------------------------------ #
    # Open sub-windows
    # ------------------------------------------------------------------ #

    def _open_dashboard(self):
        DashboardWindow(self, self._read_grid())

    def _open_race(self):
        RaceWindow(self, self._read_grid())


# ============================================================
# Dashboard Window
# ============================================================

class DashboardWindow(tk.Toplevel):
    """Comparison dashboard: all algorithms × all difficulties."""

    def __init__(self, parent, puzzle):
        super().__init__(parent)
        self.title("Performance Dashboard — All Algorithms × All Difficulties")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.geometry("900x600")

        self.dash    = Dashboard()
        self.puzzle  = puzzle
        self.metric  = tk.StringVar(value="time_ms")

        self._build_ui()
        self._run()

    def _build_ui(self):
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=16, pady=10)
        tk.Label(top, text="⚡ Performance Dashboard",
                 bg=BG, fg=ACCENT, font=("Helvetica", 16, "bold")).pack(side="left")

        metric_frame = tk.Frame(top, bg=BG)
        metric_frame.pack(side="right")
        tk.Label(metric_frame, text="Metric:", bg=BG, fg=TEXT,
                 font=("Helvetica", 10)).pack(side="left", padx=(0, 4))
        for label, val in [("Time (ms)", "time_ms"),
                            ("Nodes", "nodes_explored"),
                            ("Backtracks", "backtracks")]:
            tk.Radiobutton(metric_frame, text=label, variable=self.metric,
                           value=val, bg=BG, fg=TEXT, selectcolor=ACCENT,
                           activebackground=BG, activeforeground=TEXT,
                           command=self._refresh_table).pack(side="left", padx=4)

        # Progress
        self.progress_var = tk.StringVar(value="Running… 0 / 16")
        tk.Label(self, textvariable=self.progress_var,
                 bg=BG, fg=TEXT_DIM, font=("Helvetica", 10)).pack()

        # Table frame
        self.table_frame = tk.Frame(self, bg=BG)
        self.table_frame.pack(fill="both", expand=True, padx=16, pady=8)

        # Chart canvas
        self.canvas = tk.Canvas(self, bg=PANEL_BG, height=180,
                                highlightthickness=0)
        self.canvas.pack(fill="x", padx=16, pady=(0, 12))

        # Summary text
        self.summary_text = tk.Text(self, bg=PANEL_BG, fg=TEXT,
                                    font=("Courier", 9), height=8)
        self.summary_text.pack(fill="x", padx=16, pady=(0, 12))

    def _run(self):
        self.dash.run_all_async(
            progress_callback=lambda d, t: self.after(0, lambda: self.progress_var.set(
                f"Running… {d} / {t}")),
            done_callback=lambda r: self.after(0, self._on_done)
        )

    def _on_done(self):
        self.progress_var.set("Complete!")
        self._refresh_table()
        self._draw_chart()
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("end", self.dash.summary_text())

    def _refresh_table(self):
        for w in self.table_frame.winfo_children():
            w.destroy()

        metric = self.metric.get()
        algo_names = [a[0] for a in ALGORITHMS]

        # Header row
        tk.Label(self.table_frame, text="", bg=BG, fg=TEXT,
                 width=12, font=("Helvetica", 9, "bold")).grid(row=0, column=0)
        for j, aname in enumerate(algo_names):
            short = aname.replace("Informed (AC-3+MRV)", "AC-3+MRV")
            tk.Label(self.table_frame, text=short, bg=BG, fg=ACCENT,
                     font=("Helvetica", 9, "bold"),
                     width=16).grid(row=0, column=j+1, padx=2, pady=2)

        matrix = self.dash.get_metric_matrix(metric)

        for i, diff in enumerate(DIFFICULTIES):
            tk.Label(self.table_frame, text=diff, bg=BG, fg=ACCENT2,
                     font=("Helvetica", 9, "bold"),
                     width=12, anchor="w").grid(row=i+1, column=0)

            row_vals = [v for v in matrix[i] if v is not None]
            best_val = min(row_vals) if row_vals else None
            worst_val = max(row_vals) if len(row_vals) > 1 else None

            for j, val in enumerate(matrix[i]):
                if val is None:
                    bg, fg, txt = RED, "white", "FAILED"
                elif val == best_val:
                    bg, fg, txt = GREEN, "black", str(val)
                elif val == worst_val:
                    bg, fg, txt = RED, "white", str(val)
                else:
                    bg, fg, txt = PANEL_BG, TEXT, str(val)

                tk.Label(self.table_frame, text=txt, bg=bg, fg=fg,
                         font=("Helvetica", 9), width=16,
                         relief="flat", bd=0).grid(row=i+1, column=j+1,
                                                   padx=2, pady=2)

    def _draw_chart(self):
        """Draw bar charts for time_ms using tk.Canvas."""
        self.canvas.delete("all")
        metric = self.metric.get()
        matrix = self.dash.get_metric_matrix(metric)
        algo_names = [a[0] for a in ALGORITHMS]
        colors = [ACCENT, ACCENT2, "#cc8844", "#44aacc"]

        W = self.canvas.winfo_width() or 860
        H = 180
        MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 50, 20, 20, 40

        chart_w = W - MARGIN_L - MARGIN_R
        chart_h = H - MARGIN_T - MARGIN_B

        # Gather all values for scaling
        all_vals = [v for row in matrix for v in row if v is not None and v > 0]
        if not all_vals:
            return
        max_val = max(all_vals)

        n_groups = len(DIFFICULTIES)
        n_bars   = len(ALGORITHMS)
        group_w  = chart_w / n_groups
        bar_w    = group_w / (n_bars + 1)

        # Axes
        self.canvas.create_line(MARGIN_L, MARGIN_T,
                                MARGIN_L, MARGIN_T + chart_h,
                                fill=TEXT_DIM, width=1)
        self.canvas.create_line(MARGIN_L, MARGIN_T + chart_h,
                                MARGIN_L + chart_w, MARGIN_T + chart_h,
                                fill=TEXT_DIM, width=1)

        for i, diff in enumerate(DIFFICULTIES):
            for j, val in enumerate(matrix[i]):
                if val is None or val == 0:
                    continue
                x0 = MARGIN_L + i * group_w + j * bar_w + bar_w * 0.5
                bar_h = (val / max_val) * chart_h
                y0 = MARGIN_T + chart_h - bar_h
                y1 = MARGIN_T + chart_h

                self.canvas.create_rectangle(x0, y0, x0 + bar_w * 0.85, y1,
                                             fill=colors[j], outline="")

            # X label
            xc = MARGIN_L + i * group_w + group_w / 2
            self.canvas.create_text(xc, MARGIN_T + chart_h + 14,
                                    text=diff, fill=TEXT_DIM,
                                    font=("Helvetica", 8))

        # Legend
        lx = MARGIN_L + chart_w - 170
        for j, aname in enumerate(algo_names):
            short = aname.replace("Informed (AC-3+MRV)", "AC-3+MRV")
            self.canvas.create_rectangle(lx, MARGIN_T + j*14,
                                         lx + 10, MARGIN_T + j*14 + 10,
                                         fill=colors[j], outline="")
            self.canvas.create_text(lx + 14, MARGIN_T + j*14 + 5,
                                    text=short, fill=TEXT_DIM,
                                    font=("Helvetica", 8), anchor="w")


# ============================================================
# Race / Competitive Mode Window
# ============================================================

class RaceWindow(tk.Toplevel):
    """Two AI agents race to solve the same puzzle."""

    def __init__(self, parent, puzzle):
        super().__init__(parent)
        self.title("🏁 Competitive Race Mode")
        self.configure(bg=BG)
        self.geometry("700x480")
        self.resizable(False, False)

        self.puzzle = puzzle
        self.algo_a = tk.StringVar(value="Backtracking")
        self.algo_b = tk.StringVar(value="Informed (AC-3+MRV)")
        self.results_a = None
        self.results_b = None

        self._build_ui()

    def _build_ui(self):
        tk.Label(self, text="🏁  Algorithm Race",
                 bg=BG, fg=ACCENT, font=("Helvetica", 16, "bold")).pack(pady=14)

        sel = tk.Frame(self, bg=BG)
        sel.pack()

        algo_names = [a[0] for a in ALGORITHMS]

        tk.Label(sel, text="Agent A:", bg=BG, fg=TEXT,
                 font=("Helvetica", 11, "bold")).grid(row=0, column=0, padx=8)
        ttk.Combobox(sel, textvariable=self.algo_a, values=algo_names,
                     width=24, state="readonly").grid(row=0, column=1, padx=8)

        tk.Label(sel, text="Agent B:", bg=BG, fg=TEXT,
                 font=("Helvetica", 11, "bold")).grid(row=0, column=2, padx=8)
        ttk.Combobox(sel, textvariable=self.algo_b, values=algo_names,
                     width=24, state="readonly").grid(row=0, column=3, padx=8)

        tk.Button(self, text="▶  START RACE",
                  command=self._start_race,
                  bg=GREEN, fg="black",
                  font=("Helvetica", 12, "bold"),
                  relief="flat", cursor="hand2",
                  padx=20, pady=8).pack(pady=14)

        # Progress bars
        pb_frame = tk.Frame(self, bg=BG)
        pb_frame.pack(fill="x", padx=40)

        tk.Label(pb_frame, text="Agent A:", bg=BG, fg=ACCENT,
                 font=("Helvetica", 10, "bold"), width=10).grid(row=0, column=0, pady=6)
        self.bar_a = ttk.Progressbar(pb_frame, length=400, mode="indeterminate")
        self.bar_a.grid(row=0, column=1, pady=6, padx=8)
        self.label_a = tk.Label(pb_frame, text="Waiting…", bg=BG, fg=TEXT_DIM,
                                font=("Helvetica", 9), width=20)
        self.label_a.grid(row=0, column=2)

        tk.Label(pb_frame, text="Agent B:", bg=BG, fg=ACCENT2,
                 font=("Helvetica", 10, "bold"), width=10).grid(row=1, column=0, pady=6)
        self.bar_b = ttk.Progressbar(pb_frame, length=400, mode="indeterminate")
        self.bar_b.grid(row=1, column=1, pady=6, padx=8)
        self.label_b = tk.Label(pb_frame, text="Waiting…", bg=BG, fg=TEXT_DIM,
                                font=("Helvetica", 9), width=20)
        self.label_b.grid(row=1, column=2)

        # Winner banner
        self.winner_var = tk.StringVar(value="")
        self.winner_label = tk.Label(self, textvariable=self.winner_var,
                                     bg=BG, fg=YELLOW,
                                     font=("Helvetica", 18, "bold"))
        self.winner_label.pack(pady=12)

        # Detail
        self.detail_frame = tk.Frame(self, bg=BG)
        self.detail_frame.pack(fill="x", padx=40)

    def _start_race(self):
        self.winner_var.set("")
        for w in self.detail_frame.winfo_children():
            w.destroy()
        self.label_a.config(text="Running…")
        self.label_b.config(text="Running…")
        self.bar_a.start(12)
        self.bar_b.start(12)
        self.results_a = None
        self.results_b = None

        def run_a():
            AlgoA = _solver_class(self.algo_a.get())
            _, metrics = AlgoA().solve(copy.deepcopy(self.puzzle), timeout=30)
            self.after(0, lambda: self._agent_done("A", metrics))

        def run_b():
            AlgoB = _solver_class(self.algo_b.get())
            _, metrics = AlgoB().solve(copy.deepcopy(self.puzzle), timeout=30)
            self.after(0, lambda: self._agent_done("B", metrics))

        threading.Thread(target=run_a, daemon=True).start()
        threading.Thread(target=run_b, daemon=True).start()

    def _agent_done(self, agent, metrics):
        if agent == "A":
            self.results_a = metrics
            self.bar_a.stop()
            status = "✔ Solved" if metrics.get("solved") else "✘ Failed"
            self.label_a.config(text=f"{status} in {metrics.get('time_ms','?')} ms")
        else:
            self.results_b = metrics
            self.bar_b.stop()
            status = "✔ Solved" if metrics.get("solved") else "✘ Failed"
            self.label_b.config(text=f"{status} in {metrics.get('time_ms','?')} ms")

        if self.results_a is not None and self.results_b is not None:
            self._announce_winner()

    def _announce_winner(self):
        a, b = self.results_a, self.results_b
        name_a = self.algo_a.get()
        name_b = self.algo_b.get()

        a_ok = a.get("solved")
        b_ok = b.get("solved")

        if a_ok and b_ok:
            if a.get("time_ms", 999999) <= b.get("time_ms", 999999):
                winner = f"🏆  {name_a} WINS!"
                reason = (f"{name_a} solved in {a.get('time_ms')} ms vs "
                          f"{b.get('time_ms')} ms — faster by "
                          f"{round(b.get('time_ms',0) - a.get('time_ms',0), 2)} ms.")
            else:
                winner = f"🏆  {name_b} WINS!"
                reason = (f"{name_b} solved in {b.get('time_ms')} ms vs "
                          f"{a.get('time_ms')} ms — faster by "
                          f"{round(a.get('time_ms',0) - b.get('time_ms',0), 2)} ms.")
        elif a_ok:
            winner = f"🏆  {name_a} WINS! (only solver)"
            reason = f"{name_b} could not solve the puzzle."
        elif b_ok:
            winner = f"🏆  {name_b} WINS! (only solver)"
            reason = f"{name_a} could not solve the puzzle."
        else:
            winner = "⚠  Both agents failed."
            reason = "Neither algorithm solved this puzzle within 30 seconds."

        self.winner_var.set(winner)

        # Comparison table
        headers = ["Metric", name_a[:20], name_b[:20]]
        rows = [
            ("Solved",   "✔" if a_ok else "✘",   "✔" if b_ok else "✘"),
            ("Time (ms)",a.get("time_ms","?"),    b.get("time_ms","?")),
            ("Nodes",    a.get("nodes_explored","?"), b.get("nodes_explored","?")),
            ("Backtracks",a.get("backtracks","?"),b.get("backtracks","?")),
        ]
        for j, h in enumerate(headers):
            tk.Label(self.detail_frame, text=h, bg=BG, fg=ACCENT,
                     font=("Helvetica", 9, "bold"), width=20).grid(row=0, column=j, padx=4)
        for i, (label, va, vb) in enumerate(rows):
            tk.Label(self.detail_frame, text=label, bg=BG, fg=TEXT_DIM,
                     font=("Helvetica", 9), width=20).grid(row=i+1, column=0)
            tk.Label(self.detail_frame, text=str(va), bg=BG, fg=TEXT,
                     font=("Helvetica", 9), width=20).grid(row=i+1, column=1)
            tk.Label(self.detail_frame, text=str(vb), bg=BG, fg=TEXT,
                     font=("Helvetica", 9), width=20).grid(row=i+1, column=2)

        tk.Label(self.detail_frame, text=reason, bg=BG, fg=TEXT_DIM,
                 font=("Helvetica", 9, "italic"),
                 wraplength=600).grid(row=6, column=0, columnspan=3, pady=8)
