import pygame, random, math

from general.engine import Scene, target_scale, font

WIDTH, HEIGHT = 900, 500

WHITE=(255,255,255)
PATH=(170,190,230)
PATH_OK=(120,210,160)
IRON=(230,230,240)
ACCENT=(120,150,255)

# Difficulty: more bends and a narrower path
PATH_POINTS = {1: 6, 2: 9, 3: 13, 4: 16}
PATH_WIDTH = {1: 44, 2: 32, 3: 24, 4: 18}

# How far ahead of your progress the iron may jump and still count. Keeps
# players from skipping straight to the end of the path.
MAX_JUMP = 0.06

def clamp(v,a,b): return max(a,min(b,v))
def dist(a,b): return math.hypot(a[0]-b[0], a[1]-b[1])

class Iron:
    def __init__(self, pos):
        self.pos=list(pos)
        self.rest=0.8      # sitting on the cloth
        self.lifted=0.9    # slightly bigger while held, like it's picked up
        self.scale=self.rest
        self.drag=False
        self.base=(96,56)
        self.grab_pad=int(14*target_scale())

    @property
    def rect(self):
        w,h=int(self.base[0]*self.scale), int(self.base[1]*self.scale)
        return pygame.Rect(self.pos[0]-w//2, self.pos[1]-h//2, w, h)

    def handle(self,e):
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and self.rect.inflate(self.grab_pad*2, self.grab_pad*2).collidepoint(e.pos):
            self.scale=self.lifted
            self.drag=True
            self.offset=(self.pos[0]-e.pos[0], self.pos[1]-e.pos[1])
        if e.type==pygame.MOUSEBUTTONUP and e.button==1:
            self.drag=False
            self.scale=self.rest
        if e.type==pygame.MOUSEMOTION and self.drag:
            self.pos=[clamp(e.pos[0]+self.offset[0],0,WIDTH), clamp(e.pos[1]+self.offset[1],0,HEIGHT)]

    def draw(self,s):
        r=self.rect
        pygame.draw.rect(s, IRON, r, border_radius=14)
        pygame.draw.rect(s, ACCENT, r.inflate(-r.w*0.35, -r.h*0.6), border_radius=10)

def build_path(cloth, difficulty):
    npts = PATH_POINTS[difficulty]
    width = PATH_WIDTH[difficulty]
    x0, x1 = cloth.x+60, cloth.right-60

    pts=[]
    for i in range(npts):
        t=i/(npts-1)
        x=int(x0+t*(x1-x0))
        y=int(cloth.centery + random.randint(-int(cloth.h*0.30), int(cloth.h*0.30)))
        pts.append((x,y))
    pts[0]=(x0, cloth.centery)
    pts[-1]=(x1, cloth.centery)
    return pts, width

def point_seg_dist(p,a,b):
    px,py=p; ax,ay=a; bx,by=b
    abx,aby=bx-ax,by-ay
    apx,apy=px-ax,py-ay
    ab2=abx*abx+aby*aby
    if ab2==0: return dist(p,a),0.0
    t=(apx*abx+apy*aby)/ab2
    t=max(0.0,min(1.0,t))
    cx,cy=ax+t*abx, ay+t*aby
    return dist(p,(cx,cy)), t

def nearest_progress(p, pts):
    total=0.0
    lens=[]
    for i in range(len(pts)-1):
        L=dist(pts[i],pts[i+1])
        lens.append(L); total+=L
    if total<=0: return 0.0, 1e9

    best_d=1e9
    best_prog=0.0
    walked=0.0
    for i in range(len(pts)-1):
        d,t=point_seg_dist(p, pts[i], pts[i+1])
        if d<best_d:
            best_d=d
            best_prog=(walked + t*lens[i]) / total
        walked += lens[i]
    return best_prog, best_d

class IronGame(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, difficulty=2):
        super().__init__()
        self.difficulty=difficulty
        self.won=False
        self.cloth=pygame.Rect(160,90,600,320)
        self.pts, self.path_w = build_path(self.cloth, difficulty)
        self.tolerance = self.path_w * 0.45 * (1 + 0.5*(target_scale()-1))

        self.iron=Iron((80, HEIGHT//2))
        self.pressed=pygame.Surface(self.cloth.size, pygame.SRCALPHA)

        self.progress=0.0
        self.goal=0.985
        self.on_path=False
        self.done_timer=0.0

    def handle_event(self, e):
        if not self.won:
            self.iron.handle(e)

    def update(self, dt):
        if self.won:
            self.done_timer += dt
            return

        iron=self.iron
        if iron.drag and self.cloth.collidepoint(iron.rect.center):
            x=iron.rect.centerx-self.cloth.x
            y=iron.rect.centery-self.cloth.y
            pygame.draw.circle(self.pressed,(255,255,255,35),(x,y),int(18*iron.scale))

        prog, d = nearest_progress(iron.rect.center, self.pts)
        self.on_path = iron.drag and d <= self.tolerance
        if self.on_path and prog <= self.progress + MAX_JUMP:
            self.progress = max(self.progress, prog)

        if self.progress >= self.goal:
            self.progress = 1.0
            self.won = True

    def draw(self, screen):
        cloth=self.cloth
        screen.fill((200,220,255))
        pygame.draw.rect(screen, WHITE, cloth, border_radius=18)
        screen.blit(self.pressed, cloth.topleft)

        pygame.draw.lines(screen, PATH_OK if self.on_path else PATH, False, self.pts, self.path_w)

        # Ironed part of the path
        total = sum(dist(self.pts[i], self.pts[i+1]) for i in range(len(self.pts)-1))
        walked = 0.0
        target = self.progress * total
        done_pts = [self.pts[0]]
        for i in range(len(self.pts)-1):
            L = dist(self.pts[i], self.pts[i+1])
            if walked + L >= target:
                t = (target - walked) / L if L else 0
                a, b = self.pts[i], self.pts[i+1]
                done_pts.append((a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t))
                break
            done_pts.append(self.pts[i+1])
            walked += L
        if len(done_pts) > 1:
            pygame.draw.lines(screen, (90, 190, 140), False, done_pts, max(6, self.path_w // 3))

        # Start and finish markers
        start, end = self.pts[0], self.pts[-1]
        pygame.draw.circle(screen, (90, 190, 140), start, self.path_w // 2 + 6, 4)
        pygame.draw.rect(screen, (230, 120, 90), (end[0]-4, end[1]-self.path_w//2-18, 4, self.path_w//2+18))
        pygame.draw.polygon(screen, (230, 120, 90), [(end[0], end[1]-self.path_w//2-18),
                                                     (end[0]+20, end[1]-self.path_w//2-11),
                                                     (end[0], end[1]-self.path_w//2-4)])

        bar=pygame.Rect(cloth.x, cloth.bottom+16, cloth.w, 10)
        pygame.draw.rect(screen, (210,220,240), bar, border_radius=8)
        pygame.draw.rect(screen, (120,210,160),
                         (bar.x, bar.y, int(bar.w*self.progress), bar.h),
                         border_radius=8)

        self.iron.draw(screen)

        if self.won:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            screen.blit(overlay, (0, 0))
            txt = font(90, bold=True).render("DONE!", True, (0, 200, 110))
            screen.blit(txt, txt.get_rect(center=(WIDTH//2, HEIGHT//2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("iron")
