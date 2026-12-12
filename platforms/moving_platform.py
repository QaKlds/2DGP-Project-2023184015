import random

from pico2d import load_image

from config import TILE, TILE_SRC, PLAYER_HALF_W, MOVING_SPEED, MOVING_PAUSE, MOVING_FAST_SPEED, MOVING_FAST_ROWS

SOLID_H = int(20 * TILE / TILE_SRC)     # 발판 그림은 칸 위쪽 20px(원본)만 차지하므로 충돌도 그만큼만
ANIM_FPS = 4                            # 톱니가 돌고 화살표가 깜빡이는 속도


class MovingPlatform:
    """움직이는 발판: 가로로 이어진 칸들이 한 덩어리로 정해진 범위를 왕복.
    axis = 'x'(좌우) / 'y'(위아래). lo~hi = 발판 왼쪽 아래 칸이 갈 수 있는 범위 (열 또는 줄 번호).
    끝에 닿으면 MOVING_PAUSE 동안 멈췄다가 돌아섬. 위에 서 있는 플레이어를 함께 옮김.
    새 판을 시작할 때는 start_random으로 범위 안 아무 자리에서 아무 방향으로 출발"""
    sheets = {}

    def __init__(self, c0, c1, row, axis, lo, hi, style, ice):
        if style not in MovingPlatform.sheets:
            MovingPlatform.sheets[style] = load_image(f'asset/tiles/tiles_moving_{style}.png')
        self.sheet = MovingPlatform.sheets[style]
        self.width = (c1 - c0 + 1) * TILE
        self.axis = axis
        self.speed = MOVING_FAST_SPEED if row in MOVING_FAST_ROWS else MOVING_SPEED
        self.ice = ice
        self.x, self.y = c0 * TILE, (row + 1) * TILE          # 발판 왼쪽 위 (윗면)
        if axis == 'x':
            self.lo, self.hi = lo * TILE, hi * TILE
            start = self.x
        else:
            self.lo, self.hi = (lo + 1) * TILE, (hi + 1) * TILE
            start = self.y
        # 넓은 쪽으로 먼저 출발
        self.dir = 1 if self.hi - start >= start - self.lo else -1
        self.wait = 0.0
        self.t = 0.0
        self.riders = []      # 올라탄 원거리 적과 발판 왼쪽 끝에서의 거리 (enemy, dx)
        self.lift_to = None   # 엔딩 발판: 이 높이(윗면)까지 가서 멈춤 (Ending이 정함)
        self.home_y = self.y  # 엔딩 발판이 처음 놓인 높이 (아래쪽 끝)
        self.shuttle = None   # 엔딩 뒤: (아래 끝, 위 끝). 밟을 때마다 반대쪽 끝까지 한 번 움직임
        self.was_riding = False

    def start_random(self):
        """범위 안 무작위 자리·방향에서 출발 (태운 적도 같이 옮김). 엔딩 발판은 제자리"""
        if self.is_ending_lift() or self.lo == self.hi:
            return
        pos = random.uniform(self.lo, self.hi)
        if self.axis == 'x':
            self.x = pos
        else:
            self.y = pos
        self.dir = random.choice((1, -1))
        for enemy, _ in self.riders:
            self.place(enemy)

    def carry(self, enemy):
        """발판 위에 서 있는 적을 태움: 발판을 따라 움직이고, 리스폰도 발판 위 그 자리에서 함"""
        self.riders.append((enemy, enemy.spawn_x - self.x))
        enemy.carrier = self

    def place(self, enemy):
        """태운 적을 지금 발판 위 자기 자리로 옮김"""
        for e, dx in self.riders:
            if e is enemy:
                e.x, e.y = self.x + dx, self.y

    def rect(self):
        return self.x, self.y - SOLID_H, self.x + self.width, self.y

    def solid_rects(self):
        return [(self.rect(), self.ice)]

    def carries(self, player):
        """플레이어가 발판 위에 서 있는지"""
        return (player.on_ground and abs(player.y - self.y) < 1
                and player.x + PLAYER_HALF_W > self.x and player.x - PLAYER_HALF_W < self.x + self.width)

    def is_ending_lift(self):
        """이동 범위(_)가 없는 위아래 발판 = 엔딩 발판 (평소엔 멈춰 있음)"""
        return self.axis == 'y' and self.lo == self.hi

    def start_shuttle(self, player):
        """엔딩 뒤: 처음 높이와 지금(위) 높이 사이를 밟을 때마다 오가는 발판으로 바꿈"""
        self.shuttle = (self.home_y, self.y)
        self.lift_to = self.y
        self.was_riding = self.carries(player)

    def update(self, dt, tilemap, player):
        self.t += dt
        if self.lift_to is not None:
            # 엔딩 발판: 목표 높이까지 위에 선 플레이어를 태우고 감 (가는 중에는 방향을 바꿀 수 없음)
            riding = self.carries(player)
            if self.y == self.lift_to:
                # 멈춰 있을 때 새로 밟으면(내렸다가 다시 올라오면) 반대쪽 끝으로 출발
                if self.shuttle and riding and not self.was_riding:
                    low, high = self.shuttle
                    self.lift_to = low if self.y == high else high
                self.was_riding = riding
                return
            step = self.speed * dt
            new = min(self.lift_to, self.y + step) if self.lift_to > self.y else max(self.lift_to, self.y - step)
            if riding:
                player.y += new - self.y
            self.y = new
            self.was_riding = riding
            return
        if self.wait > 0:
            self.wait -= dt
            return
        riding = self.carries(player)
        pos = self.x if self.axis == 'x' else self.y
        new = pos + self.dir * self.speed * dt
        if new >= self.hi or new <= self.lo:
            new = min(self.hi, max(self.lo, new))
            self.dir = -self.dir
            self.wait = MOVING_PAUSE
        delta = new - pos

        if self.axis == 'x':
            self.x = new
        else:
            self.y = new
            # 올라오다 아래에서 플레이어 발에 닿으면 위로 받쳐 올림 (뚫고 지나가지 않게)
            if (not riding and delta > 0 and player.vy <= 0 and pos - 1 <= player.y <= new
                    and player.x + PLAYER_HALF_W > self.x and player.x - PLAYER_HALF_W < self.x + self.width):
                riding = True
                player.y = pos
        for enemy, _ in self.riders:
            self.place(enemy)
        if riding:
            # 올라탄 플레이어도 같이 움직임 (가로는 벽에 막힘)
            if self.axis == 'x':
                player.move_x(delta, tilemap)
            else:
                player.y += delta
                if not player.on_ground:
                    player.vy = 0.0
                    player.on_ground = True
                    player.on_landed(0.0, tilemap)

    def draw(self, cam_y, alpha=1.0):
        """alpha: 이만큼(0~1) 흐리게 (엔딩 뒤 꼭대기에서 바깥 그림이 보이는 동안 숨김)"""
        if alpha <= 0:
            return
        self.sheet.opacify(alpha)
        frame = int(self.t * ANIM_FPS) % 2
        n = int(round(self.width / TILE))
        for i in range(n):
            kind = 1 if n == 1 else 0 if i == 0 else 2 if i == n - 1 else 1   # 0 왼쪽 끝, 1 가운데, 2 오른쪽 끝
            self.sheet.clip_draw(kind * TILE_SRC, self.sheet.h - (frame + 1) * TILE_SRC, TILE_SRC, TILE_SRC,
                                 self.x + (i + 0.5) * TILE, self.y - TILE / 2 - cam_y, TILE, TILE)
