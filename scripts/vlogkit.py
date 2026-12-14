"""Shared helpers + the small vocabulary used in a project's edl.py (the edit decision list).

Every script works on the project in the current folder, or in $VLOG_PROJECT.
"""
import json, os, subprocess, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def project():
    p = Path(os.environ.get('VLOG_PROJECT') or os.getcwd()).resolve()
    if not (p / 'style.json').exists():
        sys.exit(f'{p} is not a vlog project (no style.json). cd into one, or create it with new_project.py')
    return p


def load(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def save(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')          # write-then-rename: an interrupted run never leaves half a file
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8'); tmp.replace(path)


def run(cmd, **kw):
    """Run a command; on failure raise with the tool's own last lines."""
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} failed ({r.returncode}): {(r.stderr or r.stdout)[-600:]}")
    return r


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path]).stdout)


def loudness(path, target=None):
    """EBU R128 measurement (one pass). Returns ffmpeg's loudnorm JSON."""
    t = target or 'I=-14:TP=-1.5:LRA=11'
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn', '-af', f'loudnorm={t}:print_format=json', '-f', 'null', '-']).stderr
    return json.loads(err[err.rindex('{'):err.rindex('}') + 1])


def videos(p):
    return [d for d in load(p / 'work/inventory.json', []) if d['type'] == 'video']


# ------------------------------------------------------------------ edl.py vocabulary
def CLIP(id, a, b, mode='talk', **kw):
    """A piece of footage, from source second a to b.
    mode: 'talk' (voice on, subtitles) | 'music' (clip muted, music up) | 'ambient' (natural sound, no subtitles)
    label='name'            anchor for music cues
    cut=[(s, e), 'words']   what to remove inside the clip: seconds, or the words being said
    tighten=True/False      remove silences (default: True for talk)
    overlays=[IMG(...)...]  things shown on top
    beep=[(s, e), ...]      mute that range and play a beep
    speed, zoom=(1, 1.1), focus=(x%, y%), fill='crop'|'blur'|'fit', rotate=180
    fade_in, fade_out       picture + sound, in seconds
    exact=True, snap=False  do not move cuts to word edges / do not stretch to the beat
    volume, music=0.3       level of this clip's sound / of the music during it    subtitles=False
    lead / carry            seconds of sound that start before / continue after the picture (J-cut / L-cut)
    """
    return dict(id=id, a=a, b=b, mode=mode, **kw)


def _ov(kind, at, hold, pos, kw):
    return dict(kind=kind, at=at, hold=hold, pos=pos, **kw)


# `at` is either a source second (12.4) or the words being said ("this is the recipe").
# `pos`: 'top-left' 'top' 'top-right' 'left' 'center' 'right' 'bottom-left' 'bottom' 'bottom-right' 'full' or (x%, y%) of the top-left corner
# Common extras: width=% of frame, offset=seconds, enter='cut'|'fade'|'pop'|'slide', sound='click', spill=True (may outlast its clip)
def IMG(src, at, hold=None, pos='top-right', **kw): return _ov('image', at, hold, pos, dict(src=src, **kw))
def TEXT(text, at, hold=None, pos='top-left', **kw): return _ov('text', at, hold, pos, dict(text=text, **kw))
def CARD(title, body, at, hold=None, pos='top-right', **kw): return _ov('card', at, hold, pos, dict(title=title, body=body, **kw))
def VIDEO(id, start, at, hold=None, pos='full', **kw): return _ov('video', at, hold, pos, dict(id=id, start=start, **kw))
def GRID(tiles, at, hold=None, **kw): return _ov('grid', at, hold, 'full', dict(tiles=[dict(id=i, start=s) for i, s in tiles], **kw))
def CUSTOM(component, at, hold=None, pos='full', **kw): return _ov('custom', at, hold, pos, dict(component=component, props=kw))
def SOUND(name, at, **kw): return _ov('sound', at, 1, 'full', dict(sound=name, **kw))


def MUSIC(track, start=None, end=None, **kw):
    """track = file name in remotion/public/music without extension. start/end = clip labels.
    start_at=seconds into the track · sync=('label', 'drop' or seconds) lands that musical moment on a cut
    under / alone = levels for this cue · crossfade=seconds · after_silence=True (no crossfade: previous fades out, this one fades in)"""
    return dict(track=track, start=start, end=end, **kw)
