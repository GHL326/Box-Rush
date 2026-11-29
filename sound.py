"""Keep the road sound continuous and crossfade as the truck changes speed."""
from pathlib import Path
import time

import pico2d as p
from sdl2.sdlmixer import Mix_HaltChannel, Mix_PlayChannel, Mix_ReserveChannels, Mix_Volume

from config import ACCEL, BOOST, MUSIC_VOLUME, SFX_VOLUME


ENGINE_LOOPS = ('engine', 'engine_rev', 'engine_coast', 'engine_boost')
MUSIC = ('menu', 'road', 'danger', 'boss_music')


class Audio:
    def __init__(self):
        self.music = {}
        self.sfx = {}
        self.track = None
        self.muted = False
        self.bgm, self.volume = MUSIC_VOLUME, SFX_VOLUME
        self.levels = [0.] * len(ENGINE_LOOPS)
        self.engine_running = False
        self.in_tunnel = False
        self.last_tick = time.perf_counter()
        self.silent = False
        self.warning_channel = -1
        Mix_ReserveChannels(len(ENGINE_LOOPS))
        for file in (Path(__file__).parent / 'resources' / 'audio').glob('*.wav'):
            try:
                if file.stem in MUSIC:
                    self.music[file.stem] = p.load_music(str(file))
                else:
                    self.sfx[file.stem] = p.load_wav(str(file))
            except Exception as exc:
                print('Could not load audio:', file.name, exc)

