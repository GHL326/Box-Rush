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
