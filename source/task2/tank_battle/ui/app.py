"""PyGame graphical interface for Tank Battle."""

import pygame
from pathlib import Path

from ..constants import (
    Action, PlayerId, Direction, GAME_WIDTH, GAME_HEIGHT,
    TANK_INITIAL_HP, BASE_INITIAL_HP,
)
from ..game_engine import GameEngine
from ..scenario import create_default_scenario
from ..agents import (
    PluginLoader,
    PluginLoadError,
    create_search_agent,
    get_search_algorithm_names,
)

WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 760
PRESENTATION_UI_VERSION = 3
FPS = 60
CELL_SIZE = 44
BOARD_LEFT = 28
BOARD_TOP = 112
BOARD_WIDTH = GAME_WIDTH * CELL_SIZE
BOARD_HEIGHT = GAME_HEIGHT * CELL_SIZE
PANEL_LEFT = 630
PANEL_TOP = 90
PANEL_WIDTH = 440
PANEL_HEIGHT = 640
AI_DELAY_MS = 400

BACKGROUND = (11, 18, 29)
PANEL_BACKGROUND = (22, 34, 49)
PANEL_CARD = (29, 44, 61)
PANEL_BORDER = (51, 72, 91)
BOARD_LIGHT = (43, 62, 75)
BOARD_DARK = (34, 49, 62)
GRID_COLOR = (67, 91, 108)
WHITE = (241, 247, 251)
MUTED = (163, 181, 196)
PLAYER_1_COLOR = (66, 177, 255)
PLAYER_2_COLOR = (255, 105, 115)
WALL_COLOR = (139, 117, 91)
BULLET_COLOR = (255, 211, 91)
BUTTON_COLOR = (43, 65, 85)
BUTTON_HOVER = (58, 94, 122)
BUTTON_DISABLED = (35, 47, 59)
SUCCESS_COLOR = (82, 211, 155)
WARNING_COLOR = (255, 193, 91)
DANGER_COLOR = (255, 111, 119)
ACCENT_COLOR = (61, 206, 197)
GOLD_COLOR = (255, 198, 92)
ARENA_EDGE = (74, 112, 139)
TILE_INSET = (26, 41, 54)

MODES = ("Human vs Human", "Human vs AI", "AI vs AI")
DIRECTION_VECTORS = {
    Direction.UP: (0, -1),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0),
    Direction.RIGHT: (1, 0),
}


class TankBattleApp:
    """Main PyGame application."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Tank Battle - AI Search Game")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont("segoeui", 31, bold=True)
        self.heading_font = pygame.font.SysFont("segoeui", 20, bold=True)
        self.font = pygame.font.SysFont("segoeui", 16)
        self.small_font = pygame.font.SysFont("segoeui", 13)
        self.tiny_font = pygame.font.SysFont("segoeui", 11, bold=True)

        self.engine = GameEngine()
        self.state = create_default_scenario()
        self.mode_index = 1
        self.algorithm_names = get_search_algorithm_names()
        self.algorithm_index = 0
        self.search_depth = 2
        self.auto_play = True
        self.paused = False
        self.running = True

        self.plugin_path = None
        self.plugin_class_name = None
        self.use_plugin = False
        self.ai_agents = {}

        self.buttons = []
        self.last_message = "Game ready. Player 1's turn."
        self.last_search_info = "No AI search performed yet."
        self.last_search_result = None
        self.next_ai_time = pygame.time.get_ticks() + AI_DELAY_MS
        self._build_ai_agents()

    @property
    def current_mode(self):
        return MODES[self.mode_index]

    @property
    def current_algorithm(self):
        if self.use_plugin:
            return f"Plugin: {self.plugin_class_name}"
        return self.algorithm_names[self.algorithm_index]

    def _is_ai_player(self, player):
        if self.current_mode == "Human vs Human":
            return False
        if self.current_mode == "Human vs AI":
            return player == PlayerId.PLAYER_2
        return self.current_mode == "AI vs AI"

    def _build_ai_agents(self):
        self.ai_agents.clear()
        for player in (PlayerId.PLAYER_1, PlayerId.PLAYER_2):
            if not self._is_ai_player(player):
                continue
            if self.use_plugin:
                if not self.plugin_path or not self.plugin_class_name:
                    continue
                agent = PluginLoader.load_agent(
                    self.plugin_path, self.plugin_class_name
                )
            else:
                agent = create_search_agent(
                    algorithm=self.algorithm_names[self.algorithm_index],
                    depth=self.search_depth,
                )
            self.ai_agents[player] = agent

    def _apply_action(self, action, source="Human"):
        if self.state.is_terminal:
            self.last_message = "The game has already ended."
            return
        try:
            result = self.engine.apply_action(self.state, action)
            self.state = result.state
            messages = [event.message for event in result.events if event.message]
            detail = messages[-1] if messages else "Action completed."
            self.last_message = f"{source}: {Action(action).value}. {detail}"
            self.next_ai_time = pygame.time.get_ticks() + AI_DELAY_MS
            if self.state.is_terminal:
                if self.state.winner is None:
                    self.last_message = "Game over: Draw."
                else:
                    self.last_message = (
                        f"Game over: Player {self.state.winner.value} wins!"
                    )
        except Exception as exc:
            self.last_message = f"Game error: {exc}"

    def _run_ai_turn(self):
        if self.state.is_terminal or self.paused:
            return
        player = self.state.current_player
        if not self._is_ai_player(player):
            self.last_message = "It is a human player's turn."
            return
        agent = self.ai_agents.get(player)
        if agent is None:
            self.last_message = f"No AI agent configured for Player {player.value}."
            self.paused = True
            return
        try:
            action = agent.get_action(self.state)
            result = getattr(agent, "last_result", None)
            if result is not None:
                self.last_search_result = result
                self.last_search_info = (
                    f"Algorithm: {result.algorithm} | depth {result.max_depth_reached}/"
                    f"{result.requested_depth} | nodes {result.nodes_explored} | "
                    f"cutoffs {result.cutoffs} | pruned {result.pruned_branches} | "
                    f"{result.elapsed_time_ms:.2f} ms"
                )
            else:
                self.last_search_result = None
                self.last_search_info = f"Agent: {agent.name}"
            self._apply_action(action, source=agent.name)
        except Exception as exc:
            self.last_message = f"AI error: {exc}"
            self.paused = True

    def _reset_game(self):
        self.state = create_default_scenario()
        self.paused = False
        for agent in self.ai_agents.values():
            agent.reset()
        self.last_message = "New game started."
        self.last_search_info = "No AI search performed yet."
        self.last_search_result = None
        self.next_ai_time = pygame.time.get_ticks() + AI_DELAY_MS

    def _change_mode(self):
        self.mode_index = (self.mode_index + 1) % len(MODES)
        self._build_ai_agents()
        self._reset_game()
        self.last_message = f"Mode changed to {self.current_mode}."

    def _change_algorithm(self):
        self.algorithm_index = (self.algorithm_index + 1) % len(self.algorithm_names)
        self.use_plugin = False
        self._build_ai_agents()
        self._reset_game()
        self.last_message = f"AI algorithm: {self.current_algorithm}."

    def _change_depth(self, delta):
        self.search_depth = max(1, min(3, self.search_depth + delta))
        self._build_ai_agents()
        self.last_message = f"Search depth changed to {self.search_depth}."

    def _load_plugin(self):
        """Select and load a trusted external Python agent."""
        try:
            import tkinter as tk
            from tkinter import filedialog, simpledialog

            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            try:
                selected_file = filedialog.askopenfilename(
                    title="Select External Tank Battle Agent",
                    filetypes=[("Python files", "*.py")],
                )
                if not selected_file:
                    self.last_message = "Plugin selection cancelled."
                    return
                class_name = simpledialog.askstring(
                    "External Agent",
                    "Enter the agent class name:",
                    parent=root,
                )
            finally:
                root.destroy()

            if not class_name:
                self.last_message = "Plugin class name is required."
                return

            test_agent = PluginLoader.load_agent(selected_file, class_name)
            self.plugin_path = str(Path(selected_file).resolve())
            self.plugin_class_name = class_name
            self.use_plugin = True
            self._build_ai_agents()
            self._reset_game()
            self.last_message = f"Plugin loaded: {test_agent.name}"
        except PluginLoadError as exc:
            self.last_message = f"Plugin error: {exc}"
        except Exception as exc:
            self.last_message = f"Could not open plugin dialog: {exc}"

    def _clear_plugin(self):
        self.plugin_path = None
        self.plugin_class_name = None
        self.use_plugin = False
        self._build_ai_agents()
        self._reset_game()
        self.last_message = "External plugin cleared."

    def _handle_keydown(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
            return
        if key == pygame.K_p:
            self.paused = not self.paused
            return
        if key == pygame.K_r:
            self._reset_game()
            return
        if self.paused or self.state.is_terminal:
            return

        player = self.state.current_player
        if self._is_ai_player(player):
            return

        if player == PlayerId.PLAYER_1:
            controls = {
                pygame.K_w: Action.MOVE_UP,
                pygame.K_s: Action.MOVE_DOWN,
                pygame.K_a: Action.MOVE_LEFT,
                pygame.K_d: Action.MOVE_RIGHT,
                pygame.K_f: Action.FIRE,
                pygame.K_x: Action.STAY,
                pygame.K_SPACE: Action.FIRE,
            }
        else:
            controls = {
                pygame.K_UP: Action.MOVE_UP,
                pygame.K_DOWN: Action.MOVE_DOWN,
                pygame.K_LEFT: Action.MOVE_LEFT,
                pygame.K_RIGHT: Action.MOVE_RIGHT,
                pygame.K_RCTRL: Action.FIRE,
                pygame.K_RETURN: Action.STAY,
                pygame.K_KP_ENTER: Action.STAY,
            }
        action = controls.get(key)
        if action is not None:
            self._apply_action(action)

    def _draw_text(self, text, position, font=None, color=WHITE):
        font = font or self.font
        surface = font.render(str(text), True, color)
        self.screen.blit(surface, position)

    def _draw_centered_text(self, text, rect, font=None, color=WHITE):
        font = font or self.font
        surface = font.render(str(text), True, color)
        self.screen.blit(surface, surface.get_rect(center=rect.center))

    def _draw_button(self, rect, label, action, enabled=True, active=False, primary=False):
        """Draw layered game-style controls with hover, active and disabled states."""
        hovered = enabled and rect.collidepoint(pygame.mouse.get_pos())
        if not enabled:
            fill = BUTTON_DISABLED
            border = (47, 63, 78)
            text_color = (112, 132, 149)
        elif primary:
            fill = (31, 133, 174) if hovered else (24, 105, 145)
            border = (93, 207, 229)
            text_color = WHITE
        elif active:
            fill = (33, 99, 104) if hovered else (25, 76, 84)
            border = ACCENT_COLOR
            text_color = (220, 255, 250)
        else:
            fill = (64, 101, 127) if hovered else BUTTON_COLOR
            border = (119, 169, 194) if hovered else PANEL_BORDER
            text_color = WHITE

        pygame.draw.rect(self.screen, (6, 11, 19), rect.move(0, 3), border_radius=10)
        pygame.draw.rect(self.screen, fill, rect, border_radius=10)
        # Top bevel and lower edge make the controls read like physical game UI.
        pygame.draw.line(
            self.screen, (119, 158, 181) if hovered and enabled else (69, 91, 109),
            (rect.x + 9, rect.y + 2), (rect.right - 9, rect.y + 2), 1,
        )
        pygame.draw.rect(self.screen, border, rect, width=1, border_radius=10)
        if active and enabled:
            pygame.draw.rect(
                self.screen, ACCENT_COLOR,
                pygame.Rect(rect.x + 12, rect.bottom - 4, rect.width - 24, 3),
                border_radius=2,
            )
        if primary and enabled:
            pygame.draw.circle(self.screen, (194, 247, 255), (rect.x + 13, rect.centery), 3)
        self._draw_centered_text(label, rect, self.small_font, text_color)
        # Keep the button tuple contract unchanged for existing input handling/tests.
        self.buttons.append((rect, action, enabled))

    def _draw_health_bar(self, x, y, width, hp, maximum, color):
        """Draw a segmented HP meter with semantic warning colors."""
        ratio = 0.0 if maximum <= 0 else max(0.0, min(1.0, hp / maximum))
        track = pygame.Rect(x, y, width, 7)
        pygame.draw.rect(self.screen, (9, 17, 27), track, border_radius=4)
        if ratio <= 0.30:
            fill_color = DANGER_COLOR
        elif ratio <= 0.60:
            fill_color = GOLD_COLOR
        else:
            fill_color = color
        fill_width = int(width * ratio)
        if fill_width > 0:
            pygame.draw.rect(
                self.screen, fill_color,
                pygame.Rect(x, y, max(2, fill_width), 7), border_radius=4,
            )
            pygame.draw.line(
                self.screen, (235, 249, 255),
                (x + 3, y + 1), (x + max(3, fill_width - 3), y + 1), 1,
            )
        for segment in range(1, 5):
            marker_x = x + width * segment // 5
            pygame.draw.line(self.screen, (20, 34, 46), (marker_x, y + 1), (marker_x, y + 6), 1)

    def _draw_player_status_card(self, rect, player, color):
        tank = self.state.tanks[player]
        base = self.state.bases[player]
        is_turn = self.state.current_player == player and not self.state.is_terminal
        border = color if is_turn else PANEL_BORDER
        pygame.draw.rect(self.screen, (8, 16, 26), rect.move(0, 2), border_radius=10)
        pygame.draw.rect(self.screen, PANEL_CARD, rect, border_radius=10)
        pygame.draw.rect(self.screen, border, rect, width=2 if is_turn else 1, border_radius=10)
        pygame.draw.circle(self.screen, color, (rect.x + 14, rect.y + 15), 4)
        self._draw_text(f"PLAYER {player.value}", (rect.x + 25, rect.y + 8), self.tiny_font, color)
        if is_turn:
            self._draw_text("ACTIVE", (rect.right - 47, rect.y + 8), self.tiny_font, SUCCESS_COLOR)
        self._draw_text(
            f"TANK  {tank.hp}/{TANK_INITIAL_HP}",
            (rect.x + 10, rect.y + 29), self.tiny_font, WHITE,
        )
        self._draw_health_bar(
            rect.x + 91, rect.y + 34, rect.width - 103,
            tank.hp, TANK_INITIAL_HP, color,
        )
        self._draw_text(
            f"BASE  {base.hp}/{BASE_INITIAL_HP}",
            (rect.x + 10, rect.y + 47), self.tiny_font, WHITE,
        )
        self._draw_health_bar(
            rect.x + 91, rect.y + 52, rect.width - 103,
            base.hp, BASE_INITIAL_HP, color,
        )

    def _draw_search_metric(self, rect, label, value, accent):
        pygame.draw.rect(self.screen, PANEL_CARD, rect, border_radius=7)
        pygame.draw.rect(self.screen, PANEL_BORDER, rect, width=1, border_radius=7)
        pygame.draw.circle(self.screen, accent, (rect.x + 10, rect.centery), 3)
        self._draw_text(label, (rect.x + 18, rect.y + 5), self.tiny_font, MUTED)
        value_surface = self.tiny_font.render(str(value), True, WHITE)
        self.screen.blit(value_surface, (rect.right - value_surface.get_width() - 8, rect.y + 5))

    def _cell_center(self, position):
        return (
            BOARD_LEFT + position.x * CELL_SIZE + CELL_SIZE // 2,
            BOARD_TOP + position.y * CELL_SIZE + CELL_SIZE // 2,
        )

    def _draw_glow(self, center, color, radius=30):
        """Draw a soft translucent glow without changing the game state."""
        diameter = radius * 2 + 2
        glow = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        glow_center = (diameter // 2, diameter // 2)
        for layer in range(5, 0, -1):
            ring_radius = max(1, int(radius * layer / 5))
            alpha = 7 + (5 - layer) * 5
            pygame.draw.circle(
                glow, (*color, alpha), glow_center, ring_radius
            )
        self.screen.blit(glow, (center[0] - diameter // 2, center[1] - diameter // 2))

    def _draw_background(self):
        """Paint a subtle animated command-centre backdrop."""
        self.screen.fill(BACKGROUND)
        pygame.draw.rect(self.screen, (13, 24, 39), pygame.Rect(0, 0, WINDOW_WIDTH, 86))
        pygame.draw.line(self.screen, (37, 59, 78), (0, 85), (WINDOW_WIDTH, 85), 1)

        # Faint technical grid and slow-moving dust points add depth without
        # competing with the battlefield or reducing text contrast.
        for x in range(10, WINDOW_WIDTH, 55):
            pygame.draw.line(self.screen, (14, 26, 39), (x, 88), (x, WINDOW_HEIGHT), 1)
        ticks = pygame.time.get_ticks()
        for index in range(22):
            x = (index * 137 + ticks // (95 + (index % 4) * 35)) % WINDOW_WIDTH
            y = (index * 71 + ticks // (150 + (index % 5) * 30)) % WINDOW_HEIGHT
            radius = 1 if index % 4 else 2
            pygame.draw.circle(self.screen, (31, 59, 77), (x, y), radius)

        # Thin animated energy strip beneath the title bar.
        sweep_x = 28 + (ticks // 12) % (WINDOW_WIDTH - 56)
        pygame.draw.line(self.screen, (28, 56, 73), (28, 86), (WINDOW_WIDTH - 28, 86), 1)
        pygame.draw.line(self.screen, ACCENT_COLOR, (max(28, sweep_x - 28), 86), (sweep_x, 86), 2)

    def _draw_arena_corners(self, rect):
        """Draw restrained sci-fi corner brackets around the arena card."""
        length = 22
        color = ARENA_EDGE
        corners = (
            (rect.left, rect.top, 1, 1),
            (rect.right, rect.top, -1, 1),
            (rect.left, rect.bottom, 1, -1),
            (rect.right, rect.bottom, -1, -1),
        )
        for x, y, sx, sy in corners:
            pygame.draw.line(self.screen, color, (x, y), (x + sx * length, y), 2)
            pygame.draw.line(self.screen, color, (x, y), (x, y + sy * length), 2)

    def _draw_tank(self, player):
        """Render a compact armored tank with a team-colored active-turn aura."""
        tank = self.state.tanks[player]
        if not tank.is_alive:
            return
        color = PLAYER_1_COLOR if player == PlayerId.PLAYER_1 else PLAYER_2_COLOR
        center_x, center_y = self._cell_center(tank.position)
        is_turn = self.state.current_player == player and not self.state.is_terminal
        ticks = pygame.time.get_ticks()
        pulse = 2 if (ticks // 240) % 2 == 0 else 0

        if is_turn:
            self._draw_glow((center_x, center_y), color, 35 + pulse)
            pygame.draw.circle(self.screen, color, (center_x, center_y), 23 + pulse, 2)
            pygame.draw.circle(self.screen, (205, 235, 249), (center_x, center_y), 27 + pulse, 1)

        # Track housing and armored hull.
        hull = pygame.Rect(center_x - 14, center_y - 12, 28, 24)
        tracks = pygame.Rect(center_x - 18, center_y - 15, 36, 30)
        pygame.draw.rect(self.screen, (8, 16, 25), tracks, border_radius=8)
        pygame.draw.rect(self.screen, (80, 101, 116), tracks, width=1, border_radius=8)
        for tread_y in (center_y - 10, center_y - 3, center_y + 4, center_y + 11):
            pygame.draw.line(self.screen, (119, 139, 151), (center_x - 17, tread_y), (center_x - 14, tread_y), 2)
            pygame.draw.line(self.screen, (119, 139, 151), (center_x + 14, tread_y), (center_x + 17, tread_y), 2)
        pygame.draw.rect(self.screen, color, hull, border_radius=6)
        pygame.draw.rect(self.screen, (225, 244, 255), hull, width=1, border_radius=6)
        pygame.draw.line(self.screen, (20, 39, 55), (center_x - 8, center_y - 7), (center_x + 8, center_y - 7), 2)

        # Turret and barrel follow the actual facing direction from the game state.
        dx, dy = DIRECTION_VECTORS[tank.facing]
        barrel_start = (center_x, center_y)
        barrel_end = (center_x + dx * 23, center_y + dy * 23)
        pygame.draw.line(self.screen, (9, 18, 29), barrel_start, barrel_end, 8)
        pygame.draw.line(self.screen, (226, 241, 248), barrel_start, barrel_end, 4)
        pygame.draw.circle(self.screen, (16, 34, 49), (center_x, center_y), 9)
        pygame.draw.circle(self.screen, color, (center_x, center_y), 7)
        pygame.draw.circle(self.screen, (244, 249, 252), (center_x, center_y), 3)

        label_rect = pygame.Rect(center_x - 13, center_y + 16, 26, 12)
        pygame.draw.rect(self.screen, (7, 14, 23), label_rect, border_radius=5)
        label = self.tiny_font.render(f"P{player.value}", True, WHITE)
        self.screen.blit(label, label.get_rect(center=label_rect.center))

    def _draw_base(self, player):
        """Render the base as a luminous command structure."""
        base = self.state.bases[player]
        if not base.is_alive:
            return
        color = PLAYER_1_COLOR if player == PlayerId.PLAYER_1 else PLAYER_2_COLOR
        center_x, center_y = self._cell_center(base.position)
        self._draw_glow((center_x, center_y), color, 25)
        outer = pygame.Rect(center_x - 17, center_y - 17, 34, 34)
        inner = pygame.Rect(center_x - 12, center_y - 12, 24, 24)
        pygame.draw.rect(self.screen, (8, 16, 26), outer, border_radius=8)
        pygame.draw.rect(self.screen, color, inner, border_radius=6)
        pygame.draw.rect(self.screen, (241, 248, 253), outer, width=2, border_radius=8)
        pygame.draw.rect(self.screen, (15, 34, 49), inner.inflate(-8, -8), border_radius=3)
        pygame.draw.line(self.screen, WHITE, (center_x - 7, center_y), (center_x + 7, center_y), 2)
        pygame.draw.line(self.screen, WHITE, (center_x, center_y - 7), (center_x, center_y + 7), 2)
        pygame.draw.circle(self.screen, WHITE, (center_x, center_y), 3)

    def _draw_board(self):
        """Render the tactical grid with bevels, metallic cover and glowing units."""
        board_rect = pygame.Rect(BOARD_LEFT, BOARD_TOP, BOARD_WIDTH, BOARD_HEIGHT)
        pygame.draw.rect(self.screen, (4, 9, 16), board_rect.inflate(12, 12), border_radius=10)
        pygame.draw.rect(self.screen, (17, 32, 46), board_rect.inflate(6, 6), border_radius=7)
        pygame.draw.rect(self.screen, BOARD_DARK, board_rect)

        for y in range(GAME_HEIGHT):
            for x in range(GAME_WIDTH):
                color = BOARD_LIGHT if (x + y) % 2 == 0 else BOARD_DARK
                cell = pygame.Rect(
                    BOARD_LEFT + x * CELL_SIZE,
                    BOARD_TOP + y * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                pygame.draw.rect(self.screen, color, cell)
                pygame.draw.line(
                    self.screen, (59, 81, 96), cell.topleft,
                    (cell.right - 1, cell.top), 1,
                )
                pygame.draw.line(
                    self.screen, (24, 39, 52), (cell.left, cell.bottom - 1),
                    (cell.right - 1, cell.bottom - 1), 1,
                )
                # Tiny inset corner marks create a technical floor-tile finish.
                if (x + y) % 3 == 0:
                    pygame.draw.line(
                        self.screen, TILE_INSET,
                        (cell.left + 5, cell.top + 5),
                        (cell.left + 10, cell.top + 5), 1,
                    )

        for position, wall in self.state.walls.items():
            rect = pygame.Rect(
                BOARD_LEFT + position.x * CELL_SIZE + 4,
                BOARD_TOP + position.y * CELL_SIZE + 4,
                CELL_SIZE - 8,
                CELL_SIZE - 8,
            )
            pygame.draw.rect(self.screen, (5, 12, 19), rect.move(0, 4), border_radius=6)
            pygame.draw.rect(self.screen, (91, 82, 71), rect, border_radius=6)
            pygame.draw.rect(self.screen, WALL_COLOR, rect.inflate(-3, -3), border_radius=5)
            pygame.draw.line(
                self.screen, (207, 190, 165),
                (rect.x + 5, rect.y + 5), (rect.right - 5, rect.y + 5), 2,
            )
            pygame.draw.line(
                self.screen, (89, 75, 61),
                (rect.x + 5, rect.bottom - 6), (rect.right - 5, rect.bottom - 6), 2,
            )
            for bolt_x, bolt_y in (
                (rect.x + 6, rect.y + 6), (rect.right - 6, rect.y + 6),
                (rect.x + 6, rect.bottom - 6), (rect.right - 6, rect.bottom - 6),
            ):
                pygame.draw.circle(self.screen, (45, 43, 40), (bolt_x, bolt_y), 2)
            hp_badge = pygame.Rect(rect.centerx - 9, rect.centery - 8, 18, 16)
            pygame.draw.rect(self.screen, (31, 29, 27), hp_badge, border_radius=5)
            self._draw_centered_text(str(wall.hp), hp_badge, self.tiny_font, WHITE)

        self._draw_base(PlayerId.PLAYER_1)
        self._draw_base(PlayerId.PLAYER_2)
        self._draw_tank(PlayerId.PLAYER_1)
        self._draw_tank(PlayerId.PLAYER_2)

        ticks = pygame.time.get_ticks()
        pulse = 1 if (ticks // 220) % 2 == 0 else 0
        for bullet in self.state.bullets:
            center = self._cell_center(bullet.position)
            self._draw_glow(center, BULLET_COLOR, 14)
            pygame.draw.circle(self.screen, (126, 92, 38), center, 9 + pulse)
            pygame.draw.circle(self.screen, BULLET_COLOR, center, 5 + pulse)
            pygame.draw.circle(self.screen, (255, 250, 225), center, 2)

        pygame.draw.rect(self.screen, ARENA_EDGE, board_rect, width=2)

    def _draw_wrapped_text(self, text, x, y, max_width, font, color, max_lines=2):
        words = str(text).split()
        lines = []
        current_line = ""
        for word in words:
            candidate = f"{current_line} {word}".strip()
            if font.size(candidate)[0] <= max_width:
                current_line = candidate
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        for line in lines[:max_lines]:
            self._draw_text(line, (x, y), font, color)
            y += font.get_linesize() + 2

    def _draw_status_panel(self):
        """Render the control centre, match health and live search telemetry."""
        panel = pygame.Rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT)
        pygame.draw.rect(self.screen, (7, 13, 22), panel.move(0, 5), border_radius=16)
        pygame.draw.rect(self.screen, PANEL_BACKGROUND, panel, border_radius=16)
        pygame.draw.rect(self.screen, PANEL_BORDER, panel, width=1, border_radius=16)

        self._draw_text("CONTROL CENTER", (PANEL_LEFT + 20, PANEL_TOP + 13), self.heading_font)
        pygame.draw.circle(self.screen, SUCCESS_COLOR, (PANEL_LEFT + PANEL_WIDTH - 24, PANEL_TOP + 27), 5)
        self._draw_text("MATCH CONFIGURATION", (PANEL_LEFT + 20, PANEL_TOP + 43), self.tiny_font, MUTED)

        self._draw_button(
            pygame.Rect(PANEL_LEFT + 20, PANEL_TOP + 62, 400, 34),
            f"MODE   /   {self.current_mode.upper()}", "mode", active=True,
        )
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 20, PANEL_TOP + 103, 400, 34),
            f"AI SEARCH   /   {self.current_algorithm}", "algorithm", active=True,
        )

        self._draw_text("SEARCH DEPTH", (PANEL_LEFT + 20, PANEL_TOP + 151), self.tiny_font, MUTED)
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 235, PANEL_TOP + 141, 48, 31),
            "−", "depth_minus", enabled=self.search_depth > 1,
        )
        depth_rect = pygame.Rect(PANEL_LEFT + 291, PANEL_TOP + 141, 68, 31)
        pygame.draw.rect(self.screen, (12, 23, 35), depth_rect, border_radius=8)
        pygame.draw.rect(self.screen, PANEL_BORDER, depth_rect, width=1, border_radius=8)
        self._draw_centered_text(f"{self.search_depth} PLY", depth_rect, self.font, ACCENT_COLOR)
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 367, PANEL_TOP + 141, 48, 31),
            "+", "depth_plus", enabled=self.search_depth < 3,
        )

        button_y = PANEL_TOP + 184
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 20, button_y, 190, 37),
            "▶  AI STEP", "ai_step", primary=True,
        )
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 230, button_y, 190, 37),
            f"AUTO PLAY  {'ON' if self.auto_play else 'OFF'}", "auto",
            active=self.auto_play,
        )
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 20, button_y + 44, 190, 37),
            "▶  RESUME" if self.paused else "Ⅱ  PAUSE", "pause",
            active=self.paused,
        )
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 230, button_y + 44, 190, 37),
            "↻  RESET MATCH", "reset",
        )
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 20, button_y + 88, 190, 34),
            "＋  LOAD PLUGIN", "plugin_load",
        )
        self._draw_button(
            pygame.Rect(PANEL_LEFT + 230, button_y + 88, 190, 34),
            "CLEAR PLUGIN", "plugin_clear", enabled=self.plugin_path is not None,
            active=self.plugin_path is not None,
        )

        divider_y = PANEL_TOP + 347
        pygame.draw.line(
            self.screen, PANEL_BORDER,
            (PANEL_LEFT + 20, divider_y), (PANEL_LEFT + PANEL_WIDTH - 20, divider_y), 1,
        )
        status_y = divider_y + 12
        self._draw_text("MATCH STATUS", (PANEL_LEFT + 20, status_y), self.heading_font)

        if self.state.is_terminal:
            status_text = "MATCH FINISHED"
            status_color = WARNING_COLOR
        elif self.paused:
            status_text = "PAUSED"
            status_color = WARNING_COLOR
        elif self._is_ai_player(self.state.current_player):
            status_text = "AI TURN"
            status_color = ACCENT_COLOR
        else:
            status_text = "PLAYER TURN"
            status_color = SUCCESS_COLOR
        status_chip = pygame.Rect(PANEL_LEFT + 278, status_y + 2, 142, 25)
        pygame.draw.rect(self.screen, (12, 23, 35), status_chip, border_radius=12)
        pygame.draw.rect(self.screen, status_color, status_chip, width=1, border_radius=12)
        self._draw_centered_text(status_text, status_chip, self.tiny_font, status_color)

        info_y = status_y + 34
        cycle_rect = pygame.Rect(PANEL_LEFT + 20, info_y, 116, 38)
        turn_rect = pygame.Rect(PANEL_LEFT + 146, info_y, 274, 38)
        for rect in (cycle_rect, turn_rect):
            pygame.draw.rect(self.screen, PANEL_CARD, rect, border_radius=8)
            pygame.draw.rect(self.screen, PANEL_BORDER, rect, width=1, border_radius=8)
        self._draw_text("CYCLE", (cycle_rect.x + 9, cycle_rect.y + 4), self.tiny_font, MUTED)
        self._draw_text(str(self.state.cycle_number), (cycle_rect.x + 9, cycle_rect.y + 18), self.font, WHITE)
        active_player_color = PLAYER_1_COLOR if self.state.current_player == PlayerId.PLAYER_1 else PLAYER_2_COLOR
        self._draw_text("CURRENT TURN", (turn_rect.x + 10, turn_rect.y + 4), self.tiny_font, MUTED)
        self._draw_text(
            f"PLAYER {self.state.current_player.value}",
            (turn_rect.x + 10, turn_rect.y + 17), self.font, active_player_color,
        )

        card_y = info_y + 46
        self._draw_player_status_card(
            pygame.Rect(PANEL_LEFT + 20, card_y, 194, 65),
            PlayerId.PLAYER_1, PLAYER_1_COLOR,
        )
        self._draw_player_status_card(
            pygame.Rect(PANEL_LEFT + 226, card_y, 194, 65),
            PlayerId.PLAYER_2, PLAYER_2_COLOR,
        )

        event_y = card_y + 69
        self._draw_text("LAST EVENT", (PANEL_LEFT + 20, event_y), self.tiny_font, MUTED)
        message_color = DANGER_COLOR if "error" in self.last_message.lower() else WHITE
        self._draw_wrapped_text(
            self.last_message, PANEL_LEFT + 20, event_y + 16,
            PANEL_WIDTH - 40, self.small_font, message_color, max_lines=2,
        )

        search_y = PANEL_TOP + 562
        pygame.draw.line(
            self.screen, PANEL_BORDER,
            (PANEL_LEFT + 20, search_y - 4), (PANEL_LEFT + PANEL_WIDTH - 20, search_y - 4), 1,
        )
        search = self.last_search_result
        search_label = "AI SEARCH TELEMETRY"
        self._draw_text(search_label, (PANEL_LEFT + 20, search_y), self.tiny_font, ACCENT_COLOR)
        if search is None:
            values = ("—", "—", "—", "—")
        else:
            values = (
                f"{search.nodes_explored:,}",
                f"{search.elapsed_time_ms:.2f} ms",
                f"{search.cutoffs:,}",
                f"{search.pruned_branches:,}",
            )
        metric_y = search_y + 19
        metric_w = 194
        metric_h = 25
        metric_data = (
            ("NODES", values[0], PLAYER_1_COLOR),
            ("TIME", values[1], ACCENT_COLOR),
            ("CUTOFFS", values[2], WARNING_COLOR),
            ("PRUNED", values[3], SUCCESS_COLOR),
        )
        for index, (label, value, accent) in enumerate(metric_data):
            col = index % 2
            row = index // 2
            rect = pygame.Rect(
                PANEL_LEFT + 20 + col * 206,
                metric_y + row * 30,
                metric_w,
                metric_h,
            )
            self._draw_search_metric(rect, label, value, accent)

    def _draw_interface(self):
        """Draw the next-gen tactical presentation; gameplay remains untouched."""
        self._draw_background()

        # Command header.
        self._draw_text("TANK BATTLE", (28, 13), self.title_font)
        self._draw_text(
            "TACTICAL ARENA   /   ADVERSARIAL SEARCH   /   MINIMAX + ALPHA-BETA",
            (31, 53), self.small_font, MUTED,
        )
        brand_rect = pygame.Rect(WINDOW_WIDTH - 237, 22, 207, 34)
        pygame.draw.rect(self.screen, (16, 53, 69), brand_rect, border_radius=17)
        pygame.draw.rect(self.screen, ACCENT_COLOR, brand_rect, width=1, border_radius=17)
        self._draw_centered_text(
            "AI FINAL PROJECT  ·  TASK 02", brand_rect, self.tiny_font, ACCENT_COLOR
        )
        live_x = WINDOW_WIDTH - 258
        pygame.draw.circle(self.screen, SUCCESS_COLOR, (live_x, 39), 4)

        # Battlefield frame and identity.
        board_card = pygame.Rect(18, 95, BOARD_WIDTH + 20, BOARD_HEIGHT + 42)
        pygame.draw.rect(self.screen, (4, 9, 16), board_card.move(0, 6), border_radius=16)
        pygame.draw.rect(self.screen, (18, 32, 47), board_card, border_radius=16)
        pygame.draw.rect(self.screen, PANEL_BORDER, board_card, width=1, border_radius=16)
        self._draw_arena_corners(board_card)
        self._draw_text("BATTLEFIELD", (BOARD_LEFT, 88), self.heading_font)
        self._draw_text(
            f"{GAME_WIDTH} × {GAME_HEIGHT} GRID   ·   BASE ASSAULT",
            (BOARD_LEFT + 176, 94), self.tiny_font, MUTED,
        )

        self.buttons = []
        self._draw_board()
        self._draw_status_panel()

        # Legend and concise controls are placed in small HUD chips.
        legend_y = BOARD_TOP + BOARD_HEIGHT + 12
        legend_items = (
            (BOARD_LEFT, PLAYER_1_COLOR, "P1  BLUE"),
            (BOARD_LEFT + 116, PLAYER_2_COLOR, "P2  RED"),
            (BOARD_LEFT + 226, GOLD_COLOR, "PROJECTILE"),
        )
        for x, color, label in legend_items:
            chip = pygame.Rect(x, legend_y, 104, 20)
            pygame.draw.rect(self.screen, (17, 31, 45), chip, border_radius=9)
            pygame.draw.circle(self.screen, color, (chip.x + 10, chip.centery), 3)
            self._draw_text(label, (chip.x + 19, chip.y + 4), self.tiny_font, color)
        self._draw_text(
            "P1 WASD / F FIRE     ·     P2 ARROWS / CTRL FIRE",
            (BOARD_LEFT, legend_y + 25), self.small_font, MUTED,
        )

        # Pause and result screens use a focused modal instead of plain text.
        if self.paused or self.state.is_terminal:
            overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
            overlay.fill((3, 8, 16, 178))
            self.screen.blit(overlay, (BOARD_LEFT, BOARD_TOP))
            modal = pygame.Rect(
                BOARD_LEFT + 76,
                BOARD_TOP + BOARD_HEIGHT // 2 - 66,
                BOARD_WIDTH - 152,
                132,
            )
            pygame.draw.rect(self.screen, (7, 16, 27), modal.move(0, 5), border_radius=16)
            pygame.draw.rect(self.screen, PANEL_BACKGROUND, modal, border_radius=16)
            if self.state.is_terminal:
                accent = WARNING_COLOR if self.state.winner is None else (
                    PLAYER_1_COLOR if self.state.winner == PlayerId.PLAYER_1 else PLAYER_2_COLOR
                )
                headline = "MATCH DRAW" if self.state.winner is None else f"PLAYER {self.state.winner.value} VICTORY"
                subline = "The battlefield is neutralized" if self.state.winner is None else "Enemy base neutralized  ·  Match complete"
            else:
                accent = WARNING_COLOR
                headline = "GAME PAUSED"
                subline = "Press P or RESUME to return to the battlefield"
            pygame.draw.rect(self.screen, accent, modal, width=2, border_radius=16)
            accent_line = pygame.Rect(modal.x + 24, modal.y + 15, 42, 3)
            pygame.draw.rect(self.screen, accent, accent_line, border_radius=2)
            self._draw_centered_text(
                headline, pygame.Rect(modal.x + 10, modal.y + 32, modal.width - 20, 38),
                self.title_font, accent,
            )
            self._draw_centered_text(
                subline, pygame.Rect(modal.x + 12, modal.y + 76, modal.width - 24, 25),
                self.small_font, MUTED,
            )

        pygame.display.flip()

    def _handle_button(self, action):
        if action == "mode":
            self._change_mode()
        elif action == "algorithm":
            self._change_algorithm()
        elif action == "depth_minus":
            self._change_depth(-1)
        elif action == "depth_plus":
            self._change_depth(1)
        elif action == "ai_step":
            self._run_ai_turn()
        elif action == "auto":
            self.auto_play = not self.auto_play
            self.last_message = (
                "Automatic AI play enabled."
                if self.auto_play else "Automatic AI play disabled."
            )
        elif action == "pause":
            self.paused = not self.paused
        elif action == "reset":
            self._reset_game()
        elif action == "plugin_load":
            self._load_plugin()
        elif action == "plugin_clear":
            self._clear_plugin()

    def _handle_mouse_click(self, position):
        for rect, action, enabled in self.buttons:
            if enabled and rect.collidepoint(position):
                self._handle_button(action)
                return

    def run(self):
        """Run the PyGame event loop."""
        while self.running:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    self._handle_keydown(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._handle_mouse_click(event.pos)

            if (
                self.auto_play
                and not self.paused
                and not self.state.is_terminal
                and self._is_ai_player(self.state.current_player)
                and pygame.time.get_ticks() >= self.next_ai_time
            ):
                self._run_ai_turn()

            self._draw_interface()
        pygame.quit()


def main():
    TankBattleApp().run()


if __name__ == "__main__":
    main()
