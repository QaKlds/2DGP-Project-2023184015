from pico2d import load_image, draw_rectangle
from pico2d import pico2d as pico_core
from sdl2 import SDL_SetRenderDrawBlendMode, SDL_BLENDMODE_BLEND

from config import WIDTH, HEIGHT, PAUSE_DIM, HUD_SCALE
from ui.menu import ButtonMenu, draw_at
from ui.hud import CELL_H

DIR = 'asset/end'
# 배치는 asset/end/end_screen.json 참고. 패널을 화면 가운데에 두고, 위치는 패널 왼쪽 위 기준
BUTTONS = [('main_menu', (50, 256)), ('continue', (50, 352))]
TIME_POS = (164, 184)          # 클리어 시간 글자가 시작하는 자리 (HUD 글꼴 2배)


class EndScreen(ButtonMenu):
    """엔딩 그림 위에 어둡게 덮고 THE END 패널(클리어 시간, 시작화면 / 계속하기)을 그림.
    handle_event가 'main_menu' / 'continue' 를 돌려줌. 처음엔 '계속하기'를 고른 상태"""
    def __init__(self, hud):
        self.hud = hud                          # 클리어 시간을 HUD 글꼴로 씀
        self.panel = load_image(f'{DIR}/end_panel.png')
        self.px = (WIDTH - self.panel.w) // 2
        self.py = (HEIGHT - self.panel.h) // 2
        img = lambda name: load_image(f'{DIR}/end_btn_{name}.png')
        buttons = [(name, (self.px + x, self.py + y), img(name), img(f'{name}_sel')) for name, (x, y) in BUTTONS]
        super().__init__(buttons, selected=1)

    @staticmethod
    def format_time(t):
        """분:초.1/100초 (예: 12:34.56)"""
        cs = int(max(0.0, t) * 100)
        return f'{cs // 6000:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'

    def draw(self, clear_time):
        SDL_SetRenderDrawBlendMode(pico_core.renderer, SDL_BLENDMODE_BLEND)
        draw_rectangle(0, 0, WIDTH, HEIGHT, 0, 0, 0, int(255 * PAUSE_DIM), filled=True)
        draw_at(self.panel, self.px, self.py)
        x, y = TIME_POS
        self.hud.draw_text(self.format_time(clear_time), self.px + x, HEIGHT - (self.py + y) - CELL_H * HUD_SCALE)
        self.draw_buttons()
