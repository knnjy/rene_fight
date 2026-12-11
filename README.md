# Rene: Basketball Brawler

A small side-scrolling action prototype made with Python and Pygame. Enemies use the Pacquiao sprite set, with guard frames as the idle animation.

## Features

- Main menu with new game, leaderboard, and settings screens.
- Top-10 scores and difficulty/fullscreen preferences are saved locally.
- The environment scrolls automatically while Rene walks.
- The scrolling scene uses `assets/background/background_1.png`.
- Hold **A** to run backward or **D** to run forward.
- Enemies spawn from the right, move toward Rene, and attack at close range.
- Attack with **SPACE** or the on-screen **ATTACK** button. Rene uses basic attack 2 against nearby enemies and basic attack 1 to throw a basketball at distant enemies.
- Thrown basketballs travel toward their target and animate on impact.
- New basic attack 1 frames are normalized to match the size and ground alignment of Rene's existing sprites.
- Every enemy needs exactly **2 hits** to be defeated.
- Rene has a 100-point health bar, temporary damage protection, score, and restart screen.
- Enemy spawn rate gradually increases as the run continues.

## Requirements

- Python 3.9+
- Pygame 2.5+

## Run

### Windows
```bash
py -m pip install -r requirements.txt
py main.py
```

### macOS / Linux
```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

## Controls

| Input | Action |
|---|---|
| `1` / `2` / `3` | Start game / open leaderboard / open settings from the main menu |
| `LEFT` / `RIGHT` | Change difficulty in settings |
| `F` | Toggle fullscreen in settings |
| `ESC` | Return to menu or quit from the main menu |
| `A` | Run backward |
| `D` | Run forward |
| `SPACE` | Attack the nearest enemy: punch nearby or throw at a distant enemy |
| Click/tap `ATTACK` | Attack the nearest enemy: punch nearby or throw at a distant enemy |
| `R` | Restart after game over |
| `ESC` | Return to menu during a game |

## Project structure

```text
rene_basketball_brawler/
├── main.py
├── requirements.txt
├── README.md
└── rene_game/
    ├── __init__.py
    ├── settings.py
    ├── entities.py
    └── game.py
```

## Customizing the prototype

- Change screen size, colors, and ground position in `rene_game/settings.py`.
- Adjust player health, movement speed, enemy speed, enemy damage, and attack cooldown in `rene_game/entities.py`.
- Change enemy spawn pacing in `rene_game/game.py`.
