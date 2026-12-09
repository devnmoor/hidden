"""
The final puzzle: every mini-game awards one piece of the house map. With all
nine pieces found, drag them into place to rebuild the map and escape.
"""
import math
import random

import pygame

from general import engine
from general.levels import format_time
from general.engine import (Scene, Button, pointer, target_scale, draw_text, draw_panel, dim,
                            BG_COLOR, TEXT_COLOR, ACCENT_COLOR, MUTED_TEXT, GOOD_COLOR, BAD_COLOR)

COLS, ROWS = 3, 3
PIECE_BG = (52, 38, 28)

_base = None
_cache = {}


def base_image():
    """The house map on a solid background, so every piece is opaque."""
    global _base
    if _base is None:
        img = engine.load_image("map.png")
        if img is None:
            img = pygame.Surface((485, 394), pygame.SRCALPHA)
            img.fill((120, 90, 60))
        _base = pygame.Surface(img.get_size()).convert()
        _base.fill(PIECE_BG)
        _base.blit(img, (0, 0))
    return _base


def piece_rect(index):
    """Rectangle of piece `index` inside the original map image."""
    w, h = base_image().get_size()
    col, row = index % COLS, index // COLS
    x0, x1 = round(col * w / COLS), round((col + 1) * w / COLS)
    y0, y1 = round(row * h / ROWS), round((row + 1) * h / ROWS)
    return pygame.Rect(x0, y0, x1 - x0, y1 - y0)


def piece_image(index, scale):
    key = (index, round(scale, 3))
    if key not in _cache:
        tile = base_image().subsurface(piece_rect(index)).copy()
        _cache[key] = engine.scale_pixel_art(tile, scale)
    return _cache[key]


class FinalPuzzle(Scene):
    size = (1024, 768)
    BOARD_SCALE = 600 / 485
    TRAY_SCALE = 0.5

    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        f = self.BOARD_SCALE
        bw, bh = base_image().get_size()
        self.board = pygame.Rect(392, 150, round(bw * f), round(bh * f))
        self.cells = []
        for i in range(COLS * ROWS):
            r = piece_rect(i)
            self.cells.append(pygame.Rect(self.board.x + round(r.x * f), self.board.y + round(r.y * f),
                                          round(r.w * f), round(r.h * f)))
        order = list(range(COLS * ROWS))
        random.shuffle(order)
        self.tray = {}
        for slot, idx in enumerate(order):
            cx = 85 + (slot % 3) * 112
            cy = 220 + (slot // 3) * 94
            self.tray[idx] = (cx, cy)
        self.placed = set()
        self.held = None
        self.tolerance = 32 * target_scale()
        self.message = "Drag each piece onto the map where it belongs."
        self.message_color = TEXT_COLOR
        self.done_timer = None
        self.back_btn = Button("Map", (18, 14, 120, 46), size=24)
        self.reference = engine.scale_pixel_art(base_image(), 0.62)

    def tray_rect(self, idx):
        img = piece_image(idx, self.BOARD_SCALE * self.TRAY_SCALE)
        return img.get_rect(center=self.tray[idx])

    def handle_event(self, e):
        if self.back_btn.handle(e):
            self.app.pop()
            return
        if self.done_timer is not None:
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            pad = int(8 * target_scale())
            for idx in self.tray:
                if idx in self.placed:
                    continue
                if self.tray_rect(idx).inflate(pad * 2, pad * 2).collidepoint(e.pos):
                    self.held = idx
                    break
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.held is not None:
            idx = self.held
            self.held = None
            cell = self.cells[idx]
            d = math.hypot(e.pos[0] - cell.centerx, e.pos[1] - cell.centery)
            if d <= self.tolerance:
                self.placed.add(idx)
                left = COLS * ROWS - len(self.placed)
                self.message = "It fits!" if left else "The map is whole again!"
                self.message_color = GOOD_COLOR
                if not left:
                    self.done_timer = 0.0
                    self.progress.mark_escaped()
            elif self.board.collidepoint(e.pos):
                self.message = ("Right spot - line it up more carefully." if cell.collidepoint(e.pos)
                                else "That piece belongs somewhere else.")
                self.message_color = BAD_COLOR

    def update(self, dt):
        if self.done_timer is None:
            self.progress.play_time += dt
        else:
            self.done_timer += dt
            if self.done_timer > 1.5:
                self.app.replace(EscapeScene(self.progress))

    def draw(self, surf):
        surf.fill(BG_COLOR)
        draw_text(surf, "Final Puzzle", 40, ACCENT_COLOR, center=(512, 40), bold=True, name="Georgia")
        self.back_btn.draw(surf)
        draw_text(surf, self.message, 24, self.message_color, center=(self.board.centerx, 118))

        # board
        pygame.draw.rect(surf, ACCENT_COLOR, self.board.inflate(12, 12), border_radius=8)
        pygame.draw.rect(surf, (22, 18, 16), self.board)
        for i, cell in enumerate(self.cells):
            if i in self.placed:
                surf.blit(piece_image(i, self.BOARD_SCALE), cell)
            else:
                pygame.draw.rect(surf, (60, 50, 44), cell, 1)

        # tray
        tray_area = pygame.Rect(18, 140, 350, 320)
        draw_panel(surf, tray_area, alpha=255, radius=12)
        draw_text(surf, "Pieces", 22, MUTED_TEXT, center=(tray_area.centerx, 157))
        for idx in self.tray:
            if idx in self.placed or idx == self.held:
                continue
            img = piece_image(idx, self.BOARD_SCALE * self.TRAY_SCALE)
            rect = self.tray_rect(idx)
            pygame.draw.rect(surf, (20, 16, 14), rect.inflate(6, 6))
            surf.blit(img, rect)

        # reference picture
        draw_text(surf, "Reference", 20, MUTED_TEXT, center=(193, 478))
        ref_rect = self.reference.get_rect(midtop=(193, 494))
        surf.blit(self.reference, ref_rect)
        pygame.draw.rect(surf, ACCENT_COLOR, ref_rect.inflate(6, 6), 2)

        # held piece follows the pointer at full size
        if self.held is not None:
            img = piece_image(self.held, self.BOARD_SCALE)
            rect = img.get_rect(center=pointer.pos)
            shadow = pygame.Surface(rect.size, pygame.SRCALPHA)
            shadow.fill((0, 0, 0, 90))
            surf.blit(shadow, rect.move(8, 8))
            surf.blit(img, rect)
            pygame.draw.rect(surf, ACCENT_COLOR, rect, 2)


class EscapeScene(Scene):
    size = (1024, 768)

    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        self.menu_btn = Button("MAIN MENU", (512 - 330, 660, 300, 70), size=26, accent=True)
        self.practice_btn = Button("PRACTICE", (512 + 30, 660, 300, 70), size=26)
        self.picture = engine.scale_pixel_art(base_image(), 1.0)
        self.t = 0.0

    def handle_event(self, e):
        from general.menu import TitleScene, PracticeScene
        if self.menu_btn.handle(e):
            self.app.reset_to(TitleScene(self.progress))
        elif self.practice_btn.handle(e):
            self.app.reset_to(TitleScene(self.progress), PracticeScene(self.progress))

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        surf.fill(BG_COLOR)
        glow = 0.5 + 0.5 * math.sin(self.t * 2.0)
        color = (int(180 + 60 * glow), int(140 + 60 * glow), int(100 + 40 * glow))
        draw_text(surf, "YOU ESCAPED!", 76, color, center=(512, 80), bold=True, name="Georgia")
        rect = self.picture.get_rect(center=(512, 345))
        pygame.draw.rect(surf, ACCENT_COLOR, rect.inflate(14, 14), border_radius=8)
        surf.blit(self.picture, rect)
        p = self.progress
        draw_text(surf, f"Time: {format_time(p.play_time)}", 30, TEXT_COLOR, center=(512, 580))
        if p.best_time is not None:
            draw_text(surf, f"Best: {format_time(p.best_time)}", 24, MUTED_TEXT, center=(512, 620))
        self.menu_btn.draw(surf)
        self.practice_btn.draw(surf)

