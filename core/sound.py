import json
import random

from pico2d import load_wav, load_music
from pico2d import pico2d as pico_core
from sdl2.sdlmixer import Mix_PlayChannel, Mix_HaltChannel, Mix_Volume, Mix_Pause, Mix_Resume, Mix_PlayingMusic

from config import (TILE, GRAVITY, MAX_FALL_SPEED, SOUND_DIR, BGM_VOLUME, SFX_VOLUME,
                    WIND_MAX_VOLUME, WIND_START_FALL, WIND_FADE_TIME, SETTINGS_FILE, LASER_LOOP_VOLUME)

# 소리 이름 → 파일들 (여러 개면 재생할 때마다 무작위로 하나)
SFX_FILES = {
    'sword': ['sword_swing_1', 'sword_swing_2', 'sword_swing_3'],
    'gun': ['gun_shot_1', 'gun_shot_2'],
    'step': ['step'],
    'land_heavy': ['land_heavy'],
    'bow': ['bow_shot_1', 'bow_shot_2'],
    'gargoyle_fire': ['gargoyle_fire'],
    'laser_on': ['laser_on'],
    'laser_off': ['laser_off'],
}
WIND_START_SPEED = (2 * GRAVITY * WIND_START_FALL * TILE) ** 0.5     # 바람 소리가 나기 시작하는 낙하 속도
LEVELS = ('master', 'music', 'effects')
MUSICS = ('title', 'tower')                                          # 배경음악: 시작화면 / 게임 중 (asset/sound/bgm_<이름>.ogg)


class Sound:
    """게임 소리: 배경음악(시작화면 / 게임 중), 효과음, 빠르게 떨어지는 동안 반복되는 바람 소리.
    실제 크기 = config의 기본 볼륨 x MASTER% x (MUSIC% 또는 EFFECTS%). 이 비율은 SETTINGS_FILE에 저장해 다음에도 씀.
    소리 장치가 없으면(pico2d가 오디오를 못 켰으면) 비율만 기억하고 소리는 내지 않음"""
    def __init__(self):
        self.levels = {name: 100 for name in LEVELS}
        self.load_levels()
        self.on = pico_core.audio_on
        self.wind_channel = None        # 바람 소리를 반복 재생 중인 채널
        self.wind_volume = 0.0          # 지금 바람 소리 크기 (0~1)
        self.laser_channel = None       # 레이저 발사 반복음을 재생 중인 채널
        if not self.on:
            return
        self.musics = {name: load_music(f'{SOUND_DIR}/bgm_{name}.ogg') for name in MUSICS}
        self.bgm = None                 # 지금 틀고 있는 배경음악
        self.sfx = {}
        for name, files in SFX_FILES.items():
            self.sfx[name] = [load_wav(f'{SOUND_DIR}/{f}.wav') for f in files]
        self.wind = load_wav(f'{SOUND_DIR}/fall_wind_loop.wav')
        self.laser_loop = load_wav(f'{SOUND_DIR}/laser_loop.wav')
        self.apply_levels()

    # ---------------- 볼륨 비율 (소리 설정 창) ----------------
    def ratio(self, kind):
        """kind('music' / 'effects')에 곱할 비율 0~1 (MASTER까지 곱함)"""
        return self.levels['master'] / 100 * self.levels[kind] / 100

    def set_level(self, name, value):
        self.levels[name] = max(0, min(100, int(value)))
        self.apply_levels()

    def apply_levels(self):
        """바뀐 비율을 배경음악·효과음 크기에 반영 (바람·레이저 반복음은 update_wind / update_laser_loop에서 곱함)"""
        if not self.on:
            return
        if self.bgm:
            self.bgm.set_volume(int(BGM_VOLUME * self.ratio('music')))
        for name, waves in self.sfx.items():
            for w in waves:
                w.set_volume(int(SFX_VOLUME[name] * self.ratio('effects')))

    def load_levels(self):
        try:
            with open(SETTINGS_FILE, encoding='utf-8') as f:
                saved = json.load(f).get('sound', {})
        except (OSError, ValueError, AttributeError):
            return
        for name in LEVELS:
            if isinstance(saved.get(name), (int, float)):
                self.levels[name] = max(0, min(100, int(saved[name])))

    def save_levels(self):
        """SETTINGS_FILE의 'sound'에 저장 (다른 설정이 있으면 그대로 둠)"""
        data = {}
        try:
            with open(SETTINGS_FILE, encoding='utf-8') as f:
                data = json.load(f)
        except (OSError, ValueError):
            pass
        if not isinstance(data, dict):
            data = {}
        data['sound'] = self.levels
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=1)

    # ---------------- 배경음악 ----------------
    def start_music(self, name='tower'):
        """배경음악 name('title' 시작화면 / 'tower' 게임 중)을 처음부터 반복 재생 (일시정지된 효과음 채널도 풀어 둠).
        이미 그 음악을 틀고 있으면 그대로 둠"""
        if not self.on:
            return
        Mix_Resume(-1)
        music = self.musics[name]
        if music is self.bgm and Mix_PlayingMusic():
            return
        self.bgm = music
        music.repeat_play()
        music.set_volume(int(BGM_VOLUME * self.ratio('music')))

    def stop_music(self):
        """한 판 끝 (시작화면으로 / 다시 시작 / 종료): 배경음악과 모든 효과음을 끔"""
        self.stop_wind()
        self.stop_laser_loop()
        if self.on:
            if self.bgm:
                self.bgm.stop()
            self.bgm = None
            Mix_HaltChannel(-1)

    # ---------------- 효과음 ----------------
    def play(self, name, scale=1.0):
        """효과음 name을 한 번 재생. scale(0~1): 멀리서 나는 소리는 작게"""
        if not self.on:
            return
        channel = Mix_PlayChannel(-1, random.choice(self.sfx[name]).wav, 0)
        if channel >= 0:
            Mix_Volume(channel, int(128 * scale))     # 채널마다 크기를 정함 (전에 쓰던 크기가 남지 않게)

    def pause_effects(self):
        """일시정지: 효과음만 멈춤 (배경음악은 그대로)"""
        if self.on:
            Mix_Pause(-1)

    def resume_effects(self):
        if self.on:
            Mix_Resume(-1)

    # ---------------- 바람 소리 ----------------
    def update_wind(self, dt, falling_speed):
        """falling_speed: 지금 떨어지는 속도 (px/s, 땅에 있거나 올라가는 중이면 0).
        빠를수록 크게, 느려지거나 착지하면 WIND_FADE_TIME 동안 줄어들며 꺼짐"""
        if not self.on:
            return
        span = MAX_FALL_SPEED - WIND_START_SPEED
        target = min(1.0, max(0.0, (falling_speed - WIND_START_SPEED) / span))
        if target >= self.wind_volume:
            self.wind_volume = target
        else:
            self.wind_volume = max(target, self.wind_volume - dt / WIND_FADE_TIME)
        if self.wind_volume > 0 and self.wind_channel is None:
            self.wind_channel = Mix_PlayChannel(-1, self.wind.wav, -1)
            if self.wind_channel < 0:
                self.wind_channel = None        # 빈 채널이 없음 (다음 프레임에 다시)
                return
        if self.wind_channel is not None:
            if self.wind_volume <= 0:
                self.stop_wind()
            else:
                Mix_Volume(self.wind_channel, int(WIND_MAX_VOLUME * self.ratio('effects') * self.wind_volume))

    # ---------------- 레이저 발사 반복음 ----------------
    def update_laser_loop(self, scale):
        """scale(0~1): 화면에 보이는 발사 중인 레이저 중 가장 가까운 것의 크기 비율. 0이면 끔"""
        if not self.on:
            return
        if scale <= 0:
            self.stop_laser_loop()
            return
        if self.laser_channel is None:
            self.laser_channel = Mix_PlayChannel(-1, self.laser_loop.wav, -1)
            if self.laser_channel < 0:
                self.laser_channel = None       # 빈 채널이 없음 (다음 프레임에 다시)
                return
        Mix_Volume(self.laser_channel, int(LASER_LOOP_VOLUME * self.ratio('effects') * scale))

    def stop_laser_loop(self):
        if self.laser_channel is not None:
            Mix_HaltChannel(self.laser_channel)
            Mix_Volume(self.laser_channel, 128)
        self.laser_channel = None

    def stop_wind(self):
        if self.wind_channel is not None:
            Mix_HaltChannel(self.wind_channel)
            Mix_Volume(self.wind_channel, 128)      # 다음에 이 채널을 쓰는 효과음은 원래 크기로
        self.wind_channel = None
        self.wind_volume = 0.0
