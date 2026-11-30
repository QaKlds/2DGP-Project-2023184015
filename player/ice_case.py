from pico2d import load_image

from config import CELL, SCALE, ICE_FORM_FPS, ICE_CRACK_TIME, ICE_SHATTER_FPS

# 캐릭터 위에 덧그리는 얼음 (오른쪽 기준, 왼쪽은 뒤집어 그림).
# 한 줄 6칸, 0~5 차오름 / 6~7 금 감 / 8~10 깨짐. 위 두 줄은 보통, 아래 두 줄은 공주를 안았을 때 쓰는 넓은 얼음
SHEET = 'asset/player/ice_overlay_right.png'
COLS = 6
FORM_FRAMES = 6
CRACK_FRAMES = (6, 7)
SHATTER_FRAMES = (8, 9, 10)
WIDE_ROW = 2


class IceCase:
    """얼어붙은 플레이어를 감싸는 얼음: 얼면 차오르고, 풀리기 직전 금이 가고, 풀리면 그 자리에서 깨져 흩어짐"""
    image = None

    def __init__(self):
        if IceCase.image is None:
            IceCase.image = load_image(SHEET)
        self.t = 0.0            # 얼어붙은 뒤 지난 시간
        self.active = False     # 지금 플레이어가 얼어 있는지
        self.shatter = None     # 깨진 뒤 지난 시간 (깨지는 중이 아니면 None)
        self.pos = (0, 0, 1, False)     # 깨진 자리 (x, y, 방향, 넓은 얼음)

    def start(self):
        self.t, self.active, self.shatter = 0.0, True, None

    def update(self, dt, player, x, y, wide):
        """player.frozen 이 0이 되면 (시간이 다 됐거나 맞아서 깨짐) 지금 자리(x, y)에서 깨짐. wide: 넓은 얼음"""
        if self.active:
            self.t += dt
            if player.frozen <= 0:
                self.active = False
                self.shatter = 0.0
                self.pos = (x, y, player.facing, wide)
        elif self.shatter is not None:
            self.shatter += dt
            if int(self.shatter * ICE_SHATTER_FPS) >= len(SHATTER_FRAMES):
                self.shatter = None

    def draw_frozen(self, remaining, x, y, facing, wide):
        """얼어 있는 동안: x, y는 캐릭터 그림을 그린 자리"""
        if not self.active:
            return
        if remaining <= ICE_CRACK_TIME:
            frame = CRACK_FRAMES[0] if remaining > ICE_CRACK_TIME / 2 else CRACK_FRAMES[1]
        else:
            frame = min(FORM_FRAMES - 1, int(self.t * ICE_FORM_FPS))
        self.draw_frame(frame, x, y, facing, wide)

    def draw_shatter(self, cam_y):
        if self.shatter is None:
            return
        x, y, facing, wide = self.pos
        frame = SHATTER_FRAMES[min(len(SHATTER_FRAMES) - 1, int(self.shatter * ICE_SHATTER_FPS))]
        self.draw_frame(frame, x, y - cam_y, facing, wide)

    def draw_frame(self, frame, x, y, facing, wide):
        row = frame // COLS + (WIDE_ROW if wide else 0)
        bottom = self.image.h - (row + 1) * CELL
        flip = 'h' if facing < 0 else ''
        self.image.clip_composite_draw((frame % COLS) * CELL, bottom, CELL, CELL, 0, flip,
                                       x, y, CELL * SCALE, CELL * SCALE)
