"""
Menus: the title screen, how to play, settings and practice mode.
"""
import pygame

from general import engine
from general.engine import (Scene, Button, settings, draw_text, draw_wrapped, draw_panel, dim,
                            BG_COLOR, TEXT_COLOR, ACCENT_COLOR, MUTED_TEXT)
from general.levels import GAMES, DIFFICULTY_NAMES, format_time, room_of_game
from general.minigame import MiniGameHost

WIDTH, HEIGHT = 1024, 768


def draw_backdrop(surf, alpha=40):
    """The house map, very faint, behind the menus."""
    from components.room.room import map_image
    surf.fill(BG_COLOR)
    if not hasattr(draw_backdrop, "img"):
        img = engine.scale_pixel_art(map_image(), 2.0)
        draw_backdrop.img = img
    img = draw_backdrop.img.copy()
    img.set_alpha(alpha)
    surf.blit(img, img.get_rect(center=(WIDTH // 2, HEIGHT // 2)))


class ConfirmBox:
    def __init__(self, title, text, yes="Yes", no="Cancel"):
        self.title, self.text = title, text
        self.card = pygame.Rect(0, 0, 600, 300)
        self.card.center = (WIDTH // 2, HEIGHT // 2)
        self.no_btn = Button(no, (self.card.centerx - 250, self.card.bottom - 96, 230, 64), size=26)
        self.yes_btn = Button(yes, (self.card.centerx + 20, self.card.bottom - 96, 230, 64), size=26, accent=True)

    def handle(self, e):
        """Returns True (yes), False (no) or None (still open)."""
        if self.yes_btn.handle(e):
            return True
        if self.no_btn.handle(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            return False
        return None

    def draw(self, surf):
        dim(surf, 170)
        draw_panel(surf, self.card)
        draw_text(surf, self.title, 38, ACCENT_COLOR, center=(self.card.centerx, self.card.top + 52),
                  bold=True, name="Georgia")
        draw_wrapped(surf, self.text, 24, TEXT_COLOR,
                     pygame.Rect(self.card.left + 40, self.card.top + 85, self.card.w - 80, 90))
        self.no_btn.draw(surf)
        self.yes_btn.draw(surf)


class TitleScene(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        self.confirm = None
        self.buttons = []

    def enter(self):
        p = self.progress
        labels = []
        if p.started and not p.escaped:
            labels = ["CONTINUE", "NEW GAME"]
        elif p.escaped:
            labels = ["NEW GAME", "VIEW HOUSE"]
        else:
            labels = ["START GAME"]
        labels += ["PRACTICE", "HOW TO PLAY", "SETTINGS"]
        y = 330 if len(labels) > 4 else 360
        self.buttons = []
        for i, label in enumerate(labels):
            rect = (WIDTH // 2 - 170, y + i * 80, 340, 66)
            self.buttons.append(Button(label, rect, size=28, accent=(i == 0)))

    def start_game(self, fresh):
        from components.room.house_map import HouseMapScene
        from components.room.room import RoomScene
        if fresh:
            self.progress.reset()
        house = HouseMapScene(self.progress)
        if fresh:
            # Jump straight into the first room; Map takes you to the house.
            self.app.push(house)
            self.app.push(RoomScene(0, self.progress))
        else:
            self.app.push(house)

    def handle_event(self, e):
        if self.confirm:
            answer = self.confirm.handle(e)
            if answer is not None:
                self.confirm = None
                if answer:
                    self.start_game(fresh=True)
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.quit()
            return
        for btn in self.buttons:
            if btn.handle(e):
                self.press(btn.text)
                return

    def press(self, label):
        if label == "START GAME":
            self.start_game(fresh=True)
        elif label == "CONTINUE":
            self.start_game(fresh=False)
        elif label == "VIEW HOUSE":
            self.start_game(fresh=False)
        elif label == "NEW GAME":
            if self.progress.started and not self.progress.escaped:
                self.confirm = ConfirmBox("Start over?", "Your puzzle pieces will be lost.", yes="Start over")
            else:
                self.start_game(fresh=True)
        elif label == "PRACTICE":
            self.app.push(PracticeScene(self.progress))
        elif label == "HOW TO PLAY":
            self.app.push(HowToPlayScene())
        elif label == "SETTINGS":
            self.app.push(SettingsScene(self.progress))

    def draw(self, surf):
        draw_backdrop(surf)
        # Title with a bit of "Shadow" for depth
        draw_text(surf, "HIDDEN", 110, (10, 8, 6), center=(WIDTH // 2 + 4, 174), bold=True, name="Georgia")
        draw_text(surf, "HIDDEN", 110, ACCENT_COLOR, center=(WIDTH // 2, 170), bold=True, name="Georgia")
        draw_text(surf, "Precision Escape Room", 28, TEXT_COLOR, center=(WIDTH // 2, 250))
        p = self.progress
        if p.started and not p.escaped:
            draw_text(surf, f"{p.pieces} of 9 pieces found", 20, MUTED_TEXT, center=(WIDTH // 2, 292))
        elif p.best_time is not None:
            draw_text(surf, f"Best escape: {format_time(p.best_time)}", 20, MUTED_TEXT, center=(WIDTH // 2, 292))
        for btn in self.buttons:
            btn.draw(surf)
        if self.confirm:
            self.confirm.draw(surf)


class HowToPlayScene(Scene):
    size = (WIDTH, HEIGHT)

    LINES = [
        ("SEARCH", "Tap objects in each room. Some hide mini-games, others hold hints."),
        ("PLAY", "Beat a mini-game to earn a unique puzzle piece."),
        ("PROGRESS", "Find every piece in a room to unlock the next one. Each room asks for steadier, more precise movements."),
        ("ASSEMBLE", "With all nine pieces, rebuild the map of the house to escape."),
        ("STUCK?", "Tap Hint in a room to see where to look next."),
        ("PRACTICE", "Replay any mini-game at any level from the main menu."),
    ]

    def __init__(self):
        super().__init__()
        self.back_btn = Button("BACK", (WIDTH // 2 - 160, HEIGHT - 110, 320, 66), size=28, accent=True)

    def handle_event(self, e):
        if self.back_btn.handle(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            self.app.pop()

    def draw(self, surf):
        draw_backdrop(surf, 25)
        draw_text(surf, "HOW TO ESCAPE", 52, ACCENT_COLOR, center=(WIDTH // 2, 80), bold=True, name="Georgia")
        y = 150
        for head, body in self.LINES:
            draw_text(surf, head, 26, ACCENT_COLOR, topleft=(110, y), bold=True)
            lines = engine.wrap_text(body, 25, 600)
            for j, line in enumerate(lines):
                draw_text(surf, line, 25, TEXT_COLOR, topleft=(320, y + j * 32))
            y += max(1, len(lines)) * 32 + 32
        self.back_btn.draw(surf)


class SettingsScene(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        self.confirm = None
        self.touch_btn = Button("", (WIDTH // 2 - 260, 210, 520, 70), size=26)
        self.full_btn = Button("", (WIDTH // 2 - 260, 330, 520, 70), size=26)
        self.reset_btn = Button("Reset progress", (WIDTH // 2 - 260, 450, 520, 70), size=26)
        self.back_btn = Button("BACK", (WIDTH // 2 - 160, HEIGHT - 110, 320, 66), size=28, accent=True)

    def handle_event(self, e):
        if self.confirm:
            answer = self.confirm.handle(e)
            if answer is not None:
                self.confirm = None
                if answer:
                    self.progress.reset()
            return
        if self.back_btn.handle(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            self.app.pop()
        elif self.touch_btn.handle(e):
            settings.large_targets = not settings.large_targets
            self.progress.save()
        elif self.full_btn.handle(e):
            self.app.toggle_fullscreen()
            self.progress.save()
        elif self.reset_btn.handle(e):
            self.confirm = ConfirmBox("Reset progress?", "All puzzle pieces will be cleared. Your best time is kept.",
                                      yes="Reset")

    def draw(self, surf):
        draw_backdrop(surf, 25)
        draw_text(surf, "SETTINGS", 52, ACCENT_COLOR, center=(WIDTH // 2, 90), bold=True, name="Georgia")
        self.touch_btn.text = f"Large touch targets (iPad):  {'ON' if settings.large_targets else 'OFF'}"
        self.full_btn.text = f"Fullscreen:  {'ON' if settings.fullscreen else 'OFF'}"
        self.touch_btn.draw(surf)
        draw_text(surf, "Bigger grab areas for fingers. Accuracy goals stay the same.", 19, MUTED_TEXT,
                  center=(WIDTH // 2, 298))
        self.full_btn.draw(surf)
        draw_text(surf, "You can also press F11.", 19, MUTED_TEXT, center=(WIDTH // 2, 418))
        self.reset_btn.draw(surf)
        self.back_btn.draw(surf)
        if self.confirm:
            self.confirm.draw(surf)


class PracticeScene(Scene):
    """Play any mini-game at any level. Nothing here changes your progress."""
    size = (WIDTH, HEIGHT)

    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        self.level = 1
        self.level_btns = []
        for d in range(1, 5):
            rect = (WIDTH // 2 - 370 + (d - 1) * 188, 135, 176, 56)
            self.level_btns.append(Button(f"{d}  {DIFFICULTY_NAMES[d]}", rect, size=22))
        self.game_btns = []
        for i, key in enumerate(GAMES):
            col, row = i % 3, i // 3
            rect = (WIDTH // 2 - 465 + col * 315, 230 + row * 130, 300, 112)
            self.game_btns.append((key, Button("", rect)))
        self.back_btn = Button("BACK", (WIDTH // 2 - 160, HEIGHT - 96, 320, 64), size=28, accent=True)

    def handle_event(self, e):
        if self.back_btn.handle(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            self.app.pop()
            return
        for d, btn in enumerate(self.level_btns, start=1):
            if btn.handle(e):
                self.level = d
                return
        for key, btn in self.game_btns:
            if btn.handle(e):
                self.app.push(MiniGameHost(key, self.level, practice=True))
                return

    def draw(self, surf):
        draw_backdrop(surf, 25)
        draw_text(surf, "PRACTICE", 52, ACCENT_COLOR, center=(WIDTH // 2, 70), bold=True, name="Georgia")
        for d, btn in enumerate(self.level_btns, start=1):
            btn.accent = (d == self.level)
            btn.draw(surf)
        for key, btn in self.game_btns:
            btn.draw(surf)
            info = GAMES[key]
            draw_text(surf, info.title, 26, TEXT_COLOR, center=(btn.rect.centerx, btn.rect.centery - 14), bold=True)
            draw_text(surf, room_of_game(key)["name"], 20, MUTED_TEXT, center=(btn.rect.centerx, btn.rect.centery + 22))
        self.back_btn.draw(surf)
