import pygame, math

from general.engine import Scene, target_scale, font, load_image

W, H = 1000, 650

# Difficulty: fewer ducks to throw, a smaller patch of water that counts,
# and a shorter aiming guide.
MAX_SHOTS = {1: 12, 2: 10, 3: 8, 4: 6}
WATER_INSET = {1: 0, 2: 12, 3: 24, 4: 34}
PREVIEW_STEPS = {1: 28, 2: 20, 3: 12, 4: 7}

def clamp(v,a,b): return max(a, min(b, v))
def vlen(v): return math.hypot(v[0], v[1])
def vsub(a,b): return (a[0]-b[0], a[1]-b[1])
def vmul(v,k): return (v[0]*k, v[1]*k)
def vnorm(v):
    L=vlen(v)
    return (0,0) if L==0 else (v[0]/L, v[1]/L)

def circle_rect_hit(cx, cy, r, rect):
    px = clamp(cx, rect.left, rect.right)
    py = clamp(cy, rect.top, rect.bottom)
    dx, dy = cx - px, cy - py
    return (dx*dx + dy*dy) <= r*r, (px, py), (dx, dy)

class Duck:
    def __init__(self, pos, r=22):
        self.r = r
        self.reset(pos)

    def reset(self, pos):
        self.pos = [float(pos[0]), float(pos[1])]
        self.vel = [0.0, 0.0]
        self.launched = False
        self.sleep = 0

    @property
    def rect(self):
        return pygame.Rect(int(self.pos[0]-self.r), int(self.pos[1]-self.r), self.r*2, self.r*2)

    def launch(self, vel):
        self.vel[0], self.vel[1] = vel
        self.launched = True
        self.sleep = 0

    def step(self, dt, gravity, solids, bounds):
        # integrate
        self.vel[1] += gravity * dt
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt

        left, top, right, bottom = bounds
        rest, fric = 0.50, 0.94

        # screen bounds
        if self.pos[0] < left + self.r:
            self.pos[0] = left + self.r
            self.vel[0] *= -rest
            self.vel[1] *= fric
        if self.pos[0] > right - self.r:
            self.pos[0] = right - self.r
            self.vel[0] *= -rest
            self.vel[1] *= fric
        if self.pos[1] < top + self.r:
            self.pos[1] = top + self.r
            self.vel[1] *= -rest
            self.vel[0] *= fric
        if self.pos[1] > bottom - self.r:
            self.pos[1] = bottom - self.r
            self.vel[1] *= -rest
            self.vel[0] *= fric

        # tub collisions
        for s in solids:
            hit, closest, dxy = circle_rect_hit(self.pos[0], self.pos[1], self.r, s["rect"])
            if not hit:
                continue

            dx, dy = dxy
            if dx == 0 and s["rect"].left < self.pos[0] < s["rect"].right: dx = 1e-6
            if dy == 0 and s["rect"].top < self.pos[1] < s["rect"].bottom: dy = 1e-6

            rest = s.get("rest", 0.55)
            fric = s.get("fric", 0.94)

            if abs(dx) > abs(dy):
                self.pos[0] = closest[0] - self.r if self.pos[0] < closest[0] else closest[0] + self.r
                self.vel[0] *= -rest
                self.vel[1] *= fric
            else:
                self.pos[1] = closest[1] - self.r if self.pos[1] < closest[1] else closest[1] + self.r
                self.vel[1] *= -rest
                self.vel[0] *= fric

        # settle detection (reset after shot ends)
        if abs(self.vel[0]) < 35 and abs(self.vel[1]) < 35:
            self.sleep += 1
        else:
            self.sleep = 0

    def update(self, dt, gravity, solids, bounds):
        if not self.launched:
            return
        # Substeps = smoother motion + stable collisions
        substeps = 3
        step_dt = dt / substeps
        for _ in range(substeps):
            self.step(step_dt, gravity, solids, bounds)

    def draw(self, surf):
        x, y = int(self.pos[0]), int(self.pos[1])
        pygame.draw.circle(surf, (255,210,70), (x,y), self.r)
        pygame.draw.circle(surf, (255,230,120), (x-self.r//4,y-self.r//4), self.r//2)
        pygame.draw.circle(surf, (245,155,70), (x+self.r-6,y+4), max(6,self.r//4))
        pygame.draw.circle(surf, (70,80,95), (x-self.r//6,y-self.r//6), max(3,self.r//8))


class BathtubGame(Scene):
    size = (W, H)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False
        self.failed = False
        self.fail_timer = 0.0
        self.max_shots = MAX_SHOTS[difficulty]
        self.preview_steps = PREVIEW_STEPS[difficulty]

        tub_img = load_image("bathtub.png")
        if tub_img is None:
            tub_img = pygame.Surface((480, 320), pygame.SRCALPHA)
            pygame.draw.rect(tub_img, (240, 230, 215), (40, 90, 400, 180), border_radius=40)
        self.tub_img = pygame.transform.smoothscale(tub_img, (520, 340))
        tub_rect = self.tub_img.get_rect(center=(W - 280, H//2 + 10))
        self.tub_rect = tub_rect

        # Static hitboxes (tuned for this sprite at 520x340). The tub's ends
        # and front are solid; the top is open so the duck can drop in.
        left_end = pygame.Rect(tub_rect.x + 22, tub_rect.y + 100, 42, 230)    # faucet end
        right_end = pygame.Rect(tub_rect.x + 446, tub_rect.y + 104, 30, 226)
        front = pygame.Rect(tub_rect.x + 30, tub_rect.y + 214, 440, 110)      # side of the tub below the water
        self.solids = [
            {"rect": left_end, "rest": 0.55, "fric": 0.94},
            {"rect": right_end, "rest": 0.55, "fric": 0.94},
            {"rect": front, "rest": 0.30, "fric": 0.90},
        ]

        # WATER SENSOR (touch = instant win). Shrinks on harder rooms.
        inset = WATER_INSET[difficulty]
        self.water = pygame.Rect(tub_rect.x + 80, tub_rect.y + 140, 350, 70).inflate(-2*inset, -inset)

        self.duck_start = (160, H - 140)
        self.duck = Duck(self.duck_start, r=22)
        self.grab_radius = int(self.duck.r * 1.6 * target_scale())

        # Smoother + slower
        self.gravity = 1100.0
        self.sling_max = 220
        self.power = 4.8

        self.dragging = False
        self.drag_start = (0,0)
        self.drag_now = (0,0)

        self.shots = 0
        self.bounds = (0, 0, W, H)
        self.preview_dt = 0.07
        self.done_timer = 0.0

    def restart(self):
        self.shots = 0
        self.failed = False
        self.fail_timer = 0.0
        self.duck.reset(self.duck_start)

    def handle_event(self, e):
        if self.won:
            return
        if self.failed:
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.fail_timer > 0.5:
                self.restart()
            return

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            d = vlen(vsub(e.pos, self.duck.pos))
            if (not self.duck.launched) and d <= self.grab_radius and self.shots < self.max_shots:
                self.dragging = True
                self.drag_start = e.pos
                self.drag_now = e.pos

        if e.type == pygame.MOUSEMOTION and self.dragging:
            self.drag_now = e.pos

        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.dragging:
            self.dragging = False
            self.drag_now = e.pos
            pull = vsub(self.drag_start, self.drag_now)  # pull back to shoot forward
            L = vlen(pull)
            if L > 10:
                if L > self.sling_max:
                    pull = vmul(vnorm(pull), self.sling_max)
                self.duck.launch((pull[0]*self.power, pull[1]*self.power))
                self.shots += 1

    def update(self, dt):
        if self.won:
            self.done_timer += dt
            return
        if self.failed:
            self.fail_timer += dt
            return

        duck = self.duck
        duck.update(dt, self.gravity, self.solids, self.bounds)

        # INSTANT WIN: duck touches water region
        if duck.launched and self.water.collidepoint(int(duck.pos[0]), int(duck.pos[1])):
            self.won = True
            return

        # reset duck after it settles (if not won)
        if duck.launched and duck.sleep > 30:
            duck.reset(self.duck_start)
            if self.shots >= self.max_shots:
                self.failed = True

    def draw(self, screen):
        screen.fill((210, 235, 255))
        # tiled floor
        pygame.draw.rect(screen, (190, 215, 235), (0, H - 90, W, 90))
        for x in range(0, W, 60):
            pygame.draw.line(screen, (175, 200, 222), (x, H - 90), (x, H), 2)
        screen.blit(self.tub_img, self.tub_rect)

        # trajectory preview while dragging
        if self.dragging and not self.won:
            pull = vsub(self.drag_start, self.drag_now)
            L = vlen(pull)
            if L > 4:
                if L > self.sling_max:
                    pull = vmul(vnorm(pull), self.sling_max)
                vx, vy = pull[0]*self.power, pull[1]*self.power
                px, py = self.duck.pos[0], self.duck.pos[1]
                pvx, pvy = vx, vy
                for _ in range(self.preview_steps):
                    pvy += self.gravity * self.preview_dt
                    px += pvx * self.preview_dt
                    py += pvy * self.preview_dt
                    pygame.draw.circle(screen, (120,170,255), (int(px), int(py)), 4)

        self.duck.draw(screen)

        left = self.max_shots - self.shots
        ui = font(26, bold=True).render(f"Ducks left: {left}", True, (40,55,80))
        screen.blit(ui, (20, 18))

        if self.won:
            msg = font(70, bold=True).render("SPLASH! DONE!", True, (20, 150, 90))
            screen.blit(msg, msg.get_rect(center=(W // 2, 90)))
        elif self.failed:
            shade = pygame.Surface((W, H), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 120))
            screen.blit(shade, (0, 0))
            msg = font(48, bold=True).render("Out of ducks!", True, (255, 255, 255))
            screen.blit(msg, msg.get_rect(center=(W // 2, H // 2 - 30)))
            sub = font(30).render("Tap to try again", True, (235, 235, 235))
            screen.blit(sub, sub.get_rect(center=(W // 2, H // 2 + 25)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("bathtub")
