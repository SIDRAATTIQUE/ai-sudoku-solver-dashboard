"""
informed.py - Informed search combining AC-3 arc consistency,
MRV (Minimum Remaining Values) heuristic, and Degree heuristic
for tie-breaking.
"""

import time
import copy
from collections import deque


class InformedSolver:
    """
    Backtracking enhanced with:
    - AC-3 arc consistency propagation
    - MRV variable selection heuristic
    - Degree heuristic for tie-breaking
    """

    def __init__(self):
        self.nodes_explored = 0
        self.backtracks = 0
        self.time_taken = 0.0
        self.solved = False
        self._stop = False

    # ------------------------------------------------------------------ #
    # Public interface
    # ------------------------------------------------------------------ #

    def solve(self, grid, timeout=30):
        """
        Solve the puzzle using informed search.
        Returns (solution_grid, metrics_dict).
        """
        self.nodes_explored = 0
        self.backtracks = 0
        self.solved = False
        self._stop = False

        # Build domains
        domains = {}
        for r in range(9):
            for c in range(9):
                var = r * 9 + c
                if grid[r][c] != 0:
                    domains[var] = {grid[r][c]}
                else:
                    domains[var] = set(range(1, 10))

        # Initial AC-3 pass
        ok, domains = self._ac3(domains)
        if not ok:
            return None, self._metrics()

        assignment = {}
        for var in range(81):
            r, c = divmod(var, 9)
            if grid[r][c] != 0:
                assignment[var] = grid[r][c]

        start = time.time()
        sol_assignment = self._search(assignment, domains, start, timeout)
        self.time_taken = (time.time() - start) * 1000

        if sol_assignment is not None:
            self.solved = True
            result = [[0] * 9 for _ in range(9)]
            for var, val in sol_assignment.items():
                r, c = divmod(var, 9)
                result[r][c] = val
            return result, self._metrics()

        return None, self._metrics()

    # ------------------------------------------------------------------ #
    # Search
    # ------------------------------------------------------------------ #

    def _search(self, assignment, domains, start_time, timeout):
        if time.time() - start_time > timeout:
            self._stop = True
            return None
        if self._stop:
            return None

        if len(assignment) == 81:
            return assignment

        var = self._select_variable(assignment, domains)
        if var is None:
            return None

        self.nodes_explored += 1

        for value in sorted(domains[var]):
            if self._is_consistent(var, value, assignment):
                assignment[var] = value
                saved_domains = {v: set(d) for v, d in domains.items()}

                # Forward-check via AC-3 after this assignment
                domains[var] = {value}
                ok, new_domains = self._ac3(domains)

                if ok:
                    result = self._search(assignment, new_domains, start_time, timeout)
                    if result is not None:
                        return result

                # Undo
                del assignment[var]
                domains = saved_domains
                self.backtracks += 1

        return None

    # ------------------------------------------------------------------ #
    # MRV + Degree heuristic
    # ------------------------------------------------------------------ #

    def _select_variable(self, assignment, domains):
        """
        Select unassigned variable with smallest domain (MRV).
        Break ties by degree (most constraints with unassigned neighbours).
        """
        unassigned = [v for v in range(81) if v not in assignment]
        if not unassigned:
            return None

        def mrv_degree(var):
            domain_size = len(domains[var])
            degree = -sum(1 for n in self._neighbors(var) if n not in assignment)
            return (domain_size, degree)   # sort ascending; larger degree → more negative

        return min(unassigned, key=mrv_degree)

    # ------------------------------------------------------------------ #
    # Constraint helpers
    # ------------------------------------------------------------------ #

    def _neighbors(self, var):
        """Return all variables sharing row, col, or box with var."""
        row, col = divmod(var, 9)
        related = set()
        for c in range(9):
            related.add(row * 9 + c)
        for r in range(9):
            related.add(r * 9 + col)
        br, bc = (row // 3) * 3, (col // 3) * 3
        for r in range(br, br + 3):
            for c in range(bc, bc + 3):
                related.add(r * 9 + c)
        related.discard(var)
        return related

    def _is_consistent(self, var, value, assignment):
        for n in self._neighbors(var):
            if assignment.get(n) == value:
                return False
        return True

    # ------------------------------------------------------------------ #
    # AC-3
    # ------------------------------------------------------------------ #

    def _ac3(self, domains):
        """
        AC-3 arc consistency.
        Returns (consistent, updated_domains).
        """
        domains = {v: set(d) for v, d in domains.items()}
        queue = deque()
        for var in range(81):
            for nb in self._neighbors(var):
                queue.append((var, nb))

        while queue:
            xi, xj = queue.popleft()
            if self._revise(domains, xi, xj):
                if len(domains[xi]) == 0:
                    return False, None
                for xk in self._neighbors(xi):
                    if xk != xj:
                        queue.append((xk, xi))

        return True, domains

    def _revise(self, domains, xi, xj):
        """Remove values from domains[xi] with no support in domains[xj]."""
        revised = False
        for value in set(domains[xi]):
            if domains[xj] == {value}:
                domains[xi].discard(value)
                revised = True
        return revised

    def _metrics(self):
        return {
            "algorithm": "Informed (AC-3+MRV)",
            "nodes_explored": self.nodes_explored,
            "backtracks": self.backtracks,
            "time_ms": round(self.time_taken, 2),
            "solved": self.solved,
        }
