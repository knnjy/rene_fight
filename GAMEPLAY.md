# Gameplay Flow and Rules

## Starting a game

1. From the main menu, choose **NEW GAME** (click it or press `1`); this opens mode selection.
2. Select **ENDLESS MODE** or **PROGRESS MODE**. On this screen, press `1` for Endless or `2` for Progress.
3. Rene starts with 100 health. The run ends when his health reaches zero, unless Progress mode is completed first.

The background theme starts when opening New Game, loops into gameplay, and stops when returning to the main menu.

Press `R` after a run ends to restart in the same mode. Return to the main menu with `ESC`.

## Game modes

### Endless mode

- Regular enemies continue to spawn in groups as the run goes on.
- At 1,000 score, the mini-boss appears once; at 3,000 score, the final boss appears once. Regular enemy group spawns pause while either boss is alive and resume after it is defeated.
- There is no time limit or victory condition. The run ends when Rene is defeated.
- The progress bar used by Progress mode is not shown.

### Progress mode

The run has three milestones:

1. Defeat 10 regular enemies.
2. Defeat the mini-boss.
3. Defeat the final boss to win.

Reaching 10 regular-enemy kills stops new regular groups from spawning and brings in the mini-boss. Existing regular enemies remain active. Defeating the mini-boss brings in the final boss. Defeating the final boss displays **WINNER!**; Rene being defeated at any point ends the run without a win.

The top-center bar represents these three stages: regular-enemy kills fill the first third, mini-boss health fills the second third as it is depleted, and final-boss health fills the last third. The bar is full when the final boss is defeated.

Regular enemies use either the Pacquiao or schoolboy sprite set, selected randomly; both share the same health, movement, and attack rules. The mini-boss uses LeBron's walk and attack sprites, and the final boss uses its left/right walk and melee-attack animations. Both retain regular enemy movement and attack behavior. The mini-boss has 10 HP and the final boss has 20 HP. Boss speed and damage follow the selected difficulty.

## Combat and health

- Rene has 100 health. A hit grants 0.55 seconds of temporary damage protection.
- Each regular enemy has 2 HP and awards 50 points when defeated. Bosses also award 50 points.
- Press `SPACE` or click the on-screen **ATTACK** button to attack.
- When one or more enemies are within 105 pixels horizontally and 70 pixels vertically, Rene punches and hits all nearby enemies.
- Otherwise, Rene throws a basketball at the nearest living enemy. The ball homes toward that enemy and deals damage on impact.
- Attacking with no living enemies still plays the punch animation and sound, but does not damage anything.
- The normal attack cooldown is 0.38 seconds for punches and 0.72 seconds for throws. The 2x attack-speed power-up halves both cooldowns.

## 2x attack-speed power-up

- The power-up is triggered by the 10th enemy kill, once per run. If no living enemy is available then, it waits until one appears.
- It attaches above the nearest living enemy and follows that enemy.
- When its carrier is defeated, the icon drops to the ground and moves horizontally toward Rene at 180 pixels per second. Touch the dropped icon to collect it.
- The attack-speed boost remains active until the run ends. The HUD shows **2X ATTACK SPEED** while active.

## Heart health power-up

- Each regular enemy spawn has a 10% chance to carry a heart.
- When its carrier is defeated, the heart drops and moves toward Rene. Touch it to restore 20 health, up to the 100-health maximum.

## Enemy waves and difficulty

Regular groups spawn in both modes until Progress mode reaches its mini-boss stage:

- At the start, a group contains a random 1–2 enemies and spawns every 5 seconds before the difficulty modifier.
- Every 30 seconds, the maximum group size increases by 1, up to 5.
- Every 30 seconds, the base spawn interval decreases by 0.5 seconds, down to 2 seconds. The selected difficulty modifier is applied after this minimum.
- Groups are spaced apart as they enter from the right.

| Difficulty | Enemy speed | Damage per hit | Spawn interval modifier |
|---|---:|---:|---:|
| Easy | 75 | 5 | 1.3x |
| Normal | 95 | 8 | 1.0x |
| Hard | 125 | 12 | 0.85x |

Enemies move toward Rene and attack when close. An enemy attacks once every 1.15 seconds while in range.

## Controls

| Input | Action |
|---|---|
| `1` / `2` / `3` | From the main menu: mode selection / leaderboard / settings |
| `1` / `2` | From mode selection: Endless / Progress |
| `A` / `D` | Move left / right |
| `SPACE` or click **ATTACK** | Attack |
| `LEFT` / `RIGHT` | Change difficulty in settings |
| `F` | Toggle fullscreen in settings |
| `R` | Restart after a run ends |
| `ESC` | Return to menu; quit from the main menu |

## Score and saved data

Each defeated enemy is worth 50 points. On defeat or a Progress-mode victory, a positive score is added to the local top-10 leaderboard. Difficulty and fullscreen settings are saved locally.
