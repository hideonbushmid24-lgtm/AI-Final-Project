# Task 1 – N-Queens

<!-- AI-FINAL-PROJECT-DOCS-2026 -->

## Overview

Task 1 models the N-Queens problem and compares two approaches:

- **Glucose3 (SAT):** encode board constraints as propositional variables and CNF clauses, then solve the formula with the Glucose3 SAT solver.
- **Min-Conflicts:** use local search to reduce the number of attacking queen pairs. The GUI exposes the `random` and `most_conflicted` variable-selection strategies.

The interactive application is a Pygame visualizer around the existing solver implementations; it does not replace the SAT or Min-Conflicts algorithms.

## Launch the GUI

Run from the repository root:

```powershell
python -m source.task1.nqueens.gui
```

Choose the initial board size with `--n`:

```powershell
python -m source.task1.nqueens.gui --n 12
```

The GUI accepts an initial N from 4 to 50. Glucose3 is limited to N = 4–20 in the GUI; Min-Conflicts supports N = 4–50.

## GUI Controls

- Select **Glucose3 · SAT** or **Min-Conflicts**.
- Use `−` / `+` to change N. The keyboard `-` / `+` shortcuts are also available.
- For Min-Conflicts, select `random` or `most_conflicted`.
- Press **Start** or `Enter` to run the selected solver.
- Press **Reset** or `R` to clear the current result.
- After a valid solution is found, use **Show All** or **Replay** to display it.

The application validates the returned queen positions independently before showing the board. The row-by-row reveal is a presentation animation after the solver has completed; it is not an internal search trace.

For the detailed GUI description, see [GUI_GUIDE.md](GUI_GUIDE.md).

## Run the Glucose3 Experiment

The command-line experiment entry point is `source/task1/main.py`:

```powershell
python source/task1/main.py --help
python source/task1/main.py --n-min 4 --n-max 20 --repetitions 10
```

This runs one unrecorded warm-up and then the requested number of measured Glucose3 runs for each N. It writes the raw CSV, summary CSV, and environment description under `source/results/task1/` (`glucose3_raw.csv`, `glucose3_summary.csv`, and `glucose3_environment.txt`). Running it again replaces those files.

The Min-Conflicts experiment implementation and its recorded outputs are also located under `source/task1/nqueens/` and `source/results/task1/`.

## Tests

```powershell
python -m pytest source/task1/tests -q
```

## Results

See `source/results/task1/` for the committed raw measurements, summary tables, environment records, and figures used in the project evaluation.
