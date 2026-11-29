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


def engine(hz, load):
    # Integer harmonics and a wrapped noise bed keep the loop seam quiet.
    length = 2 * RATE
    rng = random.Random(11)
    noise = [rng.uniform(-1, 1) for _ in range(length)]
    for i in range(length):
        t = i / RATE
        phase = TAU * hz * t + .13 * m.sin(TAU * 3 * t)
        exhaust = sum(m.sin(phase * h + p) * amp for h, p, amp in
                      [(1, 0, .34), (2, -.7, .22), (3, .4, .11), (5, 1.2, .07), (7, .8, .035)])
        air = sum(noise[i-j] for j in range(12)) / 12
        rumble = .13 * m.sin(phase / 2)
        yield load * (exhaust + rumble) * (.94 + .06 * m.sin(TAU * 8 * t)) + .24 * air


