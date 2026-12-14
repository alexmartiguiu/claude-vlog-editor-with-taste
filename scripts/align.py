"""Step 5 — corrected words + exact times:  python align.py
Takes the text from work/analysis/<id>.json and from work/corrections.json ({"<id>": {"<segment id>": "right text"}}, which wins;
an empty text deletes the line) and the timing from Whisper → work/words/<id>.json, used for cutting and subtitles."""
import difflib, re
from vlogkit import load, project, save, videos


def spread(words, a, b):              # no timing known: share the time out evenly
    n = max(1, len(words)); return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(len(words))]


def retime(text, seg):
    new, old = text.split(), seg['words']
    if not old: return list(zip(new, spread(new, seg['s'], seg['e'])))
    key = lambda w: re.sub(r'\W', '', w.lower())
    t = [None] * len(new)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=[key(w['w']) for w in old], b=[key(w) for w in new], autojunk=False).get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1): t[j1:j2] = [(w['s'], w['e']) for w in old[i1:i2]]
        elif op == 'replace': t[j1:j2] = spread(new[j1:j2], old[i1]['s'], old[i2 - 1]['e'])
    k = 0
    while k < len(new):                # words Whisper missed: fit them between their neighbours
        if t[k] is not None: k += 1; continue
        j = next((x for x in range(k, len(new)) if t[x] is not None), len(new))
        lo = t[k - 1][1] if k else seg['s']; hi = t[j][0] if j < len(new) else max(seg['e'], lo + .2 * (j - k))
        t[k:j] = spread(new[k:j], lo, max(hi, lo + .05 * (j - k))); k = j
    return list(zip(new, t))


if __name__ == '__main__':
    P = project(); fixes = load(P / 'work/corrections.json', {})
    for d in videos(P):
        tr = load(P / f"work/transcripts/{d['id']}.json")
        if tr is None: continue
        an = load(P / f"work/analysis/{d['id']}.json", {}); by = {int(s['id']): s for s in an.get('segments', [])}; mine = fixes.get(d['id'], {})
        words = []
        for seg in tr['segments']:
            text = mine.get(str(seg['id']), by.get(seg['id'], {}).get('text', seg['text']))
            words += [dict(w=w, s=round(a, 2), e=round(b, 2), seg=seg['id']) for w, (a, b) in retime(text, seg)]
        for m in an.get('missed_speech', []):
            ws = m['text'].split(); words += [dict(w=w, s=round(a, 2), e=round(b, 2), seg=-1) for w, (a, b) in zip(ws, spread(ws, float(m['s']), float(m['e'])))]
        save(P / f"work/words/{d['id']}.json", sorted(words, key=lambda w: w['s'])); print(d['id'], len(words), 'words')
