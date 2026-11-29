"""Generate original engine, tire and impact sounds with no external samples."""
from array import array
import math as m
from pathlib import Path
import random
import wave

OUT = Path(__file__).resolve().parents[1] / 'resources' / 'audio'
RATE = 22050
TAU = m.tau


def save(name, samples):
    with wave.open(str(OUT / (name + '.wav')), 'wb') as audio:
        audio.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        audio.writeframes(array('h', (round(30000 * min(1, max(-1, s))) for s in samples)).tobytes())


