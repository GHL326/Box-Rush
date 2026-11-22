"""실행: python main.py / 빠른 구간 테스트: python main.py --test-mode"""
import argparse
import time

from config import HEIGHT, STAGE_SECONDS, WIDTH
from game import Game


def handle_events(events,g,p,audio):
    keys={p.SDLK_RETURN:'enter',p.SDLK_KP_ENTER:'enter',p.SDLK_UP:'up',p.SDLK_DOWN:'down',
          p.SDLK_LEFT:'left',p.SDLK_RIGHT:'right',p.SDLK_LSHIFT:'shift',p.SDLK_RSHIFT:'shift',
          p.SDLK_ESCAPE:'esc',p.SDLK_SPACE:'space',p.SDLK_r:'r'}
    from sdl2 import SDL_GetClipboardText
    entry_state=g.state
    for ev in events:
        if ev.type==p.SDL_QUIT:return False
        if ev.type not in (p.SDL_KEYDOWN,p.SDL_KEYUP):continue
        key=keys.get(ev.key)
        if ev.type==p.SDL_KEYUP:
            g.held.discard(key)
            continue
        if g.state!=entry_state:continue  # 같은 프레임의 남은 입력으로 새 메뉴가 눌리지 않게 한다.
        if g.state=='code' and ev.key not in (p.SDLK_RETURN,p.SDLK_KP_ENTER,p.SDLK_ESCAPE):
            if ev.key==p.SDLK_BACKSPACE:g.route_input=g.route_input[:-1]
            elif ev.key==p.SDLK_F2:
                raw=SDL_GetClipboardText()
                if isinstance(raw,bytes):g.route_input=raw.decode('utf8',errors='ignore').strip()[:24].upper()
            elif 48<=ev.key<=57 or 97<=ev.key<=122 or ev.key==45:
                g.route_input=(g.route_input+chr(ev.key).upper())[:24]
            g.route_error=''
            continue
        if ev.key==p.SDLK_m:audio.muted=not audio.muted
        if ev.key in (p.SDLK_LEFTBRACKET,p.SDLK_RIGHTBRACKET):
            audio.bgm=max(0,min(128,audio.bgm+(8 if ev.key==p.SDLK_RIGHTBRACKET else -8)))
        if ev.key in (p.SDLK_MINUS,p.SDLK_EQUALS):
            audio.volume=max(0,min(128,audio.volume+(8 if ev.key==p.SDLK_EQUALS else -8)))
        if key and key not in g.held:
            if g.state=='play':
                g.held.add(key)
                if key=='up':g.emit('accelerate')
            g.command(key)
            if g.quit_requested:return False
    return True


def main():
    parser=argparse.ArgumentParser(description='Box Rush playtest')
    for name in ('test-mode','boss','debug','god'):
        parser.add_argument('--'+name,action='store_true')
    parser.add_argument('--stage',type=int,choices=(1,2,3))
    parser.add_argument('--enemy',choices=ENEMIES)
    parser.add_argument('--item',choices=ITEMS)
    parser.add_argument('--pattern',choices=PATTERNS)
    parser.add_argument('--seed',type=int)
    parser.add_argument('--scene',choices=('lure','pit','arrival'),help='Jump to a playtest scene')
    args=parser.parse_args()
    import pico2d as p
    from render import Renderer
    from sound import Audio
    g=Game(args.seed,args.test_mode,args.god)
    g.debug=args.debug
    if any((args.stage,args.boss,args.enemy,args.item,args.pattern)):
        g.stage=3 if args.boss else args.stage or 1
        g.start()
        if args.boss:g.elapsed=g.duration-min(BOSS_TIME,g.duration/3)
        if args.enemy:g.spawn_enemy(args.enemy)
        if args.pattern:g.spawn_pattern(args.pattern)
        if args.item:g.objects.append(Object(args.item,1,480))
    if args.scene=='lure':
        g.start_practice()
    elif args.scene=='pit':
        g.player.health=2
        g.change('shop')
    elif args.scene=='arrival':
        g.stage=3
        g.start()
        g.player.boxes=1
        g.finish(True)
    p.open_canvas(WIDTH,HEIGHT,sync=True)
    p.hide_lattice()
    view=None
    audio=None
    try:
        view=Renderer(any(v is not None and v is not False for v in vars(args).values()))
        audio=Audio()
        last=time.perf_counter()
        while True:
            now=time.perf_counter()
            dt=now-last
            last=now
            state=g.state
            if not handle_events(p.get_events(),g,p,audio):break
            if state==g.state:g.update(dt)
            audio.tick(g)
            view.fps=1/max(dt,.00001)
            view.draw(g)
            p.delay(.001)
    finally:
        if audio and audio.track in audio.music:audio.music[audio.track].stop()
        from sdl2.sdlmixer import Mix_HaltChannel
        Mix_HaltChannel(-1)
        del audio
        if view:view.close()
        p.close_canvas()

if __name__=='__main__':main()

