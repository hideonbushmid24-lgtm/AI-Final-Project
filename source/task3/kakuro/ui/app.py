
from __future__ import annotations

from collections import Counter
from time import perf_counter

import math

import pygame

from ..puzzle import build_puzzle
from ..propagation import create_initial_domains
from ..solver import SolveResult, SolverEvent, solve
from ..demo_puzzle import build_backtracking_demo


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

WINDOW_WIDTH = 1420
WINDOW_HEIGHT = 850

BOARD_X = 35
BOARD_Y = 135
CELL_SIZE = 60

PANEL_X = 625

BACKGROUND = (9, 16, 29)
PANEL = (17, 28, 45)
PANEL_LIGHT = (26, 42, 63)

WHITE_CELL = (238, 241, 246)
BLACK_CELL = (11, 20, 34)

TEXT = (235, 244, 255)
MUTED = (140, 163, 189)

ACCENT = (57, 190, 245)
GREEN = (48, 208, 156)
ORANGE = (255, 185, 80)
RED = (255, 92, 110)

GRID = (79, 104, 132)

TASK3_PRESENTATION_VERSION = 3

BUTTONS = [
    ("Run Solver", "run"),
    ("Step", "step"),
    ("Play", "play"),
    ("Pause", "pause"),
    ("Reset", "reset"),
]


\
def load_sharp_font(size: int, bold: bool = False, mono: bool = False) -> pygame.font.Font:
    """Load a real system font file for crisp, predictable presentation text."""
    families = ("consolas", "dejavusansmono", "couriernew") if mono else ("segoeui", "arial", "dejavusans")
    for family in families:
        font_path = pygame.font.match_font(family, bold=bold)
        if font_path:
            return pygame.font.Font(font_path, size)
    return pygame.font.SysFont("monospace" if mono else "sans", size, bold=bold)

class KakuroApp:

    def __init__(self):
        pygame.init()

        pygame.display.set_caption("KAKURO // TACTICAL CSP LAB")

        self.screen = pygame.display.set_mode(
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            pygame.RESIZABLE,
        )

        self.clock = pygame.time.Clock()

        self.font_title = load_sharp_font(36, bold=True)
        self.font_heading = load_sharp_font(22, bold=True)
        self.font_normal = load_sharp_font(17)
        self.font_small = load_sharp_font(14)
        self.font_digit = load_sharp_font(29, bold=True)
        self.font_candidate = load_sharp_font(14, bold=True)
        self.font_mono = load_sharp_font(13, mono=True)
        self.font_micro = load_sharp_font(11, bold=True)
        self.font_metric = load_sharp_font(19, bold=True)

        self.mode = "reference"
        self.puzzle = build_puzzle()

        self.result: SolveResult | None = None
        self.events: tuple[SolverEvent, ...] = ()

        self.domains = create_initial_domains(self.puzzle)
        self.solution: dict[tuple[int, int], int] = {}

        self.selected_cell = min(self.puzzle.white_cells)
        self.last_cell = None

        self.event_index = 0
        self.history: list[SolverEvent] = []

        self.started = False
        self.solved = False
        self.playing = False

        self.speed = 12
        self.playback_accumulator = 0.0

        self.elapsed_seconds = 0.0
        self.status_message = "Ready. Click Run Solver to begin."

        self.button_rects: dict[str, pygame.Rect] = {}
        self.pressed_action: str | None = None

        self.running = True

    # -----------------------------------------------------
    # Solver control
    # -----------------------------------------------------

    def start_solver(self):
        """Run the solver once and prepare its event sequence."""

        start = perf_counter()

        self.result = solve(
            self.puzzle,
            max_nodes=100_000,
        )

        self.elapsed_seconds = perf_counter() - start

        self.events = self.result.events

        self.domains = create_initial_domains(self.puzzle)
        self.solution = {}

        self.event_index = 0
        self.history.clear()

        self.last_cell = None

        self.started = True
        self.solved = False
        self.playing = False

        self.playback_accumulator = 0.0

        self.status_message = (
            f"Solver prepared: {len(self.events)} events."
        )

    def reset(self):
        self.result = None
        self.events = ()

        self.domains = create_initial_domains(self.puzzle)
        self.solution = {}

        self.event_index = 0
        self.history.clear()

        self.last_cell = None

        self.started = False
        self.solved = False
        self.playing = False

        self.playback_accumulator = 0.0
        self.elapsed_seconds = 0.0

        self.status_message = "Reset complete."

    def switch_puzzle(self, mode: str):
        if mode == self.mode:
            return

        if mode == "reference":
            self.puzzle = build_puzzle()

        elif mode == "demo":
            self.puzzle = build_backtracking_demo()

        else:
            raise ValueError(f"Unknown puzzle mode: {mode}")

        self.mode = mode
        self.reset()

        self.selected_cell = min(self.puzzle.white_cells)

        self.status_message = (
            "Reference 9x9 selected."
            if mode == "reference"
            else "Backtracking Demo selected."
        )

    def apply_event(self, event: SolverEvent):
        """Apply one recorded solver event to the visual state."""

        if event.event_type == "domain_pruned":
            if event.cell is not None:
                self.domains[event.cell] = set(
                    event.remaining_domain
                )

                self.last_cell = event.cell

            self.status_message = (
                f"Constraint Propagation: {event.message}"
            )

        elif event.event_type == "decision":
            if event.cell is not None and event.value is not None:
                self.domains[event.cell] = {event.value}
                self.last_cell = event.cell

            self.status_message = (
                f"Decision at depth {event.depth}: {event.message}"
            )

        elif event.event_type == "backtrack":
            # Restore the exact domain state before the failed branch.
            if event.domains_snapshot:
                self.domains = {
                    cell: set(values)
                    for cell, values in event.domains_snapshot
                }

            self.last_cell = event.cell

            self.status_message = (
                f"Backtracking: {event.message}"
            )

        elif event.event_type == "contradiction":
            self.status_message = (
                f"Contradiction: {event.message}"
            )

        elif event.event_type == "solution":
            self.solution = dict(self.result.solution)
            self.solved = True

            for cell, value in self.solution.items():
                self.domains[cell] = {value}

            self.status_message = (
                "Solution found and independently validated."
            )

        elif event.event_type == "search_limit":
            self.status_message = event.message
            self.playing = False

        elif event.event_type == "invalid_solution":
            self.status_message = event.message

        self.history.append(event)

    def step(self):
        if not self.started:
            self.start_solver()

        if self.event_index >= len(self.events):
            self.playing = False
            return

        event = self.events[self.event_index]

        self.apply_event(event)

        self.event_index += 1

        if self.event_index >= len(self.events):
            self.playing = False

    def play(self):
        if not self.started:
            self.start_solver()

        if self.event_index < len(self.events):
            self.playing = True
            self.status_message = "Playing solver trace..."

    def pause(self):
        self.playing = False
        self.status_message = "Playback paused."

    # -----------------------------------------------------
    # Drawing helpers
    # -----------------------------------------------------

    def draw_background(self):
        """Cached deep-navy backdrop with subtle animated tactical scan lines."""
        width, height = self.screen.get_size()
        cached_size = getattr(self, "_background_size", None)
        if getattr(self, "_background_cache", None) is None or cached_size != (width, height):
            background = pygame.Surface((width, height)).convert()
            top = (8, 17, 31)
            bottom = (12, 22, 37)
            denominator = max(1, height - 1)
            for y in range(height):
                t = y / denominator
                color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
                pygame.draw.line(background, color, (0, y), (width, y))
            self._background_cache = background
            self._background_size = (width, height)

        self.screen.blit(self._background_cache, (0, 0))
        ticks = pygame.time.get_ticks()
        pulse = (math.sin(ticks / 820.0) + 1.0) / 2.0
        grid = (17, 37, 57)
        for x in range(18, width, 36):
            pygame.draw.line(self.screen, grid, (x, 0), (x, height), 1)
        for y in range(12, height, 36):
            pygame.draw.line(self.screen, grid, (0, y), (width, y), 1)

        # Tactical radar rings in the upper-right HUD corner.
        radar_center = (width - 92, 112)
        for radius, color in ((34, (20, 55, 75)), (51, (18, 45, 65)), (68, (15, 37, 56))):
            pygame.draw.circle(self.screen, color, radar_center, radius, 1)
        sweep_angle = (ticks % 5000) / 5000.0 * math.tau
        sweep_end = (
            radar_center[0] + int(math.cos(sweep_angle) * 66),
            radar_center[1] + int(math.sin(sweep_angle) * 66),
        )
        pygame.draw.line(self.screen, (30, int(100 + pulse * 55), 126), radar_center, sweep_end, 2)
        pygame.draw.circle(self.screen, (50, 180, 213), radar_center, 3)

        # One faint scan beam travels across the scene; it stays behind all UI panels.
        scan_x = 35 + int((ticks * 0.035) % max(1, width - 70))
        pygame.draw.line(self.screen, (17, 54, 75), (scan_x, 86), (scan_x - 30, height - 18), 1)

        # Corner brackets frame the play area like a tactical console.
        bracket = (39, 82, 111)
        for x, y, sx, sy in ((18, 92, 1, 1), (width - 19, 92, -1, 1), (18, height - 18, 1, -1), (width - 19, height - 18, -1, -1)):
            pygame.draw.line(self.screen, bracket, (x, y), (x + sx * 18, y), 2)
            pygame.draw.line(self.screen, bracket, (x, y), (x, y + sy * 18), 2)

    def draw_header(self):
        title = "KAKURO"
        self.draw_text(title, 35, 17, TEXT, self.font_title)
        title_width = self.font_title.size(title)[0]
        self.draw_text("// TACTICAL CSP LAB", 43 + title_width, 29, ACCENT, self.font_heading)
        self.draw_text(
            "CONSTRAINT PROPAGATION  /  GAC  /  MRV  /  DEGREE  /  LCV  /  BACKTRACKING",
            39, 64, MUTED, self.font_small,
        )

        badge = pygame.Rect(1090, 24, 265, 34)
        self.draw_chip(badge, f"{self.mode.upper()}  ·  {self.puzzle.size} × {self.puzzle.size}", ACCENT)
        pygame.draw.line(self.screen, (41, 69, 93), (35, 84), (1385, 84), 1)
        ticks = pygame.time.get_ticks()
        pulse = 0.5 + 0.5 * math.sin(ticks / 460.0)
        pygame.draw.circle(self.screen, (52, int(145 + pulse * 75), 185), (1075, 41), 4)

    def draw_chip(self, rect: pygame.Rect, label: str, color=ACCENT):
        fill = tuple(max(0, min(255, int(channel * 0.16 + 8))) for channel in color)
        pygame.draw.rect(self.screen, (5, 12, 22), rect.move(0, 2), border_radius=rect.height // 2)
        pygame.draw.rect(self.screen, fill, rect, border_radius=rect.height // 2)
        pygame.draw.rect(self.screen, color, rect, width=1, border_radius=rect.height // 2)
        rendered = self.font_small.render(str(label), True, color)
        if rect.width >= 72:
            pygame.draw.circle(self.screen, color, (rect.x + 11, rect.centery), 3)
            text_center = (rect.centerx + 4, rect.centery)
        else:
            text_center = rect.center
        self.screen.blit(rendered, rendered.get_rect(center=text_center))

    def draw_glow(self, rect: pygame.Rect, color=ACCENT, strength=34):
        """Layered translucent halo; strength is animated by the caller."""
        pad = 12
        halo = pygame.Surface((rect.width + pad * 2, rect.height + pad * 2), pygame.SRCALPHA)
        bounds = halo.get_rect()
        pygame.draw.rect(halo, (*color, max(5, int(strength * 0.22))), bounds, border_radius=12)
        pygame.draw.rect(
            halo, (*color, max(8, int(strength * 0.48))),
            bounds.inflate(-6, -6), width=3, border_radius=10,
        )
        pygame.draw.rect(
            halo, (*color, max(12, int(strength * 0.75))),
            bounds.inflate(-12, -12), width=2, border_radius=8,
        )
        self.screen.blit(halo, (rect.x - pad, rect.y - pad))

    def draw_wrapped_text(self, text, x, y, max_width, font, color, max_lines=2):
        words = str(text).split()
        lines = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        for line in lines[:max_lines]:
            self.draw_text(line, x, y, color, font)
            y += font.get_linesize() + 3

    def draw_text(
        self,
        text: str,
        x: int,
        y: int,
        color=TEXT,
        font=None,
    ):
        font = font or self.font_normal

        surface = font.render(str(text), True, color)
        self.screen.blit(surface, (x, y))

    def draw_panel(self, rect, color=PANEL):
        shadow = rect.move(0, 5)
        pygame.draw.rect(self.screen, (5, 10, 18), shadow, border_radius=14)
        pygame.draw.rect(self.screen, color, rect, border_radius=14)
        pygame.draw.rect(self.screen, (48, 72, 99), rect, width=1, border_radius=14)
        pygame.draw.rect(
            self.screen, ACCENT,
            pygame.Rect(rect.x + 1, rect.y + 13, 3, max(8, rect.height - 26)),
            border_radius=2,
        )

    def draw_button(
        self,
        rect: pygame.Rect,
        label: str,
        enabled: bool = True,
        active: bool = False,
    ):
        action = next((key for key, value in self.button_rects.items() if value == rect), None)
        hovered = enabled and rect.collidepoint(pygame.mouse.get_pos())
        pressed = enabled and action is not None and getattr(self, "pressed_action", None) == action
        ticks = pygame.time.get_ticks()
        pulse = 0.5 + 0.5 * math.sin(ticks / 260.0)

        if not enabled:
            fill, edge, label_color = (22, 34, 49), (39, 55, 73), (105, 125, 146)
        elif active:
            fill, edge, label_color = (17, 75, 103), (48, 205, 247), (233, 250, 255)
        elif pressed:
            fill, edge, label_color = (19, 60, 88), (58, 181, 225), TEXT
        elif hovered:
            fill, edge, label_color = (34, 66, 91), (67, 181, 226), TEXT
        else:
            fill, edge, label_color = (24, 41, 61), (52, 80, 108), (211, 226, 240)

        if enabled and (hovered or active):
            halo = pygame.Surface((rect.width + 12, rect.height + 12), pygame.SRCALPHA)
            pygame.draw.rect(
                halo, (*edge, 18 + int(pulse * 20)), halo.get_rect(), border_radius=12,
            )
            self.screen.blit(halo, (rect.x - 6, rect.y - 6))
        if enabled and not pressed:
            pygame.draw.rect(self.screen, (4, 10, 18), rect.move(0, 3), border_radius=9)
        pygame.draw.rect(self.screen, fill, rect, border_radius=9)
        pygame.draw.rect(self.screen, edge, rect, width=1, border_radius=9)
        pygame.draw.line(self.screen, edge, (rect.x + 11, rect.y + 2), (rect.right - 11, rect.y + 2), 2)
        if active or hovered or pressed:
            pygame.draw.line(self.screen, edge, (rect.x + 13, rect.bottom - 2), (rect.right - 13, rect.bottom - 2), 2)

        rendered = self.font_small.render(str(label), True, label_color)
        self.screen.blit(rendered, rendered.get_rect(center=rect.center))

    # -----------------------------------------------------
    # Kakuro board
    # -----------------------------------------------------

    def draw_clue_cell(self, row, col, rect):
        pygame.draw.rect(self.screen, (8, 17, 30), rect)
        pygame.draw.polygon(self.screen, (19, 39, 57), [rect.topleft, rect.topright, rect.bottomright])
        pygame.draw.polygon(self.screen, (13, 27, 43), [rect.topleft, rect.bottomleft, rect.bottomright])
        pygame.draw.line(self.screen, (104, 137, 166), rect.topleft, rect.bottomright, 2)
        pygame.draw.line(self.screen, (45, 72, 97), (rect.x + 5, rect.y + 5), (rect.right - 5, rect.bottom - 5), 1)

        clue = self.puzzle.clues.get((row, col))
        if clue is not None:
            if clue.down is not None:
                rendered = self.font_small.render(str(clue.down), True, ORANGE)
                self.screen.blit(rendered, (rect.right - rendered.get_width() - 6, rect.y + 5))
                pygame.draw.circle(self.screen, ORANGE, (rect.right - 8, rect.y + 8), 2)
            if clue.across is not None:
                rendered = self.font_small.render(str(clue.across), True, GREEN)
                self.screen.blit(rendered, (rect.x + 6, rect.bottom - rendered.get_height() - 5))
                pygame.draw.circle(self.screen, GREEN, (rect.x + 8, rect.bottom - 8), 2)
        pygame.draw.rect(self.screen, (54, 82, 109), rect, width=1)

    def draw_white_cell(self, row, col, rect):
        cell = (row, col)
        selected = cell == self.selected_cell
        recently_changed = cell == self.last_cell
        ticks = pygame.time.get_ticks()
        pulse = 0.5 + 0.5 * math.sin(ticks / 330.0)

        if selected:
            self.draw_glow(rect, ACCENT, 28 + int(pulse * 24))
            fill = (226, 243, 253)
        elif recently_changed:
            self.draw_glow(rect, ORANGE, 18 + int(pulse * 16))
            fill = (255, 246, 225)
        else:
            fill = (235, 244, 251)

        pygame.draw.rect(self.screen, fill, rect)
        pygame.draw.line(self.screen, (255, 255, 255), rect.topleft, rect.topright, 2)

        if self.solved and cell in self.solution:
            value = self.solution[cell]
            rendered = self.font_digit.render(str(value), True, (14, 105, 105))
            self.screen.blit(rendered, rendered.get_rect(center=rect.center))
            pygame.draw.circle(self.screen, GREEN, (rect.right - 8, rect.y + 8), 3)
        else:
            domain = sorted(self.domains.get(cell, set()))
            if len(domain) == 1:
                rendered = self.font_digit.render(str(domain[0]), True, (20, 126, 116))
                self.screen.blit(rendered, rendered.get_rect(center=rect.center))
            else:
                for value in domain:
                    mini_col = (value - 1) % 3
                    mini_row = (value - 1) // 3
                    x = rect.x + 9 + mini_col * 18
                    y = rect.y + 5 + mini_row * 17
                    color = (35, 83, 119) if selected else (65, 91, 116)
                    self.draw_text(value, x, y, color, self.font_candidate)

        if selected:
            pygame.draw.rect(self.screen, ACCENT, rect, width=2 + int(pulse * 2))
            sweep_x = rect.x + 5 + int(pulse * max(1, rect.width - 10))
            pygame.draw.line(self.screen, (121, 220, 255), (sweep_x, rect.y + 5), (sweep_x, rect.bottom - 5), 1)
            pygame.draw.circle(self.screen, (221, 250, 255), (rect.right - 7, rect.y + 7), 3)
        elif recently_changed:
            pygame.draw.rect(self.screen, ORANGE, rect, width=2 + int(pulse * 2))
        else:
            pygame.draw.rect(self.screen, (174, 196, 215), rect, width=1)

    def draw_board(self):
        self.draw_text("PUZZLE GRID", BOARD_X, 92, TEXT, self.font_heading)
        self.draw_text("Select a white cell to inspect its variable domain", BOARD_X, 116, MUTED, self.font_small)

        reference_rect = pygame.Rect(245, 88, 135, 32)
        demo_rect = pygame.Rect(390, 88, 165, 32)
        self.button_rects["reference"] = reference_rect
        self.button_rects["demo"] = demo_rect
        self.draw_button(reference_rect, "Reference 9×9", active=self.mode == "reference")
        self.draw_button(demo_rect, "Backtracking Demo", active=self.mode == "demo")

        board_size = self.puzzle.size * CELL_SIZE
        board_rect = pygame.Rect(BOARD_X, BOARD_Y, board_size, board_size)
        frame = board_rect.inflate(18, 18)
        pygame.draw.rect(self.screen, (5, 11, 20), frame.move(0, 7), border_radius=15)
        pygame.draw.rect(self.screen, (16, 29, 46), frame, border_radius=15)
        pygame.draw.rect(self.screen, (66, 101, 134), frame, width=2, border_radius=15)
        for row_index, row in enumerate(self.puzzle.grid_layout, start=1):
            for col_index, symbol in enumerate(row, start=1):
                x = BOARD_X + (col_index - 1) * CELL_SIZE
                y = BOARD_Y + (row_index - 1) * CELL_SIZE
                rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
                if symbol == "#":
                    self.draw_clue_cell(row_index, col_index, rect)
                else:
                    self.draw_white_cell(row_index, col_index, rect)
        pygame.draw.rect(self.screen, (95, 127, 159), board_rect, width=2)

    # -----------------------------------------------------
    # Information panel
    # -----------------------------------------------------

    def draw_controls(self):
        x = PANEL_X

        self.draw_text(
            "SOLVER CONTROL",
            x,
            90,
            TEXT,
            self.font_heading,
        )

        button_width = 132
        button_height = 40
        gap = 10

        for index, (label, action) in enumerate(BUTTONS):
            rect = pygame.Rect(
                x + index * (button_width + gap),
                125,
                button_width,
                button_height,
            )

            self.button_rects[action] = rect

            self.draw_button(
                rect,
                label,
                active=(
                    action == "play" and self.playing
                ),
            )

        slower = pygame.Rect(x, 180, 105, 32)
        faster = pygame.Rect(x + 120, 180, 105, 32)

        self.button_rects["slower"] = slower
        self.button_rects["faster"] = faster

        self.draw_button(slower, "Speed -")
        self.draw_button(faster, "Speed +")

        self.draw_text(
            f"Playback speed: {self.speed} events/second",
            x + 245,
            188,
            MUTED,
            self.font_small,
        )

    def draw_statistics(self):
        x = PANEL_X
        panel_rect = pygame.Rect(x, 225, 730, 91)
        self.draw_panel(panel_rect)

        if self.result is None:
            nodes = backtracks = 0
            event_total = 0
            status = "READY"
            status_color = ACCENT
        else:
            nodes = self.result.nodes_explored
            backtracks = self.result.backtracks
            event_total = len(self.events)
            if self.solved:
                status, status_color = "SOLVED", GREEN
            elif self.result.limit_reached:
                status, status_color = "LIMIT REACHED", RED
            elif self.playing:
                status, status_color = "PLAYING", ACCENT
            elif self.started and self.event_index < event_total:
                status, status_color = "TRACE READY" if self.event_index == 0 else "PAUSED", ORANGE
            else:
                status, status_color = "COMPLETED", GREEN

        self.draw_text("SOLVER TELEMETRY", x + 16, 235, MUTED, self.font_small)
        chip = pygame.Rect(x + 580, 232, 130, 24)
        self.draw_chip(chip, status, status_color)

        cards = [
            ("NODES EXPLORED", f"{nodes:,}", ACCENT),
            ("BACKTRACKS", f"{backtracks:,}", RED if backtracks else GREEN),
            ("TRACE EVENTS", f"{self.event_index:,} / {event_total:,}", ORANGE),
            ("SOLVE TIME", f"{self.elapsed_seconds:.4f}s", GREEN),
        ]
        card_width = 164
        for index, (label, value, color) in enumerate(cards):
            card = pygame.Rect(x + 14 + index * 176, 263, card_width, 43)
            pygame.draw.rect(self.screen, (21, 37, 56), card, border_radius=8)
            pygame.draw.rect(self.screen, (48, 71, 96), card, width=1, border_radius=8)
            pygame.draw.rect(self.screen, color, pygame.Rect(card.x + 1, card.y + 7, 3, card.height - 14), border_radius=2)
            self.draw_text(label, card.x + 10, card.y + 4, MUTED, self.font_micro)
            value_font = self.font_metric
            if value_font.size(value)[0] > card.width - 20:
                value_font = self.font_small
            rendered = value_font.render(value, True, TEXT)
            self.screen.blit(rendered, (card.x + 10, card.y + 18))

    def draw_progress(self):
        x, y, width, height = PANEL_X, 331, 730, 12
        track = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, (13, 27, 43), track, border_radius=6)
        ratio = self.event_index / len(self.events) if self.events else 0.0
        ratio = max(0.0, min(1.0, ratio))
        filled = int(width * ratio)
        if filled > 0:
            color = GREEN if self.solved else ACCENT
            fill_rect = pygame.Rect(x, y, filled, height)
            pygame.draw.rect(self.screen, color, fill_rect, border_radius=6)
            if self.playing and filled > 10:
                shine_x = x + int((pygame.time.get_ticks() * 0.22) % filled)
                pygame.draw.line(self.screen, (224, 250, 255), (shine_x, y + 2), (min(x + filled - 2, shine_x + 20), y + 2), 2)
        pygame.draw.rect(self.screen, (64, 94, 123), track, width=1, border_radius=6)
        percent = int(ratio * 100)
        self.draw_text(f"TRACE PROGRESS  {percent}%", x, y + 17, MUTED, self.font_micro)
        self.draw_text(f"{self.event_index:,} / {len(self.events):,} EVENTS", x + width - 170, y + 17, MUTED, self.font_micro)

    def draw_inspector(self):
        x, y = PANEL_X, 365
        inspector = pygame.Rect(x, y, 730, 110)
        self.draw_panel(inspector)
        row, col = self.selected_cell
        domain = sorted(self.domains.get(self.selected_cell, set()))
        self.draw_text(f"VARIABLE INSPECTOR  /  X[{row},{col}]", x + 16, y + 12, TEXT, self.font_heading)
        self.draw_text("CURRENT DOMAIN", x + 16, y + 50, MUTED, self.font_micro)
        if domain:
            for index, value in enumerate(domain[:9]):
                chip = pygame.Rect(x + 16 + index * 34, y + 72, 27, 25)
                self.draw_chip(chip, str(value), GREEN if len(domain) == 1 else ACCENT)
        else:
            self.draw_chip(pygame.Rect(x + 16, y + 72, 78, 25), "EMPTY", RED)

        related_runs = [run for run in self.puzzle.runs if self.selected_cell in run.cells]
        descriptions = [f"{run.direction.value.upper()}  Σ {run.target_sum}" for run in related_runs]
        self.draw_text("RELATED CONSTRAINTS", x + 390, y + 15, MUTED, self.font_micro)
        self.draw_wrapped_text(
            "  ·  ".join(descriptions) if descriptions else "No connected runs",
            x + 390, y + 43, 320, self.font_small, ORANGE, max_lines=2,
        )

    def draw_trace(self):
        x, y = PANEL_X, 502
        self.draw_text("SOLVER EVENT TRACE", x, y, TEXT, self.font_heading)
        self.draw_text("Propagation  ·  Decisions  ·  Backtracking", x + 280, y + 5, MUTED, self.font_micro)
        trace_rect = pygame.Rect(x, y + 35, 730, 285)
        self.draw_panel(trace_rect)
        recent_events = self.history[-8:]
        if not recent_events:
            self.draw_chip(pygame.Rect(x + 16, y + 56, 112, 24), "AWAITING TRACE", MUTED)
            self.draw_text("Run the solver, then use STEP or PLAY to observe the search process.", x + 145, y + 60, MUTED, self.font_small)
            return

        colors = {
            "domain_pruned": GREEN,
            "decision": ACCENT,
            "backtrack": RED,
            "contradiction": RED,
            "solution": ORANGE,
            "search_limit": ORANGE,
            "invalid_solution": RED,
        }
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 240.0)
        for index, event in enumerate(recent_events):
            line_y = y + 49 + index * 31
            color = colors.get(event.event_type, MUTED)
            row_rect = pygame.Rect(x + 12, line_y, 706, 27)
            is_latest = index == len(recent_events) - 1
            if is_latest:
                row_fill = (25, 52, 75)
                pygame.draw.rect(self.screen, row_fill, row_rect, border_radius=6)
                pygame.draw.rect(self.screen, color, row_rect, width=1, border_radius=6)
                pygame.draw.line(self.screen, color, (row_rect.x + 6, row_rect.y + 5), (row_rect.x + 6, row_rect.bottom - 5), 2 + int(pulse * 2))
            pygame.draw.circle(self.screen, color, (x + 26, line_y + 13), 3 + (1 if is_latest and pulse > 0.82 else 0))
            location = f"[{event.cell[0]},{event.cell[1]}]" if event.cell is not None else "[global]"
            tag = event.event_type.replace("_", " ").upper()
            self.draw_text(tag, x + 40, line_y + 5, color, self.font_micro)
            self.draw_text(location, x + 194, line_y + 5, TEXT, self.font_micro)
            self.draw_text(f"D{event.depth}", x + 280, line_y + 5, MUTED, self.font_micro)
            summary = str(event.message)
            if len(summary) > 54:
                summary = summary[:51] + "..."
            self.draw_text(summary, x + 330, line_y + 5, MUTED, self.font_micro)

    def draw_status(self):
        x = BOARD_X
        y = BOARD_Y + self.puzzle.size * CELL_SIZE + 23
        status_rect = pygame.Rect(x, y, 540, 116)
        self.draw_panel(status_rect)
        self.draw_text("LIVE SOLVER STATUS", x + 15, y + 11, MUTED, self.font_micro)

        if self.solved:
            color, label = GREEN, "SOLUTION VERIFIED"
        elif self.result is not None and self.result.limit_reached:
            color, label = RED, "SEARCH LIMIT"
        elif self.playing:
            color, label = ACCENT, "PLAYBACK RUNNING"
        elif self.started:
            color, label = ORANGE, "TRACE READY / PAUSED"
        else:
            color, label = MUTED, "WAITING FOR SOLVER"
        self.draw_chip(pygame.Rect(x + 382, y + 8, 143, 24), label, color)
        self.draw_wrapped_text(self.status_message, x + 15, y + 43, 505, self.font_small, TEXT, max_lines=2)
        self.draw_text(
            "ACROSS = GREEN   ·   DOWN = AMBER   ·   ACTIVE VARIABLE = CYAN",
            x + 15, y + 89, MUTED, self.font_micro,
        )

    # -----------------------------------------------------
    # Main drawing
    # -----------------------------------------------------

    def draw(self):
        self.draw_background()
        self.draw_header()
        self.button_rects.clear()
        self.draw_board()
        self.draw_controls()
        self.draw_statistics()
        self.draw_progress()
        self.draw_inspector()
        self.draw_trace()
        self.draw_status()
        pygame.display.flip()

    # -----------------------------------------------------
    # Mouse and keyboard events
    # -----------------------------------------------------

    def handle_button(self, action):
        if action == "run":
            self.start_solver()

        elif action == "step":
            self.step()

        elif action == "play":
            self.play()

        elif action == "pause":
            self.pause()

        elif action == "reset":
            self.reset()

        elif action == "slower":
            self.speed = max(1, self.speed - 2)

        elif action == "faster":
            self.speed = min(60, self.speed + 2)

        elif action == "reference":
            self.switch_puzzle("reference")

        elif action == "demo":
            self.switch_puzzle("demo")

    def handle_click(self, position):
        for action, rect in self.button_rects.items():
            if rect.collidepoint(position):
                self.handle_button(action)
                return

        mouse_x, mouse_y = position

        col = (mouse_x - BOARD_X) // CELL_SIZE + 1
        row = (mouse_y - BOARD_Y) // CELL_SIZE + 1

        if (
            1 <= row <= self.puzzle.size
            and 1 <= col <= self.puzzle.size
        ):
            cell = (row, col)

            if cell in self.puzzle.white_cells:
                self.selected_cell = cell

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.VIDEORESIZE:
                self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.pressed_action = next(
                        (action for action, rect in self.button_rects.items() if rect.collidepoint(event.pos)),
                        None,
                    )
                    self.handle_click(event.pos)

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    self.pressed_action = None

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    self.step()
                elif event.key == pygame.K_SPACE:
                    self.pause() if self.playing else self.play()
                elif event.key == pygame.K_r:
                    self.reset()

    # -----------------------------------------------------
    # Main loop
    # -----------------------------------------------------

    def update(self, delta_time):
        if not self.playing:
            return

        self.playback_accumulator += delta_time

        interval = 1.0 / self.speed

        while self.playback_accumulator >= interval:
            self.playback_accumulator -= interval
            self.step()

            if not self.playing:
                break

    def run(self):
        while self.running:
            delta_time = self.clock.tick(60) / 1000.0

            self.handle_events()
            self.update(delta_time)
            self.draw()

        pygame.quit()


def main():
    app = KakuroApp()
    app.run()


if __name__ == "__main__":
    main()
