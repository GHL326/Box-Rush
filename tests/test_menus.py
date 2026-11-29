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

    def test_confirmation(self):
        for index in (2,3):
            g=self.driving()
            g.command('esc')
            for _ in range(index):g.command('down')
            for cancel in ('esc','enter'):
                g.command('enter')
                self.assertEqual((g.state,g.confirm_index),('confirm',0))
                g.command(cancel)
                self.assertEqual((g.state,g.pause_index),('pause',index))
                self.assertFalse(g.quit_requested)
            g.command('enter')
            g.command('down')
            g.command('enter')
            if index==2:self.assertEqual((g.state,g.score),('title',0))
            else:self.assertTrue(g.quit_requested)

    def test_breakdown_and_last_box(self):
        for kind,hp,boxes,cause,sound in (
            ('barrier',1,4,'wreck','crash'),('barrier',1,1,'wreck','crash'),
            ('box',3,1,'cargo','box_drop'),('thief',2,1,'cargo','box_drop')):
            with self.subTest(kind=kind,hp=hp,boxes=boxes):
                g=self.driving()
                g.player.health,g.player.boxes=hp,boxes
                g.events.clear()
                g.damage(kind)
                self.assertEqual((g.state,g.death_kind,g.events),('dying',cause,[sound]))
                settled=(g.score,g.total,g.hits,g.elapsed,g.enemies[0].timer)
                for key in ('esc','left','r','enter'):g.command(key)
                self.assertFalse(g.damage('barrier'))
                g.update(DEATH_SECONDS-.05)
                self.assertEqual(g.state,'dying')
                g.update(.1)
                self.assertEqual((g.score,g.total,g.hits,g.elapsed,g.enemies[0].timer),settled)
                self.assertEqual((g.state,g.menu_index,g.events),('result',0,[sound,'game_over']))
                g.update(10)
                self.assertEqual(g.events.count('game_over'),1)

    def test_replay_and_home(self):
        for home in (True,False):
            g=self.driving()
            g.player.boxes=1
            g.damage('box')
            g.update(2)
            if home:g.command('down')
            g.command('enter')
            self.assertEqual((g.state,g.elapsed,g.hits),('title' if home else 'play',0,0))
        g=Game()
        g.command('up')
        g.command('enter')
        self.assertTrue(g.quit_requested)

