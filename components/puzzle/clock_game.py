import pygame
import math
import random

from general.engine import Scene, target_scale, font, load_image

WIDTH, HEIGHT = 800, 1000

# Difficulty: how close each hand must be (minutes / hours) and how visible
# the faint "ghost" hands showing the target time are.
MINUTE_TOLERANCE = {1: 5.0, 2: 4.0, 3: 3.0, 4: 2.0}
HOUR_TOLERANCE = {1: 1.0, 2: 0.8, 3: 0.6, 4: 0.5}
GHOST_ALPHA = {1: 70, 2: 50, 3: 35, 4: 25}


class ClockGame(Scene):
    size = (WIDTH, HEIGHT)
    letterbox_color = (28, 24, 22)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False
        self.game_cleared = False
        self.show_done_overlay = False
        self.clear_timer = 0.0

        self.target_hour = random.randint(1, 12)
        self.target_minute = random.randint(0, 59)

        self.current_hour = 0
        self.current_minute = 0

        self.active_hand = None
        self.is_dragging = False

        self.bg_img = None
        original = load_image("clock1.png")
        if original:
            orig_w, orig_h = original.get_size()
            new_w = 700
            aspect_ratio = orig_h / orig_w
            new_h = int(new_w * aspect_ratio)
            self.bg_img = pygame.transform.scale(original, (new_w, new_h))
            self.img_rect = self.bg_img.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40))

            face_y_offset = int(new_h * 0.65)
            self.center = (self.img_rect.centerx + 5, self.img_rect.top + face_y_offset)
            self.radius = 145
        else:
            self.center = (WIDTH // 2, HEIGHT // 2)
            self.radius = 180

        # Grab area for the hands (a little beyond the face in touch mode)
        self.grab_radius = self.radius * (1.0 + 0.25 * (target_scale() - 1))

        # The ghost hands never move, so draw them once.
        self.ghost = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        alpha = GHOST_ALPHA[difficulty]
        self._hand(self.ghost, self.target_minute, False, 0.75, (200, 0, 0, alpha), 12)
        self._hand(self.ghost, self.target_hour + (self.target_minute / 60), True, 0.45,
                   (0, 0, 0, alpha), 16)

    def get_angle_from_mouse(self, mouse_pos):
        dx = mouse_pos[0] - self.center[0]
        dy = mouse_pos[1] - self.center[1]
        return (math.degrees(math.atan2(dy, dx)) + 90) % 360

    def _hand(self, surf, val, is_hour, length_mult, color, thickness):
        angle_deg = (val % 12 * 30) if is_hour else (val * 6)
        angle = math.radians(angle_deg - 90)
        end_x = self.center[0] + (self.radius * length_mult) * math.cos(angle)
        end_y = self.center[1] + (self.radius * length_mult) * math.sin(angle)
        pygame.draw.line(surf, color, self.center, (end_x, end_y), thickness)

    def check_win(self):
        m_diff = abs(self.current_minute - self.target_minute)
        if m_diff > 30: m_diff = 60 - m_diff

        # We check hour hand based on the 12-hour cycle
        h_target_pos = self.target_hour + (self.target_minute / 60)
        h_diff = abs((self.current_hour % 12) - (h_target_pos % 12))
        if h_diff > 6: h_diff = 12 - h_diff

        if m_diff <= MINUTE_TOLERANCE[self.difficulty] and h_diff <= HOUR_TOLERANCE[self.difficulty]:
            self.current_minute = self.target_minute
            self.current_hour = h_target_pos
            self.game_cleared = True
            self.won = True
            self.clear_timer = 0.0

    def handle_event(self, event):
        if self.game_cleared:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            dist = math.hypot(event.pos[0]-self.center[0], event.pos[1]-self.center[1])
            # Only start dragging if touching inside the clock face
            if dist < self.grab_radius:
                self.is_dragging = True
                self.active_hand = 'hour' if dist < self.radius * 0.4 else 'minute'
                self._drag_to(event.pos)

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.is_dragging:
                self.is_dragging = False
                self.active_hand = None
                self.check_win()

        elif event.type == pygame.MOUSEMOTION and self.is_dragging:
            self._drag_to(event.pos)

    def _drag_to(self, pos):
        # Grabbing right on the center pin gives no direction; ignore it.
        if math.hypot(pos[0]-self.center[0], pos[1]-self.center[1]) < 12:
            return
        angle = self.get_angle_from_mouse(pos)
        if self.active_hand == 'minute':
            self.current_minute = (angle / 360) * 60
        elif self.active_hand == 'hour':
            self.current_hour = (angle / 360) * 12

    def update(self, dt):
        if self.game_cleared and not self.show_done_overlay:
            self.clear_timer += dt
            if self.clear_timer > 0.2:
                self.show_done_overlay = True

    def draw(self, surf):
        surf.fill((28, 24, 22))
        if self.bg_img:
            surf.blit(self.bg_img, self.img_rect)

        goal_txt = font(80, bold=True).render(
            f"SET: {self.target_hour}:{self.target_minute:02d}", True, (255, 255, 255))
        surf.blit(goal_txt, goal_txt.get_rect(center=(WIDTH//2, 100)))

        # Shadows
        surf.blit(self.ghost, (0, 0))

        # Player Hands
        self._hand(surf, self.current_minute, False, 0.8, (220, 30, 30), 8)
        self._hand(surf, self.current_hour, True, 0.5, (20, 20, 20), 12)

        pygame.draw.circle(surf, (10, 10, 10), self.center, 8)

        if self.show_done_overlay:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 230))
            surf.blit(overlay, (0, 0))
            done_txt = font(80, bold=True).render("DONE!", True, (0, 255, 150))
            surf.blit(done_txt, done_txt.get_rect(center=(WIDTH//2, HEIGHT//2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("clock")
