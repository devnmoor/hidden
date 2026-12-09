import pygame, math, random

from general.engine import Scene, pointer, target_scale, font, load_image

W, H = 1000, 650

# Colors
BG = (18, 22, 28)
ARM = (210, 220, 235)
NEEDLE = (245, 215, 125)
DOT = (255, 90, 120)
GREEN = (0, 255, 0)
RED = (255, 70, 70)

# Difficulty
DOT_RADIUS = {1: 16, 2: 12, 3: 9, 4: 8}
HIT_MARGIN = {1: 10, 2: 8, 3: 6, 4: 5}
LOWER_SPEED = {1: 0.60, 2: 0.45, 3: 0.34, 4: 0.30}
SPIN_SPEED = {1: 1.1, 2: 1.6, 3: 2.2, 4: 2.6}

# The record player sprite is drawn this many times bigger.
SPRITE_SCALE = 1.8
# Center of the turntable platter inside the original 320x320 sprite
PLATTER_IN_SPRITE = (147, 90)
# Where the platter sits on screen
PLATTER = (430, 255)

# Dot path: an oval that matches the platter seen at an angle.
# Semi-axes: a = 100 (x radius), b = 55 (y radius).
OVAL_A = 100
OVAL_B = 55

# Tonearm pivot, to the right of the player. The arm reaches the middle of
# the platter and can swing this far (radians) either side of it.
PIVOT = (735, 170)
ARM_SWING = 0.25


def clamp(v, a, b):
    return max(a, min(b, v))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def load_record_frames(count=8):
    """Loads assets/records/record0.png ... record7.png (the spinning turntable)."""
    frames = []
    for i in range(count):
        img = load_image("records", f"record{i}.png")
        if img is None:
            continue
        w, h = img.get_size()
        frames.append(pygame.transform.scale(img, (int(w * SPRITE_SCALE), int(h * SPRITE_SCALE))))
    if not frames:
        fallback = pygame.Surface((int(320 * SPRITE_SCALE),) * 2, pygame.SRCALPHA)
        c = (int(PLATTER_IN_SPRITE[0] * SPRITE_SCALE), int(PLATTER_IN_SPRITE[1] * SPRITE_SCALE))
        pygame.draw.ellipse(fallback, (40, 30, 35), (c[0] - 110, c[1] - 62, 220, 124))
        frames.append(fallback)
    return frames


class RecordGame(Scene):
    size = (W, H)

    def __init__(self, difficulty=3):
        super().__init__()
        self.difficulty = difficulty
        self.dot_radius = DOT_RADIUS[difficulty]
        self.hit_margin = int(HIT_MARGIN[difficulty] * target_scale())
        self.lower_speed = LOWER_SPEED[difficulty]
        self.spin_speed = SPIN_SPEED[difficulty]

        # --- Record animation frames ---
        self.record_frames = load_record_frames()
        self.frame_count = len(self.record_frames)
        fw, fh = self.record_frames[0].get_size()
        # Position the sprite so its platter lands on PLATTER
        self.sprite_center = (PLATTER[0] - (PLATTER_IN_SPRITE[0] - 160) * SPRITE_SCALE,
                              PLATTER[1] - (PLATTER_IN_SPRITE[1] - 160) * SPRITE_SCALE)
        self.frame_time = 1.0 / 12.0

        # Keep dot fully inside the oval by shrinking axes by dot radius
        self.a_in = max(1, OVAL_A - self.dot_radius)
        self.b_in = max(1, OVAL_B - self.dot_radius)

        # --- Tonearm ---
        self.arm_len = dist(PIVOT, PLATTER)
        self.base_angle = math.atan2(PLATTER[1] - PIVOT[1], PLATTER[0] - PIVOT[0])

        self.won = False
        self.new_round()

    def new_round(self):
        self.spinning_angle = 0.0
        self.lowering = False
        self.needle_h = 1.0
        self.lost = False
        self.resolved = False
        self.lost_timer = 0.0
        self.anim_t = 0.0
        self.arm_rel = -ARM_SWING * 0.8   # start parked off to the side
        self.dot_phase = random.uniform(-math.pi, math.pi)  # random position on oval

    def arm_angle_from(self, pos):
        """Arm follows the pointer but only swings over the platter, like a tonearm."""
        ang = math.atan2(pos[1] - PIVOT[1], pos[0] - PIVOT[0])
        rel = (ang - self.base_angle + math.pi) % math.tau - math.pi
        return clamp(rel, -ARM_SWING, ARM_SWING)

    def tip(self):
        ang = self.base_angle + self.arm_rel
        return (PIVOT[0] + math.cos(ang) * self.arm_len,
                PIVOT[1] + math.sin(ang) * self.arm_len)

    def dot_pos(self):
        """Dot moves around an oval on the platter, with a random start each round."""
        a = self.spinning_angle + self.dot_phase
        return (PLATTER[0] + math.cos(a) * self.a_in,
                PLATTER[1] + math.sin(a) * self.b_in)

    def handle_event(self, e):
        if self.won:
            return
        if self.lost:
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.lost_timer > 0.5:
                self.new_round()
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.lowering = True
            self.arm_rel = self.arm_angle_from(e.pos)
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.lowering = False

    def update(self, dt):
        # Record frame animation (loops forever)
        self.anim_t += dt

        if self.lost:
            self.lost_timer += dt
            return
        if self.resolved:
            return

        self.spinning_angle = (self.spinning_angle + self.spin_speed * dt) % (math.tau)

        # Arm follows the pointer (hover with a mouse, or your finger while holding)
        self.arm_rel = self.arm_angle_from(pointer.pos)
        if self.lowering:
            self.needle_h = max(0.0, self.needle_h - self.lower_speed * dt)
        else:
            self.needle_h = min(1.0, self.needle_h + (self.lower_speed * 0.50) * dt)

        contact = self.needle_h <= 0.06

        # Win/lose once at contact moment while lowering
        if contact and self.lowering:
            if dist(self.tip(), self.dot_pos()) <= (self.dot_radius + self.hit_margin):
                self.won = True
            else:
                self.lost = True
            self.resolved = True
            self.lowering = False

    def draw(self, screen):
        screen.fill(BG)

        frame_idx = int(self.anim_t / self.frame_time) % self.frame_count
        frame = self.record_frames[frame_idx]
        screen.blit(frame, frame.get_rect(center=(int(self.sprite_center[0]), int(self.sprite_center[1]))))

        # Moving dot on oval path (faint guide shows the path)
        guide = pygame.Rect(0, 0, self.a_in * 2, self.b_in * 2)
        guide.center = PLATTER
        pygame.draw.ellipse(screen, (120, 60, 80), guide, 1)
        dpos = self.dot_pos()
        pygame.draw.circle(screen, DOT, (int(dpos[0]), int(dpos[1])), self.dot_radius)

        # Arm + needle
        arm_end = self.tip()
        pivot_i = (int(PIVOT[0]), int(PIVOT[1]))
        pygame.draw.circle(screen, (90, 95, 110), pivot_i, 22)
        pygame.draw.circle(screen, ARM, pivot_i, 14)
        pygame.draw.line(screen, ARM, pivot_i, (int(arm_end[0]), int(arm_end[1] - 22 * self.needle_h)), 10)

        contact = self.needle_h <= 0.06
        tip_draw = (int(arm_end[0]), int(arm_end[1] - (22 * self.needle_h)))
        # needle shadow shows where it will land
        pygame.draw.circle(screen, (60, 60, 70), (int(arm_end[0]), int(arm_end[1])), 6, 2)
        pygame.draw.circle(screen, NEEDLE, tip_draw, 9 if not contact else 6)

        bar = pygame.Rect(W - 60, 200, 18, 260)
        pygame.draw.rect(screen, (50, 55, 65), bar, border_radius=8)
        fill = int(bar.h * (1 - self.needle_h))
        pygame.draw.rect(screen, NEEDLE, (bar.x, bar.bottom - fill, bar.w, fill), border_radius=8)
        lbl = font(18, bold=True).render("DROP", True, (200, 200, 210))
        screen.blit(lbl, lbl.get_rect(center=(bar.centerx, bar.bottom + 18)))

        if self.won:
            t = font(44, bold=True).render("LEVEL COMPLETE", True, GREEN)
            screen.blit(t, t.get_rect(center=(W // 2, 60)))
        elif self.lost:
            t = font(44, bold=True).render("TRY AGAIN", True, RED)
            screen.blit(t, t.get_rect(center=(W // 2, 60)))
            s = font(24).render("Tap to reset the needle", True, (220, 220, 230))
            screen.blit(s, s.get_rect(center=(W // 2, 105)))
        else:
            s = font(24).render("Hold to lower the needle onto the pink dot", True, (200, 205, 215))
            screen.blit(s, s.get_rect(center=(W // 2, 40)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("record")
