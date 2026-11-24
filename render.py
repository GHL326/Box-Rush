"""이미지를 한 번 로드하고 각 상태의 화면을 그린다. 좌표 원점은 왼쪽 아래."""
import ctypes
import math
import os
from pathlib import Path

import pico2d as p
from sdl2.sdlttf import TTF_SizeUTF8

from config import (
    COOLDOWNS, INITIAL_HEALTH, OBSTACLE_SIZES, PLAYER_SIZE, PLAYER_Y,
    POINTS_PER_BOX, TARGET_SCORE,
)

ROOT = Path(__file__).resolve().parent
WHITE = (246, 242, 229)
MUTED = (166, 184, 202)
ORANGE = (255, 164, 79)
GREEN = (115, 221, 174)
RED = (255, 130, 115)
NAVY = (16, 31, 49)


def find_font():
    candidates = [
        os.environ.get('BOX_RUSH_FONT', ''),
        str(ROOT / 'resources' / 'font.ttf'),
        str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'bahnschrift.ttf'),
        str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'NotoSansKR-VF.ttf'),
        str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'malgun.ttf'),
        '/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/System/Library/Fonts/AppleSDGothicNeo.ttc',
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise FileNotFoundError('한글 폰트를 찾지 못했습니다. BOX_RUSH_FONT 환경 변수에 한글 TTF/OTF 경로를 지정하세요.')


class Renderer:
    def __init__(self, test_mode=False):
        # 도로가 경고색 아래로 비치도록 도형에도 SDL 알파 혼합을 적용한다.
        import importlib
        backend=importlib.import_module('pico2d.pico2d')
        p.SDL_SetRenderDrawBlendMode(backend.renderer,p.SDL_BLENDMODE_BLEND)
        self.images = {f.stem:p.load_image(str(f)) for f in (ROOT/'resources').glob('*.png')}
        font_path = find_font()
        from sdl2.sdlttf import TTF_SetFontStyle, TTF_STYLE_BOLD, TTF_OpenFontIndex
        sizes=(12,13,14,15,16,17,18,20,22,28,32,36,38,48,56)
        self.fonts={size:p.load_font(font_path,size) for size in sizes}
        number_path=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'consolab.ttf'
        self.digits={size:p.load_font(str(number_path),size) for size in sizes} if number_path.is_file() else {}
        for size,font in self.fonts.items():
            # Windows Noto Sans KR VF의 기본 두께는 Thin. 실제 Medium/Bold 인스턴스를 연다.
            face=None
            if Path(font_path).name.lower()=='notosanskr-vf.ttf':
                face=TTF_OpenFontIndex(font_path.encode('utf-8'),size,(6 if size>=20 else 5)<<16)
            if face:
                p.TTF_CloseFont(font.font)
                font.font=face
            elif size>=20 and Path(font_path).name.lower()!='bahnschrift.ttf':
                TTF_SetFontStyle(font.font,TTF_STYLE_BOLD)
        self.test_mode = test_mode

    def text(self, value, x, y, size=18, color=WHITE, center=False):
        chars=str(value)
        numeric=all(c in '0123456789.,:/-+ xSABCD' for c in chars)
        font=(self.digits if numeric and self.digits else self.fonts)[size]
        if center:
            width, height = ctypes.c_int(), ctypes.c_int()
            TTF_SizeUTF8(font.font, str(value).encode('utf-8'), ctypes.byref(width), ctypes.byref(height))
            x -= width.value / 2
        font.draw(x, y, str(value), color)

    @staticmethod
    def rect(x, y, w, h, color):
        p.draw_rectangle(x, y, x + w, y + h, *color, filled=True)

    def image(self, name, x, y, w=None, h=None):
        self.images[name].draw(x, y, w, h)

    def truck(self, x, y, boxes, scale=1.0, visible=True):
        if not visible:
            return
        self.image('truck', x, y, PLAYER_SIZE[0] * scale, PLAYER_SIZE[1] * scale)
        # 2열 3행으로 배치해 0~5개의 적재량을 실제 스프라이트로 표현한다.
        positions = [(-10, 4), (10, 4), (-10, -15), (10, -15), (0, -34)]
        for dx, dy in positions[:boxes]:
            self.image('box', x + dx * scale, y + dy * scale, 18 * scale, 18 * scale)

    def scenery(self, scroll=0):
        offset = scroll % 600
        self.image('road', 400, 300 - offset, 800, 600)
        self.image('road', 400, 900 - offset, 800, 600)
        for index in range(4):
            y = (index * 210 - scroll * 0.8) % 840 - 100
            self.image('tree', 62, y, 100, 106)
            self.image('tree', 738, y + 90, 100, 106)
            self.image('cone', 124, y + 90, 24, 30)
            self.image('cone', 683, y + 12, 24, 30)


    def sprite(self,key,x,y,w,h,angle=0,alpha=1):
        im=self.images[key]
        scale=min(w/im.w,h/im.h)
        im.opacify(alpha)
        im.rotate_draw(angle,x,y,im.w*scale,im.h*scale)
        im.opacify(1.)

    def button(self,label,x,y,width,active):
        if active:
            self.image('dash_selected',x+width/2,y,width,37)
        else:
            self.rect(x+9,y-15,width-22,1,(87,104,113))
        self.text(label,x+35,y,20,(16,32,43) if active else WHITE)

    def strip(self,x,y,n=6):
        for i in range(n):
            p.draw_line(x+i*9,y,x+i*9+7,y+10,*ORANGE)

    def route_entry(self,g):
        self.scenery(112)
        self.plate(171,115,458,365)
        self.text('Route Code',208,423,38)
        self.text('Enter the code from a result screen.',208,368,18,MUTED)
        self.rect(208,276,380,54,(31,50,66))
        self.text(g.route_input or VERSION+'-_______',225,303,22,WHITE if g.route_input else MUTED)
        if g.route_error:self.text(g.route_error,208,244,16,RED)
        self.text('F2   PASTE     ENTER   DRIVE',208,191,16,ORANGE)
        self.text('ESC   BACK',208,151,14,MUTED)

    def mirror(self,g):
        x,y,w,h=267,550,266,47
        self.image('dash_mirror',400,y+h/2,w,h)
        self.text('REAR',x+14,y+34,12,MUTED)
        left,right=x+48,x+w-48
        def project(px):
            return left+(right-left)*(min(ROAD_MAX,max(ROAD_MIN,px))-ROAD_MIN)/(ROAD_MAX-ROAD_MIN)
        for ratio in (1/3,2/3):
            self.rect(left+(right-left)*ratio,y+10,1,25,(60,76,89))
        for enemy in g.enemies:
            if enemy.kind not in ('chaser','thief') or enemy.y>=PLAYER_Y or enemy.state=='EXIT':
                continue
            locked=enemy.state=='WARNING' and enemy.lock_x is not None
            px=project(enemy.lock_x if locked else enemy.x)
            close=max(0.,min(1.,1-(PLAYER_Y-enemy.y)/155))
            size=12+17*close
            py=y+23
            key='enemy_'+enemy.kind
            self.sprite(key,px,py,size,max(13,size*1.07),math.pi)
            if locked:
                self.rect(px-13,y+8,26,2,ORANGE)
                if enemy.timer>getattr(enemy,'warning_length',WARNING)-.24:
                    for dx in (-5,5):self.rect(px+dx-2,py-9,4,4,(255,240,157))

    def player_trim(self,pl,x,y,t,first_box=False,scale=1.,angle=0.,show_cargo=True):
        sin_a,cos_a=math.sin(angle),math.cos(angle)
        def point(dx,dy):
            return (x+(dx*cos_a-dy*sin_a)*scale,y+(dx*sin_a+dy*cos_a)*scale)
        def stroke(points,color,width=1):
            for row in range(width):
                path=[point(dx,dy+row-(width-1)/2) for dx,dy in points]
                for first,second in zip(path,path[1:]):
                    p.draw_line(*first,*second,*color)
        if pl.health<3:
            # Crumpled front corner, a scuffed hood and a split rear bumper.
            stroke([(-25,48),(-21,48),(-16,55),(-8,56)],(93,42,35),4)
            stroke([(-24,45),(-18,46),(-13,52)],(255,199,110),2)
            stroke([(-22,39),(-16,41),(-12,40),(-7,44)],(105,47,42),2)
            stroke([(7,-52),(13,-48),(17,-55),(24,-52)],(54,40,37),4)
            stroke([(8,-50),(13,-47),(17,-52),(24,-50)],(224,134,73))
        if pl.health<=1:
            # The crack and missing tail light stay visible even between blinks.
            stroke([(-19,28),(-11,31),(-2,26),(6,29),(16,25)],(33,60,73),3)
            stroke([(-19,29),(-11,32),(-2,27),(6,30),(16,26)],(203,240,249),2)
            stroke([(-11,32),(-8,34),(-4,35)],(203,240,249))
            stroke([(-2,27),(1,22),(5,20)],(203,240,249))
            stroke([(20,49),(15,41),(22,37),(19,34)],(87,43,42),3)
            stroke([(-24,-49),(-12,-49)],(44,37,41),6)
            stroke([(-21,-48),(-18,-50),(-15,-47)],RED if int(t*5)%2 else (117,61,53),2)
        if first_box and pl.boxes:
            stroke([(-15,0),(-5,0)],(99,231,255),2)
        if pl.part==0:
            for dx in (-30,26):
                for dy in (-27,-23):stroke([(dx,dy),(dx+4,dy)],(125,209,221),2)
        if pl.cargo_net and pl.boxes and show_cargo:
            for dx in (-13,0,13):
                stroke([(dx,4),(-dx,-35)],(236,213,145,195))

    def place_sign(self,label,x,y):
        self.plate(x-81,y-15,162,30)
        self.text(label,x,y,15,WHITE,True)

    def road_details(self,g,drift):
        scroll=g.scroll+drift
        if g.stage==1:
            for row in range(3):
                y=(row*244-scroll)%732-70
                for side in (18,678):
                    self.rect(side,y,102,68,(94,60,53))
                    self.rect(side+12,y+5,29,34,(56,41,42))
                    for j in range(6):
                        self.rect(side+j*17,y+48,17,17,(230,123,70) if j%2 else (245,211,162))
            if g.elapsed<3:self.place_sign('Market Street',400,459)
        elif g.stage==2:
            if g.tunnel:
                p.draw_rectangle(0,0,800,600,13,31,45,106,filled=True)
                self.rect(0,0,143,600,(29,40,48))
                self.rect(652,0,148,600,(29,40,48))
                for row in range(6):
                    y=(row*108-scroll*.8)%648
                    self.rect(21,y,93,3,(48,60,68))
                    self.rect(687,y,93,3,(48,60,68))
                for x in (142,644):
                    self.rect(x,0,13,600,(53,68,75))
                    for row in range(5):
                        y=(row*138-scroll)%690
                        self.rect(x-8,y,28,6,(245,200,133))
                        p.draw_rectangle(x-23,y-12,x+43,y+14,248,194,91,28,filled=True)
            if 1<=g.elapsed<3.3:self.place_sign('Work Tunnel',400,460)
            if g.duration-3<=g.elapsed<g.duration-1:self.place_sign('Tunnel Exit',400,460)
        else:
            p.draw_rectangle(0,390,800,600,255,155,92,24,filled=True)
            if g.remaining<10:self.place_sign('Dawn Depot',400,475)

    def arrival_scene(self,g):
        t=ARRIVAL_TIME if g.state=='result' else min(ARRIVAL_TIME,g.arrival)
        move=min(1.,t/1.65)
        ease=1-(1-move)**3
        self.scenery(g.scroll+220*ease)
        p.draw_rectangle(0,380,800,600,255,154,97,35,filled=True)
        self.rect(544,311,242,235,(25,36,51))
        self.rect(553,320,228,225,(45,62,77))
        self.rect(556,467,222,70,(68,80,90))
        self.rect(573,340,112,113,(57,77,86))
        for i in range(8):self.rect(573,340+i*14,112,2,(80,99,104))
        self.rect(705,343,51,102,(26,39,50))
        self.rect(711,400,39,39,(236,179,106))
        self.rect(717,406,27,27,(149,181,191))
        self.rect(709,379,5,12,(173,188,193))
        self.rect(565,319,191,17,(100,104,100))
        for i in range(9):
            self.rect(570+21*i,318,10,3,ORANGE)
        self.place_sign('DAWN DEPOT',660,495)
        self.rect(546,309,229,4,ORANGE)
        for car in g.enemies:
            if t<1.1:
                self.sprite('boss_truck' if car.kind=='boss' else 'enemy_'+car.kind,car.x,car.y-t*240,75,125,0,max(0,1-t/1.1))
        truck_x=g.player.x+(542-g.player.x)*ease
        truck_y=PLAYER_Y+(234-PLAYER_Y)*ease
        box_count=g.player.boxes
        handed=min(box_count,max(0,int((t-2.24)/.26))) if t>=2.24 else 0
        transferring=t>=2.24 and handed<box_count
        remaining=box_count-handed-int(transferring)
        self.truck(truck_x,truck_y,remaining,1.)
        self.player_trim(g.player,truck_x,truck_y,g.total,g.first_box and remaining>0,show_cargo=bool(remaining))
        worker=min(1.,max(0.,(t-1.6)/.74))
        wx,wy=727-128*worker,378-118*worker
        sway=math.sin(worker*18)*4 if 0<worker<1 else 0
        self.rect(wx-12,wy-15,24,30,(23,42,57))
        self.rect(wx-8,wy-11,16,23,(66,127,149))
        self.rect(wx-8,wy-24+sway,6,10,(28,34,45))
        self.rect(wx+2,wy-24-sway,6,10,(28,34,45))
        self.rect(wx-7,wy+13,14,11,(236,180,136))
        self.rect(wx-10,wy+22,20,6,ORANGE)
        self.rect(wx-5,wy+26,11,3,(255,200,106))
        for index in range(handed):
            self.sprite('box',613+(index%3)*26,229+(index//3)*20,22,22)
        if transferring:
            f=((t-2.24)%.26)/.26
            self.sprite('box',truck_x+(wx-truck_x)*f,truck_y-18+f*15,19,19)
        if g.state=='arriving':
            self.plate(31,434,282,115)
            self.text('Delivered!',55,504,36)
            self.text(f'{box_count} box'+('' if box_count==1 else 'es')+' safe',56,458,17,GREEN)
            self.text('ENTER   SKIP',613,71,16,ORANGE)


    def draw(self,g):
        p.clear_canvas()
        if g.state=='title':self.title(g)
        elif g.state in ('play','dying'):self.play(g)
        elif g.state=='result':self.result(g)
        elif g.state=='arriving':self.arrival_scene(g)
        elif g.state=='code':self.route_entry(g)
        elif g.state in ('pause','rules','confirm'):
            if g.previous=='play':self.play(g)
            else:self.dispatch(g,g.previous)
            self.overlay(g)
        else:self.dispatch(g,g.state)
        if self.test_mode:self.text('TEST',775,546,12,ORANGE,True)
        p.update_canvas()

    def title(self,g):
        t=g.title_time
        self.scenery(t*90)
        self.sprite('barrier',400,470-(t*90)%710,85,85)
        self.sprite('enemy_chaser',550,490+12*math.sin(.8*t),75,144)
        x=575+3*math.sin(1.6*t)
        self.truck(x,203+2*math.sin(2*t),3,1.46)
        self.image('title_edge',400,300,800,600)
        self.strip(42,514,8)
        self.sprite('logo_box',180,426,277,108)
        self.sprite('logo_rush',226,328,370,113)
        for i,label in enumerate(('Start','Route Code','Quit')):
            self.button(label,49,194-i*43,280,g.menu_index==i)
        self.text('UP / DOWN   SELECT     ENTER   OK',50,54,14,MUTED)

    def plate(self,x,y,w,h):
        self.image('dash_plate',x+w/2,y+h/2,w,h)

    def overlay(self,g):
        p.draw_rectangle(0,0,800,600,5,13,21,94,filled=True)
        x=448 if g.player.x<400 else 17
        self.plate(x,136 if g.state=='pause' else 90,335,369 if g.state=='pause' else 420)
        left=x+23
        if g.state=='pause':
            self.text('Paused',left,458,32)
            self.text(DEPOT_NAMES[g.stage-1],left,410,20)
            self.text(f'{math.ceil(g.remaining)}s',x+276,410,20,ORANGE)
            self.image('dash_truck',left+12,376,25,25)
            self.text(str(g.player.health),left+32,376,17)
            self.image('box',left+75,376,19,19)
            self.text(str(g.player.boxes),left+92,376,17)
            self.text(f'{g.score:,}  PTS',left+146,376,17,MUTED)
            for i,label in enumerate(('Resume','How to Play','Main Menu','Quit')):
                self.button(label,left,319-42*i,288,g.pause_index==i)
            self.text('ESC   RESUME',left,157,14,MUTED)
        elif g.state=='rules':
            self.text('How to Play',left,462,32)
            self.text('Keep your truck and boxes safe.',left,408,16)
            self.text('Beat the chase with at least one box.',left,380,16)
            for i,(key,action) in enumerate((('LEFT / RIGHT','Steer'),('UP','Speed up'),('DOWN','Brake • watch heat'),('SPACE','Boost'),('SHIFT + L / R','Quick dodge'))):
                y=335-i*34
                self.text(key,left,y,14,ORANGE)
                self.text(action,left+127,y,15)
            self.button('Back',left,138,288,True)
        else:
            self.text('End this run?',left,444,28)
            self.text('Your current run will end.',left,380,18,MUTED)
            for i,label in enumerate(('Cancel','Main Menu' if g.pause_index==2 else 'Quit')):
                self.button(label,left,272-i*52,288,g.confirm_index==i)

    def result(self,g):
        if g.success:self.arrival_scene(g)
        else:self.play(g,hud=False)
        p.draw_rectangle(0,0,800,600,8,16,26,65,filled=True)
        x=14 if g.success else 445 if g.player.x<390 else 14
        self.plate(x,48,342,504)
        left=x+24
        self.strip(left,515,5)
        self.text('Practice Done' if g.practice else 'Delivered!' if g.success else 'Run Failed',left,463,38)
        reason='You made it!' if g.success else 'Truck wrecked' if g.death_kind=='wreck' else 'All boxes lost'
        self.text(reason,left,419,20,GREEN if g.success else ORANGE)
        self.rect(left,386,291,1,(66,82,93))
        self.text('Score',left,362,16,MUTED)
        self.text(f'{g.score:,}',left,316,38)
        self.text('Rank',x+258,362,16,MUTED)
        self.text(g.grade,x+258,316,38,ORANGE)
        self.text(f'Stage {g.stage}/3   Boxes {g.player.boxes}   Best combo {g.best}',left,250,17)
        if g.practice:
            self.text('Chaser shaken off!' if g.lure_status=='hit' else 'Wait for LOCKED and steer.',left,213,16,GREEN)
        else:
            if g.job:
                self.text(JOBS[g.job][0]+('  -  Goal met' if g.job_ok else '  -  Goal missed'),left,222,16,GREEN if g.job_ok else ORANGE)
            self.text('Route Code  '+g.route_code,left,196,15,MUTED)
        self.button('Retry',left,154,291,g.menu_index==0)
        self.button('Main Menu',left,112,291,g.menu_index==1)
        self.text('UP / DOWN   SELECT    ENTER   OK',left,70,13,MUTED)

    def dispatch(self,g,state):
        self.scenery(g.scroll)
        self.image('title_edge',400,300,800,600)
        self.truck(555,250,g.selected if state=='select' else g.player.boxes,1.5)
        if state in ('parts','shop','serviced'):
            from dataclasses import replace
            preview=replace(g.player,part=g.part_pick,cargo_net=g.part_pick==1) if state=='parts' else g.player
            self.player_trim(preview,555,250,g.total,g.first_box,1.5)
        heading={'jobs':'Pick a Job','parts':'Pick a Part','select':'Choose Boxes','clear':'Stage Clear','shop':'Pit Stop','serviced':'Ready to Go'}[state]
        self.strip(42,503)
        self.text(heading,41,445,38)
        if state in ('jobs','parts'):
            options=JOBS if state=='jobs' else PARTS
            for i,option in enumerate(options):
                y=358-i*79
                current=g.job if state=='jobs' else g.part_pick
                self.button(option[0],43,y,290,current==i)
                self.text(option[1],49,y-34,15,MUTED)
        elif state=='select':
            self.text(f'{g.selected} / 5',42,338,48,ORANGE)
            self.text('UP / DOWN   CHANGE BOXES',45,283,18)
            self.text('Quick steering' if g.selected<=2 else 'Heavy steering' if g.selected>=4 else 'Steady steering',45,239,16,MUTED)
        elif state in ('shop','serviced'):
            self.text(f'Life {g.player.health}/3    Boxes {g.player.boxes}/5',42,381,18)
            for i,label in enumerate(('Fix Truck','Add Boxes','Add Shield','Lighter Truck')):
                active=i==g.choice
                suffix=' - Done' if active and state=='serviced' else ' - Full' if state=='shop' and not g.service_available()[i] else ''
                self.button(label+suffix,43,310-43*i,295,active)
        else:
            self.text(f'{g.stage} / 3',42,338,48,ORANGE)
            self.text(f'Boxes {g.player.boxes}    Score {g.score:,}',43,260,20)
        self.text({'jobs':'ENTER   CHOOSE','parts':'ENTER   FIT PART','select':'ENTER   DRIVE','shop':'UP / DOWN   SELECT    ENTER   OK','serviced':'ENTER   NEXT STAGE','clear':'ENTER   PIT STOP'}[state],43,86,18,ORANGE)

    def ending_truck(self,g):
        # 주행 데이터는 동결된 상태다. 위치·회전·연기는 전용 시계에서만 계산한다.
        t=g.death_time
        frac=min(1,t/DEATH_SECONDS)
        settled=1-(1-frac)**2
        wreck=g.death_kind=='wreck'
        x=g.player.x+(22*settled if wreck else 0)
        y=PLAYER_Y-18*settled
        angle=.29*settled if wreck else 0
        if wreck:
            x+=8*math.sin(44*t)*max(0,1-t/.38)
            for i in range(3):
                self.sprite('smoke',x-27-i*10,y+36+18*i+12*frac,39+9*i,38+9*i,0,.33*settled)
        self.sprite('truck',x,y,*PLAYER_SIZE,angle)
        for dx,dy in [(-10,4),(10,4),(-10,-15),(10,-15),(0,-34)][:g.player.boxes]:
            self.sprite('box',x+dx*math.cos(angle)-dy*math.sin(angle),y+dx*math.sin(angle)+dy*math.cos(angle),18,18,angle)
        self.player_trim(g.player,x,y,g.total,g.first_box,angle=angle)
        if wreck and t<.30:self.sprite('impact',x-18,y+48,80,64,0,1-t/.30)
        if not wreck and frac<.94:
            self.sprite('box',x+g.loss_direction*90*frac,y-20+math.sin(frac*math.pi)*46-frac*70,30,30,frac*5, min(1,(1-frac)*5))


    def enemy_sprite(self,e,objects,player,ending):
        width,height=(110,175) if e.kind=='boss' else (72,120)
        key='boss_truck' if e.kind=='boss' else 'enemy_'+e.kind
        y=e.y
        # A chase starts behind the bumper. An actual strike can still make contact.
        if e.kind=='chaser' and e.state not in ('ATTACK','EXIT'):
            if abs(e.x-player.x)<64:
                y=min(y,PLAYER_Y-PLAYER_SIZE[1]/2-height/2-8)
        opacity=1.
        if any(abs(o.x-e.x)<(width+SIZE.get(o.kind,(48,48))[0])/2
               and abs(o.y-y)<(height+SIZE.get(o.kind,(48,48))[1])/2 for o in objects):
            opacity=.52
        if not ending and abs(e.x-player.x)<52 and abs(y-PLAYER_Y)<86:
            opacity=min(opacity,.62)
        self.sprite(key,e.x,y,width,height,0,opacity)

    def play(self,g,hud=True):
        pl=g.player
        ending=g.state=='dying' or (g.state=='result' and not g.success)
        f=g.death_time/DEATH_SECONDS if ending else 0
        drift=g.speed*.36*(1-(1-f)**3)
        self.scenery(g.scroll+drift)
        if g.stage>=2:
            for i in range(4):
                y=(i*190-g.scroll-drift)%760-60
                if g.stage==2:self.image('barrier',108,y+36,34,34)
                else:
                    self.rect(95,y,8,76,(86,87,90))
                    self.rect(102,y+55,10,12,ORANGE if int(g.total*3)%2 else RED)
                    self.rect(690,y,8,76,(86,87,90))
        if g.stage==3:p.draw_rectangle(0,0,800,600,13,16,40,48,filled=True)
        self.road_details(g,drift)
        warnings={}
        if not ending:
            for enemy in g.enemies:
                if enemy.state!='WARNING':
                    continue
                for index,x in enumerate(enemy.target_positions(),1):
                    warnings.setdefault(x,(index if enemy.attack=='volley' else None,enemy.lure,66 if enemy.kind=='boss' else 53))
        for x,(_,_,radius) in warnings.items():
            low,high=max(180,x-radius),min(620,x+radius)
            p.draw_rectangle(low,80,high,532,235,49,34,28,filled=True)
            for edge in (low,high):
                self.rect(edge,80,3,452,(184,66,52))
        for o in g.objects:
            key='item_'+o.kind if o.kind in ITEMS else o.kind
            sz=SIZE.get(o.kind,(48,48))
            if o.kind in ITEMS:
                scale=1+.1*math.sin(g.total*7)
                sz=(48*scale,48*scale)
            self.sprite(key,o.x,o.y-drift,*sz)
            if o.target>=0 and int(g.total*8)%2:self.rect(o.x+(22 if LANES[o.target]+o.target_offset>LANES[o.lane]+o.offset else -27),o.y,8,12,ORANGE)
            if g.debug:
                w,h=HIT.get(o.kind,(40,40))
                p.draw_rectangle(o.x-w/2,o.y-h/2,o.x+w/2,o.y+h/2,0,255,120)
        for e in g.enemies:
            self.enemy_sprite(e,g.objects,pl,ending)
            if e.state=='WARNING' and not ending:
                if e.kind=='blocker' and int(g.total*8)%2:self.rect(e.x+(32 if e.target_positions()[0]>e.x else -40),e.y,10,14,ORANGE)
            if e.kind=='thief' and e.state=='ATTACK':self.rect(e.x-22,e.y+62,44*min(1,e.steal/.65),5,RED)
            if g.debug:self.text(e.state,e.x,e.y,12,WHITE,True)
        for debris in g.debris:
            t=debris.age/DEBRIS_TIME
            x=debris.x+debris.direction*(215 if debris.kind=='box' else 155)*t
            y=debris.y+debris.travel_y*70*t+58*math.sin(math.pi*t)
            width,height=SIZE[debris.kind]
            self.sprite(debris.kind,x,y,width,height,debris.direction*5*t,min(1.,(1-t)*3))
            if t<.34:
                self.sprite('impact',debris.x,debris.y,66,56,0,.8*(1-t/.34))
        if ending:
            self.ending_truck(g)
        else:
            if g.travel>1:
                self.sprite('speed_line',168,310,38,165,math.pi/2,.7)
                self.sprite('speed_line',632,220,38,165,math.pi/2,.7)
            if pl.boost:self.sprite('boost',pl.x,PLAYER_Y-74,35,62)
            angle=-pl.vx*.00036
            j=math.sin(g.total*100)*SHAKE if pl.invulnerable>.78 else 0
            if pl.shield:self.sprite('shield_effect',pl.x,PLAYER_Y+28,102,105,0,.38)
            if pl.health==1:
                self.sprite('smoke',pl.x+24+4*math.sin(g.total*5),PLAYER_Y+54,28,31,0,.34)
            if g.state=='result' or not pl.invulnerable or int(pl.invulnerable*14)%2==0:
                self.sprite('truck',pl.x+j,PLAYER_Y,*PLAYER_SIZE,angle)
                for dx,dy in [(-10,4),(10,4),(-10,-15),(10,-15),(0,-34)][:pl.boxes]:
                    self.sprite('box',pl.x+j+dx*math.cos(angle)-dy*math.sin(angle),
                                PLAYER_Y+dx*math.sin(angle)+dy*math.cos(angle),18,18,angle)
                self.player_trim(pl,pl.x+j,PLAYER_Y,g.total,g.first_box,angle=angle)

            for key,x,y,t in g.effects:
                if key=='pickup':
                    for i in range(5):
                        angle=i*2*math.pi/5
                        self.sprite('impact',x+math.cos(angle)*(1-t)*48,y+math.sin(angle)*(1-t)*48,14,14,angle,t*2)
                if key=='ghost':self.sprite('truck',x,y,*PLAYER_SIZE,0,min(.6,t*2))
                if key=='impact':
                    self.sprite('impact',x,y,92,75)
                    self.sprite('smoke',x+17,y-19,58,50,0,.65)
                if key=='box':self.sprite('box',x+(1-2*t)*70,y+(1-2*t)*100,30,30,t*8)
        if hud and not ending:
            # Compact lane flags sit in the HUD gutter, outside the traffic.
            for x,(number,lure,_) in warnings.items():
                self.rect(x-33,506,66,24,(110,32,25))
                self.text(f'HIT {number}' if number else 'LOCKED' if lure else 'WATCH',x,518,14,WHITE,True)
        if not hud or ending:return
        self.instruments(g)
        notice=g.message if g.message_time else 'Boss incoming' if g.stage==3 and g.boss_signal and not g.boss else ''
        if notice:
            lines=wrap(notice,18)
            height=14+18*len(lines)
            self.plate(4,536-height,143,height)
            for row,line in enumerate(lines):
                self.text(line,14,522-18*row,15,WHITE)
        if g.debug:self.text(f'FPS {getattr(self,"fps",0):.0f}',32,497,14)
        if g.debug:
            w,h=PLAYER_HITBOX
            p.draw_rectangle(pl.x-w/2,PLAYER_Y-h/2,pl.x+w/2,PLAYER_Y+h/2,0,240,160)
    def meter(self, x, icon, label, key, fill, color, *, ready=False, running=False):
        self.image(icon,x+15,27,29,29)
        start=x+36
        self.text(label,start,39,14,WHITE)
        self.rect(start+104,32,45,14,(53,72,83))
        self.text(key,start+127,39,12,(226,237,235),True)
        length=149
        self.rect(start,14,length,8,(72,90,101))
        pixels=round(length*max(0.,min(fill,1.)))
        if pixels:
            self.rect(start,14,pixels,8,color)
        if running:
            # A moving leading edge marks the remaining burn time.
            self.rect(start+max(0,pixels-3),12,3,12,WHITE)
        else:
            for i in range(1,8):
                self.rect(start+length*i/8,14,1,8,(30,47,59))
        if ready:
            self.rect(start+length-4,12,4,12,WHITE)

    def instruments(self,g):
        pl=g.player
        self.image('dash_corner',109,573,218,52)
        self.text('FINAL CHASE' if g.boss else f'ROUTE  0{g.stage} / 03',15,586,12,ORANGE)
        self.text(DEPOT_NAMES[g.stage-1],15,564,18)
        seconds=math.ceil(g.remaining)
        self.text(f'{seconds//60}:{seconds%60:02d}',181,573,20,WHITE,True)
        self.mirror(g)
        self.images['dash_corner'].composite_draw(0,'h',708,573,184,52)
        self.text('SCORE',644,584,12,MUTED)
        self.text(f'{g.score:,}',711,565,22,WHITE,True)
        if g.combo:
            self.text(f'x{g.combo}',766,584,14,ORANGE,True)
        self.image('dash_deck',400,28,800,57)
        self.image('dash_truck',30,37,31,31)
        for i in range(INITIAL_HEALTH):
            self.rect(53+i*25,32,20,8,((239,129,94) if pl.health==1 else GREEN)
                      if i<pl.health else (72,87,98))
        self.image('box',30,14,20,20)
        self.text(f'{pl.boxes} / {MAX_BOXES}',53,15,16)
        heat=pl.brake_heat
        label='BRAKE HEAT'
        color=(110,204,235) if heat<.5 else ORANGE if heat<.8 else RED
        if pl.brake_locked:
            label='OVERHEAT' if heat>.85 else 'COOLING'
            color=RED
        elif pl.brake_needs_press and 'down' in g.held:
            label='TAP DOWN'
        self.meter(194,'dash_disc',label,'DOWN',heat,color)
        x=194+36+round(149*BRAKE_UNLOCK_HEAT)
        if pl.brake_locked:
            self.rect(x,11,2,14,WHITE)
        self.meter(397,'dash_dodge','DODGE','SHIFT',pl.dodge_fill,
                   (117,221,197),ready=not pl.dodge_cd)
        label='BOOST ON' if pl.boost else 'CHARGING' if pl.boost_cd else 'BOOST'
        self.meter(600,'dash_turbo',label,'SPACE',pl.boost_fill,
                   ORANGE if pl.boost else (143,197,224) if pl.boost_cd else GREEN,
                   ready=not pl.boost_cd,running=bool(pl.boost))
        # Temporary effects live in the shoulder, clear of the truck and its pursuer.
        if pl.shield:self.sprite('item_shield',21,80,23,25)
        if pl.light or pl.shop:self.sprite('item_lightweight',49,80,22,25)
        if pl.oil:self.text('OIL',82,80,15,ORANGE)

    def close(self):
        self.images.clear()
        for font in (*self.fonts.values(),*self.digits.values()):p.TTF_CloseFont(font.font)
        self.digits.clear()
        self.fonts.clear()

