# Live Demo Guide

<!-- AI-FINAL-PROJECT-DOCS-2026 -->

This guide is for launching the three interactive applications during a project demonstration. It is intentionally separate from the benchmark instructions: **launch the GUIs for the presentation; do not rerun experiments unless the presentation specifically requires it.**

## 1. Before the Demonstration

Open PowerShell or a terminal in the repository root. Activate the virtual environment and install dependencies if this is the first run:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the complete test suite once before the presentation:

```powershell
python -m pytest -q
```

Close each application before launching the next one. All launch commands below assume the current directory is the repository root.

## 2. Task 1 – N-Queens

Launch:

```powershell
python -m source.task1.nqueens.gui --n 8
```

Suggested walkthrough:

1. Start with **Min-Conflicts** and show the N = 8 board.
2. Select `random` and then `most_conflicted` to explain the two variable-selection strategies.
3. Press **Start** and point out the solver status, steps, restarts, and elapsed time.
4. Use **Replay** or **Show All** to present the validated solution.
5. Switch to **Glucose3 · SAT** and explain that the board constraints are encoded as CNF before SAT solving. Keep N at or below 20 for this GUI option.

Presentation note: the queen-by-queen/row-by-row reveal is an animation of the completed solution, not a live trace of the internal search.

Useful shortcuts: `Enter` starts the solver, `R` resets, and `+` / `-` changes N.

## 3. Task 2 – Tank Battle

Launch:

```powershell
python -m source.task2.tank_battle.ui.app
```

Suggested walkthrough:

1. Use **Human vs AI** to introduce the battlefield, player turns, tank/base HP, and keyboard movement/fire controls.
2. Use the **AI Search** button to cycle through Minimax, Alpha-Beta, Heuristic Minimax, and Heuristic Minimax + Alpha-Beta.
3. Set the search depth to 2 or 3 and allow the AI to move.
4. Point to the AI Search Telemetry: nodes, time, cutoffs, and pruned branches.
5. Switch to **AI vs AI**. Turn **Auto Play** off and use **AI Step** to inspect individual AI decisions; turn Auto Play on to watch the match proceed automatically.

Useful shortcuts: `P` pauses/resumes, `R` resets the match, and `Esc` exits. Player 1 uses `W/A/S/D`, `F` or `Space` to fire, and `X` to stay. Player 2 uses the arrow keys, `Right Ctrl` to fire, and `Enter` to stay when controlled by a human.

## 4. Task 3 – Kakuro CSP

Launch:

```powershell
python -m source.task3.kakuro.ui.app
```

Suggested walkthrough:

1. Start with **Reference 9x9** and press **Run Solver**.
2. Use **Step** or **Play** to review the recorded propagation events. Point out domain pruning and the variable inspector.
3. Switch to **Backtracking Demo**.
4. Press **Run Solver**, then use **Step** to review decisions, contradictions, and backtracking; use **Play** to replay the remaining event sequence.
5. Point out Nodes, Backtracks, Events, elapsed time, and the progress indicator.

Important: the application prepares the solver result and its event sequence when **Run Solver** is pressed. **Step** and **Play** then replay the recorded events for visualization; they do not run one internal search operation per frame. The reference puzzle can be solved by propagation alone in the recorded experiment, while the smaller demo is included to make backtracking visible.

Useful shortcuts: `Right Arrow` steps, `Space` toggles Play/Pause, and `R` resets.

## 5. After the Demonstration

Close the Pygame window normally before moving to the next task. If the application does not start, confirm that the virtual environment is active and reinstall dependencies with:

```powershell
python -m pip install -r requirements.txt
```

For code-level details and experiment instructions, see the README in each task folder:

- [Task 1 – N-Queens](../source/task1/README.md)
- [Task 2 – Tank Battle](../source/task2/README.md)
- [Task 3 – Kakuro CSP](../source/task3/README.md)
