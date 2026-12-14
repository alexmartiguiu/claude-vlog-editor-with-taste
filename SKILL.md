---
name: vlog-editor
description: Edit a vlog, travel or talking-to-camera video from raw phone or camera clips, using Remotion. Use when the person has a folder of clips and wants them watched, cut, subtitled, set to music, or wants photos, text or cards to appear when they are mentioned. Also for changing or exporting an edit made with this skill.
---

# Vlog editor

You edit by writing a short text file (`edl.py`) that says what is shown, when. Scripts do the measuring, Remotion draws it.
`GUIDE.md` in this folder explains the craft and every option. Read sections 1 to 6 before a first edit, the others when you reach them.

`SKILL` below = the folder of this file. Run scripts with the person's Python, from inside the project folder.

## Rules that always apply

1. **The style is the person's, not yours.** Ask first (step 1), write it down, follow it. Where they have no preference, use the "better" column of GUIDE section 2.
2. **Ask before anything leaves the computer.** Cloud analysis needs a clear yes for this footage, after they saw what is sent. A key lying around in the environment is not a yes. Never print, save or commit a key.
3. **Never move, change or delete original footage.**
4. **Do not drop content on your own.** If you think something should go, list it and ask. Keep a copy of `edl.py` before big changes.
5. **Do not invent** recipes, prices, names, places or facts. If they say "here is the photo" and there is none, ask for it.
6. **No final render until they say the edit is finished.** Show stills, Studio or a small preview.
7. **Look before you place.** You cannot guess where a face is. Check the frame, place, check the result.
8. **Say what you did not check.** You cannot hear the mix: describe levels as measured, and ask them to listen.

## Steps

**0. Setup (once).** Needs Python 3.10+, Node 18+, ffmpeg. `pip install -r SKILL/requirements.txt` (a virtual environment is best), then
`python SKILL/scripts/new_project.py <folder>`.

**1. Style brief.** Read the project's `STYLE.md`. If it is empty, interview the person (a few questions at a time, with examples to choose from), fill it in, and translate it into `style.json` (GUIDE section 1).

**2. Prepare.** `ingest.py <footage>` → `proxies.py` → `transcribe.py`. Fill `work/context.md` with who, where, when.

**3. Watch.** Pick with the person:
- *Local:* `frames.py` makes one contact sheet per clip. Read the images together with the transcript. (Images you open are seen by Claude, like anything else in the chat. Say so.)
- *Their own API key:* run `analyze.py` without flags, show them the summary it prints, and only after a yes run it with `--i-agree`.

**4. Fix the words.** Read `digest.py`. Correct misheard names in `work/corrections.json`, then `align.py`.

**5. Plan.** Propose the order in a short list: what each part is, its length, what you would leave out and why, and which images they announced but you do not have. Agree on it.

**6. Edit.** Write `edl.py`, run `build.py`, read every `WARNING` and `CUT` line. With music: `beats.py` first.

**7. Check.** Go through the table in GUIDE section 2 and fix what falls in the "weak" column, unless `STYLE.md` asks for it. Then `render.py stills <seconds…>` at every overlay, every cut you are unsure of, the first and the last second. Open the images. Fix. Then let them watch: `npm run studio` in `remotion/`, or `render.py preview`.

**8. Change.** One correction usually applies to every similar moment: fix them all, and add the rule to `STYLE.md`. Reactions count too: "too much" or "I love this" is a rule waiting to be written.

**9. Export.** After their yes: `render.py final --approved`. Give them `out/final.mp4`, `work/subtitles.srt`, and the credits the music licences ask for.

## The edit file at a glance

```python
TIMELINE = [
    CLIP('IMG_0001', 0, 4, 'music', label='morning'),               # scenery: muted, music up
    CLIP('IMG_0002', 1.2, 24, cut=['you know what I mean'], overlays=[ # talking: voice, subtitles, silences removed
        IMG('map.jpg', at='here is the map', pos='top-right', width=30),
        VIDEO('IMG_0007', 3, at='the waterfall', hold=4),           # voice goes on, picture shows something else
    ]),
]
MUSIC_CUES = [MUSIC('song', start='morning')]                       # goes down under voices and up again by itself
```
