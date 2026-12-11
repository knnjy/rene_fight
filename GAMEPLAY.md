# Gameplay Flow and Rules

## Starting a game

1. From the main menu, choose **NEW GAME** (click it or press `1`) to open mode selection.
2. Select **ENDLESS MODE** or **STORY MODE**. Press `1` for Endless or `2` for Story.
3. Story mode opens four illustrated Level 1 intro panels. Press **NEXT** to reveal each panel in the layered comic layout, then **CONTINUE** to begin gameplay.

Rene starts each run with 100 health. Press `R` after a run ends to restart in the same mode. Return to the main menu with `ESC`.

The background theme starts when Story gameplay begins, after the intro, and stops on round-clear, completion, and game-over screens. It restarts when the next round begins. Endless retains its existing music flow.

## Game modes

### Endless mode

- Regular enemies continue to spawn in groups as the run goes on.
- At 1,000 score, the mini-boss appears once; at 3,000 score, the final boss appears once. Regular enemy group spawns pause while either boss is alive and resume after it is defeated.
- There is no time limit or victory condition. The run ends when Rene is defeated.

### Story mode

Level 1 contains five rounds:

| Round | Enemies / boss |
|---|---:|
| 1.1 | 5 enemies |
| 1.2 | 7 enemies |
| 1.3 | 10 enemies |
| 1.4 | 15 enemies |
| 1.5 | Coach Phase 1 (Calm), 100 HP |

Enemy groups grow with each round. After all enemies in rounds 1.1–1.4 are defeated, a congratulations screen pauses gameplay for three seconds before the next round; **NEXT ROUND** skips the wait. The progress bar resets each round and tracks enemies defeated, then tracks Coach's remaining health in round 1.5. Coach slowly follows Rene, turns to face him, and attacks with a ranged projectile every 1.5 seconds; the arena background stays fixed during this fight. Defeating Coach displays **LEVEL 1 COMPLETE** and **LEVEL 2 COMING SOON**.

The top-center bar tracks the current Story round and its progress. The selected difficulty affects enemy and boss speed and damage, including Coach's projectile damage.

## Combat and health

- Rene has 100 health. A hit grants 0.55 seconds of temporary damage protection.
- Each regular enemy has 2 HP and awards 50 points when defeated. Bosses also award 50 points.
- Press `SPACE` to jump. Click the on-screen **ATTACK** button to attack.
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

Endless mode continues spawning groups over time. In Story mode, each round spawns a fixed number of enemies in groups that increase in size by round.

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
| `1` / `2` | From mode selection: Endless / Story |
| `ENTER` / `SPACE` or click **NEXT** | Advance the Story intro or skip a round-clear intermission |
| `A` / `D` | Move left / right |
| `SPACE` | Jump |
| Click **ATTACK** | Attack |
| `LEFT` / `RIGHT` | Change difficulty in settings |
| `F` | Toggle fullscreen in settings |
| `R` | Restart after a run ends |
| `ESC` | Return to menu; quit from the main menu |

## Score and saved data

Each defeated enemy is worth 50 points. On defeat or Level 1 completion, a positive score is added to the local top-10 leaderboard. Difficulty and fullscreen settings are saved locally.
