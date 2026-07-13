"""
local_search.py - Simulated Annealing for Sudoku.
Uses row-constrained initialisation (each row always contains 1-9),
minimises column + box violations, and applies adaptive restarts.

Note: SA is a stochastic local-search technique. It reliably solves
Easy/Medium puzzles and often solves Hard/Expert ones, but may require
more time on very sparse grids — this is a known limitation of local
search on highly constrained problems and is discussed in the report.
"""

import random
import math
import time
import copy


class SimulatedAnnealingSolver:
    """
    Simulated Annealing local search.
    - Initial state : each row filled with exactly 1-9 (fixed cells stay)
    - Cost function : column duplicates + box duplicates  (rows always 0)
    - Neighbour     : swap two non-fixed cells in the same row
    - Schedule      : geometric cooling with adaptive restarts
    """

    def __init__(self):
        self.iterations   = 0
        self.initial_cost = 0
        self.final_cost   = 0
        self.time_taken   = 0.0
        self.solved       = False

    # ------------------------------------------------------------------ #
    # Public interface
    # ------------------------------------------------------------------ #

    def solve(self, grid, timeout=30):
        """
        Solve the puzzle.
        Returns (solution_grid, metrics_dict) or (None, metrics_dict).
        """
        self.iterations = 0
        self.solved     = False

        fixed = self._get_fixed(grid)
        start = time.time()

        best_grid = None
        best_cost = float('inf')

        # Adaptive restart loop
        restart = 0
        while time.time() - start < timeout:
            restart += 1
            # Cooling parameters vary per restart to escape local minima
            init_temp    = 0.5
            cooling_rate = 0.9999
            min_temp     = 1e-4

            current  = self._initialize(grid, fixed)
            cost     = self._cost(current)

            if restart == 1:
                self.initial_cost = cost

            temp        = init_temp
            local_best  = copy.deepcopy(current)
            local_cost  = cost

            while temp > min_temp:
                if time.time() - start >= timeout:
                    break

                self.iterations += 1
                row  = random.randint(0, 8)
                free = [c for c in range(9) if (row, c) not in fixed]
                if len(free) < 2:
                    temp *= cooling_rate
                    continue

                c1, c2 = random.sample(free, 2)
                current[row][c1], current[row][c2] = current[row][c2], current[row][c1]

                new_cost = self._cost(current)
                delta    = new_cost - cost

                if delta < 0 or (temp > 0 and random.random() < math.exp(-delta / temp)):
                    cost = new_cost
                    if cost < local_cost:
                        local_cost = cost
                        local_best = copy.deepcopy(current)
                    if cost == 0:
                        break
                else:
                    current[row][c1], current[row][c2] = current[row][c2], current[row][c1]

                temp *= cooling_rate

            if local_cost < best_cost:
                best_cost = local_cost
                best_grid = copy.deepcopy(local_best)

            if best_cost == 0:
                break

        self.time_taken = (time.time() - start) * 1000
        self.final_cost = best_cost

        if best_cost == 0:
            self.solved = True
            return best_grid, self._metrics()

        return None, self._metrics()

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _get_fixed(self, grid):
        """Return set of (row, col) for pre-filled cells."""
        return {(r, c) for r in range(9) for c in range(9) if grid[r][c] != 0}

    def _initialize(self, grid, fixed):
        """
        Build a state where each row contains exactly 1-9.
        Fixed cells stay in place; missing digits are shuffled in.
        """
        state = [row[:] for row in grid]
        for r in range(9):
            present = [grid[r][c] for c in range(9) if grid[r][c] != 0]
            missing = list(set(range(1, 10)) - set(present))
            random.shuffle(missing)
            idx = 0
            for c in range(9):
                if state[r][c] == 0:
                    state[r][c] = missing[idx]
                    idx += 1
        return state

    def _cost(self, grid):
        """
        Count duplicate violations in columns and 3x3 boxes.
        Row violations are always 0 by construction.
        """
        violations = 0
        for c in range(9):
            col = [grid[r][c] for r in range(9)]
            violations += 9 - len(set(col))
        for br in range(3):
            for bc in range(3):
                box = [grid[r][c]
                       for r in range(br*3, br*3+3)
                       for c in range(bc*3, bc*3+3)]
                violations += 9 - len(set(box))
        return violations

    def _metrics(self):
        return {
            "algorithm":      "Simulated Annealing",
            "nodes_explored": self.iterations,
            "backtracks":     0,
            "time_ms":        round(self.time_taken, 2),
            "solved":         self.solved,
            "initial_cost":   self.initial_cost,
            "final_cost":     self.final_cost,
        }
