"""Read everything known about the clips, in the order they were filmed:  python digest.py [clip ...]"""
import sys
from vlogkit import load, project

P = project()
for d in load(P / 'work/inventory.json', []):
    if sys.argv[1:] and d['id'] not in sys.argv[1:]: continue
    if d['type'] == 'image': print(f"\n## {d['id']}  {d['created'][:16]}  PHOTO"); continue
    a = load(P / f"work/analysis/{d['id']}.json", {}); tr = load(P / f"work/transcripts/{d['id']}.json", {'segments': []}); fix = load(P / 'work/corrections.json', {}).get(d['id'], {})
    print(f"\n## {d['id']}  {d['created'][:16]}  {d['dur']:.1f}s  {a.get('kind', '')}  quality={a.get('quality', '?')} interest={a.get('interest', '?')} usable={a.get('usable', '?')}")
    if a.get('summary'): print('  ', a['summary'])
    by = {int(s['id']): s for s in a.get('segments', [])}
    for s in tr['segments']:
        x = by.get(s['id'], {}); text = fix.get(str(s['id']), x.get('text', s['text']))
        if text: print(f"   [{s['id']}] {s['s']:.1f}-{s['e']:.1f} {'(cut?) ' if x.get('keep') is False else ''}{x.get('speaker', '')}: {text}{'   <- maybe nobody is speaking' if s['no_speech'] > .5 else ''}")
    for c in a.get('cues', []): print(f"   CUE {c['s']}: {c['type']} — {c['what']} {c.get('points_to') or ''}")
    for m in a.get('best_moments', []): print(f"   BEST {m['s']}-{m['e']}: {m['why']}")
