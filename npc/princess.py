from pico2d import load_image

from config import CELL, SCALE, TILE

FOOT_ROW = 85                 # 시트 칸 안에서 발바닥 아래 끝 (원본 px)
GRASS = 2                     # 발을 타일 위쪽 잔디 속에 묻는 깊이 (원본 px, 적·캐릭터와 같은 기준)


class Princess:
    """탑 꼭대기에서 플레이어를 기다리는 공주. 움직이지 않고 플레이어 쪽을 바라보며 서 있음 (충돌 없음)"""
    image = None
    SHEET = 'asset/princess/princess_right.png'    # 오른쪽을 보는 그림 (왼쪽은 뒤집어 그림)

    def __init__(self, col, row):
        if Princess.image is None:
            Princess.image = load_image(self.SHEET)
        self.x, self.y = (col + 0.5) * TILE, row * TILE     # 발이 아래 칸 바닥 윗면에 닿게
        self.facing = -1

    def update(self, player):
        self.facing = 1 if player.x >= self.x else -1

    def draw(self, cam_y):
        flip = 'h' if self.facing < 0 else ''
        draw_y = self.y + (FOOT_ROW - 50 - GRASS) * SCALE
        Princess.image.clip_composite_draw(0, 0, CELL, CELL, 0, flip,
                                           self.x, draw_y - cam_y, CELL * SCALE, CELL * SCALE)
