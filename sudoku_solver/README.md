# 🧩 AI Sudoku Solver — Multi-Strategy Evaluation Tool

>
A complete AI-powered Sudoku solver that implements and compares **four different AI search strategies** on puzzles of four difficulty levels, with a fully interactive **Tkinter GUI**.

---

## 📸 Features

- **Four AI Algorithms** running side-by-side
- **Four Difficulty Levels** — Easy, Medium, Hard, Expert
- **Interactive GUI** with real-time performance metrics
- **Comparison Dashboard** — color-coded table + bar chart
- **Race Mode** — two algorithms compete on the same puzzle
- **Step-by-Step Animator** — watch the solver think, cell by cell
- **Puzzle Generator** with unique-solution verification
- **Zero external dependencies** — pure Python standard library

---

## 🤖 Algorithms Implemented

| # | Algorithm | Type | Key Technique |
|---|-----------|------|---------------|
| 1 | **Backtracking** | Uninformed Search | DFS, no heuristics |
| 2 | **Informed Search** | Informed Search | AC-3 + MRV + Degree Heuristic |
| 3 | **Simulated Annealing** | Local Search | Stochastic, cost minimisation |
| 4 | **Forward Checking** | Informed Search | Backtracking + constraint propagation |

---

## 🗂️ Project Structure

```
sudoku_solver/
│
├── main.py               # Entry point — run this
├── csp.py                # CSP formulation: variables, domains, AC-3
├── generator.py          # Puzzle generator (4 difficulties) + fallbacks
├── backtracking.py       # Uninformed DFS backtracking solver
├── informed.py           # AC-3 + MRV + Degree heuristic solver
├── local_search.py       # Simulated Annealing local search solver
├── forward_checking.py   # Backtracking + Forward Checking solver
├── dashboard.py          # Metrics collection and comparison logic
└── gui.py                # Full Tkinter GUI (all windows and features)
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- No `pip install` required — uses only the Python standard library

### Run the App

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/ai-sudoku-solver.git
cd ai-sudoku-solver

# Run
python main.py
```

---

## 🖥️ GUI Overview

### Main Window
Select a difficulty and algorithm, load a puzzle, and click **Solve**. The grid fills in color-coded cells and the performance panel updates instantly.

| Cell Color | Meaning |
|------------|---------|
| Dark background | Pre-filled (given) |
| Green | Solved by AI |
| Blue text | User input |
| Amber | Active cell (step mode) |

### ⚡ Compare All
Runs all **16 combinations** (4 algorithms × 4 difficulties) in the background. Results appear in a color-coded table (🟢 best, 🔴 worst per row) with a Canvas-drawn bar chart.

### 🏁 Race Mode
Pick any two algorithms — they race on the same puzzle in parallel threads. A winner banner announces the result with a detailed numerical comparison.

### 🔍 Step-by-Step Mode
Click **Record** to capture up to 3,000 intermediate solver states. Then use **Play / Pause / Prev / Next** controls with an adjustable speed slider to watch the algorithm search cell by cell.

---

## 📊 Performance Summary

Measured on fallback puzzles (one per difficulty), 30-second timeout:

| Algorithm | Easy | Medium | Hard | Expert |
|-----------|------|--------|------|--------|
| Backtracking | ~19 ms | ~0.2 ms | ~3960 ms | ~361 ms |
| Informed (AC-3+MRV) | ~46 ms | ~40 ms | ~1323 ms | ~1381 ms |
| Simulated Annealing | ~9500 ms | ~13 ms | N/A | N/A |
| **Forward Checking** | **~1.8 ms** | **~1.5 ms** | **~157 ms** | **~145 ms** |

> ✦ Forward Checking is the fastest and most consistent algorithm across all difficulty levels.

---

## 🧠 CSP Formulation

Sudoku is modelled as a **Constraint Satisfaction Problem (X, D, C)**:

- **Variables (X):** 81 cells, indexed `var = row × 9 + col`
- **Domains (D):** `{1–9}` for empty cells, `{given}` for pre-filled
- **Constraints (C):** AllDiff for each row, column, and 3×3 box
- Each variable has **20 neighbours** in the constraint graph

---

## 📁 Difficulty Levels

| Difficulty | Clues Given | Empty Cells |
|------------|-------------|-------------|
| Easy | 36–40 | 41–45 |
| Medium | 32–35 | 46–49 |
| Hard | 28–31 | 50–53 |
| Expert | 24–27 | 54–57 |

Puzzles are generated with **unique-solution verification** using a bounded recursive counter.

---

## 📚 References

1. Russell, S. & Norvig, P. (2020). *Artificial Intelligence: A Modern Approach*, 4th Ed. Pearson.
2. Mackworth, A. K. (1977). Consistency in Networks of Relations. *Artificial Intelligence*, 8(1).
3. Kirkpatrick, S. et al. (1983). Optimization by Simulated Annealing. *Science*, 220(4598).
4. Dechter, R. (2003). *Constraint Processing*. Morgan Kaufmann.

---

## 👩‍💻 Author

**Sidra Attique**
https://github.com/SIDRAATTIQUE
sidra.attique635@gmail.com

