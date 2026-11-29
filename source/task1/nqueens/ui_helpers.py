"""Pure helper functions used by the N-Queens graphical interface."""

from __future__ import annotations

from collections.abc import Sequence

from .validator import NQueensValidator

MIN_BOARD_SIZE = 4
MAX_SAT_BOARD_SIZE = 20
MAX_MIN_CONFLICTS_BOARD_SIZE = 50


def maximum_board_size(algorithm: str) -> int:
    """Return the supported interactive board-size limit per algorithm."""
    if algorithm == "glucose3":
        return MAX_SAT_BOARD_SIZE
    if algorithm == "min_conflicts":
        return MAX_MIN_CONFLICTS_BOARD_SIZE
    raise ValueError(f"Unknown algorithm: {algorithm}")


def validate_ui_board_size(n: int, algorithm: str) -> int:
    """Validate N against the range supported by the interactive demo."""
    if not isinstance(n, int) or isinstance(n, bool):
        raise ValueError("N must be an integer.")

    maximum = maximum_board_size(algorithm)
    if not MIN_BOARD_SIZE <= n <= maximum:
        raise ValueError(
            f"N must be between {MIN_BOARD_SIZE} and {maximum} "
            f"for {algorithm}."
        )
    return n


def positions_to_board(positions: Sequence[int], n: int | None = None) -> list[list[int]]:
    """Convert a validated queen-position vector into a binary board."""
    if n is None:
        n = len(positions)
    if not NQueensValidator.is_valid_positions(positions, n):
        raise ValueError("The supplied queen positions are not a valid solution.")
    return NQueensValidator.positions_to_board(positions)


def format_elapsed(seconds: float) -> str:
    """Format an elapsed duration with readable precision."""
    if seconds < 0:
        raise ValueError("Elapsed time cannot be negative.")
    if seconds < 1:
        return f"{seconds * 1000:.3f} ms"
    return f"{seconds:.3f} s"


def board_cell_size(board_pixels: int, n: int) -> int:
    """Return a positive integer cell size for an N x N board."""
    if board_pixels <= 0:
        raise ValueError("Board size in pixels must be positive.")
    if n <= 0:
        raise ValueError("N must be positive.")
    return max(1, board_pixels // n)
