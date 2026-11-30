"""Synthesize the extra road cues and room-filtered engine loops."""
from array import array
from math import exp, pi, sin, tau
import wave

from build_audio import OUT, RATE, engine, foley, save


def filtered_loop(samples):
    dry=list(samples)
    for i,value in enumerate(dry):
        yield .68*value + .19*dry[(i-1322)%len(dry)] + .11*dry[(i-2411)%len(dry)]


def rev(length, retreat=False):
    phase=0.
    for i in range(round(length*RATE)):
        r=i/(length*RATE)
        hz=(110-69*r) if retreat else (48+73*r*r)
        phase+=tau*hz/RATE
        env=min(1,r*18)*(1-r)**(1.6 if retreat else .65)
        yield env*(.36*sin(phase)+.19*sin(2*phase-.7)+.12*sin(3*phase))* (.9+.1*sin(7*phase))


def double_horn():
    for time in range(round(.92*RATE)):
        t=time/RATE
        local=t if t<.45 else t-.45
        env=min(1,local*45,max(0,(.33-local)*22))
        yield env*(.34*sin(tau*104*local)+.19*sin(tau*138*local)+.065*sin(tau*207*local))


