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

