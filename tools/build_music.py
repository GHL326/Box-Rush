"""Render the original Box Rush soundtrack as four looping stereo WAV files."""

from pathlib import Path
import wave

import numpy as np


RATE = 22050
OUT = Path(__file__).resolve().parents[1] / 'resources' / 'audio'
CHORDS = (
    (40, (52, 55, 59, 66)),       # Em(add9)
    (36, (52, 55, 59, 64)),       # Cmaj7
    (43, (50, 55, 57, 59)),       # G(add9)
    (38, (50, 54, 57, 64)),       # D(add9)
)
MOTIFS = (
    ((.75, 71), (1.5, 67), (2.75, 66)),
    ((.75, 71), (1.5, 67), (2.75, 64)),
    ((.75, 69), (1.5, 67), (3., 62)),
    ((.5, 66), (1.75, 69), (3., 64)),
)


def seconds(duration):
    return np.arange(round(RATE * duration)) / RATE


def phase(note, t):
    return (2 * np.pi * 440 * 2 ** ((note - 69) / 12)) * t


def envelope(t, duration, attack, release):
    return np.clip(np.minimum(t / attack, (duration - t) / release), 0, 1)


def pad(note, duration):
    t = seconds(duration)
    p = phase(note, t)
    swells = envelope(t, duration, .34, .5)
    return swells * (.68 * np.sin(p) + .23 * np.sin(2.006*p) + .09 * np.sin(3.013*p))


def bass(note, duration):
    t = seconds(duration)
    p = phase(note - 12, t)
    env = envelope(t, duration, .016, .09) * np.exp(-1.7*t)
    return env * (.70*np.sin(p) + .21*np.sin(2*p) + .11*np.sin(3*p))


def keys(note, duration):
    t = seconds(duration)
    p = phase(note, t)
    env = envelope(t, duration, .012, .18) * np.exp(-3.2*t)
    return env * (.64*np.sin(p + .25*np.sin(2.01*p)) + .28*np.sin(1.002*p) + .08*np.sin(3*p))


def kit(rng):
    t = seconds(.35)
    kick = np.sin(2*np.pi*(45*t + 3.2*(1-np.exp(-29*t))))
    kick *= np.exp(-10*t) * envelope(t, .35, .004, .07)
    t = seconds(.21)
    noise = rng.standard_normal(t.size)
    snare = .32*noise + .28*np.sin(2*np.pi*163*t)*np.exp(-27*t)
    snare *= np.exp(-15*t) * envelope(t, .21, .004, .035)
    t = seconds(.10)
    noise = rng.standard_normal(t.size)
    hat = .25 * np.diff(noise, prepend=noise[0])
    hat *= np.exp(-29*t) * envelope(t, .10, .004, .019)
    return kick, snare, hat


def render(bpm, arrangement):
    beat = 60 / bpm
    bars = 16
    loop = np.zeros((round(bars * 4 * beat * RATE), 2))
    kick, snare, hat = kit(np.random.default_rng(100 + bpm))

    def add(time, signal, gain, pan=0.):
        start = round(time * beat * RATE) % len(loop)
        stereo = signal[:, None] * gain * np.sqrt([1-pan, 1+pan])
        first = min(len(loop) - start, len(stereo))
        loop[start:start+first] += stereo[:first]
        loop[:len(stereo)-first] += stereo[first:]

    for bar in range(bars):
        chord = (bar // 2) % len(CHORDS)
        root, voices = CHORDS[chord]
        start = bar * 4
        if bar % 2 == 0:
            for voice, pan in zip(voices, (-.53, .44, -.27, .32)):
                add(start - .23, pad(voice, 8.6 * beat), .088, pan)
        pulse = {
            'menu': (0, 2.5),
            'road': (0, 1.5, 2, 3.5),
            'tunnel': (0, 1, 2.5, 3),
            'boss': (0, .75, 1.5, 2, 2.75, 3.5),
        }[arrangement]
        for index, position in enumerate(pulse):
            note = root + (7 if index == len(pulse)-1 and bar % 2 else 0)
            add(start + position, bass(note, (.48 if arrangement == 'boss' else .71) * beat), .37)
        if arrangement != 'menu' or 3 <= bar < 12:
            for position in (0, 2.5) if arrangement == 'tunnel' else (0, 2):
                add(start + position, kick, .21 if arrangement == 'menu' else .4)
            for position in (1, 3):
                add(start + position, snare, .11 if arrangement == 'menu' else .24, .11)
            for step in range(1, 8, 2 if arrangement == 'menu' else 1):
                add(start + step/2 + (.045 if step % 2 else 0), hat,
                    .12 if step % 2 else .07, -.31 if step % 2 else .34)
        if arrangement == 'boss' and bar % 4 == 3:
            add(start+3.5, kick, .27)
            add(start+3.75, snare, .16, -.2)
        if bar % 2 == 0 or arrangement in ('road', 'boss') and bar % 4 == 3:
            for position, note in MOTIFS[chord]:
                lead = keys(note - (12 if arrangement == 'tunnel' else 0), 1.6 * beat)
                add(start + position, lead, .19, -.22)
                add(start + position + .75, lead, .068, .59)
    # A soft limiter keeps strong drum hits from overpowering the car audio.
    loop = np.tanh(1.15 * loop)
    loop *= .86 / np.max(np.abs(loop))
    return (loop * 32767).astype('<i2')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, bpm, arrangement in (
        ('menu', 96, 'menu'), ('road', 118, 'road'),
        ('danger', 124, 'tunnel'), ('boss_music', 132, 'boss'),
    ):
        with wave.open(str(OUT / f'{name}.wav'), 'wb') as audio:
            audio.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
            audio.writeframes(render(bpm, arrangement).tobytes())


if __name__ == '__main__':
    main()
