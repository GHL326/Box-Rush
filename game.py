"""pico2d에 의존하지 않는 게임 규칙. 테스트에서도 같은 코드를 사용한다."""
from dataclasses import dataclass
import math
import random

from config import (
    COOLDOWNS, INITIAL_HEALTH, INVULNERABLE_SECONDS, LANES,
    LANE_CHANGE_SECONDS, OBSTACLE_HITBOXES, OBSTACLE_SIZES,
    PLAYER_HITBOX, PLAYER_Y, POINTS_PER_BOX, STAGES, STAGE_SECONDS,
    TARGET_SCORE, HEIGHT,
)


@dataclass
class Player:
    boxes:int=3
    health:int=INITIAL_HEALTH
    lane:int=1
    x:float=400.
    vx:float=0.
    dodge_left:float=0.
    dodge_dir:int=0
    part:int=-1
    cargo_net:bool=False
    oil:float=0.
    light:float=0.
    shop:bool=False
    shield:bool=False
    invulnerable:float=0.
    boost:float=0.
    boost_cd:float=0.
    dodge_cd:float=0.
    dodge:bool=False
    brake_heat:float=0.
    brake_locked:bool=False
    brake_needs_press:bool=False

    def update_brake(self, held, dt):
        if held and not (self.brake_locked or self.brake_needs_press or self.boost):
            self.brake_heat = min(1., self.brake_heat + BRAKE_HEAT_RATE * dt)
            if self.brake_heat >= 1. - 1e-9:
                self.brake_heat = 1.
                self.brake_locked = self.brake_needs_press = True
                return False
            return True
        self.brake_heat = max(0., self.brake_heat - BRAKE_COOL_RATE * dt)
        if self.brake_locked and self.brake_heat <= BRAKE_UNLOCK_HEAT + 1e-9:
            self.brake_locked = False
        return False

    @property
    def boost_fill(self):
        if self.boost:
            return self.boost / BOOST_TIME
        return max(0., 1. - self.boost_cd / (BOOST_CD - BOOST_TIME))

    @property
    def dodge_fill(self):
        return 1. - self.dodge_cd / DODGE_CD

    @property
    def factor(self):
        return (1.5 if self.oil else 1)*(.5 if self.light else 1)
    def move(self,d,emergency):
        if not emergency or self.dodge_cd:
            return False
        if d<0 and self.x<=ROAD_MIN or d>0 and self.x>=ROAD_MAX:
            return False
        self.dodge_left,self.dodge_dir,self.dodge_cd=DODGE_LENGTH,d,DODGE_CD
        self.dodge=True
        return True

    def step(self,dt,steer=0):
        for name in ('invulnerable','oil','light','boost','boost_cd','dodge_cd'):
            setattr(self,name,max(0.,getattr(self,name)-dt))
        cap=STEER_SPEED[max(1,self.boxes)]/math.sqrt(self.factor)
        if self.dodge_left>0:
            self.vx=self.dodge_dir*DODGE_SPEED
            self.dodge_left=max(0.,self.dodge_left-dt)
            self.dodge=bool(self.dodge_left)
            if not self.dodge:self.vx=self.dodge_dir*cap
        else:
            target=steer*cap
            accel=(1900-155*self.boxes)/(1.5 if self.oil else 1.)
            if self.shop:accel*=1.18
            if not steer:accel*=1.5
            self.vx+=max(-accel*dt,min(accel*dt,target-self.vx))
        dest=self.x+self.vx*dt
        self.x=min(ROAD_MAX,max(ROAD_MIN,dest))
        if self.x!=dest:
            self.vx=0.
            self.dodge_left=0.
            self.dodge=False
        self.lane=min(range(3),key=lambda lane:abs(LANES[lane]-self.x))


DEBRIS_TIME = .62


@dataclass
class Debris:
    kind: str
    x: float
    y: float
    direction: int
    travel_y: int
    age: float = 0.


class Game:
    def __init__(self,seed=None,quick=False,god=False):
        self.seed,self.quick,self.god=seed,quick,god
        self.reset()

    def reset(self):
        self.run_seed=new_seed() if self.seed is None else self.seed & ((1<<25)-1)
        self.rng=random.Random(self.run_seed)
        # The renderer uses elapsed time only and never consumes the route RNG.
        self.job=0
        self.start_boxes=3
        self.first_box=False
        self.job_ok=False
        self.route_input=''
        self.route_error=''
        self.part_pick=0
        self.arrival=0.
        self.practice=False
        self.lure_status=''
        self.chase_break=0.
        self.time_bank=0.
        self.boss_signal=False
        self.state='title'
        self.stage,self.selected,self.choice=1,3,0
        self.score=self.avoids=self.escapes=self.combo=self.best=self.hits=0
        self.total=self.scroll=self.elapsed=self.acc_points=0.
        self.player=Player()
        self.held=set()
        self.events=[]
        self.effects=[]
        self.debris=[]
        self.ghost_timer=0.
        self.objects=[]
        self.enemies=[]
        self.menu_index=0
        self.pause_index=0
        self.confirm_index=0
        self.quit_requested=False
        self.death_kind=None
        self.loss_direction=1
        self.death_time=0.
        self.title_time=0.
        self.success=False
        self.boss=False
        self.message=''
        self.message_time=0.
        self.travel=1.
        self.braking=False
        self.debug=getattr(self,'debug',False)

    @property
    def duration(self):
        return 25. if self.practice else 3. if self.quick else DURATION[self.stage-1]
    @property
    def remaining(self):
        return max(0,self.duration-self.elapsed)
    @property
    def speed(self):
        return SPEED[self.stage-1]
    @property
    def grade(self):
        return next((letter for v,letter in GRADES if self.score>=v),'D')
    @property
    def route_code(self):
        return encode(self.run_seed,self.job,self.start_boxes)

    @property
    def tunnel(self):
        return self.stage==2 and 2<=self.elapsed<self.duration-3

    def accept_code(self):
        try:
            seed,job,boxes=decode(self.route_input)
        except ValueError as error:
            self.route_error=str(error)
            return
        self.reset()
        self.begin_run(seed,job,boxes)

    def begin_run(self,seed,job,boxes):
        self.run_seed,self.job,self.start_boxes=seed,job,boxes
        self.rng.seed(seed)
        self.selected=self.player.boxes=boxes
        self.first_box=job==1
        self.start()

    def retry(self):
        seed,job,boxes=self.run_seed,self.job,self.start_boxes
        practice=self.practice
        self.reset()
        if practice:
            self.start_practice()
        else:
            self.begin_run(seed,job,boxes)

    def start_practice(self):
        self.practice=True
        self.run_seed=828
        self.rng.seed(self.run_seed)
        self.stage=2
        self.start_boxes=self.player.boxes=5
        self.start()

    def emit(self,name):
        self.events.append(name)
    def change(self,state):
        self.held.clear()
        self.state=state
    def start(self):
        self.change('play')
        self.elapsed=self.scroll=0.
        self.objects.clear()
        self.effects.clear()
        self.debris.clear()
        self.enemies.clear()
        self.spawn=9. if self.stage==2 and not self.quick else 1.
        self.next_enemy=10. if self.stage==2 and not self.quick else 3.5
        self.chase_break=0.
        self.lure_status=''
        self.boss_signal=False
        self.time_bank=0.
        self.next_item=self.duration/(ITEM_COUNT+1)
        self.last_pattern=''
        self.boss=False
        self.stage_hits=self.hits
        self.boss_hits=self.hits
        p=self.player
        p.x=LANES[1]
        p.lane=1
        p.vx=p.dodge_left=p.oil=p.boost=p.invulnerable=0.
        p.dodge=False
        self.braking=False
        self.travel=1.
    def service_available(self):
        p=self.player
        return (p.health<3,p.boxes<5,not p.shield,True)
    def command(self,key):
        p=self.player
        state=self.state
        if state=='dying':
            return
        if state in ('rules','confirm'):
            if state=='rules':
                if key in ('enter','esc'):self.change('pause')
            elif key in ('up','down','left','right'):
                self.confirm_index=1-self.confirm_index
                self.emit('select')
            elif key=='esc' or (key=='enter' and self.confirm_index==0):
                self.change('pause')
            elif key=='enter':
                if self.pause_index==2:self.reset()
                else:self.quit_requested=True
            return
        if state=='pause':
            if key in ('up','down'):
                self.pause_index=(self.pause_index+(1 if key=='down' else -1))%4
                self.emit('select')
            elif key=='esc' or (key=='enter' and self.pause_index==0):
                self.change(self.previous)
            elif key=='enter':
                self.confirm_index=0
                self.change('rules' if self.pause_index==1 else 'confirm')
            return
        if state=='arriving':
            if key=='enter':self.show_result()
            return
        if state=='code':
            if key=='esc':self.change('title')
            elif key=='enter':self.accept_code()
            return
        if state in ('title','result'):
            size=3 if state=='title' else 2
            if key in ('up','down','left','right'):
                self.menu_index=(self.menu_index+(1 if key in ('down','right') else -1))%size
                self.emit('select')
            elif key=='r' and state=='result':
                self.retry()
            elif key=='enter':
                if state=='title':
                    if self.menu_index==2:self.quit_requested=True
                    elif self.menu_index==1:
                        self.route_input=self.route_error=''
                        self.change('code')
                    else:self.change('jobs')
                elif self.menu_index:self.reset()
                else:self.retry()
                self.emit('select')
            return
        if state=='jobs':
            if key=='esc':self.change('title')
            elif key in ('up','down','left','right'):
                self.job=(self.job+(1 if key in ('down','right') else -1))%len(JOBS)
                self.emit('select')
            elif key=='enter':
                boxes=JOBS[self.job][2]
                if boxes:self.begin_run(self.run_seed,self.job,boxes)
                else:self.change('select')
                self.emit('select')
            return
        if state=='parts':
            if key in ('up','down','left','right'):
                self.part_pick=1-self.part_pick
                self.emit('select')
            elif key=='enter':
                p.part=self.part_pick
                p.cargo_net=p.part==1
                self.stage+=1
                self.start()
                self.emit('repair')
            elif key=='esc':self.change('serviced')
            return
        if key=='esc':
            self.previous=state
            self.pause_index=0
            self.change('pause')
            return
        if self.state=='play':
            if key=='down' and not p.brake_locked:
                p.brake_needs_press=False
            elif key in ('left','right'):
                emergency='shift' in self.held
                if p.move(-1 if key=='left' else 1,emergency) and emergency:
                    self.emit('dodge')
                    self.effects.append(['ghost',p.x,PLAYER_Y,.3])
            elif key=='shift' and ('left' in self.held or 'right' in self.held):
                direction=int('right' in self.held)-int('left' in self.held)
                if direction and p.move(direction,True):self.emit('dodge')
            elif key=='space' and not p.boost_cd:
                p.boost,p.boost_cd=BOOST_TIME,BOOST_CD
                self.emit('boost')
            return
        if key in ('up','down') and self.state in ('select','shop'):
            d=1 if key=='up' else -1
            if self.state=='select':
                self.selected=max(1,min(5,self.selected+d))
            else:
                self.choice=(self.choice-d)%4
            self.emit('select')
        if key=='enter':
            self.emit('select')
            if self.state=='select':
                self.begin_run(self.run_seed,self.job,self.selected)
            elif self.state=='clear': self.change('shop')
            elif self.state=='shop' and self.service_available()[self.choice]:
                p.shop=self.choice==3
                if self.choice==0:
                    p.health+=1
                    self.emit('repair_start')
                if self.choice==1: p.boxes=min(5,p.boxes+2)
                if self.choice==2: p.shield=True
                self.emit('repair')
                self.change('serviced')
            elif self.state=='serviced':
                if self.stage==1 and p.part<0:self.change('parts')
                else:
                    self.stage+=1
                    self.start()
    def safe(self,extra,ignore=None):
        objects=[*self.objects,*extra]
        for index, candidate in enumerate(extra):
            others=[*self.objects,*extra[:index]]
            if not all(candidate.has_clearance(other,self.speed,BOOST) for other in others):
                return False
        windows=[w for o in objects for w in o.windows(self.speed*self.travel)]
        windows.extend(w for e in self.enemies if e is not ignore for w in e.warnings())
        return reachable(self.player,windows)
    def spawn_pattern(self,name):
        for _ in range(3):
            candidates=pattern(name,self.rng,self.speed)
            if self.safe(candidates):
                self.objects.extend(candidates)
                self.last_pattern=name
                return True
        return False
    def spawn_enemy(self,kind):
        self.enemies.append(Enemy(kind,self.rng.randrange(3)))
        if kind!='boss':self.emit('enemy_spawn')
    def pickup(self,k):
        p=self.player
        if k=='cargo': p.boxes=min(5,p.boxes+1)
        if k=='repair': p.health=min(3,p.health+1)
        if k=='shield': p.shield=True
        if k=='lightweight': p.light=LIGHT_TIME
        self.emit('repair' if k=='repair' else 'pickup')
        self.message=dict(cargo='Box added',repair='Truck fixed',shield='Shield on',lightweight='Light load: 5s')[k]
        self.message_time=1.2
        self.effects.append(['pickup',p.x,PLAYER_Y,.4])
    def damage(self,k):
        p=self.player
        if self.state!='play' or self.god or p.invulnerable: return False
        if k=='oil':
            self.hits+=1
            self.score+=SCORES['hit']
            p.oil=OIL_TIME*(.45 if p.part==0 else 1.)
            self.combo=0
            self.emit('brake')
            return True
        p.invulnerable=INVULNERABLE
        if p.shield:
            p.shield=False
            self.emit('shield')
            return True
        boxes,hp=DAMAGE[k]
        p.health=max(0,p.health-hp)
        if boxes and p.cargo_net:
            p.cargo_net=False
            boxes=0
            self.message,self.message_time='Net saved your boxes!',1.5
            self.emit('net_snap')
        if boxes and self.first_box and boxes>=p.boxes:
            self.first_box=False
        p.boxes=max(0,p.boxes-boxes)
        self.score+=SCORES['hit']
        self.combo=0
        self.hits+=1
        if not p.health or not p.boxes:
            # 주행 결과는 지금 확정하고 다음 1.35초는 연출 시계만 진행한다.
            self.death_kind='wreck' if not p.health else 'cargo'
            thief=next((e for e in self.enemies if e.kind=='thief' and e.state=='ATTACK'),None)
            self.loss_direction=-1 if k=='thief' and thief and thief.x<p.x else 1
            self.death_time=0.
            self.effects.clear()
            self.change('dying')
            self.emit('crash' if self.death_kind=='wreck' else 'box_drop')
        else:
            self.effects.extend([['impact',p.x,PLAYER_Y,.3],['box',p.x,PLAYER_Y,.5]])
            self.emit('crash')
            if boxes:self.emit('box_drop')
        return True
    def scatter_obstacle(self, obstacle):
        """Enemy contact removes the hazard. Debris cannot hurt or grant points."""
        if obstacle.kind not in ('box','barrier','civilian_car'):
            return False
        width,height=HIT[obstacle.kind]
        for enemy in self.enemies:
            if enemy.state=='EXIT':
                continue
            car_width,car_height=(82,142) if enemy.kind=='boss' else (56,98)
            dx,dy=obstacle.x-enemy.x,obstacle.y-enemy.y
            if abs(dx)>=(width+car_width)/2 or abs(dy)>=(height+car_height)/2:
                continue
            direction=(-1 if obstacle.x<LANES[1] else 1 if obstacle.x>LANES[1]
                       else -1 if dx<0 else 1)
            self.debris.append(Debris(obstacle.kind,obstacle.x,obstacle.y,direction,1 if dy>=0 else -1))
            self.emit('enemy_box_hit' if obstacle.kind=='box' else 'enemy_metal_hit')
            if obstacle.lure and enemy.lure and enemy.state=='ATTACK' and enemy.lure_armed and not enemy.hit and abs(self.player.x-enemy.lock_x)>=75:
                self.lure_status='hit'
                self.chase_break=3.7
                self.next_enemy=max(self.next_enemy,self.chase_break)
                self.message,self.message_time='Chaser shaken off!',1.8
                enemy.phase('EXIT',.85)
                self.emit('chaser_fade')
            return True
        return False

    def evade_enemy(self):
        self.escapes+=1
        self.score+=SCORES['enemy']
    def finish(self,won):
        self.success=won
        self.job_ok=won and (self.job==1 and self.first_box or self.job==2 and self.player.boxes>=3)
        if won:
            self.score+=self.player.boxes*SCORES['box']
            if self.hits==self.boss_hits:self.score+=SCORES['boss']
            self.emit('victory')
            self.change('arriving')
            self.arrival=0.
        else:
            self.emit('game_over')
            self.show_result()

    def show_result(self):
        self.menu_index=0
        self.change('result')

    def update(self,dt):
        if not math.isfinite(dt) or dt<=0:return
        if self.state=='title':
            self.title_time+=dt
        elif self.state=='dying':
            self.death_time=min(DEATH_SECONDS,self.death_time+dt)
            if self.death_time>=DEATH_SECONDS:self.finish(False)
        elif self.state=='arriving':
            before=self.arrival
            self.arrival+=dt
            for i in range(self.player.boxes):
                handoff=2.50+i*.26
                if before<handoff<=self.arrival:self.emit('delivery_drop')
            if self.arrival>=ARRIVAL_TIME:self.show_result()
        if self.state=='play':
            self.time_bank+=dt
            ticks=int((self.time_bank+1e-10)/STEP)
            self.time_bank-=ticks*STEP
            for _ in range(ticks):
                if self.state!='play':break
                self.step(STEP)

    def start_lure(self):
        self.lure_status='approach'
        barrier=Object('barrier',1,515,.34,offset=self.player.x-400,lure=True)
        barrier.offset=max(236.,min(564.,barrier.x))-400
        chaser=Enemy('chaser',self.player.lane)
        chaser.x=barrier.x
        chaser.lure=True
        chaser.lure_x=barrier.x
        chaser.phase('SEARCH',LURE_LOCK)
        self.objects.append(barrier)
        self.enemies.append(chaser)
        self.message,self.message_time='Wait for LOCKED, then steer away.',2.5

    def step(self,dt):
        p=self.player
        self.total+=dt
        self.elapsed+=dt
        p.step(dt,int('right' in self.held)-int('left' in self.held))
        was_locked, was_braking = p.brake_locked, self.braking
        self.braking = p.update_brake('down' in self.held, dt)
        if p.brake_locked and not was_locked:
            self.emit('brake_hot')
        elif self.braking and not was_braking:
            self.emit('brake')
        accelerating='up' in self.held and not self.braking and not p.boost
        self.travel=BOOST if p.boost else BRAKE if self.braking else ACCEL if accelerating else 1.
        if accelerating:
            self.acc_points+=dt*SCORES['accel']
            self.score+=int(self.acc_points)
            self.acc_points%=1
        self.scroll=(self.scroll+dt*self.speed*self.travel)%4200
        self.message_time=max(0,self.message_time-dt)
        for fx in self.effects: fx[3]-=dt
        self.effects=[fx for fx in self.effects if fx[3]>0]
        for obstacle in self.debris:
            obstacle.age+=dt
        self.debris=[obstacle for obstacle in self.debris if obstacle.age<DEBRIS_TIME]
        if self.stage==2 and not self.quick and not self.lure_status and self.elapsed>=3.4:
            self.start_lure()
        self.chase_break=max(0.,self.chase_break-dt)
        boss_time=min(BOSS_TIME,self.duration/3)
        if self.stage==3 and self.remaining<=boss_time+1.2 and not self.boss_signal:
            self.boss_signal=True
            self.emit('boss_warning')
        if self.stage==3 and self.remaining<=boss_time and not self.boss:
            self.boss=True
            self.boss_hits=self.hits
            self.enemies.clear()
            self.spawn_enemy('boss')
        if p.dodge:
            self.ghost_timer-=dt
            if self.ghost_timer<=0:
                self.effects.append(['ghost',p.x,PLAYER_Y,.22])
                self.ghost_timer=.035
        else:self.ghost_timer=0.
        self.spawn-=dt
        if self.spawn<=0:
            complex_rate=DOUBLE[self.stage-1]
            name='single'
            if self.rng.random()<complex_rate: name='double'
            elif self.rng.random()<complex_rate+.12:
                name=self.rng.choice([s for s in PATTERNS[2:] if s!=self.last_pattern])
            if self.last_pattern!='edge' and self.rng.random()<.28:
                name='edge'
            if not self.spawn_pattern(name) and name!='single':
                self.spawn_pattern('single')
            self.spawn=INTERVAL[self.stage-1]*self.rng.uniform(.90,1.13)*(3 if self.boss else 1)
        self.next_enemy-=dt
        if self.next_enemy<=0 and not self.chase_break and not self.boss and len(self.enemies)<(2 if self.stage==3 else 1):
            kinds=['blocker'] if self.stage==1 else ['blocker','chaser','thief']*(3 if self.stage==2 else 1)+['thrower']
            if self.stage>1 and p.boxes>=4: kinds=kinds+['thief']
            self.spawn_enemy(self.rng.choice(kinds))
            self.next_enemy=ENEMY_INTERVAL[self.stage-1]
        if self.elapsed>=self.next_item and self.next_item<self.duration-.01:
            slots=[across_road('cargo',self.rng.uniform(ROAD_MIN+12,ROAD_MAX-12),650) for _ in range(5)]
            open_slots=[slot for slot in slots if all(slot.has_clearance(o,self.speed,BOOST) for o in self.objects)]
            if open_slots:
                item=self.rng.choice(open_slots)
                item.kind=self.rng.choice(ITEMS)
                self.objects.append(item)
                self.next_item+=self.duration/(ITEM_COUNT+1)
        for e in self.enemies[:]:
            if e.step(self,dt):
                self.enemies.remove(e)
                if not e.ever_hit and not e.hit: self.evade_enemy()
            if self.state!='play': return
        for o in self.objects[:]:
            o.y-=self.speed*self.travel*o.rate*dt
            if o.kind=='civilian_car':
                if o.target>=0:
                    o.blink-=dt
                    if o.blink<=0: o.lane,o.target,o.offset=o.target,-1,o.target_offset
                elif not o.switched and o.y<530:
                    o.switched=True
                    directions=[d for d in (-1,1) if ROAD_MIN+5<=o.x+d*90<=ROAD_MAX-5]
                    dest=o.x+self.rng.choice(directions)*self.rng.uniform(70,90)
                    o.target=min(range(len(LANES)),key=lambda i:abs(LANES[i]-dest))
                    o.target_offset=dest-LANES[o.target]
                    o.blink=.9
                    if not self.safe([]) or any(not o.has_clearance(other,self.speed,BOOST) for other in self.objects):
                        o.target=-1
            dx,dy=abs(o.x-p.x),abs(o.y-PLAYER_Y)
            w,h=HIT.get(o.kind,(40,40))
            w,h=(w+PLAYER_HITBOX[0])/2,(h+PLAYER_HITBOX[1])/2
            if dx<w and dy<h:
                self.objects.remove(o)
                if o.kind in ITEMS: self.pickup(o.kind)
                else: self.damage(o.kind)
                if self.state!='play': return
            elif self.scatter_obstacle(o):
                self.objects.remove(o)
            elif o.y < PLAYER_Y-h and o.kind not in ITEMS:
                if not getattr(o,'scored',False):
                    o.scored=True
                    self.avoids+=1
                    self.combo+=1
                    self.best=max(self.best,self.combo)
                    self.score+=SCORES['avoid']+SCORES['near']*o.near
                    if o.near:self.emit('near_miss')
                if o.y<-100: self.objects.remove(o)
            elif dy<h and dx<w+20: o.near=True
            elif o.y<-100: self.objects.remove(o)
        if self.remaining<1e-8:
            if self.hits==self.stage_hits: self.score+=SCORES['clean']
            if self.practice:self.show_result()
            elif self.stage==3: self.finish(True)
            else:
                self.change('clear')
                self.emit('stage_clear')

