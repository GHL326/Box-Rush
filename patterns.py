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

