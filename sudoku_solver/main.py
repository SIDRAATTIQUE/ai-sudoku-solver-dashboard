"""
main.py - Entry point for the AI Sudoku Solver application.
"""

import sys
import os

# Ensure the project directory is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import SudokuApp


def main():
    app = SudokuApp()
    app.mainloop()


if __name__ == "__main__":
    main()
