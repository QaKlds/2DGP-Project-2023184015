from pico2d import load_image

from config import (TILE, TOWER_DIR, TOWER_SCALE, TOWER_PIECE, TOWER_PILLAR,
                    TOWER_INNER_COL, TOWER_INNER_COLS, TOWER_PIECES, HEIGHT)


class Tower:
    """맵 뒤에 그리는 탑 그림. 조각을 아래부터 쌓고, 기둥 안쪽 가운데에 플레이 공간이 오도록 위치를 맞춤.
    pieces를 바꾸면 탑 바깥 겉면, offset_y만큼 전체를 위아래로 옮겨 그림"""
    def __init__(self, pieces=TOWER_PIECES, offset_y=0):
        self.images = [load_image(f'{TOWER_DIR}/{name}.png') for name in pieces]
        self.size = TOWER_PIECE * TOWER_SCALE
        self.offset_y = offset_y
        inner_w = (TOWER_PIECE - 2 * TOWER_PILLAR) * TOWER_SCALE
        slack = (inner_w - TOWER_INNER_COLS * TILE) / 2           # 칸으로 다 못 채운 양옆 여백
        inner_left = TOWER_INNER_COL * TILE - slack
        self.cx = inner_left - TOWER_PILLAR * TOWER_SCALE + self.size / 2
        self.height = self.size * len(self.images)

    def draw_over_top(self, image, cam_y, alpha, offset_y=0):
        """맨 위 조각 자리에 다른 그림을 alpha(0~1) 만큼 겹쳐 그림. offset_y만큼 위아래로 옮김"""
        if alpha <= 0:
            return
        bottom = (len(self.images) - 1) * self.size + self.offset_y + offset_y
        if bottom > cam_y + HEIGHT or bottom + self.size < cam_y:
            return
        image.opacify(alpha)
        image.draw(self.cx, bottom + self.size / 2 - cam_y, self.size, self.size)

    def draw(self, cam_y, top_alpha=1.0):
        """top_alpha: 맨 위 조각만 이만큼(0~1) 흐리게 (다른 그림으로 바뀌는 중)"""
        last = len(self.images) - 1
        for i, img in enumerate(self.images):
            bottom = i * self.size + self.offset_y
            if bottom > cam_y + HEIGHT or bottom + self.size < cam_y:
                continue
            if i == last:
                img.opacify(top_alpha)
            img.draw(self.cx, bottom + self.size / 2 - cam_y, self.size, self.size)
