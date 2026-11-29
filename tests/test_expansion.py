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
