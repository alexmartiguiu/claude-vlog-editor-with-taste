"""Step 4 (OPTIONAL) — let a cloud vision model watch the clips. Needs the person's own API key AND their OK.

    python analyze.py                  shows exactly what WOULD be uploaded. Sends nothing.
    python analyze.py --i-agree        sends it (run this only after the person said yes)

Uploaded per clip: a few small JPG frames, the speech audio, the transcript and work/context.md. Never: full videos,
GPS positions, file paths. The key is read from $GEMINI_API_KEY; it is never printed or written to disk.
No key, or the person prefers to stay local? Skip this: run frames.py and let Claude look at the contact sheets.
Another provider: replace ask_model(), keep the JSON it returns."""
import argparse, base64, concurrent.futures as cf, json, os, sys, time, urllib.error, urllib.request
from vlogkit import load, project, run, save, videos

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--i-agree', action='store_true'); ap.add_argument('--clips', nargs='+'); ap.add_argument('--model', default=os.environ.get('VIDEO_MODEL', 'gemini-3.8-flash')); A = ap.parse_args()
P = project(); HOST = os.environ.get('GEMINI_BASE_URL', 'https://generativelanguage.googleapis.com')
SHAPE = {'summary': 'one or two sentences', 'kind': 'talk | broll | instruction | junk', 'setting': 'where, what', 'quality': '1-5', 'interest': '1-5',
         'usable': ['start s', 'end s'], 'best_moments': [{'s': 0, 'e': 0, 'why': ''}],
         'segments': [{'id': 0, 'text': 'the words really spoken, corrected, same language', 'speaker': 'name or ?', 'keep': True, 'why': ''}],
         'missed_speech': [{'s': 0, 'e': 0, 'text': ''}],
         'cues': [{'s': 0, 'type': 'show_image | editor_note | retake | place | number | name', 'what': 'what should appear or be done', 'points_to': 'e.g. top-right, or empty'}]}
PROMPT = """You help a video editor who cannot watch the footage. {context}

Clip {id}, {dur} s. Transcript (automatic, may mishear names):
{transcript}

Look at the frames, listen to the audio, and return ONLY JSON shaped like this example (times in seconds, numbers as plain decimals):
{shape}
- segments: one entry per transcript id. Empty text if nobody is speaking there. Do not translate.
- usable: skip camera fumbling at the start and end, but never cut into a sentence.
- cues: every time they announce something that should appear ("here is the photo", "I'll leave the recipe here"), point at an empty spot, speak to the editor, or say they are repeating a take.
"""


def frames(d):
    n = max(4, min(24, int(d['dur'] / 2) + 2)); out = []
    for k in range(n):
        t = round(0.1 + k * max(0, d['dur'] - 0.4) / (n - 1), 2); f = P / f"work/frames/{d['id']}_{t:08.2f}_448.jpg"; f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists(): run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', P / f"remotion/public/clips/{d['id']}.mp4", '-frames:v', '1', '-vf', 'scale=448:-2', '-q:v', '5', f])
        out.append((t, f))
    return out


def audio(d):
    wav = P / f"work/audio/{d['id']}.wav"; flac = wav.with_suffix('.flac')
    if d['audio'] and not flac.exists(): run(['ffmpeg', '-v', 'error', '-y', '-i', wav, flac])
    return flac if d['audio'] else None


def ask_model(prompt, imgs, sound):
    b64 = lambda f: base64.b64encode(f.read_bytes()).decode()
    parts = [x for t, f in imgs for x in ({'text': f'Frame at {t}s'}, {'inline_data': {'mime_type': 'image/jpeg', 'data': b64(f)}})]
    if sound: parts.append({'inline_data': {'mime_type': 'audio/flac', 'data': b64(sound)}})
    body = {'contents': [{'role': 'user', 'parts': parts + [{'text': prompt}]}],
            'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2, 'maxOutputTokens': 12000}}     # the cap stops a runaway answer from costing money
    req = urllib.request.Request(f'{HOST}/v1beta/models/{A.model}:generateContent', json.dumps(body).encode(), {'content-type': 'application/json', 'x-goog-api-key': KEY})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: ans = json.load(r)
            cand = ans['candidates'][0]
            if cand.get('finishReason') == 'MAX_TOKENS': raise RuntimeError('answer hit the length cap')
            return json.loads(''.join(p.get('text', '') for p in cand['content']['parts'] if not p.get('thought'))), ans.get('usageMetadata', {})
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 3: raise RuntimeError(f'HTTP {e.code}: {e.read()[:300].decode(errors="replace")}')
            time.sleep(6 * (attempt + 1))


def go(d):
    tr = load(P / f"work/transcripts/{d['id']}.json", {'segments': []})
    lines = '\n'.join(f"[{s['id']}] {s['s']}-{s['e']}: {s['text']}" for s in tr['segments']) or '(no speech found)'
    ctx = (P / 'work/context.md').read_text(encoding='utf-8') if (P / 'work/context.md').exists() else ''
    try:
        j, use = ask_model(PROMPT.format(context=ctx, id=d['id'], dur=d['dur'], transcript=lines, shape=json.dumps(SHAPE)), frames(d), audio(d))
        save(P / f"work/analysis/{d['id']}.json", j); return d['id'], 'ok', use.get('totalTokenCount', 0)
    except (RuntimeError, KeyError, ValueError, OSError) as e: return d['id'], f'FAILED: {e}', 0


todo = [d for d in videos(P) if not (P / f"work/analysis/{d['id']}.json").exists() and (not A.clips or d['id'] in A.clips)]
missing = [d['id'] for d in todo if not (P / f"remotion/public/clips/{d['id']}.mp4").exists()]
if missing: sys.exit(f'Run proxies.py first, missing: {missing}')
fr = [frames(d) for d in todo]; au = [a for d in todo if (a := audio(d))]
mb = (sum(f.stat().st_size for c in fr for _, f in c) + sum(a.stat().st_size for a in au)) / 1e6
print(f"{len(todo)} clip(s) → {A.model} at {HOST}\n  {sum(map(len, fr))} frames (448 px) + {sum(d['dur'] for d in todo if d['audio']) / 60:.1f} min of speech audio = {mb:.1f} MB"
      f"\n  Faces and voices of whoever is in the clips are included. The provider bills the key's owner: check its price page first.")
if not A.i_agree: sys.exit('Nothing was sent. After the person agrees, run again with --i-agree.')
KEY = os.environ.get('GEMINI_API_KEY') or sys.exit('Set GEMINI_API_KEY in the environment first (do not paste it into a file that gets shared).')
with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(go, todo))
for i, m, n in res: print(i, m, f'{n} tokens')
print('total tokens:', sum(n for *_, n in res)); sys.exit(any(m != 'ok' for _, m, _ in res))
