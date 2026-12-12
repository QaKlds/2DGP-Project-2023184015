import os
import sys

from pico2d import *
import pico2d.pico2d
from sdl2 import SDL_SetWindowFullscreen, SDL_WINDOW_FULLSCREEN_DESKTOP, SDL_RenderSetLogicalSize

from config import (WIDTH, HEIGHT, FULLSCREEN, TILE, PLAYER_H, TICK, MAX_FRAME_TIME,
                    DOOR_X, DOOR_HALF_W, OUTSIDE_GROUND,
                    TOWER_DIR, OUTSIDE_PIECES, ROOF_VIEW_TIME, ROOF_OFFSET,
                    TOWER_INNER_COL, TOWER_INNER_COLS, PAVILION_GAP_COLS, SFX_FAR, SFX_FAR_SCALE)
from level_data import ROOM_MAP, ROOM_ZONES
from core.camera import Camera
from core.collision import overlap
from core.tilemap import TileMap
from core.tower import Tower
from core.outside import Outside
from core import save_game
from core.sound import Sound
from player.player import Player
from player.bullet import Bullet
from enemies.goblin import Goblin
from enemies.bat import Bat
from enemies.archer import Archer
from enemies.gargoyle import Gargoyle
from enemies.frost_mage import FrostMage
from enemies.projectile import Projectile
from traps.laser import Laser
from traps.mine import Mine
from platforms.crumble_platform import CrumblePlatform
from platforms.moving_platform import MovingPlatform
from platforms.pavilion import Pavilion
from npc.princess import Princess
from npc.ending import Ending
from ui.hud import Hud
from ui.pause import PauseMenu
from ui.title import TitleScreen
from ui.sound_settings import SoundSettings
from ui.end_screen import EndScreen
from ui.fade import Fade
from ui.door_hint import DoorHint

# ---------------------------------------------------------------
# 시작화면: ↑↓ 또는 마우스로 고르고 Enter / Z / 클릭으로 결정 (START = 게임 시작, SOUND = 볼륨 설정 창, QUIT·ESC = 종료)
# 게임 (함정 + 적 테스트). 탑 밖 문 앞에서 시작
#   Z (1층 가운데 문 앞) : 탑에 들어가기 / 밖으로 나가기 (화면이 어두워졌다 밝아짐, 칼은 안 휘두름)
#   ←→ : 이동          ↑ : 점프 (짧게 누르면 낮은 점프)      Z : 공격
#   TAB : 무기 교체 (칼 <-> 총)       X : 제자리 넘어지기
#   R   : 시작 위치(탑 밖 문 앞)로 돌아가기        ESC : 일시정지 메뉴 (계속하기 / 다시 시작 / 시작화면 / 종료, ESC 다시 누르면 계속)
# 저장: 일시정지 메뉴에서 시작화면·종료를 고르거나 창을 닫으면 모든 상태를 save.json에 저장, 다음에 START 하면 이어서 함.
#       일시정지 메뉴의 다시 시작은 저장을 지우고 새 판 (맵을 고친 뒤에는 저장이 맞지 않아 새 판으로 시작)
#   0~9 : 그 숫자 x 100줄 높이 위의 첫 발판으로 순간이동 (테스트용, 0 = 탑 안 1층 문 앞, 6 = 574줄 블록 위)
# 엔딩: 이동 범위 없는 V 발판을 밟으면 입력이 막히고 공주 앞까지 저절로 가서 껴안음 (시간 멈춤)
#       하트가 뜬 뒤 THE END 화면 (시작화면 / 계속하기). 계속하기를 고르면 공주를 안은 채 평소처럼 움직임
# ---------------------------------------------------------------

# 탑 구간마다 배경 한 장 (화면 가운데 높이가 속한 구간의 배경을 그림)
BACKGROUNDS = ['asset/bg_sky_day.png', 'asset/bg_sky_sunset.png', 'asset/bg_sky_night.png']   # 탑을 높이로 똑같이 나눠 아래부터 차례로
TELEPORT_KEYS = {SDLK_0: 0, SDLK_1: 100, SDLK_2: 200, SDLK_3: 300, SDLK_4: 400,
                 SDLK_5: 500, SDLK_6: 574, SDLK_7: 700, SDLK_8: 800, SDLK_9: 900}     # 숫자 키 → 순간이동할 줄 (6 = 꼭대기 아래 574줄 블록)
SHOOTER_CLASSES = {'A': Archer, 'K': Gargoyle, 'F': FrostMage}  # 맵 글자 → 원거리 적
INNER_LEFT, INNER_RIGHT = TOWER_INNER_COL * TILE, (TOWER_INNER_COL + TOWER_INNER_COLS) * TILE   # 성 내부 경계 (기둥 안쪽 선, 화면 x)


def draw_background(images, cam_y, tilemap):
    # 탑을 높이로 배경 수만큼 똑같이 나눠, 화면 가운데 줄이 속한 부분의 배경. 320px 이미지를 화면 너비에 맞춰 늘려 그림
    row = int((cam_y + HEIGHT / 2) // TILE)
    img = images[max(0, min(len(images) - 1, row * len(images) // tilemap.rows))]
    img.draw(WIDTH / 2, HEIGHT / 2, WIDTH, WIDTH)


def sound_scale(rect, cam_y, player):
    """적·함정 소리 크기 비율: 화면에 안 보이면 0, 보이면 플레이어와 가까울수록 1 (SFX_FAR 거리에서 SFX_FAR_SCALE)"""
    l, b, r, t = rect
    if t < cam_y or b > cam_y + HEIGHT:
        return 0.0
    px, py = player.x, player.y + PLAYER_H / 2
    dx = max(l - px, 0, px - r)
    dy = max(b - py, 0, py - t)
    near = 1 - min(1.0, (dx * dx + dy * dy) ** 0.5 / SFX_FAR)
    return SFX_FAR_SCALE + (1 - SFX_FAR_SCALE) * near


def door_floor(tilemap):
    """탑 안 1층 문 앞 바닥 높이 (문 칸에서 맨 아래부터 이어진 블록 바로 위)"""
    c, b = int(DOOR_X // TILE), 0
    while tilemap.is_solid(c, b):
        b += 1
    return b * TILE


def at_door(player, floor_y):
    """문 앞 바닥(floor_y)에 서 있어서 Z로 드나들 수 있는지"""
    return (player.on_ground and player.state in ('idle', 'walk', 'land') and player.frozen <= 0
            and abs(player.x - DOOR_X) <= DOOR_HALF_W and player.y < floor_y + TILE / 2)


def make_pavilion(tilemap):
    """꼭대기 정자: 탑 안쪽 오른쪽 끝에서 PAVILION_GAP_COLS 칸 띄운 자리, 그 칸의 맨 위 바닥 위에 놓음"""
    right_col = TOWER_INNER_COL + TOWER_INNER_COLS - 1 - PAVILION_GAP_COLS       # 정자 오른쪽 끝 칸
    b = tilemap.rows - 1
    while b > 0 and not tilemap.is_solid(right_col, b):
        b -= 1
    return Pavilion((right_col + 1) * TILE, (b + 1) * TILE)


def run_title(sound):
    """시작화면을 보여주고 고른 메뉴('start' / 'quit')를 돌려줌. SOUND를 고르면 그 위에 소리 설정 창을 띄움"""
    title = TitleScreen()
    panel = None              # 열려 있는 소리 설정 창 (열려 있으면 입력은 창으로만)
    sound.start_music('title')
    show_cursor()
    last = get_time()
    while True:
        now = get_time()
        dt = min(now - last, MAX_FRAME_TIME)
        last = now
        for e in get_events():
            if e.type == SDL_QUIT:
                if panel:
                    sound.save_levels()
                return 'quit'
            if panel:
                if panel.handle_event(e) == 'close':
                    panel = None
                continue
            if e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
                return 'quit'
            choice = title.handle_event(e)
            if choice == 'sound':
                panel = SoundSettings(sound)
            elif choice:
                return choice
        title.update(dt)
        clear_canvas()
        title.draw()
        if panel:
            panel.draw()
        update_canvas()


def play(hud, pause, end_screen, sound=None):
    """게임 한 판. 일시정지 메뉴에서 고른 'restart' / 'main_menu' / 'quit'을 돌려줌 (창을 닫으면 'quit').
    hud(최고기록)와 pause·end_screen(메뉴 그림)은 판이 바뀌어도 이어서 쓰도록 밖에서 받음.
    저장 파일이 있으면 저장된 상태에서 이어서 함. sound: 효과음·바람 소리를 낼 Sound (없으면 소리 없음)"""
    sound = sound or Sound()
    hide_cursor()
    tilemap = TileMap(ROOM_MAP, ROOM_ZONES)
    backgrounds = [load_image(p) for p in BACKGROUNDS]
    tower = Tower()
    roof_image = load_image(f'{TOWER_DIR}/{OUTSIDE_PIECES[-1]}.png')     # 꼭대기 바깥 겉면
    roof_view = 0.0                     # 꼭대기 바깥 그림이 보이는 정도 (0 안쪽 그림 ~ 1 바깥 그림)
    outside = Outside(tilemap.rows)     # 탑 밖 (게임 시작 장소, 높이는 탑과 같음)
    inside = False                      # 지금 탑 안에 있는지
    fade = Fade()                       # 문을 드나들 때 어두워졌다 밝아짐 (그동안 게임 계산 멈춤)
    door_hint = DoorHint()              # 문 앞에 서면 머리 위에 뜨는 Z 말풍선
    player = Player(*outside.spawn)
    # 부서지는·움직이는 발판 (구역 무늬를 따르고, 얼음 구역에서는 미끄러움). 타일맵 충돌 확인에 함께 들어감
    crumbles = [CrumblePlatform(c0, c1, b, tilemap.zone_at(b), tilemap.zone_at(b) == 'frozen')
                for c0, c1, b in tilemap.crumbles]
    movers = [MovingPlatform(c0, c1, b, axis, lo, hi, tilemap.zone_at(b), tilemap.zone_at(b) == 'frozen')
              for c0, c1, b, axis, lo, hi in tilemap.movers]
    pavilion = make_pavilion(tilemap)
    tilemap.platforms = crumbles + movers + [pavilion]
    lasers = [Laser(tilemap, *info) for info in tilemap.lasers]
    mines = [Mine(tilemap, *pos) for pos in tilemap.mines]
    shooters = [SHOOTER_CLASSES[ch](c, b, facing) for ch, c, b, facing in tilemap.shooters]
    # 움직이는 발판 바로 위에 놓인 원거리 적은 발판에 태움
    for (ch, c, b, facing), shooter in zip(tilemap.shooters, shooters):
        for mover, (c0, c1, mb, *_) in zip(movers, tilemap.movers):
            if b == mb + 1 and c0 <= c <= c1:
                mover.carry(shooter)
    for mover in movers:
        mover.start_random()                            # 새 판마다 범위 안 아무 자리에서 출발 (이어하기면 아래에서 저장된 자리로)
    princess = Princess(*tilemap.princess) if tilemap.princess else None
    goal_m = (princess.y - tilemap.start[1]) / TILE if princess else None     # 공주가 선 꼭대기 바닥까지 높이 (HUD 진행률 100%)
    elevator = next((m for m in movers if m.is_ending_lift()), None)
    ending = Ending(elevator, princess) if elevator and princess else None
    enemies = [Goblin(*pos) for pos in tilemap.goblins] + [Bat(*info) for info in tilemap.bats] + shooters
    bullets = []
    projectiles = []          # 적이 쏜 화살·불덩이·얼음 구슬
    camera = Camera(tilemap.height)
    camera.snap(player.y)
    play_time = 0.0           # 게임 시작부터 흐른 시간 (R을 누르면 0으로)

    def new_player(x, y):
        """R·순간이동으로 플레이어를 새로 만들 때. 엔딩 뒤라면 공주를 안은 채로"""
        p = Player(x, y)
        if ending and ending.carrying():
            p.carry_princess()
        return p

    def door_y():
        """지금 장면(탑 안 / 탑 밖)의 문 앞 바닥 높이"""
        return door_floor(tilemap) if inside else OUTSIDE_GROUND

    def go_through_door():
        """화면이 가장 어두울 때: 문 반대편(탑 안 1층 / 탑 밖)의 문 앞으로 옮김. 들고 있던 무기는 유지"""
        nonlocal player, inside
        inside = not inside
        weapon, facing = player.weapon, player.facing
        player = new_player(DOOR_X, door_floor(tilemap) if inside else OUTSIDE_GROUND)
        player.weapon, player.facing = weapon, facing
        camera.snap(player.y)

    signature = save_game.map_signature(ROOM_MAP)

    def save():
        """지금 게임 상태를 모두 저장 파일에 씀 (일시정지 메뉴로 나가거나 창을 닫을 때)"""
        snaps = lambda objs: [save_game.snapshot(o) for o in objs]
        save_game.write({
            'map': signature,
            'play_time': play_time, 'inside': inside, 'roof_view': roof_view,
            'walls_open': tilemap.walls_open, 'camera_y': camera.y, 'best': hud.best,
            'player': save_game.snapshot(player),
            'enemies': snaps(enemies), 'crumbles': snaps(crumbles), 'movers': snaps(movers),
            'lasers': snaps(lasers), 'mines': snaps(mines),
            'bullets': snaps(bullets), 'projectiles': snaps(projectiles),
            'princess': save_game.snapshot(princess) if princess else None,
            'ending': save_game.snapshot(ending) if ending else None,
            'door_hint': save_game.snapshot(door_hint),
        })

    data = save_game.read(signature)
    if data:
        # 저장된 상태로 이어하기: 같은 맵으로 새로 만든 객체들에 저장된 값을 덮어씀
        play_time, inside, roof_view = data['play_time'], data['inside'], data['roof_view']
        tilemap.walls_open = data['walls_open']
        hud.best = max(hud.best, data['best'])
        if ending and data['ending']:
            save_game.restore(ending, data['ending'])      # 공주를 안았는지에 따라 플레이어 그림이 달라서 먼저
        if princess and data['princess']:
            save_game.restore(princess, data['princess'])
        player = new_player(player.x, player.y)
        save_game.restore(player, data['player'])
        save_game.restore_list(enemies, data['enemies'])
        save_game.restore_list(crumbles, data['crumbles'])
        save_game.restore_list(movers, data['movers'])
        save_game.restore_list(lasers, data['lasers'])
        save_game.restore_list(mines, data['mines'])
        bullets = [Bullet(d['x'], d['y'], d['dir']) for d in data['bullets']]
        save_game.restore_list(bullets, data['bullets'])
        projectiles = [Projectile(d['kind'], d['x'], d['y'], d['vx'], d['vy'], d['gravity'])
                       for d in data['projectiles']]
        save_game.restore_list(projectiles, data['projectiles'])
        save_game.restore(door_hint, data['door_hint'])
        camera.y = data['camera_y']

    paused = False            # 일시정지 메뉴가 열려 있는 동안 게임 계산(시간 포함)이 멈춤
    sound_panel = None        # 일시정지 메뉴에서 연 소리 설정 창 (열려 있으면 입력은 창으로만, ESC는 창만 닫음)
    last = get_time()
    lag = 0.0                 # 아직 계산하지 못한 시간 (TICK 만큼씩 꺼내서 계산)
    while True:
        now = get_time()
        dt_frame = min(now - last, MAX_FRAME_TIME)
        if not paused:
            lag += dt_frame
        last = now

        for e in get_events():
            if e.type == SDL_QUIT:
                save()                                  # 창을 닫아도 저장
                return 'quit'
            if fade.active() and e.type == SDL_KEYDOWN:
                continue                                # 문을 드나드는 중에는 키를 안 받음 (뗀 키는 받음)
            if ending and ending.panel_open():
                # 엔딩 화면: 시작화면 / 계속하기 (다른 키는 안 받음)
                choice = end_screen.handle_event(e)
                if choice == 'main_menu':
                    return 'main_menu'
                if choice == 'continue':
                    ending.finish(player)
                    hide_cursor()
            elif paused and sound_panel:
                if sound_panel.handle_event(e) == 'close':
                    sound_panel = None
            elif paused:
                choice = pause.handle_event(e)
                if choice == 'sound':
                    sound_panel = SoundSettings(sound, 'pause')
                elif choice == 'resume':
                    paused = False
                    hide_cursor()
                    sound.resume_effects()
                elif choice == 'restart':
                    save_game.delete()                  # 새 판: 저장을 지움
                    return choice
                elif choice:
                    save()                              # 시작화면 / 종료: 지금 상태를 저장하고 나감
                    return choice
            elif e.type == SDL_KEYDOWN and e.key == SDLK_ESCAPE:
                paused = True
                sound_panel = None
                pause.open()
                show_cursor()
                sound.pause_effects()                   # 효과음만 멈춤 (배경음악은 그대로)
                player.left = player.right = False      # 메뉴 중에 뗀 방향키 때문에 계속 걷지 않게
            elif ending and ending.locks_input():
                pass                                    # 엔딩 중에는 ESC 말고 아무 키도 안 받음
            elif e.type == SDL_KEYDOWN and e.key == SDLK_r:
                player = new_player(*outside.spawn)
                inside = False
                camera.snap(player.y)
                play_time = 0.0
            elif e.type == SDL_KEYDOWN and e.key == SDLK_z and at_door(player, door_y()):
                player.left = player.right = False
                fade.start(go_through_door)             # 문 앞에서는 칼 대신 문으로 드나듦
            elif e.type == SDL_KEYDOWN and e.key in TELEPORT_KEYS:
                # 플레이어만 옮김 (함정·적은 그대로). 들고 있던 무기는 유지. 탑 밖이었으면 탑 안으로
                inside = True
                weapon = player.weapon
                row = TELEPORT_KEYS[e.key]
                spot = (DOOR_X, door_floor(tilemap)) if row == 0 else tilemap.spot_from_row(row)   # 0 = 탑 안 1층 문 앞
                player = new_player(*spot)
                player.weapon = weapon
                camera.snap(player.y)
            else:
                player.handle_event(e)

        # 게임 계산: 지난 프레임부터 흐른 시간만큼 TICK 간격으로 나눠서 (FPS가 높으면 0번, 낮으면 여러 번)
        while not paused and lag >= TICK:
            lag -= TICK
            if fade.active():
                fade.update(TICK)                       # 문을 드나드는 동안 게임은 멈춤
                continue
            if not (ending and ending.started):
                play_time += TICK                       # 엔딩이 시작되면 시간 멈춤 (계속하기 뒤에도)
            door_hint.update(TICK, at_door(player, door_y()))
            if not inside:
                tilemap.walls_open = False
                player.update(TICK, outside.tilemap)    # 탑 밖: 땅 위를 걷기만 함 (꼭대기에서 뛰어내렸으면 떨어짐)
                player.shots.clear()                    # 총은 쏴도 총알이 안 나감
                camera.update(TICK, player.y)
                continue
            if ending:
                was_open = ending.panel_open()
                ending.update(TICK, player)             # 엔딩 발판을 밟았는지 확인, 저절로 걷기
                if ending.panel_open() and not was_open:
                    show_cursor()                       # 엔딩 화면은 마우스로도 고름
            for mover in movers:
                mover.update(TICK, tilemap, player)      # 올라탄 플레이어를 먼저 옮긴 뒤 플레이어 이동
            pavilion.update(player)                     # 처마(한쪽 발판)는 플레이어가 위에 있을 때만 단단함
            player.update(TICK, tilemap)
            for crumble in crumbles:
                crumble.update(TICK, player)
            for laser in lasers:
                laser.update(TICK, player)
            for mine in mines:
                mine.update(TICK, player, camera.y)
            for enemy in enemies:
                enemy.update(TICK, tilemap, player)
            # 원거리 적이 이번에 쏜 투사체를 가져와서 날림
            for shooter in shooters:
                projectiles += shooter.shots
                shooter.shots.clear()
            for proj in projectiles:
                proj.update(TICK, tilemap, player)
            projectiles = [p for p in projectiles if p.alive]

            # 칼: 휘두르는 프레임에 칼 범위에 닿은 적은 죽음
            sword = player.sword_rect()
            if sword:
                for enemy in enemies:
                    if enemy.is_alive() and overlap(sword, enemy.hitbox()):
                        enemy.kill()
                for mine in mines:
                    if mine.is_armed() and overlap(sword, mine.rect()):
                        mine.defuse()                   # 칼로 벤 지뢰는 터지지만 피해 없음
                for proj in projectiles:
                    if proj.is_flying() and overlap(sword, proj.rect()):
                        proj.burst()                    # 칼로 벤 투사체는 터지며 사라짐
            # 총: 이번에 쏜 총알을 만들고, 날아가다 블록이나 적에 닿으면 사라짐
            bullets += [Bullet(*shot) for shot in player.shots]
            player.shots.clear()
            for bullet in bullets:
                bullet.update(TICK, tilemap, enemies, mines)
            bullets = [b for b in bullets if b.alive]
            if princess:
                princess.update(player)
            # 엔딩 뒤 꼭대기 조각 높이에서 점프해 공중에 있으면 성 외부: 꼭대기를 바깥 그림으로, 양옆 보이지 않는 벽이 열림.
            # 그대로 성 내부 경계(기둥 안쪽 선)를 넘으면 탑 밖으로 넘어가 떨어지고, 안쪽에 착지하면 다시 성 내부
            on_top = player.y >= (len(tower.images) - 1) * tower.size
            want = 1.0 if ending and ending.carrying() and on_top and not player.on_ground else 0.0
            tilemap.walls_open = want > 0
            step = TICK / ROOF_VIEW_TIME
            roof_view = min(want, roof_view + step) if want > roof_view else max(want, roof_view - step)
            camera.update(TICK, player.y)
            if tilemap.walls_open and not INNER_LEFT <= player.x <= INNER_RIGHT:
                inside = False                          # 탑 밖으로 뛰어내림: 지금 자리·속도 그대로 탑 겉면 앞으로 떨어짐
                tilemap.walls_open = False
                roof_view = 0.0

        # 소리: 이번에 플레이어가 낸 효과음, 떨어지는 속도에 맞춘 바람 소리,
        # 화면에 보이는 적·레이저가 낸 효과음과 발사 중인 레이저 반복음 (멀수록 작게)
        if not paused:
            for name in player.sounds:
                sound.play(name)
            falling = -player.vy if not player.on_ground and player.vy < 0 else 0.0
            sound.update_wind(dt_frame, falling)
            loop = 0.0
            if inside:
                for src in shooters + lasers:
                    if not src.sounds:
                        continue
                    scale = sound_scale(src.sound_rect(), camera.y, player)
                    if scale > 0:
                        for name in src.sounds:
                            sound.play(name, scale)
                for laser in lasers:
                    if laser.state == 'fire':
                        loop = max(loop, sound_scale(laser.sound_rect(), camera.y, player))
            sound.update_laser_loop(loop)
        player.sounds.clear()
        for src in shooters + lasers:
            src.sounds.clear()

        clear_canvas()
        if inside:
            cam = int(camera.y)
            draw_background(backgrounds, cam, tilemap)
            tower.draw(cam, 1.0 - roof_view)               # 꼭대기 바깥 그림이 나타나는 만큼 안쪽 꼭대기 그림은 흐려짐
            pavilion.draw(cam)                          # 정자는 바깥 그림(성가퀴)보다 뒤: 바깥이 보일 때 성가퀴에 가려지는 부분은 가려짐
            tower.draw_over_top(roof_image, cam, roof_view, ROOF_OFFSET)    # 맵과 상관없이 고정된 자리
            tilemap.draw(cam, 1.0 - roof_view)         # 바깥 그림이 보이는 동안 탑 안 블록은 숨김
            for platform in crumbles + movers:
                platform.draw(cam, 1.0 - roof_view)    # 발판도 바깥 그림이 보이는 동안 숨김
            for trap in mines + lasers:
                trap.draw(cam)
            for enemy in enemies:
                enemy.draw(cam)
            for bullet in bullets:
                bullet.draw(cam)
            if ending and ending.hides_actors():
                ending.draw(cam)                        # 플레이어·공주 대신 엔딩 그림
            else:
                if princess and not (ending and ending.carrying()):
                    princess.draw(cam)                  # 계속하기 뒤에는 플레이어 그림 속에 안겨 있음
                player.draw(cam)
            door_hint.draw(player, cam)
            if player.frozen > 0:
                Projectile.draw_frost(player.x, player.y + PLAYER_H / 2, get_time(), cam)
            for proj in projectiles:
                proj.draw(cam)
            height_m = (player.y - tilemap.start[1]) / TILE
        else:
            # 탑 밖: 높이에 맞는 하늘 배경 + 탑 겉면 + 땅
            cam = int(camera.y)
            draw_background(backgrounds, cam, tilemap)
            pavilion.draw(cam)                          # 탑 밖에서도 꼭대기 정자가 성가퀴 뒤로 보임
            outside.draw(cam)
            player.draw(cam)
            door_hint.draw(player, cam)
            if player.frozen > 0:
                Projectile.draw_frost(player.x, player.y + PLAYER_H / 2, get_time(), cam)
            height_m = (player.y - OUTSIDE_GROUND) / TILE

        # 왼쪽 위 HUD: 경과 시간, 시작 바닥부터 지금 발 높이 (1칸 = 1m)
        hud.record(height_m)
        hud.draw(play_time, height_m, player.weapon, goal_m)
        if ending and ending.panel_open():
            end_screen.draw(play_time)
        fade.draw()
        if paused:
            if sound_panel:
                sound_panel.draw()
            else:
                pause.draw()
        update_canvas()


def open_window():
    """게임 창을 엶. FULLSCREEN이면 모니터를 꽉 채우는 테두리 없는 창 (진짜 전체화면이 아니라 Alt+Tab이 빠름).
    게임은 언제나 WIDTH x HEIGHT 좌표로 그리고, 창 크기에 맞춰 비율 그대로 늘려 보여 줌 (남는 곳은 검은 띠)"""
    open_canvas(WIDTH, HEIGHT)
    if FULLSCREEN:
        window = pico2d.pico2d.window
        SDL_SetWindowFullscreen(window, SDL_WINDOW_FULLSCREEN_DESKTOP)
        SDL_RenderSetLogicalSize(pico2d.pico2d.renderer, WIDTH, HEIGHT)


def main():
    open_window()
    hud = Hud()               # 최고기록은 게임을 켜 둔 동안 유지
    pause = PauseMenu()
    end_screen = EndScreen(hud)
    sound = Sound()
    # 시작화면 → 게임. 일시정지 메뉴에서 다시 시작하면 새 판, 시작화면을 고르면 처음 화면으로
    # 배경음악: 시작화면은 bgm_title, 게임 중은 bgm_tower (다시 시작하면 처음부터). 시작화면·일시정지 SOUND에서 볼륨 비율을 바꿈
    while run_title(sound) == 'start':
        result = 'restart'
        while result == 'restart':
            sound.start_music('tower')
            result = play(hud, pause, end_screen, sound)
            sound.stop_music()
        if result == 'quit':
            break
    close_canvas()


if __name__ == '__main__':
    if getattr(sys, 'frozen', False):
        os.chdir(os.path.dirname(sys.executable))    # exe로 실행: asset·저장 파일을 exe 옆 폴더에서 찾음
    main()
