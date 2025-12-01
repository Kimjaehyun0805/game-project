import pygame
import random
from config import TILE


# ===== 공통: 이미지 여백을 잘라내고 rect 크기에 맞게 스케일하는 함수 =====
def load_cropped_scaled(path, target_w, target_h):
    img = pygame.image.load(path).convert_alpha()
    mask = pygame.mask.from_surface(img)
    rects = mask.get_bounding_rects()
    if rects:
        img = img.subsurface(rects[0])
    return pygame.transform.scale(img, (target_w, target_h))


# ===== 기본 Enemy =====
class Enemy:
    def __init__(self, x, y, w=40, h=40):
        self.rect = pygame.Rect(x, y, w, h)
        self.vel = pygame.Vector2(0, 0)
        self.speed = 2.0
        self.gravity = 0.6
        self.max_fall = 12
        self.dir = -1
        self.on_ground = False

        self.hp = 10
        self.alive = True
        self.hit_flash_timer = 0
        self.hit_cooldown = 0
        self.knockback_timer = 0
        self.just_turned = False

    def update(self, blocks, spikes, player_pos=None, particles_list=None):
        if not self.alive:
            return

        if self.knockback_timer == 0 and not self.just_turned:
            self.check_turn(blocks, spikes)
        else:
            self.just_turned = False

        if self.knockback_timer > 0:
            self.knockback_timer -= 1
        else:
            self.vel.x = self.speed * self.dir

        # ─ X 이동
        self.rect.x += int(round(self.vel.x))
        for b in blocks:
            if self.rect.colliderect(b.rect):
                if self.vel.x > 0:
                    self.rect.right = b.rect.left
                elif self.vel.x < 0:
                    self.rect.left = b.rect.right
                self.dir *= -1
                self.just_turned = True
                self.vel.x = 0
                break

        # ─ Y 이동 + 중력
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
        front_x = self.rect.centerx + self.dir * (self.rect.width // 2 + 8)
        foot_y = self.rect.bottom + 4

        ground_ahead = any(b.rect.collidepoint(front_x, foot_y) for b in blocks)
        sensor_rect = pygame.Rect(front_x - 8, self.rect.top, 16, self.rect.height)
        spike_ahead = any(sensor_rect.colliderect(s.rect) for s in spikes)

        if not ground_ahead or spike_ahead:
            self.dir *= -1
            self.just_turned = True

    def take_hit(self, particles_list, damage=1, ignore_cooldown=False):
        if not self.alive:
            return False
        if self.hit_cooldown > 0 and not ignore_cooldown:
            return False

        self.hp -= damage
        self.hit_flash_timer = 10
        self.hit_cooldown = 10

        if self.hp <= 0:
            self.alive = False
            if particles_list is not None:
                cx, cy = self.rect.center
                for _ in range(20):
                    particles_list.append(Particle(cx, cy))
        return True

    def draw(self, surf, cam_x, cam_y):
        if not self.alive:
            return
        pygame.draw.rect(surf, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 2)
        color = (220, 60, 60) if self.hit_flash_timer > 0 else (80, 180, 80)
        pygame.draw.rect(surf, color, self.rect.move(-cam_x, -cam_y))


# ===== Slime (애벌레) : 1 x 0.5 타일 =====
class Slime(Enemy):
    def __init__(self, x, y):
        tx = x // TILE
        ty = y // TILE
        rect_x = tx * TILE
        rect_y = ty * TILE + TILE // 2   # 타일 아래 절반에 붙게
        super().__init__(rect_x, rect_y, TILE, TILE // 2)

        try:
            w, h = self.rect.size
            self.frames = [
                load_cropped_scaled("새 폴더/203애벌레.png", w, h),
                load_cropped_scaled("새 폴더/204애벌레.png", w, h),
                load_cropped_scaled("새 폴더/205애벌레.png", w, h),
                load_cropped_scaled("새 폴더/206애벌레.png", w, h),
            ]
        except Exception as e:
            print("Slime 이미지 로드 실패:", e)
            self.frames = None

        self.anim_index = 0
        self.anim_counter = 0
        self.anim_speed = 10

    def update(self, blocks, spikes, player_pos=None, particles_list=None):
        super().update(blocks, spikes, player_pos, particles_list)
        if self.frames:
            self.anim_counter += 1
            if self.anim_counter >= self.anim_speed:
                self.anim_counter = 0
                self.anim_index = (self.anim_index + 1) % len(self.frames)

    def draw(self, surf, cam_x, cam_y):
        if not self.alive:
            return
        if self.frames:
            img = self.frames[self.anim_index]
            if self.dir == 1:
                img = pygame.transform.flip(img, True, False)
            surf.blit(img, (self.rect.x - cam_x, self.rect.y - cam_y))
        pygame.draw.rect(surf, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 2)


# ===== Bug (개구리) : 0.75 x 0.75 타일 + 점프할 때만 이동 =====
class Bug(Enemy):
    def __init__(self, x, y):
        # 0.75 타일 크기, 타일 바닥 중앙에 배치
        tx = x // TILE
        ty = y // TILE
        size = int(TILE * 0.75)
        rect_x = tx * TILE + (TILE - size) // 2
        rect_y = ty * TILE + TILE - size
        super().__init__(rect_x, rect_y, size, size)

        self.jump_power = 10
        self.chase_range_x = 200
        self.chase_range_y = 100
        self.chase_speed = 2

        self.land_cooldown = 0   # 착지 후 재점프까지 대기 (프레임)
        self.has_jumped = False

        try:
            w, h = self.rect.size
            self.img_idle_base = load_cropped_scaled("새 폴더/211개구리.png", w, h)
            self.img_up_base   = load_cropped_scaled("새 폴더/212개구리.png", w, h)
            self.img_down_base = load_cropped_scaled("새 폴더/213개구리.png", w, h)
        except Exception as e:
            print("Bug(개구리) 이미지 로드 실패:", e)
            self.img_idle_base = self.img_up_base = self.img_down_base = None

    def update(self, blocks, spikes, player_pos=None, particles_list=None):
        if not self.alive:
            return

        if self.land_cooldown > 0:
            self.land_cooldown -= 1

        # 플레이어 위치
        is_chasing = False
        target_dir = self.dir
        if player_pos:
            dx = abs(player_pos[0] - self.rect.centerx)
            dy = abs(player_pos[1] - self.rect.centery)
            if dx <= self.chase_range_x and dy <= self.chase_range_y:
                is_chasing = True
                target_dir = -1 if player_pos[0] < self.rect.centerx else 1

        # ─ 점프/수평 속도 결정 ─
        if self.knockback_timer > 0:
            self.knockback_timer -= 1
        else:
            if self.on_ground:
                # 땅에 있을 때는 항상 정지
                self.vel.x = 0
                # 조건 맞으면 점프 시작
                if is_chasing and self.land_cooldown == 0 and not self.has_jumped:
                    self.dir = target_dir
                    self.vel.y = -self.jump_power
                    self.vel.x = self.chase_speed * self.dir
                    self.has_jumped = True
            # 공중에선 vel.x 유지 (점프 때 준 속도 유지)

        # ─ X 이동 ─
        self.rect.x += int(round(self.vel.x))
        for b in blocks:
            if self.rect.colliderect(b.rect):
                if self.vel.x > 0:
                    self.rect.right = b.rect.left
                elif self.vel.x < 0:
                    self.rect.left = b.rect.right
                self.vel.x = 0
                self.dir *= -1
                self.just_turned = True
                break

        # ─ Y 이동 + 중력 ─
        prev_on_ground = self.on_ground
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

        # 착지 순간 쿨타임 시작 + 점프 가능 상태 리셋
        if self.on_ground and not prev_on_ground:
            self.land_cooldown = 30   # 0.5초(60fps 기준)
            self.has_jumped = False

        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1
        if self.hit_cooldown > 0:
            self.hit_cooldown -= 1

    def draw(self, surf, cam_x, cam_y):
        if not self.alive:
            return

        if self.img_idle_base:
            if not self.on_ground:
                img_base = self.img_up_base if self.vel.y < 0 else self.img_down_base
            else:
                img_base = self.img_idle_base

            img = img_base
            if self.dir < 0:
                img = pygame.transform.flip(img, True, False)

            surf.blit(img, (self.rect.x - cam_x, self.rect.y - cam_y))
        else:
            color = (220, 60, 60) if self.hit_flash_timer > 0 else (60, 60, 220)
            pygame.draw.rect(surf, color, self.rect.move(-cam_x, -cam_y))

        pygame.draw.rect(surf, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 2)


# ===== Poison (이전 동작 유지) =====
class Poison(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.explode_range = 80
        self.trigger_range = 120
        self.exploded = False
        self.explosion_radius = 0
        self.explosion_max_radius = 80
        self.explosion_timer = 30

    def update(self, blocks, spikes, player_pos=None, particles_list=None):
        if not self.alive and self.exploded:
            if self.explosion_timer > 0:
                self.explosion_timer -= 1
            return

        if not self.alive or self.exploded:
            return

        if player_pos:
            dx = abs(player_pos[0] - self.rect.centerx)
            dy = abs(player_pos[1] - self.rect.centery)
            if dx <= self.trigger_range and dy <= self.trigger_range:
                self.explode(particles_list)
                return

        super().update(blocks, spikes, player_pos, particles_list)

    def explode(self, particles_list):
        self.exploded = True
        self.alive = False
        self.explosion_radius = 0
        self.explosion_timer = 30
        if particles_list is not None:
            cx, cy = self.rect.center
            for _ in range(30):
                particles_list.append(Particle(cx, cy))

    def draw(self, surf, cam_x, cam_y):
        if self.exploded and self.explosion_timer > 0:
            self.explosion_radius += self.explosion_max_radius / 30
            pygame.draw.circle(
                surf,
                (180, 0, 180),
                (self.rect.centerx - cam_x, self.rect.centery - cam_y),
                int(self.explosion_radius),
                width=6,
            )
        elif self.alive:
            pygame.draw.rect(surf, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 2)
            color = (220, 60, 60) if self.hit_flash_timer > 0 else (180, 0, 180)
            pygame.draw.rect(surf, color, self.rect.move(-cam_x, -cam_y))


# ===== 두다다쿵 : 1 x 1 타일, 땅 속 숨기 + 1타일 점프해서 튀어나오기 =====
# ===== 두다다쿵 =====
class 두다다쿵(Enemy):
    def __init__(self, x, y):
        # 히트박스는 1타일짜리라고 가정 (기존 Enemy의 w,h를 그대로 쓰고 싶으면 super().__init__(x, y) 만)
        super().__init__(x, y)

        # 상태 머신
        self.state = "hidden"      # hidden/emerging/active/hiding
        self.original_y = y        # 땅 속에 있을 때 위치
        self.target_y = y - self.rect.height  # 완전히 튀어나왔을 때 y (1타일 정도 위로)

        self.emerge_speed = 3
        self.detect_range = 150
        self.active_timer = 0
        self.active_duration = 120
        self.cooldown_timer = 0
        self.cooldown_duration = 60

        # ─ 이미지를 로드해서 rect 크기에 맞게 스케일 ─
        def load_and_scale(name):
            img = pygame.image.load(f"새 폴더/{name}.png").convert_alpha()
            return pygame.transform.scale(img, (self.rect.width, self.rect.height))

        # 207두더지 = 땅 속에 숨은 상태
        # 208두더지 = 튀어나오는 상태
        # 209두더지, 210두더지 = 걷는 상태(2프레임)
        self.img_hidden  = load_and_scale("207두더지")
        self.img_emerge  = load_and_scale("208두더지")
        walk1            = load_and_scale("209두더지")
        walk2            = load_and_scale("210두더지")
        self.walk_frames = [walk1, walk2]
        self.walk_index = 0
        self.walk_counter = 0
        self.walk_speed = 12  # 걸을 때 애니메이션 속도

    def update(self, blocks, spikes, player_pos=None, particles_list=None):
        if not self.alive:
            return

        # 상태에 따라 움직임 다르게
        if self.state == "hidden":
            # 플레이어가 가까이 오면 튀어나오기 시작
            if player_pos:
                dx = abs(player_pos[0] - self.rect.centerx)
                dy = abs(player_pos[1] - self.rect.centery)
                if dx <= self.detect_range and dy <= self.detect_range:
                    self.state = "emerging"

        elif self.state == "emerging":
            # 위로 쑥 올라옴
            if self.rect.y > self.target_y:
                self.rect.y -= self.emerge_speed
            else:
                self.rect.y = self.target_y
                self.state = "active"
                self.active_timer = self.active_duration

        elif self.state == "active":
            # 본격적으로 Enemy처럼 왔다갔다
            super().update(blocks, spikes, player_pos, particles_list)

            # 걷기 애니메이션
            self.walk_counter += 1
            if self.walk_counter >= self.walk_speed:
                self.walk_counter = 0
                self.walk_index = (self.walk_index + 1) % len(self.walk_frames)

            self.active_timer -= 1
            if self.active_timer <= 0:
                self.state = "hiding"

        elif self.state == "hiding":
            # 다시 땅 속으로 내려감
            if self.rect.y < self.original_y:
                self.rect.y += self.emerge_speed
            else:
                self.rect.y = self.original_y
                self.state = "hidden"
                self.cooldown_timer = self.cooldown_duration

        # 피격 관련 타이머는 Enemy 쪽 로직 그대로 유지
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1
        if self.hit_cooldown > 0:
            self.hit_cooldown -= 1

    def draw(self, surf, cam_x, cam_y):
        if not self.alive:
            return

        # 상태별로 어떤 이미지 쓸지 결정
        if self.state == "hidden":
            img = self.img_hidden
        elif self.state in ("emerging", "hiding"):
            img = self.img_emerge
        else:  # active
            img = self.walk_frames[self.walk_index]

        # 두다다쿵은 “원본 방향 그대로”로만 보이게(좌우 반전 X)
        draw_rect = img.get_rect(center=(self.rect.centerx - cam_x,
                                         self.rect.centery - cam_y))
        surf.blit(img, draw_rect.topleft)

        # 히트박스 확인하고 싶으면 아래 한 줄 주석 해제
        # pygame.draw.rect(surf, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 1)


# ===== Particle =====
class Particle:
    def __init__(self, x, y):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(random.uniform(-3, 3), random.uniform(-6, -2))
        self.life = random.randint(20, 35)
        self.radius = random.randint(3, 6)

    def update(self):
        self.pos += self.vel
        self.vel.y += 0.3
        self.life -= 1

    def draw(self, surf, cam_x, cam_y):
        if self.life <= 0:
            return
        pygame.draw.circle(
            surf,
            (255, 120, 60),
            (int(self.pos.x - cam_x), int(self.pos.y - cam_y)),
            self.radius,
        )


# ===== AttackSlash =====
class AttackSlash:
    def __init__(self, cx, cy, direction, frames):
        self.center = pygame.Vector2(cx, cy)
        self.direction = direction
        self.frames = frames
        self.index = 0
        self.counter = 0
        self.speed = 4
        self.alive = True
        self.already_hit = set()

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
        hit_h = int(full.height * 0.3)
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
        rect = img.get_rect(
            center=(int(self.center.x - cam_x), int(self.center.y - cam_y))
        )
        surf.blit(img, rect.topleft)
