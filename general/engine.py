"""
Shared engine for HIDDEN.

Every screen in the game (menus, rooms, mini-games) is a Scene with its own
virtual size. The App owns the single window, scales the active scene to fit
it (letterboxed), and translates mouse / touch positions back into the
scene's own coordinates. Games read the pointer from `pointer` instead of
pygame.mouse so they work at any window size.
"""
import os
import sys
import math

import pygame

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")

FPS = 60
DEFAULT_SIZE = (1024, 768)

# --- COLOR PALETTE (from the start menu / clock sprite) ---
BG_COLOR = (28, 24, 22)        # Dark wood
PANEL_COLOR = (38, 33, 30)
ACCENT_COLOR = (180, 140, 100) # Aged brass
TEXT_COLOR = (240, 230, 210)   # Parchment
MUTED_TEXT = (170, 158, 140)
BUTTON_COLOR = (45, 40, 35)
HOVER_COLOR = (65, 55, 50)
GOOD_COLOR = (120, 210, 140)
BAD_COLOR = (230, 110, 100)


def asset(*parts):
    """Absolute path to a file in the assets folder."""
    return os.path.join(ASSETS_DIR, *parts)


def load_image(*parts, alpha=True):
    """Load an image from assets, or return None if it is missing."""
    path = asset(*parts)
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path)
        return img.convert_alpha() if alpha else img.convert()
    except pygame.error:
        return None


# --- SETTINGS ---------------------------------------------------------------

class Settings:
    def __init__(self):
        self.large_targets = False   # bigger touch targets for fingers on iPad
        self.fullscreen = False

    def to_dict(self):
        return {"large_targets": self.large_targets, "fullscreen": self.fullscreen}

    def load(self, data):
        self.large_targets = bool(data.get("large_targets", False))
        self.fullscreen = bool(data.get("fullscreen", False))


settings = Settings()


def target_scale():
    """Multiplier for grab / hit radii. Bigger when large touch targets are on."""
    return 1.6 if settings.large_targets else 1.0


# --- POINTER ----------------------------------------------------------------

class Pointer:
    """Mouse / touch state in the active scene's coordinates."""

    def __init__(self):
        self.pos = (0, 0)
        self.down = False

    def get_pos(self):
        return self.pos


pointer = Pointer()


# --- FONTS ------------------------------------------------------------------

_font_cache = {}


def font(size, bold=False, name="Arial"):
    key = (name, int(size), bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont(name, int(size), bold=bold)
    return _font_cache[key]


def draw_text(surf, text, size, color, center=None, topleft=None, bold=False,
              name="Arial", midleft=None, midright=None):
    img = font(size, bold, name).render(text, True, color)
    rect = img.get_rect()
    if center is not None:
        rect.center = center
    elif topleft is not None:
        rect.topleft = topleft
    elif midleft is not None:
        rect.midleft = midleft
    elif midright is not None:
        rect.midright = midright
    surf.blit(img, rect)
    return rect


def wrap_text(text, size, max_width, bold=False, name="Arial"):
    """Split text into lines that fit max_width. Keeps explicit newlines."""
    f = font(size, bold, name)
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if f.size(trial)[0] <= max_width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        lines.append(line)
    return lines


def draw_wrapped(surf, text, size, color, rect, bold=False, line_gap=6,
                 align="center", name="Arial"):
    """Draw wrapped text vertically centered inside rect. Returns used height."""
    rect = pygame.Rect(rect)
    lines = wrap_text(text, size, rect.w, bold, name)
    f = font(size, bold, name)
    lh = f.get_linesize() + line_gap
    total = lh * len(lines) - line_gap
    y = rect.centery - total // 2
    for line in lines:
        img = f.render(line, True, color)
        r = img.get_rect(top=y)
        if align == "center":
            r.centerx = rect.centerx
        else:
            r.left = rect.left
        surf.blit(img, r)
        y += lh
    return total


# --- UI WIDGETS -------------------------------------------------------------

class Button:
    """Rounded wood-and-brass button. Activates on release inside the button."""

    def __init__(self, text, rect, size=28, enabled=True, accent=False):
        self.text = text
        self.rect = pygame.Rect(rect)
        self.size = size
        self.enabled = enabled
        self.accent = accent
        self._pressed = False

    def handle(self, e):
        """Return True when the button was clicked / tapped."""
        if not self.enabled:
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.rect.collidepoint(e.pos):
                self._pressed = True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            hit = self._pressed and self.rect.collidepoint(e.pos)
            self._pressed = False
            return hit
        return False

    def draw(self, surf):
        hover = self.rect.collidepoint(pointer.pos) and self.enabled
        border = ACCENT_COLOR if self.enabled else (90, 80, 70)
        if self.accent:
            fill = (120, 92, 60) if not hover else (140, 108, 72)
        else:
            fill = HOVER_COLOR if (hover or self._pressed) else BUTTON_COLOR
        radius = max(6, min(12, self.rect.h // 5))
        pygame.draw.rect(surf, border, self.rect, border_radius=radius)
        pygame.draw.rect(surf, fill, self.rect.inflate(-4, -4), border_radius=radius - 2)
        color = TEXT_COLOR if self.enabled else (120, 110, 100)
        draw_text(surf, self.text, self.size, color, center=self.rect.center, bold=True)


def draw_panel(surf, rect, alpha=235, radius=16):
    rect = pygame.Rect(rect)
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, (*PANEL_COLOR, alpha), panel.get_rect(), border_radius=radius)
    pygame.draw.rect(panel, (*ACCENT_COLOR, 255), panel.get_rect(), 3, border_radius=radius)
    surf.blit(panel, rect)


def dim(surf, alpha=160):
    shade = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    surf.blit(shade, (0, 0))


def scale_pixel_art(img, factor):
    """Scale crisp pixel art. Integer factors use nearest neighbour; other
    factors go up to the next integer first and then smooth down."""
    w, h = img.get_size()
    target = (max(1, round(w * factor)), max(1, round(h * factor)))
    k = math.ceil(factor - 1e-6)
    if abs(factor - round(factor)) < 1e-6:
        return pygame.transform.scale(img, target)
    big = pygame.transform.scale(img, (w * k, h * k))
    return pygame.transform.smoothscale(big, target)


# --- SCENES -----------------------------------------------------------------

class Scene:
    """Base class for every screen. Override the hooks you need."""

    size = DEFAULT_SIZE
    letterbox_color = (12, 10, 9)

    def __init__(self):
        self.app = None

    def enter(self):
        """Called whenever this scene becomes the top of the stack."""

    def handle_event(self, e):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        surf.fill(BG_COLOR)


class App:
    def __init__(self, first_scene=None, caption="HIDDEN - Escape Room"):
        pygame.init()
        pygame.display.set_caption(caption)
        self.windowed_size = self._pick_window_size()
        self.apply_display_mode()
        self.clock = pygame.time.Clock()
        self.stack = []
        self.running = True
        self._canvases = {}
        self.on_quit = None
        if first_scene is not None:
            self.push(first_scene)

    # window ---------------------------------------------------------------
    @staticmethod
    def _pick_window_size():
        try:
            info = pygame.display.Info()
            screen_h = info.current_h if info.current_h > 0 else 900
        except pygame.error:
            screen_h = 900
        h = max(480, min(900, int(screen_h * 0.85)))
        return (h * 4 // 3, h)

    def apply_display_mode(self):
        if settings.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)

    @property
    def window(self):
        # Always ask pygame: the surface changes when the window is resized.
        return pygame.display.get_surface()

    def toggle_fullscreen(self):
        settings.fullscreen = not settings.fullscreen
        self.apply_display_mode()

    # scene stack -------------------------------------------------------------
    @property
    def top(self):
        return self.stack[-1] if self.stack else None

    def push(self, scene):
        scene.app = self
        self.stack.append(scene)
        scene.enter()

    def pop(self):
        if self.stack:
            self.stack.pop()
        if self.stack:
            self.stack[-1].enter()
        else:
            self.quit()

    def replace(self, scene):
        if self.stack:
            self.stack.pop()
        self.push(scene)

    def reset_to(self, *scenes):
        self.stack = []
        for scene in scenes:
            scene.app = self
            self.stack.append(scene)
        if self.stack:
            self.stack[-1].enter()

    def quit(self):
        self.running = False

    # coordinates -------------------------------------------------------------
    def _layout(self, size):
        ww, wh = self.window.get_size()
        vw, vh = size
        s = min(ww / vw, wh / vh)
        dw, dh = int(vw * s), int(vh * s)
        return s, ((ww - dw) // 2, (wh - dh) // 2), (dw, dh)

    def to_scene(self, pos, size):
        s, (ox, oy), _ = self._layout(size)
        x = (pos[0] - ox) / s
        y = (pos[1] - oy) / s
        return (int(max(0, min(size[0] - 1, x))), int(max(0, min(size[1] - 1, y))))

    def _canvas(self, size):
        if size not in self._canvases:
            self._canvases[size] = pygame.Surface(size).convert()
        return self._canvases[size]

    # main loop --------------------------------------------------------------
    def step(self, dt, events):
        """Process one frame. Split out so tests can drive the game headless."""
        for e in events:
            scene = self.top
            if scene is None:
                return
            if e.type == pygame.QUIT:
                self.quit()
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                self.toggle_fullscreen()
                continue
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                vpos = self.to_scene(e.pos, scene.size)
                data = dict(e.dict)
                data["pos"] = vpos
                if "rel" in data:
                    s = self._layout(scene.size)[0]
                    data["rel"] = (int(data["rel"][0] / s), int(data["rel"][1] / s))
                pointer.pos = vpos
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    pointer.down = True
                elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    pointer.down = False
                e = pygame.event.Event(e.type, data)
            scene.handle_event(e)

        scene = self.top
        if scene is None:
            return
        scene.update(dt)

    def render(self):
        scene = self.top
        if scene is None:
            return
        canvas = self._canvas(scene.size)
        scene.draw(canvas)
        self.window.fill(scene.letterbox_color)
        s, offset, dsize = self._layout(scene.size)
        if dsize == scene.size:
            self.window.blit(canvas, offset)
        else:
            self.window.blit(pygame.transform.smoothscale(canvas, dsize), offset)
        pygame.display.flip()

    def run(self):
        while self.running and self.stack:
            dt = min(self.clock.tick(FPS) / 1000.0, 1 / 20)
            scene = self.top
            if scene is not None:
                pointer.pos = self.to_scene(pygame.mouse.get_pos(), scene.size)
                pointer.down = pygame.mouse.get_pressed()[0]
            self.step(dt, pygame.event.get())
            if self.running:
                self.render()
        if self.on_quit:
            self.on_quit()
        pygame.quit()
