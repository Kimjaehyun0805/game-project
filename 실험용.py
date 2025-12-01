import pygame
import sys
import random
import math

pygame.init()
WIDTH, HEIGHT = 960, 540
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
pygame.display.set_caption("Scrolling Cave with HP")

# ===== 기본 설정 =====
BG = (222, 184, 135)
BLOCK = (60, 60, 60)
PLAYER = (40, 120, 220)
SPIKE = (200, 60, 60)

TILE = 48
COLS = WIDTH // TILE        # 화면에 보이는 타일 수
ROWS = HEIGHT // TILE

# 월드 전체 타일 수 (가로/세로 확장)
WORLD_COLS = COLS * 3
WORLD_ROWS = ROWS * 3


# ===== 기하 클래스들 =====
class Block:
    def __init__(self, tx, ty):
        self.tx, self.ty = tx, ty
        self.rect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)

    def draw(self, surf, cam_x, cam_y):
        r = self.rect.move(-cam_x, -cam_y)
        pygame.draw.rect(surf, BLOCK, r)


class Spike:
    """단순화를 위해 외접 사각형으로 충돌, 삼각형으로 렌더"""
    def __init__(self, tx, ty, direction="up"):
        self.tx, self.ty = tx, ty
        self.direction = direction
        x0, y0 = tx * TILE, ty * TILE
        s = TILE
        self.rect = pygame.Rect(x0, y0, s, s)

        if direction == "up":
            self.tri = [(x0, y0 + s), (x0 + s/2, y0), (x0 + s, y0 + s)]
        elif direction == "down":
            self.tri = [(x0, y0), (x0 + s/2, y0 + s), (x0 + s, y0)]
        elif direction == "left":
            self.tri = [(x0 + s, y0), (x0, y0 + s/2), (x0 + s, y0 + s)]
        else:  # "right"
            self.tri = [(x0, y0), (x0 + s, y0 + s/2), (x0, y0 + s)]

    def draw(self, surf, cam_x, cam_y):
        shifted = [(x - cam_x, y - cam_y) for (x, y) in self.tri]
        pygame.draw.polygon(surf, SPIKE, shifted)

    def touched(self, rect):
        return self.rect.colliderect(rect)


# ===== 타일맵 =====
class TileMap:
    """
    타일 상태:
      None  = 비어 있음
      ('block') = 블록
      ('spike', direction) = 가시
    """
    def __init__(self, cols, rows):
        self.cols = cols
        self.rows = rows
        self.grid = [[('block',) for _ in range(rows)] for _ in range(cols)]

    def in_bounds(self, tx, ty):
        return 0 <= tx < self.cols and 0 <= ty < self.rows

    def clear(self, tx, ty):
        if self.in_bounds(tx, ty):
            self.grid[tx][ty] = None

    def set_block(self, tx, ty):
        if self.in_bounds(tx, ty):
            self.grid[tx][ty] = ('block',)

    def set_spike(self, tx, ty, direction="up"):
        if self.in_bounds(tx, ty):
            self.grid[tx][ty] = ('spike', direction)

    def get(self, tx, ty):
        if self.in_bounds(tx, ty):
            return self.grid[tx][ty]
        return None

    def build_geometry(self):
        blocks = []
        spikes = []
        for tx in range(self.cols):
            for ty in range(self.rows):
                cell = self.grid[tx][ty]
                if cell is None:
                    continue
                if cell[0] == 'block':
                    blocks.append(Block(tx, ty))
                elif cell[0] == 'spike':
                    direction = cell[1]
                    spikes.append(Spike(tx, ty, direction))
        return blocks, spikes


# ===== 수정자(Modifier) 클래스 =====
class 빈공간:
    def __init__(self, tx, ty, w, h):
        self.tx, self.ty, self.w, self.h = tx, ty, w, h

    def apply(self, tilemap: TileMap):
        for x in range(self.tx, self.tx + self.w):
            for y in range(self.ty, self.ty + self.h):
                tilemap.clear(x, y)


class 세모:
    def __init__(self, positions, direction="up"):
        self.positions = positions
        self.direction = direction

    def apply(self, tilemap: TileMap):
        for (tx, ty) in self.positions:
            tilemap.set_spike(tx, ty, self.direction)


# ===== 플레이어 =====
class Player:
    def __init__(self, x, y,
                 hit_w=42, hit_h=75,
                 sprite_w=72, sprite_h=96):
        self.spawn = pygame.Vector2(x, y)

        self.rect = pygame.Rect(x, y, hit_w, hit_h)
        self.vel = pygame.Vector2(0, 0)

        # ─ 이미지 로드 ─
        idle1 = pygame.image.load("새 폴더/001기본.png").convert_alpha()
        idle2 = pygame.image.load("새 폴더/002기본.png").convert_alpha()
        walk1 = pygame.image.load("새 폴더/003걷기.png").convert_alpha()
        walk2 = pygame.image.load("새 폴더/004걷기.png").convert_alpha()
        jump  = pygame.image.load("새 폴더/008점프.png").convert_alpha()

        atk1  = pygame.image.load("새 폴더/005공격.png").convert_alpha()
        atk2  = pygame.image.load("새 폴더/006공격.png").convert_alpha()

        block_idle = pygame.image.load("새 폴더/009막기.png").convert_alpha()
        block_move = pygame.image.load("새 폴더/010막기(걷는 중).png").convert_alpha()

        parry1 = pygame.image.load("새 폴더/011패링.png").convert_alpha()
        parry2 = pygame.image.load("새 폴더/012패링.png").convert_alpha()

        # 공격 궤적 모션
        slash0 = pygame.image.load("새 폴더/sprite_0.png").convert_alpha()
        slash1 = pygame.image.load("새 폴더/sprite_1.png").convert_alpha()
        slash2 = pygame.image.load("새 폴더/sprite_2.png").convert_alpha()

        # ─ 스케일 ─
        def scale(img):
            return pygame.transform.scale(img, (sprite_w, sprite_h))

        SLASH_SCALE = 4.5
        def scale_slash(img):
            return pygame.transform.scale(
                img,
                (int(sprite_w * SLASH_SCALE), int(sprite_h * SLASH_SCALE))
            )

        idle1 = scale(idle1)
        idle2 = scale(idle2)
        walk1 = scale(walk1)
        walk2 = scale(walk2)
        jump  = scale(jump)

        atk1  = scale(atk1)
        atk2  = scale(atk2)

        block_idle = scale(block_idle)
        block_move = scale(block_move)

        parry1 = scale(parry1)
        parry2 = scale(parry2)

        slash0 = scale_slash(slash0)
        slash1 = scale_slash(slash1)
        slash2 = scale_slash(slash2)

        # ─ 애니메이션 프레임 ─
        self.frames_idle   = [idle1, idle2]
        self.frames_walk   = [walk1, walk2]
        self.frame_jump    = jump

        self.frame_block_idle = block_idle
        self.frame_block_move = block_move

        self.frames_attack_x = [atk1, atk2]
        self.frames_attack_from_block = [parry1, parry2, atk1, atk2]

        self.slash_frames = [slash0, slash1, slash2]

        self.frames_block_walk = [block_idle, block_move]
        self.anim_speed_block_walk = 12
        self.block_walk_index = 0
        self.block_walk_counter = 0

        # 공격 재생용
        self.current_attack_frames = []
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = 0

        self.image = self.frames_idle[0]

        self.draw_offset_x = (self.rect.width - sprite_w) // 2
        self.draw_offset_y = self.rect.height - sprite_h + 12

        self.state = "idle"
        self.anim_index = 0
        self.anim_counter = 0
        self.anim_speed_idle = 20
        self.anim_speed_walk = 8

        self.mode = "normal"

        self.prev_attack_pressed = False
        self.prev_defend_pressed = False

        self.facing = 1

        # 물리
        self.speed = 6.0
        self.acc_air = 0.6
        self.acc_ground = 1.0
        self.friction_ground = 0.8
        self.max_speed_x = 8.0

        self.gravity = 0.6
        self.max_fall = 18
        self.jump_power = 12

        self.wall_jump_power = 9
        self.wall_jump_push = 5
        self.wall_slide_gravity = 0.35

        self.on_ground = False
        self.on_wall_dir = 0
        self.jump_buffer = 0
        self.coyote_time = 0

        # 피격 무적 시간(프레임)
        self.invuln = 0

    def reset_to_spawn(self):
        self.rect.topleft = (self.spawn.x, self.spawn.y)
        self.vel.update(0, 0)
        self.on_ground = False
        self.on_wall_dir = 0
        self.jump_buffer = 0
        self.coyote_time = 0

        self.state = "idle"
        self.anim_index = 0
        self.anim_counter = 0
        self.image = self.frames_idle[0]

        self.mode = "normal"
        self.current_attack_frames = []
        self.attack_timer = 0
        # invuln은 여기서 건드리지 않고 밖에서 설정

    # ─ 입력 ─
    def handle_input(self):
        keys = pygame.key.get_pressed()

        attack_pressed = keys[pygame.K_x]
        defend_pressed = keys[pygame.K_z]

        # Z 블록 모드
        if defend_pressed and not self.prev_defend_pressed:
            if self.mode == "normal":
                self.mode = "block_hold"

        if (not defend_pressed) and self.prev_defend_pressed:
            if self.mode == "block_hold":
                self.start_attack_from_block_release()

        # X 공격
        if attack_pressed and not self.prev_attack_pressed:
            if self.mode == "normal":
                self.start_attack_x()

        self.prev_attack_pressed = attack_pressed
        self.prev_defend_pressed = defend_pressed

        # 이동 (공격 모드면 X 이동 불가)
        move = 0
        if self.mode != "attack":
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                move -= 1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                move += 1

            if move < 0:
                self.facing = 1
            elif move > 0:
                self.facing = -1

            acc = self.acc_ground if self.on_ground else self.acc_air
            self.vel.x += move * acc
            self.vel.x = max(-self.max_speed_x, min(self.vel.x, self.max_speed_x))

            if keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]:
                self.jump_buffer = 6
            else:
                self.jump_buffer = max(0, self.jump_buffer - 1)
        else:
            self.jump_buffer = max(0, self.jump_buffer - 1)

    def start_attack_x(self):
        self.mode = "attack"
        self.current_attack_frames = self.frames_attack_x
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = len(self.current_attack_frames) * self.attack_frame_speed
        self.vel.x = 0

    def start_attack_from_block_release(self):
        self.mode = "attack"
        self.current_attack_frames = self.frames_attack_from_block
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = len(self.current_attack_frames) * self.attack_frame_speed
        self.vel.x = 0

    # ─ 물리 ─
    def try_jump(self):
        if self.mode == "attack":
            return False

        if (self.on_ground or self.coyote_time > 0) and self.jump_buffer > 0:
            self.vel.y = -self.jump_power
            self.on_ground = False
            self.jump_buffer = 0
            return True
        elif self.on_wall_dir != 0 and not self.on_ground and self.jump_buffer > 0:
            self.vel.y = -self.wall_jump_power
            self.vel.x = self.wall_jump_push * (-self.on_wall_dir)
            self.jump_buffer = 0
            return True
        return False

    def apply_gravity(self):
        if self.on_wall_dir != 0 and not self.on_ground and self.vel.y > 0:
            self.vel.y += self.wall_slide_gravity
        else:
            self.vel.y += self.gravity
        if self.vel.y > self.max_fall:
            self.vel.y = self.max_fall

    def apply_friction(self):
        if self.on_ground and abs(self.vel.x) > 0.01:
            self.vel.x *= self.friction_ground
            if abs(self.vel.x) < 0.05:
                self.vel.x = 0

    def move_and_collide(self, blocks):
        # X
        self.rect.x += int(round(self.vel.x))
        self.on_wall_dir = 0
        for b in blocks:
            if self.rect.colliderect(b.rect):
                if self.vel.x > 0:
                    self.rect.right = b.rect.left
                    self.on_wall_dir = 1
                elif self.vel.x < 0:
                    self.rect.left = b.rect.right
                    self.on_wall_dir = -1
                self.vel.x = 0

        # 월드 좌우 밖으로 못 나가게
        world_w = WORLD_COLS * TILE
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > world_w:
            self.rect.right = world_w

        # Y
        self.rect.y += int(round(self.vel.y))
        self.on_ground = False
        for b in blocks:
            if self.rect.colliderect(b.rect):
                if self.vel.y > 0:
                    self.rect.bottom = b.rect.top
                    self.vel.y = 0
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.rect.top = b.rect.bottom
                    self.vel.y = 0

        if self.on_ground:
            self.coyote_time = 6
        else:
            self.coyote_time = max(0, self.coyote_time - 1)

    # ─ 애니메이션 ─
    def update_animation(self):
        if self.mode == "attack":
            if self.attack_timer > 0:
                self.attack_timer -= 1
                self.attack_anim_counter += 1
                if self.attack_anim_counter >= self.attack_frame_speed:
                    self.attack_anim_counter = 0
                    if self.attack_anim_index < len(self.current_attack_frames) - 1:
                        self.attack_anim_index += 1
                frame = self.current_attack_frames[self.attack_anim_index]
            else:
                self.mode = "normal"
                self.attack_timer = 0
                self.attack_anim_index = 0
                frame = self.frames_idle[0]

        elif self.mode == "block_hold":
            if not self.on_ground:
                frame = self.frame_block_idle
            else:
                if abs(self.vel.x) > 0.3:
                    self.block_walk_counter += 1
                    if self.block_walk_counter >= self.anim_speed_block_walk:
                        self.block_walk_counter = 0
                        self.block_walk_index = (self.block_walk_index + 1) % len(self.frames_block_walk)
                    frame = self.frames_block_walk[self.block_walk_index]
                else:
                    frame = self.frame_block_idle

        else:
            if not self.on_ground:
                base_state = "jump"
            elif abs(self.vel.x) > 0.3:
                base_state = "walk"
            else:
                base_state = "idle"

            if base_state != self.state:
                self.state = base_state
                self.anim_index = 0
                self.anim_counter = 0

            if self.state == "jump":
                frame = self.frame_jump
            elif self.state == "walk":
                self.anim_counter += 1
                if self.anim_counter >= self.anim_speed_walk:
                    self.anim_counter = 0
                    self.anim_index = (self.anim_index + 1) % len(self.frames_walk)
                frame = self.frames_walk[self.anim_index]
            else:
                self.anim_counter += 1
                if self.anim_counter >= self.anim_speed_idle:
                    self.anim_counter = 0
                    self.anim_index = (self.anim_index + 1) % len(self.frames_idle)
                frame = self.frames_idle[self.anim_index]

        # 방향에 따라 좌우 반전
        img = frame
        if self.facing == -1:
            img = pygame.transform.flip(frame, True, False)

        # 무적일 땐 깜빡이기 (간단하게 한 프레임씩 숨김)
        if self.invuln > 0 and (self.invuln // 4) % 2 == 0:
            # 깜빡이는 프레임: 그냥 투명하게 (그리지 않음)
            self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
        else:
            self.image = img

    # ─ update / draw ─
    def update(self, blocks):
        self.handle_input()
        self.try_jump()
        self.apply_gravity()
        self.move_and_collide(blocks)
        self.apply_friction()
        if self.invuln > 0:
            self.invuln -= 1
        self.update_animation()

    def draw(self, surf, cam_x, cam_y):
        draw_x = self.rect.x + self.draw_offset_x - cam_x
        draw_y = self.rect.y + self.draw_offset_y - cam_y
        surf.blit(self.image, (draw_x, draw_y))
        # pygame.draw.rect(surf, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 1)


# ===== 적 & 파티클 =====
class Enemy:
    def __init__(self, x, y, w=40, h=40):
        self.rect = pygame.Rect(x, y, w, h)
        self.vel = pygame.Vector2(0, 0)
        self.speed = 2.0
        self.gravity = 0.6
        self.max_fall = 12
        self.dir = -1
        self.on_ground = False

        self.hp = 100
        self.alive = True
        self.hit_flash_timer = 0
        self.hit_cooldown = 0

    def update(self, blocks, spikes):
        if not self.alive:
            return

        self.check_turn(blocks, spikes)

        self.vel.x = self.speed * self.dir
        self.rect.x += int(round(self.vel.x))

        for b in blocks:
            if self.rect.colliderect(b.rect):
                if self.dir > 0:
                    self.rect.right = b.rect.left
                else:
                    self.rect.left = b.rect.right
                self.dir *= -1
                break

        self.vel.y += self.gravity
        if self.vel.y > self.max_fall:
            self.vel.y = self.max_fall

        self.rect.y += int(round(self.vel.y))
        self.on_ground = False
        for b in blocks:
            if self.rect.colliderect(b.rect):
                if self.vel.y > 0:
                    self.rect.bottom = b.rect.top
                    self.vel.y = 0
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.rect.top = b.rect.bottom
                    self.vel.y = 0

        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1
        if self.hit_cooldown > 0:
            self.hit_cooldown -= 1

    def check_turn(self, blocks, spikes):
        front_x = self.rect.centerx + self.dir * (self.rect.width // 2 + 4)
        foot_y = self.rect.bottom + 2

        ground_ahead = False
        for b in blocks:
            if b.rect.collidepoint(front_x, foot_y):
                ground_ahead = True
                break

        spike_ahead = False
        sensor_rect = pygame.Rect(front_x - 4, self.rect.top, 8, self.rect.height)
        for s in spikes:
            if sensor_rect.colliderect(s.rect):
                spike_ahead = True
                break

        if (not ground_ahead) or spike_ahead:
            self.dir *= -1

    def take_hit(self, particles_list):
        if not self.alive or self.hit_cooldown > 0:
            return

        self.hp -= 1
        self.hit_flash_timer = 10
        self.hit_cooldown = 15

        if self.hp <= 0:
            self.alive = False
            cx, cy = self.rect.center
            for _ in range(20):
                particles_list.append(Particle(cx, cy))

    def draw(self, surf, cam_x, cam_y):
        if not self.alive:
            return
        color = (220, 60, 60) if self.hit_flash_timer > 0 else (80, 180, 80)
        r = self.rect.move(-cam_x, -cam_y)
        pygame.draw.rect(surf, color, r)


class Particle:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(
            random.uniform(-3, 3),
            random.uniform(-6, -2)
        )
        self.life = random.randint(20, 35)
        self.radius = random.randint(3, 6)

    def update(self):
        self.life -= 1
        self.pos += self.vel
        self.vel.y += 0.3

    def draw(self, surf, cam_x, cam_y):
        if self.life <= 0:
            return
        pygame.draw.circle(
            surf,
            (255, 120, 60),
            (int(self.pos.x - cam_x), int(self.pos.y - cam_y)),
            self.radius
        )


# ===== 칼 궤적(공격 모션) =====
class AttackSlash:
    def __init__(self, cx, cy, direction, frames):
        self.center = pygame.Vector2(cx, cy)
        self.direction = direction  # -1 = 왼쪽, 1 = 오른쪽
        self.frames = frames
        self.index = 0
        self.counter = 0
        self.speed = 4
        self.alive = True

    def update(self):
        if not self.alive:
            return
        self.counter += 1
        if self.counter >= self.speed:
            self.counter = 0
            self.index += 1
            if self.index >= len(self.frames):
                self.index = len(self.frames) - 1
                self.alive = False

    def get_rect(self):
        img = self.frames[self.index]
        full = img.get_rect(center=(int(self.center.x), int(self.center.y)))

        hit_w = int(full.width * 0.2)
        hit_h = int(full.height * 0.30)

        cx = full.centerx
        cy = full.centery - int(full.height * 0.05)

        tip_offset = int(full.width * 0.06)
        if self.direction > 0:
            cx += tip_offset
        else:
            cx -= tip_offset

        hit_rect = pygame.Rect(0, 0, hit_w, hit_h)
        hit_rect.center = (cx, cy)
        return hit_rect

    def draw(self, surf, cam_x, cam_y):
        if not self.alive:
            return
        img = self.frames[self.index]
        if self.direction > 0:
            img = pygame.transform.flip(img, True, False)
        rect = img.get_rect(center=(
            int(self.center.x - cam_x),
            int(self.center.y - cam_y)
        ))
        surf.blit(img, rect.topleft)


# ===== 레벨 생성 (뱀처럼 구불구불한 동굴 통로) =====
def make_level():
    tilemap = TileMap(WORLD_COLS, WORLD_ROWS)

    # 테두리 벽
    for tx in range(WORLD_COLS):
        tilemap.set_block(tx, 0)
        tilemap.set_block(tx, WORLD_ROWS - 1)
    for ty in range(WORLD_ROWS):
        tilemap.set_block(0, ty)
        tilemap.set_block(WORLD_COLS - 1, ty)

    top_margin = 3
    bottom_margin = 4
    layer_gap = 5
    usable_rows = WORLD_ROWS - top_margin - bottom_margin
    num_layers = max(3, usable_rows // layer_gap)

    left_margin = 2
    right_margin = WORLD_COLS - 3
    inner_width = right_margin - left_margin

    spawn_layer_idx = 0
    layer_floor_y = []

    for i in range(num_layers):
        center_y = WORLD_ROWS - bottom_margin - i * layer_gap

        # 공기 3타일 + 바닥 1타일
        air_top_y = max(1, center_y - 2)
        floor_y = air_top_y + 3
        layer_floor_y.append(floor_y)

        dir_right = (i % 2 == 0)

        corridor_width = inner_width * 2 // 3

        if dir_right:
            start_x = left_margin
            end_x = left_margin + corridor_width
        else:
            start_x = right_margin
            end_x = right_margin - corridor_width

        seg_x0 = min(start_x, end_x)
        seg_x1 = max(start_x, end_x)

        # 복도 파기
        for tx in range(seg_x0, seg_x1 + 1):
            tilemap.clear(tx, air_top_y)
            tilemap.clear(tx, air_top_y + 1)
            tilemap.clear(tx, air_top_y + 2)
            tilemap.set_block(tx, floor_y)

        # 스폰층 넓게
        if i == spawn_layer_idx:
            for tx in range(1, seg_x0 + 4):
                for ty in range(air_top_y - 1, floor_y + 3):
                    tilemap.clear(tx, ty)
            for tx in range(1, seg_x0 + 4):
                tilemap.set_block(tx, floor_y + 1)
                tilemap.set_block(tx, floor_y + 2)

        # 위층 연결 세로통로
        # 위층 연결 세로통로 (아래층 ↔ 위층을 완전히 뚫어줌)
        if i < num_layers - 1:
            next_center_y = WORLD_ROWS - bottom_margin - (i + 1) * layer_gap
            next_air_top_y = max(1, next_center_y - 2)
            next_floor_y = next_air_top_y + 3  # 위층 바닥

            # 이 층의 끝부분에서 세로 갱도 시작
            if dir_right:
                shaft_x = seg_x1  # 오른쪽 끝
            else:
                shaft_x = seg_x0  # 왼쪽 끝

            for tx in range(shaft_x, shaft_x + 2):
                # ★ 두 층의 "복도 안쪽"을 이어주는 구간만 비움
                #   아래층 바닥 바로 위(floor_y - 1)부터
                #   위층 공기 윗줄(next_air_top_y)까지 연결
                y_top = next_air_top_y           # 위층 공기 위쪽
                y_bot = floor_y - 1              # 아래층 바닥 바로 위

                if y_top > y_bot:
                    y_top, y_bot = y_bot, y_top  # 혹시 순서 꼬일 경우 교환

                for ty in range(y_top, y_bot + 1):
                    tilemap.clear(tx, ty)
                # ★ 여기서는 더 이상 바닥을 새로 안 깔아준다
                #   아래층/위층의 원래 바닥(floor_y, next_floor_y)은 그대로 남아 있음

    # 가시 배치
    # 1) 각 층 바닥 위에 듬성듬성
    for layer_i, floor_y in enumerate(layer_floor_y):
        density = 5 if 0 < layer_i < num_layers - 1 else 9
        for tx in range(left_margin + 2, right_margin - 2, density):
            if tilemap.get(tx, floor_y - 1) is None and tilemap.get(tx, floor_y) is not None:
                tilemap.set_spike(tx, floor_y - 1, "up")

    # 2) 세로 통로 벽 가시
    for i in range(1, num_layers - 1):
        shaft_x = WORLD_COLS // 2 + ((-1) ** i) * (WORLD_COLS // 6)
        for ty in range(layer_floor_y[i] - 3, layer_floor_y[i] - 1):
            if 1 < shaft_x < WORLD_COLS - 2:
                if tilemap.get(shaft_x - 1, ty) is not None and tilemap.get(shaft_x, ty) is None:
                    tilemap.set_spike(shaft_x, ty, "right")
                if tilemap.get(shaft_x + 1, ty) is not None and tilemap.get(shaft_x, ty) is None:
                    tilemap.set_spike(shaft_x, ty, "left")

    # 3) 스폰 근처 안전 구역
    for tx in range(0, 14):
        for ty in range(WORLD_ROWS - 12, WORLD_ROWS):
            cell = tilemap.get(tx, ty)
            if cell is not None and cell[0] == "spike":
                tilemap.clear(tx, ty)

    blocks, spikes = tilemap.build_geometry()
    return blocks, spikes


# ===== UI: 하트 그리기 =====
def draw_hearts(surf, hp, max_hp):
    heart_size = 20
    spacing = 4
    for i in range(max_hp):
        x = 10 + i * (heart_size + spacing)
        y = 10
        color = (220, 50, 80) if i < hp else (120, 120, 120)

        r = heart_size // 4
        # 두 개의 동그라미
        pygame.draw.circle(surf, color, (x + r, y + r), r)
        pygame.draw.circle(surf, color, (x + heart_size - r, y + r), r)
        # 아래쪽 삼각형
        points = [
            (x, y + r),
            (x + heart_size, y + r),
            (x + heart_size // 2, y + heart_size)
        ]
        pygame.draw.polygon(surf, color, points)


# ===== 메인 루프 =====
def main():
    player = Player(2 * TILE, (WORLD_ROWS - 4) * TILE)
    blocks, spikes = make_level()

    # 적 생성 함수
    def spawn_enemies():
        lst = []
        # 여러 층에 적 배치 (대략적인 위치)
        lst.append(Enemy(12 * TILE, (WORLD_ROWS - 7) * TILE))
        lst.append(Enemy((WORLD_COLS // 2) * TILE, (WORLD_ROWS - 10) * TILE))
        lst.append(Enemy((WORLD_COLS - 8) * TILE, (WORLD_ROWS - 9) * TILE))
        return lst

    enemies = spawn_enemies()
    particles = []
    slash_effects = []

    prev_mode = player.mode

    world_w = WORLD_COLS * TILE
    world_h = WORLD_ROWS * TILE

    cam_x = 0
    cam_y = 0

    # ─ 체력 & 게임오버 상태 ─
    max_hp = 10
    hp = max_hp
    is_game_over = False

    font_big = pygame.font.SysFont("malgungothic", 64)
    font_small = pygame.font.SysFont("malgungothic", 32)
    button_rect = pygame.Rect(WIDTH // 2 - 80, HEIGHT // 2 + 30, 160, 50)

    # 플레이어 피격 처리
    def hit_player():
        nonlocal hp, is_game_over
        if player.invuln > 0 or is_game_over:
            return
        hp -= 1
        if hp <= 0:
            hp = 0
            is_game_over = True
        else:

            player.invuln = 60  # 1초 정도 무적 (60fps 기준)

    # 게임 리셋
    def reset_game():
        nonlocal hp, is_game_over, enemies, particles, slash_effects, prev_mode
        hp = max_hp
        is_game_over = False
        player.reset_to_spawn()
        player.invuln = 0
        enemies = spawn_enemies()
        particles = []
        slash_effects = []
        prev_mode = player.mode

    while True:
        dt = clock.tick(60)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if is_game_over and button_rect.collidepoint(e.pos):
                    reset_game()

        # 게임오버 아닐 때만 로직 진행
        if not is_game_over:
            player.update(blocks)

            # 카메라
            cam_x = player.rect.centerx - WIDTH // 2
            cam_y = player.rect.centery - HEIGHT // 2
            cam_x = max(0, min(cam_x, world_w - WIDTH))
            cam_y = max(0, min(cam_y, world_h - HEIGHT))

            # 공격 시작 시 궤적 생성
            if prev_mode != "attack" and player.mode == "attack":
                direction = -1 if player.facing == 1 else 1
                base_offset = player.rect.width // 2
                extra_offset = int(player.rect.width * 0.7)
                offset = base_offset + extra_offset
                cx = player.rect.centerx + direction * offset
                cy = player.rect.centery + int(player.rect.height * 0.4)
                slash_effects.append(AttackSlash(cx, cy, direction, player.slash_frames))
            prev_mode = player.mode

            # 적 업데이트 + 플레이어와 충돌 체크
            for enemy in enemies:
                enemy.update(blocks, spikes)
                if not enemy.alive:
                    continue
                # 플레이어와 충돌 시 체력 1 감소
                if enemy.rect.colliderect(player.rect):
                    hit_player()

            # 적에게 공격 판정
            for enemy in enemies:
                if not enemy.alive:
                    continue
                for eff in slash_effects:
                    if not eff.alive:
                        continue
                    if eff.get_rect().colliderect(enemy.rect):
                        enemy.take_hit(particles)
                        break

            enemies = [e for e in enemies if e.alive]

            for p in particles:
                p.update()
            particles = [p for p in particles if p.life > 0]

            for eff in slash_effects:
                eff.update()
            slash_effects = [eff for eff in slash_effects if eff.alive]

            # 떨어지면 체력 1 깎고 스폰으로
            if player.rect.top > world_h + 200:
                hit_player()

            # 가시 충돌
            for s in spikes:
                if s.touched(player.rect):
                    hit_player()
                    break
        else:
            # 게임오버 상태에서도 카메라는 마지막 위치 유지
            cam_x = player.rect.centerx - WIDTH // 2
            cam_y = player.rect.centery - HEIGHT // 2
            cam_x = max(0, min(cam_x, world_w - WIDTH))
            cam_y = max(0, min(cam_y, world_h - HEIGHT))

        # ─ 렌더 ─
        screen.fill(BG)

        for b in blocks:
            b.draw(screen, cam_x, cam_y)
        for s in spikes:
            s.draw(screen, cam_x, cam_y)

        for enemy in enemies:
            enemy.draw(screen, cam_x, cam_y)

        for p in particles:
            p.draw(screen, cam_x, cam_y)

        for eff in slash_effects:
            eff.draw(screen, cam_x, cam_y)

        player.draw(screen, cam_x, cam_y)

        # 체력 하트
        draw_hearts(screen, hp, max_hp)

        # 게임오버 UI
        if is_game_over:
            # 반투명 검은 오버레이
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))

            text_gameover = font_big.render("GAME OVER", True, (255, 255, 255))
            rect_go = text_gameover.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
            screen.blit(text_gameover, rect_go)

            # 다시하기 버튼
            pygame.draw.rect(screen, (230, 230, 230), button_rect)
            pygame.draw.rect(screen, (50, 50, 50), button_rect, 2)
            text_retry = font_small.render("다시하기", True, (0, 0, 0))
            rect_re = text_retry.get_rect(center=button_rect.center)
            screen.blit(text_retry, rect_re)

        pygame.display.set_caption("HP 시스템 | ←/→ 또는 A/D | SPACE 점프 | Z 방패/패링 | X 공격")
        pygame.display.flip()


if __name__ == "__main__":
    main()
