"""
Headless smoke test: every screen and every mini-game at every level can be
created, updated and drawn without crashing.

    python -m pytest tests          (or)          python tests/test_smoke.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

pygame.init()
pygame.display.set_mode((1024, 768))

from general import engine
from general.engine import pointer
from general.levels import GAMES, ROOMS, Progress
from general.minigame import MiniGameHost
from general.menu import TitleScene, HowToPlayScene, SettingsScene, PracticeScene
from components.room.room import RoomScene
from components.room.house_map import HouseMapScene
from components.puzzle.final_puzzle import FinalPuzzle, EscapeScene


def run_frames(scene, frames=30):
    surf = pygame.Surface(scene.size)
    for i in range(frames):
        pointer.pos = (scene.size[0] // 2 + i, scene.size[1] // 2)
        pointer.down = i % 2 == 0
        scene.update(1 / 60)
        scene.draw(surf)


def test_every_game_every_level():
    for large in (False, True):
        engine.settings.large_targets = large
        for key in GAMES:
            for level in (1, 2, 3, 4):
                host = MiniGameHost(key, level, progress=Progress())
                run_frames(host, 2)
                host.state = "play"
                run_frames(host)
                assert host.game.difficulty == level
    engine.settings.large_targets = False


def test_rooms_and_menus():
    p = Progress()
    for i in range(len(ROOMS)):
        run_frames(RoomScene(i, p))
    for scene in (TitleScene(p), HouseMapScene(p), HowToPlayScene(), SettingsScene(p),
                  PracticeScene(p), FinalPuzzle(p), EscapeScene(p)):
        scene.enter()
        run_frames(scene, 5)


def test_room_hotspots_are_inside_the_room():
    for i, room in enumerate(ROOMS):
        crop = pygame.Rect(room["crop"])
        for hs in room["hotspots"]:
            assert crop.contains(pygame.Rect(hs["rect"])), (room["name"], hs["name"])
        games = [hs["game"] for hs in room["hotspots"] if hs.get("game")]
        assert sorted(games) == sorted(room["games"]), room["name"]


def test_every_game_has_one_room_and_one_piece():
    pieces = sorted(g.piece for g in GAMES.values())
    assert pieces == list(range(len(GAMES)))
    in_rooms = sorted(k for room in ROOMS for k in room["games"])
    assert in_rooms == sorted(GAMES)


if __name__ == "__main__":
    test_every_game_every_level()
    test_rooms_and_menus()
    test_room_hotspots_are_inside_the_room()
    test_every_game_has_one_room_and_one_piece()
    print("all smoke tests passed")
