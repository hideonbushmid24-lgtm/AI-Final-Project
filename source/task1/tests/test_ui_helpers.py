import pytest

from nqueens.ui_helpers import (
    board_cell_size,
    format_elapsed,
    maximum_board_size,
    positions_to_board,
    validate_ui_board_size,
)


def test_board_size_limits_match_interactive_algorithms():
    assert maximum_board_size("glucose3") == 20
    assert maximum_board_size("min_conflicts") == 50
    assert validate_ui_board_size(8, "glucose3") == 8
    assert validate_ui_board_size(50, "min_conflicts") == 50


@pytest.mark.parametrize("n,algorithm", [(3, "glucose3"), (21, "glucose3"), (51, "min_conflicts")])
def test_board_size_rejects_out_of_range_values(n, algorithm):
    with pytest.raises(ValueError):
        validate_ui_board_size(n, algorithm)


def test_board_size_rejects_bool_and_non_integer():
    with pytest.raises(ValueError):
        validate_ui_board_size(True, "glucose3")
    with pytest.raises(ValueError):
        validate_ui_board_size(8.5, "glucose3")


def test_positions_to_board_creates_expected_binary_board():
    board = positions_to_board([1, 3, 0, 2])
    assert board == [
        [0, 1, 0, 0],
        [0, 0, 0, 1],
        [1, 0, 0, 0],
        [0, 0, 1, 0],
    ]


def test_positions_to_board_rejects_invalid_solution():
    with pytest.raises(ValueError):
        positions_to_board([0, 0, 0, 0])


def test_format_elapsed_uses_ms_and_seconds():
    assert format_elapsed(0.0123) == "12.300 ms"
    assert format_elapsed(1.25) == "1.250 s"


def test_format_elapsed_rejects_negative_values():
    with pytest.raises(ValueError):
        format_elapsed(-0.1)


def test_board_cell_size_never_returns_zero():
    assert board_cell_size(560, 8) == 70
    assert board_cell_size(20, 50) == 1


def test_board_cell_size_rejects_invalid_dimensions():
    with pytest.raises(ValueError):
        board_cell_size(0, 8)
    with pytest.raises(ValueError):
        board_cell_size(560, 0)
