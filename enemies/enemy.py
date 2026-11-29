from pico2d import load_image

from core.collision import overlap
from config import CELL, SCALE, TILE, ENEMY_RESPAWN_TIME, ENEMY_KNOCK, ENEMY_HIT_INTERVAL, PATROL_TURN_WAIT

MOVE_FPS, DIE_FPS, RESPAWN_FPS = 10, 12, 10


class Enemy:
    """모든 적이 함께 쓰는 부분: 죽음 → 5초 뒤 처음 자리에서 리스폰, 플레이어와 닿으면 피격"""
    images = {}                               # 시트는 처음 쓸 때 한 번만 불러서 공유
    SHEET = 'asset/enemy/monsters_right.png'  # 원본은 오른쪽을 보고 있음 (왼쪽은 뒤집어 그림)
    ROW_MOVE = ROW_DIE = ROW_RESPAWN = 0      # 시트에서 쓰는 줄 (자식 클래스가 정함)
    MOVE_FRAMES, DIE_FRAMES, RESPAWN_FRAMES = 6, 5, 5
    CONTACT_HIT = True                        # 몸에 닿으면 플레이어가 맞는지

    def __init__(self, x, y):
        if self.SHEET not in Enemy.images:
            Enemy.images[self.SHEET] = load_image(self.SHEET)
        self.sheet = Enemy.images[self.SHEET]
        self.spawn_x, self.spawn_y = x, y
        self.stand_still = None    # 한 칸짜리 자리라 걷지 않고 서 있는지 (처음 움직일 때 맵을 보고 정함)
        self.stand_facing = 1      # 한 칸 자리에서 바라볼 방향 (블록이 없는 쪽)
        self.carrier = None        # 올라타 있는 움직이는 발판 (있으면 그 발판을 따라 움직임)
        self.reset()

    def reset(self):
        """처음 자리로 되돌림 (리스폰할 때도 사용)"""
        self.hit_wait = 0.0        # 플레이어를 다시 때릴 수 있을 때까지 남은 시간
        self.x, self.y = self.spawn_x, self.spawn_y
        if self.carrier:
            self.carrier.place(self)       # 발판에 탄 적은 발판의 지금 자리에서 리스폰
        self.facing = 1
        self.turn_wait = 0.0       # 끝에 닿아 돌아서기 전까지 서 있는 남은 시간
        self.state, self.t = 'alive', 0.0

    def is_alive(self):
        return self.state == 'alive'

    def kill(self):
        if self.is_alive():
            self.state, self.t = 'dying', 0.0
            self.dead_time = 0.0

    # 자식 클래스가 정함
    def hitbox(self):
        raise NotImplementedError

    def move(self, dt, tilemap):
        raise NotImplementedError

    def draw_y(self):
        """시트 칸의 중심을 그릴 높이"""
        raise NotImplementedError

    def think(self, dt, tilemap, player):
        """살아 있는 동안 매 프레임 할 일 (기본: 움직이기만)"""
        self.move(dt, tilemap)

    def alive_frame(self):
        """살아 있을 때 그릴 (줄, 프레임). 서 있는 동안(끝에서 돌아서기 전·한 칸 자리)은 걷는 그림 첫 장으로 멈춤"""
        if self.turn_wait > 0 or self.stand_still:
            return self.ROW_MOVE, 0
        return self.ROW_MOVE, int(self.t * MOVE_FPS) % self.MOVE_FRAMES

    def check_one_cell(self, tilemap):
        """서 있는 칸 양옆으로 걸어갈 칸이 없으면(한 칸짜리 자리) True. 그때 바라볼 방향(블록이 없는 쪽)을 stand_facing에 정함.
        양쪽 다 비어 있거나 다 막혀 있으면 처음 보던 방향 그대로. 처음 한 번만 계산"""
        if self.stand_still is None:
            c, b = int(self.spawn_x // TILE), int(round(self.spawn_y / TILE))

            def walkable(col):
                return not tilemap.is_solid(col, b) and tilemap.is_solid(col, b - 1)

            self.stand_still = not (walkable(c - 1) or walkable(c + 1))
            if self.stand_still:
                left_open, right_open = not tilemap.is_solid(c - 1, b), not tilemap.is_solid(c + 1, b)
                self.stand_facing = (-1 if left_open else 1) if left_open != right_open else self.facing
        return self.stand_still

    def patrol(self, dt, tilemap, speed, half_w, height):
        """좌우로 걷다가 앞이 벽이거나 땅이 끝나면 PATROL_TURN_WAIT초 서 있다가 돌아섬 (고블린·궁수).
        한 칸짜리 자리면 걷지 않고 블록이 없는 쪽을 보고 서 있음"""
        if self.check_one_cell(tilemap):
            self.facing = self.stand_facing            # 리스폰해도 같은 방향을 봄
            return
        if self.turn_wait > 0:
            self.turn_wait -= dt
            if self.turn_wait <= 0:
                self.turn_wait = 0.0
                self.facing = -self.facing
            return
        prev_x = self.x
        self.x += self.facing * speed * dt
        front = self.x + self.facing * half_w
        # 몸 앞쪽 끝이 블록에 닿았는지. 한 칸 높이까지만 봄 (키가 한 칸보다 조금 커도 한 줄 높이 통로를 다닐 수 있게)
        blocked = bool(tilemap.solids_in(front - 1, self.y + 1, front + 1, self.y + min(height, TILE) - 1))
        # 앞발 바로 아래에 땅이 없는지
        no_ground = not tilemap.solids_in(front - 1, self.y - 2, front + 1, self.y - 1)
        if blocked or no_ground:
            # 앞이 막혔거나 낭떠러지면 이번에 움직인 만큼 되돌리고 잠깐 서 있다가 돌아섬
            self.x = prev_x
            self.turn_wait = PATROL_TURN_WAIT

    # ---------------- 갱신 ----------------
    def update(self, dt, tilemap, player):
        self.t += dt
        if self.state == 'alive':
            self.think(dt, tilemap, player)
            self.hit_wait = max(0.0, self.hit_wait - dt)
            if self.CONTACT_HIT and self.hit_wait == 0 and overlap(self.hitbox(), player.hitbox()):
                # 닿으면 맞고, 계속 닿아 있으면 ENEMY_HIT_INTERVAL 마다 다시 맞음. 넘어진 중이면 적 반대쪽으로 다시 밀려남
                player.hit(*ENEMY_KNOCK, source_x=self.x)
                self.hit_wait = ENEMY_HIT_INTERVAL
            return

        self.dead_time += dt
        if self.state == 'dying' and self.t >= self.DIE_FRAMES / DIE_FPS:
            self.state, self.t = 'dead', 0.0
        elif self.state == 'dead' and self.dead_time >= ENEMY_RESPAWN_TIME:
            self.reset()
            self.state, self.t = 'respawn', 0.0
        elif self.state == 'respawn' and self.t >= self.RESPAWN_FRAMES / RESPAWN_FPS:
            self.state, self.t = 'alive', 0.0

    # ---------------- 그리기 ----------------
    def draw(self, cam_y):
        if self.state == 'dead':
            return
        if self.state == 'alive':
            row, frame = self.alive_frame()
        elif self.state == 'dying':
            row, frame = self.ROW_DIE, min(self.DIE_FRAMES - 1, int(self.t * DIE_FPS))
        else:
            row, frame = self.ROW_RESPAWN, min(self.RESPAWN_FRAMES - 1, int(self.t * RESPAWN_FPS))
        flip = 'h' if self.facing < 0 else ''
        sheet = self.sheet
        sheet.clip_composite_draw(frame * CELL, sheet.h - (row + 1) * CELL, CELL, CELL, 0, flip,
                                  self.x, self.draw_y() - cam_y, CELL * SCALE, CELL * SCALE)

