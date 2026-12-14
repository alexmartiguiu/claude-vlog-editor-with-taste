"""Synthesise a few royalty-free sound effects (so nothing has to be downloaded).  python make_sfx.py <folder>"""
import sys, wave
from pathlib import Path
import numpy as np

SR = 48000
rng = np.random.default_rng(7)
def t(d): return np.arange(int(SR * d)) / SR
def click():  x = t(.05); return rng.normal(size=x.size) * np.exp(-x * 160) * .5
def pop():    x = t(.12); return np.sin(2 * np.pi * np.cumsum(900 * np.exp(-x * 22) + 160) / SR) * np.exp(-x * 38)
def ding():   x = t(1.1); return (np.sin(2 * np.pi * 1318 * x) + .4 * np.sin(2 * np.pi * 2637 * x)) * np.exp(-x * 4.5) * .5
def beep():   x = t(3);   return np.sin(2 * np.pi * 1000 * x) * .4          # trimmed to the length you need
def whoosh():
    x = t(.5); n = rng.normal(size=x.size); k = 60
    return np.convolve(n, np.ones(k) / k, 'same') * np.sin(np.pi * x / .5) ** 2 * 3

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for fn in (click, pop, ding, beep, whoosh):
    y = fn(); y = y / max(1e-9, np.abs(y).max()) * .7
    with wave.open(str(out / f'{fn.__name__}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
