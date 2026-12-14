"""Step 2 — make working copies:  python proxies.py
Constant frame rate, normal (SDR) colour, voices brought to one level → remotion/public/clips/<id>.mp4
Phone HDR needs real tone-mapping or it looks grey and washed out: macOS uses Apple's avconvert, other systems ffmpeg + zscale."""
import concurrent.futures as cf, shutil, sys
from vlogkit import load, project, run, videos

P = project(); S = load(P / 'style.json'); FPS, BIG = S['fps'], max(S['width'], S['height'], 1920)
OUT, TMP = P / 'remotion/public/clips', P / 'work/tmp'; OUT.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
MAC = sys.platform == 'darwin' and shutil.which('avconvert')
ZSCALE = ' zscale ' in run(['ffmpeg', '-hide_banner', '-filters']).stdout
ENC = ['-c:v', 'h264_videotoolbox', '-b:v', '40M' if BIG > 1920 else '14M'] if sys.platform == 'darwin' else ['-c:v', 'libx264', '-crf', '18', '-preset', 'fast']


def go(d):
    out = OUT / f"{d['id']}.mp4"
    if out.exists(): return d['id'], 'already done'
    src, vf, mid = d['raw'], [], TMP / f"{d['id']}.mov"
    if d['hdr'] and MAC:
        run(['avconvert', '--preset', 'Preset3840x2160' if BIG > 1920 else 'Preset1920x1080', '--source', src, '--output', mid, '--replace']); src = mid
    elif d['hdr'] and ZSCALE:
        vf.append('zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv')
    elif d['hdr']:
        return d['id'], 'FAILED: HDR clip, but this ffmpeg has no zscale filter. Install a full ffmpeg build.'
    vf += [f"scale='if(gte(iw,ih),min(iw,{BIG}),-2)':'if(gte(iw,ih),-2,min(ih,{BIG}))'", f'fps={FPS}', 'format=yuv420p', 'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709']
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', ','.join(vf), *ENC, '-g', FPS, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
    if d['audio']:
        # very quiet clips are noise: do not pump them up by more than 10 dB
        gain = 0 if d['lufs'] is None or d['lufs'] < -60 else max(-10, min(10, S['audio']['clip_lufs'] - d['lufs']))
        cmd += ['-af', f'volume={gain:.1f}dB,alimiter=limit=0.9:level=false', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2']
    part = OUT / f"{d['id']}.part.mp4"
    run(cmd + ['-movflags', '+faststart', part]); part.replace(out); mid.unlink(missing_ok=True)
    return d['id'], 'ok'


def safe(d):
    try: return go(d)
    except RuntimeError as e: return d['id'], f'FAILED: {e}'


with cf.ThreadPoolExecutor(3) as ex: res = list(ex.map(safe, videos(P)))
for r in res: print(*r)
sys.exit(any(m.startswith('FAILED') for _, m in res))
