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

    def test_pause_rules_freeze_and_return(self):
        g=self.driving()
        g.command('space')
        g.held.add('up')
        g.command('esc')
        g.command('down')
        g.command('enter')
        self.assertEqual(g.state,'rules')
        def snapshot():
            return deepcopy((g.total,g.elapsed,g.scroll,g.player,g.objects,vars(g.enemies[0]),g.effects,g.score))
        before=snapshot()
        g.update(8)
        g.command('esc')
        self.assertEqual((g.state,g.pause_index),('pause',1))
        g.update(3)
        self.assertEqual(snapshot(),before)
        g.command('enter')
        g.command('enter')
        self.assertEqual((g.state,g.pause_index),('pause',1))
        g.command('esc')
        self.assertEqual(g.state,'play')
        self.assertFalse(g.held)
        g.update(.2)
        self.assertGreater(g.total,before[0])

