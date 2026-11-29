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
    def test_lane_clearance_includes_incoming_and_moving_objects(self):
        g=self.game()
        g.objects=[Object('civilian_car',1,475,.73)]
        self.assertFalse(g.safe([Object('box',1,520)]))
        self.assertFalse(g.safe([Object('box',1,680)]))
        self.assertTrue(g.safe([Object('box',2,680)]))
        e=Enemy('chaser',1)
        g.objects=[Object('barrier',1,500)]
        self.assertFalse(e.lane_is_clear(g,0))

    def test_heat_locks_brakes_and_requires_a_fresh_press_after_cooling(self):
        g=self.game()
        g.held={'down'}
        g.update(1.9)
        self.assertTrue(g.braking)
        g.update(.1)
        self.assertEqual((g.player.brake_heat,g.player.brake_locked,g.travel),(1,True,1))
        g.held.clear()
        g.update(.5)
        g.held.add('down')
        g.command('down')
        g.update(2.9)
        self.assertTrue(g.player.brake_locked)
        self.assertFalse(g.braking)
        g.update(.3)
        self.assertLess(g.player.brake_heat,BRAKE_UNLOCK_HEAT)
        self.assertFalse(g.player.brake_locked)
        self.assertEqual(g.travel,1)
        self.assertEqual(g.events.count('brake_hot'),1)
        g.held.clear()
        g.held.add('down')
        g.command('down')
        g.update(STEP)
        self.assertEqual(g.travel,BRAKE)

    def test_brake_pulses_and_boost_priority(self):
        g=self.game()
        for _ in range(3):
            g.held.add('down')
            g.update(.4)
            g.held.clear()
            g.update(.6)
        self.assertAlmostEqual(g.player.brake_heat,.3)
        g.command('space')
        g.held.add('down')
        g.update(.3)
        self.assertFalse(g.braking)
        self.assertLess(g.player.brake_heat,.3)

    def test_drive_gauges_follow_timers_pause_and_retry(self):
        g=self.game()
        g.god=True
        pl=g.player
        g.held.add('down')
        g.update(2.)
        g.held.add('right')
        g.command('shift')
        g.command('space')
        self.assertEqual((pl.dodge_fill,pl.boost_fill),(0,1))
        g.update(.75)
        self.assertAlmostEqual(pl.boost_fill,.5)
        def gauges():
            return pl.brake_heat,pl.brake_locked,pl.boost,pl.boost_fill,pl.dodge_fill
        snapshot=gauges()
        g.command('esc')
        g.update(12.)
        self.assertEqual(gauges(),snapshot)
        g.command('esc')
        g.update(.76)
        self.assertLess(pl.boost_fill,.01)
        g.update(3.25)
        self.assertAlmostEqual(pl.boost_fill,.5,delta=.01)
        g.update(5.26)
        self.assertEqual((pl.dodge_fill,pl.boost_fill),(1,1))
        g.retry()
        self.assertEqual((g.player.brake_heat,g.player.brake_needs_press),(0,False))
    def test_shop_and_score_independence(self):
        for choice in range(4):
            g=self.game()
            p=g.player
            p.health,p.boxes=1,2
            g.state='shop'
            g.choice=choice
            g.command('enter')
            g.command('enter')
            self.assertEqual(g.state,'parts')
            g.command('enter')
            self.assertEqual((g.state,g.stage),('play',2))
            self.assertEqual((p.health,p.boxes,p.shield,p.shop),(1+int(choice==0),2+2*int(choice==1),choice==2,choice==3))
        g.stage=3
        g.start()
        g.elapsed=g.duration-.01
        g.score=-5000
        g.update(.02)
        self.assertTrue(g.success)

