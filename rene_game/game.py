import json
import os
import random
import pygame
from .settings import *
from .entities import Player, Enemy, Basketball


DIFFICULTY_RULES = {
    "Easy": {"enemy_speed": 75, "enemy_damage": 5, "spawn_multiplier": 1.3},
    "Normal": {"enemy_speed": 95, "enemy_damage": 8, "spawn_multiplier": 1.0},
    "Hard": {"enemy_speed": 125, "enemy_damage": 12, "spawn_multiplier": 0.85},
}


class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        pygame.display.set_caption("Rene: Basketball Brawler")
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
        self.back_button_rect = pygame.Rect((WIDTH - 200) // 2, HEIGHT - 82, 200, 50)
        self.difficulty_previous_rect = pygame.Rect(300, 225, 60, 54)
        self.difficulty_next_rect = pygame.Rect(600, 225, 60, 54)
        self.fullscreen_button_rect = pygame.Rect((WIDTH - 280) // 2, 315, 280, 54)
        self.game_over_menu_rect = pygame.Rect((WIDTH - 200) // 2, HEIGHT // 2 + 70, 200, 48)
        self.attack_button_rect = pygame.Rect(WIDTH - 178, HEIGHT - 105, 145, 68)
        self.scene = "menu"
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
        self.spawn_timer = 1.4
        self.elapsed = 0
        self.score = 0
        self.game_over = False
        self.world_offset = 0

    def start_new_game(self):
        self.reset()
        self.scene = "playing"

    def spawn_enemy(self):
        enemy = Enemy(WIDTH + 20, GROUND_Y)
        rules = DIFFICULTY_RULES[self.difficulty]
        enemy.speed = rules["enemy_speed"]
        enemy.damage = rules["enemy_damage"]
        self.enemies.append(enemy)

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
                    self.score += 100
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
                        self.start_new_game()
                    elif event.key == pygame.K_2:
                        self.scene = "leaderboard"
                    elif event.key == pygame.K_3:
                        self.scene = "settings"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for action, rect in self.main_menu_buttons.items():
                        if rect.collidepoint(event.pos):
                            if action == "new_game":
                                self.start_new_game()
                            else:
                                self.scene = action
                            break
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
                    elif event.key == pygame.K_SPACE and not self.game_over:
                        self.attack()
                    elif event.key == pygame.K_r and self.game_over:
                        self.start_new_game()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.game_over:
                        if self.game_over_menu_rect.collidepoint(event.pos):
                            self.scene = "menu"
                    elif self.attack_button_rect.collidepoint(event.pos):
                        self.attack()
        return True

    def update(self, dt):
        if self.scene != "playing" or self.game_over:
            return
        self.elapsed += dt
        self.world_offset = (
            self.world_offset + 115 * 0.35 * dt
        ) % self.background_image.get_width()
        keys = pygame.key.get_pressed()
        movement = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        self.player.update(dt, movement)

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_enemy()
            rules = DIFFICULTY_RULES[self.difficulty]
            spawn_interval = max(1.05, 2.25 - self.elapsed * 0.012)
            self.spawn_timer = (
                spawn_interval * rules["spawn_multiplier"] + random.uniform(0, 0.45)
            )

        for enemy in self.enemies:
            enemy.update(dt, self.player, self.player.take_damage)

        for ball in self.balls:
            if ball.update(dt):
                self.score += 100
        self.balls = [ball for ball in self.balls if ball.alive]

        self.enemies = [e for e in self.enemies if e.alive and e.rect.right > -20]
        if not self.player.alive:
            self.game_over = True
            self._record_score()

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
        self.screen.blit(self.small_font.render("A/D: RUN   SPACE: NEAR = PUNCH, FAR = THROW   |   ESC: MENU", True, (205, 210, 220)), (22, HEIGHT - 27))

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

    def draw(self):
        if self.scene == "menu":
            self.draw_main_menu()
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
        for ball in self.balls:
            ball.draw(self.screen)
        self.player.draw(self.screen)
        self.draw_ui()

        if self.game_over:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 175))
            self.screen.blit(shade, (0, 0))
            title = self.big_font.render("GAME OVER", True, WHITE)
            self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 45)))
            sub = self.font.render(f"Final score: {self.score}   |   Press R to restart", True, YELLOW)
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
