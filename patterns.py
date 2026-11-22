"""도달 시간 구간을 합쳐 최대 적재 상태의 연속 회피 경로를 검사한다."""
from dataclasses import dataclass
from config import *


@dataclass
class Object:
    kind: str
    lane: int
    y: float
    rate: float = 1.
    near: bool = False
    target: int = -1
    blink: float = 0.
    switched: bool = False
    offset: float = 0.
    lure: bool = False
    target_offset: float = 0.

    @property
    def x(self):
        if self.target >= 0 and self.blink < .35:
            t = max(0, 1-self.blink/.35)
            return (LANES[self.lane]+self.offset)*(1-t)+(LANES[self.target]+self.target_offset)*t
        return LANES[self.lane]+self.offset

    @property
    def lanes(self):
        return {self.lane} if self.target < 0 else {self.lane,self.target}

    def has_clearance(self, other, speed, travel=1., horizon=1.8):
        if self is other:
            return True
        left,right=self.x_span
        other_left,other_right=other.x_span
        width=(SIZE.get(self.kind,(48,48))[0]+SIZE.get(other.kind,(48,48))[0])/2+8
        if left-other_right>=width or other_left-right>=width:
            return True
        gap = (SIZE.get(self.kind,(48,48))[1] + SIZE.get(other.kind,(48,48))[1])/2 + 16
        dy=self.y-other.y
        end=dy+(other.rate-self.rate)*speed*travel*horizon
        return min(abs(dy),abs(end))>=gap and dy*end>0

    @property
    def x_span(self):
        target_x=LANES[self.target]+self.target_offset if self.target>=0 else self.x
        return min(self.x,target_x),max(self.x,target_x)

    def windows(self, speed):
        if self.kind in ITEMS:
            return []
        half = (PLAYER_HITBOX[1]+HIT[self.kind][1])/2
        v = speed*self.rate
        a, b = (self.y-PLAYER_Y-half)/v, (self.y-PLAYER_Y+half)/v
        margin=(PLAYER_HITBOX[0]+HIT[self.kind][0])/2+4
        left,right=self.x_span
        return [(max(0,a),b,left-margin,right+margin)] if b>=0 else []


def reachable(player, windows):
    """Track connected safe intervals, with conservative heavy-truck motion."""
    if not windows:
        return True
    dt=.10
    speed=STEER_SPEED[max(1,player.boxes)]*(.62 if player.oil else 1)*.82
    reach=[(player.x,player.x)]
    t=0.
    horizon=max(end for _,end,_,_ in windows)
    while t<=horizon+dt:
        blocked=sorted((lo,hi) for start,end,lo,hi in windows if start<=t+dt and end>=t)
        free=[]
        pos=ROAD_MIN
        for lo,hi in blocked:
            if hi<pos:continue
            if lo>pos:free.append((pos,min(lo,ROAD_MAX)))
            pos=max(pos,hi)
            if pos>=ROAD_MAX:break
        if pos<ROAD_MAX:free.append((pos,ROAD_MAX))
        updated=[]
        # Allow a short brake/reaction interval based on current sideways motion.
        reach_step=speed*dt if t>=.10+abs(player.vx)/1800 else 0.
        for lo,hi in free:
            for a,b in reach:
                if b<lo or a>hi:continue
                lower,upper=max(lo,a-reach_step),min(hi,b+reach_step)
                if lower<=upper:
                    if updated and lower<=updated[-1][1]:
                        updated[-1]=(min(lower,updated[-1][0]),max(upper,updated[-1][1]))
                    else:updated.append((lower,upper))
        if not updated:
            return False
        reach=updated
        t+=dt
    return True


def across_road(kind, x, y, rate=1.):
    # Lane indices remain bookkeeping for older scripted encounters only.
    lane=min(range(len(LANES)),key=lambda i:abs(LANES[i]-x))
    return Object(kind,lane,y,rate,offset=x-LANES[lane])


def pattern(name, rng, speed):
    """Compose each formation across the whole road, with varied row spacing."""
    lo, hi = ROAD_MIN+10, ROAD_MAX-10
    gap = speed*rng.uniform(1.45,1.90)
    y = HEIGHT+rng.uniform(50,85)
    kind = lambda: rng.choice(('barrier','box','oil'))
    def x():return rng.uniform(lo,hi)
    def pair():
        first=rng.uniform(lo,hi-122)
        second=rng.uniform(first+122,hi)
        return (first,second) if rng.random()<.5 else (hi+lo-first,hi+lo-second)
    if name=='edge':
        x0=rng.uniform(lo,lo+28)
        rows=[('barrier',x0 if rng.random()<.5 else hi+lo-x0,0)]
    elif name=='single':
        rows=[(kind(),x(),0)]
    elif name in ('double','mixed','traffic'):
        first,second=pair()
        kinds=(kind(),kind()) if name=='double' else ('oil','barrier') if name=='mixed' else ('civilian_car','box')
        rows=[(kinds[0],first,0),(kinds[1],second,rng.uniform(.02,.13))]
    elif name=='zigzag':
        first,last=pair()
        rows=[(kind(),px,i) for i,px in enumerate((first,rng.uniform(337,463),last))]
    elif name=='cross':
        first,second=pair()
        rows=[('box',first,0),('barrier',second,0),
              ('box',hi+lo-first,1.85),('barrier',hi+lo-second,1.97)]
    else:
        center=x()
        rows=[(kind(),min(hi,max(lo,center+rng.uniform(-42,42))),i) for i in range(3)]
    return [across_road(k,px,y+i*gap,rng.uniform(.71,.81) if k=='civilian_car' else 1.)
            for k,px,i in rows]
