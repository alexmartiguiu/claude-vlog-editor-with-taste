"""Step 1 — list the footage:  python ingest.py <folder with clips and photos>
Writes work/inventory.json (date, length, size, orientation, HDR, loudness) and a 16 kHz wav per clip.
Original files are only read, never moved or changed. Run it again when new clips arrive: known files are skipped."""
import concurrent.futures as cf, datetime, sys
from pathlib import Path
from vlogkit import load, loudness, probe, project, run, save

VID, PIC = {'.mov', '.mp4', '.m4v', '.mkv', '.avi', '.mts', '.webm'}, {'.jpg', '.jpeg', '.png', '.heic', '.webp'}
if len(sys.argv) != 2: sys.exit(__doc__)
P, raw = project(), Path(sys.argv[1]).expanduser().resolve()
if not raw.is_dir(): sys.exit(f'No such folder: {raw}')
inv = load(P / 'work/inventory.json', [])
known, ids = {d['raw'] for d in inv}, {d['id'] for d in inv}


def new_id(f):                       # two cameras can both have an IMG_0001
    base = ''.join(c if c.isalnum() or c in '-_' else '_' for c in f.stem); i, n = base, 2
    while i in ids: i, n = f'{base}_{n}', n + 1
    ids.add(i); return i


def photo_date(f):
    try:
        from PIL import Image
        if f.suffix.lower() == '.heic':
            import pillow_heif; pillow_heif.register_heif_opener()
        e = Image.open(f).getexif(); s = e.get_ifd(0x8769).get(36867) or e.get(306)
        return datetime.datetime.strptime(s, '%Y:%m:%d %H:%M:%S').isoformat() if s else None
    except Exception: return None


def describe(f, i):
    mtime = datetime.datetime.fromtimestamp(f.stat().st_mtime).astimezone().isoformat(timespec='seconds')
    if f.suffix.lower() in PIC: return dict(id=i, raw=str(f), type='image', created=photo_date(f) or mtime)
    j = probe(f); tags = j['format'].get('tags', {})
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    has_audio = any(s['codec_type'] == 'audio' for s in j['streams'])
    rot = next((sd['rotation'] for sd in v.get('side_data_list', []) if 'rotation' in sd), 0)
    d = dict(id=i, raw=str(f), type='video', created=tags.get('com.apple.quicktime.creationdate') or tags.get('creation_time') or mtime,
             dur=round(float(j['format']['duration']), 3), w=v['width'], h=v['height'], rotation=rot, fps=v['avg_frame_rate'],
             hdr=v.get('color_transfer') in ('arib-std-b67', 'smpte2084'), audio=has_audio, lufs=None)
    if has_audio:
        wav = P / f'work/audio/{i}.wav'; wav.parent.mkdir(parents=True, exist_ok=True)
        run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vn', '-ac', '1', '-ar', '16000', wav])
        try: d['lufs'] = float(loudness(wav)['input_i'])
        except ValueError: pass
        if d['lufs'] == float('-inf'): d['lufs'] = None
    return d


todo = [(f, new_id(f)) for f in sorted(raw.rglob('*')) if f.is_file() and not f.name.startswith('.')
        and f.suffix.lower() in VID | PIC and str(f) not in known]
with cf.ThreadPoolExecutor(6) as ex:
    jobs = {ex.submit(describe, f, i): f for f, i in todo}
    for job in cf.as_completed(jobs):
        try: inv.append(job.result())
        except Exception as e: print(f'SKIPPED {jobs[job].name}: {e}')
inv.sort(key=lambda d: d['created']); save(P / 'work/inventory.json', inv)
for d in inv:
    print(d['created'][:16], f"{d['id']:<22}", d['type'] if d['type'] == 'image' else
          f"{d['dur']:7.1f}s {d['w']}x{d['h']} rot={d['rotation']:<4} {'HDR' if d['hdr'] else 'SDR'} {d['lufs'] if d['lufs'] is not None else 'no sound'}")
print(f'{len(todo)} new file(s), {len(inv)} in total')
