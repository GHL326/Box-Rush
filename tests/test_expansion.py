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

