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


def foley(length, kind, seed):
    rng = random.Random(seed)
    slow = fast = 0.
    for i in range(round(length * RATE)):
        t = i / RATE
        raw = rng.uniform(-1, 1)
        slow += .045 * (raw - slow)
        fast += .38 * (raw - fast)
        start = min(1., t / .009)
        if kind in ('metal', 'wood'):
            ring = (.22*m.sin(TAU*83*t) + .13*m.sin(TAU*137*t))*m.exp(-18*t)
            rattle = (.6*fast+.31*slow)*m.exp(-6*t)*(0.5 + .5*abs(m.cos(TAU*17*t)))
            sample = ring + rattle if kind == 'metal' else .55*slow*m.exp(-12*t)+.23*fast*m.exp(-24*t)
        elif kind in ('tires', 'air'):
            env = m.sin(m.pi*t/length)**1.6
            grit = .21*(fast-slow) + .14*slow
            scrape = .075*m.sin(TAU*(220*t+160*t*t)) if kind=='tires' else 0
            sample = env*(grit+scrape)
        elif kind == 'horn':
            sample = (.23*m.sin(TAU*196*t)+.12*m.sin(TAU*247*t)+.065*m.sin(TAU*392*t))*min(1,(length-t)*12)
        else:
            sample = (.22*fast+.11*slow+.04*m.sin(TAU*120*t))*m.exp(-11*t)
        yield start*sample*min(1, (length-t)*45)


def ambience(root, pulse):
    # Low, restrained underscore leaves space for tires and engine.
    for i in range(8 * RATE):
        t = i / RATE
        pad = .10*m.sin(TAU*root*t + .22*m.sin(TAU*.25*t)) + .058*m.sin(TAU*(root+15)*t)
        beat = (t*pulse) % 1
        thud = .20*m.sin(TAU*45*t)*m.exp(-8*beat)*min(1,beat*35)
        yield pad*(.7+.3*m.cos(TAU*.25*t))+thud


def main():
    OUT.mkdir(exist_ok=True)
    for name,hz,load in [('engine',48,.67),('engine_rev',72,.79),('engine_coast',34,.51),('engine_boost',92,.81)]:
        save(name,engine(hz,load))
    cues = {
        'select':(.11,'click'), 'crash':(.72,'metal'), 'box_drop':(.32,'wood'),
        'accelerate':(.38,'air'), 'brake':(.40,'tires'), 'boost':(.76,'air'),
        'dodge':(.34,'tires'), 'pickup':(.14,'click'), 'repair':(.30,'metal'),
        'shield':(.29,'air'), 'enemy_spawn':(.52,'air'), 'warning':(.25,'horn'),
        'boss_warning':(.63,'horn'), 'stage_clear':(.22,'click'), 'victory':(.43,'air'),
        'game_over':(.41,'wood'),
    }
    for seed,(name,(length,kind)) in enumerate(cues.items()):
        save(name,foley(length,kind,seed))
    save('enemy_box_hit',foley(.27,'wood',101))
    save('enemy_metal_hit',foley(.49,'metal',102))
    save('near_miss',foley(.30,'air',103))
    for name,hz,pulse in [('menu',50,1),('road',45,1.5),('danger',48,2),('boss_music',40,2.5)]:
        save(name,ambience(hz,pulse))


if __name__=='__main__':
    main()

