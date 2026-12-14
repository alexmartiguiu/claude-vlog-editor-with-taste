# The edit. Order = what the viewer sees. Times = seconds in the original clip. Words for `at` = what is being said.
# Build:  python <skill>/scripts/build.py      See GUIDE.md in the skill for every option.
from vlogkit import CLIP, IMG, TEXT, CARD, VIDEO, GRID, CUSTOM, SOUND, MUSIC

TIMELINE = [
    # CLIP('IMG_0001', 0.0, 4.0, 'music', label='start'),
    # CLIP('IMG_0002', 1.2, 24.0, cut=[(9.1, 12.4)], overlays=[
    #     IMG('photo.jpg', at='here is the photo', pos='top-right', width=30),
    # ]),
]

MUSIC_CUES = [
    # MUSIC('song', start='start'),
]

# (pattern, replacement) applied to every subtitle: names and words that are always misheard
FIXES = []
