import unittest
from config import *
from game import Game,Player
from patterns import Object,reachable
from enemy import Enemy

class PlayTests(unittest.TestCase):
    def start(self,stage=1,seed=1):
        g=Game(seed)
        g.stage=stage
        g.start()
        return g

    def test_route(self):
        for seed in range(12):
            g=Game(seed,god=True)
            for _ in range(3):g.command('enter')
            for stage in (1,2,3):
                g.update(g.duration)
                if stage<3:
                    self.assertEqual(g.state,'clear')
                    g.command('enter')
                    g.choice=3
                    g.command('enter')
                    g.command('enter')
                    if stage==1:g.command('enter')
            self.assertTrue(g.success)
            g.command('enter')
            self.assertTrue(g.boss)
            self.assertAlmostEqual(g.total,150,places=5)
            g.command('r')
            self.assertEqual((g.state,g.score,g.hits,g.player.health),('play',0,0,3))

    def test_loads(self):
        distances=[]
        for boxes in range(1,6):
            p=Player(boxes=boxes)
            for _ in range(36):p.step(STEP,1)
            distances.append(p.x-400)
            self.assertNotIn(p.x,LANES)
            self.assertTrue(p.move(-1,True))
            self.assertFalse(p.move(1,True))
            for _ in range(210):p.step(STEP,-1)
            self.assertEqual(p.x,ROAD_MIN)
        self.assertEqual(distances,sorted(set(distances),reverse=True))

    def test_consumables(self):
        g=self.start()
        g.pickup('shield')
        g.damage('barrier')
        self.assertEqual((g.player.health,g.player.boxes,g.player.shield),(3,3,False))
        g.player.invulnerable=0
        g.damage('barrier')
        g.pickup('repair')
        g.pickup('cargo')
        self.assertEqual((g.player.health,g.player.boxes),(3,3))
        g.pickup('lightweight')
        self.assertAlmostEqual(g.player.factor,.5)
        g.player.invulnerable=0
        g.damage('oil')
        self.assertAlmostEqual(g.player.factor,.75)
        g.player.step(5)
        self.assertEqual(g.player.factor,1.)

    def test_loss(self):
        for kind in ('box','barrier'):
            g=self.start()
            if kind=='box':g.player.boxes=1
            else:g.player.health=1
            g.score=10000
            g.damage(kind)
            self.assertEqual(g.state,'dying')
            g.update(DEATH_SECONDS)
            self.assertEqual((g.state,g.success),('result',False))

    def test_inputs_pause(self):
        g=self.start()
        g.held={'down','up'}
        g.update(.1)
        self.assertEqual(g.travel,BRAKE)
        g.command('space')
        g.update(.2)
        self.assertEqual(g.travel,BOOST)
        g.command('space')
        self.assertLess(g.player.boost_cd,BOOST_CD)
        g.command('esc')
        t=g.total
        g.update(10)
        self.assertEqual(t,g.total)
        g.command('esc')
        self.assertFalse(g.held)
        g.update(2)
        self.assertEqual(g.travel,1)

    def test_safe(self):
        p=Player(boxes=5)
        self.assertFalse(reachable(p,[(.01,1,342,458)]))
        self.assertFalse(reachable(p,[(2,3,ROAD_MIN-1,ROAD_MAX+1)]))
        self.assertFalse(reachable(p,[(1,2,320,ROAD_MAX+1),(2.1,3.1,ROAD_MIN-1,480)]))
        for seed in range(40):
            g=self.start(3,seed)
            g.player.boxes=5
            for name in PATTERNS:
                if g.spawn_pattern(name):self.assertTrue(g.safe([]))

    def test_near(self):
        g=self.start()
        g.objects=[Object('box',0,PLAYER_Y)]
        g.player.x=LANES[0]+52
        g.update(1)
        self.assertEqual((g.score,g.combo),(30,1))
        g.update(.1)
        self.assertEqual(g.score,30)

    def test_fsm(self):
        for kind in (*ENEMIES,'boss'):
            g=self.start(3)
            g.god=True
            e=Enemy(kind,0)
            g.enemies=[e]
            seen=set()
            for i in range(1200):
                seen.add(e.state)
                e.step(g,1/120)
                if e.state=='WARNING':
                    self.assertTrue(e.targets)
                if e.round:break
            self.assertTrue({'SPAWN','SEARCH','WARNING','ATTACK'}<=seen)

    def test_frame_rates(self):
        values=[]
        for fps in (30,60,120):
            g=self.start(2)
            for _ in range(3*fps):g.update(1/fps)
            values.append((round(g.scroll),g.score,len(g.objects)))
        self.assertEqual(len(set(values)),1)

