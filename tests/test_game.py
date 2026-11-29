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

