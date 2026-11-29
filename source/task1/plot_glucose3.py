"""Plot Glucose3 clause-count and solving-time scaling results."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = PROJECT_ROOT / "source" / "results" / "task1"
SUMMARY_FILE = RESULTS_DIR / "glucose3_summary.csv"
FIGURES_DIR = RESULTS_DIR / "figures"


def load_results():
    if not SUMMARY_FILE.exists():
        raise FileNotFoundError(f"Glucose3 summary not found: {SUMMARY_FILE}")
    with SUMMARY_FILE.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError("Glucose3 summary is empty.")
    required = {"n", "num_clauses", "mean_solve_time_seconds"}
    missing = required - set(rows[0])
    if missing:
        raise ValueError(f"Missing required CSV columns: {sorted(missing)}")
    return sorted(rows, key=lambda row: int(row["n"]))


def main():
    rows = load_results()
    board_sizes = [int(row["n"]) for row in rows]
    clause_counts = [int(row["num_clauses"]) for row in rows]
    solve_times_ms = [float(row["mean_solve_time_seconds"]) * 1000 for row in rows]

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    axes[0].plot(board_sizes, clause_counts, marker="o")
    axes[0].set_title("CNF Formula Size")
    axes[0].set_xlabel("Board size (N)")
    axes[0].set_ylabel("Number of CNF clauses")
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(board_sizes, solve_times_ms, marker="o")
    axes[1].set_title("Glucose3 Solving Time")
    axes[1].set_xlabel("Board size (N)")
    axes[1].set_ylabel("Mean solve time (ms)")
    axes[1].set_yscale("log")
    axes[1].grid(True, which="both", alpha=0.3)

    fig.suptitle("N-Queens SAT Scaling: Clauses and Solve Time")
    fig.tight_layout()
    output_path = FIGURES_DIR / "glucose3_scaling.png"
    fig.savefig(output_path, dpi=250, bbox_inches="tight")
    plt.close(fig)
    print(f"Created: {output_path}")
    print(f"Loaded {len(rows)} board sizes from {SUMMARY_FILE}")


if __name__ == "__main__":
    main()
