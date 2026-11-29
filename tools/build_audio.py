"""Generate original engine, tire and impact sounds with no external samples."""
from array import array
import math as m
from pathlib import Path
import random
import wave

OUT = Path(__file__).resolve().parents[1] / 'resources' / 'audio'
RATE = 22050
TAU = m.tau


