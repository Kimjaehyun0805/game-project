# level.py

import json
import os

from config import TILE, WORLD_COLS, WORLD_ROWS, MAP_FILES
from tiles import TileMap


# level.py
import json
from config import TILE
from tiles import TileMap


def load_level(slot: int = 1):
    """
    map{slot}.json 을 읽어서
    - TileMap (타일 정보)
    - blocks, spikes
    - spawn 픽셀 좌표 (x, y)
    - enemy_specs (적 스펙 리스트: dict들의 리스트)
    를 반환한다.
    """
    filename = f"map{slot}.json"

    with open(filename, "r", encoding="utf-8") as f:
        data = json.load(f)

    # ----- 타일 그리드 불러오기 -----
    tiles = data["tiles"]           # [cols][rows] 구조
    world_cols = len(tiles)
    world_rows = len(tiles[0]) if world_cols > 0 else 0

    tilemap = TileMap(world_cols, world_rows)
    tilemap.grid = tiles

    # ----- 스폰 지점 불러오기 -----
    if "spawn_px" in data:
        sx, sy = data["spawn_px"]
        spawn_px = (sx, sy)
    elif "spawn" in data:
        tx, ty = data["spawn"]
        spawn_px = (tx * TILE, ty * TILE)
    else:
        spawn_px = (0, 0)

    # ----- 적 정보 불러오기 (여러 형식 지원) -----
    raw_enemies = data.get("enemies", [])
    enemy_specs = []

    for e in raw_enemies:
        # 새 형식: {"tx": .., "ty": .., "type": "slime" ...}
        if isinstance(e, dict):
            if "tx" in e and "ty" in e:
                enemy_specs.append({
                    "tx": e["tx"],
                    "ty": e["ty"],
                    "type": e.get("type", "slime")
                })
            # 픽셀 기반 dict: {"x": .., "y": .., "type": ..}
            elif "x" in e and "y" in e:
                enemy_specs.append({
                    "x": e["x"],
                    "y": e["y"],
                    "type": e.get("type", "slime")
                })

        # 옛날 형식: [px, py] 또는 [px, py, "bug"]
        elif isinstance(e, (list, tuple)) and len(e) >= 2:
            px, py = e[0], e[1]
            etype = "slime"
            if len(e) >= 3:
                etype = e[2]
            enemy_specs.append({
                "x": px,
                "y": py,
                "type": etype
            })

    # ----- 블럭/가시 실제 오브젝트 생성 -----
    blocks, spikes = tilemap.build_geometry()

    return tilemap, blocks, spikes, spawn_px, enemy_specs
