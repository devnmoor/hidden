"""
A room of the house. The room is drawn from its part of assets/map.png.
Tapping objects either opens the mini-game hidden there or shows a hint.
"""
import math

import pygame

from general import engine
from general.engine import (Scene, Button, target_scale, draw_text, draw_wrapped, draw_panel, dim,
                            BG_COLOR, PANEL_COLOR, TEXT_COLOR, ACCENT_COLOR, MUTED_TEXT, GOOD_COLOR)
from general.levels import ROOMS, DIFFICULTY_NAMES
from general.minigame import MiniGameHost

TOP_BAR = 76
BOTTOM_BAR = 92
# Extra slop around objects. Later rooms want more accurate taps.
HOTSPOT_PAD = {1: 12, 2: 7, 3: 3, 4: 0}

_map_cache = None


def map_image():
    """The house map on the game's background color (cached)."""
    global _map_cache
    if _map_cache is None:
        img = engine.load_image("map.png")
        if img is None:
            img = pygame.Surface((485, 394), pygame.SRCALPHA)
        _map_cache = pygame.Surface(img.get_size()).convert()
        _map_cache.fill(BG_COLOR)
        _map_cache.blit(img, (0, 0))
    return _map_cache


class RoomScene(Scene):
    size = (1024, 768)

    def __init__(self, index, progress):
        super().__init__()
        self.index = index
        self.room = ROOMS[index]
        self.progress = progress
        self.difficulty = self.room["difficulty"]

        crop = pygame.Rect(self.room["crop"])
        area = pygame.Rect(0, TOP_BAR, self.size[0], self.size[1] - TOP_BAR - BOTTOM_BAR)
        f = min((area.w - 20) / crop.w, (area.h - 12) / crop.h)
        if f >= 4:
            f = math.floor(f)
        self.f = f
        self.bg = engine.scale_pixel_art(map_image().subsurface(crop).copy(), f)
        self.bg_rect = self.bg.get_rect(center=area.center)

        pad = int(HOTSPOT_PAD[self.difficulty] * target_scale())
        self.hotspots = []
        for hs in self.room["hotspots"]:
            x, y, w, h = hs["rect"]
            rect = pygame.Rect(self.bg_rect.x + round((x - crop.x) * f), self.bg_rect.y + round((y - crop.y) * f),
                               round(w * f), round(h * f)).inflate(pad * 2, pad * 2)
            self.hotspots.append(dict(hs, screen=rect))

        self.map_btn = Button("Map", (16, 14, 110, 48), size=24)
        self.hint_btn = Button("Hint", (self.size[0] - 126, 14, 110, 48), size=24)
        # sits at the bottom of the "Room cleared" card (card is 640x360 centered at y=420)
        self.continue_btn = Button("Continue", (self.size[0] // 2 - 130, 504, 260, 66), size=28, accent=True)

        self.message = self.room["intro"]
        self.ripples = []          # [x, y, age]
        self.hint_target = None
        self.hint_timer = 0.0
        self.hint_cursor = 0
        self.t = 0.0
        self.was_complete = progress.room_complete(index)
        self.show_cleared = False
        self._down_pos = None

    # state ------------------------------------------------------------------
    def enter(self):
        complete = self.progress.room_complete(self.index)
        if complete and not self.was_complete:
            self.show_cleared = True
        self.was_complete = complete

    def _on_win(self, key):
        self.progress.mark_solved(key)
        hs = next(h for h in self.hotspots if h.get("game") == key)
        self.message = hs.get("solved", "You found a puzzle piece!")
        self.hint_target = None

    # input ------------------------------------------------------------------
    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.pop()
            return
        if self.show_cleared:
            if self.continue_btn.handle(e):
                self.app.pop()
            return
        if self.map_btn.handle(e):
            self.app.pop()
            return
        if self.hint_btn.handle(e):
            self.give_hint()
            return

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self._down_pos = e.pos
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self._down_pos is not None:
            down, self._down_pos = self._down_pos, None
            if math.hypot(e.pos[0] - down[0], e.pos[1] - down[1]) > 40 * target_scale():
                return   # a drag, not a tap
            if e.pos[1] < TOP_BAR or e.pos[1] > self.size[1] - BOTTOM_BAR:
                return
            self.tap(e.pos)

    def tap(self, pos):
        self.ripples.append([pos[0], pos[1], 0.0])
        for hs in self.hotspots:
            if hs["screen"].collidepoint(pos):
                key = hs.get("game")
                if key and not self.progress.is_solved(key):
                    self.app.push(MiniGameHost(key, self.difficulty, progress=self.progress, on_win=self._on_win))
                elif key:
                    self.message = hs.get("solved", "You already found the piece hidden here.")
                else:
                    self.message = hs["text"]
                return
        self.message = "Nothing unusual there. Keep looking."

    def give_hint(self):
        unsolved = [h for h in self.hotspots if h.get("game") and not self.progress.is_solved(h["game"])]
        if not unsolved:
            self.message = "You've found everything in this room."
            return
        hs = unsolved[self.hint_cursor % len(unsolved)]
        self.hint_cursor += 1
        self.hint_target = hs
        self.hint_timer = 3.0
        self.message = f"Something about the {hs['name'].lower()} seems off..."

    # update / draw ------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        if not self.show_cleared:
            self.progress.play_time += dt
        for r in self.ripples:
            r[2] += dt
        self.ripples = [r for r in self.ripples if r[2] < 0.5]
        if self.hint_target:
            self.hint_timer -= dt
            if self.hint_timer <= 0:
                self.hint_target = None

    def draw(self, surf):
        surf.fill(BG_COLOR)
        pygame.draw.rect(surf, ACCENT_COLOR, self.bg_rect.inflate(8, 8), border_radius=4)
        surf.blit(self.bg, self.bg_rect)

        # found pieces get a small brass check badge
        for hs in self.hotspots:
            key = hs.get("game")
            if key and self.progress.is_solved(key):
                r = hs["screen"]
                c = (r.right - 6, r.top + 6)
                pygame.draw.circle(surf, (30, 24, 20), c, 15)
                pygame.draw.circle(surf, GOOD_COLOR, c, 13)
                pygame.draw.lines(surf, (30, 24, 20), False,
                                  [(c[0] - 6, c[1]), (c[0] - 2, c[1] + 5), (c[0] + 7, c[1] - 6)], 4)

        if self.hint_target:
            pulse = 0.5 + 0.5 * math.sin(self.t * 8)
            r = self.hint_target["screen"].inflate(10, 10)
            glow = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 230, 140, int(60 + 80 * pulse)), glow.get_rect(), border_radius=10)
            pygame.draw.rect(glow, (255, 230, 140, 255), glow.get_rect(), 3, border_radius=10)
            surf.blit(glow, r)

        for x, y, age in self.ripples:
            radius = int(10 + 50 * age)
            alpha = int(255 * (1 - age / 0.5))
            ring = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(ring, (255, 240, 200, alpha), (radius + 2, radius + 2), radius, 3)
            surf.blit(ring, (x - radius - 2, y - radius - 2))

        # top bar
        pygame.draw.rect(surf, PANEL_COLOR, (0, 0, self.size[0], TOP_BAR))
        pygame.draw.line(surf, ACCENT_COLOR, (0, TOP_BAR - 1), (self.size[0], TOP_BAR - 1), 2)
        self.map_btn.draw(surf)
        self.hint_btn.draw(surf)
        draw_text(surf, f"Room {self.index + 1}: {self.room['name']}", 32, ACCENT_COLOR,
                  center=(self.size[0] // 2, 28), bold=True, name="Georgia")
        found, total = self.progress.room_pieces(self.index)
        draw_text(surf, f"Level {self.difficulty} ({DIFFICULTY_NAMES[self.difficulty]})   |   Pieces {found}/{total}",
                  20, MUTED_TEXT, center=(self.size[0] // 2, 59))

        # message bar
        bar = pygame.Rect(0, self.size[1] - BOTTOM_BAR, self.size[0], BOTTOM_BAR)
        pygame.draw.rect(surf, PANEL_COLOR, bar)
        pygame.draw.line(surf, ACCENT_COLOR, bar.topleft, bar.topright, 2)
        draw_wrapped(surf, self.message, 24, TEXT_COLOR, bar.inflate(-60, -16))

        if self.show_cleared:
            dim(surf, 150)
            card = pygame.Rect(0, 0, 640, 360)
            card.center = (self.size[0] // 2, 420)
            draw_panel(surf, card)
            draw_text(surf, "Room cleared!", 50, GOOD_COLOR, center=(card.centerx, card.top + 70),
                      bold=True, name="Georgia")
            draw_wrapped(surf, self.room["cleared"], 26, TEXT_COLOR,
                         pygame.Rect(card.left + 50, card.top + 115, card.w - 100, 110))
            self.continue_btn.draw(surf)
