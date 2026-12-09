import pygame
import random

from general.engine import Scene, pointer, target_scale, font

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 1000

# Vibrant electrical colors
COLORS = {
    "red": (255, 50, 50),
    "blue": (50, 120, 255),
    "yellow": (255, 210, 0),
    "pink": (255, 80, 200),
    "green": (60, 210, 90),
    "orange": (255, 140, 30),
}

# Difficulty: more wires and smaller sockets to grab / hit
WIRES = {1: 4, 2: 4, 3: 5, 4: 6}
NODE_RADIUS = {1: 32, 2: 26, 3: 21, 4: 17}


class WireGame(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False
        self.game_cleared = False
        self.node_radius = int(NODE_RADIUS[difficulty] * target_scale())

        # --- COORDINATES ---
        self.left_x = 180
        self.right_x = WIDTH - 180
        n = WIRES[difficulty]
        top, bottom = 280, 730
        self.y_positions = [int(top + i * (bottom - top) / (n - 1)) for i in range(n)]

        # --- GAME STATE ---
        self.colors_keys = list(COLORS.keys())[:n]
        self.left_colors = random.sample(self.colors_keys, n)
        self.right_colors = random.sample(self.colors_keys, n)
        while self.right_colors == self.left_colors:
            random.shuffle(self.right_colors)

        self.active_line = None
        self.completed_connections = []
        self.wrong_flash = None   # (right index, time left)

    # Node centers (where the colored terminals are drawn)
    def left_node(self, i):
        return (self.left_x - 20, self.y_positions[i])

    def right_node(self, i):
        return (self.right_x + 20, self.y_positions[i])

    def draw_beveled_wire(self, surf, start, end, color):
        """Draws a wire with a shadow/highlight to look 3D."""
        shadow_color = (max(0, color[0]-80), max(0, color[1]-80), max(0, color[2]-80))
        pygame.draw.line(surf, shadow_color, (start[0], start[1]+4), (end[0], end[1]+4), 16)
        pygame.draw.line(surf, color, start, end, 12)
        highlight = (min(255, color[0]+50), min(255, color[1]+50), min(255, color[2]+50))
        pygame.draw.line(surf, highlight, (start[0], start[1]-2), (end[0], end[1]-2), 4)

    def handle_event(self, event):
        if self.game_cleared:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for i in range(len(self.y_positions)):
                if any(conn[0] == i for conn in self.completed_connections):
                    continue
                nx, ny = self.left_node(i)
                if ((mx - nx) ** 2 + (my - ny) ** 2) ** 0.5 < self.node_radius:
                    self.active_line = i
                    break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.active_line is not None:
                mx, my = event.pos
                for i in range(len(self.y_positions)):
                    nx, ny = self.right_node(i)
                    if ((mx - nx) ** 2 + (my - ny) ** 2) ** 0.5 < self.node_radius:
                        if self.left_colors[self.active_line] == self.right_colors[i]:
                            self.completed_connections.append(
                                (self.active_line, i, self.left_colors[self.active_line]))
                        else:
                            self.wrong_flash = (i, 0.4)
                        break
                self.active_line = None
                if len(self.completed_connections) == len(self.colors_keys):
                    self.game_cleared = True
                    self.won = True

    def update(self, dt):
        if self.wrong_flash:
            i, t = self.wrong_flash
            self.wrong_flash = (i, t - dt) if t - dt > 0 else None

    def draw(self, surf):
        # Slightly Lighter Gray background
        surf.fill((50, 50, 55))

        # Draw "Panel Screws" for detail
        for corner in [(40, 120), (WIDTH-40, 120), (40, 880), (WIDTH-40, 880)]:
            pygame.draw.circle(surf, (30, 30, 35), corner, 8)

        title = font(40, bold=True).render("Match the wires", True, (220, 220, 225))
        surf.blit(title, title.get_rect(center=(WIDTH // 2, 150)))

        # Draw Right Sockets
        for i, y in enumerate(self.y_positions):
            color = COLORS[self.right_colors[i]]
            pygame.draw.rect(surf, (30, 30, 35), (self.right_x - 10, y - 30, 60, 60), border_radius=5)
            pygame.draw.circle(surf, color, self.right_node(i), 18)
            if self.wrong_flash and self.wrong_flash[0] == i:
                pygame.draw.circle(surf, (255, 255, 255), self.right_node(i), 26, 4)

        # Draw Static Connections
        for s_idx, e_idx, color_name in self.completed_connections:
            self.draw_beveled_wire(surf, (self.left_x, self.y_positions[s_idx]),
                                   self.right_node(e_idx), COLORS[color_name])

        # Draw Active Dragging Wire
        if self.active_line is not None:
            self.draw_beveled_wire(surf, (self.left_x, self.y_positions[self.active_line]),
                                   pointer.pos, COLORS[self.left_colors[self.active_line]])

        # Draw Left Sockets
        for i, y in enumerate(self.y_positions):
            color = COLORS[self.left_colors[i]]
            pygame.draw.rect(surf, (30, 30, 35), (self.left_x - 50, y - 30, 60, 60), border_radius=5)
            pygame.draw.circle(surf, color, self.left_node(i), 18)

        if self.game_cleared:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            surf.blit(overlay, (0, 0))
            done_text = font(120, bold=True).render("DONE!", True, (0, 255, 127))
            surf.blit(done_text, done_text.get_rect(center=(WIDTH//2, HEIGHT//2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("fridge")
