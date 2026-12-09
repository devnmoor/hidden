import pygame
import math
import random

from general.engine import Scene, pointer, font, load_image

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 1000

# Difficulty: faster books, narrower books, a taller stack to build, and how
# much of a book has to land on the stack for it to stay there.
FALL_SPEED = {1: 270, 2: 310, 3: 360, 4: 410}          # pixels per second
BOOK_WIDTHS = {1: (190, 250), 2: (160, 240), 3: (140, 210), 4: (120, 180)}
TOP_SHELF_Y = {1: 330, 2: 250, 3: 190, 4: 150}         # height to reach for victory
MIN_OVERLAP = {1: 0.10, 2: 0.25, 3: 0.40, 4: 0.55}     # fraction of the narrower book


class BookCatcher(Scene):
    size = (WIDTH, HEIGHT)

    def __init__(self, difficulty=1):
        super().__init__()
        self.difficulty = difficulty
        self.won = False
        self.game_cleared = False
        self.show_done_overlay = False
        self.clear_timer = 0.0

        # --- 1. THE LOADER ---
        loaded = load_image("bookshelf.png", alpha=False)
        self.bg_img = pygame.transform.scale(loaded, (WIDTH, HEIGHT)) if loaded else None

        # --- 2. GAME STATE ---
        self.book_h = 48
        self.stack = []
        self.stack_center_x = WIDTH // 2

        # RAISED BASELINE: 250 pixels from bottom so it's clearly visible
        self.base_y = HEIGHT - 250

        # Start with the foundation book pre-placed
        # [relative_x, width, color_index]
        self.stack.append([0, 240, 0])

        self.falling_book = None
        self.bounced = None    # a book that slipped off, tumbling away
        self.top_shelf_y = TOP_SHELF_Y[difficulty]
        self.books_needed = math.ceil((self.base_y - self.top_shelf_y) / self.book_h)

        # Pixel Art Palette
        self.colors = [
            (145, 70, 60), (175, 120, 75), (95, 105, 55), (110, 55, 80), (70, 50, 40)
        ]

    def spawn_book(self):
        lo, hi = BOOK_WIDTHS[self.difficulty]
        w = random.randint(lo, hi)
        x = random.randint(50, WIDTH - w - 50)
        color_idx = random.randint(0, len(self.colors)-1)
        speed = FALL_SPEED[self.difficulty] + (len(self.stack) * 12)
        self.falling_book = {'x': x, 'y': -80, 'w': w, 'c': color_idx, 's': speed}

    def update(self, dt):
        if self.game_cleared:
            self.clear_timer += dt
            if self.clear_timer > 0.8:
                self.show_done_overlay = True
            return

        self.stack_center_x = max(0, min(WIDTH, pointer.pos[0]))

        if self.bounced:
            self.bounced['y'] += self.bounced['s'] * dt
            self.bounced['x'] += self.bounced['vx'] * dt
            if self.bounced['y'] > HEIGHT:
                self.bounced = None

        if not self.falling_book:
            self.spawn_book()
        else:
            self.falling_book['y'] += self.falling_book['s'] * dt

            # Find the top of the stack
            top_y = self.base_y - (len(self.stack)-1) * self.book_h

            # Catch Logic (generous collision window for a smoother feel)
            if self.falling_book['y'] + self.book_h >= top_y and self.falling_book['y'] < top_y + 30:
                fb = self.falling_book
                top_book = self.stack[-1]

                top_abs_left = self.stack_center_x + top_book[0] - (top_book[1] // 2)
                top_abs_right = top_abs_left + top_book[1]

                overlap = min(fb['x'] + fb['w'], top_abs_right) - max(fb['x'], top_abs_left)
                if overlap > 0:
                    need = MIN_OVERLAP[self.difficulty] * min(fb['w'], top_book[1])
                    if overlap >= need:
                        rel_x = (fb['x'] + fb['w']/2) - self.stack_center_x
                        self.stack.append([rel_x, fb['w'], fb['c']])
                        self.falling_book = None

                        if top_y - self.book_h <= self.top_shelf_y:
                            self.game_cleared = True
                            self.won = True
                            self.clear_timer = 0.0
                    else:
                        # Barely touched the stack: it slips off the edge
                        direction = -1 if fb['x'] + fb['w'] / 2 < (top_abs_left + top_abs_right) / 2 else 1
                        self.bounced = dict(fb, vx=direction * 220, s=fb['s'] * 0.8)
                        self.falling_book = None

            if self.falling_book and self.falling_book['y'] > HEIGHT:
                self.falling_book = None

    def draw_pixel_book(self, surf, x, y, w, color_idx):
        x, y = int(x), int(y)
        color = self.colors[color_idx]
        dark = (max(0, color[0]-40), max(0, color[1]-40), max(0, color[2]-40))
        light = (min(255, color[0]+30), min(255, color[1]+30), min(255, color[2]+30))

        pygame.draw.rect(surf, (25, 20, 15), (x, y, w, self.book_h)) # Outline
        pygame.draw.rect(surf, color, (x + 4, y + 4, w - 8, self.book_h - 8)) # Main
        pygame.draw.rect(surf, light, (x + 4, y + 4, w - 8, 4)) # Top shine
        pygame.draw.rect(surf, (245, 240, 220), (x + w - 45, y + 8, 35, self.book_h - 16)) # Pages
        pygame.draw.rect(surf, dark, (x + 4, y + 4, 15, self.book_h - 8)) # Spine

    def draw(self, surf):
        # 1. Background
        if self.bg_img:
            surf.blit(self.bg_img, (0, 0))
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 70))
            surf.blit(shade, (0, 0))
        else:
            surf.fill((40, 30, 25))

        # Goal line: the shelf the stack has to reach
        goal_y = self.top_shelf_y
        for x in range(0, WIDTH, 28):
            pygame.draw.rect(surf, (240, 215, 120), (x, goal_y - 2, 16, 4))
        label = font(22, bold=True).render("TOP SHELF", True, (240, 215, 120))
        surf.blit(label, label.get_rect(bottomright=(WIDTH - 12, goal_y - 6)))

        # 2. Draw Shelf Platform (Visual guide for the floor)
        pygame.draw.rect(surf, (60, 40, 30), (0, self.base_y + self.book_h, WIDTH, 20))
        pygame.draw.rect(surf, (20, 10, 5), (0, self.base_y + self.book_h, WIDTH, 20), 4)

        # 3. Draw Stack
        for i, book in enumerate(self.stack):
            bx = self.stack_center_x + book[0] - (book[1] // 2)
            by = self.base_y - (i * self.book_h)
            self.draw_pixel_book(surf, bx, by, book[1], book[2])

        # 4. Draw Falling Book
        for fb in (self.falling_book, self.bounced):
            if fb:
                self.draw_pixel_book(surf, fb['x'], fb['y'], fb['w'], fb['c'])

        caught = len(self.stack) - 1
        hud = font(28, bold=True).render(f"Books: {caught}/{self.books_needed}", True, (245, 235, 215))
        surf.blit(hud, (20, 20))

        # 5. Victory Overlay
        if self.show_done_overlay:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            surf.blit(overlay, (0, 0))
            text = font(120, bold=True).render("DONE!", True, (100, 255, 100))
            surf.blit(text, text.get_rect(center=(WIDTH//2, HEIGHT//2)))


if __name__ == "__main__":
    from general.minigame import play_standalone
    play_standalone("bookshelf")
