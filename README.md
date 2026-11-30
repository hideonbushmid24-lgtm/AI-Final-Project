# Introduction to Artificial Intelligence – Final Project

<!-- AI-FINAL-PROJECT-DOCS-2026 -->

A Python project for the **Introduction to Artificial Intelligence** course. The repository contains three AI tasks, interactive Pygame demonstrations, automated tests, and experimental results.

## Quick Navigation

- [Task 1 – N-Queens](source/task1/README.md)
- [Task 2 – Tank Battle](source/task2/README.md)
- [Task 3 – Kakuro CSP](source/task3/README.md)
- [Live Demo Guide](docs/DEMO_GUIDE.md)
- [Task 1 GUI Guide](source/task1/GUI_GUIDE.md)

## Project Tasks

| Task | Problem | Main AI techniques | Interactive demo |
|---|---|---|---|
| 1 | N-Queens | Propositional Logic, CNF, Glucose3 SAT, Min-Conflicts | Pygame board visualizer |
| 2 | Tank Battle | Minimax, Alpha-Beta Pruning, heuristic evaluation | Pygame turn-based game |
| 3 | Kakuro | CSP, Generalized Arc Consistency (GAC), Constraint Propagation, Backtracking, MRV, Degree, LCV | Pygame puzzle visualizer |

## Requirements

- Python installed and available as `python` in the terminal.
- Git, to clone the repository.
- The Python packages declared in `requirements.txt`.

The root `requirements.txt` delegates to `source/requirement.txt`. The project dependencies are Python-SAT, Pytest, Matplotlib, and Pygame CE (`pygame-ce==2.5.8`).

## Installation

Run these commands from the **repository root**.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, allow it for the current terminal session only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Launch the Interactive Demos

All commands below are run from the repository root, with the virtual environment activated.

| Task | Command |
|---|---|
| Task 1 – N-Queens (default N = 8) | `python -m source.task1.nqueens.gui` |
| Task 1 – choose an initial board size | `python -m source.task1.nqueens.gui --n 12` |
| Task 2 – Tank Battle | `python -m source.task2.tank_battle.ui.app` |
| Task 3 – Kakuro | `python -m source.task3.kakuro.ui.app` |

For the recommended order, controls, and a short presentation walkthrough, see the [Live Demo Guide](docs/DEMO_GUIDE.md).

## Run Tests

Run the complete test suite:

```powershell
python -m pytest -q
```

Run an individual task's tests:

```powershell
python -m pytest source/task1/tests -q
python -m pytest source/task2/tests -q
python -m pytest source/task3/tests -q
```

Use `-v` instead of `-q` to display individual test names.

## Experimental Results

Previously recorded raw data, summary tables, environment descriptions, and figures are stored under:

- `source/results/task1/`
- `source/results/task2/`
- `source/results/task3/`

The experiment runners are separate from the interactive demos. **Do not run benchmark commands during the live presentation.** Some runners regenerate files under `source/results/`; review the output tag or back up existing result files before intentionally rerunning an experiment.

On some Windows configurations, the operating system may block loading the native PySAT/Glucose3 extension. If Glucose3 cannot be loaded on the presentation machine, use the Min-Conflicts option for the live N-Queens demo or run Glucose3 in an environment that permits the native extension.

Task-specific benchmark instructions are documented in each task README.

## Repository Layout

```text
.
├── README.md
├── requirements.txt
├── source/
│   ├── requirement.txt
│   ├── task1/                 # N-Queens solver, GUI, tests, and guide
│   ├── task2/                 # Tank Battle engine, agents, GUI, and tests
│   ├── task3/                 # Kakuro CSP solver, GUI, and tests
│   ├── data/                  # Supporting input data
│   ├── notebooks/             # Jupyter notebooks
│   └── results/               # Recorded experiment outputs and figures
├── docs/
│   └── DEMO_GUIDE.md
└── report/                    # Project report materials
```

## Task Documentation

- [Task 1 – N-Queens](source/task1/README.md)
- [Task 2 – Tank Battle](source/task2/README.md)
- [Task 3 – Kakuro CSP](source/task3/README.md)
