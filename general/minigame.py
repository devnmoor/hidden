"""
Wraps any mini-game with the same flow: an intro card with instructions, a
Back button while playing, and a reward card when the game is beaten.
"""
import sys

import pygame

from general import engine
from general.engine import (Scene, Button, draw_panel, draw_text, draw_wrapped, dim,
                            TEXT_COLOR, ACCENT_COLOR, MUTED_TEXT, GOOD_COLOR)
from general.levels import GAMES, DIFFICULTY_NAMES, TOTAL_PIECES, room_of_game


class MiniGameHost(Scene):
    WIN_DELAY = 1.3   # seconds to enjoy the game's own "DONE!" before the reward card

    def __init__(self, key, difficulty, progress=None, practice=False, on_win=None):
        super().__init__()
        self.info = GAMES[key]
        self.key = key
        self.difficulty = difficulty
        self.progress = progress
        self.practice = practice
        self.on_win = on_win
        self._start_game()

    def _start_game(self):
        self.game = self.info.create(self.difficulty)
        self.game.app = None
        self.size = self.game.size
        self.letterbox_color = getattr(self.game, "letterbox_color", (12, 10, 9))
        self.state = "intro"
        self.win_timer = 0.0
        self.rewarded = False
        self._layout()

    # layout -----------------------------------------------------------------
    def _layout(self):
        W, H = self.size
        # Scale UI so it looks the same size on screen whatever the game's size
        k = self.k = max(W / 1024, H / 768)
        self.back_btn = Button("Back", (W - int(132 * k), int(14 * k), int(118 * k), int(48 * k)),
                               size=int(24 * k))
        cw, ch = int(min(W - 60 * k, 640 * k)), int(400 * k)
        self.card = pygame.Rect(0, 0, cw, ch)
        self.card.center = (W // 2, H // 2)
        bw, bh = int(220 * k), int(64 * k)
        self.start_btn = Button("START", (self.card.centerx - bw // 2, self.card.bottom - bh - int(28 * k), bw, bh),
                                size=int(30 * k), accent=True)
        if self.practice:
            self.again_btn = Button("Play again", (self.card.centerx - bw - int(10 * k), self.card.bottom - bh - int(28 * k), bw, bh),
                                    size=int(28 * k))
            self.done_btn = Button("Done", (self.card.centerx + int(10 * k), self.card.bottom - bh - int(28 * k), bw, bh),
                                   size=int(28 * k), accent=True)
        else:
            self.done_btn = Button("Continue", (self.card.centerx - bw // 2, self.card.bottom - bh - int(28 * k), bw, bh),
                                   size=int(28 * k), accent=True)

    # flow ---------------------------------------------------------------------
    def close(self):
        if self.app:
            self.app.pop()

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.close()
            return

        if self.state == "intro":
            if self.start_btn.handle(e) or (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE)):
                self.state = "play"
                return
            if self.back_btn.handle(e):
                self.close()
            return

        if self.state == "reward":
            if self.done_btn.handle(e):
                self.close()
            elif self.practice and self.again_btn.handle(e):
                self._start_game()
                self.state = "play"
            return

        # playing: the Back button gets first look at taps in its corner
        if self.back_btn.handle(e):
            self.close()
            return
        if e.type == pygame.MOUSEBUTTONDOWN and self.back_btn.rect.collidepoint(e.pos):
            return
        self.game.handle_event(e)

    def update(self, dt):
        if self.state != "play":
            return
        self.game.update(dt)
        if self.progress is not None and not self.practice:
            self.progress.play_time += dt
        if self.game.won:
            self.win_timer += dt
            if self.win_timer >= self.WIN_DELAY:
                self.state = "reward"
                if not self.rewarded:
                    self.rewarded = True
                    if self.on_win:
                        self.on_win(self.key)

    # drawing --------------------------------------------------------------------
    def draw(self, surf):
        self.game.draw(surf)
        k = self.k
        if self.state == "play":
            if not self.game.won:
                self.back_btn.draw(surf)
            return

        dim(surf, 170)
        draw_panel(surf, self.card)
        c = self.card
        if self.state == "intro":
            draw_text(surf, self.info.title, int(46 * k), ACCENT_COLOR,
                      center=(c.centerx, c.top + int(58 * k)), bold=True, name="Georgia")
            if self.practice:
                sub = f"Practice  -  Level {self.difficulty} ({DIFFICULTY_NAMES[self.difficulty]})"
            else:
                room = room_of_game(self.key)
                sub = f"{room['name']}  -  Level {self.difficulty} ({DIFFICULTY_NAMES[self.difficulty]})"
            draw_text(surf, sub, int(22 * k), MUTED_TEXT, center=(c.centerx, c.top + int(108 * k)))
            body = pygame.Rect(c.left + int(40 * k), c.top + int(135 * k), c.w - int(80 * k), int(150 * k))
            draw_wrapped(surf, self.info.instructions, int(27 * k), TEXT_COLOR, body)
            self.start_btn.draw(surf)
            self.back_btn.draw(surf)
        else:
            if self.practice:
                draw_text(surf, "Cleared!", int(52 * k), GOOD_COLOR,
                          center=(c.centerx, c.top + int(80 * k)), bold=True, name="Georgia")
                draw_text(surf, f"{self.info.title}  -  Level {self.difficulty}", int(26 * k), TEXT_COLOR,
                          center=(c.centerx, c.top + int(150 * k)))
                draw_text(surf, "Try a higher level for a tighter challenge.", int(22 * k), MUTED_TEXT,
                          center=(c.centerx, c.top + int(200 * k)))
                self.again_btn.draw(surf)
            else:
                from components.puzzle.final_puzzle import piece_image
                draw_text(surf, "Puzzle piece found!", int(42 * k), GOOD_COLOR,
                          center=(c.centerx, c.top + int(52 * k)), bold=True, name="Georgia")
                img = piece_image(self.info.piece, 1.1 * k)
                rect = img.get_rect(center=(c.centerx, c.top + int(170 * k)))
                pygame.draw.rect(surf, ACCENT_COLOR, rect.inflate(int(10 * k), int(10 * k)), border_radius=6)
                surf.blit(img, rect)
                found = self.progress.pieces if self.progress else 1
                draw_text(surf, f"{found} of {TOTAL_PIECES} pieces", int(24 * k), TEXT_COLOR,
                          center=(c.centerx, c.top + int(268 * k)))
            self.done_btn.draw(surf)


def play_standalone(key, difficulty=None):
    """Run one mini-game on its own: python -m components.puzzle.clock_game [level]"""
    if difficulty is None:
        difficulty = 1
        for arg in sys.argv[1:]:
            if arg.isdigit():
                difficulty = max(1, min(4, int(arg)))
    app = engine.App(caption=f"HIDDEN - {GAMES[key].title}")
    app.push(MiniGameHost(key, difficulty, practice=True))
    app.run()
