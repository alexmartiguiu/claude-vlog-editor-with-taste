"""Look at the footage (Claude reads the JPGs this writes):
    python frames.py                       one contact sheet per clip → work/sheets/<id>.jpg
    python frames.py CLIP --at 12.4 13.1   exact moments, with a % ruler for placing overlays → work/frames/"""
import argparse, concurrent.futures as cf
from PIL import Image, ImageDraw, ImageFont
from vlogkit import project, run, videos

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('clip', nargs='*'); ap.add_argument('--at', type=float, nargs='+'); ap.add_argument('--max', type=int, default=12); A = ap.parse_args()
P = project(); FR = P / 'work/frames'; FR.mkdir(parents=True, exist_ok=True)


def grab(i, t, width):
    out = FR / f'{i}_{t:08.2f}_{width}.jpg'
    if not out.exists(): run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', P / f'remotion/public/clips/{i}.mp4', '-frames:v', '1', '-vf', f'scale={width}:-2', '-q:v', '4', out])
    return out


def times(dur, n): return [round(0.1 + k * max(0, dur - 0.4) / max(1, n - 1), 2) for k in range(n)]


def sheet(d):
    out = P / f"work/sheets/{d['id']}.jpg"; out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists(): return out
    font, tiles = ImageFont.load_default(22), []
    for t in times(d['dur'], max(4, min(A.max, int(d['dur'] / 2) + 2))):
        im = Image.open(grab(d['id'], t, 448)).convert('RGB'); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 92, 30], fill='black'); dr.text((6, 2), f'{t:.1f}s', fill='white', font=font); tiles.append(im)
    w, h = tiles[0].size; cols = 4 if w >= h else 6
    s = Image.new('RGB', (w * cols, h * -(-len(tiles) // cols)))
    for k, im in enumerate(tiles): s.paste(im, (k % cols * w, k // cols * h))
    s.save(out, quality=82); return out


if __name__ == '__main__':
    vids = [d for d in videos(P) if not A.clip or d['id'] in A.clip]
    if A.at:
        font = ImageFont.load_default(20)
        for d in vids:
            for t in A.at:
                im = Image.open(grab(d['id'], t, 1280)).convert('RGB'); dr = ImageDraw.Draw(im); w, h = im.size
                for k in range(1, 10):
                    dr.line([w * k / 10, 0, w * k / 10, h], fill=(255, 255, 255), width=1); dr.line([0, h * k / 10, w, h * k / 10], fill=(255, 255, 255), width=1)
                    for xy in ((w * k / 10 + 4, 2), (4, h * k / 10 + 2)): dr.text(xy, f'{k}0%', fill='white', stroke_fill='black', stroke_width=2, font=font)
                out = FR / f"{d['id']}_{t:.2f}_ruler.jpg"; im.save(out, quality=88); print(out)
    else:
        with cf.ThreadPoolExecutor(6) as ex:
            for o in ex.map(sheet, vids): print(o)
