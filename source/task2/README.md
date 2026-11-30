# Task 2 – Tank Battle

<!-- AI-FINAL-PROJECT-DOCS-2026 -->

## Overview

Task 2 is a turn-based Tank Battle game on a 13 × 13 grid. The game engine handles actions and state transitions; search agents choose actions for AI-controlled players.

The four search configurations are:

1. **Minimax**
2. **Alpha-Beta**
3. **Heuristic Minimax**
4. **Heuristic Minimax + Alpha-Beta**

The Pygame interface is a playable demonstration of the game and its AI search telemetry. It uses the existing game engine and agent implementations.

## Launch the GUI

Run from the repository root:

```powershell
python -m source.task2.tank_battle.ui.app
```

## Game Modes and Controls

The **Mode** button cycles through:

- **Human vs Human** – both players are controlled by keyboard.
- **Human vs AI** – Player 1 is human-controlled and Player 2 is AI-controlled.
- **AI vs AI** – both players are controlled by AI agents.

The **AI Search** button cycles through the four search configurations. Search depth can be adjusted from 1 to 3 plies.

| Action | Player 1 | Player 2 |
|---|---|---|
| Move | `W`, `A`, `S`, `D` | Arrow keys |
| Fire | `F` or `Space` | `Right Ctrl` |
| Stay | `X` | `Enter` |

Additional controls:

- **AI Step:** request one AI move when it is an AI player's turn.
- **Auto Play:** toggle automatic AI turns.
- **Pause / Resume:** pause or continue the match; `P` also toggles pause.
- **Reset Match:** restart the default scenario; `R` is the keyboard shortcut.
- **Load Plugin / Clear Plugin:** load or remove an external agent.
- `Esc`: close the application.

In Human vs AI mode, Player 1 must make a move before the AI responds. In AI vs AI mode, turn **Auto Play** off and use **AI Step** to demonstrate one search decision at a time.

## AI Search Telemetry

After an AI agent searches a game state, the interface displays values returned by the search result:

- Nodes explored.
- Search time (milliseconds).
- Cutoffs.
- Pruned branches.
- Requested and reached search depth in the search details.

These are search measurements, not fixed display values. The first state shown before an AI search has no search result yet.

## Text-Based Search Demonstrations

Compare Minimax and Alpha-Beta:

```powershell
python source/task2/run_search_demo.py
```

Compare all four search configurations:

```powershell
python source/task2/run_four_algorithms_demo.py
```

Both scripts run from the repository root and print their search results to the terminal.

## Experimental Benchmark (Optional)

The benchmark runner imports the `tank_battle` and `experiments` packages from `source/task2`. In Windows PowerShell, set `PYTHONPATH` for the current terminal session before running it:

```powershell
$env:PYTHONPATH = (Resolve-Path .\source\task2).Path
python source/task2/experiments/runner.py --help
```

For a full run using all configured scenarios, depths 2 and 3, and 10 repetitions:

```powershell
python source/task2/experiments/runner.py --repeats 10 --depths 2 3 --tag local_run
python source/task2/experiments/plot_results.py --tag local_run
Remove-Item Env:PYTHONPATH
```

The `local_run` tag writes `local_run_raw_results.csv`, `local_run_summary_results.csv`, and `local_run_environment.txt` under `source/results/task2/`. Figures are written to `source/results/task2/figures/local_run/`. Choose a new tag to keep separate experiment runs; do not use a tag that would replace results you intend to preserve.

## Tests

```powershell
python -m pytest source/task2/tests -q
```

## Results

See `source/results/task2/` for the committed benchmark data, summary tables, environment records, and figures.
