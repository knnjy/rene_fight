# Rene: Basketball Brawler

A small side-scrolling action prototype made with Python and Pygame. Enemies use the Pacquiao sprite set, with guard frames as the idle animation.

See [GAMEPLAY.md](GAMEPLAY.md) for the complete game flow, mode rules, combat mechanics, and win conditions.

## Features

- Main menu with new game, leaderboard, and settings screens.
- Top-10 scores and difficulty/fullscreen preferences are saved locally.
- The environment scrolls automatically while Rene walks.
- The scrolling scene uses `assets/background/background_1.png`.
- `assets/sounds/Patty_no_Theme.wav` starts when opening New Game, continues into gameplay, and stops when returning to the main menu.
- Hold **A** to run backward or **D** to run forward.
- Enemies spawn from the right, move toward Rene, and attack at close range.
- Attack with **SPACE** or the on-screen **ATTACK** button. Rene uses basic attack 2 against nearby enemies and basic attack 1 to throw a basketball at distant enemies.
- Thrown basketballs travel toward their target and animate on impact.
- New basic attack 1 frames are normalized to match the size and ground alignment of Rene's existing sprites.
- Every enemy needs exactly **2 hits** to be defeated.
- Each Pacquiao defeated awards **50 points**.
- After 10 kills, a 2x attack-speed icon follows a living enemy, then moves horizontally toward Rene when dropped. Touch it to permanently double attack speed for the current run.
- Choose **Endless** or **Progress** after selecting New Game.
- Endless mode continues until Rene is defeated. Progress mode advances through 10 regular enemies, a 10-hit mini-boss, and a 20-hit final boss; defeating the final boss wins the run.
- In Progress mode, a top-center bar tracks regular-enemy and boss progress.
- Rene has a 100-point health bar, temporary damage protection, score, and restart screen.
- Enemies spawn in random groups of 1–2 every 5 seconds at the start. Every 30 seconds, the maximum group size increases by 1 (up to 5) and the spawn interval decreases by 0.5 seconds (down to 2 seconds). Difficulty continues to affect the spawn interval.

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
| `1` / `2` / `3` | Open mode selection / leaderboard / settings from the main menu |
| `1` / `2` | Choose Endless / Progress from mode selection |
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
