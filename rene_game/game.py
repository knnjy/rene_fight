import json
import os
import random
import pygame
from .settings import *
from .entities import (
    Player,
    Enemy,
    SchoolboyEnemy,
    Boss,
    LeBronMiniBoss,
    WaterMonarchFinalBoss,
    CoachPhaseOneBoss,
    CoachProjectile,
    Basketball,
)


DIFFICULTY_RULES = {
    "Easy": {"enemy_speed": 75, "enemy_damage": 5, "spawn_multiplier": 1.3},
    "Normal": {"enemy_speed": 95, "enemy_damage": 8, "spawn_multiplier": 1.0},
    "Hard": {"enemy_speed": 125, "enemy_damage": 12, "spawn_multiplier": 0.85},
}
SCORE_PER_KILL = 50
SPAWN_PROGRESS_SECONDS = 30
SPAWN_INTERVAL_START = 5.0
SPAWN_INTERVAL_STEP = 0.5
SPAWN_INTERVAL_MIN = 2.0
SPAWN_GROUP_START_MAX = 2
SPAWN_GROUP_MAX = 5
ENEMY_SPAWN_GAP = 12
ATTACK_SPEED_POWERUP_KILL_THRESHOLD = 10
DOUBLE_ATTACK_SPEED = 2.0
ATTACK_SPEED_POWERUP_MOVE_SPEED = 180.0
HEALTH_POWERUP_SPAWN_CHANCE = 0.1
HEALTH_POWERUP_HEAL_AMOUNT = 20
CARRIED_ITEM_GAP = 24
CARRIED_ITEM_SPACING = 12
GAME_MODE_ENDLESS = "endless"
GAME_MODE_STORY = "story"
MINI_BOSS_HP = 10
FINAL_BOSS_HP = 20
ENDLESS_MINI_BOSS_SCORE = 1000
ENDLESS_FINAL_BOSS_SCORE = 3000
STORY_ROUND_ENEMY_COUNTS = (5, 7, 10, 15)
STORY_ROUND_GROUP_MAX = (2, 3, 4, 5)
STORY_ENEMY_GROUP_INTERVAL = 2.5
STORY_STAGE_CLEAR_SECONDS = 3.0
STORY_COACH_HP = 100


class EnemyCarriedItem:
    def __init__(self, images, carrier):
        self.images = tuple(images)
        self.carrier = carrier
        self.rect = self.images[0].get_rect()
        self.animation_time = 0.0
        self.slot_index = 0
        self.slot_count = 1
        self._follow_carrier()

    def set_carrier_slot(self, index, count):
        self.slot_index = index
        self.slot_count = count
        self._follow_carrier()

    def _follow_carrier(self):
        spacing = self.rect.width + CARRIED_ITEM_SPACING
        offset = round((self.slot_index - (self.slot_count - 1) / 2) * spacing)
        self.rect.midbottom = (
            self.carrier.rect.centerx + offset,
            self.carrier.rect.top - CARRIED_ITEM_GAP,
        )

    def update(self, player, dt):
        self.animation_time += dt
        if self.carrier is not None:
            carrier = self.carrier
            if carrier.alive and carrier.rect.right > -20:
                self._follow_carrier()
                return

            drop_x = min(
                max(self.rect.centerx, self.rect.width // 2),
                WIDTH - self.rect.width // 2,
            )
            self.rect.midbottom = (drop_x, GROUND_Y)
            self.carrier = None

        distance = player.rect.centerx - self.rect.centerx
        travel = min(abs(distance), ATTACK_SPEED_POWERUP_MOVE_SPEED * dt)
        direction = 1 if distance > 0 else -1
        self.rect.centerx += round(direction * travel)
        self.rect.bottom = GROUND_Y

    def draw(self, surface):
        frame_index = int(self.animation_time * 8) % len(self.images)
        image = self.images[frame_index]
        surface.blit(image, image.get_rect(center=self.rect.center))


class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        pygame.display.set_caption("Rene: Basketball Brawler")
        background_music_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "sounds",
            "Patty_no_Theme.wav",
        )
        pygame.mixer.music.load(background_music_path)
        attack_sound_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "sounds",
            "huss_single.wav",
        )
        self.attack_sound = pygame.mixer.Sound(attack_sound_path)
        self.data_directory = os.path.join(
            os.path.expanduser("~"),
            ".rene_basketball_brawler",
        )
        self.leaderboard_path = os.path.join(self.data_directory, "leaderboard.json")
        self.settings_path = os.path.join(self.data_directory, "settings.json")
        self.difficulty, self.fullscreen = self._load_settings()
        display_flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
        powerup_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "items",
            "icon_2x_64.png",
        )
        self.attack_speed_powerup_image = pygame.image.load(powerup_path).convert_alpha()
        items_root = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "items",
        )
        self.health_powerup_images = []
        for index in range(1, 5):
            heart_path = os.path.join(items_root, f"heart_{index:02d}.png")
            self.health_powerup_images.append(
                pygame.image.load(heart_path).convert_alpha()
            )
        background_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "background",
            "background_1.png",
        )
        background = pygame.image.load(background_path).convert()
        background_width = round(background.get_width() * GROUND_Y / background.get_height())
        self.background_image = pygame.transform.smoothscale(
            background,
            (background_width, GROUND_Y),
        )
        stories_root = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "Stories",
            "lv1",
        )
        self.story_intro_images = [
            pygame.image.load(
                os.path.join(stories_root, f"intro1 ({index}).png")
            ).convert()
            for index in range(1, 5)
        ]
        story_panel_size = (470, 264)
        self.story_intro_panels = [
            pygame.transform.smoothscale(image, story_panel_size)
            for image in self.story_intro_images
        ]
        self.story_intro_panel_positions = (
            (20, 20),
            (460, 28),
            (14, 246),
            (454, 254),
        )
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.small_font = pygame.font.SysFont("arial", 16)
        self.big_font = pygame.font.SysFont("arial", 54, bold=True)
        self.leaderboard = self._load_leaderboard()
        button_width = 300
        button_height = 56
        button_x = (WIDTH - button_width) // 2
        self.main_menu_buttons = {
            "new_game": pygame.Rect(button_x, 220, button_width, button_height),
            "leaderboard": pygame.Rect(button_x, 290, button_width, button_height),
            "settings": pygame.Rect(button_x, 360, button_width, button_height),
        }
        self.mode_buttons = {
            GAME_MODE_ENDLESS: pygame.Rect(button_x, 210, button_width, button_height),
            GAME_MODE_STORY: pygame.Rect(button_x, 320, button_width, button_height),
        }
        self.back_button_rect = pygame.Rect((WIDTH - 200) // 2, HEIGHT - 82, 200, 50)
        self.difficulty_previous_rect = pygame.Rect(300, 225, 60, 54)
        self.difficulty_next_rect = pygame.Rect(600, 225, 60, 54)
        self.fullscreen_button_rect = pygame.Rect((WIDTH - 280) // 2, 315, 280, 54)
        self.game_over_menu_rect = pygame.Rect((WIDTH - 200) // 2, HEIGHT // 2 + 70, 200, 48)
        self.attack_button_rect = pygame.Rect(WIDTH - 178, HEIGHT - 105, 145, 68)
        self.story_intro_back_rect = pygame.Rect(20, HEIGHT - 58, 130, 42)
        self.story_intro_next_rect = pygame.Rect(WIDTH - 170, HEIGHT - 58, 150, 42)
        self.story_advance_rect = pygame.Rect((WIDTH - 220) // 2, HEIGHT // 2 + 50, 220, 48)
        self.story_complete_menu_rect = pygame.Rect(
            (WIDTH - 200) // 2,
            HEIGHT // 2 + 70,
            200,
            48,
        )
        self.scene = "menu"
        self.game_mode = GAME_MODE_ENDLESS
        self.reset()

    def _load_settings(self):
        if not os.path.exists(self.settings_path):
            return "Normal", False

        with open(self.settings_path, "r", encoding="utf-8") as settings_file:
            data = json.load(settings_file)
        if not isinstance(data, dict):
            raise ValueError("Game settings must be a JSON object.")

        difficulty = data.get("difficulty", "Normal")
        fullscreen = data.get("fullscreen", False)
        if not isinstance(difficulty, str) or difficulty not in DIFFICULTY_RULES:
            raise ValueError(f"Unknown difficulty setting: {difficulty!r}")
        if not isinstance(fullscreen, bool):
            raise ValueError("The fullscreen setting must be true or false.")
        return difficulty, fullscreen

    def _save_settings(self):
        os.makedirs(self.data_directory, exist_ok=True)
        with open(self.settings_path, "w", encoding="utf-8") as settings_file:
            json.dump(
                {"difficulty": self.difficulty, "fullscreen": self.fullscreen},
                settings_file,
                indent=2,
            )

    def _load_leaderboard(self):
        if not os.path.exists(self.leaderboard_path):
            return []

        with open(self.leaderboard_path, "r", encoding="utf-8") as leaderboard_file:
            scores = json.load(leaderboard_file)
        if not isinstance(scores, list) or any(type(score) is not int or score < 0 for score in scores):
            raise ValueError("The leaderboard must contain a list of non-negative integer scores.")
        return sorted(scores, reverse=True)[:10]

    def _record_score(self):
        if self.score <= 0:
            return

        self.leaderboard.append(self.score)
        self.leaderboard = sorted(self.leaderboard, reverse=True)[:10]
        os.makedirs(self.data_directory, exist_ok=True)
        with open(self.leaderboard_path, "w", encoding="utf-8") as leaderboard_file:
            json.dump(self.leaderboard, leaderboard_file, indent=2)

    def reset(self):
        self.player = Player(GROUND_Y)
        self.balls = []
        self.enemies = []
        self.elapsed = 0
        self.spawn_timer = self._spawn_interval()
        self.score = 0
        self.enemy_kills = 0
        self.story_round = 1
        self.story_enemies_spawned = 0
        self.story_enemies_killed = 0
        self.story_spawn_timer = 0.0
        self.stage_clear_timer = 0.0
        self.story_intro_index = 0
        self.boss = None
        self.coach_projectiles = []
        self.endless_mini_boss_spawned = False
        self.endless_final_boss_spawned = False
        self.attack_speed_powerup = None
        self.attack_speed_powerup_pending = False
        self.health_powerups = []
        self.game_over = False
        self.won = False
        self.world_offset = 0

    def start_new_game(self, mode=None):
        if mode is not None:
            self.game_mode = mode
        self.reset()
        self.scene = "playing"
        if self.game_mode == GAME_MODE_STORY:
            self._begin_story_round(1)
        self._start_background_music()

    def _start_background_music(self):
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(-1)

    def _open_story_intro(self):
        self.game_mode = GAME_MODE_STORY
        self.story_intro_index = 0
        self.scene = "story_intro"
        pygame.mixer.music.stop()

    def _advance_story_intro(self):
        if self.story_intro_index < len(self.story_intro_panels) - 1:
            self.story_intro_index += 1
            return
        self.start_new_game(GAME_MODE_STORY)

    def _begin_story_round(self, round_number):
        self.story_round = round_number
        self.story_enemies_spawned = 0
        self.story_enemies_killed = 0
        self.story_spawn_timer = 0.0
        self.enemies.clear()
        self.balls.clear()
        self.coach_projectiles.clear()
        self.boss = None
        if round_number == 5:
            self._spawn_boss("coach")

    def _spawn_story_enemy_group(self):
        target_count = STORY_ROUND_ENEMY_COUNTS[self.story_round - 1]
        remaining_count = target_count - self.story_enemies_spawned
        if remaining_count <= 0:
            return

        group_limit = min(
            STORY_ROUND_GROUP_MAX[self.story_round - 1],
            remaining_count,
        )
        group_size = random.randint(1, group_limit)
        spawn_x = max(
            [WIDTH + 20]
            + [
                enemy.rect.right + ENEMY_SPAWN_GAP
                for enemy in self.enemies
                if enemy.alive
            ]
        )
        spacing = Enemy.WIDTH + ENEMY_SPAWN_GAP
        for index in range(group_size):
            self.spawn_enemy(spawn_x + index * spacing)
        self.story_enemies_spawned += group_size
        self.story_spawn_timer = STORY_ENEMY_GROUP_INTERVAL
        self._attach_pending_attack_speed_powerup()

    def _update_story_spawns(self, dt):
        if self.story_round >= 5:
            return

        target_count = STORY_ROUND_ENEMY_COUNTS[self.story_round - 1]
        if self.story_enemies_spawned >= target_count:
            return

        self.story_spawn_timer -= dt
        if self.story_spawn_timer <= 0:
            self._spawn_story_enemy_group()

    def _check_story_round_clear(self):
        if self.story_round >= 5:
            return

        target_count = STORY_ROUND_ENEMY_COUNTS[self.story_round - 1]
        if (
            self.story_enemies_spawned == target_count
            and self.story_enemies_killed == target_count
            and not any(enemy.alive for enemy in self.enemies)
        ):
            self.scene = "stage_clear"
            self.stage_clear_timer = STORY_STAGE_CLEAR_SECONDS
            pygame.mixer.music.stop()

    def _advance_story_round(self):
        if self.story_round < 5:
            self._begin_story_round(self.story_round + 1)
            self.scene = "playing"
            self._start_background_music()

    def spawn_enemy(self, x=WIDTH + 20):
        enemy_type = random.choice((Enemy, SchoolboyEnemy))
        enemy = enemy_type(x, GROUND_Y)
        rules = DIFFICULTY_RULES[self.difficulty]
        enemy.speed = rules["enemy_speed"]
        enemy.damage = rules["enemy_damage"]
        self.enemies.append(enemy)
        if random.random() < HEALTH_POWERUP_SPAWN_CHANCE:
            self.health_powerups.append(
                EnemyCarriedItem(self.health_powerup_images, enemy)
            )
            self._layout_carried_items(enemy)

    def _spawn_interval(self):
        progress_steps = int(self.elapsed // SPAWN_PROGRESS_SECONDS)
        interval = max(
            SPAWN_INTERVAL_MIN,
            SPAWN_INTERVAL_START - progress_steps * SPAWN_INTERVAL_STEP,
        )
        return interval * DIFFICULTY_RULES[self.difficulty]["spawn_multiplier"]

    def _max_spawn_group_size(self):
        progress_steps = int(self.elapsed // SPAWN_PROGRESS_SECONDS)
        return min(SPAWN_GROUP_MAX, SPAWN_GROUP_START_MAX + progress_steps)

    def _spawn_enemy_group(self):
        group_size = random.randint(1, self._max_spawn_group_size())
        spawn_x = max(
            [WIDTH + 20]
            + [
                enemy.rect.right + ENEMY_SPAWN_GAP
                for enemy in self.enemies
                if enemy.alive
            ]
        )
        spacing = Enemy.WIDTH + ENEMY_SPAWN_GAP
        for index in range(group_size):
            self.spawn_enemy(spawn_x + index * spacing)
        self._attach_pending_attack_speed_powerup()

    def _spawn_boss(self, boss_type):
        max_hp = (
            MINI_BOSS_HP
            if boss_type == "mini"
            else STORY_COACH_HP
            if boss_type == "coach"
            else FINAL_BOSS_HP
        )
        spawn_x = max(
            [WIDTH + 20]
            + [
                enemy.rect.right + ENEMY_SPAWN_GAP
                for enemy in self.enemies
                if enemy.alive
            ]
        )
        boss_class = {
            "mini": LeBronMiniBoss,
            "final": WaterMonarchFinalBoss,
            "coach": CoachPhaseOneBoss,
        }[boss_type]
        boss = boss_class(spawn_x, GROUND_Y, boss_type, max_hp)
        rules = DIFFICULTY_RULES[self.difficulty]
        boss.speed = (
            CoachPhaseOneBoss.FOLLOW_SPEED
            if boss_type == "coach"
            else rules["enemy_speed"]
        )
        boss.damage = rules["enemy_damage"]
        self.boss = boss
        self.enemies.append(boss)
        self._attach_pending_attack_speed_powerup()

    def _register_enemy_kill(self, enemy):
        self.score += SCORE_PER_KILL
        self.enemy_kills += 1
        if (
            self.enemy_kills == ATTACK_SPEED_POWERUP_KILL_THRESHOLD
            and self.attack_speed_powerup is None
        ):
            self.attack_speed_powerup_pending = True
            self._attach_pending_attack_speed_powerup()

        if self.game_mode == GAME_MODE_ENDLESS:
            self._maybe_spawn_endless_boss()
            return

        if self.game_mode != GAME_MODE_STORY:
            return

        if isinstance(enemy, Boss):
            if enemy.boss_type == "coach":
                self.won = True
                self.game_over = True
                self.scene = "story_complete"
                self.coach_projectiles.clear()
                pygame.mixer.music.stop()
                self._record_score()
        elif self.story_round < 5:
            self.story_enemies_killed += 1

    def _maybe_spawn_endless_boss(self):
        if self.boss is not None and self.boss.alive:
            return

        if (
            not self.endless_mini_boss_spawned
            and self.score >= ENDLESS_MINI_BOSS_SCORE
        ):
            self.endless_mini_boss_spawned = True
            self._spawn_boss("mini")
        elif (
            self.endless_mini_boss_spawned
            and not self.endless_final_boss_spawned
            and self.score >= ENDLESS_FINAL_BOSS_SCORE
        ):
            self.endless_final_boss_spawned = True
            self._spawn_boss("final")

    def _should_spawn_regular_enemies(self):
        if self.game_mode == GAME_MODE_STORY:
            return False
        return self.boss is None or not self.boss.alive

    def _attach_pending_attack_speed_powerup(self):
        if not self.attack_speed_powerup_pending or self.attack_speed_powerup is not None:
            return

        living_enemies = [enemy for enemy in self.enemies if enemy.alive]
        if not living_enemies:
            return

        carrier = min(
            living_enemies,
            key=lambda enemy: abs(enemy.rect.centerx - self.player.rect.centerx),
        )
        self.attack_speed_powerup = EnemyCarriedItem(
            (self.attack_speed_powerup_image,),
            carrier,
        )
        self.attack_speed_powerup_pending = False
        self._layout_carried_items(carrier)

    def _layout_carried_items(self, carrier):
        carried_items = []
        if (
            self.attack_speed_powerup is not None
            and self.attack_speed_powerup.carrier is carrier
        ):
            carried_items.append(self.attack_speed_powerup)
        carried_items.extend(
            powerup
            for powerup in self.health_powerups
            if powerup.carrier is carrier
        )
        for index, item in enumerate(carried_items):
            item.set_carrier_slot(index, len(carried_items))

    def _update_health_powerups(self, dt):
        remaining_powerups = []
        for powerup in self.health_powerups:
            powerup.update(self.player, dt)
            if (
                powerup.carrier is None
                and self.player.alive
                and powerup.rect.colliderect(self.player.rect)
            ):
                self.player.health = min(
                    100,
                    self.player.health + HEALTH_POWERUP_HEAL_AMOUNT,
                )
            else:
                remaining_powerups.append(powerup)
        self.health_powerups = remaining_powerups

    def _update_attack_speed_powerup(self, dt):
        if self.attack_speed_powerup is None:
            return

        self.attack_speed_powerup.update(self.player, dt)
        if (
            self.attack_speed_powerup.carrier is None
            and self.attack_speed_powerup.rect.colliderect(self.player.rect)
        ):
            self.player.attack_speed_multiplier = DOUBLE_ATTACK_SPEED
            self.attack_speed_powerup = None

    def _story_bar_state(self):
        if self.won:
            return 1.0, "LEVEL 1 COMPLETE"
        if self.story_round < 5:
            target_count = STORY_ROUND_ENEMY_COUNTS[self.story_round - 1]
            progress = min(self.story_enemies_killed / target_count, 1.0)
            return progress, (
                f"ROUND 1.{self.story_round} "
                f"ENEMIES {self.story_enemies_killed}/{target_count}"
            )

        boss_progress = 1.0 - self.boss.hp / self.boss.max_hp
        return boss_progress, (
            f"ROUND 1.5 COACH {self.boss.hp}/{self.boss.max_hp} HP"
        )

    def _change_difficulty(self, direction):
        difficulties = list(DIFFICULTY_RULES)
        index = (difficulties.index(self.difficulty) + direction) % len(difficulties)
        self.difficulty = difficulties[index]
        self._save_settings()

    def _toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        display_flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
        self._save_settings()

    def _draw_button(self, rect, label, selected=False):
        fill = (190, 91, 36) if selected else (42, 54, 72)
        border = (255, 190, 105) if selected else (110, 132, 155)
        pygame.draw.rect(self.screen, fill, rect, border_radius=12)
        pygame.draw.rect(self.screen, border, rect, 2, border_radius=12)
        text = self.font.render(label, True, WHITE)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def attack(self):
        attack_result = self.player.attack(self.enemies)
        if not attack_result:
            return

        self.attack_sound.play()
        attack_type, target = attack_result
        if attack_type == "melee":
            for enemy in target:
                if not enemy.alive:
                    self._register_enemy_kill(enemy)
            return

        direction = 1 if target.rect.centerx >= self.player.rect.centerx else -1
        start_x = self.player.rect.centerx + direction * (self.player.rect.width // 2 + 8)
        start_y = self.player.rect.centery
        self.balls.append(Basketball(start_x, start_y, target, direction))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if self.scene == "menu":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return False
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_1):
                        self.scene = "mode_select"
                        self._start_background_music()
                    elif event.key == pygame.K_2:
                        self.scene = "leaderboard"
                    elif event.key == pygame.K_3:
                        self.scene = "settings"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for action, rect in self.main_menu_buttons.items():
                        if rect.collidepoint(event.pos):
                            if action == "new_game":
                                self.scene = "mode_select"
                                self._start_background_music()
                            else:
                                self.scene = action
                            break
            elif self.scene == "mode_select":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        self.scene = "menu"
                        pygame.mixer.music.stop()
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_1):
                        self.start_new_game(GAME_MODE_ENDLESS)
                    elif event.key == pygame.K_2:
                        self._open_story_intro()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.mode_buttons[GAME_MODE_ENDLESS].collidepoint(event.pos):
                        self.start_new_game(GAME_MODE_ENDLESS)
                    elif self.mode_buttons[GAME_MODE_STORY].collidepoint(event.pos):
                        self._open_story_intro()
                    elif self.back_button_rect.collidepoint(event.pos):
                        self.scene = "menu"
                        pygame.mixer.music.stop()
            elif self.scene == "story_intro":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        self.scene = "mode_select"
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._advance_story_intro()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.story_intro_back_rect.collidepoint(event.pos):
                        self.scene = "mode_select"
                    elif self.story_intro_next_rect.collidepoint(event.pos):
                        self._advance_story_intro()
            elif self.scene == "stage_clear":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.scene = "menu"
                        pygame.mixer.music.stop()
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self._advance_story_round()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.story_advance_rect.collidepoint(event.pos):
                        self._advance_story_round()
            elif self.scene == "story_complete":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.scene = "menu"
                    pygame.mixer.music.stop()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.story_complete_menu_rect.collidepoint(event.pos):
                        self.scene = "menu"
                        pygame.mixer.music.stop()
            elif self.scene == "leaderboard":
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.scene = "menu"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.back_button_rect.collidepoint(event.pos):
                        self.scene = "menu"
            elif self.scene == "settings":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        self.scene = "menu"
                    elif event.key == pygame.K_LEFT:
                        self._change_difficulty(-1)
                    elif event.key == pygame.K_RIGHT:
                        self._change_difficulty(1)
                    elif event.key == pygame.K_f:
                        self._toggle_fullscreen()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.difficulty_previous_rect.collidepoint(event.pos):
                        self._change_difficulty(-1)
                    elif self.difficulty_next_rect.collidepoint(event.pos):
                        self._change_difficulty(1)
                    elif self.fullscreen_button_rect.collidepoint(event.pos):
                        self._toggle_fullscreen()
                    elif self.back_button_rect.collidepoint(event.pos):
                        self.scene = "menu"
            elif self.scene == "playing":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.scene = "menu"
                        pygame.mixer.music.stop()
                    elif event.key == pygame.K_SPACE and not self.game_over:
                        self.player.jump()
                    elif event.key == pygame.K_r and self.game_over:
                        self.start_new_game()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.game_over:
                        if self.game_over_menu_rect.collidepoint(event.pos):
                            self.scene = "menu"
                            pygame.mixer.music.stop()
                    elif self.attack_button_rect.collidepoint(event.pos):
                        self.attack()
        return True

    def update(self, dt):
        if self.scene == "stage_clear":
            self.stage_clear_timer = max(0.0, self.stage_clear_timer - dt)
            if self.stage_clear_timer == 0.0:
                self._advance_story_round()
            return
        if self.scene != "playing" or self.game_over:
            return
        self.elapsed += dt
        if not (
            self.game_mode == GAME_MODE_STORY
            and self.story_round == 5
        ):
            self.world_offset = (
                self.world_offset + 115 * 0.35 * dt
            ) % self.background_image.get_width()
        keys = pygame.key.get_pressed()
        movement = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        self.player.update(dt, movement)

        if self.game_mode == GAME_MODE_STORY:
            self._update_story_spawns(dt)
        elif self._should_spawn_regular_enemies():
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                self._spawn_enemy_group()
                self.spawn_timer = self._spawn_interval()

        for enemy in self.enemies:
            if enemy.alive:
                if isinstance(enemy, CoachPhaseOneBoss):
                    if enemy.update(dt, self.player, self.player.take_damage):
                        direction = (
                            -1
                            if self.player.rect.centerx < enemy.rect.centerx
                            else 1
                        )
                        self.coach_projectiles.append(
                            CoachProjectile(
                                enemy.rect.centerx
                                + direction * (enemy.rect.width // 2),
                                self.player.rect.centery,
                                direction,
                                enemy.damage,
                            )
                        )
                else:
                    enemy.update(dt, self.player, self.player.take_damage)

        for projectile in self.coach_projectiles:
            projectile.update(dt, self.player)
        self.coach_projectiles = [
            projectile for projectile in self.coach_projectiles
            if projectile.alive
        ]

        for ball in self.balls:
            if ball.update(dt):
                self._register_enemy_kill(ball.target)
        self.balls = [ball for ball in self.balls if ball.alive]
        self._update_attack_speed_powerup(dt)
        self._update_health_powerups(dt)

        self.enemies = [e for e in self.enemies if e.alive and e.rect.right > -20]
        if not self.game_over and not self.player.alive:
            self.game_over = True
            self._record_score()
            if self.game_mode == GAME_MODE_STORY:
                pygame.mixer.music.stop()
        if not self.game_over and self.game_mode == GAME_MODE_STORY:
            self._check_story_round_clear()

    def draw_background(self):
        self.screen.fill(BG)
        background_width = self.background_image.get_width()
        x = -int(self.world_offset)
        while x < WIDTH:
            self.screen.blit(self.background_image, (x, 0))
            x += background_width
        pygame.draw.rect(self.screen, GROUND, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

    def draw_ui(self):
        # Health bar
        pygame.draw.rect(self.screen, (55, 55, 65), (22, 20, 224, 24), border_radius=6)
        pygame.draw.rect(self.screen, RED, (25, 23, 218, 18), border_radius=5)
        pygame.draw.rect(self.screen, GREEN, (25, 23, int(218 * self.player.health / 100), 18), border_radius=5)
        self.screen.blit(self.font.render(f"RENE  {self.player.health}/100", True, WHITE), (22, 51))
        self.screen.blit(self.font.render(f"SCORE  {self.score}", True, WHITE), (WIDTH - 175, 24))

        if self.game_mode == GAME_MODE_STORY:
            progress, progress_label = self._story_bar_state()
            progress_rect = pygame.Rect((WIDTH - 280) // 2, 20, 280, 20)
            pygame.draw.rect(self.screen, (55, 55, 65), progress_rect, border_radius=6)
            fill_width = round((progress_rect.width - 6) * progress)
            if fill_width:
                fill_rect = pygame.Rect(
                    progress_rect.x + 3,
                    progress_rect.y + 3,
                    fill_width,
                    progress_rect.height - 6,
                )
                pygame.draw.rect(self.screen, ORANGE, fill_rect, border_radius=4)
            pygame.draw.rect(
                self.screen,
                (110, 132, 155),
                progress_rect,
                2,
                border_radius=6,
            )
            progress_text = self.small_font.render(progress_label, True, WHITE)
            self.screen.blit(
                progress_text,
                progress_text.get_rect(center=(WIDTH // 2, 52)),
            )

        if self.player.attack_speed_multiplier == DOUBLE_ATTACK_SPEED:
            self.screen.blit(
                self.small_font.render("2X ATTACK SPEED", True, YELLOW),
                (WIDTH - 175, 52),
            )
        self.screen.blit(
            self.small_font.render(
                "A/D: MOVE   SPACE: JUMP   CLICK ATTACK   |   ESC: MENU",
                True,
                (205, 210, 220),
            ),
            (22, HEIGHT - 27),
        )

        # On-screen attack control
        self.attack_button_rect = pygame.Rect(WIDTH - 178, HEIGHT - 105, 145, 68)
        pygame.draw.rect(self.screen, (190, 91, 36), self.attack_button_rect, border_radius=16)
        pygame.draw.rect(self.screen, (255, 190, 105), self.attack_button_rect, 3, border_radius=16)
        label = self.font.render("ATTACK", True, WHITE)
        self.screen.blit(label, label.get_rect(center=self.attack_button_rect.center))

    def draw_menu_background(self):
        self.draw_background()
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 145))
        self.screen.blit(shade, (0, 0))

    def draw_main_menu(self):
        self.draw_menu_background()
        title = self.big_font.render("RENE: BASKETBALL BRAWLER", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 135)))
        labels = {
            "new_game": "NEW GAME",
            "leaderboard": "LEADERBOARD",
            "settings": "SETTINGS",
        }
        for action, rect in self.main_menu_buttons.items():
            self._draw_button(rect, labels[action])
        hint = self.small_font.render("1 / 2 / 3 to select  |  ESC to quit", True, WHITE)
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 28)))

    def draw_mode_select(self):
        self.draw_menu_background()
        title = self.big_font.render("SELECT GAME MODE", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 115)))
        self._draw_button(self.mode_buttons[GAME_MODE_ENDLESS], "ENDLESS MODE")
        endless_hint = self.small_font.render("Survive until Rene is defeated", True, WHITE)
        self.screen.blit(endless_hint, endless_hint.get_rect(center=(WIDTH // 2, 280)))
        self._draw_button(self.mode_buttons[GAME_MODE_STORY], "STORY MODE")
        story_hint = self.small_font.render(
            "Follow Rene through the story campaign",
            True,
            WHITE,
        )
        self.screen.blit(story_hint, story_hint.get_rect(center=(WIDTH // 2, 390)))
        self._draw_button(self.back_button_rect, "BACK")

    def draw_leaderboard(self):
        self.draw_menu_background()
        title = self.big_font.render("LEADERBOARD", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 82)))
        if self.leaderboard:
            for rank, score in enumerate(self.leaderboard, start=1):
                row = self.font.render(f"{rank:>2}.     {score}", True, WHITE)
                self.screen.blit(row, row.get_rect(center=(WIDTH // 2, 140 + rank * 30)))
        else:
            empty = self.font.render("No scores yet. Start a game to set a score!", True, WHITE)
            self.screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 230)))
        self._draw_button(self.back_button_rect, "BACK")

    def draw_settings(self):
        self.draw_menu_background()
        title = self.big_font.render("SETTINGS", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 130)))
        self._draw_button(self.difficulty_previous_rect, "<")
        difficulty = self.font.render(f"DIFFICULTY: {self.difficulty.upper()}", True, WHITE)
        self.screen.blit(difficulty, difficulty.get_rect(center=(WIDTH // 2, 252)))
        self._draw_button(self.difficulty_next_rect, ">")
        fullscreen_label = "FULLSCREEN: ON" if self.fullscreen else "FULLSCREEN: OFF"
        self._draw_button(self.fullscreen_button_rect, fullscreen_label)
        hint = self.small_font.render("LEFT / RIGHT: difficulty   F: fullscreen", True, WHITE)
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 400)))
        self._draw_button(self.back_button_rect, "BACK")

    def draw_story_intro(self):
        self.screen.fill((119, 78, 50))
        for y in range(0, HEIGHT, 68):
            pygame.draw.line(self.screen, (143, 98, 66), (0, y), (WIDTH, y), 2)

        for index, position in enumerate(self.story_intro_panel_positions):
            if index > self.story_intro_index:
                break
            image_rect = pygame.Rect(position, self.story_intro_panels[index].get_size())
            frame_rect = image_rect.inflate(10, 10)
            pygame.draw.rect(self.screen, (35, 25, 19), frame_rect.move(4, 5))
            pygame.draw.rect(self.screen, (224, 204, 165), frame_rect)
            self.screen.blit(self.story_intro_panels[index], image_rect)
            pygame.draw.rect(self.screen, (35, 25, 19), image_rect, 3)

        self._draw_button(self.story_intro_back_rect, "BACK")
        label = (
            "CONTINUE"
            if self.story_intro_index == len(self.story_intro_panels) - 1
            else "NEXT"
        )
        self._draw_button(self.story_intro_next_rect, label, selected=True)

    def draw_story_stage_clear(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(190, 150, WIDTH - 380, 310)
        pygame.draw.rect(self.screen, (35, 43, 58), panel, border_radius=18)
        pygame.draw.rect(self.screen, ORANGE, panel, 3, border_radius=18)
        title = self.big_font.render("CONGRATULATIONS!", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 220)))
        subtitle = self.font.render(
            f"ROUND 1.{self.story_round} COMPLETE",
            True,
            YELLOW,
        )
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 280)))
        countdown = self.small_font.render(
            f"Next round begins in {max(1, int(self.stage_clear_timer + 0.999))} seconds",
            True,
            WHITE,
        )
        self.screen.blit(countdown, countdown.get_rect(center=(WIDTH // 2, 316)))
        self._draw_button(self.story_advance_rect, "NEXT ROUND", selected=True)

    def draw_story_complete(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 185))
        self.screen.blit(shade, (0, 0))
        panel = pygame.Rect(160, 145, WIDTH - 320, 260)
        pygame.draw.rect(self.screen, (35, 43, 58), panel, border_radius=18)
        pygame.draw.rect(self.screen, ORANGE, panel, 3, border_radius=18)
        title = self.big_font.render("LEVEL 1 COMPLETE", True, WHITE)
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 220)))
        subtitle = self.font.render("LEVEL 2 COMING SOON", True, YELLOW)
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 280)))
        self._draw_button(self.story_complete_menu_rect, "MAIN MENU")

    def draw(self):
        if self.scene == "menu":
            self.draw_main_menu()
            pygame.display.flip()
            return
        if self.scene == "mode_select":
            self.draw_mode_select()
            pygame.display.flip()
            return
        if self.scene == "story_intro":
            self.draw_story_intro()
            pygame.display.flip()
            return
        if self.scene == "leaderboard":
            self.draw_leaderboard()
            pygame.display.flip()
            return
        if self.scene == "settings":
            self.draw_settings()
            pygame.display.flip()
            return

        self.draw_background()
        for enemy in self.enemies:
            enemy.draw(self.screen)
        for projectile in self.coach_projectiles:
            projectile.draw(self.screen)
        for ball in self.balls:
            ball.draw(self.screen)
        self.player.draw(self.screen)
        if self.attack_speed_powerup is not None:
            self.attack_speed_powerup.draw(self.screen)
        for powerup in self.health_powerups:
            powerup.draw(self.screen)
        self.draw_ui()

        if self.scene == "stage_clear":
            self.draw_story_stage_clear()
        elif self.scene == "story_complete":
            self.draw_story_complete()
        elif self.game_over:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 175))
            self.screen.blit(shade, (0, 0))
            title_text = "WINNER!" if self.won else "GAME OVER"
            title = self.big_font.render(title_text, True, WHITE)
            self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 45)))
            if self.won:
                message = f"Final boss defeated!   |   Final score: {self.score}   |   Press R to restart"
            else:
                message = f"Final score: {self.score}   |   Press R to restart"
            sub = self.font.render(message, True, YELLOW)
            self.screen.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))
            self._draw_button(self.game_over_menu_rect, "MAIN MENU")

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.04)
            running = self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
