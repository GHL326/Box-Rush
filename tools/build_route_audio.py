"""Synthesize the extra road cues and room-filtered engine loops."""
from array import array
from math import exp, pi, sin, tau
import wave

from build_audio import OUT, RATE, engine, foley, save


