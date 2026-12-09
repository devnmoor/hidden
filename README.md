# Hidden

**Hidden** is an iPad-based escape room game focused on improving users’ motor skills through interactive, precision-based gameplay. The game combines immersive environments, touch-driven mechanics, and progressive challenges to create an engaging and skill-building experience.

Players explore a series of rooms filled with hidden clues, interactive elements, and mini-games. Each room contains puzzle pieces that must be discovered and assembled in order to progress. As players advance, the game gradually increases difficulty by tightening sensitivity and accuracy thresholds, encouraging improved control and precision over time.

### Table of Contents
- Overview
- Features
- Gameplay
- Rooms and Mini-Games
- Difficulty Progression
- Getting Started
- Controls
- Project Structure
- Platform
- Project Status

### Overview
Hidden is designed as a digital escape room experience where observation, accuracy, and fine motor control are essential. The game challenges players to carefully interact with their environment, locate subtle clues, and complete precision-based tasks to unlock puzzle pieces and advance through the rooms.

The experience is designed to be intuitive for first-time players while still offering increasing depth and challenge as the game progresses.

### Features
- 🧩 Escape room–style exploration and puzzle-solving
- 🎮 Interactive mini-games designed to improve motor skills
- 📈 Progressive difficulty scaling with increasing sensitivity
- 🏠 Four unique rooms, each with its own challenges, plus a final puzzle
- 📱 Touch-based gameplay optimized for iPad

### Gameplay
1. Enter a room and explore the environment
2. Interact with objects to uncover hidden hints
3. Complete mini-games to earn puzzle pieces
4. Collect all puzzle pieces to unlock the next room
5. Assemble all nine pieces into the map of the house to escape

Each room introduces new mechanics or tighter accuracy requirements, ensuring the gameplay remains fresh and challenging.

Stuck? The **Hint** button in each room highlights an object worth a closer look. Every mini-game can also be replayed on its own, at any level, from **Practice** on the main menu.

### Rooms and Mini-Games
Each room is drawn from the house map (`assets/map.png`). Tapping objects either opens the mini-game hidden there or reveals a hint.

| Room | Level | Mini-games |
|------|-------|------------|
| 1. Kitchen | 1 (Gentle) | **Fridge Rewiring** - drag each wire to the matching socket; **Stove Dial** - turn the knob to the target and let go |
| 2. Study | 2 (Steady) | **Set the Clock** - drag both hands to the time shown; **Stack the Books** - catch falling books and stack them to the top shelf; **Drop the Needle** - hold to lower the record needle onto a moving dot |
| 3. Living Room | 3 (Precise) | **Clean the Mirror** - rub away every smudge; **Iron the Coat** - trace the path from start to finish without slipping off |
| 4. Bathroom | 4 (Expert) | **Duck in the Tub** - pull back and throw the rubber duck into the water; **Swat the Flies** - swat every fly around the plant |

Each mini-game awards one piece of the final 3x3 puzzle. With all nine pieces, rebuild the map of the house to escape.

### Difficulty Progression
Difficulty increases with each room by adjusting interaction sensitivity and accuracy margins. Early rooms are more forgiving, while later rooms require precise touch control and careful movements, making progression feel rewarding and skill-driven.

Examples of what tightens from level 1 to level 4:
- Smaller sockets, a narrower ironing path and a smaller cleaning cloth
- Tighter tolerances on the stove dial and clock hands
- Faster flies, faster falling books and a faster record
- Fewer ducks to throw and a shorter aiming guide
- Smaller tap areas around objects in each room

### Getting Started
Requires Python 3.9+ and pygame.

```bash
pip install -r requirements.txt
python main.py
```

Useful options:

```bash
python main.py --practice clock 3          # jump straight into one mini-game at level 3
python main.py --windowed                  # ignore a saved fullscreen setting
python -m components.puzzle.iron_game 2    # run a single mini-game on its own
python -m pytest tests                     # headless smoke test
```

Progress and settings are saved to `~/.hidden_escape_save.json`, so you can close the game and continue later.

### Controls
- Tap / click objects to search a room
- Drag, hold and release for the mini-games (instructions appear before each one)
- **Back** leaves a mini-game, **Map** leaves a room, **Esc** goes back one screen
- **F11** toggles fullscreen
- **Settings > Large touch targets** gives fingers bigger grab areas on iPad or touch screens

### Project Structure
```
main.py                  Starts the game
general/
  engine.py              Window, scaling, touch/mouse input, shared UI
  start.py               Command-line options and startup
  menu.py                Title, How to Play, Settings, Practice
  levels.py              Mini-game list, room order, difficulty, saved progress
  minigame.py            Intro card, Back button and reward card around every mini-game
components/
  room/
    room1.py - room4.py  Kitchen, Study, Living Room, Bathroom (objects and hints)
    room.py              Room screen built from the house map
    house_map.py         House map with locked / unlocked rooms
  puzzle/
    *_game.py            The nine mini-games
    final_puzzle.py      Final 3x3 puzzle and the escape screen
assets/                  Sprites (map, furniture, record frames, fly, swatter)
tests/                   Headless smoke test
```

Every screen runs at its own size and is scaled to fit the window, so the game works on any screen size and with mouse or touch.

### Platform
- iPad
- Touch-based controls
- Also runs on macOS, Windows and Linux with a mouse or touch screen

### Project Status
Complete and playable from start to finish: title screen, four rooms, nine mini-games, the final puzzle and the escape screen, with saved progress, hints, settings and a practice mode.
