from pico2d import load_image

from config import HEIGHT, HUD_SCALE, HUD_MARGIN, HUD_GAP, HUD_MAX_TIME, HUD_WEAPON_SCALE

DIR = 'asset/hud'
# 글꼴: 12x16 칸에 글자가 하나씩, 그린 뒤 글자마다 정해진 만큼 펜을 옮김
GLYPHS = '0123456789:.m/%'
CELL_W, CELL_H = 12, 16
ADVANCE = {':': 6, '.': 6, 'm': 12, '/': 11, '%': 12}       # 나머지(숫자)는 11
PANEL_W, PANEL_H = 128, 32
TEXT_X, TEXT_Y = 36, 8                   # 패널 왼쪽 위에서 글자가 시작하는 자리
BEST_TEXT_X = 46                         # 최고기록 패널은 BEST 글자 뒤에서 시작
TEXT_PAD_R = 18                          # 글자 끝에서 패널 오른쪽 끝까지 최소 여백 (모자라면 패널을 늘림)
STRETCH = (64, 104)                      # 패널을 늘릴 때 이어 붙이는 가운데 종이 부분 (원본 x 범위). 양끝 장식은 그대로
WEAPONS = ('sword', 'gun')               # 무기 칸 그림: hud_weapon_<무기>.png (64x44)


class Hud:
    """화면 왼쪽 위에 경과 시간(시:분:초), 지금 높이(m)/꼭대기까지 진행률(%), 최고기록(m) 패널, 지금 든 무기 칸을 차례로 그림.
    최고기록은 이 객체가 살아 있는 동안(게임을 켜 둔 동안) 기억함"""
    def __init__(self):
        self.font = load_image(f'{DIR}/hud_font.png')
        self.time_panel = load_image(f'{DIR}/hud_panel_time.png')
        self.height_panel = load_image(f'{DIR}/hud_panel_distance.png')
        self.best_panel = load_image(f'{DIR}/hud_panel_best.png')
        self.weapons = {w: load_image(f'{DIR}/hud_weapon_{w}.png') for w in WEAPONS}
        self.best = 0                           # 지금까지 올라간 가장 높은 곳 (m)

    def record(self, height_m):
        """지금 높이로 최고기록을 갱신"""
        self.best = max(self.best, int(height_m))

    def draw(self, play_time, height_m, weapon, goal_m=None):
        """goal_m: 꼭대기(공주가 있는 바닥)까지 높이(m). 주면 지금 높이 옆에 '/진행률%'를 씀"""
        s = HUD_SCALE
        top = HEIGHT - HUD_MARGIN * s
        step = (PANEL_H + HUD_GAP) * s
        self._panel(self.time_panel, top, self.format_time(play_time))
        height = f'{max(0, int(height_m))}m'
        if goal_m:
            height += f'/{int(min(100.0, max(0.0, height_m / goal_m * 100)))}%'
        self._panel(self.height_panel, top - step, height)
        self._panel(self.best_panel, top - step * 2, f'{self.best}m', BEST_TEXT_X)
        # 무기 칸: 최고기록 패널 아래에 같은 간격으로, TAB으로 바꾸면 바로 다른 그림
        image = self.weapons[weapon]
        w, h = image.w * HUD_WEAPON_SCALE, image.h * HUD_WEAPON_SCALE
        image.draw_to_origin(HUD_MARGIN * s, top - step * 3 - h, w, h)

    @staticmethod
    def format_time(t):
        """시:분:초 (예: 01:23:45)"""
        sec = int(min(max(0.0, t), HUD_MAX_TIME))   # 초 단위로 버림
        return f'{sec // 3600:02d}:{sec // 60 % 60:02d}:{sec % 60:02d}'

    def _panel(self, image, top, text, text_x=TEXT_X):
        """패널 왼쪽 위가 (HUD_MARGIN, top)에 오도록 그리고 글자를 얹음 (글자는 패널 안 text_x부터)"""
        s = HUD_SCALE
        left = HUD_MARGIN * s
        bottom = top - PANEL_H * s
        width = max(PANEL_W, text_x + self.text_width(text) + TEXT_PAD_R)       # 글자가 길면 패널을 늘림
        a, b = STRETCH
        if width == PANEL_W:
            image.clip_draw_to_origin(0, 0, PANEL_W, PANEL_H, left, bottom, PANEL_W * s, PANEL_H * s)
        else:
            # 왼쪽(0~a) + 가운데 종이(a~b)를 모자란 만큼 이어 붙임 + 오른쪽 끝(b~)
            image.clip_draw_to_origin(0, 0, a, PANEL_H, left, bottom, a * s, PANEL_H * s)
            x, end = a, width - (PANEL_W - b)
            while x < end:
                w = min(b - a, end - x)
                image.clip_draw_to_origin(a, 0, w, PANEL_H, left + x * s, bottom, w * s, PANEL_H * s)
                x += w
            image.clip_draw_to_origin(b, 0, PANEL_W - b, PANEL_H, left + end * s, bottom, (PANEL_W - b) * s, PANEL_H * s)
        self.draw_text(text, left + text_x * s, top - (TEXT_Y + CELL_H) * s)

    @staticmethod
    def text_width(text):
        """HUD 글꼴로 쓴 글자의 폭 (원본 px)"""
        return sum(ADVANCE.get(ch, 11) for ch in text if ch in GLYPHS)

    def draw_text(self, text, x, bottom):
        """HUD 글꼴로 글자를 씀 (x, bottom = 첫 글자 왼쪽 아래, HUD_SCALE배). 엔딩 화면도 씀"""
        s = HUD_SCALE
        for ch in text:
            i = GLYPHS.find(ch)
            if i < 0:
                continue
            self.font.clip_draw_to_origin(i * CELL_W, 0, CELL_W, CELL_H, x, bottom, CELL_W * s, CELL_H * s)
            x += ADVANCE.get(ch, 11) * s
