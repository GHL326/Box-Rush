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


