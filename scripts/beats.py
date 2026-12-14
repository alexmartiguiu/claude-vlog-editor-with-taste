"""Find the beats of every track in remotion/public/music (needs: pip install librosa):  python beats.py
Optional: with it, music-only shots end on a beat and a reveal can land on the 'drop'."""
import librosa, numpy as np
from vlogkit import load, project, save

P = project(); out = load(P / 'work/beats.json', {})
for f in sorted((P / 'remotion/public/music').glob('*.mp3')):
    if f.stem in out or f.stem.endswith('_inst'): continue
    y, sr = librosa.load(f, sr=22050, mono=True); _, b = librosa.beat.beat_track(y=y, sr=sr, units='time')
    on = librosa.onset.onset_strength(y=y, sr=sr); at = on[np.minimum(librosa.time_to_frames(b, sr=sr), len(on) - 1)]
    phase = int(np.argmax([at[k::4].sum() for k in range(4)])) if len(b) > 4 else 0        # guess which beat is the "1" of the bar
    energy = [float(np.sqrt(np.mean(y[s * sr:(s + 1) * sr] ** 2))) for s in range(len(y) // sr)]
    rise = [np.mean(energy[i:i + 4]) - np.mean(energy[max(0, i - 4):i]) for i in range(4, max(5, len(energy) - 4))]
    drop = float(min(b[phase::4], key=lambda x: abs(x - (4 + int(np.argmax(rise)))))) if len(b) > 4 and rise else 0.0
    out[f.stem] = dict(beats=[round(float(x), 3) for x in b], downbeats=[round(float(x), 3) for x in b[phase::4]], drop=round(drop, 3))
    print(f.stem, len(b), 'beats, drop at', round(drop, 1), 's')
save(P / 'work/beats.json', out)
