import os

from pico2d import load_image

from config import TILE, TILE_SRC, SCALE, HEIGHT

# 타일 시트 안의 위치 (열, 행) - asset/tiles/tiles.json 참고
TOP = [(0, 0), (1, 0), (2, 0)]
TOP_LEFT_END, TOP_RIGHT_END = (3, 0), (4, 0)
FILL = [(5, 0), (6, 0), (5, 0), (6, 0), (7, 0)]
WALL_LEFT, WALL_RIGHT = (2, 1), (3, 1)
UNDER, UNDER_LEFT, UNDER_RIGHT = (4, 1), (5, 1), (6, 1)
FLOAT_LEFT, FLOAT_MID, FLOAT_RIGHT, FLOAT_SINGLE = (0, 2), (1, 2), (3, 2), (4, 2)
FLOAT_MID_B = (2, 2)

FLOAT_SOLID_H = int(20 * SCALE)     # 발판 그림은 타일 위쪽 20px만 차지하므로 충돌도 그만큼만

BLOCKS = '#I'          # 꽉 찬 블록
FLOATS = '=~'          # 얇은 발판
HALF = '-'             # 반 칸 발판 (칸 가운데 24px만 있음)
HALF_SRC_END = 8       # 반 칸 발판 그림: 1칸 발판 그림의 왼쪽 끝 8px + 오른쪽 끝 8px을 이어 붙임
HALF_W = HALF_SRC_END * 2 * SCALE      # 화면에서 반 칸 발판 폭 (24px)
DOT = 'o'              # 점 발판 (칸 가운데 16px만 있음, 발이 조금만 걸쳐도 섬)
DOT_W = 16             # 화면에서 점 발판 충돌 폭 (px)
DOT_SRC_END = 5        # 점 발판 그림: 1칸 발판 그림의 왼쪽 끝 5px + 오른쪽 끝 5px (화면 15px)
POST = 'O'             # 기둥 블록 (점 발판과 같은 폭 16px, 세로는 한 칸 꽉 참. 위아래로 이어 붙이면 긴 기둥)
POST_SRC_W = 10        # 기둥 그림: 블록 그림 가운데 10px만 잘라 씀 (화면 15px)
ICE = 'I~'             # 미끄러운 타일
TURRET = 'T'           # 레이저 장치 자리 (충돌만 하고 그림은 Laser가 그림)
RECEIVER = '*'         # 레이저 받는 장치
BAT_RANGE = ':'        # 박쥐가 날아다니는 범위 표시 (빈 칸 취급)
SHOOTERS = 'AKF'       # 원거리 적: A 고블린 궁수 / K 가고일 석상 / F 서리 마법사
CRUMBLE = 'C'          # 부서지는 발판 (가로로 이어진 칸이 한 덩어리)
MOVERS = {'H': 'x', 'V': 'y'}   # 움직이는 발판: H 좌우 / V 위아래 (가로로 이어진 칸이 한 덩어리)
MOVE_RANGE = '_'       # 움직이는 발판의 이동 범위 표시 (빈 칸 취급)
PRINCESS = 'Q'         # 꼭대기에서 기다리는 공주 (빈 칸 취급)
WALL = '|'             # 보이지 않는 벽 (탑 돌기둥 안쪽 경계. 막히기만 하고 그리지 않음)
# 45도 경사면 (asset/tiles/tiles_diag_*.png, 칸 번호 = 꽉 찬 모서리)
#   /  바닥 경사: 오른쪽이 높음 (오른쪽 아래가 꽉 참)     \  바닥 경사: 왼쪽이 높음 (왼쪽 아래가 꽉 참)
#   [  천장 경사: 오른쪽 아래가 비어 있음                  ]  천장 경사: 왼쪽 아래가 비어 있음
#   ^  삼각형 블록 (asset/tiles/tile_triangle_*_covered.png): 칸 가운데 위가 꼭짓점인 가파른 바닥 경사 두 개
#      (왼쪽 반은 /, 오른쪽 반은 \ 와 같고 기울기는 두 배). 위에 설 수 없고 밟으면 바깥쪽으로 미끄러져 내려감
PEAK = '^'
FLOOR_SLOPES = {'/': 1, '\\': -1, PEAK: 0}   # 값 = 경사면이 올라가는 방향 (미끄러지는 방향은 반대). 삼각형은 x 위치로 정함 (slope_dir)
CEIL_SLOPES = '[]'
SLOPES = '/\\[]' + PEAK
DIAG_INDEX = {'\\': 0, '/': 1, '[': 2, ']': 3}
LASER_CHARS = {
    'R': ('right', 'periodic'), 'L': ('left', 'periodic'),
    'U': ('up', 'periodic'),    'D': ('down', 'periodic'),
    'r': ('right', 'detect'),   'l': ('left', 'detect'),
    'u': ('up', 'detect'),      'd': ('down', 'detect'),
}


class TileMap:
    """글자 맵을 읽어서 타일을 그리고, 충돌 정보를 제공"""
    def __init__(self, rows, zones=((0, 'brick'),)):
        width = len(rows[0])
        for i, row in enumerate(rows):
            assert len(row) == width, f'맵 {i}번째 줄 길이가 다릅니다 ({len(row)} != {width})'

        self.cols, self.rows = width, len(rows)
        self.width, self.height = self.cols * TILE, self.rows * TILE
        self.start = (TILE * 2, TILE * 2)
        self.mines = []        # (col, row)
        self.lasers = []       # (col, row, direction, mode)
        self.receivers = set() # (col, row)
        self.goblins = []      # (col, row)
        self.bats = []         # (col, row, 범위 아래 줄, 범위 위 줄)
        self.shooters = []     # (글자, col, row, 처음 보는 방향) - 궁수 A / 가고일 K / 서리 마법사 F
        self.crumbles = []     # (첫 칸, 끝 칸, row)
        self.movers = []       # (첫 칸, 끝 칸, row, 축 'x'/'y', 범위 시작, 범위 끝)
        self.platforms = []    # 움직이거나 부서지는 발판 객체들 (게임이 만들어 넣음, 충돌 확인에 포함)
        self.walls_open = False   # True면 보이지 않는 벽('|')을 빈 칸으로 취급 (엔딩 뒤 꼭대기에서 탑 밖으로 뛰어내릴 때)
        self.princess = None   # (col, row) - 맵에 Q가 없으면 None

        # grid[row][col], row 0 = 맨 아래 줄
        lines = list(reversed(rows))
        self.grid = []
        for b, line in enumerate(lines):
            out = []
            for c, ch in enumerate(line):
                if ch == 'P':
                    self.start = ((c + 0.5) * TILE, b * TILE)
                    ch = '.'
                elif ch == 'M':
                    self.mines.append((c, b))
                    ch = '.'
                elif ch == PRINCESS:
                    self.princess = (c, b)
                    ch = '.'
                elif ch == 'G':
                    self.goblins.append((c, b))
                    ch = '.'
                elif ch == 'B':
                    # B 위아래로 이어진 ':' 칸까지가 박쥐가 날아다니는 범위
                    low = high = b
                    while low - 1 >= 0 and lines[low - 1][c] == BAT_RANGE:
                        low -= 1
                    while high + 1 < len(lines) and lines[high + 1][c] == BAT_RANGE:
                        high += 1
                    self.bats.append((c, b, low, high))
                    ch = '.'
                elif ch in SHOOTERS:
                    # 처음엔 탑 안쪽 가운데를 바라봄
                    self.shooters.append((ch, c, b, 1 if c < width / 2 else -1))
                    ch = '.'
                elif ch == BAT_RANGE or ch == MOVE_RANGE:
                    ch = '.'
                elif ch == CRUMBLE or ch in MOVERS:
                    # 가로로 이어진 같은 글자의 첫 칸에서 한 덩어리로 읽음
                    if c == 0 or line[c - 1] != ch:
                        c1 = c
                        while c1 + 1 < width and line[c1 + 1] == ch:
                            c1 += 1
                        if ch == CRUMBLE:
                            self.crumbles.append((c, c1, b))
                        else:
                            self.movers.append((c, c1, b, MOVERS[ch]) + self._move_range(lines, c, c1, b, MOVERS[ch]))
                    ch = '.'
                elif ch in LASER_CHARS:
                    self.lasers.append((c, b) + LASER_CHARS[ch])
                    ch = TURRET
                elif ch == RECEIVER:
                    self.receivers.add((c, b))
                    ch = TURRET
                out.append(ch)
            self.grid.append(out)

        # 구간별 타일 무늬: zones = [(시작 줄, 무늬), ...]  무늬 = wood / brick / frozen / gold
        self.zones = sorted(zones)
        self.sheets = {style: load_image(f'asset/tiles/tiles_{style}.png')
                       for style in ('wood', 'brick', 'frozen', 'gold')}
        self.diag_sheets = {style: load_image(f'asset/tiles/tiles_diag_{style}.png')
                            for style in ('wood', 'brick', 'frozen', 'gold')}
        # 풀·이끼가 덮인 경사 그림 (있는 무늬만): 바닥 경사는 위가, 천장 경사는 아래가 트여 있을 때 씀
        self.diag_top_sheets = {style: load_image(f'asset/tiles/tiles_diag_{style}_top.png')
                                for style in ('wood', 'brick', 'frozen', 'gold')
                                if os.path.exists(f'asset/tiles/tiles_diag_{style}_top.png')}
        self.peak_sheets = {style: load_image(f'asset/tiles/tile_triangle_{style}_covered.png')
                            for style in ('wood', 'brick', 'frozen', 'gold')}

    @staticmethod
    def _move_range(lines, c0, c1, b, axis):
        """발판 옆(좌우) 또는 위아래(첫 칸 기준)로 이어진 '_' 칸까지가 이동 범위. (범위 시작, 범위 끝) 반환
        좌우: 발판 왼쪽 끝 칸이 갈 수 있는 열 범위 / 위아래: 발판이 갈 수 있는 줄 범위
        발판 바로 위에 올라탄 원거리 적(A/K/F) 칸은 범위를 끊지 않고 이어지는 칸으로 봄"""
        if axis == 'x':
            lo, hi = c0, c1
            while lo - 1 >= 0 and lines[b][lo - 1] == MOVE_RANGE:
                lo -= 1
            while hi + 1 < len(lines[b]) and lines[b][hi + 1] == MOVE_RANGE:
                hi += 1
            return lo, hi - (c1 - c0)
        lo = hi = b
        while lo - 1 >= 0 and lines[lo - 1][c0] == MOVE_RANGE:
            lo -= 1
        while hi + 1 < len(lines) and (lines[hi + 1][c0] == MOVE_RANGE
                                       or (hi + 1 == b + 1 and lines[hi + 1][c0] in SHOOTERS)):
            hi += 1
        return lo, hi

    # ---------------- 조회 ----------------
    def at(self, c, b):
        if 0 <= c < self.cols and 0 <= b < self.rows:
            ch = self.grid[b][c]
            if ch == WALL and self.walls_open:
                return '.'   # 엔딩 뒤 꼭대기에서 점프한 동안: 기둥 안쪽 보이지 않는 벽을 지나갈 수 있음
            return ch
        return '#'           # 맵 밖은 벽 취급

    def is_solid(self, c, b):
        return self.at(c, b) != '.'

    def tile_rect(self, c, b):
        """타일의 충돌 사각형 (left, bottom, right, top) 또는 None. 경사면은 사각형이 아니라서 None"""
        ch = self.at(c, b)
        if ch == '.' or ch in SLOPES:
            return None
        l, bt = c * TILE, b * TILE
        if ch in FLOATS:
            return l, bt + TILE - FLOAT_SOLID_H, l + TILE, bt + TILE
        if ch == HALF:
            hl = l + (TILE - HALF_W) / 2
            return hl, bt + TILE - FLOAT_SOLID_H, hl + HALF_W, bt + TILE
        if ch == DOT:
            dl = l + (TILE - DOT_W) / 2
            return dl, bt + TILE - FLOAT_SOLID_H, dl + DOT_W, bt + TILE
        if ch == POST:
            dl = l + (TILE - DOT_W) / 2
            return dl, bt, dl + DOT_W, bt + TILE
        return l, bt, l + TILE, bt + TILE

    def solids_in(self, l, b, r, t):
        """주어진 사각형과 겹치는 충돌 사각형들: [(rect, 얼음 여부)]"""
        out = []
        for row in range(int(b // TILE), int(t // TILE) + 1):
            for col in range(int(l // TILE), int(r // TILE) + 1):
                rect = self.tile_rect(col, row)
                if rect and l < rect[2] and r > rect[0] and b < rect[3] and t > rect[1]:
                    out.append((rect, self.at(col, row) in ICE or self.zone_at(row) == 'frozen'))
        for p in self.platforms:
            for rect, ice in p.solid_rects():
                if l < rect[2] and r > rect[0] and b < rect[3] and t > rect[1]:
                    out.append((rect, ice))
        return out

    # ---------------- 경사면 ----------------
    def slope_height(self, c, b, x):
        """바닥 경사 칸 (c, b)에서 x 위치의 경사면 높이 (칸 밖의 x는 칸 끝으로 맞춤)"""
        rel = min(max(x - c * TILE, 0), TILE)
        ch = self.at(c, b)
        if ch == PEAK:
            return b * TILE + TILE - 2 * abs(rel - TILE / 2)
        if FLOOR_SLOPES[ch] > 0:
            return b * TILE + rel
        return b * TILE + TILE - rel

    def slope_dir(self, c, b, x):
        """바닥 경사 칸 (c, b)에서 x 위치의 경사면이 올라가는 방향 (1: 오른쪽이 높음, -1: 왼쪽이 높음)"""
        ch = self.at(c, b)
        if ch == PEAK:
            return 1 if x - c * TILE < TILE / 2 else -1
        return FLOOR_SLOPES[ch]

    def floor_slope(self, x, y, below, above=0.0):
        """x 위치에서 높이가 y-below ~ y+above 사이인 바닥 경사면 중 가장 높은 것: (높이, 올라가는 방향) 또는 None"""
        c = int(x // TILE)
        best = None
        for b in range(int((y + above) // TILE), int((y - below) // TILE) - 1, -1):
            if self.at(c, b) in FLOOR_SLOPES:
                h = self.slope_height(c, b, x)
                if y - below <= h <= y + above and (best is None or h > best[0]):
                    best = (h, self.slope_dir(c, b, x))
        return best

    def slopes_in(self, l, b, r, t):
        """사각형과 겹치는 칸 중 경사면 칸들: [(c, row, 글자)]"""
        out = []
        for row in range(int(b // TILE), int(t // TILE) + 1):
            for col in range(int(l // TILE), int(r // TILE) + 1):
                ch = self.at(col, row)
                if ch in SLOPES and l < (col + 1) * TILE and r > col * TILE and b < (row + 1) * TILE and t > row * TILE:
                    out.append((col, row, ch))
        return out

    def ceiling_slope_tops_in(self, l, b, r, t):
        """사각형과 겹치는, 윗면이 드러난 천장 경사 칸([ ])의 평평한 윗면: [(left, top, right, top)]
        천장 경사 칸은 윗변이 칸 폭 전체로 꽉 차 있어서, 그 위에 서면 평평한 땅과 같음"""
        out = []
        row_lo, row_hi = int(b // TILE) - 1, int(t // TILE)
        for row in range(row_lo, row_hi + 1):
            top = (row + 1) * TILE
            if not (b <= top <= t):
                continue
            for col in range(int(l // TILE), int(r // TILE) + 1):
                if self.at(col, row) in CEIL_SLOPES and not self.is_solid(col, row + 1) \
                        and l < (col + 1) * TILE and r > col * TILE:
                    out.append((col * TILE, top, (col + 1) * TILE, top))
        return out

    def point_in_slope(self, x, y):
        """점 (x, y)가 경사면 칸의 꽉 찬 부분 안에 있는지 (총알용)"""
        c, b = int(x // TILE), int(y // TILE)
        ch = self.at(c, b)
        if ch not in SLOPES:
            return False
        rx, ry = x - c * TILE, y - b * TILE
        if ch == PEAK:
            return ry < TILE - 2 * abs(rx - TILE / 2)
        if ch == '/':
            return ry < rx
        if ch == '\\':
            return ry < TILE - rx
        if ch == '[':
            return ry > rx
        return rx + ry > TILE

    def is_surface(self, c, b):
        """(c, b) 바로 위 칸이 비어 있으면 땅 윗면 (잔디·눈이 덮인 타일이 보이는 자리)"""
        return not self.is_solid(c, b + 1)

    def zone_at(self, b):
        """b줄이 속한 탑 구간의 무늬"""
        style = self.zones[0][1]
        for start, s in self.zones:
            if b >= start:
                style = s
        return style

    def zone_start(self, index):
        """index번째 구간(0부터)의 첫 발판 위 발 위치 (x, y). 첫 구간은 시작 위치.
        구간 시작 줄 이상에서 가장 낮은 평평한 땅(경사면 제외, 위 2칸이 빈 곳)의 가운데"""
        if index == 0:
            return self.start
        return self._ground_in_rows(range(self.zones[index][0], self.rows)) or self.start

    def spot_from_row(self, row, look_up=30):
        """순간이동용: 발이 row줄 이상(look_up줄 안)인 가장 낮은 평평한 땅의 가운데 (x, y).
        그 안에 없으면 row줄 아래로 가장 가까운 땅, 0줄이면 시작 위치"""
        if row <= 0:
            return self.start
        return (self._ground_in_rows(range(row - 1, min(self.rows, row + look_up)))
                or self._ground_in_rows(range(row - 2, -1, -1)) or self.start)

    def _ground_in_rows(self, rows):
        """주어진 줄 순서대로 보면서 처음 찾은 평평한 땅(경사면 제외, 위 2칸이 빈 곳) 위 발 위치.
        같은 줄에 발판이 여러 개면 맨 왼쪽 발판의 가운데"""
        for b in rows:
            run = [c for c in range(self.cols)
                   if self.at(c, b) in BLOCKS + FLOATS + HALF + DOT + POST
                   and not self.is_solid(c, b + 1) and not self.is_solid(c, b + 2)]
            if run:
                end = 0
                while end + 1 < len(run) and run[end + 1] == run[end] + 1:
                    end += 1
                c = (run[0] + run[end]) / 2
                return (c + 0.5) * TILE, (b + 1) * TILE
        return None

    def style_at(self, c, b):
        """(c, b) 주변 8칸에 얼음이 있으면 'frozen', 아니면 그 줄의 구간 무늬 - 레이저 장치 무늬를 주변 땅에 맞추는 용도"""
        for dc in (-1, 0, 1):
            for db in (-1, 0, 1):
                if self.at(c + dc, b + db) in ICE:
                    return 'frozen'
        return self.zone_at(b)

    def ray(self, c, b, dc, db):
        """(c, b) 다음 칸부터 (dc, db) 방향으로 진행. (지나간 빈 칸들, 막힌 칸) 반환. 레이저 길이 계산용"""
        cells = []
        c, b = c + dc, b + db
        while not self.is_solid(c, b):
            cells.append((c, b))
            c, b = c + dc, b + db
        return cells, (c, b)

    # ---------------- 그리기 ----------------
    def _pick(self, c, b, ch):
        # 블록 사이에 박힌 레이저 장치는 같은 블록으로 보고 이어지게 그림 (장치 주변에 끊긴 모서리가 안 생기게)
        # 삼각형 블록은 아랫변만 꽉 차 있어서, 바로 아래 블록하고만 이어짐
        same = lambda cc, bb: self.at(cc, bb) == ch or (ch in BLOCKS and (
            self.at(cc, bb) in TURRET + SLOPES.replace(PEAK, '') or (self.at(cc, bb) == PEAK and bb == b + 1)))
        up, down, left, right = same(c, b + 1), same(c, b - 1), same(c - 1, b), same(c + 1, b)
        if ch in FLOATS:
            if not left and not right:
                return FLOAT_SINGLE
            if not left:
                return FLOAT_LEFT
            if not right:
                return FLOAT_RIGHT
            return FLOAT_MID if c % 2 else FLOAT_MID_B
        if not up:
            if not left and right:
                return TOP_LEFT_END
            if not right and left:
                return TOP_RIGHT_END
            return TOP[c % 3]
        if not down:
            if not left:
                return UNDER_LEFT
            if not right:
                return UNDER_RIGHT
            return UNDER
        if not left:
            return WALL_LEFT
        if not right:
            return WALL_RIGHT
        return FILL[(c * 7 + b * 13) % len(FILL)]

    def draw(self, cam_y, alpha=1.0):
        """alpha: 블록을 이만큼(0~1) 흐리게 (엔딩 뒤 꼭대기에서 바깥 그림이 보이는 동안 블록을 숨김)"""
        if alpha <= 0:
            return
        for sheets in (self.sheets, self.diag_sheets, self.diag_top_sheets, self.peak_sheets):
            for img in sheets.values():
                img.opacify(alpha)
        first = max(0, int(cam_y // TILE))
        last = min(self.rows - 1, int((cam_y + HEIGHT) // TILE) + 1)
        for b in range(first, last + 1):
            sy = b * TILE + TILE / 2 - cam_y
            for c in range(self.cols):
                ch = self.grid[b][c]
                if ch in BLOCKS or ch in FLOATS:
                    col, row = self._pick(c, b, ch)
                    img = self.sheets['frozen' if ch in ICE else self.zone_at(b)]
                    img.clip_draw(col * TILE_SRC, img.h - (row + 1) * TILE_SRC, TILE_SRC, TILE_SRC,
                                  c * TILE + TILE / 2, sy, TILE, TILE)
                elif ch == HALF:
                    self._draw_half(c * TILE + TILE / 2, sy, self.sheets[self.zone_at(b)])
                elif ch == DOT:
                    self._draw_half(c * TILE + TILE / 2, sy, self.sheets[self.zone_at(b)], DOT_SRC_END)
                elif ch == POST:
                    self._draw_post(c, b, sy)
                elif ch == PEAK:
                    img = self.peak_sheets[self.style_at(c, b)]
                    img.draw(c * TILE + TILE / 2, sy, TILE, TILE)
                elif ch in SLOPES:
                    style = self.style_at(c, b)
                    open_side = b + 1 if ch in FLOOR_SLOPES else b - 1     # 경사면이 향하는 쪽 칸
                    if style in self.diag_top_sheets and not self.is_solid(c, open_side):
                        img = self.diag_top_sheets[style]
                    else:
                        img = self.diag_sheets[style]
                    img.clip_draw(DIAG_INDEX[ch] * TILE_SRC, 0, TILE_SRC, TILE_SRC,
                                  c * TILE + TILE / 2, sy, TILE, TILE)

    def _draw_post(self, c, b, sy):
        """기둥 블록: 그 구간 블록 그림의 가운데를 좁게 잘라 그림. 위가 비어 있으면 윗면(풀·이끼) 그림, 아니면 속 그림"""
        img = self.sheets[self.zone_at(b)]
        col, row = TOP[c % 3] if not self.is_solid(c, b + 1) else FILL[(c * 7 + b * 13) % len(FILL)]
        left = col * TILE_SRC + (TILE_SRC - POST_SRC_W) // 2
        img.clip_draw(left, img.h - (row + 1) * TILE_SRC, POST_SRC_W, TILE_SRC,
                      c * TILE + TILE / 2, sy, POST_SRC_W * SCALE, TILE)

    def _draw_half(self, cx, cy, img, end=HALF_SRC_END):
        """1칸 발판 그림의 양쪽 끝(end px씩)만 이어 붙여서 작은 발판으로 그림 (반 칸 발판: 8px씩, 점 발판: 3px씩)"""
        col, row = FLOAT_SINGLE
        bottom = img.h - (row + 1) * TILE_SRC
        part = end * SCALE                              # 화면에서 한쪽 조각 폭
        img.clip_draw(col * TILE_SRC, bottom, end, TILE_SRC,
                      cx - part / 2, cy, part, TILE)
        img.clip_draw(col * TILE_SRC + TILE_SRC - end, bottom, end, TILE_SRC,
                      cx + part / 2, cy, part, TILE)
