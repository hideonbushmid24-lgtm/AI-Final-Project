"""Interactive Pygame interface for the N-Queens task.

Run from the repository root with:
    python -m source.task1.nqueens.gui

The interface calls the existing Glucose3 and Min-Conflicts solver classes;
solver logic and benchmark code are intentionally kept unchanged.
"""

from __future__ import annotations

import argparse
import queue
import threading
from collections import deque
from math import sin
from time import perf_counter
from typing import Any

import pygame

from .min_conflicts import MinConflictsSolver
from .ui_helpers import (
    MAX_MIN_CONFLICTS_BOARD_SIZE,
    MIN_BOARD_SIZE,
    board_cell_size,
    format_elapsed,
    maximum_board_size,
    positions_to_board,
    validate_ui_board_size,
)
from .validator import NQueensValidator


# ---------------------------------------------------------------------------
# Visual theme – clean, light AI laboratory with blue, teal and amber accents.
# ---------------------------------------------------------------------------
BG = (240, 245, 250)
SURFACE = (255, 255, 255)
SURFACE_ALT = (247, 250, 253)
BORDER = (220, 229, 239)
TEXT = (24, 39, 58)
MUTED = (76, 93, 115)  # Higher contrast for small labels and helper text.
PRIMARY = (43, 99, 210)
PRIMARY_DARK = (31, 78, 174)
TEAL = (15, 142, 134)
TEAL_LIGHT = (224, 245, 242)
PRIMARY_LIGHT = (235, 243, 255)
GREEN_LIGHT = (235, 248, 240)
RED_LIGHT = (255, 239, 239)
AMBER = (230, 158, 40)
AMBER_LIGHT = (255, 245, 221)
RED = (190, 65, 65)
GREEN = (35, 135, 92)
BOARD_LIGHT = (248, 251, 255)
BOARD_DARK = (177, 204, 233)
BOARD_LINE = (139, 169, 201)

WIDTH = 1366
HEIGHT = 840  # Keep the existing layout geometry; improve readability through typography.
MARGIN = 30
BOARD_PANEL = pygame.Rect(30, 190, 760, 620)
INFO_PANEL = pygame.Rect(810, 190, 526, 620)
BOARD_PIXELS = 510
BOARD_TOP = 265
PRESENTATION_UPGRADE_VERSION = 2




def load_ui_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load a clear sans-serif font with a portable fallback chain."""
    for family in ("segoeui", "arial", "dejavusans"):
        font_path = pygame.font.match_font(family, bold=bold)
        if font_path:
            return pygame.font.Font(font_path, size)
    return pygame.font.SysFont("sans", size, bold=bold)

class NQueensApp:
    """Main application window and event loop."""

    def __init__(self, initial_n: int = 8) -> None:
        pygame.init()
        pygame.display.set_caption("N-Queens Lab | AI Final Project")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        # Use a concrete system font file where available. This avoids inconsistent
        # font substitution and keeps Vietnamese diacritics crisp on Windows.
        self.font_title = load_ui_font(34, bold=True)
        self.font_heading = load_ui_font(20, bold=True)
        self.font_body = load_ui_font(17)
        self.font_small = load_ui_font(15)
        self.font_tiny = load_ui_font(13)
        self.font_metric = load_ui_font(25, bold=True)

        self.algorithm = "min_conflicts"
        self.strategy = "most_conflicted"
        self.n = validate_ui_board_size(initial_n, self.algorithm)

        self.result: Any | None = None
        self.board: list[list[int]] | None = None
        self.positions: list[int] | None = None
        self.status = "Sẵn sàng"
        self.status_detail = "Chọn thuật toán và nhấn Bắt đầu để tìm lời giải."
        self.busy = False
        self.error_message: str | None = None
        self.result_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.worker_started_at = 0.0
        self.elapsed_live = 0.0
        self.animation_time = 0.0

        self.visible_rows = 0
        self.reveal_elapsed = 0.0
        self.is_revealing = False
        self.logs: deque[str] = deque(maxlen=5)
        self.logs.append("Giao diện đã sẵn sàng.")

        self.button_rects: dict[str, pygame.Rect] = {}
        self.pressed_button: str | None = None
        self.running = True

    # ------------------------------------------------------------------
    # State and solver control
    # ------------------------------------------------------------------
    def add_log(self, message: str) -> None:
        self.logs.appendleft(message)

    def change_algorithm(self, algorithm: str) -> None:
        if self.busy or algorithm == self.algorithm:
            return
        self.algorithm = algorithm
        maximum = maximum_board_size(algorithm)
        self.n = min(self.n, maximum)
        self.reset(keep_log=True)
        name = "Glucose3 (SAT)" if algorithm == "glucose3" else "Min-Conflicts"
        self.status_detail = f"Đã chọn {name}. Kích thước N hiện tại: {self.n}."
        self.add_log(f"Đổi thuật toán: {name}.")

    def change_n(self, delta: int) -> None:
        if self.busy:
            return
        maximum = maximum_board_size(self.algorithm)
        new_n = max(MIN_BOARD_SIZE, min(maximum, self.n + delta))
        if new_n != self.n:
            self.n = new_n
            self.reset(keep_log=True)
            self.status_detail = f"Kích thước bàn cờ được đặt thành {self.n} × {self.n}."
            self.add_log(f"Thay đổi kích thước bàn cờ: N = {self.n}.")

    def change_strategy(self, strategy: str) -> None:
        if self.busy or self.algorithm != "min_conflicts":
            return
        if strategy not in MinConflictsSolver.VALID_STRATEGIES:
            return
        if strategy != self.strategy:
            self.strategy = strategy
            self.reset(keep_log=True)
            label = "Chọn hàng xung đột nhiều nhất" if strategy == "most_conflicted" else "Chọn hàng ngẫu nhiên"
            self.status_detail = f"Chiến lược Min-Conflicts: {label.lower()}."
            self.add_log(f"Đổi chiến lược: {label}.")

    def start_solver(self) -> None:
        if self.busy:
            return
        try:
            validate_ui_board_size(self.n, self.algorithm)
        except ValueError as exc:
            self.status = "Tham số không hợp lệ"
            self.status_detail = str(exc)
            return

        self.result = None
        self.board = None
        self.positions = None
        self.error_message = None
        self.visible_rows = 0
        self.is_revealing = False
        self.busy = True
        self.status = "Đang tìm lời giải..."
        self.status_detail = "Thuật toán đang chạy ở tiến trình nền; giao diện vẫn phản hồi."
        self.worker_started_at = perf_counter()
        self.elapsed_live = 0.0
        self.add_log(f"Bắt đầu giải N = {self.n} bằng {self.algorithm_label()}.")

        algorithm = self.algorithm
        n = self.n
        strategy = self.strategy

        def worker() -> None:
            try:
                if algorithm == "glucose3":
                    # Import lazily so the GUI can still launch on Windows
                    # systems where Code Integrity blocks PySAT's native module.
                    from .sat_solver import Glucose3NQueensSolver

                    result = Glucose3NQueensSolver().solve(n)
                    self.result_queue.put(("sat_result", result))
                else:
                    result = MinConflictsSolver(strategy=strategy).solve(
                        n=n,
                        max_steps=10_000,
                        max_restarts=5,
                    )
                    self.result_queue.put(("min_conflicts_result", result))
            except Exception as exc:  # Surface native solver/environment errors in the UI.
                self.result_queue.put(("error", f"{type(exc).__name__}: {exc}"))

        threading.Thread(target=worker, name="nqueens-solver", daemon=True).start()

    def process_solver_result(self) -> None:
        try:
            kind, payload = self.result_queue.get_nowait()
        except queue.Empty:
            return

        self.busy = False
        self.elapsed_live = perf_counter() - self.worker_started_at

        if kind == "error":
            self.error_message = str(payload)
            self.status = "Không thể chạy thuật toán"
            self.status_detail = self.error_message
            if self.algorithm == "glucose3" and ("pysolvers" in self.error_message.lower() or ".pyd" in self.error_message.lower()):
                self.status_detail = "PySAT/Glucose3 bị hệ điều hành chặn khi nạp thư viện native. Hãy thử Min-Conflicts hoặc chạy trên Ubuntu/GitHub Actions."
            self.add_log("Lỗi khi chạy solver; xem thông báo trạng thái.")
            return

        self.result = payload
        solved = bool(payload.satisfiable) if kind == "sat_result" else bool(payload.solved)
        positions = payload.positions

        if solved and positions is not None:
            if not NQueensValidator.is_valid_positions(positions, self.n):
                self.status = "Lời giải không hợp lệ"
                self.status_detail = "Bộ kiểm tra độc lập từ chối cấu hình quân hậu do solver trả về."
                self.error_message = self.status_detail
                self.add_log("Phát hiện lời giải không hợp lệ; không hiển thị bàn cờ.")
                return
            self.positions = list(positions)
            self.board = positions_to_board(self.positions, self.n)
            self.status = "Đã tìm thấy lời giải hợp lệ"
            self.status_detail = "Lời giải đã vượt qua bộ kiểm tra độc lập N-Queens."
            self.visible_rows = 0
            self.is_revealing = True
            self.reveal_elapsed = 0.0
            self.add_log(f"Tìm thấy lời giải hợp lệ cho N = {self.n}.")
        else:
            self.status = "Chưa tìm thấy lời giải"
            self.status_detail = "Solver kết thúc trong giới hạn tìm kiếm hiện tại; điều này không đồng nghĩa bài toán vô nghiệm."
            self.add_log("Không tìm thấy lời giải trong ngân sách tìm kiếm hiện tại.")

    def reset(self, keep_log: bool = False) -> None:
        if self.busy:
            return
        self.result = None
        self.board = None
        self.positions = None
        self.status = "Sẵn sàng"
        self.status_detail = "Chọn thuật toán và nhấn Bắt đầu để tìm lời giải."
        self.error_message = None
        self.elapsed_live = 0.0
        self.visible_rows = 0
        self.is_revealing = False
        if not keep_log:
            self.logs.clear()
            self.logs.append("Đã đặt lại bàn cờ.")

    def show_all_solution(self) -> None:
        if self.board is not None:
            self.visible_rows = self.n
            self.is_revealing = False
            self.add_log("Đang hiển thị toàn bộ lời giải.")

    def replay_solution(self) -> None:
        if self.board is not None:
            self.visible_rows = 0
            self.is_revealing = True
            self.reveal_elapsed = 0.0
            self.add_log("Phát lại hiệu ứng hiển thị lời giải theo hàng.")

    def algorithm_label(self) -> str:
        return "Glucose3 (SAT)" if self.algorithm == "glucose3" else "Min-Conflicts"

    def update(self, dt: float) -> None:
        self.animation_time += dt
        self.process_solver_result()
        if self.busy:
            self.elapsed_live = perf_counter() - self.worker_started_at
        if self.is_revealing and self.board is not None:
            self.reveal_elapsed += dt
            while self.reveal_elapsed >= 0.075 and self.visible_rows < self.n:
                self.reveal_elapsed -= 0.075
                self.visible_rows += 1
            if self.visible_rows >= self.n:
                self.is_revealing = False

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------
    def draw_text(self, text: str, x: int, y: int, color=TEXT, font=None) -> None:
        font = font or self.font_body
        surface = font.render(str(text), True, color)
        self.screen.blit(surface, (x, y))

    def draw_centered(self, text: str, rect: pygame.Rect, color=TEXT, font=None) -> None:
        font = font or self.font_body
        surface = font.render(str(text), True, color)
        self.screen.blit(surface, surface.get_rect(center=rect.center))

    def wrap_text(self, text: str, font: pygame.font.Font, max_width: int) -> list[str]:
        """Wrap text using actual rendered pixel width, not character estimates."""
        words = str(text).split()
        if not words:
            return [""]
        lines: list[str] = []
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
        return lines

    def draw_card(self, rect: pygame.Rect, fill=SURFACE, border=BORDER, radius=16) -> None:
        pygame.draw.rect(self.screen, fill, rect, border_radius=radius)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=radius)

    def draw_button(self, key: str, rect: pygame.Rect, label: str, active: bool = False,
                    enabled: bool = True, primary: bool = False) -> None:
        """Draw a button with clear idle, hover, pressed and selected states."""
        self.button_rects[key] = rect
        hovered = enabled and rect.collidepoint(pygame.mouse.get_pos())
        pressed = enabled and getattr(self, "pressed_button", None) == key and hovered

        if not enabled:
            fill, text_color, border = (235, 239, 245), (157, 169, 184), (226, 232, 239)
        elif primary:
            if pressed:
                fill = (25, 66, 151)
            elif hovered:
                fill = PRIMARY_DARK
            else:
                fill = PRIMARY
            text_color, border = (255, 255, 255), fill
        elif active:
            if pressed:
                fill = (194, 231, 224)
            elif hovered:
                fill = (207, 239, 233)
            else:
                fill = TEAL_LIGHT
            text_color, border = TEAL, (157, 218, 207)
        else:
            if pressed:
                fill = (216, 229, 245)
            elif hovered:
                fill = (232, 241, 252)
            else:
                fill = SURFACE_ALT
            text_color = PRIMARY_DARK if hovered or pressed else TEXT
            border = (160, 190, 224) if hovered or pressed else BORDER

        if enabled and not pressed:
            shadow = rect.move(0, 2)
            pygame.draw.rect(self.screen, (224, 231, 240), shadow, border_radius=10)
        pygame.draw.rect(self.screen, fill, rect, border_radius=10)
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=10)
        if hovered and enabled:
            pygame.draw.line(
                self.screen, (255, 255, 255),
                (rect.x + 12, rect.y + 2), (rect.right - 12, rect.y + 2), 2,
            )
            pygame.draw.rect(self.screen, border, rect.inflate(2, 2), width=1, border_radius=11)

        # A slim accent bar makes the selected algorithm/strategy unmistakable.
        if active and enabled and not primary:
            marker = pygame.Rect(rect.centerx - 13, rect.bottom - 4, 26, 3)
            pygame.draw.rect(self.screen, TEAL, marker, border_radius=2)

        self.draw_centered(label, rect, text_color, self.font_small)


    def draw_header(self) -> None:
        self.draw_text("N-QUEENS LAB", 32, 22, TEXT, self.font_title)
        self.draw_text("TRỰC QUAN HÓA LOGIC MỆNH ĐỀ  •  SAT SOLVING  •  LOCAL SEARCH", 34, 66, MUTED, self.font_small)
        tag = pygame.Rect(1120, 34, 214, 32)
        pygame.draw.rect(self.screen, TEAL_LIGHT, tag, border_radius=16)
        self.draw_centered("AI FINAL PROJECT  |  TASK 01", tag, TEAL, self.font_tiny)
        pygame.draw.line(self.screen, BORDER, (30, 91), (1336, 91), 1)

    def draw_toolbar(self) -> None:
        # Algorithm selector.
        self.draw_card(pygame.Rect(30, 107, 420, 62), fill=SURFACE)
        self.draw_text("THUẬT TOÁN", 46, 113, MUTED, self.font_tiny)
        self.draw_button("algo_sat", pygame.Rect(44, 132, 190, 28), "Glucose3  ·  SAT",
                         active=self.algorithm == "glucose3", enabled=not self.busy)
        self.draw_button("algo_mc", pygame.Rect(242, 132, 194, 28), "Min-Conflicts",
                         active=self.algorithm == "min_conflicts", enabled=not self.busy)

        # Board size selector.
        self.draw_card(pygame.Rect(465, 107, 205, 62), fill=SURFACE)
        self.draw_text("KÍCH THƯỚC BÀN CỜ", 480, 113, MUTED, self.font_tiny)
        self.draw_button("n_minus", pygame.Rect(480, 132, 30, 28), "−", enabled=not self.busy and self.n > MIN_BOARD_SIZE)
        n_rect = pygame.Rect(517, 132, 97, 28)
        pygame.draw.rect(self.screen, SURFACE_ALT, n_rect, border_radius=8)
        self.draw_centered(f"N = {self.n}", n_rect, TEXT, self.font_heading)
        self.draw_button("n_plus", pygame.Rect(621, 132, 30, 28), "+", enabled=not self.busy and self.n < maximum_board_size(self.algorithm))

        # Variable-selection strategy.
        self.draw_card(pygame.Rect(685, 107, 325, 62), fill=SURFACE)
        self.draw_text("CHIẾN LƯỢC CHỌN BIẾN", 700, 113, MUTED, self.font_tiny)
        enabled = self.algorithm == "min_conflicts" and not self.busy
        self.draw_button("strategy_random", pygame.Rect(700, 132, 142, 28), "Ngẫu nhiên",
                         active=self.strategy == "random", enabled=enabled)
        self.draw_button("strategy_most", pygame.Rect(850, 132, 145, 28), "Nhiều xung đột",
                         active=self.strategy == "most_conflicted", enabled=enabled)

        self.draw_button("solve", pygame.Rect(1025, 107, 170, 62), "▶  BẮT ĐẦU GIẢI",
                         enabled=not self.busy, primary=True)
        self.draw_button("reset", pygame.Rect(1205, 107, 131, 62), "↺  ĐẶT LẠI",
                         enabled=not self.busy)

    def draw_queen(self, rect: pygame.Rect) -> None:
        """Draw a gold crown with a soft, animated halo for presentation."""
        cx, cy = rect.center
        size = min(rect.width, rect.height)

        # For dense boards, use a compact high-contrast marker to avoid visual noise.
        if size <= 12:
            radius = max(2, int(size * 0.27))
            pygame.draw.circle(self.screen, (255, 242, 211), (cx, cy), radius + 2)
            pygame.draw.circle(self.screen, (222, 145, 34), (cx, cy), radius)
            pygame.draw.circle(self.screen, (255, 255, 255), (cx, cy), max(1, radius // 2), 1)
            return

        pulse = 0.5 + 0.5 * sin(self.animation_time * 3.2)
        halo_radius = max(7, int(size * (0.39 + 0.035 * pulse)))
        glow_size = halo_radius * 2 + 8
        glow = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
        glow_center = (glow_size // 2, glow_size // 2)
        pygame.draw.circle(
            glow, (255, 190, 70, int(24 + 18 * pulse)), glow_center, halo_radius + 4
        )
        pygame.draw.circle(
            glow, (255, 221, 151, int(36 + 24 * pulse)), glow_center,
            max(3, int(halo_radius * 0.68)),
        )
        self.screen.blit(glow, (cx - glow_size // 2, cy - glow_size // 2))

        # Small medallion and drop shadow keep the queen distinct from both squares.
        medallion_radius = max(5, int(size * 0.30))
        pygame.draw.circle(self.screen, (255, 246, 224), (cx, cy), medallion_radius)
        pygame.draw.circle(self.screen, (239, 191, 104), (cx, cy), medallion_radius, 1)
        shadow_rect = pygame.Rect(
            cx - int(size * 0.23), cy + int(size * 0.12),
            max(7, int(size * 0.46)), max(3, int(size * 0.13)),
        )
        pygame.draw.ellipse(self.screen, (151, 116, 60), shadow_rect)

        crown_w = max(8, int(size * 0.58))
        crown_h = max(8, int(size * 0.48))
        left = cx - crown_w // 2
        right = cx + crown_w // 2
        top = cy - int(crown_h * 0.62)
        bottom = cy + int(crown_h * 0.30)
        points = [
            (left, bottom),
            (left + int(crown_w * 0.10), top + int(crown_h * 0.38)),
            (cx - int(crown_w * 0.22), top + int(crown_h * 0.55)),
            (cx, top),
            (cx + int(crown_w * 0.22), top + int(crown_h * 0.55)),
            (right - int(crown_w * 0.10), top + int(crown_h * 0.38)),
            (right, bottom),
        ]
        pygame.draw.polygon(self.screen, (255, 190, 68), points)
        pygame.draw.polygon(self.screen, (128, 77, 20), points, width=2)
        base_rect = pygame.Rect(left - 1, bottom - 1, crown_w + 2, max(4, int(size * 0.12)))
        pygame.draw.rect(self.screen, (224, 145, 34), base_rect, border_radius=3)
        pygame.draw.rect(self.screen, (128, 77, 20), base_rect, width=1, border_radius=3)

        jewel_y = top + max(2, int(crown_h * 0.17))
        jewel_radius = max(1, int(size * 0.045))
        for jewel_x in (left + int(crown_w * 0.10), cx, right - int(crown_w * 0.10)):
            pygame.draw.circle(self.screen, (255, 250, 226), (jewel_x, jewel_y), jewel_radius)
        pygame.draw.line(
            self.screen, (255, 235, 177),
            (left + 3, bottom - 2), (right - 3, bottom - 2), max(1, size // 28),
        )

    def draw_board(self) -> None:
        self.draw_card(BOARD_PANEL)
        self.draw_text("BÀN CỜ N-QUEENS", 52, 209, TEXT, self.font_heading)
        self.draw_text("Mỗi hàng chứa một hậu; không có hai hậu cùng cột hoặc đường chéo.", 52, 235, MUTED, self.font_small)

        cell = board_cell_size(BOARD_PIXELS, self.n)
        board_size = cell * self.n
        left = BOARD_PANEL.x + (BOARD_PANEL.width - board_size) // 2
        top = BOARD_TOP + (BOARD_PIXELS - board_size) // 2
        board_rect = pygame.Rect(left, top, board_size, board_size)
        self.board_rect = board_rect

        # Coordinate labels are kept sparse on large boards for legibility.
        label_step = 1 if self.n <= 16 else (5 if self.n <= 35 else 10)
        for index in range(self.n):
            if index % label_step != 0 and index != self.n - 1:
                continue
            if cell >= 17:
                label = str(index + 1)
                top_label = self.font_tiny.render(label, True, MUTED)
                self.screen.blit(top_label, top_label.get_rect(center=(left + index * cell + cell // 2, top - 13)))
                left_label = self.font_tiny.render(label, True, MUTED)
                self.screen.blit(left_label, left_label.get_rect(center=(left - 15, top + index * cell + cell // 2)))

        frame_rect = board_rect.inflate(20, 20)
        pygame.draw.rect(self.screen, (207, 219, 233), frame_rect.move(0, 6), border_radius=15)
        pygame.draw.rect(self.screen, (252, 254, 255), frame_rect, border_radius=15)
        pygame.draw.rect(self.screen, (72, 105, 145), frame_rect, width=2, border_radius=15)
        for row in range(self.n):
            for col in range(self.n):
                rect = pygame.Rect(left + col * cell, top + row * cell, cell, cell)
                fill = BOARD_LIGHT if (row + col) % 2 == 0 else BOARD_DARK
                is_reveal_focus = (
                    self.is_revealing
                    and self.positions is not None
                    and row == self.visible_rows - 1
                    and col == self.positions[row]
                )
                if is_reveal_focus:
                    fill = (213, 244, 237)
                pygame.draw.rect(self.screen, fill, rect)
                if cell >= 12:
                    pygame.draw.rect(self.screen, BOARD_LINE, rect, width=1)
                if is_reveal_focus and cell >= 14:
                    focus_rect = rect.inflate(-4, -4)
                    pygame.draw.rect(self.screen, TEAL, focus_rect, width=3, border_radius=4)
                    pygame.draw.rect(self.screen, (255, 255, 255), focus_rect.inflate(-4, -4), width=1, border_radius=3)
                if self.board is not None and row < self.visible_rows and self.board[row][col] == 1:
                    self.draw_queen(rect)
        pygame.draw.rect(self.screen, (172, 190, 208), board_rect, width=2)

        if self.board is None:
            label = "Bàn cờ đang chờ lời giải" if not self.busy else "Solver đang xử lý — vui lòng chờ kết quả"
            self.draw_text(label, BOARD_PANEL.x + 52, BOARD_PANEL.bottom - 36, MUTED, self.font_small)
        elif self.is_revealing:
            label = f"Đang hé lộ lời giải: {self.visible_rows}/{self.n} hàng  ·  ô viền xanh là vị trí hậu vừa xuất hiện"
            self.draw_text(label, BOARD_PANEL.x + 52, BOARD_PANEL.bottom - 36, TEAL, self.font_small)
        else:
            self.draw_text("LỜI GIẢI ĐÃ ĐƯỢC KIỂM TRA ĐỘC LẬP", BOARD_PANEL.x + 52, BOARD_PANEL.bottom - 36, GREEN, self.font_small)

    def draw_metric(self, rect: pygame.Rect, label: str, value: str, accent=PRIMARY,
                    emphasized: bool = False) -> None:
        """Draw a compact stat card; the primary metric receives stronger emphasis."""
        tint_by_accent = {
            PRIMARY: (239, 245, 255),
            TEAL: (235, 248, 245),
            AMBER: (255, 248, 231),
            GREEN: (235, 248, 240),
            RED: (255, 239, 239),
        }
        fill = tint_by_accent.get(accent, SURFACE_ALT) if emphasized else SURFACE
        border = accent if emphasized else BORDER
        self.draw_card(rect, fill=fill, border=border, radius=13)
        pygame.draw.rect(
            self.screen,
            accent,
            pygame.Rect(rect.x + 1, rect.y + 12, 4, rect.height - 24),
            border_radius=2,
        )

        value_font = self.font_metric
        max_value_width = rect.width - 28
        if value_font.size(str(value))[0] > max_value_width:
            value_font = self.font_heading

        if rect.width >= 300:
            # A wide final card creates a clear second tier beneath the two
            # compact KPIs above it.
            self.draw_text(label.upper(), rect.x + 16, rect.y + 28, MUTED, self.font_tiny)
            value_width = value_font.size(str(value))[0]
            self.draw_text(value, rect.right - value_width - 18,
                           rect.y + (rect.height - value_font.get_height()) // 2,
                           TEXT, value_font)
        else:
            label_lines = self.wrap_text(label.upper(), self.font_tiny, rect.width - 27)
            line_height = max(13, self.font_tiny.get_linesize())
            for index, line in enumerate(label_lines[:2]):
                self.draw_text(line, rect.x + 14, rect.y + 10 + index * line_height, MUTED, self.font_tiny)
            value_y = rect.bottom - value_font.get_height() - 9
            self.draw_text(value, rect.x + 14, value_y, TEXT, value_font)


    def current_metrics(self) -> tuple[tuple[str, str, Any], ...]:
        """Return three useful measurements; execution state is shown above."""
        if self.busy:
            return (
                ("Kích thước bàn cờ", f"{self.n} × {self.n}", TEAL),
                ("Số ô / biến", f"{self.n * self.n:,}", PRIMARY),
                ("Thời gian đang chạy", format_elapsed(self.elapsed_live), AMBER),
            )
        if self.result is None:
            return (
                ("Kích thước bàn cờ", f"{self.n} × {self.n}", TEAL),
                ("Số ô / biến", f"{self.n * self.n:,}", PRIMARY),
                ("Thời gian", "—", AMBER),
            )
        if self.algorithm == "glucose3":
            result = self.result
            return (
                ("Số biến Boolean", f"{result.num_variables:,}", PRIMARY),
                ("Số mệnh đề CNF", f"{result.num_clauses:,}", TEAL),
                ("Thời gian giải", format_elapsed(result.solve_time_seconds), AMBER),
            )
        result = self.result
        return (
            ("Số bước tìm kiếm", f"{result.steps:,}", PRIMARY),
            ("Số lần khởi động lại", str(result.restarts), TEAL),
            ("Thời gian chạy", format_elapsed(result.elapsed_time_seconds), AMBER),
        )


    def status_palette(self) -> tuple[tuple[int, int, int], tuple[int, int, int], str]:
        """Map solver state to a semantic color and a short presentation label."""
        if self.busy:
            return PRIMARY, PRIMARY_LIGHT, "ĐANG CHẠY"
        status_text = self.status.lower()
        if self.error_message or any(word in status_text for word in ("lỗi", "không hợp lệ", "không thể")):
            return RED, RED_LIGHT, "THẤT BẠI"
        if self.board is not None:
            return GREEN, GREEN_LIGHT, "THÀNH CÔNG"
        if self.result is not None:
            # A search-budget stop is not proof that the CSP/SAT instance is
            # unsatisfiable, so use a caution color rather than a hard error.
            return AMBER, AMBER_LIGHT, "CHƯA CÓ LỜI GIẢI"
        return MUTED, SURFACE_ALT, "SẴN SÀNG"

    def draw_status_icon(self, center: tuple[int, int], color, status_tag: str) -> None:
        """Draw a small semantic status icon without relying on external assets."""
        x, y = center
        pygame.draw.circle(self.screen, color, (x, y), 11)
        pygame.draw.circle(self.screen, (255, 255, 255), (x, y), 11, 1)
        if status_tag == "THÀNH CÔNG":
            pygame.draw.lines(self.screen, (255, 255, 255), False,
                              [(x - 5, y), (x - 1, y + 4), (x + 6, y - 5)], 2)
        elif status_tag == "THẤT BẠI":
            pygame.draw.line(self.screen, (255, 255, 255), (x - 4, y - 4), (x + 4, y + 4), 2)
            pygame.draw.line(self.screen, (255, 255, 255), (x + 4, y - 4), (x - 4, y + 4), 2)
        elif status_tag == "ĐANG CHẠY":
            phase = int(self.animation_time * 8) % 3
            for index in range(3):
                bar_h = 3 + (3 if index == phase else 0)
                bar_x = x - 5 + index * 5
                pygame.draw.rect(self.screen, (255, 255, 255),
                                 pygame.Rect(bar_x, y + 4 - bar_h, 3, bar_h), border_radius=1)
        elif status_tag == "CHƯA CÓ LỜI GIẢI":
            pygame.draw.line(self.screen, (255, 255, 255), (x, y - 5), (x, y + 2), 2)
            pygame.draw.circle(self.screen, (255, 255, 255), (x, y + 6), 1)
        else:
            pygame.draw.circle(self.screen, (255, 255, 255), (x, y), 3)

    def draw_info_panel(self) -> None:
        self.draw_card(INFO_PANEL)
        self.draw_text("KẾT QUẢ & PHÂN TÍCH", 832, 209, TEXT, self.font_heading)

        status_rect = pygame.Rect(830, 242, 486, 72)
        status_color, status_fill, status_tag = self.status_palette()
        self.draw_card(status_rect, fill=status_fill, border=status_color, radius=13)
        pygame.draw.rect(
            self.screen,
            status_color,
            pygame.Rect(status_rect.x + 1, status_rect.y + 12, 4, status_rect.height - 24),
            border_radius=2,
        )
        self.draw_status_icon((status_rect.x + 27, status_rect.y + 27), status_color, status_tag)

        tag_width = max(92, self.font_tiny.size(status_tag)[0] + 18)
        tag_rect = pygame.Rect(status_rect.right - tag_width - 12, status_rect.y + 10, tag_width, 20)
        pygame.draw.rect(self.screen, status_color, tag_rect, border_radius=10)
        self.draw_centered(status_tag, tag_rect, (255, 255, 255), self.font_tiny)

        title_x = status_rect.x + 46
        title_max_width = tag_rect.x - title_x - 10
        title_font = self.font_heading
        if title_font.size(self.status)[0] > title_max_width:
            title_font = self.font_small
        self.draw_text(self.status, title_x, status_rect.y + 9, status_color, title_font)

        detail_width = status_rect.right - 16 - (tag_rect.width if tag_rect.x < status_rect.centerx else 0)
        detail_lines = self.wrap_text(self.status_detail, self.font_tiny, min(status_rect.width - 30, detail_width))
        line_height = self.font_tiny.get_linesize()
        for index, line in enumerate(detail_lines[:2]):
            self.draw_text(line, status_rect.x + 15, status_rect.y + 39 + index * line_height, MUTED, self.font_tiny)

        if self.busy:
            # Indeterminate progress: show activity, not a fabricated percentage.
            track = pygame.Rect(status_rect.x + 15, status_rect.bottom - 4, status_rect.width - 30, 2)
            pygame.draw.rect(self.screen, (207, 222, 241), track, border_radius=2)
            segment_w = max(48, track.width // 4)
            travel = track.width - segment_w
            segment_x = track.x + int((self.animation_time * 0.65 % 1.0) * travel)
            pygame.draw.rect(self.screen, status_color,
                             pygame.Rect(segment_x, track.y, segment_w, track.height), border_radius=2)

        metrics = self.current_metrics()
        metric_rects = [
            pygame.Rect(830, 328, 235, 76),
            pygame.Rect(1080, 328, 236, 76),
            pygame.Rect(830, 416, 486, 76),
        ]
        for index, (rect, item) in enumerate(zip(metric_rects, metrics)):
            self.draw_metric(rect, item[0], item[1], item[2], emphasized=(index == 0))

        # Method explanation.
        method_rect = pygame.Rect(830, 506, 486, 132)
        self.draw_card(method_rect, fill=SURFACE_ALT, radius=12)
        self.draw_text("THUẬT TOÁN ĐANG CHỌN", 846, 520, MUTED, self.font_tiny)
        if self.algorithm == "glucose3":
            title = "Glucose3 · SAT Solver"
            lines = [
                "Mã hóa mỗi ô thành một biến Boolean và chuyển",
                "các ràng buộc quân hậu thành mệnh đề CNF.",
                "Glucose3 tìm mô hình thỏa mãn công thức logic.",
            ]
        else:
            title = "Min-Conflicts · Local Search"
            strategy_text = "hàng có nhiều xung đột nhất" if self.strategy == "most_conflicted" else "hàng xung đột ngẫu nhiên"
            lines = [
                f"Chọn {strategy_text}, sau đó chuyển hậu đến cột",
                "có số xung đột thấp nhất; có thể khởi động lại",
                "khi vượt quá giới hạn bước tìm kiếm.",
            ]
        self.draw_text(title, 846, 540, PRIMARY, self.font_heading)
        for index, line in enumerate(lines):
            self.draw_text(line, 846, 566 + index * 17, MUTED, self.font_tiny)

        # Replay controls and activity log.
        self.draw_text("HIỂN THỊ LỜI GIẢI", 832, 655, TEXT, self.font_small)
        solution_enabled = self.board is not None and not self.busy
        self.draw_button("show_all", pygame.Rect(830, 678, 145, 32), "Hiện toàn bộ", enabled=solution_enabled)
        self.draw_button("replay", pygame.Rect(985, 678, 145, 32), "Phát lại", enabled=solution_enabled)
        self.draw_text("LỊCH SỬ HOẠT ĐỘNG", 832, 727, TEXT, self.font_small)
        for index, message in enumerate(list(self.logs)[:3]):
            self.draw_text(f"• {message}", 834, 750 + index * 18, MUTED, self.font_tiny)


    def draw_footer(self) -> None:
        self.draw_text("N-Queens Lab  ·  PySAT / Glucose3  ·  Min-Conflicts  ·  Pygame", 32, 817, MUTED, self.font_tiny)
        limit = f"Giới hạn demo: N = {MIN_BOARD_SIZE}–{maximum_board_size(self.algorithm)}"
        self.draw_text(limit, 1150, 817, MUTED, self.font_tiny)

    def draw(self) -> None:
        self.screen.fill(BG)
        self.draw_header()
        self.draw_toolbar()
        self.draw_board()
        self.draw_info_panel()
        self.draw_footer()
        pygame.display.flip()

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_click(self, position: tuple[int, int]) -> None:
        for key, rect in self.button_rects.items():
            if not rect.collidepoint(position):
                continue
            if key == "algo_sat":
                self.change_algorithm("glucose3")
            elif key == "algo_mc":
                self.change_algorithm("min_conflicts")
            elif key == "n_minus":
                self.change_n(-1)
            elif key == "n_plus":
                self.change_n(1)
            elif key == "strategy_random":
                self.change_strategy("random")
            elif key == "strategy_most":
                self.change_strategy("most_conflicted")
            elif key == "solve":
                self.start_solver()
            elif key == "reset":
                self.reset()
            elif key == "show_all":
                self.show_all_solution()
            elif key == "replay":
                self.replay_solution()
            return

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.pressed_button = next(
                        (key for key, rect in self.button_rects.items() if rect.collidepoint(event.pos)),
                        None,
                    )
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    pressed_key = self.pressed_button
                    pressed_rect = self.button_rects.get(pressed_key) if pressed_key else None
                    if pressed_rect is not None and pressed_rect.collidepoint(event.pos):
                        self.handle_click(event.pos)
                    self.pressed_button = None
                elif event.type == pygame.KEYDOWN and not self.busy:
                    if event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                        self.change_n(1)
                    elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                        self.change_n(-1)
                    elif event.key == pygame.K_RETURN:
                        self.start_solver()
                    elif event.key == pygame.K_r:
                        self.reset()
            self.update(dt)
            self.draw()
        pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="N-Queens interactive visualizer")
    parser.add_argument("--n", type=int, default=8, help="Initial board size (4–50; Glucose3 is capped at 20 in the UI).")
    args = parser.parse_args()
    if not MIN_BOARD_SIZE <= args.n <= MAX_MIN_CONFLICTS_BOARD_SIZE:
        parser.error(f"--n must be between {MIN_BOARD_SIZE} and {MAX_MIN_CONFLICTS_BOARD_SIZE}.")
    app = NQueensApp(initial_n=args.n)
    app.run()


if __name__ == "__main__":
    main()
