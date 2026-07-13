"""
forward_checking.py - Backtracking with Forward Checking.
After each assignment, removes invalid values from the domains of
all unassigned neighbouring variables. Domains are restored on backtrack.
"""

import time
import copy


class ForwardCheckingSolver:
    """
    Backtracking + Forward Checking.
    After assigning a value, prune that value from all neighbours' domains.
    If any domain empties, backtrack immediately.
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
        Solve the puzzle using forward checking.
        Returns (solution_grid, metrics_dict).
        """
        self.nodes_explored = 0
        self.backtracks = 0
        self.solved = False
        self._stop = False

        # Build initial domains
        domains = {}
        assignment = {}
        for r in range(9):
            for c in range(9):
                var = r * 9 + c
                if grid[r][c] != 0:
                    domains[var] = {grid[r][c]}
                    assignment[var] = grid[r][c]
                else:
                    domains[var] = set(range(1, 10))

        # Initial pruning from pre-filled cells
        ok = True
        for var, val in list(assignment.items()):
            ok = self._forward_check(var, val, domains, assignment)
            if not ok:
                return None, self._metrics()

        start = time.time()
        result = self._search(assignment, domains, start, timeout)
        self.time_taken = (time.time() - start) * 1000

        if result is not None:
            self.solved = True
            sol_grid = [[0] * 9 for _ in range(9)]
            for var, val in result.items():
                r, c = divmod(var, 9)
                sol_grid[r][c] = val
            return sol_grid, self._metrics()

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

                # Save domain state
                saved = {v: set(d) for v, d in domains.items()}

                # Forward-check: prune value from neighbour domains
                ok = self._forward_check(var, value, domains, assignment)

                if ok:
                    result = self._search(assignment, domains, start_time, timeout)
                    if result is not None:
                        return result

                # Undo
                del assignment[var]
                domains = saved          # restore all domains
                self.backtracks += 1

        return None

    # ------------------------------------------------------------------ #
    # Forward checking
    # ------------------------------------------------------------------ #

    def _forward_check(self, var, value, domains, assignment):
        """
        Remove `value` from domains of all unassigned neighbours.
        Returns False if any domain becomes empty.
        """
        for nb in self._neighbors(var):
            if nb not in assignment:
                domains[nb].discard(value)
                if len(domains[nb]) == 0:
                    return False
        return True

    # ------------------------------------------------------------------ #
    # Variable selection (MRV for efficiency)
    # ------------------------------------------------------------------ #

    def _select_variable(self, assignment, domains):
        """Select unassigned variable with the smallest domain (MRV)."""
        unassigned = [v for v in range(81) if v not in assignment]
        if not unassigned:
            return None
        return min(unassigned, key=lambda v: len(domains[v]))

    # ------------------------------------------------------------------ #
    # Constraint helpers
    # ------------------------------------------------------------------ #

    def _neighbors(self, var):
        """Return all variables sharing a row, col, or box with var."""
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

    def _metrics(self):
        return {
            "algorithm": "Forward Checking",
            "nodes_explored": self.nodes_explored,
            "backtracks": self.backtracks,
            "time_ms": round(self.time_taken, 2),
            "solved": self.solved,
        }
