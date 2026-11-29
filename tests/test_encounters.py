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

