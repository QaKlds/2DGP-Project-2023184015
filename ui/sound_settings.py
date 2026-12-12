import json

from pico2d import (load_image, draw_rectangle, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_MOUSEMOTION,
                    SDL_BUTTON_LEFT, SDLK_UP, SDLK_DOWN, SDLK_LEFT, SDLK_RIGHT, SDLK_ESCAPE)
from pico2d import pico2d as pico_core
from sdl2 import SDL_SetRenderDrawBlendMode, SDL_BLENDMODE_BLEND

from config import WIDTH, HEIGHT, PAUSE_DIM
from core.sound import LEVELS
from ui.menu import CONFIRM_KEYS, draw_at

# 스타일별 그림 폴더: 배치는 그 폴더의 sound_ui.json (패널 왼쪽 위 기준, 그림은 원래 크기로 그림)
#   title: 시작화면용. BACK은 글자 양옆에 ▶ ◀ 커서
#   pause: 일시정지 메뉴용 (글씨가 큼). BACK은 일시정지 메뉴와 같은 버튼 그림
STYLE_DIRS = {'title': 'asset/sound_ui', 'pause': 'asset/sound_ui/pause'}
STEP = 5                        # ←→ 한 번에 바뀌는 크기 (%)
TRACK_GRAB = (10, 8)            # 바를 클릭·드래그로 잡는 여유 (가로, 세로 px)
BACK = len(LEVELS)              # 고른 항목 번호: 0~2 = 바, 3 = BACK


class SoundSettings:
    """시작화면·일시정지 메뉴의 SOUND 창: MASTER / MUSIC / EFFECTS 볼륨(0~100%)을 바꿈.
    ↑↓ 항목 선택, ←→ 5%씩, Enter·Z는 BACK에서 닫기, ESC는 언제든 닫기.
    마우스로 바를 클릭하거나 끌어서 바꾸고 BACK을 클릭하면 닫힘. 닫을 때 비율을 저장함.
    handle_event가 'close'를 돌려주면 닫힘"""
    def __init__(self, sound, style='title'):
        self.sound = sound
        folder = STYLE_DIRS[style]
        with open(f'{folder}/sound_ui.json', encoding='utf-8') as f:
            self.layout = json.load(f)
        img = lambda name: load_image(f'{folder}/{name}.png')
        self.panel, self.track, self.fill = img('sound_panel'), img('sound_track'), img('sound_fill')
        self.knob, self.digits, self.cursor = img('sound_knob'), img('sound_digits'), img('sound_cursor')
        # BACK: 버튼 그림이 있는 스타일(back_button)과 글자 양옆 커서 스타일(back)
        self.back_button = self.layout.get('back_button')
        if self.back_button:
            self.back, self.back_sel = img('sound_btn_back'), img('sound_btn_back_sel')
            self.cursor_dy = 0
        else:
            self.cursor_left = img('sound_cursor_left')
            self.cursor_dy = 1                   # 시작화면 스타일은 커서를 1px 내려야 글자와 맞음
        pw, ph = self.layout['panel']
        self.ox, self.oy = (WIDTH - pw) // 2, (HEIGHT - ph) // 2      # 패널 왼쪽 위 (화면 왼쪽 위 기준)
        self.selected = 0
        self.drag = None                # 마우스로 끌고 있는 바 번호

    # ---------------- 입력 ----------------
    def handle_event(self, e):
        if e.type == SDL_KEYDOWN:
            if e.key == SDLK_ESCAPE:
                return self.close()
            if e.key in (SDLK_UP, SDLK_DOWN):
                self.selected = (self.selected + (-1 if e.key == SDLK_UP else 1)) % (BACK + 1)
            elif e.key in (SDLK_LEFT, SDLK_RIGHT) and self.selected < BACK:
                name = LEVELS[self.selected]
                self.sound.set_level(name, self.sound.levels[name] + (STEP if e.key == SDLK_RIGHT else -STEP))
            elif e.key in CONFIRM_KEYS and self.selected == BACK:
                return self.close()
        elif e.type == SDL_MOUSEBUTTONDOWN and e.button == SDL_BUTTON_LEFT:
            mx, my = e.x - self.ox, e.y - self.oy
            i = self.track_at(mx, my)
            if i is not None:
                self.selected = self.drag = i
                self.drag_to(i, mx)
            elif self.on_back(mx, my):
                return self.close()
        elif e.type == SDL_MOUSEMOTION:
            mx, my = e.x - self.ox, e.y - self.oy
            if self.drag is not None:
                self.drag_to(self.drag, mx)
            else:
                i = self.track_at(mx, my)
                if i is not None:
                    self.selected = i
                elif self.on_back(mx, my):
                    self.selected = BACK
        elif e.type == SDL_MOUSEBUTTONUP:
            self.drag = None
        return None

    def close(self):
        self.drag = None
        self.sound.save_levels()
        return 'close'

    def track_at(self, mx, my):
        """패널 안 좌표(mx, my)에 있는 바 번호"""
        gx, gy = TRACK_GRAB
        for i, row in enumerate(self.layout['rows']):
            x, y, w, h = row['track']
            if x - gx <= mx <= x + w + gx and y - gy <= my <= y + h + gy:
                return i
        return None

    def on_back(self, mx, my):
        if self.back_button:
            (x, y), (w, h) = self.back_button['pos'], self.back_button['size']
        else:
            x, y, w, h = self.layout['back']['rect']
        return x <= mx <= x + w and y <= my <= y + h

    def drag_to(self, i, mx):
        x, _, w, _ = self.layout['rows'][i]['track']
        self.sound.set_level(LEVELS[i], round((mx - x) / w * 100))

    # ---------------- 그리기 ----------------
    def draw(self):
        # 뒤의 시작화면을 일시정지 메뉴처럼 어둡게 덮음
        SDL_SetRenderDrawBlendMode(pico_core.renderer, SDL_BLENDMODE_BLEND)
        draw_rectangle(0, 0, WIDTH, HEIGHT, 0, 0, 0, int(255 * PAUSE_DIM), filled=True)
        self.blit(self.panel, 0, 0)
        cell = self.layout['digit_cell'][0]
        for name, row in zip(LEVELS, self.layout['rows']):
            x, y, w, h = row['track']
            fx, fy = row['fill_offset']
            value = self.sound.levels[name]
            self.blit(self.track, x, y)
            fill_w = round(self.fill.w * value / 100)
            self.blit(self.fill, x + fx, y + fy, fill_w)
            self.blit(self.knob, x + fx + fill_w - self.knob.w // 2, y + h // 2 - self.knob.h // 2)
            text = str(value)
            cx = row['value_right'] - len(text) * cell                 # 숫자는 오른쪽 끝을 맞춤
            for ch in text:
                self.blit(self.digits, cx, row['value_y'], cell, self.layout['digits'].index(ch) * cell)
                cx += cell
        if self.back_button:
            self.blit(self.back_sel if self.selected == BACK else self.back, *self.back_button['pos'])
        if self.selected < BACK:
            cx, cy = self.layout['rows'][self.selected]['cursor']
            self.blit(self.cursor, cx, cy + self.cursor_dy)
        elif not self.back_button:                                     # BACK: 시작화면 버튼처럼 ▶ BACK ◀
            self.blit(self.cursor, *self.layout['back']['cursor'])
            self.blit(self.cursor_left, *self.layout['back']['cursor_right'])

    def blit(self, image, x, y, w=None, src_x=0):
        """그림(또는 왼쪽부터 w만큼, 시트에서는 src_x부터)의 왼쪽 위가 패널 (x, y)에 오도록 원래 크기로 그림"""
        w = image.w if w is None else w
        if w <= 0:
            return
        if w == image.w and src_x == 0:
            draw_at(image, self.ox + x, self.oy + y)
        else:
            image.clip_draw_to_origin(src_x, 0, w, image.h, self.ox + x, HEIGHT - (self.oy + y) - image.h, w, image.h)
