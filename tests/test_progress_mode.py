import unittest
from unittest.mock import Mock, patch

import pygame
from rene_game.entities import (
    Basketball,
    Boss,
    Enemy,
    LeBronMiniBoss,
    Player,
    SchoolboyEnemy,
    WaterMonarchFinalBoss,
)
from rene_game.game import GAME_MODE_ENDLESS, GAME_MODE_PROGRESS, Game


class ProgressModeTests(unittest.TestCase):
    def make_game(self):
        game = Game.__new__(Game)
        game.elapsed = 0
        game.difficulty = "Normal"
        game.enemies = []
        game.spawn_enemy = Mock()
        game.score = 0
        game.enemy_kills = 0
        game.attack_speed_powerup = None
        game.attack_speed_powerup_pending = False
        game.health_powerups = []
        game.won = False
        game.game_mode = GAME_MODE_ENDLESS
        game.regular_kills = 0
        game.progress_stage = "regular"
        game.boss = None
        game.endless_mini_boss_spawned = False
        game.endless_final_boss_spawned = False
        game.game_over = False
        return game

    def test_spawn_interval_scales_with_elapsed_time_and_difficulty(self):
        game = self.make_game()
        self.assertEqual(game._spawn_interval(), 5.0)

        game.elapsed = 30
        self.assertEqual(game._spawn_interval(), 4.5)

        game.elapsed = 180
        self.assertEqual(game._spawn_interval(), 2.0)

        game.difficulty = "Hard"
        self.assertEqual(game._spawn_interval(), 1.7)

    def test_spawn_group_size_increases_and_is_capped(self):
        game = self.make_game()

        with patch("rene_game.game.random.randint", return_value=2) as randint:
            game._spawn_enemy_group()
        randint.assert_called_once_with(1, 2)
        self.assertEqual(game.spawn_enemy.call_count, 2)

        game.spawn_enemy.reset_mock()
        game.elapsed = 30
        with patch("rene_game.game.random.randint", return_value=3) as randint:
            game._spawn_enemy_group()
        randint.assert_called_once_with(1, 3)
        self.assertEqual(game.spawn_enemy.call_count, 3)

        game.spawn_enemy.reset_mock()
        game.elapsed = 180
        with patch("rene_game.game.random.randint", return_value=5) as randint:
            game._spawn_enemy_group()
        randint.assert_called_once_with(1, 5)
        self.assertEqual(game.spawn_enemy.call_count, 5)

    def test_spawned_groups_do_not_overlap_each_other_or_previous_groups(self):
        class FakeEnemy:
            WIDTH = 64
            HEIGHT = 76

            def __init__(self, x, ground_y):
                self.rect = pygame.Rect(
                    x,
                    ground_y - self.HEIGHT,
                    self.WIDTH,
                    self.HEIGHT,
                )
                self.alive = True

        game = Game.__new__(Game)
        game.elapsed = 30
        game.difficulty = "Normal"
        game.enemies = []
        game.attack_speed_powerup = None
        game.attack_speed_powerup_pending = False
        game.health_powerup_images = [pygame.Surface((64, 64), pygame.SRCALPHA)]

        with patch("rene_game.game.Enemy", FakeEnemy):
            with patch("rene_game.game.random.choice", return_value=FakeEnemy):
                with patch("rene_game.game.random.random", return_value=1.0):
                    with patch("rene_game.game.random.randint", return_value=3):
                        game._spawn_enemy_group()
                    with patch("rene_game.game.random.randint", return_value=2):
                        game._spawn_enemy_group()

        self.assertEqual(len(game.enemies), 5)
        for index, enemy in enumerate(game.enemies):
            for other in game.enemies[index + 1:]:
                self.assertFalse(enemy.rect.colliderect(other.rect))

    def test_spawn_enemy_selects_schoolboy_and_applies_difficulty(self):
        game = Game.__new__(Game)
        game.difficulty = "Hard"
        game.enemies = []
        game.health_powerup_images = [pygame.Surface((64, 64), pygame.SRCALPHA)]

        with patch("rene_game.game.random.choice", return_value=SchoolboyEnemy):
            with patch("rene_game.game.random.random", return_value=1.0):
                with patch.object(SchoolboyEnemy, "_load_animations"):
                    game.spawn_enemy(500)

        enemy = game.enemies[0]
        self.assertIsInstance(enemy, SchoolboyEnemy)
        self.assertEqual(enemy.rect.x, 500)
        self.assertEqual(enemy.max_hp, 2)
        self.assertEqual(enemy.speed, 125)
        self.assertEqual(enemy.damage, 12)

    def test_heart_powerup_has_ten_percent_spawn_chance_and_heals_up_to_max(self):
        game = Game.__new__(Game)
        game.difficulty = "Normal"
        game.enemies = []
        game.health_powerups = []
        game.health_powerup_images = [pygame.Surface((64, 64), pygame.SRCALPHA)]

        game.attack_speed_powerup = None
        game.attack_speed_powerup_pending = True
        game.attack_speed_powerup_image = pygame.Surface(
            (64, 64),
            pygame.SRCALPHA,
        )
        game.player = Mock()
        game.player.rect = pygame.Rect(145, 354, Player.WIDTH, Player.HEIGHT)

        with patch("rene_game.game.random.choice", return_value=Enemy):
            with patch("rene_game.game.random.random", return_value=0.09):
                with patch.object(Enemy, "_load_animations"):
                    game.spawn_enemy(500)

        self.assertEqual(len(game.health_powerups), 1)
        heart = game.health_powerups[0]
        self.assertIs(heart.carrier, game.enemies[0])
        game._attach_pending_attack_speed_powerup()
        self.assertFalse(heart.rect.colliderect(game.enemies[0].rect))
        self.assertFalse(
            game.attack_speed_powerup.rect.colliderect(game.enemies[0].rect)
        )
        self.assertFalse(
            heart.rect.colliderect(game.attack_speed_powerup.rect)
        )

        game.player.alive = True
        game.player.health = 60
        heart.carrier.alive = False
        heart.update(game.player, 0)
        game.player.rect = heart.rect.copy()
        game._update_health_powerups(0)

        self.assertEqual(game.player.health, 80)
        self.assertEqual(game.health_powerups, [])

        with patch("rene_game.game.random.choice", return_value=Enemy):
            with patch("rene_game.game.random.random", return_value=0.09):
                with patch.object(Enemy, "_load_animations"):
                    game.spawn_enemy(500)
        capped_heart = game.health_powerups[0]
        capped_heart.carrier.alive = False
        capped_heart.update(game.player, 0)
        game.player.health = 90
        game.player.rect = capped_heart.rect.copy()
        game._update_health_powerups(0)
        self.assertEqual(game.player.health, 100)

        with patch("rene_game.game.random.choice", return_value=Enemy):
            with patch("rene_game.game.random.random", return_value=0.1):
                with patch.object(Enemy, "_load_animations"):
                    game.spawn_enemy(500)
        self.assertEqual(game.health_powerups, [])

    def test_melee_kill_awards_50_points(self):
        game = self.make_game()
        killed_enemy = Mock(alive=False)
        game.player = Mock()
        game.player.attack.return_value = ("melee", [killed_enemy])
        game.enemies = [killed_enemy]
        game.attack_sound = Mock()
        game.score = 0

        game.attack()

        self.assertEqual(game.score, 50)

    def test_basketball_impact_reduces_target_hp(self):
        target = Enemy.__new__(Enemy)
        target.rect = pygame.Rect(100, 0, Enemy.WIDTH, Enemy.HEIGHT)
        target.hp = 2
        target.flash_timer = 0.0
        target.alive = True

        ball = Basketball.__new__(Basketball)
        ball.x = 16.0
        ball.y = 38.0
        ball.target = target
        ball.direction = 1
        ball.speed = 560
        ball.rect = pygame.Rect(0, 22, 32, 32)
        ball.animation_time = 0.0
        ball.impacting = False
        ball.impact_timer = 0.0
        ball.alive = True

        ball.update(0.3)

        self.assertEqual(target.hp, 1)

    def test_attack_speed_powerup_triggers_follows_drops_and_collects(self):
        game = self.make_game()
        carrier = Enemy.__new__(Enemy)
        carrier.rect = pygame.Rect(500, 354, Enemy.WIDTH, Enemy.HEIGHT)
        carrier.alive = True
        game.enemies = [carrier]
        game.player = Mock()
        game.player.rect = pygame.Rect(145, 354, Player.WIDTH, Player.HEIGHT)
        game.player.attack_speed_multiplier = 1.0
        game.attack_speed_powerup_image = pygame.Surface(
            (64, 64),
            pygame.SRCALPHA,
        )

        for _ in range(9):
            game._register_enemy_kill(object())
        self.assertIsNone(game.attack_speed_powerup)

        game._register_enemy_kill(object())
        powerup = game.attack_speed_powerup
        self.assertIsNotNone(powerup)
        self.assertIs(powerup.carrier, carrier)

        game.player.rect = powerup.rect.copy()
        game._update_attack_speed_powerup(0)
        self.assertEqual(game.player.attack_speed_multiplier, 1.0)
        self.assertIsNotNone(game.attack_speed_powerup)

        carrier.rect.x += 30
        powerup.update(game.player, 0)
        self.assertEqual(powerup.rect.centerx, carrier.rect.centerx)

        carrier.alive = False
        powerup.update(game.player, 0)
        self.assertIsNone(powerup.carrier)
        self.assertEqual(powerup.rect.bottom, 430)

        dropped_x = powerup.rect.centerx
        powerup.update(game.player, 0.5)
        self.assertLess(powerup.rect.centerx, dropped_x)

        game.player.rect = powerup.rect.copy()
        game._update_attack_speed_powerup(0)
        self.assertIsNone(game.attack_speed_powerup)
        self.assertEqual(game.player.attack_speed_multiplier, 2.0)

    def test_powerup_waits_for_an_enemy_if_none_are_alive_at_tenth_kill(self):
        game = self.make_game()
        game.player = Mock()
        game.player.rect = pygame.Rect(145, 354, Player.WIDTH, Player.HEIGHT)
        game.attack_speed_powerup_image = pygame.Surface(
            (64, 64),
            pygame.SRCALPHA,
        )

        for _ in range(10):
            game._register_enemy_kill(object())

        self.assertTrue(game.attack_speed_powerup_pending)
        self.assertIsNone(game.attack_speed_powerup)

        carrier = Enemy.__new__(Enemy)
        carrier.rect = pygame.Rect(500, 354, Enemy.WIDTH, Enemy.HEIGHT)
        carrier.alive = True
        game.enemies = [carrier]
        game._attach_pending_attack_speed_powerup()

        self.assertIs(game.attack_speed_powerup.carrier, carrier)
        self.assertFalse(game.attack_speed_powerup_pending)

    def test_double_attack_speed_halves_melee_cooldown(self):
        player = Player.__new__(Player)
        player.rect = pygame.Rect(145, 354, Player.WIDTH, Player.HEIGHT)
        player.attack_cooldown = 0.0
        player.alive = True
        player.attack_speed_multiplier = 2.0

        enemy = Enemy.__new__(Enemy)
        enemy.rect = pygame.Rect(200, 354, Enemy.WIDTH, Enemy.HEIGHT)
        enemy.hp = 2
        enemy.flash_timer = 0.0
        enemy.alive = True

        Player.attack(player, [enemy])

        self.assertAlmostEqual(player.attack_cooldown, 0.19)

        player.attack_cooldown = 0.0
        distant_enemy = Enemy.__new__(Enemy)
        distant_enemy.rect = pygame.Rect(500, 354, Enemy.WIDTH, Enemy.HEIGHT)
        distant_enemy.alive = True
        attack_type, _ = Player.attack(player, [distant_enemy])

        self.assertEqual(attack_type, "ranged")
        self.assertAlmostEqual(player.attack_cooldown, 0.36)

    def test_attack_plays_when_there_are_no_enemies(self):
        game = self.make_game()
        player = Player.__new__(Player)
        player.rect = pygame.Rect(145, 354, Player.WIDTH, Player.HEIGHT)
        player.attack_cooldown = 0.0
        player.alive = True
        player.attack_speed_multiplier = 1.0
        player.attack_direction = 1
        game.player = player
        game.attack_sound = Mock()
        game.balls = []

        game.attack()

        self.assertEqual(player.animation_state, "melee_attack")
        self.assertAlmostEqual(player.attack_cooldown, 0.38)
        game.attack_sound.play.assert_called_once_with()
        self.assertEqual(game.balls, [])

    def test_endless_mode_does_not_end_after_two_minutes(self):
        class NoKeys:
            def __getitem__(self, key):
                return False

        game = self.make_game()
        game.scene = "playing"
        game.game_over = False
        game.elapsed = 119.99
        game.spawn_timer = 10
        game.world_offset = 0
        game.background_image = Mock()
        game.background_image.get_width.return_value = 1000
        game.player = Mock(alive=True)
        game.balls = []

        with patch("rene_game.game.pygame.key.get_pressed", return_value=NoKeys()):
            game.update(0.02)

        self.assertFalse(game.won)
        self.assertFalse(game.game_over)

    def test_endless_bosses_spawn_at_score_thresholds_once(self):
        game = self.make_game()
        game.attack_speed_powerup = object()
        game.score = 950

        with patch.object(LeBronMiniBoss, "_load_animations"):
            game._register_enemy_kill(Enemy.__new__(Enemy))

        self.assertEqual(game.score, 1000)
        self.assertIsInstance(game.boss, LeBronMiniBoss)
        self.assertTrue(game.endless_mini_boss_spawned)
        self.assertFalse(game.endless_final_boss_spawned)
        self.assertFalse(game._should_spawn_regular_enemies())

        mini_boss = game.boss
        game.score = 2950
        game._register_enemy_kill(Enemy.__new__(Enemy))
        self.assertEqual(game.score, 3000)
        self.assertIs(game.boss, mini_boss)
        self.assertFalse(game.endless_final_boss_spawned)

        mini_boss.alive = False
        with patch.object(WaterMonarchFinalBoss, "_load_animations"):
            game._register_enemy_kill(mini_boss)

        self.assertIsInstance(game.boss, WaterMonarchFinalBoss)
        self.assertEqual(game.score, 3050)
        self.assertTrue(game.endless_final_boss_spawned)
        self.assertFalse(game._should_spawn_regular_enemies())

        final_boss = game.boss
        final_boss.alive = False
        game.score = 5000
        game._register_enemy_kill(Enemy.__new__(Enemy))
        self.assertIs(game.boss, final_boss)
        self.assertTrue(game._should_spawn_regular_enemies())

    def test_progress_bar_tracks_kills_and_boss_health(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_PROGRESS
        game.regular_kills = 5
        self.assertEqual(game._progress_bar_state(), (1 / 6, "ENEMIES 5/10"))

        mini_boss = Boss.__new__(Boss)
        mini_boss.hp = 5
        mini_boss.max_hp = 10
        game.progress_stage = "mini_boss"
        game.boss = mini_boss
        progress, label = game._progress_bar_state()
        self.assertEqual(progress, 0.5)
        self.assertEqual(label, "MINI-BOSS 5/10 HP")

        final_boss = Boss.__new__(Boss)
        final_boss.hp = 10
        final_boss.max_hp = 20
        game.progress_stage = "final_boss"
        game.boss = final_boss
        progress, label = game._progress_bar_state()
        self.assertAlmostEqual(progress, 5 / 6)
        self.assertEqual(label, "FINAL BOSS 10/20 HP")

        game.won = True
        self.assertEqual(game._progress_bar_state(), (1.0, "WINNER!"))

    def test_final_boss_defeat_wins_progress_mode(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_PROGRESS
        game.progress_stage = "final_boss"
        game._record_score = Mock()
        final_boss = Boss.__new__(Boss)
        final_boss.boss_type = "final"

        game._register_enemy_kill(final_boss)

        self.assertTrue(game.won)
        self.assertTrue(game.game_over)
        self.assertEqual(game.progress_stage, "complete")
        game._record_score.assert_called_once_with()

    def test_tenth_regular_kill_spawns_mini_boss_then_final_boss(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_PROGRESS
        game.regular_kills = 9
        game._spawn_boss = Mock()

        game._register_enemy_kill(Enemy.__new__(Enemy))

        self.assertEqual(game.progress_stage, "mini_boss")
        game._spawn_boss.assert_called_once_with("mini")

        game._spawn_boss.reset_mock()
        mini_boss = Boss.__new__(Boss)
        mini_boss.boss_type = "mini"
        game._register_enemy_kill(mini_boss)

        self.assertEqual(game.progress_stage, "final_boss")
        game._spawn_boss.assert_called_once_with("final")

    def test_boss_has_configured_health(self):
        with patch.object(Boss, "_load_animations"):
            boss = Boss(500, 430, "mini", 10)

        self.assertEqual(boss.max_hp, 10)
        self.assertEqual(boss.rect.size, (96, 114))
        boss.alive = True
        boss.flash_timer = 0.0
        for _ in range(10):
            boss.hit()

        self.assertEqual(boss.hp, 0)
        self.assertFalse(boss.alive)

    def test_lebron_is_used_for_mini_boss_only(self):
        game = Game.__new__(Game)
        game.difficulty = "Normal"
        game.enemies = []
        game.attack_speed_powerup_pending = False
        game.attack_speed_powerup = None

        with patch.object(LeBronMiniBoss, "_load_animations"):
            game._spawn_boss("mini")

        self.assertIsInstance(game.boss, LeBronMiniBoss)
        self.assertEqual(game.boss.boss_type, "mini")
        self.assertEqual(game.boss.max_hp, 10)

        game.enemies.clear()
        with patch.object(WaterMonarchFinalBoss, "_load_animations"):
            game._spawn_boss("final")

        self.assertIsInstance(game.boss, WaterMonarchFinalBoss)
        self.assertEqual(game.boss.boss_type, "final")
        self.assertEqual(game.boss.max_hp, 20)

    def test_mode_selection_starts_progress_mode(self):
        game = Game.__new__(Game)
        game.scene = "mode_select"
        game.start_new_game = Mock()
        choose_progress = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2)

        with patch("rene_game.game.pygame.event.get", return_value=[choose_progress]):
            self.assertTrue(game.handle_events())

        game.start_new_game.assert_called_once_with(GAME_MODE_PROGRESS)

    def test_starting_either_mode_loops_background_music(self):
        for mode in (GAME_MODE_ENDLESS, GAME_MODE_PROGRESS):
            with self.subTest(mode=mode):
                game = Game.__new__(Game)
                game.game_mode = GAME_MODE_ENDLESS
                game.reset = Mock()

                with patch(
                    "rene_game.game.pygame.mixer.music.get_busy",
                    return_value=False,
                ):
                    with patch("rene_game.game.pygame.mixer.music.play") as play_music:
                        game.start_new_game(mode)

                self.assertEqual(game.scene, "playing")
                game.reset.assert_called_once_with()
                play_music.assert_called_once_with(-1)

    def test_new_game_menu_selection_starts_background_music(self):
        game = Game.__new__(Game)
        game.scene = "menu"
        game.main_menu_buttons = {
            "new_game": pygame.Rect(10, 10, 100, 50),
        }
        game._start_background_music = Mock()
        click_new_game = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=(20, 20),
        )

        with patch("rene_game.game.pygame.event.get", return_value=[click_new_game]):
            self.assertTrue(game.handle_events())

        self.assertEqual(game.scene, "mode_select")
        game._start_background_music.assert_called_once_with()

    def test_hud_progress_label_uses_progress_mode_stage(self):
        class RecordingFont:
            def __init__(self):
                self.labels = []

            def render(self, text, *args):
                self.labels.append(text)
                return pygame.Surface((max(1, len(text) * 8), 20), pygame.SRCALPHA)

        game = self.make_game()
        game.game_mode = GAME_MODE_PROGRESS
        game.regular_kills = 5
        game.screen = pygame.Surface((960, 540))
        game.player = Mock(health=100, attack_speed_multiplier=1.0)
        game.font = RecordingFont()
        game.small_font = RecordingFont()

        game.draw_ui()

        self.assertIn("ENEMIES 5/10", game.small_font.labels)

    def test_basketball_kill_awards_50_points(self):
        class KilledBall:
            alive = True
            target = object()

            def update(self, dt):
                self.alive = False
                return True

        class NoKeys:
            def __getitem__(self, key):
                return False

        game = self.make_game()
        game.scene = "playing"
        game.game_over = False
        game.elapsed = 0
        game.world_offset = 0
        game.background_image = Mock()
        game.background_image.get_width.return_value = 1000
        game.player = Mock(alive=True)
        game.enemies = []
        game.balls = [KilledBall()]
        game.spawn_timer = 10
        game.score = 0

        with patch("rene_game.game.pygame.key.get_pressed", return_value=NoKeys()):
            game.update(0)

        self.assertEqual(game.score, 50)


if __name__ == "__main__":
    unittest.main()
