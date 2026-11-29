import unittest
from copy import deepcopy
from config import DEATH_SECONDS
from game import Game


class MenuTests(unittest.TestCase):
    def driving(self):
        g=Game(seed=32)
        g.command('enter')
        self.assertEqual(g.state,'jobs')
        g.command('enter')
        self.assertEqual(g.state,'select')
        g.command('enter')
        self.assertEqual(g.state,'play')
        g.spawn_enemy('thief')
        g.update(.2)
        return g

