"""Enemy state machine. Charge targets are fixed road coordinates."""
from config import *
from patterns import Object

class Enemy:
    def __init__(self,kind,lane):
        self.kind,self.lane = kind,lane
        self.state,self.timer = 'SPAWN',.55
        self.x,self.y = LANES[lane], (20 if kind in ('thief','chaser') else 680)
        self.targets = []
        self.lock_x = None
        self.lure = self.lure_armed = False
        self.attack = 'charge'
        self.round = 0
        self.hit = False
        self.ever_hit = False
        self.steal = 0.
        self.start_x = self.x

    def phase(self,name,seconds):
        self.state,self.timer = name,seconds
        self.start_x = self.x

    def target_positions(self):
        if self.lock_x is not None and self.attack in ('chaser','charge','pursuit','blocker'):
            return [self.lock_x]
        return [LANES[lane] for lane in self.targets]

    def warnings(self):
        if self.state not in ('WARNING','ATTACK'):
            return []
        t = max(0,self.timer) if self.state=='WARNING' else 0
        radius=66 if self.kind=='boss' else 51
        interval=1.7 if self.attack=='volley' else 0
        return [(max(0,t-.20)+i*interval,t+1.0+i*interval,x-radius,x+radius)
                for i,x in enumerate(self.target_positions())]

    def lane_is_clear(self,g,target):
        target_x=self.lock_x if self.lock_x is not None else LANES[target]
        end_y=self.y + (115 if self.kind=='chaser' else -115)
        low,high=sorted((self.y,end_y))
        for obj in g.objects:
            left,right=obj.x_span
            if min(self.x,target_x)>right+75 or max(self.x,target_x)<left-75:
                continue
            predicted=obj.y-g.speed*g.travel*obj.rate*WARNING
            if low-95 < predicted < high+95:
                return False
        return True

    def step(self,g,dt):
        self.ever_hit |= self.hit
        p = g.player
        self.timer -= dt
        rear = self.kind in ('thief','chaser')
        idle_y = 76 if self.lure else 91 if rear else 435
        if self.state=='EXIT':
            self.y += (-1 if rear else 1)*500*dt
            return self.timer<=0
        if self.kind in ('chaser','thief') and (p.boost or (self.kind=='thief' and g.braking)):
            self.phase('EXIT',.85)
            return False
        if self.state in ('SPAWN','SEARCH','COOLDOWN'):
            self.y += (idle_y-self.y)*min(1,dt*5)
            if self.kind=='boss' and self.round%4==3:
                self.x += (p.x-self.x)*min(1,dt*3)
            if self.timer>0:
                return False
            if self.state=='SPAWN':
                self.phase('SEARCH',.5)
            elif self.state=='COOLDOWN':
                self.phase('SEARCH' if self.kind=='boss' or self.round<2 else 'EXIT',.55)
            else:
                self.lock_x=None
                self.attack = BOSS_PATTERNS[self.round%4] if self.kind=='boss' else self.kind
                target = p.lane
                if self.kind=='blocker':
                    target = max(0,min(2,self.lane+(1 if target>self.lane else -1 if target<self.lane else (1 if target==0 else -1))))
                self.targets = [target]
                if self.attack in ('chaser','charge','pursuit'):
                    self.lock_x=p.x
                if self.kind=='blocker':
                    # Sidestep the actual track of the truck rather than its lane index.
                    direction=1 if p.x>=self.x else -1
                    candidate=self.x+direction*105
                    self.lock_x=candidate if ROAD_MIN<=candidate<=ROAD_MAX else self.x-direction*105
                if self.lure:
                    self.lure_armed=abs(p.x-self.lure_x)<38
                    if not self.lure_armed:
                        g.lure_status='passed'
                        self.targets=[]
                        self.phase('EXIT',.85)
                        return False
                    g.lure_status='locked'
                    g.message,g.message_time='Steer around the barrier!',1.2
                if self.attack=='double':
                    self.targets += [(target+1)%3]
                if self.attack=='volley':
                    self.targets=[(target+i)%3 for i in range(3)]
                if self.kind=='thief':
                    self.lane = 1 if target!=1 else g.rng.choice((0,2))
                    self.x = LANES[self.lane]
                    self.targets = [l for l in range(3) if abs(l-self.lane)==1]
                self.warning_length=LURE_WARNING if self.lure else WARNING
                self.phase('WARNING',self.warning_length)
                if not g.safe([]) or (not self.lure and not self.lane_is_clear(g,self.targets[0])):
                    self.targets=[]
                    if self.lure:
                        self.phase('EXIT',.85)
                        g.lure_status='passed'
                    else:self.phase('SEARCH',.45)
                else:
                    g.emit({'chaser':'chaser_rev','blocker':'turn_click','thief':'cargo_latch'}.get(self.kind,'warning'))
        elif self.state=='WARNING':
            if self.kind=='chaser' or self.attack in ('charge','pursuit'):
                self.x += (self.target_positions()[0]-self.x)*min(1,dt*7)
            if self.timer<=0:
                self.hit=False
                self.steal=0.
                self.phase('ATTACK',1.25)
                if self.attack in ('thrower','double','volley'):
                    # 투척 예고를 놓쳐도 무거운 차량이 안전 차선까지 갈 시간을 둔다.
                    launch_y=max(self.y-40,PLAYER_Y+105+g.speed*(2.05 if self.attack=='double' else 1.05))
                    objs=[Object('box' if self.attack!='double' else 'barrier',l,launch_y) for l in (self.targets[:1] if self.attack=='volley' else self.targets)]
                    if self.attack=='volley':
                        objs += [Object('box',(self.targets[0]+i)%3,launch_y+g.speed*i*1.7) for i in (1,2)]
                    if g.safe(objs,ignore=self):
                        g.objects.extend(objs)
        elif self.state=='ATTACK':
            if self.kind=='thief':
                if 75<abs(p.x-self.x)<179:
                    self.steal+=dt
                else:
                    self.steal=0
                if self.steal>=.65 and not self.hit:
                    self.hit=g.damage('thief')
            elif self.attack not in ('thrower','double','volley'):
                self.x=self.start_x+(self.target_positions()[0]-self.start_x)*min(1,(1.25-self.timer)/.35)
                self.y += (350 if rear else -340)*dt*g.travel
                if abs(p.x-self.x)<(66 if self.kind=='boss' else 53) and abs(self.y-PLAYER_Y)<83 and not self.hit:
                    self.hit=g.damage(self.kind)
            if self.timer<=0:
                self.round+=1
                self.lane=self.targets[0]
                self.targets=[]
                self.phase('EXIT' if self.lure else 'COOLDOWN',RECOVER)
        return False


