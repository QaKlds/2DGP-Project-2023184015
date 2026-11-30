from pico2d import load_image

from config import SCALE, PLAYER_H, DOOR_HINT_FPS, DOOR_HINT_OFFSET

SHEET = 'asset/hint/hint_z_right.png'      # asset/hint/hint_z.json: 칸 56x52, 0줄 = 뜨기 4장, 1줄 = Z 누르기 4장 반복
FRAME_W, FRAME_H = 56, 52
POP_FRAMES, LOOP_FRAMES = 4, 4
TAIL = (7, 47)                              # 칸 안에서 꼬리(가장 작은 점)의 왼쪽 아래 (원본 px, 위에서부터)


class DoorHint:
    """문 앞에 서 있는 동안 머리 오른쪽 위에 뜨는 'Z를 누르세요' 말풍선. 문에서 벗어나면 바로 사라짐"""
    def __init__(self):
        self.image = load_image(SHEET)
        self.t = None           # 뜬 뒤 지난 시간 (안 떠 있으면 None)

    def update(self, dt, show):
        if not show:
            self.t = None
        elif self.t is None:
            self.t = 0.0
        else:
            self.t += dt

    def draw(self, player, cam_y):
        if self.t is None:
            return
        f = int(self.t * DOOR_HINT_FPS)
        row, frame = (0, f) if f < POP_FRAMES else (1, (f - POP_FRAMES) % LOOP_FRAMES)
        dx, dy = DOOR_HINT_OFFSET
        tail_x = player.x + dx                       # 꼬리를 머리 꼭대기 오른쪽 위에
        tail_y = player.y + PLAYER_H + dy - cam_y
        w, h = FRAME_W * SCALE, FRAME_H * SCALE
        cx = tail_x - TAIL[0] * SCALE + w / 2        # 칸 왼쪽 아래 기준으로 꼬리 자리만큼 옮겨 칸 가운데를 구함
        cy = tail_y - (FRAME_H - TAIL[1]) * SCALE + h / 2
        self.image.clip_draw(frame * FRAME_W, self.image.h - (row + 1) * FRAME_H, FRAME_W, FRAME_H, cx, cy, w, h)
