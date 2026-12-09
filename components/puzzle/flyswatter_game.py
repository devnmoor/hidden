import pygame, random, math

from general.engine import Scene, pointer, settings, target_scale, font, load_image

W, H = 1000, 650
PLAY = pygame.Rect(70, 90, W - 140, H - 160)

WANDER = 140
SWING_COOLDOWN = 0.12

# Difficulty: more and faster flies, and a smaller swatter head
FLY_COUNT = {1: (5, 7), 2: (7, 9), 3: (9, 11), 4: (11, 14)}
MAX_SPEED = {1: 240, 2: 300, 3: 360, 4: 420}
HIT_SIZE = {1: 180, 2: 160, 3: 135, 4: 115}

# The swatter head sits above the cursor so you can see what you're aiming at.
# On a touch screen the head is centered on your finger instead.
HIT_OFFSET_X = 0
HIT_OFFSET_Y = -85

FLY_SIZE = (36, 36)
SWATTER_SIZE = (220, 220)

def vlen(x, y): return math.hypot(x, y)


class Fly:
    def __init__(self, max_speed):
        self.alive = True
        self.max_speed = max_speed
        self.pos = [random.uniform(PLAY.left + 20, PLAY.right - 20),
                    random.uniform(PLAY.top + 20, PLAY.bottom - 20)]
        sp = random.uniform(140, 320)
        ang = random.uniform(0, math.tau)
        self.vx = math.cos(ang) * sp
        self.vy = math.sin(ang) * sp
        self.t = random.uniform(0, 10)
        self.angle = 0.0
        self.scale = random.uniform(0.85, 1.15)

    def update(self, dt):
        self.t += dt * random.uniform(1.6, 2.4)
        self.vx += math.cos(self.t) * WANDER * dt
        self.vy += math.sin(self.t * 1.2) * WANDER * dt

        sp = vlen(self.vx, self.vy)
        if sp > self.max_speed:
            k = self.max_speed / sp
            self.vx *= k
            self.vy *= k

        self.pos[0] += self.vx * dt
        self.pos[1] += self.vy * dt

        if self.pos[0] < PLAY.left:
            self.pos[0] = PLAY.left
            self.vx *= -1
        if self.pos[0] > PLAY.right:
            self.pos[0] = PLAY.right
            self.vx *= -1
        if self.pos[1] < PLAY.top:
            self.pos[1] = PLAY.top
            self.vy *= -1
        if self.pos[1] > PLAY.bottom:
            self.pos[1] = PLAY.bottom
            self.vy *= -1

        if abs(self.vx) + abs(self.vy) > 5:
            self.angle = math.degrees(math.atan2(-self.vy, self.vx))

    def draw(self, s, fly_img):
        x, y = int(self.pos[0]), int(self.pos[1])
        img = fly_img
        if self.scale != 1.0:
            img = pygame.transform.smoothscale(
                fly_img,
                (int(FLY_SIZE[0] * self.scale), int(FLY_SIZE[1] * self.scale))
            )
        rot = pygame.transform.rotate(img, self.angle)
        s.blit(rot, rot.get_rect(center=(x, y)))


class Swatter:
    def __init__(self, img, hit_size, touch):
        self.img = img
        self.hit_size = hit_size
        self.touch = touch
        self.pos = (0, 0)
        self.swing = 0.0
        self.cooldown = 0.0

    def update(self, dt):
        self.pos = pointer.pos
        self.cooldown = max(0.0, self.cooldown - dt)
        self.swing = max(0.0, self.swing - dt * 6.0)

    def can_swing(self):
        return self.cooldown <= 0.0

    def swing_now(self):
        self.swing = 1.0
        self.cooldown = SWING_COOLDOWN

    def hit_rect(self):
        x, y = self.pos
        cx = x + HIT_OFFSET_X
        cy = y + (0 if self.touch else HIT_OFFSET_Y)
        return pygame.Rect(cx - self.hit_size // 2, cy - self.hit_size // 2, self.hit_size, self.hit_size)

    def draw(self, s):
        x, y = self.pos
        if self.touch:
            y -= HIT_OFFSET_Y    # move the drawing down so the head is under the finger
        rot = pygame.transform.rotate(self.img, -18 * self.swing)
        s.blit(rot, rot.get_rect(center=(x, y)))


class FlySwatterGame(Scene):
    size = (W, H)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False

        fly = load_image("fly.png")
        swatter = load_image("swatter.png")
        if fly is None:
            fly = pygame.Surface((40, 30), pygame.SRCALPHA)
            pygame.draw.ellipse(fly, (20, 20, 20), (8, 8, 24, 14))
        if swatter is None:
            swatter = pygame.Surface((320, 320), pygame.SRCALPHA)
            pygame.draw.rect(swatter, (60, 120, 200), (80, 20, 160, 150), 6)
            pygame.draw.rect(swatter, (110, 70, 40), (150, 170, 20, 130))
        self.fly_img = pygame.transform.smoothscale(fly, FLY_SIZE)
        swatter_img = pygame.transform.smoothscale(swatter, SWATTER_SIZE)

        hit = int(HIT_SIZE[difficulty] * min(1.25, target_scale()))
        self.swatter = Swatter(swatter_img, hit, settings.large_targets)
        self.flies = self.new_round()
        self.splats = []   # (x, y, time left)

    def new_round(self):
        lo, hi = FLY_COUNT[self.difficulty]
        return [Fly(MAX_SPEED[self.difficulty]) for _ in range(random.randint(lo, hi))]

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and not self.won:
            self.swatter.pos = e.pos
            if self.swatter.can_swing():
                self.swatter.swing_now()
                hitbox = self.swatter.hit_rect()
                for f in self.flies:
                    if f.alive and hitbox.collidepoint(int(f.pos[0]), int(f.pos[1])):
                        f.alive = False
                        self.splats.append([f.pos[0], f.pos[1], 1.2])

    def update(self, dt):
        self.swatter.update(dt)
        for s in self.splats:
            s[2] -= dt
        self.splats = [s for s in self.splats if s[2] > 0]

        if not self.won:
            for f in self.flies:
                if f.alive:
                    f.update(dt)
            if all(not f.alive for f in self.flies):
                self.won = True

    def draw(self, screen):
        # Bathroom tiles
        screen.fill((206, 226, 220))
        for x in range(0, W, 50):
            pygame.draw.line(screen, (190, 212, 206), (x, 0), (x, H), 2)
        for y in range(0, H, 50):
            pygame.draw.line(screen, (190, 212, 206), (0, y), (W, y), 2)

        # The plant the flies are buzzing around
        pot = pygame.Rect(W // 2 - 45, H - 120, 90, 80)
        for i, (dx, h) in enumerate([(-50, 150), (-15, 200), (20, 170), (50, 130)]):
            pygame.draw.line(screen, (70, 130, 70), (W // 2, H - 120), (W // 2 + dx, H - 120 - h), 8)
            pygame.draw.ellipse(screen, (90, 160, 90), (W // 2 + dx - 22, H - 120 - h - 14, 44, 28))
        pygame.draw.rect(screen, (150, 90, 70), pot, border_radius=10)

        for x, y, t in self.splats:
            r = 10 + int(6 * (1.2 - t))
            pygame.draw.circle(screen, (90, 90, 80), (int(x), int(y)), r)

        for f in self.flies:
            if f.alive:
                f.draw(screen, self.fly_img)
        self.swatter.draw(screen)

        left = sum(1 for f in self.flies if f.alive)
        hud = font(26, bold=True).render(f"Flies left: {left}", True, (40, 70, 60))
        screen.blit(hud, (20, 18))

        if self.won:
            text = font(44, bold=True).render("DONE!", True, (0, 160, 0))
            screen.blit(text, text.get_rect(center=(W // 2, H // 2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("flyswatter")
