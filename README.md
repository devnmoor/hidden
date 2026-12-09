# Hidden

An escape room game built around fine motor control. Search each room of a house, play short precision mini-games to earn puzzle pieces, and put the pieces together to escape. Every room asks for steadier, more accurate movements than the last.

Hidden is designed for touch on iPad, and also runs on any computer with a mouse or touch screen.

<p align="center">
  <img src="docs/screenshots/title.png" alt="Title screen" width="49%">
  <img src="docs/screenshots/house.png" alt="House map" width="49%">
  <img src="docs/screenshots/study.png" alt="The study" width="49%">
  <img src="docs/screenshots/record.png" alt="Record player mini-game" width="49%">
</p>

## Contents
- [Getting Started](#getting-started)
- [How to Play](#how-to-play)
- [Rooms and Mini-Games](#rooms-and-mini-games)
- [Difficulty](#difficulty)
- [Controls](#controls)
- [Project Structure](#project-structure)
- [Team](#team)

## Getting Started

You need Python 3.9 or newer.

```bash
git clone https://github.com/devnmoor/hidden.git
cd hidden
pip install -r requirements.txt
python main.py
```

Your progress and settings save automatically, so you can close the game and pick up where you left off.

## How to Play

1. **Search.** Tap objects in a room. Some hide a mini-game; others give you a hint about where to look.
2. **Play.** Beat a mini-game to earn a piece of the house map.
3. **Unlock.** Find every piece in a room to open the next one.
4. **Escape.** With all nine pieces, rebuild the map of the house to get out.

If you get stuck, the **Hint** button in each room highlights something worth a closer look. To train a specific skill, open **Practice** from the main menu and replay any mini-game at any level.

## Rooms and Mini-Games

| Room | Level | Mini-games |
|------|-------|------------|
| 1. Kitchen | 1 - Gentle | **Fridge Rewiring:** drag each wire to the socket of the same color<br>**Stove Dial:** turn the knob to the target and let go |
| 2. Study | 2 - Steady | **Set the Clock:** drag both hands to the time shown<br>**Stack the Books:** catch falling books and stack them to the top shelf<br>**Drop the Needle:** hold to lower the needle onto a moving dot |
| 3. Living Room | 3 - Precise | **Clean the Mirror:** rub away every smudge<br>**Iron the Coat:** trace the path from start to finish without slipping off |
| 4. Bathroom | 4 - Expert | **Duck in the Tub:** pull back and throw the rubber duck into the water<br>**Swat the Flies:** swat every fly buzzing around the plant |

## Difficulty

Each room raises the level by one, and every mini-game tightens as the level goes up:

- Smaller targets: sockets, the ironing path, the cleaning cloth and the tap areas around objects
- Tighter tolerances on the stove dial and the clock hands
- Faster movement: flies, falling books and the spinning record
- Fewer chances: fewer ducks to throw and a shorter aiming guide

Early rooms are forgiving, so first-time players can learn the controls. Later rooms reward careful, controlled movement.

## Controls

| Action | How |
|--------|-----|
| Search a room | Tap or click an object |
| Mini-games | Drag, hold and release (instructions appear before each game) |
| Leave a mini-game | **Back** button |
| Leave a room | **Map** button |
| Go back one screen | Esc |
| Fullscreen | F11, or Settings |
| Bigger touch areas for fingers | Settings > Large touch targets |

## Project Structure

```
main.py                   Starts the game
general/
  engine.py               Window, scaling, touch and mouse input, shared UI
  menu.py                 Title, How to Play, Settings and Practice screens
  levels.py               Mini-game list, room order, difficulty and saved progress
  minigame.py             Intro card, Back button and reward card for every mini-game
  start.py                Startup and command-line options
components/
  room/
    room1.py - room4.py   Kitchen, Study, Living Room and Bathroom: objects and hints
    room.py               Room screen, built from the house map
    house_map.py          House map with locked and unlocked rooms
  puzzle/
    *_game.py             The nine mini-games
    final_puzzle.py       Final puzzle and escape screen
assets/                   Sprites: house map, furniture, record frames, fly and swatter
tests/                    Headless smoke test
```

Each screen is drawn at its own size and scaled to fit the window, so the game works at any resolution.

### Developer shortcuts

```bash
python main.py --practice clock 3          # open one mini-game at level 3
python -m components.puzzle.iron_game 2    # run a single mini-game file on its own
python main.py --windowed                  # start in a window, ignoring a saved fullscreen setting
python -m pytest tests                     # run the smoke test
```

Saved progress lives in `~/.hidden_escape_save.json`. Delete it, or use Settings > Reset progress, to start over.

## Team

- [devnmoor](https://github.com/devnmoor)
- [andreajoseph2](https://github.com/andreajoseph2)
- [MaxCurrie215](https://github.com/MaxCurrie215)
