"""
generator.py - Sudoku puzzle generator with four difficulty levels.
Uses backtracking to create complete grids, then removes clues to
produce puzzles that have a unique solution.
"""

import random
import copy


# ---------------------------------------------------------------------------
# Pre-loaded fallback puzzles (guaranteed unique solution)
# ---------------------------------------------------------------------------

FALLBACK_PUZZLES = {
    "Easy": [
        [5,3,0, 0,7,0, 0,0,0],
        [6,0,0, 1,9,5, 0,0,0],
        [0,9,8, 0,0,0, 0,6,0],
        [8,0,0, 0,6,0, 0,0,3],
        [4,0,0, 8,0,3, 0,0,1],
        [7,0,0, 0,2,0, 0,0,6],
        [0,6,0, 0,0,0, 2,8,0],
        [0,0,0, 4,1,9, 0,0,5],
        [0,0,0, 0,8,0, 0,7,9],
    ],
    "Medium": [
        [0,0,0, 2,6,0, 7,0,1],
        [6,8,0, 0,7,0, 0,9,0],
        [1,9,0, 0,0,4, 5,0,0],
        [8,2,0, 1,0,0, 0,4,0],
        [0,0,4, 6,0,2, 9,0,0],
        [0,5,0, 0,0,3, 0,2,8],
        [0,0,9, 3,0,0, 0,7,4],
        [0,4,0, 0,5,0, 0,3,6],
        [7,0,3, 0,1,8, 0,0,0],
    ],
    "Hard": [
        [0,0,0, 6,0,0, 4,0,0],
        [7,0,0, 0,0,3, 6,0,0],
        [0,0,0, 0,9,1, 0,8,0],
        [0,0,0, 0,0,0, 0,0,0],
        [0,5,0, 1,8,0, 0,0,3],
        [0,0,0, 3,0,6, 0,4,5],
        [0,4,0, 2,0,0, 0,6,0],
        [9,0,3, 0,0,0, 0,0,0],
        [0,2,0, 0,0,0, 1,0,0],
    ],
    "Expert": [
        [0,2,0, 0,0,0, 0,0,0],
        [0,0,0, 6,0,0, 0,0,3],
        [0,7,4, 0,8,0, 0,0,0],
        [0,0,0, 0,0,3, 0,0,2],
        [0,8,0, 0,4,0, 0,1,0],
        [6,0,0, 5,0,0, 0,0,0],
        [0,0,0, 0,1,0, 7,8,0],
        [5,0,0, 0,0,9, 0,0,0],
        [0,0,0, 0,0,0, 0,4,0],
    ],
}

CLUE_RANGES = {
    "Easy":   (36, 40),
    "Medium": (32, 35),
    "Hard":   (28, 31),
    "Expert": (24, 27),
}


def _is_valid_placement(grid, row, col, num):
    """Check if num can be placed at grid[row][col] without conflict."""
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


def _fill_grid(grid):
    """
    Fill an empty grid with a valid complete Sudoku using backtracking.
    Returns True if successful.
    """
    for row in range(9):
        for col in range(9):
            if grid[row][col] == 0:
                nums = list(range(1, 10))
                random.shuffle(nums)
                for num in nums:
                    if _is_valid_placement(grid, row, col, num):
                        grid[row][col] = num
                        if _fill_grid(grid):
                            return True
                        grid[row][col] = 0
                return False
    return True


def _count_solutions(grid, limit=2):
    """
    Count solutions (up to `limit`) using backtracking.
    Used to verify unique-solution property.
    """
    for row in range(9):
        for col in range(9):
            if grid[row][col] == 0:
                count = 0
                for num in range(1, 10):
                    if _is_valid_placement(grid, row, col, num):
                        grid[row][col] = num
                        count += _count_solutions(grid, limit)
                        grid[row][col] = 0
                        if count >= limit:
                            return count
                return count
    return 1


def generate_puzzle(difficulty="Easy", timeout_attempts=10):
    """
    Generate a Sudoku puzzle at the given difficulty level with a unique solution.
    Falls back to a pre-loaded puzzle if generation fails within attempts.

    Returns (puzzle_grid, solution_grid) as 9x9 lists.
    """
    target_clues = random.randint(*CLUE_RANGES[difficulty])

    for _ in range(timeout_attempts):
        # Step 1: generate a complete valid solution
        solution = [[0] * 9 for _ in range(9)]
        _fill_grid(solution)

        # Step 2: remove cells while maintaining unique solution
        puzzle = copy.deepcopy(solution)
        cells = [(r, c) for r in range(9) for c in range(9)]
        random.shuffle(cells)

        clues = 81
        for row, col in cells:
            if clues <= target_clues:
                break
            backup = puzzle[row][col]
            puzzle[row][col] = 0
            test = copy.deepcopy(puzzle)
            if _count_solutions(test, 2) == 1:
                clues -= 1
            else:
                puzzle[row][col] = backup  # restore — would break uniqueness

        if clues <= CLUE_RANGES[difficulty][1]:
            return puzzle, solution

    # Fallback
    fallback = copy.deepcopy(FALLBACK_PUZZLES[difficulty])
    sol = copy.deepcopy(fallback)
    _solve_for_solution(sol)
    return fallback, sol


def _solve_for_solution(grid):
    """Solve grid in-place; used to compute solution for fallback puzzles."""
    for row in range(9):
        for col in range(9):
            if grid[row][col] == 0:
                for num in range(1, 10):
                    if _is_valid_placement(grid, row, col, num):
                        grid[row][col] = num
                        if _solve_for_solution(grid):
                            return True
                        grid[row][col] = 0
                return False
    return True


def get_fallback_puzzle(difficulty="Easy"):
    """Return a pre-loaded puzzle and its solution."""
    puzzle = copy.deepcopy(FALLBACK_PUZZLES[difficulty])
    solution = copy.deepcopy(puzzle)
    _solve_for_solution(solution)
    return puzzle, solution
