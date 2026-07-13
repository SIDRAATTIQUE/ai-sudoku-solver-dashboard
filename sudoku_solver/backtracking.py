"""
backtracking.py - Uninformed backtracking search for Sudoku.
Tries values 1-9 in order with no heuristics.
"""

import time
import copy


class BacktrackingSolver:
    """
    Plain depth-first backtracking search.
    No heuristics; values tried 1-9 in order.
    """

    def __init__(self):
        self.nodes_explored = 0
        self.backtracks = 0
        self.time_taken = 0.0
        self.solved = False
        self._stop = False   # for timeout support

    def solve(self, grid, timeout=30):
        """
        Solve the puzzle.
        Returns (solution_grid, metrics_dict) or (None, metrics_dict) if unsolvable.
        """
        self.nodes_explored = 0
        self.backtracks = 0
        self.solved = False
        self._stop = False
        work = copy.deepcopy(grid)

        start = time.time()
        result = self._backtrack(work, start, timeout)
        self.time_taken = (time.time() - start) * 1000  # ms

        if result:
            self.solved = True
            return work, self._metrics()
        return None, self._metrics()

    def _find_empty(self, grid):
        """Return (row, col) of first empty cell, or None."""
        for r in range(9):
            for c in range(9):
                if grid[r][c] == 0:
                    return r, c
        return None

    def _is_valid(self, grid, row, col, num):
        """Check if num is legal at grid[row][col]."""
        if num in grid[row]:
            return False
        if num in [grid[r][col] for r in range(9)]:
            return False
        br, bc = (row // 3) * 3, (col // 3) * 3
        for r in range(br, br + 3):
            for c in range(bc, bc + 3):
                if grid[r][c] == num:
                    return False
        return True

    def _backtrack(self, grid, start_time, timeout):
        """
        Core recursive backtracking.
        Returns True when a solution is found.
        """
        if time.time() - start_time > timeout:
            self._stop = True
            return False
        if self._stop:
            return False

        pos = self._find_empty(grid)
        if pos is None:
            return True   # All cells filled — solution found

        row, col = pos
        self.nodes_explored += 1

        for num in range(1, 10):
            if self._is_valid(grid, row, col, num):
                grid[row][col] = num
                if self._backtrack(grid, start_time, timeout):
                    return True
                grid[row][col] = 0
                self.backtracks += 1

        return False

    def _metrics(self):
        return {
            "algorithm": "Backtracking",
            "nodes_explored": self.nodes_explored,
            "backtracks": self.backtracks,
            "time_ms": round(self.time_taken, 2),
            "solved": self.solved,
        }
