#!/usr/bin/env python3
"""Make the thinking sounds: tape cases rattling, a deck click, and a tape winding. All synthesized, no samples."""
import os, numpy as np, soundfile as sf
R = 8000; rng = np.random.default_rng(77); os.makedirs("recordings", exist_ok=True)
def clack(f, d=.05, g=1):
    t = np.arange(int(R*d))/R
    return g*np.exp(-t*90)*(np.sin(2*np.pi*f*t)+.6*np.sin(2*np.pi*f*1.63*t)+.5*rng.standard_normal(len(t)))
def put(x, c, at):
    i = int(at*R); n = min(len(c), len(x)-i)
    if n > 0: x[i:i+n] += c[:n]
def smooth(x, n): return np.convolve(x, np.ones(n)/n, "same")
def save(name, x, peak):
    x = x/np.max(np.abs(x))*peak; f = int(.03*R); x[:f] *= np.linspace(0,1,f); x[-f:] *= np.linspace(1,0,f)
    sf.write(f"recordings/{name}.wav", x, R, subtype="PCM_16")
def rummage(sec):
    x = np.zeros(int(sec*R)); t = .1
    while t < sec-.3:
        for _ in range(rng.integers(2,5)):
            put(x, clack(rng.uniform(900,2400), g=rng.uniform(.3,1)), t); t += rng.uniform(.06,.16)
        n = int(rng.uniform(.15,.3)*R); put(x, smooth(rng.standard_normal(n),3)*np.hanning(n)*.22, t); t += rng.uniform(.25,.6)
    return x
for i in (1,2,3): save(f"snd_rummage_{i}", rummage(3.0), .28)
c = np.zeros(int(.35*R)); put(c, clack(420,.08), .02); put(c, clack(1300,.04,.7), .14); save("snd_click", c, .4)
t = np.arange(int(2.5*R))/R; sp = 180+160*(1-np.exp(-t*2)); ph = 2*np.pi*np.cumsum(sp)/R
save("snd_wind", (.5*np.sin(ph)+.25*np.sin(2.01*ph)+.5*smooth(rng.standard_normal(len(t)),4))*(.8+.2*np.sin(2*np.pi*11*t)), .16)
