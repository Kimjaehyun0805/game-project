import pygame

from config import TILE, WIDTH, HEIGHT  # 필요에 따라 수정

class Player:
    def __init__(self, x, y,
                 hit_w=42, hit_h=75,      # 충돌 박스 크기
                 sprite_w=72, sprite_h=96 # 캐릭터 스프라이트 크기
                 ):
        self.spawn = pygame.Vector2(x, y)

        self.rect = pygame.Rect(x, y, hit_w, hit_h)
        self.vel = pygame.Vector2(0, 0)
        self.mode = "normal"  # normal / block_hold / attack
        self.attack_kind = "normal"  # "normal" or "parry"

        # ───── 캐릭터 이미지 로드 ─────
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

        # ───── 공격 궤적(이펙트) 이미지: 101/102/103공격 ─────
        slash0 = pygame.image.load("새 폴더/101공격.png").convert_alpha()
        slash1 = pygame.image.load("새 폴더/102공격.png").convert_alpha()
        slash2 = pygame.image.load("새 폴더/103공격.png").convert_alpha()

        # ───── 스프라이트 크기 조정 ─────
        def scale(img):
            return pygame.transform.scale(img, (sprite_w, sprite_h))

        SLASH_SCALE = 4.5  # 궤적은 더 크게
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

        # ───── 애니메이션 프레임 세트 ─────
        self.frames_idle   = [idle1, idle2]
        self.frames_walk   = [walk1, walk2]
        self.frame_jump    = jump

        self.frame_block_idle = block_idle
        self.frame_block_move = block_move

        self.frames_attack_x = [atk1, atk2]
        self.frames_attack_from_block = [parry1, parry2, atk1, atk2]

        # 공격 궤적 이펙트 프레임
        self.slash_frames = [slash0, slash1, slash2]

        # 막기 상태에서 걷는 애니메이션 (009 <-> 010)
        self.frames_block_walk = [block_idle, block_move]
        self.anim_speed_block_walk = 12
        self.block_walk_index = 0
        self.block_walk_counter = 0

        # 공격 재생용 버퍼
        self.current_attack_frames = []
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = 0

        # 현재 최종 이미지
        self.image = self.frames_idle[0]

        # 히트박스 기준 스프라이트 위치 오프셋
        self.draw_offset_x = (self.rect.width - sprite_w) // 2
        # 발이 뜨는 것 보정용 +12
        self.draw_offset_y = self.rect.height - sprite_h + 12

        # 애니메이션 상태 관련
        self.state = "idle"        # idle/walk/jump
        self.anim_index = 0
        self.anim_counter = 0
        self.anim_speed_idle = 20
        self.anim_speed_walk = 8

        # 큰 모드 상태: normal / block_hold / attack
        self.mode = "normal"
        self.attack_kind = "none"

        # 키 엣지 감지용
        self.prev_attack_pressed = False  # X
        self.prev_defend_pressed = False  # Z
        self.attack_pressed_edge = False

        # 바라보는 방향: 1=기본(오른쪽), -1=왼쪽
        self.facing = 1

        # 물리 파라미터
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
        self.invuln = 0

        # ★ 여기서부터 새로 추가 ─────────────────
        # 방패로 막았을 때 넉백 세기 (원하는 대로 조절 가능)
        self.shield_knock_player_x = 6   # 플레이어가 뒤로 밀리는 정도
        self.shield_knock_enemy_x  = 8   # 적이 뒤로 밀리는 정도
        self.shield_knock_enemy_y  = -2  # 적이 살짝 뜨는 정도

        # 패링 성공했을 때 적 넉백
        self.parry_knock_enemy_x = 10
        self.parry_knock_enemy_y = -4
        # ────────────────────────────────────────

        # 벽차기 제한/딜레이 등 있으면 여기에 추가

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
        self.attack_kind = "none"
    # ─────────────────────────────────────────
    # 입력 처리
    # ─────────────────────────────────────────
    def handle_input(self):
        keys = pygame.key.get_pressed()

        attack_pressed = keys[pygame.K_x]
        defend_pressed = keys[pygame.K_z]

        # 이번 프레임에 X를 "새로" 누른 순간
        self.attack_pressed_edge = attack_pressed and (not self.prev_attack_pressed)

        # Z 눌렀을 때: block_hold 진입
        if defend_pressed and not self.prev_defend_pressed:
            if self.mode == "normal":
                self.mode = "block_hold"

        # Z 뗐을 때: block_hold → normal (자동 공격 없음)
        if (not defend_pressed) and self.prev_defend_pressed:
            if self.mode == "block_hold":
                self.mode = "normal"
                self.attack_kind = "normal"

        # X 일반 공격 (normal 상태에서만)
        if self.attack_pressed_edge and self.mode == "normal":
            self.start_attack_x()

        # prev 갱신
        self.prev_attack_pressed = attack_pressed
        self.prev_defend_pressed = defend_pressed

        # 이하 좌우 이동 / 점프 입력은 그대로...

        # 이하 좌우 이동/점프 로직 그대로...
        # 이하 이동/점프 처리 기존 코드 그대로...

        # 공격 중엔 이동/점프 입력 무시
        move = 0
        if self.mode != "attack":
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                move -= 1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                move += 1

            # 방향 업데이트 (네가 쓰던 방식 유지)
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
        self.attack_kind = "normal"  # ★ 일반 공격
        self.current_attack_frames = self.frames_attack_x
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = len(self.current_attack_frames) * self.attack_frame_speed
        self.vel.x = 0

    def start_attack_from_block_release(self):
        self.mode = "attack"
        self.attack_kind = "normal"  # ★ 이건 패링 아님, 그냥 특수공격
        self.current_attack_frames = self.frames_attack_from_block
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = len(self.current_attack_frames) * self.attack_frame_speed
        self.vel.x = 0

    def start_parry_attack(self):
        """
        main.py에서 '적이 방패에 부딪친 타이밍 + X 입력'일 때만 호출하는 패링 공격
        """
        self.mode = "attack"
        self.attack_kind = "parry"  # ★ 이 공격만 패링 취급
        self.current_attack_frames = self.frames_attack_from_block  # 패링 모션에 쓸 프레임
        self.attack_frame_speed = 6
        self.attack_anim_index = 0
        self.attack_anim_counter = 0
        self.attack_timer = len(self.current_attack_frames) * self.attack_frame_speed
        self.vel.x = 0

    # ─────────────────────────────────────────
    # 물리
    # ─────────────────────────────────────────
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
        # X축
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

        # Y축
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

    # ─────────────────────────────────────────
    # 애니메이션 선택
    # ─────────────────────────────────────────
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
                self.attack_kind = "none"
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

        # 좌우 반전
        if self.facing == -1:
            self.image = pygame.transform.flip(frame, True, False)
        else:
            self.image = frame

    # ─────────────────────────────────────────
    # 메인에서 호출하는 update/draw
    # ─────────────────────────────────────────
    def update(self, blocks):
        # 무적 시간 감소
        if self.invuln > 0:
            self.invuln -= 1

        self.handle_input()
        self.try_jump()
        self.apply_gravity()
        self.move_and_collide(blocks)
        self.apply_friction()
        self.update_animation()

    def draw(self, surf, cam_x=0, cam_y=0):
        # 캐릭터 스프라이트 그리기
        draw_x = self.rect.x + self.draw_offset_x - cam_x
        draw_y = self.rect.y + self.draw_offset_y - cam_y
        surf.blit(self.image, (draw_x, draw_y))

        # ★ 히트박스(충돌 박스) 표시 – 초록색
        hit_rect = self.rect.move(-cam_x, -cam_y)
        pygame.draw.rect(surf, (0, 255, 0), hit_rect, 1)

