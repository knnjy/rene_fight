import math
import os
import pygame
from .settings import *


class Basketball:
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "rene",
    )
    _frames = None

    def __init__(self, x, y, target, direction):
        self.x = float(x)
        self.y = float(y)
        self.target = target
        self.direction = direction
        self.speed = 560
        self.rect = pygame.Rect(0, 0, 32, 32)
        self.rect.center = (round(self.x), round(self.y))
        self.animation_time = 0.0
        self.impacting = False
        self.impact_timer = 0.0
        self.alive = True
        self._load_frames()

    @classmethod
    def _load_frames(cls):
        if cls._frames is not None:
            return

        cls._frames = []
        for index in range(1, 7):
            path = os.path.join(cls.ANIMATION_ROOT, f"ball_{index:02d}.png")
            image = pygame.image.load(path).convert_alpha()
            cls._frames.append(pygame.transform.scale2x(image))

    def update(self, dt):
        if self.impacting:
            self.impact_timer = max(0.0, self.impact_timer - dt)
            if self.impact_timer == 0.0:
                self.alive = False
            return False

        if not self.target.alive:
            self.alive = False
            return False

        self.animation_time += dt
        target_x, target_y = self.target.rect.center
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.hypot(dx, dy)
        travel_distance = self.speed * dt
        if distance <= travel_distance or self.rect.colliderect(self.target.rect):
            self.x = float(target_x)
            self.y = float(target_y)
            self.rect.center = (target_x, target_y)
            self.target.hit()
            self.impacting = True
            self.impact_timer = 0.18
            return not self.target.alive

        self.x += dx / distance * travel_distance
        self.y += dy / distance * travel_distance
        self.rect.center = (round(self.x), round(self.y))
        return False

    def draw(self, surface):
        if self.impacting:
            image = self._frames[-1]
        else:
            frame_count = len(self._frames) - 1
            frame_index = int(self.animation_time * 16) % frame_count
            image = self._frames[frame_index]
        image = pygame.transform.flip(image, self.direction < 0, False)
        surface.blit(image, image.get_rect(center=self.rect.center))


class CoachProjectile:
    IMAGE_PATH = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "Coach_phase_1_calm",
        "long_range_projectile_01.png",
    )
    SPEED = 460
    _image = None

    def __init__(self, x, y, direction, damage):
        if self.__class__._image is None:
            image = pygame.image.load(self.IMAGE_PATH).convert_alpha()
            self.__class__._image = pygame.transform.smoothscale(image, (72, 46))
        self.image = self.__class__._image
        self.rect = self.image.get_rect(center=(round(x), round(y)))
        self.direction = direction
        self.damage = damage
        self.alive = True

    def update(self, dt, player):
        self.rect.x += round(self.direction * self.SPEED * dt)
        if self.rect.colliderect(player.rect):
            player.take_damage(self.damage)
            self.alive = False
        elif self.rect.right < 0 or self.rect.left > WIDTH:
            self.alive = False

    def draw(self, surface):
        image = pygame.transform.flip(self.image, self.direction < 0, False)
        surface.blit(image, image.get_rect(center=self.rect.center))


class Enemy:
    WIDTH = 64
    HEIGHT = 76
    SPRITE_SCALE = 1.0
    FLIP_HORIZONTALLY = True
    ANIMATION_PREFIX = "pacquiao"
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "pacquiao",
    )
    _idle_frames = None
    _attack_frames = None

    def __init__(self, x, ground_y):
        self.rect = pygame.Rect(x, ground_y - self.HEIGHT, self.WIDTH, self.HEIGHT)
        self.max_hp = 2
        self.hp = self.max_hp
        self.speed = 95
        self.damage = 8
        self.attack_timer = 0.0
        self.flash_timer = 0.0
        self.alive = True
        self.animation_time = 0.0
        self.animation_state_time = 0.0
        self.animation_state = "idle"
        self.animation_timer = 0.0
        self._load_animations()

    @classmethod
    def _load_animations(cls):
        if cls._idle_frames is not None:
            return

        def load_frames(state, count):
            frames = []
            for index in range(1, count + 1):
                filename = f"{cls.ANIMATION_PREFIX}_{state}_{index:02d}.png"
                path = os.path.join(cls.ANIMATION_ROOT, filename)
                image = pygame.image.load(path).convert_alpha()
                frames.append(pygame.transform.scale2x(image))
            return frames

        cls._idle_frames = load_frames("idle", 6)
        cls._attack_frames = load_frames("attack", 8)

    def update(self, dt, player, damage_player):
        self._update_animation(dt)
        distance = self.rect.left - player.rect.right

        if distance > 7:
            self.rect.x -= int(self.speed * dt)
        else:
            self.attack_timer -= dt
            if self.attack_timer <= 0:
                damage_player(self.damage)
                self.attack_timer = 1.15
                self.animation_state = "punch"
                self.animation_timer = 0.80
                self.animation_state_time = 0.0

    def _update_animation(self, dt):
        self.flash_timer = max(0, self.flash_timer - dt)
        self.animation_time += dt
        self.animation_state_time += dt
        self.animation_timer = max(0.0, self.animation_timer - dt)
        if self.animation_timer == 0.0:
            if self.animation_state != "idle":
                self.animation_state_time = 0.0
            self.animation_state = "idle"

    def _should_flip_horizontally(self):
        return self.FLIP_HORIZONTALLY

    def hit(self):
        self.hp -= 1
        self.flash_timer = 0.18
        if self.hp <= 0:
            self.alive = False

    def draw(self, surface):
        frames, fps, frame_time = self._draw_animation()

        frame_index = int(frame_time * fps) % len(frames)
        image = pygame.transform.flip(
            frames[frame_index],
            self._should_flip_horizontally(),
            False,
        )
        if self.SPRITE_SCALE != 1.0:
            image = pygame.transform.scale(
                image,
                (
                    round(image.get_width() * self.SPRITE_SCALE),
                    round(image.get_height() * self.SPRITE_SCALE),
                ),
            )
        if self.flash_timer > 0:
            image = image.copy()
            image.fill((255, 40, 40), special_flags=pygame.BLEND_RGB_MULT)
        surface.blit(image, image.get_rect(midbottom=(self.rect.centerx, self.rect.bottom)))

        if self.max_hp > 2:
            bar_width = max(self.rect.width, 120)
            bar_rect = pygame.Rect(
                self.rect.centerx - bar_width // 2,
                self.rect.top - 17,
                bar_width,
                10,
            )
            pygame.draw.rect(surface, (55, 55, 65), bar_rect, border_radius=4)
            fill_width = round((bar_width - 4) * self.hp / self.max_hp)
            if fill_width:
                pygame.draw.rect(
                    surface,
                    RED,
                    (bar_rect.x + 2, bar_rect.y + 2, fill_width, bar_rect.height - 4),
                    border_radius=3,
                )
            pygame.draw.rect(surface, WHITE, bar_rect, 1, border_radius=4)
        else:
            for i in range(2):
                c = YELLOW if i < self.hp else (75, 75, 75)
                pygame.draw.circle(surface, c, (self.rect.centerx - 7 + i * 14, self.rect.y - 9), 4)

    def _draw_animation(self):
        if self.animation_state == "punch":
            return self._attack_frames, 10, self.animation_state_time
        return self._idle_frames, 8, self.animation_time


class SchoolboyEnemy(Enemy):
    ANIMATION_PREFIX = "schoolboy"
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "student boy",
    )
    _idle_frames = None
    _walk_frames = None
    _attack_frames = None

    def __init__(self, x, ground_y):
        self.is_walking = False
        super().__init__(x, ground_y)

    @classmethod
    def _load_animations(cls):
        if cls._idle_frames is not None:
            return

        def load_frames(state, count):
            frames = []
            for index in range(1, count + 1):
                filename = f"{cls.ANIMATION_PREFIX}_{state}_{index:02d}.png"
                path = os.path.join(cls.ANIMATION_ROOT, filename)
                image = pygame.image.load(path).convert_alpha()
                frames.append(pygame.transform.scale2x(image))
            return frames

        cls._idle_frames = load_frames("idle", 4)
        cls._walk_frames = load_frames("walk", 6)
        cls._attack_frames = load_frames("attack", 3)

    def update(self, dt, player, damage_player):
        self.is_walking = self.rect.left - player.rect.right > 7
        super().update(dt, player, damage_player)

    def _draw_animation(self):
        if self.animation_state == "punch":
            return self._attack_frames, 10, self.animation_state_time
        if self.is_walking:
            return self._walk_frames, 6, self.animation_time
        return self._idle_frames, 8, self.animation_time


class Boss(Enemy):
    WIDTH = 96
    HEIGHT = 114
    SPRITE_SCALE = 1.5

    def __init__(self, x, ground_y, boss_type, max_hp):
        super().__init__(x, ground_y)
        self.boss_type = boss_type
        self.max_hp = max_hp
        self.hp = max_hp


class LeBronMiniBoss(Boss):
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "boss",
        "lebron",
    )
    _idle_frames = None
    _walk_frames = None
    _attack_frames = None

    def __init__(self, x, ground_y, boss_type, max_hp):
        self.is_walking = False
        super().__init__(x, ground_y, boss_type, max_hp)

    @classmethod
    def _load_animations(cls):
        if cls._idle_frames is not None:
            return

        def load_frames(state, count):
            frames = []
            for index in range(1, count + 1):
                filename = f"{state}_{index:02d}.png"
                path = os.path.join(cls.ANIMATION_ROOT, filename)
                image = pygame.image.load(path).convert_alpha()
                frames.append(pygame.transform.scale2x(image))
            return frames

        cls._walk_frames = load_frames("walk", 5)
        cls._idle_frames = cls._walk_frames[:1]
        cls._attack_frames = load_frames("attack", 5)

    def update(self, dt, player, damage_player):
        self.is_walking = self.rect.left - player.rect.right > 7
        super().update(dt, player, damage_player)

    def _draw_animation(self):
        if self.animation_state == "punch":
            return self._attack_frames, 10, self.animation_state_time
        if self.is_walking:
            return self._walk_frames, 6, self.animation_time
        return self._idle_frames, 8, self.animation_time


class WaterMonarchFinalBoss(Boss):
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "boss",
        "finalboss",
    )
    FLIP_HORIZONTALLY = False
    _idle_frames = None
    _walk_left_frames = None
    _walk_right_frames = None
    _attack_frames = None

    def __init__(self, x, ground_y, boss_type, max_hp):
        self.is_walking = False
        self.facing_direction = -1
        super().__init__(x, ground_y, boss_type, max_hp)

    @classmethod
    def _load_animations(cls):
        if cls._idle_frames is not None:
            return

        def load_frames(animation, count):
            frames = []
            for index in range(1, count + 1):
                filename = os.path.join(
                    cls.ANIMATION_ROOT,
                    animation,
                    f"frame_{index:02d}.png",
                )
                image = pygame.image.load(filename).convert_alpha()
                frames.append(pygame.transform.scale2x(image))
            return frames

        cls._walk_left_frames = load_frames("walk_left", 6)
        cls._walk_right_frames = load_frames("walk_right", 6)
        cls._idle_frames = cls._walk_left_frames[:1]
        cls._attack_frames = load_frames("melee_attack", 3)

    def update(self, dt, player, damage_player):
        self.is_walking = self.rect.left - player.rect.right > 7
        self.facing_direction = (
            -1 if self.rect.centerx > player.rect.centerx else 1
        )
        super().update(dt, player, damage_player)

    def _draw_animation(self):
        if self.animation_state == "punch":
            return self._attack_frames, 10, self.animation_state_time
        walk_frames = (
            self._walk_left_frames
            if self.facing_direction < 0
            else self._walk_right_frames
        )
        if self.is_walking:
            return walk_frames, 6, self.animation_time
        return walk_frames[:1], 8, self.animation_time


class CoachPhaseOneBoss(Boss):
    WIDTH = 88
    HEIGHT = 112
    SPRITE_SCALE = 1.0
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "Coach_phase_1_calm",
    )
    _idle_frames = None
    _run_frames = None
    _attack_frames = None
    SKILL_INTERVAL = 1.5
    FOLLOW_DISTANCE = 160
    FOLLOW_SPEED = 55

    def __init__(self, x, ground_y, boss_type, max_hp):
        self.is_walking = False
        self.facing_direction = -1
        self.skill_timer = 0.75
        super().__init__(x, ground_y, boss_type, max_hp)
        self.speed = self.FOLLOW_SPEED

    @classmethod
    def _load_animations(cls):
        if cls._idle_frames is not None:
            return

        def load_raw_frames(state, count):
            frames = []
            for index in range(1, count + 1):
                path = os.path.join(
                    cls.ANIMATION_ROOT,
                    f"{state}_{index:02d}.png",
                )
                image = pygame.image.load(path).convert_alpha()
                frames.append(image)
            return frames

        animation_frames = {
            "idle": load_raw_frames("idle", 4),
            "run": load_raw_frames("run", 3),
            "attack": load_raw_frames("long_range_attack", 2),
        }
        canvas_width = max(
            image.get_width()
            for frames in animation_frames.values()
            for image in frames
        )
        canvas_height = max(
            image.get_height()
            for frames in animation_frames.values()
            for image in frames
        )

        def normalize_frames(frames):
            normalized_frames = []
            for image in frames:
                canvas = pygame.Surface(
                    (canvas_width, canvas_height),
                    pygame.SRCALPHA,
                )
                canvas.blit(
                    image,
                    (
                        (canvas_width - image.get_width()) // 2,
                        canvas_height - image.get_height(),
                    ),
                )
                normalized_frames.append(pygame.transform.scale2x(canvas))
            return normalized_frames

        cls._idle_frames = normalize_frames(animation_frames["idle"])
        cls._run_frames = normalize_frames(animation_frames["run"])
        cls._attack_frames = normalize_frames(animation_frames["attack"])

    def update(self, dt, player, damage_player):
        distance = player.rect.centerx - self.rect.centerx
        self.facing_direction = 1 if distance >= 0 else -1
        self.is_walking = abs(distance) > self.FOLLOW_DISTANCE
        if self.is_walking:
            travel = min(
                abs(distance) - self.FOLLOW_DISTANCE,
                self.speed * dt,
            )
            self.rect.x += round(self.facing_direction * travel)

        self._update_animation(dt)
        self.skill_timer = max(0.0, self.skill_timer - dt)
        if self.skill_timer == 0.0:
            self.skill_timer = self.SKILL_INTERVAL
            self.animation_state = "skill"
            self.animation_timer = 0.45
            self.animation_state_time = 0.0
            return True
        return False

    def _should_flip_horizontally(self):
        return self.facing_direction < 0

    def _draw_animation(self):
        if self.animation_state in ("punch", "skill"):
            return self._attack_frames, 8, self.animation_state_time
        if self.is_walking:
            return self._run_frames, 6, self.animation_time
        return self._idle_frames, 8, self.animation_time


class Player:
    WIDTH = 46
    HEIGHT = 76
    MELEE_RANGE = 105
    MOVE_SPEED = 240
    JUMP_VELOCITY = -550
    GRAVITY = 1400
    ANIMATION_ROOT = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "assets",
        "mob",
        "rene",
    )
    _animations = None

    def __init__(self, ground_y):
        self.rect = pygame.Rect(145, ground_y - self.HEIGHT, self.WIDTH, self.HEIGHT)
        self.x = float(self.rect.x)
        self.ground_y = ground_y
        self.vertical_velocity = 0.0
        self.is_jumping = False
        self.health = 100
        self.attack_cooldown = 0.0
        self.attack_speed_multiplier = 1.0
        self.walk_phase = 0.0
        self.invulnerable = 0.0
        self.alive = True
        self.animation_time = 0.0
        self.animation_state_time = 0.0
        self.animation_state = "idle"
        self.animation_timer = 0.0
        self.attack_direction = 1
        self._load_animations()

    @classmethod
    def _load_animations(cls):
        if cls._animations is not None:
            return

        def load_group(prefix, count, normalize_size=False):
            frames = []
            for index in range(1, count + 1):
                filename = f"rene_{prefix}_{index:02d}.png"
                path = os.path.join(cls.ANIMATION_ROOT, filename)
                image = pygame.image.load(path).convert_alpha()
                if normalize_size:
                    bounds = image.get_bounding_rect()
                    target_height = 60
                    target_width = round(bounds.width * target_height / bounds.height)
                    character = pygame.transform.smoothscale(
                        image.subsurface(bounds),
                        (target_width, target_height),
                    )
                    normalized = pygame.Surface(image.get_size(), pygame.SRCALPHA)
                    normalized.blit(
                        character,
                        ((image.get_width() - target_width) // 2, 62 - target_height),
                    )
                    image = normalized
                frames.append(pygame.transform.scale2x(image))
            return frames

        cls._animations = {
            "idle": load_group("idle", 3),
            "walk": load_group("walk", 4),
            "run": load_group("run", 6),
            "ranged_attack": load_group("basic_attack_1", 8, normalize_size=True),
            "melee_attack": load_group("basic_attack_2", 4),
            "knockback": load_group("knockback", 3),
            "death": load_group("death", 6),
        }

    def update(self, dt, movement=0):
        if self.alive and movement:
            self.x = min(
                max(self.x + movement * self.MOVE_SPEED * dt, 0),
                WIDTH - self.rect.width,
            )
            self.rect.x = round(self.x)

        if self.is_jumping:
            self.rect.y += round(self.vertical_velocity * dt)
            self.vertical_velocity += self.GRAVITY * dt
            if self.rect.bottom >= self.ground_y:
                self.rect.bottom = self.ground_y
                self.vertical_velocity = 0.0
                self.is_jumping = False

        self.walk_phase += dt * 9
        self.attack_cooldown = max(0, self.attack_cooldown - dt)
        self.invulnerable = max(0, self.invulnerable - dt)
        self.animation_time += dt
        self.animation_state_time += dt
        self.animation_timer = max(0.0, self.animation_timer - dt)
        if self.animation_timer == 0.0 and self.animation_state != "death":
            movement_state = "run" if movement else "walk"
            if self.animation_state != movement_state:
                self.animation_state = movement_state
                self.animation_state_time = 0.0

    def jump(self):
        if not self.alive or self.is_jumping:
            return False
        self.vertical_velocity = self.JUMP_VELOCITY
        self.is_jumping = True
        return True

    def attack(self, enemies):
        if self.attack_cooldown > 0 or not self.alive:
            return None

        alive_enemies = [enemy for enemy in enemies if enemy.alive]
        nearby = [
            enemy for enemy in alive_enemies
            if abs(enemy.rect.centerx - self.rect.centerx) <= self.MELEE_RANGE
            and abs(enemy.rect.centery - self.rect.centery) <= 70
        ]
        if nearby:
            target = min(
                nearby,
                key=lambda enemy: abs(enemy.rect.centerx - self.rect.centerx),
            )
            self.attack_cooldown = 0.38 / self.attack_speed_multiplier
            self.animation_state = "melee_attack"
            self.animation_timer = 0.42
            self.animation_state_time = 0.0
            self.attack_direction = 1 if target.rect.centerx >= self.rect.centerx else -1

            for enemy in nearby:
                enemy.hit()
            return "melee", nearby

        if not alive_enemies:
            self.attack_cooldown = 0.38 / self.attack_speed_multiplier
            self.animation_state = "melee_attack"
            self.animation_timer = 0.42
            self.animation_state_time = 0.0
            return "melee", []

        target = min(
            alive_enemies,
            key=lambda enemy: abs(enemy.rect.centerx - self.rect.centerx),
        )
        self.attack_cooldown = 0.72 / self.attack_speed_multiplier
        self.animation_state = "ranged_attack"
        self.animation_timer = 0.72
        self.animation_state_time = 0.0
        self.attack_direction = 1 if target.rect.centerx >= self.rect.centerx else -1
        return "ranged", target

    def take_damage(self, amount):
        if self.invulnerable > 0 or not self.alive:
            return
        self.health = max(0, self.health - amount)
        self.invulnerable = 0.55
        self.animation_state = "knockback"
        self.animation_timer = 0.28
        self.animation_state_time = 0.0
        if self.health <= 0:
            self.alive = False
            self.animation_state = "death"
            self.animation_timer = 0.70

    def draw(self, surface):
        if self.invulnerable > 0 and int(self.invulnerable * 18) % 2 == 0:
            return

        fps_by_state = {
            "idle": 7,
            "walk": 8,
            "run": 10,
            "melee_attack": 10,
            "ranged_attack": 12,
            "knockback": 9,
            "death": 8,
        }
        frames = self._animations[self.animation_state]
        fps = fps_by_state[self.animation_state]
        frame_time = self.animation_state_time
        frame_index = int(frame_time * fps)
        if self.animation_state in ("melee_attack", "ranged_attack", "death", "knockback"):
            frame_index = min(frame_index, len(frames) - 1)
        else:
            frame_index %= len(frames)

        image = frames[frame_index]
        if self.animation_state in ("melee_attack", "ranged_attack") and self.attack_direction < 0:
            image = pygame.transform.flip(image, True, False)
        surface.blit(image, image.get_rect(midbottom=(self.rect.centerx, self.rect.bottom)))
