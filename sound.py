"""Keep the road sound continuous and crossfade as the truck changes speed."""
from pathlib import Path
import time

import pico2d as p
from sdl2.sdlmixer import Mix_FadeInMusic, Mix_HaltChannel, Mix_PlayChannel, Mix_ReserveChannels, Mix_Volume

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

    def update_engine(self, g, dt, silent):
        driving = g.state == 'play' and not silent
        if self.engine_running and driving and g.tunnel!=self.in_tunnel:
            for i in range(len(ENGINE_LOOPS)):
                Mix_HaltChannel(i)
            self.engine_running=False
        if driving and not self.engine_running:
            self.in_tunnel=g.tunnel
            for i, name in enumerate(ENGINE_LOOPS):
                if self.in_tunnel:name='tunnel_'+name
                if name in self.sfx:
                    Mix_Volume(i, 0)
                    Mix_PlayChannel(i, self.sfx[name].wav, -1)
            self.engine_running = True
        elif not driving and self.engine_running:
            for i in range(len(ENGINE_LOOPS)):
                Mix_HaltChannel(i)
            self.levels = [0.] * len(ENGINE_LOOPS)
            self.engine_running = False
        if driving:
            gear = 3 if g.travel >= BOOST else 2 if g.braking else 1 if g.travel >= ACCEL else 0
            fade = min(1., dt * 10)
            for i, level in enumerate(self.levels):
                level += ((1. if i == gear else 0.) - level) * fade
                self.levels[i] = level
                Mix_Volume(i, round(self.volume * .64 * level))

    def tick(self, g):
        now = time.perf_counter()
        dt, self.last_tick = now - self.last_tick, now
        silent = g.state in ('pause', 'rules', 'confirm') or self.muted
        name = ('boss_music' if g.boss else 'road' if g.stage == 1 else 'danger') if g.state == 'play' else 'menu'
        if silent or g.state == 'dying':
            name = None
        if silent and not self.silent:
            Mix_HaltChannel(-1)
        warning_live=any(e.kind=='chaser' and e.state in ('WARNING','ATTACK') for e in g.enemies)
        if self.warning_channel>=0 and (not warning_live or silent or g.state!='play'):
            from sdl2.sdlmixer import Mix_GetChunk
            from ctypes import cast,c_void_p
            if cast(Mix_GetChunk(self.warning_channel),c_void_p).value==cast(self.sfx['chaser_rev'].wav,c_void_p).value:
                Mix_HaltChannel(self.warning_channel)
            self.warning_channel=-1
        self.silent = silent
        self.update_engine(g, dt, silent)
        volume = round(self.bgm * (.58 if g.state == 'play' else .75))
        if name != self.track:
            if self.track in self.music:
                self.music[self.track].stop()
            self.track = name
            if name in self.music:
                track = self.music[name]
                track.set_volume(volume)
                Mix_FadeInMusic(track.music, -1, 240)
        if name in self.music:
            self.music[name].set_volume(volume)
        if not silent:
            for key in dict.fromkeys(g.events):
                if key in self.sfx and key not in ENGINE_LOOPS:
                    wav = self.sfx[key]
                    wav.set_volume(self.volume)
                    if key=='chaser_rev':
                        self.warning_channel=Mix_PlayChannel(-1,wav.wav,0)
                    else:wav.play()
        g.events.clear()

