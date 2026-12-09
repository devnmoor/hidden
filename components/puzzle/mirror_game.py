import pygame
import math
import random

from general.engine import Scene, pointer, target_scale, font, load_image

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 1000
MARGIN_1_5_INCH = 144

# Difficulty: smaller cloth and more smudges as the rooms get harder
BRUSH_SIZE = {1: 30, 2: 25, 3: 21, 4: 18}
SMUDGES = {1: 7, 2: 9, 3: 11, 4: 13}


class MirrorRoom(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False
        self.game_cleared = False
        self.brush_size = int(BRUSH_SIZE[difficulty] * target_scale())
        self.last_pos = None
        self.frames_since_check = 0

        original_img = load_image("mirror.png")
        if original_img:
            w, h = original_img.get_size()
            scale_factor = (HEIGHT * 0.85) / h
            self.mirror_img = pygame.transform.scale(original_img, (int(w * scale_factor), int(HEIGHT * 0.85)))
        else:
            # Fallback if image can't be found
            self.mirror_img = pygame.Surface((400, 850))
            self.mirror_img.fill((180, 180, 180))

        # IMPORTANT: Define self.rect BEFORE calling create_restricted_dirt
        self.rect = self.mirror_img.get_rect(center=(WIDTH // 2, HEIGHT // 2))

        # --- DIRT LAYER ---
        self.dirt_layer = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        self.create_restricted_dirt()
        self.start_dirt = max(1, pygame.mask.from_surface(self.dirt_layer).count())
        self.dirt_left = self.start_dirt

        self.brush = pygame.Surface((self.brush_size*2, self.brush_size*2), pygame.SRCALPHA)
        pygame.draw.circle(self.brush, (0, 0, 0, 150), (self.brush_size, self.brush_size), self.brush_size)

    def create_restricted_dirt(self):
        self.dirt_layer.fill((0, 0, 0, 0))
        min_x = MARGIN_1_5_INCH
        max_x = self.rect.width - MARGIN_1_5_INCH
        min_y = MARGIN_1_5_INCH
        max_y = self.rect.height - MARGIN_1_5_INCH

        if max_x > min_x and max_y > min_y:
            for _ in range(SMUDGES[self.difficulty]):
                x = random.randint(min_x, max_x)
                y = random.randint(min_y, max_y)
                size = random.randint(40, 70)
                for r in range(size, 0, -4):
                    alpha = 240 - (r * 3)
                    if alpha < 0: alpha = 0
                    pygame.draw.circle(self.dirt_layer, (35, 30, 25, alpha), (x, y), r)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.last_pos = None

    def scrub(self, pos):
        lx, ly = pos[0] - self.rect.x, pos[1] - self.rect.y
        self.dirt_layer.blit(self.brush, (lx-self.brush_size, ly-self.brush_size),
                             special_flags=pygame.BLEND_RGBA_SUB)

    def update(self, dt):
        if self.game_cleared:
            return
        if pointer.down:
            mx, my = pointer.pos
            if self.rect.collidepoint(mx, my):
                # Fill in the gaps between frames so fast strokes still clean
                if self.last_pos is not None:
                    dx, dy = mx - self.last_pos[0], my - self.last_pos[1]
                    steps = int(math.hypot(dx, dy) // max(4, self.brush_size // 2))
                    for s in range(1, steps + 1):
                        t = s / (steps + 1)
                        self.scrub((self.last_pos[0] + dx * t, self.last_pos[1] + dy * t))
                self.scrub((mx, my))
                self.last_pos = (mx, my)

                self.frames_since_check += 1
                if self.frames_since_check >= 4:
                    self.frames_since_check = 0
                    self.dirt_left = pygame.mask.from_surface(self.dirt_layer).count()
                    # Zero-pixel tolerance check
                    if self.dirt_left == 0:
                        self.game_cleared = True
                        self.won = True
            else:
                self.last_pos = None
        else:
            self.last_pos = None
            if self.frames_since_check:
                self.frames_since_check = 0
                self.dirt_left = pygame.mask.from_surface(self.dirt_layer).count()
                if self.dirt_left == 0:
                    self.game_cleared = True
                    self.won = True

    def draw(self, surf):
        surf.fill((15, 15, 20))
        surf.blit(self.mirror_img, self.rect)
        surf.blit(self.dirt_layer, self.rect)

        clean = int(100 * (1 - self.dirt_left / self.start_dirt))   # only 100 when spotless
        if not self.game_cleared:
            txt = font(28, bold=True).render(f"Clean: {clean}%", True, (220, 220, 230))
            surf.blit(txt, txt.get_rect(midtop=(WIDTH // 2, 22)))

        if self.game_cleared:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            surf.blit(overlay, (0, 0))
            done_text = font(120, bold=True).render("DONE!", True, (0, 255, 127))
            surf.blit(done_text, done_text.get_rect(center=(WIDTH//2, HEIGHT//2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("mirror")
