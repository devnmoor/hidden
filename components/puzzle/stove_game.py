import pygame
import math
import random

from general.engine import Scene, pointer, target_scale, font, load_image

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 1000
PIXEL_SIZE = 4

# Difficulty: how close to the target you must stop (degrees) and how far
# your finger may drift off the dial's ring before the knob snaps back.
TOLERANCE = {1: 8, 2: 6, 3: 4, 4: 3}
PATH_WIDTH = {1: 60, 2: 50, 3: 42, 4: 35}

_pixel_circle_cache = {}


def pixel_circle(radius, color, width=0):
    """Pre-rendered blocky circle (cached, drawing it rect by rect every frame is slow)."""
    key = (radius, color, width)
    if key not in _pixel_circle_cache:
        size = 2 * radius + 2 * PIXEL_SIZE
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        for x in range(-radius, radius + PIXEL_SIZE, PIXEL_SIZE):
            for y in range(-radius, radius + PIXEL_SIZE, PIXEL_SIZE):
                dist = math.sqrt(x*x + y*y)
                inside = dist <= radius if width == 0 else radius - width <= dist <= radius
                if inside:
                    pygame.draw.rect(surf, color, (radius + x, radius + y, PIXEL_SIZE, PIXEL_SIZE))
        _pixel_circle_cache[key] = surf
    return _pixel_circle_cache[key]


class StoveGame(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False
        self.game_cleared = False
        self.show_done_overlay = False
        self.clear_timer = 0.0

        # --- 1. SPRITE LOADING ---
        raw_img = load_image("stove_burner.png")
        if raw_img:
            self.stove_img = pygame.transform.scale(raw_img, (450, 450))
            self.stove_rect = self.stove_img.get_rect(center=(WIDTH // 2, 320))
        else:
            self.stove_img = None   # pixel fallback burner

        # --- 2. LOGIC ---
        self.target_angle = random.randint(110, 310)
        self.current_angle = 0
        self.is_dragging = False
        self.tolerance = TOLERANCE[difficulty]
        self.path_width = int(PATH_WIDTH[difficulty] * target_scale())
        self.grab_width = int(35 * target_scale())

        # --- 3. POSITIONING ---
        self.center = (WIDTH // 2, HEIGHT // 2 + 150)
        self.knob_radius = 100

    def draw_pixel_circle(self, surf, center, radius, color, width=0):
        surf.blit(pixel_circle(radius, color, width), (center[0] - radius, center[1] - radius))

    def get_angle_from_pos(self, pos):
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        return (math.degrees(math.atan2(dy, dx)) + 90) % 360

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            dist = math.hypot(mx - self.center[0], my - self.center[1])
            if not self.game_cleared and abs(dist - self.knob_radius) < self.grab_width:
                self.is_dragging = True

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.is_dragging:
                # Success Check
                if abs(self.current_angle - self.target_angle) <= self.tolerance:
                    self.game_cleared = True
                    self.won = True
                    self.clear_timer = 0.0
                else:
                    self.current_angle = 0
            self.is_dragging = False

    def update(self, dt):
        # 1. Handle Knob Rotation
        if self.is_dragging and not self.game_cleared:
            mx, my = pointer.pos
            dist = math.hypot(mx - self.center[0], my - self.center[1])

            # Reset if cursor leaves the circular track
            if abs(dist - self.knob_radius) > self.path_width:
                self.is_dragging = False
                self.current_angle = 0
                return

            target_angle = self.get_angle_from_pos((mx, my))
            diff = (target_angle - self.current_angle + 180) % 360 - 180
            if abs(diff) < 30:
                self.current_angle = (self.current_angle + diff * 0.25) % 360

        # 2. Handle the "DONE!" Delay
        if self.game_cleared and not self.show_done_overlay:
            self.clear_timer += dt
            if self.clear_timer > 0.8:
                self.show_done_overlay = True

    def draw(self, surf):
        surf.fill((45, 47, 50))
        dist_to_target = abs((self.current_angle - self.target_angle + 180) % 360 - 180)

        # --- DRAW STOVE ---
        if self.stove_img:
            surf.blit(self.stove_img, self.stove_rect)

            # Real-time Proximity Glow
            if dist_to_target < 60 or self.game_cleared:
                glow_surf = pygame.Surface((450, 450), pygame.SRCALPHA)
                if self.game_cleared or dist_to_target <= self.tolerance:
                    max_alpha = 180
                else:
                    max_alpha = int(150 * (1 - (dist_to_target / 60)))
                for r in range(160, 0, -15):
                    ring_alpha = min(max_alpha, (160 - r) + (max_alpha // 2))
                    pygame.draw.circle(glow_surf, (255, 30, 0, ring_alpha), (225, 225), r)
                surf.blit(glow_surf, self.stove_rect)
        else:
            # Fallback Pixel Burner
            burner_center = (WIDTH // 2, 320)
            for r in [160, 120, 80]:
                self.draw_pixel_circle(surf, burner_center, r, (20, 20, 22), width=10)

            if self.game_cleared or dist_to_target < 10:
                color = (255, 60, 0)
            elif dist_to_target < 60:
                color = (int(100 * (1 - dist_to_target/60)), 20, 10)
            else:
                color = (35, 35, 40)
            self.draw_pixel_circle(surf, burner_center, 40, color)

        # --- TARGET ---
        t_rad = math.radians(self.target_angle - 90)
        tx = self.center[0] + math.cos(t_rad) * (self.knob_radius + 40)
        ty = self.center[1] + math.sin(t_rad) * (self.knob_radius + 40)
        pygame.draw.rect(surf, (0, 255, 100), (int(tx)-8, int(ty)-8, 16, 16))

        # --- KNOB ---
        self.draw_pixel_circle(surf, self.center, self.knob_radius + 6, (15, 15, 18))
        self.draw_pixel_circle(surf, self.center, self.knob_radius, (100, 100, 105))
        self.draw_pixel_circle(surf, self.center, self.knob_radius - 20, (80, 80, 85))

        rad = math.radians(self.current_angle - 90)
        px = self.center[0] + math.cos(rad) * (self.knob_radius - 15)
        py = self.center[1] + math.sin(rad) * (self.knob_radius - 15)
        pygame.draw.rect(surf, (220, 30, 30), (int(px)-10, int(py)-10, 20, 20))

        # --- DELAYED OVERLAY ---
        if self.show_done_overlay:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            surf.blit(overlay, (0, 0))
            done_text = font(120, bold=True).render("DONE!", True, (0, 255, 127))
            surf.blit(done_text, done_text.get_rect(center=(WIDTH//2, HEIGHT//2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("stove")
