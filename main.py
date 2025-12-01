import pygame
import sys

from config import WIDTH, HEIGHT, BG, TILE, WORLD_COLS, WORLD_ROWS, MAP_FILES
from tiles import Block, Spike
from level import load_level
from player_entity import Player
from enemies import Enemy, Slime, Bug, Poison, 두다다쿵, Particle, AttackSlash

# ===== 넉백 튜닝용 상수 =====
PLAYER_BLOCK_KB_X = 15    # 방패 막을 때 플레이어가 뒤로 밀리는 속도
ENEMY_BLOCK_KB_X  = 5     # 방패 막을 때 적이 뒤로 밀리는 속도
PLAYER_BLOCK_KB_TIME = 10 # 방패 막기 넉백 유지 프레임 수
ENEMY_BLOCK_KB_TIME  = 15

ENEMY_ATTACK_KB_X   = 5   # 일반 공격 적 넉백 속도
ENEMY_ATTACK_KB_TIME = 10 # 일반 공격 넉백 유지 프레임 수


# --------------------------------------------------
# 적 스펙을 안전하게 해석해서 Enemy / Slime / Bug / Poison / 두다다쿵 생성
# --------------------------------------------------
def create_enemy_from_spec(spec):
    """
    enemy_specs 안에 들어있는 한 개의 spec을
    실제 Enemy 객체로 바꿔주는 함수.
    spec 형식:
      - dict: {"x":px, "y":py, "type":"slime"}  또는 {"tx":타일x, "ty":타일y, "type":...}
      - list/tuple: [px, py] 또는 [px, py, "bug"] (옛날 형식)
    이상한 데이터면 None 반환.
    """
    # 기본값
    etype = "slime"
    x = y = None

    # dict 형식
    if isinstance(spec, dict):
        etype = spec.get("type", "slime")
        x = spec.get("x")
        y = spec.get("y")

        # 픽셀 좌표가 없으면 타일 좌표(tx, ty) 사용
        if (x is None or y is None) and ("tx" in spec and "ty" in spec):
            tx = spec["tx"]
            ty = spec["ty"]
            x = tx * TILE
            y = ty * TILE

    # list / tuple 형식
    elif isinstance(spec, (list, tuple)):
        if len(spec) == 3:
            x, y, etype = spec
        elif len(spec) == 2:
            x, y = spec
            etype = "slime"
        else:
            return None  # 이상한 길이

    else:
        return None

    # 숫자로 변환 안 되면 버림
    try:
        x = int(x)
        y = int(y)
    except (TypeError, ValueError):
        return None

    # 실제 적 생성
    if etype == "slime":
        return Slime(x, y)
    elif etype == "bug":
        return Bug(x, y)
    elif etype == "poison":
        return Poison(x, y)
    elif etype in ("mole", "dudada"):
        return 두다다쿵(x, y)
    else:
        return Enemy(x, y)


def build_enemies(enemy_specs):
    """enemy_specs 리스트 전체를 돌면서 적 객체 리스트로 만들어줌."""
    result = []
    for spec in enemy_specs:
        enemy = create_enemy_from_spec(spec)
        if enemy is not None:
            result.append(enemy)
    return result




# --------------------------------------------------
# 타이틀 + 맵 선택 화면
# --------------------------------------------------
def select_map_screen(screen, clock):
    """
    여우와 신포도 타이틀 + 좌측 여우, 우측 몹들 + 아래 2x2 맵 버튼
    클릭 또는 1~4 키로 맵 슬롯(0~3) 리턴
    """
    # 폰트
    title_font = pygame.font.SysFont("malgungothic", 80, bold=True)
    subtitle_font = pygame.font.SysFont("malgungothic", 28, bold=True)
    small_font = pygame.font.SysFont("malgungothic", 20)

    # 배경 색
    bg_color = BG

    # 이미지 로드 (여우 + 적들)
    fox_img = None
    enemy_imgs = []
    try:
        fox_raw = pygame.image.load("새 폴더/001기본.png").convert_alpha()
        # 타이틀에 크게 보이도록 스케일
        scale = 5.0
        w, h = fox_raw.get_width(), fox_raw.get_height()
        fox_img = pygame.transform.scale(fox_raw, (int(w * scale), int(h * scale)))
    except Exception:
        fox_img = None

    # 적들: 애벌레, 개구리, 두더지
    enemy_paths = [
        "새 폴더/203애벌레.png",
        "새 폴더/211개구리.png",
        "새 폴더/209두더지.png",
    ]
    for path in enemy_paths:
        try:
            img_raw = pygame.image.load(path).convert_alpha()
            scale = 3.0
            w, h = img_raw.get_width(), img_raw.get_height()
            img = pygame.transform.scale(img_raw, (int(w * scale), int(h * scale)))
            enemy_imgs.append(img)
        except Exception:
            pass

    # 버튼 설정 (2 x 2)
    btn_w, btn_h = 220, 80
    gap_x = 40
    gap_y = 20
    base_y = HEIGHT // 2 + 40

    left_x = WIDTH // 2 - btn_w - gap_x // 2
    right_x = WIDTH // 2 + gap_x // 2
    top_y = base_y
    bottom_y = base_y + btn_h + gap_y

    buttons = [
        (0, pygame.Rect(left_x, top_y, btn_w, btn_h)),
        (1, pygame.Rect(right_x, top_y, btn_w, btn_h)),
        (2, pygame.Rect(left_x, bottom_y, btn_w, btn_h)),
        (3, pygame.Rect(right_x, bottom_y, btn_w, btn_h)),
    ]

    selected_slot = None
    running = True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    selected_slot = e.key - pygame.K_1 + 1
                    running = False
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mx, my = e.pos
                for idx, rect in buttons:
                    if rect.collidepoint(mx, my):
                        selected_slot = idx + 1
                        running = False
                        break

        # ----- 그리기 -----
        screen.fill(bg_color)

        # 상단 타이틀
        title_surf = title_font.render("여우와 신포도", True, (40, 20, 10))
        screen.blit(
            title_surf,
            (
                WIDTH // 2 - title_surf.get_width() // 2,
                HEIGHT // 6 - title_surf.get_height() // 2,
            ),
        )

        sub_surf = subtitle_font.render("맵을 선택하세요", True, (60, 40, 20))
        screen.blit(
            sub_surf,
            (
                WIDTH // 2 - sub_surf.get_width() // 2,
                HEIGHT // 6 + title_surf.get_height() // 2 + 10,
            ),
        )

        # 왼쪽 여우
        if fox_img:
            fox_rect = fox_img.get_rect()
            fox_rect.midleft = (WIDTH * 0.08, HEIGHT * 0.35)
            screen.blit(fox_img, fox_rect.topleft)

        # 오른쪽 적들 (서로 마주 보는 느낌)
        enemy_x = int(WIDTH * 0.78)
        enemy_y_center = int(HEIGHT * 0.35)
        if enemy_imgs:
            total_w = sum(img.get_width() for img in enemy_imgs) + 20 * (len(enemy_imgs) - 1)
            cur_x = enemy_x - total_w // 2
            for img in enemy_imgs:
                rect = img.get_rect()
                rect.midbottom = (cur_x + rect.width // 2, enemy_y_center + rect.height // 2)
                screen.blit(img, rect.topleft)
                cur_x += rect.width + 20
        else:
            # 이미지 없을 경우 그냥 둥근 적 실루엣
            pygame.draw.circle(screen, (150, 40, 40), (enemy_x, enemy_y_center), 60)

        # 맵 선택 버튼
        mouse_pos = pygame.mouse.get_pos()
        for idx, rect in buttons:
            hovered = rect.collidepoint(mouse_pos)
            base_col = (230, 220, 210)
            border_col = (80, 60, 40)
            if hovered:
                base_col = (245, 235, 220)

            pygame.draw.rect(screen, base_col, rect, border_radius=16)
            pygame.draw.rect(screen, border_col, rect, width=2, border_radius=16)

            map_name = MAP_FILES[idx] if idx < len(MAP_FILES) else f"map{idx+1}.json"
            label = f"{idx+1} - {map_name}"
            text_surf = small_font.render(label, True, (40, 30, 20))
            screen.blit(
                text_surf,
                (
                    rect.centerx - text_surf.get_width() // 2,
                    rect.centery - text_surf.get_height() // 2,
                ),
            )

        # 하단 설명
        help_surf = small_font.render("1~4 키 또는 버튼 클릭으로 맵 선택 / ESC: 종료", True, (30, 30, 30))
        screen.blit(
            help_surf,
            (WIDTH // 2 - help_surf.get_width() // 2, HEIGHT - 40),
        )

        pygame.display.flip()
        clock.tick(60)

    return selected_slot


# --------------------------------------------------
# 본 게임
# --------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    pygame.display.set_caption("여우와 신포도")

    # 하트 표시용 폰트
    font = pygame.font.SysFont("malgungothic", 24)

    # ===== 1) 타이틀 화면에서 맵 슬롯 선택 =====
    slot = select_map_screen(screen, clock)
    if slot is None:
        pygame.quit()
        sys.exit()

    # ===== 2) 레벨 로드 =====
    tilemap, blocks, spikes, spawn, enemy_specs = load_level(slot)

    player = Player(spawn[0], spawn[1])

    enemies = build_enemies(enemy_specs)

    particles = []
    slash_effects = []

    # 카메라
    cam_x = 0
    cam_y = 0
    world_w = tilemap.cols * TILE
    world_h = tilemap.rows * TILE

    # 체력 / 게임오버
    max_hp = 10
    hp = max_hp
    game_over = False

    prev_player_mode = player.mode

    def hit_player():
        nonlocal hp, game_over
        if player.invuln > 0:
            return
        hp -= 1
        if hp <= 0:
            game_over = True
        else:
            player.invuln = 60  # 무적 프레임

    running = True
    while running:
        dt = clock.tick(60)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            if game_over and e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                # 게임 다시 시작 (선택한 맵으로 리셋)
                hp = max_hp
                game_over = False
                player.reset_to_spawn()

                enemies = build_enemies(enemy_specs)

                particles.clear()
                slash_effects.clear()

        if not game_over:
            # 플레이어 업데이트
            player.update(blocks)

            # 공격 시작 시 칼 궤적 이펙트 생성
            if prev_player_mode != "attack" and player.mode == "attack":
                # 패링 콤보 공격이면 이펙트는 데미지용으로 만들지 않음
                if player.attack_kind == "normal":
                    direction = -1 if player.facing == 1 else 1  # 오른쪽=1, 왼쪽=-1 기준
                    base_offset = player.rect.width // 2
                    extra_offset = int(player.rect.width * 0.7)
                    offset = base_offset + extra_offset

                    cx = player.rect.centerx + direction * offset
                    cy = player.rect.centery + int(player.rect.height * 0.4)

                    slash_effects.append(AttackSlash(cx, cy, direction, player.slash_frames))

            prev_player_mode = player.mode

            # 적 업데이트 & 충돌 처리
            for enemy in enemies:
                enemy.update(blocks, spikes, player.rect.center, particles)
                if not enemy.alive:
                    continue

                # 적이 플레이어 어느 쪽에 있는지
                if enemy.rect.centerx > player.rect.centerx:
                    e_dir = 1
                else:
                    e_dir = -1

                # ── 1) 패링 판정 ──
                if player.mode == "block_hold" and player.attack_pressed_edge:
                    dx = abs(enemy.rect.centerx - player.rect.centerx)
                    dy = abs(enemy.rect.centery - player.rect.centery)

                    PARRY_RANGE_X = 80
                    PARRY_RANGE_Y = 50

                    if player.facing == 1:   # 왼쪽 보고 있음
                        in_front = (enemy.rect.centerx < player.rect.centerx)
                    else:                     # 오른쪽 보고 있음
                        in_front = (enemy.rect.centerx > player.rect.centerx)

                    if dx <= PARRY_RANGE_X and dy <= PARRY_RANGE_Y and in_front:
                        # 패링 성공
                        ex, ey = enemy.rect.center
                        for _ in range(15):
                            particles.append(Particle(ex, ey))

                        # 패링: 직접 2 대미지 적용
                        enemy.hp -= 2
                        enemy.hit_flash_timer = 10
                        enemy.hit_cooldown = 10

                        if enemy.hp <= 0:
                            enemy.alive = False
                            cx, cy = enemy.rect.center
                            for _ in range(20):
                                particles.append(Particle(cx, cy))

                        # 넉백
                        enemy.vel.x = e_dir * ENEMY_BLOCK_KB_X
                        player.vel.x = -e_dir * PLAYER_BLOCK_KB_X
                        enemy.knockback_timer = ENEMY_BLOCK_KB_TIME
                        player.knockback_timer = PLAYER_BLOCK_KB_TIME

                        # 패링 전용 공격 애니메이션 시작
                        player.start_parry_attack()
                        continue

                # ── 2) 몸이 실제로 부딪친 경우 ──
                if enemy.rect.colliderect(player.rect):
                    if player.mode == "block_hold":
                        # 방패로 막기: 둘 다 넉백
                        enemy.vel.x = e_dir * ENEMY_BLOCK_KB_X
                        player.vel.x = -e_dir * PLAYER_BLOCK_KB_X
                        enemy.knockback_timer = ENEMY_BLOCK_KB_TIME
                        player.knockback_timer = PLAYER_BLOCK_KB_TIME

                        sep = 4
                        enemy.rect.x += e_dir * sep
                        player.rect.x -= e_dir * sep
                    else:
                        hit_player()

            # ── 일반 공격(X) 히트 체크: 칼 궤적 vs 적 ──
            for enemy in enemies:
                if not enemy.alive:
                    continue
                for eff in slash_effects:
                    if not eff.alive:
                        continue

                    # 이미 이 슬래시로 한 번 맞은 적이면 건너뛰기
                    if enemy in eff.already_hit:
                        continue

                    if eff.get_rect().colliderect(enemy.rect):
                        kb_dir = eff.direction
                        enemy.vel.x = kb_dir * ENEMY_ATTACK_KB_X
                        enemy.knockback_timer = ENEMY_ATTACK_KB_TIME

                        enemy.take_hit(particles)  # damage=1

                        eff.already_hit.add(enemy)
                        break

            enemies = [e for e in enemies if e.alive or hasattr(e, "exploded")]

            # 파티클 업데이트
            for p in particles:
                p.update()
            particles = [p for p in particles if p.life > 0]

            # 칼 궤적 업데이트
            for eff in slash_effects:
                eff.update()
            slash_effects = [eff for eff in slash_effects if eff.alive]

            # 가시에 맞으면 체력 감소 (리스폰 X)
            for s in spikes:
                if s.touched(player.rect):
                    hit_player()
                    break

            # 카메라 따라가기
            cam_x = int(player.rect.centerx - WIDTH // 2)
            cam_y = int(player.rect.centery - HEIGHT // 2)
            if cam_x < 0:
                cam_x = 0
            if cam_y < 0:
                cam_y = 0
            if cam_x > world_w - WIDTH:
                cam_x = world_w - WIDTH
            if cam_y > world_h - HEIGHT:
                cam_y = world_h - HEIGHT

        # ── 렌더 ──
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

        # 하트(체력) 표시
        for i in range(max_hp):
            x = 10 + i * 24
            y = 10
            color = (200, 40, 40) if i < hp else (80, 80, 80)
            pygame.draw.rect(screen, color, (x, y, 18, 18))

        if game_over:
            msg = font.render("GAME OVER - R 키로 다시하기", True, (10, 10, 10))
            screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2,
                              HEIGHT // 2 - msg.get_height() // 2))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
