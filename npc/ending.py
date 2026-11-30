from pico2d import load_image

from config import SCALE

SHEET = 'asset/ending/ending_hug.png'   # 칸 200x100, 주인공과 공주가 함께 그려진 그림 (asset/ending/ending_hug.json)
FRAME_W, FRAME_H = 200, 100
PRINCESS_SRC_X = 137        # 엔딩 그림 속 공주 몸 가운데 (원본 px) = 게임 속 공주의 x
HERO_SRC_X = 56             # 다가가기 첫 장의 주인공 발 중앙 (원본 px) = 그림으로 바뀌는 순간 플레이어 x
HUG_HERO_SRC_X = 122        # 껴안은 그림의 주인공 발 중앙 (원본 px) = 계속하기 뒤 공주를 안은 플레이어 x
FOOT_ROW, GRASS = 85, 2     # 발바닥 아래 끝 / 잔디 속에 묻는 깊이 (공주·적과 같은 기준)
# (줄, 장 수, 초당 장 수). 다가가기 → 껴안기 → 하트 말풍선 (0~2장이 한 번 나온 뒤 2~5장 반복)
APPROACH, HUG, HEART = (0, 10, 10), (1, 4, 6), (2, 6, 6)
HEART_LOOP_FROM = 2
PANEL_DELAY = 1.0           # 하트가 다 뜬 뒤(0~2장) 엔딩 화면 패널이 나오기까지 (초)
HEART_START = APPROACH[1] / APPROACH[2] + HUG[1] / HUG[2]
PANEL_TIME = HEART_START + (HEART_LOOP_FROM + 1) / HEART[2] + PANEL_DELAY


class Ending:
    """꼭대기 엔딩: 엔딩 발판(이동 범위가 없는 V 발판)을 밟으면 시작.
    lift  : 입력을 막고 발판이 공주 발밑 줄까지 올라감
    walk  : 플레이어가 저절로 공주 앞(엔딩 그림 첫 장의 주인공 자리)까지 걸어감
    scene : 플레이어와 공주 대신 엔딩 그림을 재생 (끝나면 하트가 계속 뜀)
    panel : 엔딩 화면(클리어 시간, 시작화면 / 계속하기)을 띄움. 그림은 뒤에서 계속 재생
    done  : 계속하기를 고른 뒤. 플레이어가 공주를 안은 채 평소처럼 움직임 (공주는 따로 그리지 않음)
            엔딩 발판은 밟을 때마다 아래(처음 자리)·위 끝 사이를 한 번씩 오감
    lift~panel 동안은 플레이어 입력을 받지 않음. 엔딩이 시작되면 시간은 끝까지 멈춤"""

    def __init__(self, elevator, princess):
        self.elevator, self.princess = elevator, princess
        self.state = None
        self.t = 0.0
        self.image = None

    @property
    def started(self):
        """엔딩이 시작됐는지 (시간 멈춤)"""
        return self.state is not None

    def locks_input(self):
        """플레이어 입력을 막는 중인지"""
        return self.state in ('lift', 'walk', 'scene', 'panel')

    def panel_open(self):
        return self.state == 'panel'

    def hides_actors(self):
        """플레이어·공주를 그리지 않고 엔딩 그림만 그리는 중인지"""
        return self.state in ('scene', 'panel')

    def carrying(self):
        """계속하기 뒤 플레이어가 공주를 안고 있는지 (공주를 따로 그리지 않음)"""
        return self.state == 'done'

    def start(self, player):
        self.state = 'lift'
        player.left = player.right = False
        player.cutscene = True                  # 엔딩 중에는 함정·적에 맞지 않음
        self.target_y = self.princess.y         # 발판 윗면 = 공주가 서 있는 바닥
        self.target_x = self.princess.x - (PRINCESS_SRC_X - HERO_SRC_X) * SCALE
        self.elevator.lift_to = self.target_y
        if self.image is None:
            self.image = load_image(SHEET)

    def load_extra(self, data):
        """저장된 게임을 불러온 뒤 (core/save_game): 엔딩이 시작된 뒤였으면 엔딩 그림을 불러 둠"""
        if self.state is not None and self.image is None:
            self.image = load_image(SHEET)

    def finish(self, player):
        """엔딩 화면에서 계속하기: 껴안은 그림의 주인공 자리에서 공주를 안은 플레이어로 바꿈"""
        self.state = 'done'
        player.x = self.princess.x - (PRINCESS_SRC_X - HUG_HERO_SRC_X) * SCALE
        player.facing = 1
        player.left = player.right = False
        player.cutscene = False
        player.carry_princess()
        self.elevator.start_shuttle(player)     # 엔딩 발판은 이제 밟을 때마다 위아래로 오감

    def update(self, dt, player):
        """플레이어 이동 전에 부름. 발판 이동은 MovingPlatform.update에서 lift_to를 보고 함"""
        if self.state is None:
            if self.elevator.carries(player):
                self.start(player)
            return
        self.t += dt
        if self.state == 'lift':
            player.left = player.right = False
            if self.elevator.y >= self.target_y:
                self.state = 'walk'
        elif self.state == 'walk':
            player.right = player.x < self.target_x
            if not player.right and player.on_ground:
                player.x, player.vx = self.target_x, 0.0
                player.facing = 1
                self.state, self.t = 'scene', 0.0
        elif self.state == 'scene' and self.t >= PANEL_TIME:
            self.state = 'panel'

    def frame(self):
        """지금 그릴 (줄, 장)"""
        t = self.t
        for row, frames, fps in (APPROACH, HUG):
            if t < frames / fps:
                return row, int(t * fps)
            t -= frames / fps
        row, frames, fps = HEART
        f = int(t * fps)
        if f >= frames:
            loop = frames - HEART_LOOP_FROM
            f = HEART_LOOP_FROM + (f - HEART_LOOP_FROM) % loop
        return row, f

    def draw(self, cam_y):
        if not self.hides_actors():
            return
        row, f = self.frame()
        x = self.princess.x + (FRAME_W / 2 - PRINCESS_SRC_X) * SCALE
        y = self.princess.y + (FOOT_ROW - FRAME_H / 2 - GRASS) * SCALE
        self.image.clip_draw(f * FRAME_W, self.image.h - (row + 1) * FRAME_H, FRAME_W, FRAME_H,
                             x, y - cam_y, FRAME_W * SCALE, FRAME_H * SCALE)
