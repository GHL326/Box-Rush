"""실행: python main.py / 빠른 구간 테스트: python main.py --test-mode"""
import argparse
import time

from config import HEIGHT, STAGE_SECONDS, WIDTH
from game import Game


def handle_events(events, game, api):
    keys = {api.SDLK_RETURN: 'enter', api.SDLK_KP_ENTER: 'enter',
            api.SDLK_UP: 'up', api.SDLK_DOWN: 'down',
            api.SDLK_LEFT: 'left', api.SDLK_RIGHT: 'right', api.SDLK_r: 'r'}
    for event in events:
        if event.type == api.SDL_QUIT:
            return False
        if event.type == api.SDL_KEYDOWN:
            if event.key == api.SDLK_ESCAPE:
                return False
            command = keys.get(event.key)
            if command:
                game.command(command)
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

