import pygame
import json
import os
import sys

from config import WIDTH, HEIGHT, BG, TILE, WORLD_COLS, WORLD_ROWS, MAP_FILES
from tiles import TileMap

pygame.init()

# 색깔들
COLOR_BG = BG
COLOR_GRID = (180, 180, 180)
COLOR_BLOCK = (90, 90, 90)
COLOR_SPAWN = (255, 230, 80)

COLOR_SLIME = (80, 200, 80)
COLOR_BUG = (80, 80, 220)
COLOR_POISON = (180, 0, 180)
COLOR_DUDADA = (200, 120, 200)

FONT = pygame.font.SysFont("malgungothic", 18)


# --------------------------------------------------
# 맵 로드 / 저장
# --------------------------------------------------
def load_map(slot_index: int):
    """
    slot_index: 0~3  (MAP_FILES[slot_index] 사용)

    반환: tilemap, spawn_tile(tx,ty 또는 None), enemy_tiles(list[dict])
      enemy_tiles 요소: {"tx": int, "ty": int, "type": str}
    """
    path = MAP_FILES[slot_index]

    # 파일 없으면 새 맵(전부 블럭) 생성
    if not os.path.exists(path):
        tilemap = TileMap(WORLD_COLS, WORLD_ROWS)  # 기본은 전부 block
        spawn_tile = None
        enemy_tiles = []
        return tilemap, spawn_tile, enemy_tiles

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    tiles_raw = data.get("tiles")
    if tiles_raw and isinstance(tiles_raw, list):
        cols = len(tiles_raw)
        rows = len(tiles_raw[0]) if tiles_raw[0] else 0
    else:
        cols = data.get("cols", WORLD_COLS)
        rows = data.get("rows", WORLD_ROWS)
        tiles_raw = [[("block",)] * rows for _ in range(cols)]

    tilemap = TileMap(cols, rows)

    # grid 변환 (문자열/리스트/None 모두 처리)
    grid = [[None for _ in range(rows)] for _ in range(cols)]
    for tx in range(cols):
        for ty in range(rows):
            raw = tiles_raw[tx][ty]
            if raw is None:
                cell = None
            elif isinstance(raw, str):
                if raw == "block":
                    cell = ("block",)
                elif raw == "spike":
                    cell = ("spike", "up")
                else:
                    cell = None
            elif isinstance(raw, (list, tuple)):
                if not raw:
                    cell = None
                elif raw[0] == "block":
                    cell = ("block",)
                elif raw[0] == "spike":
                    direction = raw[1] if len(raw) > 1 else "up"
                    cell = ("spike", direction)
                else:
                    cell = None
            else:
                cell = None
            grid[tx][ty] = cell

    tilemap.grid = grid
    tilemap.cols = cols
    tilemap.rows = rows

    # 스폰 타일
    spawn_tile = None
    if "spawn_tile" in data:
        spawn_tile = tuple(data["spawn_tile"])
    elif "spawn" in data:
        spawn_tile = tuple(data["spawn"])
    elif "spawn_px" in data:
        sx, sy = data["spawn_px"]
        spawn_tile = (sx // TILE, sy // TILE)

    # 적들
    enemy_tiles = []
    for e in data.get("enemies", []):
        if isinstance(e, dict):
            if "tx" in e and "ty" in e:
                tx = int(e["tx"])
                ty = int(e["ty"])
            elif "x" in e and "y" in e:
                tx = e["x"] // TILE
                ty = e["y"] // TILE
            else:
                continue
            etype = e.get("type", "slime")
        elif isinstance(e, (list, tuple)):
            if len(e) == 3:
                x, y, etype = e
                tx = x // TILE
                ty = y // TILE
            elif len(e) == 2:
                x, y = e
                tx = x // TILE
                ty = y // TILE
                etype = "slime"
            else:
                continue
        else:
            continue
        enemy_tiles.append({"tx": tx, "ty": ty, "type": etype})

    return tilemap, spawn_tile, enemy_tiles


# map_editor.py
import pygame
import json
import sys

from config import WIDTH, HEIGHT, BG, TILE, WORLD_COLS, WORLD_ROWS
from tiles import TileMap


# ---------- 맵 파일 로드 / 저장 ----------

def load_map(slot: int):
    """
    map{slot}.json 이 있으면 불러오고,
    없으면 새 맵(전부 블럭) 생성
    반환: tilemap, spawn_tile(tx, ty or None), enemy_tiles(list of dict)
    enemy_tiles 예시: [{"tx":10, "ty":5, "type":"slime"}, ...]
    """
    filename = f"map{slot}.json"
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)

        tiles = data["tiles"]
        cols = len(tiles)
        rows = len(tiles[0]) if cols > 0 else 0

        tilemap = TileMap(cols, rows)
        tilemap.grid = tiles

        # 스폰 위치
        spawn_tile = None
        if "spawn" in data:
            sx, sy = data["spawn"]
            spawn_tile = (sx, sy)
        elif "spawn_px" in data:
            px, py = data["spawn_px"]
            spawn_tile = (px // TILE, py // TILE)

        # 적 정보 (타일 좌표로 통일)
        raw_enemies = data.get("enemies", [])
        enemy_tiles = []
        for e in raw_enemies:
            if isinstance(e, dict):
                if "tx" in e and "ty" in e:
                    enemy_tiles.append({
                        "tx": e["tx"],
                        "ty": e["ty"],
                        "type": e.get("type", "slime")
                    })
                elif "x" in e and "y" in e:
                    enemy_tiles.append({
                        "tx": e["x"] // TILE,
                        "ty": e["y"] // TILE,
                        "type": e.get("type", "slime")
                    })
            elif isinstance(e, (list, tuple)) and len(e) >= 2:
                tx = e[0] // TILE
                ty = e[1] // TILE
                etype = "slime"
                if len(e) >= 3:
                    etype = e[2]
                enemy_tiles.append({"tx": tx, "ty": ty, "type": etype})

    except FileNotFoundError:
        # 새 맵: 전부 block
        tilemap = TileMap(WORLD_COLS, WORLD_ROWS)
        for x in range(tilemap.cols):
            for y in range(tilemap.rows):
                tilemap.grid[x][y] = ["block"]

        spawn_tile = (0, 0)
        enemy_tiles = []

    return tilemap, spawn_tile, enemy_tiles


def save_map(tilemap: TileMap, enemy_tiles, spawn_tile, slot: int):
    """
    현재 tilemap, enemy_tiles, spawn_tile 을 map{slot}.json에 저장
    """
    if spawn_tile is None:
        spawn_tx, spawn_ty = 0, 0
    else:
        spawn_tx, spawn_ty = spawn_tile

    data = {
        "world_cols": tilemap.cols,
        "world_rows": tilemap.rows,
        "tiles": tilemap.grid,
        "spawn": [spawn_tx, spawn_ty],
        "spawn_px": [spawn_tx * TILE, spawn_ty * TILE],
        "enemies": enemy_tiles,  # [{"tx":..,"ty":..,"type":"slime"}, ...]
    }

    filename = f"map{slot}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"저장 완료: {filename}")


# ---------- 에디터 메인 루프 ----------

def main(slot: int):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    pygame.display.set_caption(f"맵 에디터 - map{slot}.json (0: 빈공간, 1:블럭, 2:가시, 3~6:몬스터, 7:스폰, S:저장)")

    font = pygame.font.SysFont("malgungothic", 16)

    tilemap, spawn_tile, enemy_tiles = load_map(slot)

    cam_x = 0
    cam_y = 0
    world_w = tilemap.cols * TILE
    world_h = tilemap.rows * TILE

    # 현재 선택된 도구/상태
    current_tool = "block"  # "empty","block","spike","enemy","spawn"
    spike_dir = "up"
    current_enemy_type = "slime"  # "slime","bug","poison","mole"

    # 마우스 드래그 여부
    left_down = False
    right_down = False

    def apply_tool_at(tx, ty, left: bool):
        nonlocal spawn_tile, current_tool, spike_dir, current_enemy_type, enemy_tiles

        if not (0 <= tx < tilemap.cols and 0 <= ty < tilemap.rows):
            return

        if left:
            # 왼쪽 클릭/드래그 → 현재 도구로 설정
            if current_tool == "empty":
                # 빈 공간
                tilemap.grid[tx][ty] = None
                # 적/스폰 제거
                enemy_tiles = [e for e in enemy_tiles if not (e["tx"] == tx and e["ty"] == ty)]
                if spawn_tile == (tx, ty):
                    spawn_tile = None

            elif current_tool == "block":
                tilemap.grid[tx][ty] = ["block"]
                # 블럭 위에 적은 있을 수도 있으니 적은 안 지움

            elif current_tool == "spike":
                tilemap.grid[tx][ty] = ["spike", spike_dir]

            elif current_tool == "enemy":
                # 한 칸에 하나만
                enemy_tiles = [e for e in enemy_tiles if not (e["tx"] == tx and e["ty"] == ty)]
                enemy_tiles.append({"tx": tx, "ty": ty, "type": current_enemy_type})

            elif current_tool == "spawn":
                spawn_tile = (tx, ty)

        else:
            # 오른쪽 클릭/드래그 → 해당 타일 비우기(0과 동일)
            tilemap.grid[tx][ty] = None
            enemy_tiles = [e for e in enemy_tiles if not (e["tx"] == tx and e["ty"] == ty)]
            if spawn_tile == (tx, ty):
                spawn_tile = None

    running = True
    while running:
        dt = clock.tick(60)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_s:
                    save_map(tilemap, enemy_tiles, spawn_tile, slot)

                elif e.key == pygame.K_0:
                    current_tool = "empty"
                elif e.key == pygame.K_1:
                    current_tool = "block"
                elif e.key == pygame.K_2:
                    # 가시 도구 / 방향 회전
                    if current_tool != "spike":
                        current_tool = "spike"
                        spike_dir = "up"
                    else:
                        # up -> right -> down -> left -> up...
                        if spike_dir == "up":
                            spike_dir = "right"
                        elif spike_dir == "right":
                            spike_dir = "down"
                        elif spike_dir == "down":
                            spike_dir = "left"
                        else:
                            spike_dir = "up"

                elif e.key == pygame.K_3:
                    current_tool = "enemy"
                    current_enemy_type = "slime"
                elif e.key == pygame.K_4:
                    current_tool = "enemy"
                    current_enemy_type = "bug"
                elif e.key == pygame.K_5:
                    current_tool = "enemy"
                    current_enemy_type = "poison"
                elif e.key == pygame.K_6:
                    current_tool = "enemy"
                    current_enemy_type = "mole"
                elif e.key == pygame.K_7:
                    current_tool = "spawn"

                # 카메라 이동(간단히 화살표)
                elif e.key == pygame.K_LEFT:
                    cam_x = max(0, cam_x - TILE)
                elif e.key == pygame.K_RIGHT:
                    cam_x = min(world_w - WIDTH, cam_x + TILE)
                elif e.key == pygame.K_UP:
                    cam_y = max(0, cam_y - TILE)
                elif e.key == pygame.K_DOWN:
                    cam_y = min(world_h - HEIGHT, cam_y + TILE)

            elif e.type == pygame.MOUSEBUTTONDOWN:
                mx, my = e.pos
                if e.button == 1:
                    left_down = True
                elif e.button == 3:
                    right_down = True

                wx = mx + cam_x
                wy = my + cam_y
                tx = wx // TILE
                ty = wy // TILE
                apply_tool_at(tx, ty, left=(e.button == 1))

            elif e.type == pygame.MOUSEBUTTONUP:
                if e.button == 1:
                    left_down = False
                elif e.button == 3:
                    right_down = False

            elif e.type == pygame.MOUSEMOTION:
                if left_down or right_down:
                    mx, my = e.pos
                    wx = mx + cam_x
                    wy = my + cam_y
                    tx = wx // TILE
                    ty = wy // TILE
                    apply_tool_at(tx, ty, left=left_down)

        # ----- 렌더링 -----
        screen.fill(BG)

        # 타일(블럭/가시) 그리기
        for tx in range(tilemap.cols):
            for ty in range(tilemap.rows):
                cell = tilemap.grid[tx][ty]
                if cell is None:
                    continue

                sx = tx * TILE - cam_x
                sy = ty * TILE - cam_y

                if cell[0] == "block":
                    pygame.draw.rect(screen, (80, 80, 80), (sx, sy, TILE, TILE))
                elif cell[0] == "spike":
                    direction = cell[1] if len(cell) > 1 else "up"
                    # 방향에 따른 삼각형
                    if direction == "up":
                        points = [
                            (sx, sy + TILE),
                            (sx + TILE // 2, sy),
                            (sx + TILE, sy + TILE),
                        ]
                    elif direction == "down":
                        points = [
                            (sx, sy),
                            (sx + TILE // 2, sy + TILE),
                            (sx + TILE, sy),
                        ]
                    elif direction == "left":
                        points = [
                            (sx + TILE, sy),
                            (sx, sy + TILE // 2),
                            (sx + TILE, sy + TILE),
                        ]
                    else:  # right
                        points = [
                            (sx, sy),
                            (sx + TILE, sy + TILE // 2),
                            (sx, sy + TILE),
                        ]
                    pygame.draw.polygon(screen, (200, 60, 60), points)

        # 적 그리기 (색으로만 구분)
        for e in enemy_tiles:
            tx = e["tx"]
            ty = e["ty"]
            etype = e.get("type", "slime")
            sx = tx * TILE - cam_x
            sy = ty * TILE - cam_y

            if etype == "slime":
                color = (80, 200, 80)
            elif etype == "bug":
                color = (80, 80, 220)
            elif etype == "poison":
                color = (180, 0, 180)
            elif etype == "mole":
                color = (150, 100, 60)
            else:
                color = (200, 200, 200)

            pygame.draw.rect(screen, color, (sx + 4, sy + 4, TILE - 8, TILE - 8))

        # 스폰 지점 표시 (노란 점)
        if spawn_tile is not None:
            sx = spawn_tile[0] * TILE - cam_x + TILE // 2
            sy = spawn_tile[1] * TILE - cam_y + TILE // 2
            pygame.draw.circle(screen, (255, 255, 0), (sx, sy), TILE // 4)

        # 그리드선
        for x in range(0, WIDTH, TILE):
            pygame.draw.line(screen, (50, 50, 50), (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, TILE):
            pygame.draw.line(screen, (50, 50, 50), (0, y), (WIDTH, y))

        # 상태 텍스트
        tool_text = f"Tool: {current_tool}"
        if current_tool == "spike":
            tool_text += f" ({spike_dir})"
        elif current_tool == "enemy":
            tool_text += f" ({current_enemy_type})"

        text_surf = font.render(tool_text, True, (0, 0, 0))
        screen.blit(text_surf, (10, HEIGHT - 25))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    # 편집할 맵 번호 입력
    slot_str = input("편집할 맵 번호를 입력하세요 (1~4, 엔터=1): ").strip()
    if slot_str == "":
        slot = 1
    else:
        try:
            slot = int(slot_str)
        except ValueError:
            slot = 1
    if slot < 1:
        slot = 1
    if slot > 4:
        slot = 4

    main(slot)

    print(f"[저장] {path}")


# --------------------------------------------------
# 브러시 / 그리기 도우미
# --------------------------------------------------

SPIKE_DIRS = ["up", "right", "down", "left"]


def draw_text(surf, text, x, y, color=(0, 0, 0)):
    img = FONT.render(text, True, color)
    surf.blit(img, (x, y))


def draw_spike_preview(surf, tx, ty, direction, cam_x, cam_y):
    x0 = tx * TILE - cam_x
    y0 = ty * TILE - cam_y
    s = TILE
    if direction == "up":
        pts = [(x0, y0 + s), (x0 + s / 2, y0), (x0 + s, y0 + s)]
    elif direction == "down":
        pts = [(x0, y0), (x0 + s / 2, y0 + s), (x0 + s, y0)]
    elif direction == "left":
        pts = [(x0 + s, y0), (x0, y0 + s / 2), (x0 + s, y0 + s)]
    else:  # "right"
        pts = [(x0, y0), (x0 + s, y0 + s / 2), (x0, y0 + s)]

    pygame.draw.polygon(surf, (200, 60, 60), pts)


def apply_brush(tilemap: TileMap, enemy_tiles, spawn_tile, tx, ty,
                brush, spike_dir_index):
    """
    brush: "empty", "block", "spike", "spawn",
           "enemy_slime", "enemy_bug", "enemy_poison", "enemy_dudada"
    """
    cols, rows = tilemap.cols, tilemap.rows
    if not (0 <= tx < cols and 0 <= ty < rows):
        return spawn_tile

    cell = tilemap.grid[tx][ty]

    # 0 = 빈공간(삭제)
    if brush == "empty":
        tilemap.grid[tx][ty] = None
        # 해당 타일의 적도 삭제
        enemy_tiles[:] = [e for e in enemy_tiles if not (e["tx"] == tx and e["ty"] == ty)]
        # 스폰도 삭제
        if spawn_tile is not None and spawn_tile == (tx, ty):
            spawn_tile = None
        return spawn_tile

    # 1 = 블럭
    if brush == "block":
        tilemap.grid[tx][ty] = ("block",)
        return spawn_tile

    # 2 = 가시 (스파이크 방향은 전역 인덱스 사용)
    if brush == "spike":
        direction = SPIKE_DIRS[spike_dir_index]
        tilemap.grid[tx][ty] = ("spike", direction)
        return spawn_tile

    # 7 = 스폰
    if brush == "spawn":
        spawn_tile = (tx, ty)
        return spawn_tile

    # 3~6 = 몬스터
    if brush.startswith("enemy_"):
        # 기존 적 삭제 후 새로 배치
        enemy_tiles[:] = [e for e in enemy_tiles if not (e["tx"] == tx and e["ty"] == ty)]
        etype = brush.split("_", 1)[1]  # "enemy_slime" -> "slime"
        enemy_tiles.append({"tx": tx, "ty": ty, "type": etype})
        return spawn_tile

    return spawn_tile


# --------------------------------------------------
# 메인
# --------------------------------------------------
def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("맵 에디터 - 0:빈 / 1:블럭 / 2:가시 / 3~6:몬스터 / 7:스폰")

    clock = pygame.time.Clock()

    # ----- 슬롯 선택 화면 -----
    slot = None
    selecting = True
    while selecting:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_1:
                    slot = 0
                    selecting = False
                elif e.key == pygame.K_2:
                    slot = 1
                    selecting = False
                elif e.key == pygame.K_3:
                    slot = 2
                    selecting = False
                elif e.key == pygame.K_4:
                    slot = 3
                    selecting = False

        screen.fill((0, 0, 0))
        draw_text(screen, "맵 슬롯 선택 (1~4)", 40, 40, (255, 255, 255))
        for i in range(4):
            draw_text(screen, f"{i+1}: {MAP_FILES[i]}", 60, 80 + i * 24, (200, 200, 200))
        pygame.display.flip()
        clock.tick(30)

    # ----- 맵 로드 -----
    tilemap, spawn_tile, enemy_tiles = load_map(slot)

    cam_x = 0
    cam_y = 0
    world_w = tilemap.cols * TILE
    world_h = tilemap.rows * TILE

    brush = "block"          # 기본 브러시
    spike_dir_index = 0      # 0=up,1=right,2=down,3=left

    painting = False

    running = True
    while running:
        dt = clock.tick(60)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False

                # 브러시 선택
                elif e.key == pygame.K_0:
                    brush = "empty"
                elif e.key == pygame.K_1:
                    brush = "block"
                elif e.key == pygame.K_2:
                    # 가시 브러시, 방향은 키 누를 때마다 회전
                    brush = "spike"
                    spike_dir_index = (spike_dir_index + 1) % len(SPIKE_DIRS)
                elif e.key == pygame.K_3:
                    brush = "enemy_slime"
                elif e.key == pygame.K_4:
                    brush = "enemy_bug"
                elif e.key == pygame.K_5:
                    brush = "enemy_poison"
                elif e.key == pygame.K_6:
                    brush = "enemy_dudada"
                elif e.key == pygame.K_7:
                    brush = "spawn"

                # 저장
                elif e.key == pygame.K_s:
                    save_map(slot, tilemap, spawn_tile, enemy_tiles)

            elif e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:  # 좌클릭
                    painting = True
                    mx, my = e.pos
                    wx = mx + cam_x
                    wy = my + cam_y
                    tx = wx // TILE
                    ty = wy // TILE
                    spawn_tile = apply_brush(tilemap, enemy_tiles, spawn_tile,
                                             tx, ty, brush, spike_dir_index)

            elif e.type == pygame.MOUSEBUTTONUP:
                if e.button == 1:
                    painting = False

        # 드래그로 칠하기
        if painting:
            mx, my = pygame.mouse.get_pos()
            wx = mx + cam_x
            wy = my + cam_y
            tx = wx // TILE
            ty = wy // TILE
            spawn_tile = apply_brush(tilemap, enemy_tiles, spawn_tile,
                                     tx, ty, brush, spike_dir_index)

        # 카메라 이동 (화살표 / WASD)
        keys = pygame.key.get_pressed()
        cam_speed = 10
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            cam_x -= cam_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            cam_x += cam_speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            cam_y -= cam_speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            cam_y += cam_speed

        cam_x = max(0, min(cam_x, max(0, world_w - WIDTH)))
        cam_y = max(0, min(cam_y, max(0, world_h - HEIGHT)))

        # ----- 그리기 -----
        screen.fill(COLOR_BG)

        # 보이는 영역의 타일 범위만 그리기 (IndexError 방지)
        start_tx = max(0, cam_x // TILE)
        end_tx = min(tilemap.cols, (cam_x + WIDTH) // TILE + 1)
        start_ty = max(0, cam_y // TILE)
        end_ty = min(tilemap.rows, (cam_y + HEIGHT) // TILE + 1)

        # 타일
        for tx in range(start_tx, end_tx):
            for ty in range(start_ty, end_ty):
                cell = tilemap.grid[tx][ty]
                sx = tx * TILE - cam_x
                sy = ty * TILE - cam_y
                rect = pygame.Rect(sx, sy, TILE, TILE)

                # 그리드
                pygame.draw.rect(screen, COLOR_GRID, rect, 1)

                if cell is None:
                    continue
                if cell[0] == "block":
                    pygame.draw.rect(screen, COLOR_BLOCK, rect)
                elif cell[0] == "spike":
                    direction = cell[1] if len(cell) > 1 else "up"
                    draw_spike_preview(screen, tx, ty, direction, cam_x, cam_y)

        # 스폰 지점
        if spawn_tile is not None:
            stx, sty = spawn_tile
            sx = stx * TILE + TILE // 2 - cam_x
            sy = sty * TILE + TILE // 2 - cam_y
            pygame.draw.circle(screen, COLOR_SPAWN, (sx, sy), TILE // 4)

        # 적들 (타입별 색상)
        for e in enemy_tiles:
            tx, ty = e["tx"], e["ty"]
            etype = e.get("type", "slime")
            sx = tx * TILE - cam_x
            sy = ty * TILE - cam_y
            rect = pygame.Rect(sx + 4, sy + 4, TILE - 8, TILE - 8)

            if etype == "slime":
                color = COLOR_SLIME
            elif etype == "bug":
                color = COLOR_BUG
            elif etype == "poison":
                color = COLOR_POISON
            elif etype == "dudada":
                color = COLOR_DUDADA
            else:
                color = (0, 0, 0)

            pygame.draw.rect(screen, color, rect)

        # UI 텍스트
        draw_text(screen, f"슬롯: {slot+1}  파일: {MAP_FILES[slot]}", 10, 10)
        draw_text(screen, f"브러시: {brush}", 10, 30)
        if brush == "spike":
            draw_text(screen, f"가시 방향: {SPIKE_DIRS[spike_dir_index]}", 10, 50)
        draw_text(screen, "S: 저장 / ESC: 종료", 10, HEIGHT - 30)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
