from pico2d import load_image

from core.collision import overlap
from config import CELL, SCALE, TILE, HEIGHT, MINE_KNOCK, MINE_FLASH_TIME, MINE_FREEZE_TIME

SHEET = 'asset/trap/mine_{style}.png'      # 구간 무늬별 지뢰 (위에서부터 평소/빨간 불(안 씀)/밝은 불/폭발)
ROW_IDLE, ROW_FLASH, ROW_EXPLODE = 0, 2, 3
FLASH_FPS = 20
EXPLODE_FRAMES, EXPLODE_FPS = 8, 14
RESPAWN_TIME = 3.0           # 밟아서 터진 뒤 다시 생기기까지 (테스트용)
HALF_W, TRIGGER_H = 16, 18   # 밟았는지 / 칼·총알에 맞았는지 판정하는 범위
VIEW_MARGIN = CELL * SCALE   # 폭발 그림 크기만큼 여유를 두고 화면 밖인지 판단


class Mine:
    """밟으면 바로 폭발하면서 플레이어를 날려버리는 지뢰.
    얼음 구간 지뢰는 터지지 않고 밟은 플레이어를 얼려 버린 뒤 사라짐.
    칼이나 총알로 없앨 수 있고(터지지만 피해 없음), 없앤 지뢰는 화면 밖으로 벗어나면 다시 생김"""
    sheets = {}

    def __init__(self, tilemap, col, row):
        style = tilemap.style_at(col, row - 1)      # 밟고 있는 땅의 무늬에 맞춤
        if style not in Mine.sheets:
            Mine.sheets[style] = load_image(SHEET.format(style=style))
        self.sheet = Mine.sheets[style]
        self.freezes = tilemap.zone_at(row - 1) == 'frozen'     # 얼음 구간 지뢰
        self.x = (col + 0.5) * TILE
        self.y = row * TILE              # 아래 칸 바닥의 윗면
        self.state = 'armed'
        self.t = 0.0

    def rect(self):
        return self.x - HALF_W, self.y, self.x + HALF_W, self.y + TRIGGER_H

    def is_armed(self):
        return self.state == 'armed'

    def defuse(self):
        """칼이나 총알에 맞음: 터지는 모습만 보이고 플레이어는 피해 없음"""
        if self.is_armed():
            self.state, self.t = 'defused', 0.0

    def on_screen(self, cam_y):
        return self.y + VIEW_MARGIN > cam_y and self.y - VIEW_MARGIN < cam_y + HEIGHT

    def update(self, dt, player, cam_y):
        self.t += dt
        if self.state == 'armed':
            if player.on_ground and overlap(self.rect(), player.hitbox()):
                self.state, self.t = 'flash', 0.0      # 밟은 순간 밝은 불이 잠깐 켜졌다가 폭발
                if self.freezes:
                    player.freeze(MINE_FREEZE_TIME, lying_ok=True)    # 얼음 구간: 날아가지 않고 그 자리에서 얼어붙음 (넘어진 중이면 넘어진 자세로)
                else:
                    player.hit(*MINE_KNOCK, source_x=self.x)   # 보고 있는 방향 기준 뒤로 (넘어진 중이면 지뢰 반대쪽으로) 날아감
        elif self.state == 'flash' and self.t >= MINE_FLASH_TIME:
            self.state, self.t = ('gone' if self.freezes else 'explode'), 0.0    # 얼음 구간 지뢰는 폭발 없이 사라짐
        elif self.state == 'explode' and self.t >= EXPLODE_FRAMES / EXPLODE_FPS:
            self.state, self.t = 'gone', 0.0
        elif self.state == 'gone' and self.t >= RESPAWN_TIME:
            self.state, self.t = 'armed', 0.0
        elif self.state == 'defused' and self.t >= EXPLODE_FRAMES / EXPLODE_FPS:
            self.state, self.t = 'removed', 0.0
        elif self.state == 'removed' and not self.on_screen(cam_y):
            self.state, self.t = 'armed', 0.0     # 없앤 지뢰는 화면 밖으로 벗어나면 다시 생김

    def draw(self, cam_y):
        if self.state in ('gone', 'removed'):
            return
        if self.state == 'armed':
            row, frame = ROW_IDLE, int(self.t * 2) % 2      # 평소엔 불이 꺼진 어두운 모습 (빨간 불 깜빡임 없음)
        elif self.state == 'flash':
            row, frame = ROW_FLASH, int(self.t * FLASH_FPS) % 2
        else:
            row, frame = ROW_EXPLODE, min(EXPLODE_FRAMES - 1, int(self.t * EXPLODE_FPS))
        # 셀 안에서 지뢰 바닥이 중심보다 37px 아래에 있음.
        # 2px 더 내려서 타일 위쪽 투명한 잔디 끝부분 속에 묻히게 (캐릭터 발과 같은 높이)
        self.sheet.clip_draw(frame * CELL, self.sheet.h - (row + 1) * CELL, CELL, CELL,
                             self.x, self.y + (37 - 2) * SCALE - cam_y, CELL * SCALE, CELL * SCALE)
