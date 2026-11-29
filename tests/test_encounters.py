import unittest
from game import Game
from patterns import Object
from enemy import Enemy
from config import *

class Encounters(unittest.TestCase):
    def game(self,kind=None):
        g=Game(15)
        g.start()
        if kind:g.spawn_enemy(kind)
        return g

    def test_attack_uses_warned_lane(self):
        for kind in ('chaser','blocker','boss'):
            g=self.game(kind)
            e=g.enemies[0]
            while e.state!='WARNING':e.step(g,.01)
            target=e.targets[0]
            locked=e.lock_x
            g.player.lane=(target+1)%3
            g.player.x=LANES[g.player.lane]
            for _ in range(300):
                e.step(g,.01)
                if e.state=='ATTACK':
                    self.assertEqual(e.targets,[target])
                    self.assertEqual(e.lock_x,locked)
                if e.round:break
            self.assertEqual(g.hits,0)
