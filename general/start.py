"""
Starts the game: loads saved progress and settings, opens the window and
shows the title screen.

    python main.py                      play the game
    python main.py --practice clock 3   jump straight into one mini-game
    python main.py --windowed           ignore a saved fullscreen setting
"""
import argparse

from general import engine
from general.levels import GAMES, Progress
from general.menu import TitleScene
from general.minigame import MiniGameHost


def main(argv=None):
    parser = argparse.ArgumentParser(description="HIDDEN - a precision escape room")
    parser.add_argument("--practice", metavar="GAME", choices=sorted(GAMES),
                        help="open one mini-game in practice mode")
    parser.add_argument("level", nargs="?", type=int, default=1, choices=[1, 2, 3, 4],
                        help="difficulty level for --practice (1-4)")
    parser.add_argument("--windowed", action="store_true", help="start in a window")
    args = parser.parse_args(argv)

    progress = Progress.load()
    if args.windowed:
        engine.settings.fullscreen = False

    app = engine.App()
    app.on_quit = progress.save
    app.push(TitleScene(progress))
    if args.practice:
        app.push(MiniGameHost(args.practice, args.level, practice=True))
    app.run()


if __name__ == "__main__":
    main()
