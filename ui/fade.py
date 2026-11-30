from pico2d import draw_rectangle
from pico2d import pico2d as pico_core
from sdl2 import SDL_SetRenderDrawBlendMode, SDL_BLENDMODE_BLEND

from config import WIDTH, HEIGHT, FADE_TIME


class Fade:
    """화면을 검게 어둡게 했다가(FADE_TIME) 다시 밝힘(FADE_TIME). 가장 어두운 순간에 할 일(on_dark)을 한 번 실행"""
    def __init__(self):
        self.t = None           # 시작한 뒤 지난 시간 (안 하는 중이면 None)
        self.on_dark = None

    def start(self, on_dark):
        self.t, self.on_dark = 0.0, on_dark

    def active(self):
        return self.t is not None

    def update(self, dt):
        if self.t is None:
            return
        self.t += dt
        if self.on_dark and self.t >= FADE_TIME:
            self.on_dark()
            self.on_dark = None
        if self.t >= 2 * FADE_TIME:
            self.t = None

    def draw(self):
        if self.t is None:
            return
        level = 1 - abs(self.t - FADE_TIME) / FADE_TIME          # 0 → 1(가장 어두움) → 0
        SDL_SetRenderDrawBlendMode(pico_core.renderer, SDL_BLENDMODE_BLEND)     # pico2d는 기본으로 투명도를 섞지 않아서 직접 켬
        draw_rectangle(0, 0, WIDTH, HEIGHT, 0, 0, 0, int(255 * max(0.0, min(1.0, level))), filled=True)
