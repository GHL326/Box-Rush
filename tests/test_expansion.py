import unittest

from config import ROAD_MAX, ROAD_MIN, STEP
from game import Game
from route import decode, encode
from patterns import Object, pattern


class ExpansionTest(unittest.TestCase):
    def test_lure_at_max_load_with_regular_steering(self):
        g=Game(41)
        g.start_practice()
        g.update(4.4)
        chaser=g.enemies[0]
        self.assertEqual(chaser.lock_x,400)
        self.assertEqual(chaser.target_positions(),[400])
        g.held.add('right')
        g.update(.58)
        g.held.clear()
        g.update(1.25)
        self.assertEqual(g.lure_status,'hit')
        self.assertEqual((g.player.health,g.player.boxes),(3,5))
        self.assertGreater(g.chase_break,2)
        self.assertIn('chaser_fade',g.events)

    def test_leave_early(self):
        g=Game(41)
        g.start_practice()
        g.update(3.5)
        g.held.add('left')
        g.update(.65)
        g.held.clear()
        g.update(2.2)
        self.assertEqual(g.lure_status,'passed')
        self.assertEqual((g.player.health,g.player.boxes),(3,5))

    def test_jobs_and_parts(self):
        g=Game(55)
        g.begin_run(55,1,1)
        g.pickup('cargo')
        g.player.cargo_net=True
        g.player.shield=True
        g.damage('barrier')
        self.assertTrue(g.player.cargo_net)
        self.assertFalse(g.player.shield)
        g.player.invulnerable=0
        g.damage('barrier')
        self.assertEqual((g.player.health,g.player.boxes,g.player.cargo_net),(2,2,False))
        g.player.invulnerable=0
        g.damage('box')
        self.assertTrue(g.first_box)
        self.assertEqual(g.player.boxes,1)
        g.pickup('repair')
        self.assertEqual(g.player.health,3)
        g.finish(True)
        self.assertTrue(g.job_ok)
        score=g.score
        g.update(.7)
        g.command('enter')
        self.assertEqual((g.state,g.score),('result',score))
        g.command('r')
        self.assertEqual((g.job,g.player.boxes,g.player.part),(1,1,-1))
        g.begin_run(55,2,5)
        g.player.boxes=2
        g.finish(True)
        self.assertTrue(g.success)
        self.assertFalse(g.job_ok)

    def test_arrival_drop_per_box_and_grip_tires(self):
        g=Game(3)
        g.start()
        g.player.part=0
        g.damage('oil')
        self.assertLess(g.player.oil,1)
        g.player.boxes=3
        g.finish(True)
        score=g.score
        g.update(2.52)
        self.assertEqual(g.events.count('delivery_drop'),1)
        g.update(.65)
        self.assertEqual(g.events.count('delivery_drop'),3)
        g.update(2)
        self.assertEqual((g.state,g.score,g.player.boxes),('result',score,3))

    def test_same_route_across_frame_rates(self):
        code=encode(12001,2,5)
        self.assertEqual(decode(code.lower()),(12001,2,5))
        with self.assertRaises(ValueError):decode('bad code')
        states=[]
        for frame_step in (1,2,4):
            g=Game()
            g.route_input=code
            g.accept_code()
            sequence=[('right',120),('',240),('left',120),('',840)]
            for key,ticks in sequence:
                g.held={key} if key else set()
                for _ in range(0,ticks,frame_step):g.update(STEP*frame_step)
            states.append((g.route_code,g.player.x,g.score,g.elapsed,g.objects,g.rng.getstate()))
        self.assertTrue(all(s==states[0] for s in states))

    def test_pattern_positions_cover_gaps_between_old_lanes(self):
        from random import Random
        rng=Random(234)
        centers=[o.x for _ in range(45) for o in pattern('single',rng,360)]
        self.assertTrue(any(292<x<344 for x in centers))
        self.assertTrue(any(456<x<508 for x in centers))
        self.assertTrue(all(ROAD_MIN<x<ROAD_MAX for x in centers))
        for _ in range(24):
            a,b=pattern('double',rng,360)
            self.assertGreaterEqual(abs(a.x-b.x),122)

    def test_edges_are_drivable_and_have_hazards(self):
        for limit,direction in ((ROAD_MIN,-1),(ROAD_MAX,1)):
            g=Game(12)
            g.start()
            g.spawn=g.next_enemy=999
            g.held={'right' if direction>0 else 'left'}
            g.update(2)
            self.assertEqual(g.player.x,limit)
            g.objects.append(Object('barrier',1,325,offset=direction*168))
            g.update(1)
            self.assertEqual(g.player.health,2)

