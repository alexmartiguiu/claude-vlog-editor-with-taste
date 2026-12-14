"""Step 3 — speech to text with a time for every word, on this computer (free, nothing is uploaded):
    python transcribe.py [--language en] [--model large-v3-turbo]
Leave --language out when people switch languages: forcing the wrong one produces nonsense.
Uses mlx-whisper on Apple Silicon, faster-whisper everywhere else."""
import argparse
from vlogkit import project, save, videos

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--language'); ap.add_argument('--model', default='large-v3-turbo'); A = ap.parse_args()
P = project()
try:
    import mlx_whisper
    repo = A.model if '/' in A.model else f'mlx-community/whisper-{A.model}'
    def hear(wav):
        r = mlx_whisper.transcribe(str(wav), path_or_hf_repo=repo, language=A.language, word_timestamps=True,
                                   condition_on_previous_text=False, hallucination_silence_threshold=2.0)
        return r['language'], [(s['start'], s['end'], s['text'], s['no_speech_prob'], [(w['word'], w['start'], w['end']) for w in s.get('words', [])]) for s in r['segments']]
except ImportError:
    import wave, numpy as np
    from faster_whisper import WhisperModel
    model = WhisperModel(A.model, device='auto', compute_type='auto')
    def hear(wav):
        with wave.open(str(wav)) as f: sound = np.frombuffer(f.readframes(f.getnframes()), '<i2').astype('float32') / 32768      # already 16 kHz mono
        segs, info = model.transcribe(sound, language=A.language, word_timestamps=True, condition_on_previous_text=False, vad_filter=True)
        return info.language, [(s.start, s.end, s.text, s.no_speech_prob, [(w.word, w.start, w.end) for w in s.words or []]) for s in segs]

for d in videos(P):
    out = P / f"work/transcripts/{d['id']}.json"
    if out.exists() or not d['audio']: continue
    lang, segs = hear(P / f"work/audio/{d['id']}.wav")
    save(out, dict(language=lang, segments=[dict(id=i, s=round(float(a), 2), e=round(float(b), 2), text=t.strip(), no_speech=round(float(n), 2),
         words=[dict(w=w.strip(), s=round(float(x), 2), e=round(float(y), 2)) for w, x, y in ws if w.strip()]) for i, (a, b, t, n, ws) in enumerate(segs)]))
    print(d['id'], lang, ' | '.join(s[2].strip() for s in segs)[:160], flush=True)
