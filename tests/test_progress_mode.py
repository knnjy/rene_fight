import unittest
from unittest.mock import Mock, patch

import pygame
from rene_game.entities import (
    Basketball,
    Boss,
    CoachPhaseOneBoss,
    CoachProjectile,
    Enemy,
    LeBronMiniBoss,
    Player,
    SchoolboyEnemy,
    WaterMonarchFinalBoss,
)
from rene_game.game import GAME_MODE_ENDLESS, GAME_MODE_STORY, Game
from rene_game.settings import GROUND_Y


class StoryModeTests(unittest.TestCase):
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
        game.story_round = 1
        game.story_enemies_spawned = 0
        game.story_enemies_killed = 0
        game.story_spawn_timer = 0.0
        game.stage_clear_timer = 0.0
        game.coach_projectiles = []
        game.balls = []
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

    def test_story_bar_tracks_round_kills_and_coach_health(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_STORY
        game.story_round = 2
        game.story_enemies_killed = 3
        progress, label = game._story_bar_state()
        self.assertAlmostEqual(progress, 3 / 7)
        self.assertEqual(label, "ROUND 1.2 ENEMIES 3/7")

        coach = Boss.__new__(Boss)
        coach.hp = 50
        coach.max_hp = 100
        game.story_round = 5
        game.boss = coach
        progress, label = game._story_bar_state()
        self.assertEqual(progress, 0.5)
        self.assertEqual(label, "ROUND 1.5 COACH 50/100 HP")

        game.won = True
        self.assertEqual(game._story_bar_state(), (1.0, "LEVEL 1 COMPLETE"))

    def test_coach_defeat_completes_story_level_one(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_STORY
        game.story_round = 5
        game._record_score = Mock()
        coach = Boss.__new__(Boss)
        coach.boss_type = "coach"

        with patch("rene_game.game.pygame.mixer.music.stop"):
            game._register_enemy_kill(coach)

        self.assertTrue(game.won)
        self.assertTrue(game.game_over)
        self.assertEqual(game.scene, "story_complete")
        game._record_score.assert_called_once_with()

    def test_round_kills_do_not_trigger_boss_before_round_five(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_STORY
        game.story_round = 4
        game._spawn_boss = Mock()

        game._register_enemy_kill(Enemy.__new__(Enemy))

        self.assertEqual(game.story_enemies_killed, 1)
        game._spawn_boss.assert_not_called()

    def test_story_round_five_spawns_coach_boss(self):
        game = Game.__new__(Game)
        game.difficulty = "Normal"
        game.enemies = []
        game.balls = []
        game.attack_speed_powerup_pending = False
        game.attack_speed_powerup = None
        game.coach_projectiles = []

        with patch.object(CoachPhaseOneBoss, "_load_animations"):
            game._begin_story_round(5)

        self.assertIsInstance(game.boss, CoachPhaseOneBoss)
        self.assertEqual(game.boss.boss_type, "coach")
        self.assertEqual(game.boss.max_hp, 100)
        self.assertEqual(game.boss.speed, CoachPhaseOneBoss.FOLLOW_SPEED)

    def test_story_round_clear_requires_all_spawned_enemies_to_be_defeated(self):
        game = self.make_game()
        game.game_mode = GAME_MODE_STORY
        game.story_round = 1
        game.story_enemies_spawned = 5
        game.story_enemies_killed = 4
        game.scene = "playing"

        with patch("rene_game.game.pygame.mixer.music.stop") as stop_music:
            game._check_story_round_clear()
        self.assertEqual(game.scene, "playing")
        stop_music.assert_not_called()

        game.story_enemies_killed = 5
        with patch("rene_game.game.pygame.mixer.music.stop") as stop_music:
            game._check_story_round_clear()
        stop_music.assert_called_once_with()
        self.assertEqual(game.scene, "stage_clear")
        self.assertEqual(game.stage_clear_timer, 3.0)

    def test_story_round_clear_auto_advances_after_brief_intermission(self):
        game = Game.__new__(Game)
        game.scene = "stage_clear"
        game.stage_clear_timer = 3.0
        game._advance_story_round = Mock()

        game.update(2.8)
        game._advance_story_round.assert_not_called()
        game.update(0.3)
        game._advance_story_round.assert_called_once_with()

    def test_coach_arena_does_not_scroll_but_regular_story_rounds_do(self):
        game = Game.__new__(Game)
        game.scene = "playing"
        game.game_over = False
        game.game_mode = GAME_MODE_STORY
        game.story_round = 5
        game.elapsed = 0
        game.world_offset = 0
        game.background_image = pygame.Surface((300, 200))
        game.player = Mock()
        game.player.alive = True
        game.enemies = []
        game.coach_projectiles = []
        game.balls = []
        game.attack_speed_powerup = None
        game.health_powerups = []
        game._update_story_spawns = Mock()
        game._update_attack_speed_powerup = Mock()
        game._update_health_powerups = Mock()
        game._check_story_round_clear = Mock()

        with patch("rene_game.game.pygame.key.get_pressed", return_value=[0] * 512):
            game.update(1.0)
        self.assertEqual(game.world_offset, 0)

        game.story_round = 4
        with patch("rene_game.game.pygame.key.get_pressed", return_value=[0] * 512):
            game.update(1.0)
        self.assertNotEqual(game.world_offset, 0)

    def test_coach_ranged_skill_fires_every_one_and_a_half_seconds_without_contact_damage(self):
        with patch.object(CoachPhaseOneBoss, "_load_animations"):
            coach = CoachPhaseOneBoss(200, 300, "coach", 100)
        coach.skill_timer = 0.1
        player = Mock(rect=pygame.Rect(190, 100, 46, 76))
        damage_player = Mock()

        self.assertTrue(coach.update(0.1, player, damage_player))
        self.assertFalse(coach.update(1.49, player, damage_player))
        self.assertTrue(coach.update(0.02, player, damage_player))

        damage_player.assert_not_called()
        self.assertEqual(coach.animation_state, "skill")
        self.assertEqual(coach.skill_timer, CoachPhaseOneBoss.SKILL_INTERVAL)

    def test_coach_follows_slowly_in_both_directions_and_faces_player(self):
        with patch.object(CoachPhaseOneBoss, "_load_animations"):
            coach = CoachPhaseOneBoss(700, 300, "coach", 100)
        coach.skill_timer = 10.0
        player = Mock(rect=pygame.Rect(0, 100, 46, 76))

        coach.update(1.0, player, Mock())

        self.assertEqual(coach.rect.x, 700 - CoachPhaseOneBoss.FOLLOW_SPEED)
        self.assertEqual(coach.facing_direction, -1)
        self.assertTrue(coach._should_flip_horizontally())

        player.rect.x = 900
        coach.update(1.0, player, Mock())

        self.assertEqual(coach.rect.x, 700)
        self.assertEqual(coach.facing_direction, 1)
        self.assertFalse(coach._should_flip_horizontally())

    def test_player_jump_is_single_airborne_jump_and_lands_on_ground(self):
        with patch.object(Player, "_load_animations"):
            player = Player(GROUND_Y)

        self.assertTrue(player.jump())
        self.assertFalse(player.jump())
        player.update(0.2)
        self.assertLess(player.rect.bottom, GROUND_Y)

        while player.is_jumping:
            player.update(0.02)

        self.assertEqual(player.rect.bottom, GROUND_Y)
        self.assertEqual(player.vertical_velocity, 0.0)
        self.assertTrue(player.jump())

    def test_space_jumps_and_on_screen_attack_button_still_attacks(self):
        game = Game.__new__(Game)
        game.scene = "playing"
        game.game_over = False
        game.player = Mock()
        game.attack = Mock()
        game.attack_button_rect = pygame.Rect(700, 400, 140, 60)
        space_event = pygame.event.Event(
            pygame.KEYDOWN,
            key=pygame.K_SPACE,
        )

        with patch("rene_game.game.pygame.event.get", return_value=[space_event]):
            game.handle_events()

        game.player.jump.assert_called_once_with()
        game.attack.assert_not_called()

        attack_click = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=game.attack_button_rect.center,
        )
        with patch("rene_game.game.pygame.event.get", return_value=[attack_click]):
            game.handle_events()

        game.attack.assert_called_once_with()

    def test_coach_projectile_deals_damage_on_collision(self):
        old_image = CoachProjectile._image
        CoachProjectile._image = pygame.Surface((72, 46), pygame.SRCALPHA)
        try:
            projectile = CoachProjectile(100, 100, -1, 8)
            player = Mock()
            player.rect = pygame.Rect(90, 85, 20, 30)

            projectile.update(0.01, player)

            player.take_damage.assert_called_once_with(8)
            self.assertFalse(projectile.alive)
        finally:
            CoachProjectile._image = old_image

    def test_story_round_spawning_caps_group_at_remaining_enemy_count(self):
        game = Game.__new__(Game)
        game.story_round = 1
        game.story_enemies_spawned = 4
        game.enemies = []
        game.spawn_enemy = Mock()
        game._attach_pending_attack_speed_powerup = Mock()

        with patch("rene_game.game.random.randint", return_value=1) as randint:
            game._spawn_story_enemy_group()

        randint.assert_called_once_with(1, 1)
        self.assertEqual(game.story_enemies_spawned, 5)
        game.spawn_enemy.assert_called_once()

    def test_story_rounds_spawn_the_configured_enemy_counts(self):
        for round_number, target_count in enumerate((5, 7, 10, 15), start=1):
            with self.subTest(round_number=round_number):
                game = Game.__new__(Game)
                game.story_round = round_number
                game.story_enemies_spawned = 0
                game.enemies = []
                game.spawn_enemy = Mock()
                game._attach_pending_attack_speed_powerup = Mock()

                with patch(
                    "rene_game.game.random.randint",
                    side_effect=lambda _low, high: high,
                ):
                    while game.story_enemies_spawned < target_count:
                        game._spawn_story_enemy_group()

                self.assertEqual(game.story_enemies_spawned, target_count)
                self.assertEqual(game.spawn_enemy.call_count, target_count)

    def test_next_story_round_advances_through_round_five(self):
        game = self.make_game()
        game.story_round = 4
        game._begin_story_round = Mock()

        with patch(
            "rene_game.game.pygame.mixer.music.get_busy",
            return_value=False,
        ):
            with patch("rene_game.game.pygame.mixer.music.play") as play_music:
                game._advance_story_round()

        game._begin_story_round.assert_called_once_with(5)
        self.assertEqual(game.scene, "playing")
        play_music.assert_called_once_with(-1)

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

    def test_mode_selection_opens_story_intro(self):
        game = Game.__new__(Game)
        game.scene = "mode_select"
        game._open_story_intro = Mock()
        choose_story = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2)

        with patch("rene_game.game.pygame.event.get", return_value=[choose_story]):
            self.assertTrue(game.handle_events())

        game._open_story_intro.assert_called_once_with()

    def test_opening_story_intro_stops_music_and_starts_at_first_panel(self):
        game = Game.__new__(Game)

        with patch("rene_game.game.pygame.mixer.music.stop") as stop_music:
            game._open_story_intro()

        self.assertEqual(game.game_mode, GAME_MODE_STORY)
        self.assertEqual(game.story_intro_index, 0)
        self.assertEqual(game.scene, "story_intro")
        stop_music.assert_called_once_with()

    def test_story_intro_reveals_four_images_before_continuing(self):
        game = Game.__new__(Game)
        game.story_intro_panels = [pygame.Surface((10, 10)) for _ in range(4)]
        game.story_intro_index = 0
        game.start_new_game = Mock()

        for expected_index in range(1, 4):
            game._advance_story_intro()
            self.assertEqual(game.story_intro_index, expected_index)
            game.start_new_game.assert_not_called()

        game._advance_story_intro()
        game.start_new_game.assert_called_once_with(GAME_MODE_STORY)

    def test_starting_either_mode_loops_background_music(self):
        for mode in (GAME_MODE_ENDLESS, GAME_MODE_STORY):
            with self.subTest(mode=mode):
                game = Game.__new__(Game)
                game.game_mode = GAME_MODE_ENDLESS
                game.reset = Mock()
                game._begin_story_round = Mock()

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

    def test_hud_story_label_uses_current_round(self):
        class RecordingFont:
            def __init__(self):
                self.labels = []

            def render(self, text, *args):
                self.labels.append(text)
                return pygame.Surface((max(1, len(text) * 8), 20), pygame.SRCALPHA)

        game = self.make_game()
        game.game_mode = GAME_MODE_STORY
        game.story_round = 1
        game.story_enemies_killed = 3
        game.screen = pygame.Surface((960, 540))
        game.player = Mock(health=100, attack_speed_multiplier=1.0)
        game.font = RecordingFont()
        game.small_font = RecordingFont()

        game.draw_ui()

        self.assertIn("ROUND 1.1 ENEMIES 3/5", game.small_font.labels)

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
