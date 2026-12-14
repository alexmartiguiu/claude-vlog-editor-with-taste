"""Step 7 — check and export:
    python render.py stills 12.5 40 61       exact frames of the edit (seconds) → out/stills/. Fast: use it after every change
    python render.py preview [--from 0 --to 60]   small, quick video → out/preview.mp4
    python render.py final --approved        full quality. Slow: only when the person said the edit is finished
The final is rendered in pieces (an interrupted run continues where it stopped), joined, and set to a standard loudness."""
import argparse, hashlib, json, os, shutil, subprocess, sys
from vlogkit import load, loudness, probe, project, run

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('what', choices=['stills', 'preview', 'final']); ap.add_argument('times', type=float, nargs='*'); ap.add_argument('--approved', action='store_true')
ap.add_argument('--from', dest='a', type=float, default=0); ap.add_argument('--to', dest='b', type=float); ap.add_argument('--piece', type=float, default=120, help='seconds per piece'); A = ap.parse_args()
P = project(); R, OUT = P / 'remotion', P / 'out'; OUT.mkdir(exist_ok=True); T = load(R / 'src/timeline.json'); FPS, N = T['fps'], T['durationInFrames']; NPX = shutil.which('npx') or 'npx'


def bundle():                          # link the media instead of copying gigabytes of it into the bundle
    b, empty = P / 'work/bundle', P / 'work/empty'; shutil.rmtree(b, ignore_errors=True); empty.mkdir(parents=True, exist_ok=True)
    run([NPX, 'remotion', 'bundle', 'src/index.ts', f'--public-dir={empty}', f'--out-dir={b}', '--log=error'], cwd=R)
    for f in (R / 'public').rglob('*'):
        if f.is_file():
            d = b / 'public' / f.relative_to(R / 'public'); d.parent.mkdir(parents=True, exist_ok=True)
            try: os.link(f, d)
            except OSError: shutil.copy2(f, d)
    return b


def remotion(*args):
    r = subprocess.run([NPX, 'remotion', *map(str, args)], cwd=R)
    if r.returncode: sys.exit(f'Remotion stopped with an error ({r.returncode})')


if A.what == 'final' and not A.approved: sys.exit('The final render is slow. Ask the person whether the edit is finished, then add --approved.')
B = bundle()
if A.what == 'stills':
    (OUT / 'stills').mkdir(exist_ok=True)
    for t in A.times or sys.exit('Give at least one time in seconds'):
        f = OUT / f'stills/{t:08.2f}.jpg'; remotion('still', B, 'Vlog', f, f'--frame={min(N - 1, round(t * FPS))}', '--image-format=jpeg', '--log=error'); print(f)
elif A.what == 'preview':
    f = OUT / 'preview.mp4'; last = min(N, round(A.b * FPS) if A.b else N) - 1
    remotion('render', B, 'Vlog', f, f'--frames={round(A.a * FPS)}-{last}', '--scale=0.5', '--crf=26', '--log=error'); print(f)
else:
    free, need = shutil.disk_usage(P).free / 1e9, N / FPS / 60 * 1.2 + 3
    if free < need: sys.exit(f'Only {free:.0f} GB free; this render needs roughly {need:.0f} GB. Free some space (caches first, never original footage).')
    h = hashlib.sha1(json.dumps(T, sort_keys=True).encode())
    for f in sorted((R / 'src').glob('*.ts*')): h.update(f.read_bytes())
    for f in sorted((R / 'public').rglob('*')): h.update(f'{f}{f.stat().st_size}'.encode())
    D = OUT / f'pieces_{h.hexdigest()[:10]}'; D.mkdir(exist_ok=True); step, files = round(A.piece * FPS), []
    for a in range(0, N, step):
        f = D / f'{a:07d}.mkv'; files.append(f)
        if f.exists(): continue
        print(f'piece {a // step + 1} of {-(-N // step)}', flush=True); tmp = D / 'tmp.mkv'
        remotion('render', B, 'Vlog', tmp, f'--frames={a}-{min(N, a + step) - 1}', '--codec=h264-mkv', '--audio-codec=pcm-16', '--crf=17', '--log=error'); tmp.replace(f)      # uncompressed audio: no clicks where pieces meet
    (D / 'list.txt').write_text(''.join(f"file '{f.name}'\n" for f in files)); joined = D / 'joined.mkv'; run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', D / 'list.txt', '-c', 'copy', joined])
    tgt = f"I={T['style']['audio']['master_lufs']}:TP=-1.5:LRA=11"; m = loudness(joined, tgt); final = OUT / 'final.mp4'
    af = f"loudnorm={tgt}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=192000,alimiter=limit=0.75:level=false,aresample=48000"
    run(['ffmpeg', '-v', 'error', '-y', '-i', joined, '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', final])
    d, l = float(probe(final)['format']['duration']), loudness(final)
    if abs(d - N / FPS) > .2: sys.exit(f'Check this: the file lasts {d:.1f}s but the edit lasts {N / FPS:.1f}s')
    shutil.rmtree(D); print(f"{final}\n{d / 60:.1f} min · {final.stat().st_size / 1e6:.0f} MB · {l['input_i']} LUFS, peak {l['input_tp']} dB")
shutil.rmtree(B, ignore_errors=True)
