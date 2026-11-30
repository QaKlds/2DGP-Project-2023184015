import json

from pico2d import load_image

from config import SCALE, HEIGHT

DIR = 'asset/pavilion'
ONE_WAY_GAP = 0.01      # 발이 처마 윗면보다 이만큼 아래까지는 "위에 있음"으로 봄 (계산 오차)


class Pavilion:
    """탑 꼭대기의 정자 (asset/pavilion/pavilion.json). 그림 오른쪽 아래를 바닥 위 한 점(right, bottom)에 맞춰 1.5배로 그림.
    발판(계단 두 단, 의자, 처마, 위 난간, 꼭대기)을 밟고 올라갈 수 있음. 지붕 쪽 발판(처마부터 위)은 한쪽 발판:
    밑에서 점프하면 뚫고 올라가고, 위에 있을 때만 단단함 (지붕 위 난간에 처마 밑에서 머리가 부딪히지 않게).
    다른 발판과 같이 tilemap.platforms에 넣어 충돌 확인"""
    def __init__(self, right, bottom):
        self.image = load_image(f'{DIR}/pavilion.png')
        with open(f'{DIR}/pavilion.json', encoding='utf-8') as f:
            info = json.load(f)
        src_w, src_h = info['size']
        self.w, self.h = src_w * SCALE, src_h * SCALE
        self.left, self.bottom = right - self.w, bottom
        left = self.left
        # 발판: 원본 (x, 위에서부터 y, 폭, 높이) → 화면 사각형 (왼쪽, 아래, 오른쪽, 위)
        self.rects = []
        roof_y = min(p['y'] for p in info['platforms'] if p.get('oneWay'))     # 처마 높이 (원본, 위에서부터)
        for p in info['platforms']:
            l = left + p['x'] * SCALE
            t = bottom + (src_h - p['y']) * SCALE
            one_way = p['y'] <= roof_y              # 처마와 그보다 위(지붕 위 난간·꼭대기)는 한쪽 발판
            self.rects.append(((l, t - p['h'] * SCALE, l + p['w'] * SCALE, t), one_way))
        self.above = set()      # 지금 플레이어 발이 윗면보다 위에 있는 한쪽 발판 (그 발판만 단단함)

    def update(self, player):
        """플레이어 이동 전에 부름: 한쪽 발판은 플레이어가 그 위에 있을 때만 단단하게"""
        self.above = {i for i, ((l, b, r, t), one_way) in enumerate(self.rects)
                      if one_way and player.y >= t - ONE_WAY_GAP}

    def solid_rects(self):
        """충돌 사각형들 [(rect, 얼음 여부)] - tilemap.solids_in 이 함께 확인함"""
        return [(rect, False) for i, (rect, one_way) in enumerate(self.rects) if not one_way or i in self.above]

    def draw(self, cam_y):
        if self.bottom - cam_y > HEIGHT or self.bottom + self.h - cam_y < 0:
            return
        self.image.draw(self.left + self.w / 2, self.bottom + self.h / 2 - cam_y, self.w, self.h)
