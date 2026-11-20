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

