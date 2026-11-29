"""Synthesize the extra road cues and room-filtered engine loops."""
from array import array
from math import exp, pi, sin, tau
import wave

from build_audio import OUT, RATE, engine, foley, save


def filtered_loop(samples):
    dry=list(samples)
    for i,value in enumerate(dry):
        yield .68*value + .19*dry[(i-1322)%len(dry)] + .11*dry[(i-2411)%len(dry)]


