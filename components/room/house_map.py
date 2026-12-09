"""
The house map: the hub between rooms. Shows which rooms are locked, which
one is next, and opens the final puzzle once every piece is found.
"""
import math

import pygame

from general import engine
from general.engine import (Scene, Button, draw_text, draw_wrapped,
                            BG_COLOR, PANEL_COLOR, TEXT_COLOR, ACCENT_COLOR, MUTED_TEXT, GOOD_COLOR)
from general.levels import ROOMS, TOTAL_PIECES, format_time
from components.room.room import RoomScene, map_image

TOP_BAR = 76
BOTTOM_BAR = 110


def draw_lock(surf, center, size=22):
    x, y = center
    body = pygame.Rect(0, 0, size * 2, int(size * 1.6))
    body.midtop = (x, y - size // 3)
    shackle = pygame.Rect(0, 0, int(size * 1.3), int(size * 1.6))
    shackle.midbottom = (x, body.top + size // 3)
    pygame.draw.arc(surf, (210, 200, 185), shackle, 0, math.pi, max(4, size // 4))
    pygame.draw.rect(surf, (210, 200, 185), body, border_radius=5)
    pygame.draw.circle(surf, (60, 50, 45), (x, body.centery - 2), max(3, size // 5))
    pygame.draw.rect(surf, (60, 50, 45), (x - 2, body.centery, 4, size // 2))


class HouseMapScene(Scene):
    size = (1024, 768)

    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        img = map_image()
        area = pygame.Rect(0, TOP_BAR, self.size[0], self.size[1] - TOP_BAR - BOTTOM_BAR)
        f = min((area.w - 40) / img.get_width(), (area.h - 20) / img.get_height())
        self.f = f
        self.map = engine.scale_pixel_art(img, f)
        self.map_rect = self.map.get_rect(center=area.center)
        self.regions = []
        for room in ROOMS:
            x, y, w, h = room["crop"]
            self.regions.append(pygame.Rect(self.map_rect.x + round(x * f), self.map_rect.y + round(y * f),
                                            round(w * f), round(h * f)))
        self.menu_btn = Button("Menu", (16, 14, 110, 48), size=24)
        self.final_btn = Button("ASSEMBLE THE FINAL PUZZLE", (self.size[0] // 2 - 230, self.size[1] - 74, 460, 60),
                                size=26, accent=True)
        self.message = ""
        self.message_timer = 0.0
        self.t = 0.0
        self._down = None

    def enter(self):
        self.final_btn.enabled = self.progress.all_pieces

    def status_text(self):
        p = self.progress
        if p.escaped:
            return f"You escaped in {format_time(p.best_time)}! Replay any room, or start a new game from the menu."
        if p.all_pieces:
            return "Every piece is found. Rebuild the map to escape!"
        cur = p.current_room()
        return f"Tap the {ROOMS[cur]['name'].lower()} to search it."

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.pop()
            return
        if self.menu_btn.handle(e):
            self.app.pop()
            return
        if self.progress.all_pieces and self.final_btn.handle(e):
            from components.puzzle.final_puzzle import FinalPuzzle
            self.app.push(FinalPuzzle(self.progress))
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self._down = e.pos
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self._down is not None:
            self._down = None
            for i, region in enumerate(self.regions):
                if region.collidepoint(e.pos):
                    if self.progress.room_unlocked(i):
                        self.app.push(RoomScene(i, self.progress))
                    else:
                        self.message = f"Locked. Finish the {ROOMS[i - 1]['name'].lower()} first."
                        self.message_timer = 2.5
                    return

    def update(self, dt):
        self.t += dt
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = ""

    def draw(self, surf):
        surf.fill(BG_COLOR)
        surf.blit(self.map, self.map_rect)
        p = self.progress
        current = p.current_room()

        for i, region in enumerate(self.regions):
            room = ROOMS[i]
            if not p.room_unlocked(i):
                shade = pygame.Surface(region.size, pygame.SRCALPHA)
                shade.fill((10, 8, 6, 185))
                surf.blit(shade, region)
                draw_lock(surf, (region.centerx, region.centery - 10))
                draw_text(surf, room["name"], 22, MUTED_TEXT, center=(region.centerx, region.centery + 42), bold=True)
                continue

            done = p.room_complete(i)
            if done:
                tint = pygame.Surface(region.size, pygame.SRCALPHA)
                tint.fill((120, 210, 140, 40))
                surf.blit(tint, region)
                pygame.draw.rect(surf, GOOD_COLOR, region, 3, border_radius=4)
            elif i == current:
                pulse = 0.5 + 0.5 * math.sin(self.t * 4)
                color = (int(200 + 55 * pulse), int(160 + 60 * pulse), int(90 + 50 * pulse))
                pygame.draw.rect(surf, color, region.inflate(6, 6), 4, border_radius=6)

            found, total = p.room_pieces(i)
            label = f"{i + 1}. {room['name']}  {found}/{total}"
            img = engine.font(20, True).render(label, True, TEXT_COLOR)
            pill = img.get_rect(midtop=(region.centerx, region.top + 8)).inflate(18, 8)
            pygame.draw.rect(surf, (30, 24, 20), pill, border_radius=12)
            pygame.draw.rect(surf, GOOD_COLOR if done else ACCENT_COLOR, pill, 2, border_radius=12)
            surf.blit(img, img.get_rect(center=pill.center))

        # top bar
        pygame.draw.rect(surf, PANEL_COLOR, (0, 0, self.size[0], TOP_BAR))
        pygame.draw.line(surf, ACCENT_COLOR, (0, TOP_BAR - 1), (self.size[0], TOP_BAR - 1), 2)
        self.menu_btn.draw(surf)
        draw_text(surf, "The House", 34, ACCENT_COLOR, center=(self.size[0] // 2, 38), bold=True, name="Georgia")
        draw_text(surf, f"Pieces {p.pieces}/{TOTAL_PIECES}", 24, TEXT_COLOR,
                  midright=(self.size[0] - 24, 38), bold=True)

        # bottom bar
        bar = pygame.Rect(0, self.size[1] - BOTTOM_BAR, self.size[0], BOTTOM_BAR)
        pygame.draw.rect(surf, PANEL_COLOR, bar)
        pygame.draw.line(surf, ACCENT_COLOR, bar.topleft, bar.topright, 2)
        if p.all_pieces:
            draw_text(surf, self.message or self.status_text(), 20, MUTED_TEXT, center=(bar.centerx, bar.top + 18))
            self.final_btn.draw(surf)
        else:
            draw_wrapped(surf, self.message or self.status_text(), 26, TEXT_COLOR, bar.inflate(-60, -20))
