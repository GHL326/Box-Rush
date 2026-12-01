"""설치된 pico2d로 모든 상태를 그리고 SDL 픽셀과 오디오 재생 상태를 확인한다."""
from pathlib import Path
import ctypes,importlib,sys,zlib,struct
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import pico2d as p
from sdl2.sdlmixer import Mix_Playing, Mix_PlayingMusic
from game import Game
from main import handle_events
from render import Renderer
from patterns import Object
from sound import Audio
from types import SimpleNamespace

def run(folder):
    folder.mkdir(exist_ok=True,parents=True)
    p.open_canvas(800,600)
    p.hide_lattice()
    backend=importlib.import_module('pico2d.pico2d')
    assert backend.renderer
    view=Renderer(False)
    audio=Audio()
    assert len(audio.music)==4 and 'chaser_rev' in audio.sfx and 'tunnel_engine' in audio.sfx
    g=Game(31)
    old=p.update_canvas
    name='title'
    def present():
        pixels=ctypes.create_string_buffer(800*600*4)
        assert p.SDL_RenderReadPixels(backend.renderer,None,p.SDL_PIXELFORMAT_RGBA32,pixels,3200)==0
        def chunk(k,data):
            return struct.pack('>I',len(data))+k+data+struct.pack('>I',zlib.crc32(k+data))
        raw=b''.join(b'\0'+pixels.raw[y*3200:(y+1)*3200] for y in range(600))
        (folder/(name+'.png')).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',800,600,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
        old()
    p.update_canvas=present
    def draw(tag):
        nonlocal name
        name=tag
        audio.tick(g)
        view.draw(g)
        if g.state=='play':assert all(Mix_Playing(i) for i in range(4))
        if g.state in ('pause','rules'):assert not any(Mix_Playing(i) for i in range(4))
        if g.state not in ('pause','rules','confirm','dying'):assert Mix_PlayingMusic()
    def send_key(sym,*types):
        event=p.SDL_Event()
        for typ in types:
            event.type=event.key.type=typ
            event.key.keysym.sym=sym
            event.key.repeat=0
            assert p.SDL_PushEvent(ctypes.byref(event))==1
        assert handle_events(p.get_events(),g,p,audio)
    def key(sym):
        send_key(sym,p.SDL_KEYDOWN,p.SDL_KEYUP)
    try:
        draw('title')
        for tag in ('jobs','load','road'):
            key(p.SDLK_RETURN)
            draw(tag)
        key(p.SDLK_ESCAPE)
        draw('pause')
        key(p.SDLK_DOWN)
        key(p.SDLK_RETURN)
        draw('rules')
        key(p.SDLK_ESCAPE)
        key(p.SDLK_ESCAPE)
        g.god=True
        g.update(g.remaining)
        draw('clear')
        key(p.SDLK_RETURN)
        key(p.SDLK_DOWN)
        key(p.SDLK_RETURN)
        key(p.SDLK_RETURN)
        draw('pit-parts')
        key(p.SDLK_DOWN)
        draw('pit-net')
        key(p.SDLK_RETURN)
        g.update(4.30)
        assert g.enemies[0].lock_x==400
        draw('tunnel-lock')
        assert audio.in_tunnel
        g.held.add('right')
        g.update(.55)
        g.held.clear()
        for _ in range(150):
            g.update(1/120)
            if g.lure_status=='hit':break
        assert g.lure_status=='hit'
        g.update(.18)
        draw('lure-impact')
        g.effects.clear()
        g.debris.clear()
        g.enemies.clear()
        g.player.shield=False
        g.player.cargo_net=False
        g.player.part=-1
        g.player.boxes=3
        g.player.health=3
        draw('truck-3hp')
        g.god=False
        g.damage('barrier')
        g.player.invulnerable=0
        g.effects.clear()
        draw('truck-2hp')
        g.damage('barrier')
        g.player.invulnerable=0
        g.effects.clear()
        draw('truck-1hp')
        g.pickup('repair')
        assert g.player.health==2
        g.effects.clear()
        draw('truck-repaired')
        g.stage=3
        g.start()
        g.player.boxes=1
        g.finish(True)
        g.update(2.53)
        draw('delivery')
        key(p.SDLK_RETURN)
        draw('result')
        g=Game(828,god=True)
        g.start_practice()
        g.update(2.31)
        send_key(p.SDLK_DOWN,p.SDL_KEYDOWN)
        g.update(1.05)
        assert g.braking and .5<g.player.brake_heat<.55
        draw('brake-heating')
        g.update(.95)
        assert g.player.brake_locked and not g.braking and g.travel==1
        assert 'brake_hot' in g.events and 'brake_hot' in audio.sfx
        draw('overheat-lock')
        send_key(p.SDLK_DOWN,p.SDL_KEYUP)
        send_key(p.SDLK_DOWN,p.SDL_KEYDOWN)
        g.update(1.35)
        assert g.player.brake_locked and not g.braking
        draw('brake-cooling')
        g.update(2.3)
        assert not g.player.brake_locked and not g.braking
        send_key(p.SDLK_DOWN,p.SDL_KEYUP)
        send_key(p.SDLK_DOWN,p.SDL_KEYDOWN)
        g.update(.1)
        assert g.braking
        send_key(p.SDLK_DOWN,p.SDL_KEYUP)
        send_key(p.SDLK_RIGHT,p.SDL_KEYDOWN)
        key(p.SDLK_LSHIFT)
        send_key(p.SDLK_RIGHT,p.SDL_KEYUP)
        key(p.SDLK_SPACE)
        g.update(.54)
        assert 0<g.player.dodge_fill<.1 and .5<g.player.boost_fill<.8
        draw('boost-active')
        key(p.SDLK_ESCAPE)
        draw('drive-pause')
        key(p.SDLK_ESCAPE)
        g.update(3.)
        assert not g.player.boost and .2<g.player.boost_fill<.5
        draw('boost-charging')
        assert not handle_events([SimpleNamespace(type=p.SDL_QUIT)],g,p,audio)
    finally:
        p.update_canvas=old
        if audio.track in audio.music:audio.music[audio.track].stop()
        from sdl2.sdlmixer import Mix_HaltChannel
        Mix_HaltChannel(-1)
        del audio
        view.close()
        p.close_canvas()
    print('Scene capture, audio, SDL keyboard and quit checks passed.')
if __name__=='__main__':run(Path(sys.argv[1]))


