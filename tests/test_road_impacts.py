import unittest

from enemy import Enemy
from game import DEBRIS_TIME, Game
from patterns import Object


class RoadImpacts(unittest.TestCase):
    def driving(self):
        game=Game(seed=8)
        game.start()
        game.spawn=game.next_enemy=100
        return game

    def test_enemy_knocks_solids_away_once(self):
        for kind,event in [('box','enemy_box_hit'),('barrier','enemy_metal_hit'),
                           ('civilian_car','enemy_metal_hit')]:
            with self.subTest(kind=kind):
                game=self.driving()
                enemy=Enemy('blocker',0)
                enemy.y=435
                game.enemies=[enemy]
                game.objects=[Object(kind,0,435)]
                game.update(.04)
                self.assertEqual(game.objects,[])
                self.assertEqual(game.debris[0].kind,kind)
                self.assertEqual(game.events,[event])
                game.update(DEBRIS_TIME+.05)
                self.assertEqual(game.debris,[])
                self.assertEqual((game.events,game.score,game.player.health),([event],0,3))

    def test_oil_items_and_adjacent_lane_stay(self):
        game=self.driving()
        enemy=Enemy('boss',0)
        enemy.y=435
        game.enemies=[enemy]
        game.objects=[Object('oil',0,435),Object('cargo',0,435),Object('barrier',1,435)]
        game.update(.04)
        self.assertEqual(len(game.objects),3)
        self.assertEqual(game.debris,[])

