"""Prepare a photo to show on screen:  python photo.py <photo id from the inventory, or a file> [name]
Turns it upright, converts HEIC, drops its metadata (GPS included), limits the size → remotion/public/assets/<name>.jpg"""
import sys
from pathlib import Path
from PIL import Image, ImageOps
from vlogkit import load, project

if len(sys.argv) not in (2, 3): sys.exit(__doc__)
P = project(); src = next((d['raw'] for d in load(P / 'work/inventory.json', []) if d['id'] == sys.argv[1]), sys.argv[1])
if Path(src).suffix.lower() == '.heic': import pillow_heif; pillow_heif.register_heif_opener()
im = ImageOps.exif_transpose(Image.open(src)); png = im.mode in ('RGBA', 'LA', 'P') and 'A' in im.convert('RGBA').getbands() and im.convert('RGBA').getextrema()[3][0] < 255
name = sys.argv[2] if len(sys.argv) == 3 else Path(src).stem; out = P / f"remotion/public/assets/{name}.{'png' if png else 'jpg'}"
out.parent.mkdir(parents=True, exist_ok=True); im = im.convert('RGBA' if png else 'RGB'); im.thumbnail((2400, 2400)); im.save(out, quality=90)
print(f"{out.name}  {im.width}x{im.height}   → IMG('{out.name}', at='…')")
