import pygame
from config import TILE


# ==========================
# 블록 / 가시 공통 유틸
# ==========================
def load_cropped_scaled(path, w, h):
    """투명 여백을 잘라내고 원하는 크기로 스케일"""
    img = pygame.image.load(path).convert_alpha()
    crop = img.get_bounding_rect()          # Surface 의 visible 영역
    trimmed = img.subsurface(crop).copy()
    return pygame.transform.smoothscale(trimmed, (w, h))


# ==========================
# Block
# ==========================
class Block:
    _image = None

    def __init__(self, tx, ty):
        self.tx, self.ty = tx, ty
        self.rect = pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)

        if Block._image is None:
            # 202벽.png 를 한 타일 크기로
            Block._image = load_cropped_scaled("새 폴더/202벽.png", TILE, TILE)

    def draw(self, surf, cam_x, cam_y):
        surf.blit(Block._image, (self.rect.x - cam_x, self.rect.y - cam_y))


# ==========================
# Spike
# ==========================
class Spike:
    """
    image : 타일 1칸 전체
    rect  : 실제 데미지 판정(절반 크기)
    direction: "up", "down", "left", "right"
    """
    _img_up = None
    _img_down = None
    _img_left = None
    _img_right = None

    def __init__(self, tx, ty, direction="up"):
        self.tx, self.ty = tx, ty
        self.direction = direction

        x0, y0 = tx * TILE, ty * TILE
        s = TILE

        # 그리는 영역(이미지는 한 칸 전부)
        self.rect_draw = pygame.Rect(x0, y0, s, s)

        # ── 히트박스 : 한 타일의 절반 크기 ──
        h = s // 2
        if direction == "up":
            # 바닥에 박힌 가시 (위로 향함)
            self.rect = pygame.Rect(x0, y0 + s - h, s, h)
        elif direction == "down":
            # 천장에 박힌 가시 (아래로 향함)
            self.rect = pygame.Rect(x0, y0, s, h)
        elif direction == "left":
            # 왼쪽 벽에서 오른쪽을 향함
            self.rect = pygame.Rect(x0, y0, h, s)
        else:  # "right"
            # 오른쪽 벽에서 왼쪽을 향함
            self.rect = pygame.Rect(x0 + s - h, y0, h, s)

        # ── 이미지 준비 (처음 생성될 때만 로드) ──
        if Spike._img_down is None:
            base = load_cropped_scaled("새 폴더/201가시.png", TILE, TILE)
            # base 가 "↓" 를 향한다고 가정
            Spike._img_down = pygame.transform.rotate(base, 180)
            Spike._img_up = base
            Spike._img_left = pygame.transform.rotate(base, 90)     # ←
            Spike._img_right = pygame.transform.rotate(base, -90)    # →

        if direction == "up":
            self.image = Spike._img_up
        elif direction == "down":
            self.image = Spike._img_down
        elif direction == "left":
            self.image = Spike._img_left
        else:  # right
            self.image = Spike._img_right

    def touched(self, rect):
        return self.rect.colliderect(rect)

    def draw(self, surf, cam_x, cam_y):
        surf.blit(self.image,
                  (self.rect_draw.x - cam_x, self.rect_draw.y - cam_y))
        # 히트박스 확인용
        # pygame.draw.rect(surf, (0, 255, 0), self.rect.move(-cam_x, -cam_y), 1)


# ==========================
# TileMap
# ==========================
class TileMap:
    """
    grid[tx][ty] 내용:
      None                  : 빈칸
      ["block"]             : 블록
      ["spike", direction]  : 가시 (direction = "up"/"down"/"left"/"right")
    """
    def __init__(self, cols, rows):
        self.cols = cols
        self.rows = rows
        self.grid = [[["block"] for _ in range(rows)] for _ in range(cols)]

    def in_bounds(self, tx, ty):
        return 0 <= tx < self.cols and 0 <= ty < self.rows

    def build_geometry(self):
        blocks = []
        spikes = []

        for tx in range(self.cols):
            for ty in range(self.rows):
                cell = self.grid[tx][ty]
                if cell is None:
                    continue

                kind = cell[0]
                if kind == "block":
                    blocks.append(Block(tx, ty))
                elif kind == "spike":
                    if len(cell) >= 2:
                        direction = cell[1]
                    else:
                        direction = "up"   # 옛 맵 호환용
                    spikes.append(Spike(tx, ty, direction))

        return blocks, spikes
