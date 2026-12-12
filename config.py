# 게임 전체에서 함께 쓰는 설정값

WIDTH, HEIGHT = 1920, 1080
FULLSCREEN = True    # True: 화면을 꽉 채우는 테두리 없는 창 (모니터 해상도가 달라도 1920x1080 화면을 비율 그대로 늘려 그림)

# 게임 계산은 FPS와 상관없이 항상 1/120초 간격으로 함 (어느 컴퓨터에서든 점프 높이·거리가 똑같음).
# 화면은 컴퓨터가 낼 수 있는 만큼 그림
TICK_RATE = 120
TICK = 1 / TICK_RATE
MAX_FRAME_TIME = 0.05         # 한 프레임이 이보다 오래 걸리면 잘라냄 (20 FPS 미만이면 게임이 느려지는 대신 몰아서 계산하다 멈추지 않게)

SCALE = 1.5           # 캐릭터/타일/함정을 그릴 배율 (원본 픽셀 x 1.5)
CELL = 100            # 캐릭터·함정 스프라이트 한 칸 크기 (100x100)
FOOT_IN_CELL = 18     # 캐릭터 셀 아래쪽에서 발바닥까지 16px + 잔디 위쪽 투명한 부분 2px (원본 기준)

TILE_SRC = 32                       # 타일 원본 크기
TILE = int(TILE_SRC * SCALE)        # 화면에 그려지는 타일 크기 (48px)

# 탑: 1600px 조각을 1:1로 그려서 화면 가운데에 세우고, 플레이어는 탑 안쪽 28칸에서만 움직임
TOWER_DIR = 'asset/tower'
TOWER_SCALE = 1
TOWER_PIECE = 1600                  # 탑 조각 원본 크기 (양옆 기둥 120px + 안쪽 1360px, 바닥선 아래에서 120px, 문 가운데 x=800)
TOWER_PILLAR = 120                  # 기둥 원본 폭
TOWER_INNER_COL = 6                 # 탑 안쪽이 시작하는 맵 칸 (6~33칸이 안쪽 28칸)
TOWER_INNER_COLS = 28               # 안쪽 칸 수 (안쪽 1360px 중 1344px, 남는 8px씩은 기둥 옆 여백)
# 아래부터 쌓는 탑 조각 18개 (1개 = 33.3줄, 합쳐서 600줄).
# 구간 길이: 나무 216줄, 벽돌 167줄, 얼음 100줄, 금 95줄(꼭대기 무너진 벽 윗선 = 577줄 발판까지)
# 구간 무늬가 바뀌는 높이: 연결 조각 그림 기준 나무→벽돌 216줄, 벽돌→얼음 383줄, 얼음→금 483줄 (연결 조각 가운데)
# 무늬마다 그림이 a/b/c 세 가지라 a→b→c 순서로 돌려 가며 쌓음 (같은 그림이 붙어 나오지 않게)
def _variants(style, count):
    return [f'tower_{style}_{"abc"[i % 3]}' for i in range(count)]


TOWER_PIECES = (['tower_bottom'] + _variants('wood', 5) + ['tower_trans_wood_brick']
                + _variants('brick', 4) + ['tower_trans_brick_frozen']
                + _variants('frozen', 2) + ['tower_trans_frozen_gold']
                + _variants('gold', 2) + ['tower_summit'])
# 탑 바깥 겉면: 안쪽과 같은 순서·크기로 쌓음 (1층 = 가운데 문, 꼭대기 = 성가퀴와 하늘)
OUTSIDE_PIECES = [{'tower_bottom': 'tower_outside', 'tower_summit': 'outside_top'}.get(n, n.replace('tower_', 'outside_'))
                  for n in TOWER_PIECES]

# 탑 밖 (게임 시작 장소). 1층 가운데 문 앞에서 Z를 누르면 들어가고 나옴
DOOR_X = 960                  # 문 가운데 (화면 x, 탑 안·밖 같은 자리)
DOOR_HALF_W = 80              # 문 가운데에서 이만큼(px) 안에 서 있으면 Z로 드나듦 (문 구멍 폭의 절반쯤)
OUTSIDE_GROUND = TILE * 2     # 탑 밖 땅 높이 (보이지 않는 땅 2줄)
OUTSIDE_SINK = 120 - OUTSIDE_GROUND    # 탑 밖 그림을 이만큼(화면 px) 내려 그림: 그림 속 흙바닥 윗면(조각 아래에서 120px)을 땅 높이에 맞춤
OUTSIDE_SIDE_GROUND = (200, 160, 180)  # 탑 양옆 땅으로 이어 그릴 탑 밖 1층 그림 조각 (원본 왼쪽 x, 폭, 아래에서부터 높이)
# 엔딩 뒤 꼭대기에서 점프해 공중에 있는 동안 꼭대기 그림을 바깥 겉면(성가퀴, 하늘은 투명)으로 바꿔 보여줌
ROOF_VIEW_TIME = 0.15         # 안쪽 그림 ↔ 바깥 그림이 겹쳐지며 바뀌는 시간 (초)
ROOF_OFFSET = 0               # 꼭대기 바깥 그림을 맨 위 조각 자리에서 이만큼(px) 옮겨 그림. 새 그림은 안쪽 꼭대기와 모양·높이가 같아서 0이어야 기둥이 이어짐
PAVILION_GAP_COLS = 1         # 꼭대기 정자: 탑 안쪽 오른쪽 끝(기둥 안쪽 선)에서 이만큼(칸) 띄워 놓음. 공주는 정자 왼쪽에서 한 칸 띄워 서 있음 (맵의 Q)
DOOR_HINT_FPS = 10            # 문 앞 Z 표시 말풍선 애니메이션 (초당 장 수): 뜨는 동작 4장 한 번 → Z 누르는 동작 4장 반복
DOOR_HINT_OFFSET = (6, 4)     # 말풍선 꼬리(작은 점)를 머리 꼭대기에서 오른쪽·위로 이만큼(px) 옮긴 자리에 둠
FADE_TIME = 0.25              # 문을 드나들 때 어두워지는 시간 (밝아지는 시간도 같음)

# 화면 왼쪽 위 HUD (시간 / 높이 패널). 값은 원본 px
HUD_SCALE = 2                 # 원본 패널 128x32 → 화면 256x64
HUD_MARGIN = 8                # 화면 왼쪽·위 끝에서 첫 패널까지
HUD_GAP = 4                   # 패널 사이 간격
HUD_MAX_TIME = 99 * 3600 + 59 * 60 + 59    # 시간 표시 최대값 (99:59:59)
HUD_WEAPON_SCALE = 1.5        # 무기 칸 원본 64x44 → 화면 96x66 (최고기록 패널 아래)

# 일시정지 메뉴 (게임 중 ESC)
PAUSE_DIM = 0.6               # 메뉴 뒤 게임 화면을 덮는 검은색의 진하기 (0~1)

# 플레이어 충돌 박스 (발 중앙 기준)
PLAYER_HALF_W = 15
PLAYER_H = 66

# 이동 수치 (800x600 / 배율 1 에서 맞춘 값 x SCALE)
MOVE_SPEED = 300 * SCALE      # px/s
# 점프: 꾹 누르면 약 4칸(192px) 높이, 같은 높이로 약 7칸 멀리. 공중에 떠 있는 시간 약 0.77초 (올라갈 때·내려올 때 똑같이 천천히)
JUMP_SPEED = 696 * SCALE      # px/s  (꾹 누를 때 최대 점프)
JUMP_CUT_SPEED = JUMP_SPEED / 3   # px/s  (상승 중 키를 떼면 이 속도로 줄임 → 낮은 점프)
GRAVITY = 1765 * SCALE        # px/s^2  (점프·낙하·날아가기 모두 같은 중력)
MAX_FALL_SPEED = 1700         # px/s  떨어지는 최고 속도 (가만히 떨어지기 시작해서 약 546px, 11칸 남짓이면 도달 → 그만큼 떨어지면 넘어짐)

# 얼음
ICE_ACCEL = 900               # 얼음 위에서 원하는 속도까지 붙는 가속도 (px/s^2)
ICE_FRICTION = 500            # 얼음 위에서 키를 뗐을 때 감속 (작을수록 오래 미끄러짐)
ICE_EDGE_SPEED = 150          # 얼음 끝에 걸쳐 있으면 바깥으로 미끄러져 떨어지는 속도 (px/s)
ICE_LANDING_SPEED = MOVE_SPEED / 3   # 얼음(미끄러운 상태)에 착지하는 순간 가로 속도를 이 값까지 줄임 → 다시 가속
ICE_HELPLESS_DECEL = 0.5     # 얼음 위에서 넘어지거나 언 채 미끄러질 때 감속 배율 (작을수록 멀리 미끄러짐)

# 경사면 (밟으면 조작할 수 없고 아래쪽으로 미끄러짐)
SLOPE_SPEED = MOVE_SPEED * 1.2    # 미끄러지는 최고 속도 (px/s)
SLOPE_ACCEL = 2000                # 미끄러지는 속도가 붙는 가속도 (px/s^2)
SLOPE_AIR_DECEL = 500             # 경사면·얼음 끝에서 미끄러져 떨어질 때 가로 속도가 줄어드는 감속도 (px/s^2, 작을수록 멀리 날아감)

# 부서지는 발판 (밟으면 흔들리다 부서지고, 시간이 지나면 다시 생김)
CRUMBLE_SHAKE_TIME = 0.4      # 밟은 뒤 흔들리는 시간 (초). 한 번 밟으면 바로 떠나도 부서짐
CRUMBLE_RESPAWN_TIME = 3.0    # 부서진 뒤 다시 생기기 시작할 때까지 (초)

# 움직이는 발판 (맵에 표시한 범위 안을 좌우 또는 위아래로 왕복, 올라탄 플레이어를 함께 옮김)
MOVING_SPEED = 120            # 이동 속도 (px/s)
MOVING_PAUSE = 0.5            # 범위 끝에서 멈춰 있는 시간 (초)
MOVING_FAST_SPEED = MOVING_SPEED * 2    # 빠른 발판 이동 속도 (px/s)
MOVING_FAST_ROWS = {254, 316}      # 빠르게 움직이는 발판이 있는 줄 (맵 파일 줄 번호, 0 = 맨 아래. 맵을 위아래로 고치면 같이 바꿔야 함)

# 피격
FALL_HEIGHT_SLIDE = 54        # 높은 곳에서 떨어져 넘어질 때 뒤로 미끄러지는 거리 (px)
                              # 누울 때 옮기는 27px와 합쳐 총 81px 밀림
KNOCK_BOUNCE_UP = 24          # 넘어진 채로 다시 높이 떨어지면 누운 채 튀어 오르는 높이 (px, 반 칸)
KNOCK_SLIDE_DECEL = 1200      # 누운 채 바닥에서 미끄러질 때 감속 (px/s^2)
INVINCIBLE_TIME = 1.0         # 함정·적에 맞은 순간부터 다시 안 맞는 시간 (초)
MINE_KNOCK = (450, 800)       # 지뢰 폭발 시 (수평, 수직) 날아가는 속도
MINE_FLASH_TIME = 0.1         # 지뢰를 밟은 순간 밝은 불이 켜져 있는 시간 (그 뒤 폭발 그림)
LASER_KNOCK = (400, 450)      # 레이저 피격 시 (수평, 수직) 밀려나는 속도

# 총 반동 (총을 쏘는 순간 보는 방향 뒤로 밀리면서 위로 살짝 뜸)
GUN_RECOIL_UP = PLAYER_H / 2      # 위로 뜨는 높이: 캐릭터 키의 절반 (33px)
GUN_RECOIL_BACK = PLAYER_H        # 뒤로 밀리는 거리: 캐릭터 키만큼 (66px)
BULLET_SPEED = 1500               # 총알 속도 (px/s). 블록이나 적에 닿으면 사라짐

# 적
ENEMY_SPEED = MOVE_SPEED / 2      # 고블린 좌우 / 박쥐 상하 이동 속도 (플레이어 걸음의 절반, 225px/s)
ENEMY_RESPAWN_TIME = 5.0          # 죽은 뒤 다시 나타나기까지 (초)
ENEMY_KNOCK = LASER_KNOCK         # 적에 닿았을 때 밀려나는 속도 (레이저와 같음)
ENEMY_HIT_INTERVAL = 0.5          # 적에 계속 닿아 있으면 이 간격(초)마다 다시 맞음
PATROL_TURN_WAIT = 0.5            # 고블린·궁수가 발판 끝이나 벽에 닿으면 이만큼(초) 서 있다가 돌아섬

# 원거리 적 (투사체를 쏘고, 몸에 닿아도 고블린처럼 넘어지며 밀려남. 칼·총으로 한 방에 죽음)
# 고블린 궁수: 순찰하다가 바라보는 쪽 같은 높이에 플레이어가 보이면 멈춰서 활을 당긴 뒤 화살을 쏨
ARCHER_RANGE = float('inf')      # 플레이어를 알아차리는 가로 거리 (px). 끝없음 = 막는 블록이 없으면 탑 좌우 끝까지 봄
ARCHER_AIM_TIME = 0.8             # 활을 당기는 시간 (마지막 프레임이 번쩍임 = 예고)
ARCHER_REST_TIME = 1.2            # 쏜 뒤 다시 조준하기까지 서 있는 시간
ARROW_SPEED = 700                 # 화살 속도 (px/s, 직선)
ARROW_KNOCK = ENEMY_KNOCK         # 화살에 맞으면 넘어지며 날아가는 속도
# 가고일 석상: 움직이지 않다가 플레이어가 가까이 오면 플레이어 위치로 포물선 불덩이를 뱉음
GARGOYLE_RANGE_X = TILE * 12      # 깨어나는 가로 거리
GARGOYLE_RANGE_Y = TILE * 8       # 깨어나는 세로 거리
GARGOYLE_CHARGE_TIME = 0.9        # 입에 불을 모으는 시간 (예고)
GARGOYLE_REST_TIME = 2.0          # 뱉은 뒤 다음 충전까지
FIREBALL_GRAVITY = 1400           # 불덩이에 걸리는 중력 (px/s^2)
FIREBALL_SPEED_X = 400            # 날아가는 시간 = 가로 거리 / 이 값 (아래 범위로 제한)
FIREBALL_TIME = (0.6, 1.6)        # 불덩이가 목표까지 날아가는 최소·최대 시간 (초)
FIRE_KNOCK = ENEMY_KNOCK
# 서리 마법사: 서 있다가 보이는 플레이어에게 느린 얼음 구슬을 쏨. 맞으면 넘어지지 않고 잠깐 얼어붙음
FROSTMAGE_RANGE = TILE * 10       # 플레이어를 알아차리는 거리
FROSTMAGE_CHARGE_TIME = 1.0       # 지팡이에 마력을 모으는 시간
FROSTMAGE_REST_TIME = 2.0
ICE_ORB_SPEED = 220               # 얼음 구슬 속도 (px/s, 플레이어를 향해 직선)
FREEZE_TIME = 1.0                 # 얼음 구슬에 맞아 얼어붙는 시간 (초). 조작 불가, 맞은 순간 속도대로 미끄러지다 멈춤
ICE_FORM_FPS = 24                 # 얼어붙을 때 얼음이 차오르는 속도 (초당 장 수, 6장)
ICE_CRACK_TIME = 0.25             # 풀리기 이만큼(초) 전부터 얼음에 금이 감
ICE_SHATTER_FPS = 20              # 풀릴 때 얼음이 깨져 흩어지는 속도 (초당 장 수, 3장)
MINE_FREEZE_TIME = FREEZE_TIME    # 얼음 구간 지뢰를 밟으면 얼어붙는 시간 (초)
PROJECTILE_LIFE = 6.0             # 투사체가 아무것도 안 맞고 사라지기까지 (초)

SAVE_FILE = 'save.json'          # 일시정지 메뉴로 나가거나 창을 닫을 때 게임 상태를 저장하는 파일 (START 하면 이어서 함)

# 소리 (asset/sound, 쓰는 곳은 asset/sound/sfx.json 참고). 볼륨은 0~128
SOUND_DIR = 'asset/sound'
BGM_VOLUME = 24                   # 배경음악 (시작화면·게임 중 같이 씀)
SFX_VOLUME = {'sword': 36, 'gun': 38, 'step': 18, 'land_heavy': 41,
              'bow': 38, 'gargoyle_fire': 36, 'laser_on': 28, 'laser_off': 34}
LASER_LOOP_VOLUME = 22            # 레이저 발사 중 반복음 (계속 나는 소리라 조금 작게)
SFX_FAR = 1080                    # 적·함정 소리: 화면에 보이는 것만, 플레이어와 이 거리(px)만큼 떨어지면
SFX_FAR_SCALE = 0.4               #   이 비율까지 작아짐 (가까울수록 원래 크기)
WIND_MAX_VOLUME = 34              # 떨어지는 바람 소리 최대 (넘어질 만큼 빠를 때)
WIND_START_FALL = 6               # 가만히 이만큼(칸) 떨어진 속도부터 바람 소리가 나기 시작해 최고 낙하 속도에서 가장 큼
SETTINGS_FILE = 'settings.json'    # 시작화면 SOUND 창에서 정한 볼륨 비율(MASTER/MUSIC/EFFECTS %)을 저장
WIND_FADE_TIME = 0.3              # 착지하면 바람 소리가 이 시간(초) 동안 줄어들며 꺼짐
