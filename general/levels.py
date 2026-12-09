"""
Levels: which mini-games exist, which room they live in, how hard each room
is, and the player's saved progress.

Rooms are played in order. Each room's difficulty (1-4) is passed to its
mini-games, which tighten their sensitivity and accuracy margins as the
number goes up.
"""
import importlib
import json
import os

from components.room import room1, room2, room3, room4
from general import engine

SAVE_PATH = os.path.join(os.path.expanduser("~"), ".hidden_escape_save.json")

DIFFICULTY_NAMES = {1: "Gentle", 2: "Steady", 3: "Precise", 4: "Expert"}


class GameInfo:
    def __init__(self, key, title, instructions, module, cls, piece):
        self.key = key
        self.title = title
        self.instructions = instructions
        self.module = module
        self.cls = cls
        self.piece = piece          # index into the 3x3 final puzzle

    def create(self, difficulty):
        mod = importlib.import_module(self.module)
        return getattr(mod, self.cls)(difficulty=difficulty)


# The order here is also the order of the final puzzle pieces (row by row).
GAMES = {g.key: g for g in [
    GameInfo("fridge", "Fridge Rewiring",
             "Drag each wire from the left to the socket of the same color on the right.",
             "components.puzzle.fridge_game", "WireGame", 0),
    GameInfo("stove", "Stove Dial",
             "Grab the red marker on the dial and turn it slowly to the green target, then let go.",
             "components.puzzle.stove_game", "StoveGame", 1),
    GameInfo("clock", "Set the Clock",
             "Drag the hands to match the time shown. Grab near the middle for the hour hand.",
             "components.puzzle.clock_game", "ClockGame", 2),
    GameInfo("bookshelf", "Stack the Books",
             "Slide the stack left and right to catch falling books. Build it up to the top shelf.",
             "components.puzzle.bookshelf_game", "BookCatcher", 3),
    GameInfo("record", "Drop the Needle",
             "Aim the needle at the pink dot's path. Hold to lower it so it lands right on the dot.",
             "components.puzzle.record_game", "RecordGame", 4),
    GameInfo("mirror", "Clean the Mirror",
             "Rub away every smudge on the mirror.",
             "components.puzzle.mirror_game", "MirrorRoom", 5),
    GameInfo("iron", "Iron the Coat",
             "Drag the iron along the path from start to finish without slipping off.",
             "components.puzzle.iron_game", "IronGame", 6),
    GameInfo("bathtub", "Duck in the Tub",
             "Pull the duck back and let go to throw it. Land it in the bath water.",
             "components.puzzle.bathtub_game", "BathtubGame", 7),
    GameInfo("flyswatter", "Swat the Flies",
             "Tap to swat. Get every fly buzzing around the plant.",
             "components.puzzle.flyswatter_game", "FlySwatterGame", 8),
]}

ROOMS = [room1.ROOM, room2.ROOM, room3.ROOM, room4.ROOM]
for _i, _room in enumerate(ROOMS):
    _room["index"] = _i
    _room["difficulty"] = _i + 1

TOTAL_PIECES = len(GAMES)


def room_of_game(key):
    for room in ROOMS:
        if key in room["games"]:
            return room
    return None


class Progress:
    def __init__(self):
        self.solved = []        # game keys, in the order they were solved
        self.escaped = False
        self.play_time = 0.0
        self.best_time = None

    # queries ----------------------------------------------------------------
    @property
    def started(self):
        return bool(self.solved) or self.escaped

    def is_solved(self, key):
        return key in self.solved

    def room_complete(self, index):
        return all(k in self.solved for k in ROOMS[index]["games"])

    def room_unlocked(self, index):
        return index == 0 or self.room_complete(index - 1)

    def room_pieces(self, index):
        games = ROOMS[index]["games"]
        return sum(1 for k in games if k in self.solved), len(games)

    def current_room(self):
        for i in range(len(ROOMS)):
            if not self.room_complete(i):
                return i
        return None

    @property
    def pieces(self):
        return len(self.solved)

    @property
    def all_pieces(self):
        return self.pieces >= TOTAL_PIECES

    # changes ----------------------------------------------------------------
    def mark_solved(self, key):
        if key not in self.solved:
            self.solved.append(key)
            self.save()

    def mark_escaped(self):
        self.escaped = True
        if self.best_time is None or self.play_time < self.best_time:
            self.best_time = self.play_time
        self.save()

    def reset(self):
        best = self.best_time
        self.__init__()
        self.best_time = best
        self.save()

    # persistence -------------------------------------------------------------
    def save(self):
        data = {
            "solved": self.solved,
            "escaped": self.escaped,
            "play_time": round(self.play_time, 1),
            "best_time": self.best_time,
            "settings": engine.settings.to_dict(),
        }
        try:
            with open(SAVE_PATH, "w") as f:
                json.dump(data, f)
        except OSError:
            pass

    @classmethod
    def load(cls):
        p = cls()
        try:
            with open(SAVE_PATH) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return p
        p.solved = [k for k in data.get("solved", []) if k in GAMES]
        p.escaped = bool(data.get("escaped", False))
        p.play_time = float(data.get("play_time", 0.0))
        p.best_time = data.get("best_time")
        engine.settings.load(data.get("settings", {}))
        return p


def format_time(seconds):
    seconds = int(seconds or 0)
    return f"{seconds // 60}:{seconds % 60:02d}"
