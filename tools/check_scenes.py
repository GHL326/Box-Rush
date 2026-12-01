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

