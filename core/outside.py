from config import (TILE, WIDTH, HEIGHT, TOWER_SCALE, OUTSIDE_PIECES,
                    OUTSIDE_GROUND, OUTSIDE_SINK, OUTSIDE_SIDE_GROUND, DOOR_X)
from core.tilemap import TileMap
from core.tower import Tower


class Outside:
    """탑 밖 (게임 시작 장소): 탑 겉면 앞의 땅을 화면 양끝까지 걸어 다니고, 1층 가운데 문으로 탑에 들어감.
    땅은 보이지 않는 벽('|') 줄로 만들고, 그림은 탑 겉면 + 탑 양옆으로 이어 그린 흙바닥"""
    def __init__(self):
        cols = WIDTH // TILE
        ground_rows = OUTSIDE_GROUND // TILE
        sky_rows = HEIGHT // TILE + 2
        rows = ['.' * cols] * sky_rows + ['|' * cols] * ground_rows       # 위쪽 줄부터
        self.tilemap = TileMap(rows)
        self.tower = Tower(OUTSIDE_PIECES, -OUTSIDE_SINK)
        self.image = self.tower.images[0]                                   # 1층 겉면 (양옆 흙바닥 조각을 잘라 씀)
        self.spawn = (DOOR_X, OUTSIDE_GROUND)
        self.left = self.tower.cx - self.tower.size / 2                     # 탑 그림 왼쪽 끝 (화면 x)
        self.right = self.tower.cx + self.tower.size / 2

    def draw(self):
        self.tower.draw(0)
        # 탑 양옆: 1층 겉면 그림 아래쪽(풀 + 흙) 조각을 화면 끝까지 이어 그림
        sx, sw, sh = OUTSIDE_SIDE_GROUND
        w, h = sw * TOWER_SCALE, sh * TOWER_SCALE
        y = -OUTSIDE_SINK + h / 2
        x = self.left - w / 2
        while x + w / 2 > 0:
            self.image.clip_draw(sx, 0, sw, sh, x, y, w, h)
            x -= w
        x = self.right + w / 2
        while x - w / 2 < WIDTH:
            self.image.clip_draw(sx, 0, sw, sh, x, y, w, h)
            x += w
