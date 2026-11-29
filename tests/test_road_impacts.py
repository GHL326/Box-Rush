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

