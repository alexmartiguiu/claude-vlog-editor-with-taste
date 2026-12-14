"""Step 6 — turn edl.py + style.json into the Remotion timeline:  python build.py
Does the fiddly parts: word-safe cuts, silence removal, phrase-timed overlays, beat snapping, music up/down, subtitles.
Prints warnings instead of guessing. Writes remotion/src/timeline.json, work/edit_log.txt and work/subtitles.srt."""
import bisect, importlib.util, re, sys
import numpy as np
from vlogkit import load, probe, project, save, videos

P = project(); S = load(P / 'style.json'); FPS, W, H = S['fps'], S['width'], S['height']; CUT, AU, SUB, OV = S['cutting'], S['audio'], S['subtitles'], S['overlays']
PUB = P / 'remotion/public'; INV = {d['id']: d for d in videos(P)}; BEATS = load(P / 'work/beats.json', {}); WARN = []
spec = importlib.util.spec_from_file_location('edl', P / 'edl.py'); edl = importlib.util.module_from_spec(spec); spec.loader.exec_module(edl)
fr = lambda s: int(round(s * FPS))
warn = WARN.append
def tc(f): s = f / FPS; return f'{int(s // 60):02d}:{s % 60:05.2f}'
_w, _size = {}, {}
def words(i): return _w.setdefault(i, load(P / f'work/words/{i}.json', []))
def portrait(i):                       # measured on the working copy: phones sometimes store the wrong rotation
    if i not in _size:
        f = PUB / f'clips/{i}.mp4'
        if not f.exists(): sys.exit(f'Missing {f.name}: run proxies.py')
        v = next(s for s in probe(f)['streams'] if s['codec_type'] == 'video'); _size[i] = (v['width'], v['height'])
    w, h = _size[i]; return w < h


# ---------------------------------------------------------------- 1. which source ranges survive
def snap(i, t, edge):                  # a cut that lands inside a word moves to the nearest edge of that word
    for w in words(i):
        if w['s'] + .04 < t < w['e'] - .04 and w['e'] - w['s'] < 1.2:
            return w['s'] - .04 if t - w['s'] < w['e'] - t else w['e'] + .04
    return t


norm = lambda x: re.sub(r'[^\w]+', '', x.lower())
def phrase(c, text):                   # when are these words said? → (start, end) in the source clip
    want = [norm(x) for x in text.split() if norm(x)]; ws = [w for w in words(c['id']) if c['a'] - .3 <= w['s'] <= c['b'] and norm(w['w'])]
    for k in range(len(ws) - len(want) + 1):
        if [norm(w['w']) for w in ws[k:k + len(want)]] == want: return ws[k]['s'], ws[k + len(want) - 1]['e']
    sys.exit(f"{c['id']}: nobody says {text!r} between {c['a']}s and {c['b']}s. They say: {' '.join(w['w'] for w in ws)[:400]}")


def spans_of(c):
    i, a, b = c['id'], c['a'], c['b']
    if i not in INV: sys.exit(f'Unknown clip {i!r} in edl.py (see work/inventory.json)')
    end = INV[i]['dur'] - 1.5 / FPS
    if b > end + .1: warn(f'{i}: ends at {b}s but the clip is only {INV[i]["dur"]}s long')
    a, b = max(0, a), min(b, end); talk = c['mode'] == 'talk'
    if a >= b: sys.exit(f'{i}: empty range {c["a"]}–{c["b"]}')
    if talk and not c.get('exact'): a, b = max(0, snap(i, a, 'in')), min(end, snap(i, b, 'out'))
    c['cut'] = [phrase(c, x) if isinstance(x, str) else x for x in c.get('cut', [])]; keep, t = [], a
    for s, e in sorted(c.get('cut', [])):
        if talk and not c.get('exact'): s, e = snap(i, s, 'out'), snap(i, e, 'in')
        if s > t: keep.append((t, min(s, b)))
        t = max(t, e)
    if t < b: keep.append((t, b))
    if talk and c.get('tighten', True):
        out = []
        for s, e in keep:
            ws = [w for w in words(i) if w['e'] > s and w['s'] < e]; start, last = s, None
            for w in ws:               # compare with the latest end so far, so people talking over each other are not chopped
                if last is not None and w['s'] - last > CUT['max_silence']:
                    out.append((start, min(e, last + CUT['pad_after']))); start = max(s, w['s'] - CUT['pad_before'])
                last = max(last or 0, w['e'])
            out.append((start, e))
        keep = out
    keep = [(s, e) for s, e in keep if e - s > .15]
    if not keep: sys.exit(f'{i}: nothing left after the cuts')
    return keep


CL = [dict(c) for c in edl.TIMELINE]; LABEL = {}
for c in CL: c['spans'] = spans_of(c); c['v'] = c.get('speed', 1)
CUES = [dict(m) for m in getattr(edl, 'MUSIC_CUES', [])]
for m in CUES:
    f = PUB / f"music/{m['track']}.mp3"
    if not f.exists(): sys.exit(f'Missing music file {f}')
    m['len'] = float(probe(f)['format']['duration'])
    if S['audio'].get('beat_snap') and m['track'] not in BEATS: warn(f"music {m['track']}: no beats known (run beats.py), cuts will not be on the beat")


# ---------------------------------------------------------------- 2. place clips and music (each depends on the other → repeat)
def layout():
    t = 0
    for c in CL:
        c['at'] = t
        if c.get('label'): LABEL[c['label']] = t
        c['pieces'] = [(s, fr((e - s) / c['v'])) for s, e in c['spans']]
        if c['mode'] == 'music' and AU.get('beat_snap') and c.get('snap', True) and len(c['pieces']) == 1:
            s, n = c['pieces'][0]; m = next((m for m in CUES if m.get('f0', 1e9) <= t + n < m.get('f1', 0)), None); bl = BEATS.get(m['track'], {}).get('beats', []) if m else []
            if bl:
                pos = m['start_at'] + (t + n - m['f0']) / FPS; k = bisect.bisect(bl, pos); room = fr((INV[c['id']]['dur'] - s) / c['v']) - 2
                ok = [x for x in (n + fr(b - pos) for b in bl[max(0, k - 2):k + 2]) if FPS * .6 < x <= room and abs(x - n) < FPS * .8]
                if ok: c['pieces'] = [(s, min(ok, key=lambda x: abs(x - n)))]
        c['n'] = sum(n for _, n in c['pieces']); t += c['n']
    return t


def place_music(total):
    for k, m in enumerate(CUES):
        for x in (m.get('start'), m.get('end')):
            if x and x not in LABEL: sys.exit(f"music {m['track']}: there is no clip with label={x!r}")
        m['f0'] = LABEL[m['start']] if m.get('start') else 0; m['f1'] = LABEL[m['end']] if m.get('end') else total
        m.setdefault('start_at', 0.0)
        if m.get('sync'):
            lab, what = m['sync']; hit = BEATS.get(m['track'], {}).get('drop') if what == 'drop' else what
            if hit is None: sys.exit(f"music {m['track']}: run beats.py to use sync='drop', or give the second yourself")
            m['start_at'] = hit - (LABEL[lab] - m['f0']) / FPS
            if m['start_at'] < 0: m['f0'] += fr(-m['start_at']); m['start_at'] = 0.0
    for m, nx in zip(CUES, CUES[1:]):   # neighbours overlap by the crossfade, unless the next one wants silence first
        if not nx.get('after_silence') and abs(nx['f0'] - m['f1']) <= 2: m['xf'] = nx.get('crossfade', AU['crossfade']); m['f1'] = min(total, nx['f0'] + fr(m['xf'])); nx['xin'] = m['xf']


for _ in range(4): TOTAL = layout(); place_music(TOTAL)
for m in CUES:
    late = (m['f0'] - (LABEL[m['start']] if m.get('start') else 0)) / FPS
    if late > .5: warn(f"music {m['track']}: starts {late:.1f}s late, because its synced moment comes too early in the song. Start the cue at a later label, or sync to another second")


def to_frame(c, t):                    # source second → timeline frame; a moment that was cut out moves to the next kept one
    f = c['at']
    for (s, e), (_, n) in zip(c['spans'], c['pieces']):
        if t < s: return f
        if t < e: return min(f + fr((t - s) / c['v']), f + n - 1)
        f += n
    return f - 1


# ---------------------------------------------------------------- 3. clips, sound, overlays, subtitles
def moment(c, at): return phrase(c, at)[0] if isinstance(at, str) else at


clips, voices, overs, sfx, subs = [], [], [], [], []
def asset(x, where):
    if not (PUB / x).exists(): warn(f'{where}: file not found: remotion/public/{x}')
    return x
def sound(name, f, n=60, vol=None): sfx.append(dict(src=asset(f'sfx/{name}.wav', 'sound'), from_=f, dur=n, vol=AU['effects'] if vol is None else vol))

for k, c in enumerate(CL):
    f, src, on = c['at'], f"clips/{c['id']}.mp4", c['mode'] != 'music' and INV[c['id']]['audio']; port = portrait(c['id'])
    level = c.get('volume', 1 if c['mode'] == 'talk' else AU['ambient'])
    for j, (s, n) in enumerate(c['pieces']):
        first, last = j == 0, j == len(c['pieces']) - 1
        clips.append(dict(src=src, from_=f, dur=n, trim=round(s * FPS), speed=c['v'], portrait=port, fill=c.get('fill', S['vertical_clips']), focus=list(c.get('focus', (50, 40))), zoom=list(c.get('zoom', (1, 1))),
                          rotate=c.get('rotate', 0), fadeIn=fr(c.get('fade_in', 0)) if first else 0, fadeOut=fr(c.get('fade_out', 0)) if last else 0))
        if on:
            lead = fr(c.get('lead', 0)) if first else 0; carry = fr(c.get('carry', 0)) if last else 0; room = fr((INV[c['id']]['dur'] - s) / c['v']) - n - 2
            lead, carry = min(lead, fr(s / c['v']), f), max(0, min(carry, room, TOTAL - f - n)); m = lead + n + carry
            i0, o0 = max(2, fr(c.get('fade_in', 0)) if first else 0, lead), max(2, fr(c.get('fade_out', 0)) if last else 0, carry)        # 2-frame fades: a hard audio cut clicks
            i0, o0 = min(i0, m // 2), min(o0, (m - 1) // 2); keys = [[0, 0], [i0, level], [m - o0, level], [m, 0]]
            for b0, b1 in c.get('beep', []):
                if s <= b0 < s + n * c['v'] / FPS:
                    x0, x1 = lead + fr((b0 - s) / c['v']), lead + fr((b1 - s) / c['v']); keys = [q for q in keys if not x0 - 1 <= q[0] <= x1 + 1] + [[x0 - 1, level], [x0, 0], [x1, 0], [x1 + 1, level]]; sound('beep', f - lead + x0, x1 - x0, .25)
            keys = [q for q in sorted(keys) if q[0] >= 0]; keys = [q for z, q in enumerate(keys) if z == 0 or q[0] > keys[z - 1][0]]
            voices.append(dict(src=src, from_=f - lead, dur=m, trim=round(s * FPS) - round(lead * c['v']), speed=c['v'], vol=keys))
        f += n
    for o in c.get('overlays', []):
        o = dict(o); t0 = to_frame(c, moment(c, o.pop('at'))) + fr(o.pop('offset', 0)); n = fr(o.pop('hold') or OV['hold']); end = c['at'] + c['n']; t0 = max(0, t0); where = f"{c['id']} at {tc(t0)}"
        if not o.pop('spill', False) and t0 + n > end: n = end - t0
        if n < FPS and o['kind'] != 'sound': warn(f"{where}: {o['kind']} is on screen for only {n / FPS:.1f}s; move it earlier or use spill=True")
        s = o.pop('sound', OV['sound'])
        if s: sound(s, t0, vol=o.pop('volume', None))
        if o['kind'] == 'sound' or n < 1: continue
        if o['kind'] in ('image', 'card') and o.get('src'): o['src'] = asset('assets/' + o['src'], where)
        for v in [o] if o['kind'] == 'video' else o.get('tiles', []):
            if v['id'] not in INV: sys.exit(f"{where}: unknown clip {v['id']!r}")
            v.update(src=f"clips/{v['id']}.mp4", trim=fr(v['start']), portrait=portrait(v['id'])); left = INV[v['id']]['dur'] - v['start']
            if left < n / FPS: warn(f"{where}: {v['id']} has only {left:.1f}s left after {v['start']}s, the last frame would freeze; shortened"); n = fr(left) - 2
        if SUB['enabled'] and c['mode'] == 'talk' and str(o['pos']).startswith('bottom'): warn(f'{where}: an overlay at the bottom will collide with the subtitles')
        for q in overs:
            if q['pos'] == o['pos'] and q['from_'] < t0 + n and t0 < q['from_'] + q['dur']: warn(f"{where}: two overlays in the same place ({o['pos']}) at the same time")
        o.setdefault('enter', OV['enter']); overs.append(dict(o, from_=t0, dur=n))
    if SUB['enabled'] and c['mode'] == 'talk' and c.get('subtitles', True):
        ws = [w for w in words(c['id']) if any(s - .05 <= (w['s'] + w['e']) / 2 <= e + .05 for s, e in c['spans'])]; line = []
        def flush():
            if not line: return
            text = ' '.join(w['w'] for w in line)
            for a, b in getattr(edl, 'FIXES', []): text = re.sub(a, b, text)
            a, b = to_frame(c, line[0]['s']), to_frame(c, line[-1]['e']) + 1
            if text.strip(): subs.append(dict(from_=a, to=min(max(b + fr(.15), a + fr(.8)), c['at'] + c['n']), text=text.strip()))
            line.clear()
        for w in ws:
            if line and (w['s'] - line[-1]['e'] > .7 or len(' '.join(x['w'] for x in line)) + 1 + len(w['w']) > SUB['max_chars'] or w['e'] - line[0]['s'] > SUB['max_seconds']
                         or (re.search(r'[.!?…]$', line[-1]['w']) and len(' '.join(x['w'] for x in line)) > 12)): flush()
            line.append(w)
        flush()
for a, b in zip(subs, subs[1:]): a['to'] = min(a['to'], b['from_'])
subs = [s for s in subs if s['to'] - s['from_'] >= 5]; TR = load(P / 'work/translations.json', {})
if SUB.get('second_language'):
    for s in subs: s['second'] = TR.get(s['text'])
    lack = sorted({s['text'] for s in subs if not s['second']}); save(P / 'work/to_translate.json', lack)
    if lack: warn(f'{len(lack)} subtitle(s) have no translation: fill work/translations.json (list in work/to_translate.json)')
seen = {}
for c in CL:
    for s, e in c['spans']:
        for s2, e2, t2 in seen.get(c['id'], []):
            if min(e, e2) - max(s, s2) > .3: warn(f"{c['id']} {s:.1f}–{e:.1f}s is shown twice ({tc(t2)} and {tc(c['at'])})")
        seen.setdefault(c['id'], []).append((s, e, c['at']))


# ---------------------------------------------------------------- 4. music: up when nobody talks, down under voices
def envelope(m):
    f0, f1 = m['f0'], m['f1']; lo, hi = m.get('under', AU['music_under_talk']), m.get('alone', AU['music_alone']); lv = np.zeros(f1 - f0 + 1); cur = None
    for c in CL:
        a = max(c['at'], f0) - f0; b = min(c['at'] + c['n'], f1) - f0
        if b <= 0 or c['at'] >= f1: continue
        want = c.get('music', {'talk': lo, 'music': hi, 'ambient': AU['music_over_ambient']}[c['mode']])
        if cur is None: lv[:] = want
        elif want > cur: r = max(0, a - fr(AU['rise'])); lv[r:] = want; lv[r:a + 1] = np.linspace(cur, want, a - r + 1)      # finish rising exactly on the cut
        elif want < cur: r = min(len(lv) - 1, a + fr(AU['duck'])); z = max(0, a - fr(.4)); lv[r:] = want; lv[z:r + 1] = np.linspace(cur, want, r - z + 1)      # start just before the voice, settle slowly
        cur = want
    i, o = fr(m.get('fade_in', m.get('xin', AU['fade_in']))), fr(m.get('fade_out', m.get('xf', AU['fade_out']))); x = np.arange(len(lv))
    return lv * np.clip(x / max(1, i), 0, 1) * np.clip((len(lv) - 1 - x) / max(1, o), 0, 1), lo, hi


def keys(v):                           # every third frame, without the points a straight line already covers
    x = sorted({*range(0, len(v), 3), len(v) - 1}); out = []
    for k, i in enumerate(x):
        if 0 < k < len(x) - 1 and abs(v[i] - np.interp(i, [out[-1][0], x[k + 1]], [out[-1][1], v[x[k + 1]]])) < 1e-4: continue
        out.append([i, round(float(v[i]), 4)])
    return out


music = []
for m in CUES:
    env, lo, hi = envelope(m); total = m['f1'] - m['f0']; p, sa, loop = 0, m['start_at'], next((x for x in BEATS.get(m['track'], {}).get('downbeats', []) if x > 2), 0); seam = fr(.4)
    if sa >= m['len']: sys.exit(f"music {m['track']}: start_at is after the end of the song")
    while p < total:                   # song shorter than the scene: go round again, with a short crossfade on a downbeat
        n = min(total - p, fr(m['len'] - sa - .5)); more = p + n < total; a = max(0, p - seam) if p else 0; piece = env[a:p + n + 1].copy()
        if p: piece[:seam] *= np.linspace(0, 1, seam)
        if more: piece[-seam:] *= np.linspace(1, 0, seam)
        base = dict(from_=m['f0'] + a, dur=len(piece), trim=fr(sa) - (p - a) if p else fr(sa))
        base['trim'] = max(0, base['trim']); inst = f"music/{m['track']}_inst.mp3"
        if (PUB / inst).exists():      # <track>_inst.mp3 = same song without vocals: lyrics never compete with speech
            q = np.clip((piece - lo) / max(1e-6, hi - lo), 0, 1); music.append(dict(base, src=inst, vol=keys(piece * (1 - q)))); piece = piece * q
        music.append(dict(base, src=f"music/{m['track']}.mp3", vol=keys(piece))); p += n; sa = loop
        if more and m['len'] - sa < 5: warn(f"music {m['track']}: too short to loop"); break

out = dict(fps=FPS, width=W, height=H, durationInFrames=TOTAL, style=S, clips=clips, voices=voices, overlays=overs, subs=subs, music=music, sfx=sfx)
for items in (clips, voices, overs, subs, music, sfx):
    for x in items: x['from'] = x.pop('from_')
save(P / 'remotion/src/timeline.json', out)
gone = []                              # say out loud which words the `cut` ranges remove, so a wrong second is easy to notice
for c in CL:
    for s, e in c.get('cut', []):
        lost = [w['w'] for w in words(c['id']) if s < (w['s'] + w['e']) / 2 < e]
        gone.append(f"CUT {c['id']} {s:.2f}–{e:.2f}: {' '.join(lost) or '(no words)'}")
log = [f"{tc(c['at'])} {c['n'] / FPS:6.1f}s {c['mode']:<8}{c['id']:<22}{c['a']}–{c['b']}  {c.get('label', '')}" for c in CL] + [f"{tc(m['f0'])} → {tc(m['f1'])} MUSIC {m['track']} from {m['start_at']:.1f}s" for m in CUES] + gone + ['! ' + w for w in WARN]
(P / 'work/edit_log.txt').write_text('\n'.join(log), encoding='utf-8')
def st(f): ms = round(f / FPS * 1000); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
(P / 'work/subtitles.srt').write_text('\n'.join(f"{k}\n{st(s['from'])} --> {st(s['to'])}\n{s['text']}\n" for k, s in enumerate(subs, 1)), encoding='utf-8')
for w in gone: print(w)
for w in WARN: print('WARNING', w)
print(f'{tc(TOTAL)} total · {len(CL)} clips · {len(overs)} overlays · {len(subs)} subtitles · {len(CUES)} music cue(s)')
