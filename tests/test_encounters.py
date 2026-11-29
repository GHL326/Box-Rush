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
    def test_thief_and_boost(self):
        for boost in (False,True):
            g=self.game('thief')
            e=g.enemies[0]
            for _ in range(600):
                if e.state=='WARNING' and boost:g.command('space')
                if e.step(g,.01) or e.round:break
            self.assertEqual((g.player.boxes,g.player.health),(3 if boost else 2,3))
    def test_thrower_and_boss(self):
        for attack in ('thrower',*BOSS_PATTERNS):
            g=self.game('thrower' if attack=='thrower' else 'boss')
            e=g.enemies[0]
            e.round=0 if attack=='thrower' else BOSS_PATTERNS.index(attack)
            for _ in range(500):
                e.step(g,.01)
                if e.state=='ATTACK':break
            self.assertEqual(e.attack,attack)
            if attack in ('thrower','double','volley'):
                self.assertEqual([o.lane for o in g.objects],e.targets)
