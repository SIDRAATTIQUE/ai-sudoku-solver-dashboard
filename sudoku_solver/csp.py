"""
csp.py - Constraint Satisfaction Problem formulation for Sudoku
Models Sudoku as a CSP with 81 variables, domains {1-9}, and
row/column/box constraints.
"""

from collections import deque
import copy


class SudokuCSP:
    """
    Represents a Sudoku puzzle as a Constraint Satisfaction Problem.

    Variables: cells 0-80 (row * 9 + col)
    Domains: {1..9} for empty cells, {fixed_value} for pre-filled cells
    Constraints: all-different for each row, column, and 3x3 box
    """

    def __init__(self, grid):
        """
        Initialize the CSP from a 9x9 grid.
        grid[row][col] = 0 means empty, 1-9 means pre-filled.
        """
        self.grid = [row[:] for row in grid]  # deep copy
        self.variables = list(range(81))       # 0 to 80
        self.domains = {}
        self.neighbors = {}  # precomputed constraint graph

        self._init_domains()
        self._init_neighbors()

    def _init_domains(self):
        """Set initial domains based on grid values."""
        for var in self.variables:
            row, col = divmod(var, 9)
            if self.grid[row][col] != 0:
                self.domains[var] = {self.grid[row][col]}
            else:
                self.domains[var] = set(range(1, 10))

    def _init_neighbors(self):
        """
        Precompute the neighbor list for each variable.
        Two variables are neighbors if they share a row, column, or 3x3 box.
        """
        for var in self.variables:
            self.neighbors[var] = self._get_related(var)

    def _get_related(self, var):
        """Return all variables that share a row, col, or box with var."""
        row, col = divmod(var, 9)
        related = set()

        # Same row
        for c in range(9):
            related.add(row * 9 + c)

        # Same column
        for r in range(9):
            related.add(r * 9 + col)

        # Same 3x3 box
        box_row, box_col = (row // 3) * 3, (col // 3) * 3
        for r in range(box_row, box_row + 3):
            for c in range(box_col, box_col + 3):
                related.add(r * 9 + c)

        related.discard(var)
        return related

    def is_consistent(self, var, value, assignment):
        """Check if assigning value to var is consistent with current assignment."""
        for neighbor in self.neighbors[var]:
            if assignment.get(neighbor) == value:
                return False
        return True

    def get_unassigned_variables(self, assignment):
        """Return variables not yet assigned."""
        return [v for v in self.variables if v not in assignment]

    def is_complete(self, assignment):
        """True if all 81 variables are assigned."""
        return len(assignment) == 81

    def assignment_to_grid(self, assignment):
        """Convert an assignment dict to a 9x9 grid."""
        grid = [[0] * 9 for _ in range(9)]
        for var, val in assignment.items():
            row, col = divmod(var, 9)
            grid[row][col] = val
        return grid

    def initial_assignment(self):
        """Build the starting assignment from pre-filled cells."""
        assignment = {}
        for var in self.variables:
            row, col = divmod(var, 9)
            if self.grid[row][col] != 0:
                assignment[var] = self.grid[row][col]
        return assignment

    def deep_copy_domains(self):
        """Return a deep copy of the current domain dict."""
        return {v: set(d) for v, d in self.domains.items()}

    # ------------------------------------------------------------------ #
    # AC-3 Arc Consistency
    # ------------------------------------------------------------------ #

    def ac3(self, domains=None):
        """
        Apply AC-3 arc consistency.
        Returns (True, reduced_domains) if consistent, (False, None) if contradiction.
        """
        if domains is None:
            domains = self.deep_copy_domains()

        queue = deque()
        for var in self.variables:
            for neighbor in self.neighbors[var]:
                queue.append((var, neighbor))

        while queue:
            xi, xj = queue.popleft()
            if self._revise(domains, xi, xj):
                if len(domains[xi]) == 0:
                    return False, None
                for xk in self.neighbors[xi]:
                    if xk != xj:
                        queue.append((xk, xi))

        return True, domains

    def _revise(self, domains, xi, xj):
        """
        Remove values from domains[xi] that have no support in domains[xj].
        Returns True if any value was removed.
        """
        revised = False
        for value in set(domains[xi]):
            # For Sudoku, xi != xj means every value in xj blocks that value in xi
            if domains[xj] == {value}:
                domains[xi].discard(value)
                revised = True
        return revised

    def count_violations(self, grid):
        """Count total constraint violations in the grid (for local search)."""
        violations = 0

        # Rows
        for r in range(9):
            row_vals = [grid[r][c] for c in range(9)]
            violations += 9 - len(set(row_vals))

        # Columns
        for c in range(9):
            col_vals = [grid[r][c] for r in range(9)]
            violations += 9 - len(set(col_vals))

        # 3x3 boxes
        for br in range(3):
            for bc in range(3):
                box_vals = []
                for r in range(br * 3, br * 3 + 3):
                    for c in range(bc * 3, bc * 3 + 3):
                        box_vals.append(grid[r][c])
                violations += 9 - len(set(box_vals))

        return violations
