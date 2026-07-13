"""
dashboard.py - Performance Dashboard.
Collects metrics for all four algorithms across all difficulty levels
and provides data for rendering comparison tables and bar charts.
"""

import copy
import threading

from backtracking import BacktrackingSolver
from informed import InformedSolver
from local_search import SimulatedAnnealingSolver
from forward_checking import ForwardCheckingSolver
from generator import get_fallback_puzzle


ALGORITHMS = [
    ("Backtracking",         BacktrackingSolver),
    ("Informed (AC-3+MRV)", InformedSolver),
    ("Simulated Annealing",  SimulatedAnnealingSolver),
    ("Forward Checking",     ForwardCheckingSolver),
]

DIFFICULTIES = ["Easy", "Medium", "Hard", "Expert"]


class Dashboard:
    """
    Runs all four algorithms on all four difficulty levels and stores
    the resulting metrics for display.
    """

    def __init__(self):
        self.results = {}   # {(difficulty, algo_name): metrics_dict}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ #
    # Running comparisons
    # ------------------------------------------------------------------ #

    def run_all(self, progress_callback=None, timeout=30):
        """
        Run every algorithm on every difficulty level.
        Calls progress_callback(done, total) after each run.
        Returns the results dict.
        """
        total = len(DIFFICULTIES) * len(ALGORITHMS)
        done = 0

        for diff in DIFFICULTIES:
            puzzle, _ = get_fallback_puzzle(diff)
            for algo_name, AlgoClass in ALGORITHMS:
                metrics = self._run_one(AlgoClass, puzzle, timeout)
                with self._lock:
                    self.results[(diff, algo_name)] = metrics
                done += 1
                if progress_callback:
                    progress_callback(done, total)

        return self.results

    def run_all_async(self, progress_callback=None, done_callback=None, timeout=30):
        """Run run_all in a background thread."""
        def worker():
            self.run_all(progress_callback, timeout)
            if done_callback:
                done_callback(self.results)

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        return t

    def _run_one(self, AlgoClass, puzzle, timeout):
        """Instantiate AlgoClass, run on puzzle, return metrics dict."""
        solver = AlgoClass()
        _, metrics = solver.solve(copy.deepcopy(puzzle), timeout=timeout)
        return metrics

    # ------------------------------------------------------------------ #
    # Summary helpers
    # ------------------------------------------------------------------ #

    def best_algorithm(self, difficulty, metric="time_ms"):
        """
        Return the name of the best algorithm for a difficulty level
        based on the given metric (lower is better).
        Only considers algorithms that solved the puzzle.
        """
        candidates = []
        for algo_name, _ in ALGORITHMS:
            m = self.results.get((difficulty, algo_name))
            if m and m.get("solved"):
                candidates.append((m.get(metric, float('inf')), algo_name))
        if not candidates:
            return "N/A"
        return min(candidates)[1]

    def get_metric_matrix(self, metric="time_ms"):
        """
        Return a 2-D list (rows=difficulties, cols=algorithms) of metric values.
        Unsolved or missing entries are represented as None.
        """
        matrix = []
        for diff in DIFFICULTIES:
            row = []
            for algo_name, _ in ALGORITHMS:
                m = self.results.get((diff, algo_name))
                if m and m.get("solved"):
                    row.append(m.get(metric))
                else:
                    row.append(None)
            matrix.append(row)
        return matrix

    def summary_text(self):
        """Return a human-readable summary string."""
        lines = []
        lines.append("=" * 60)
        lines.append("  PERFORMANCE COMPARISON SUMMARY")
        lines.append("=" * 60)
        for diff in DIFFICULTIES:
            lines.append(f"\n  Difficulty: {diff}")
            for algo_name, _ in ALGORITHMS:
                m = self.results.get((diff, algo_name))
                if m:
                    status = "Solved" if m.get("solved") else "FAILED"
                    t = m.get("time_ms", "?")
                    n = m.get("nodes_explored", "?")
                    lines.append(f"    {algo_name:<26} {status:>6}  {t:>8} ms  {n:>8} nodes")
                else:
                    lines.append(f"    {algo_name:<26} not run")
        lines.append("\n  Best per difficulty (by time):")
        for diff in DIFFICULTIES:
            best = self.best_algorithm(diff)
            lines.append(f"    {diff:<10} → {best}")
        lines.append("=" * 60)
        return "\n".join(lines)
