# How to edit a vlog with Claude

A method for turning a folder of raw clips into a finished video by talking to an AI. It covers the technique: understanding the
footage, cutting, placing things on screen, mixing music and voice, exporting. It also says what tends to look good and what does not. The final look is yours.

Numbers are starting points that work, not rules. Change them in `style.json`.

1. [Decide the style first](#1-decide-the-style-first)
2. [What good looks like](#2-what-good-looks-like)
3. [Let Claude understand the footage](#3-let-claude-understand-the-footage)
4. [Build the story](#4-build-the-story)
5. [Cut people talking](#5-cut-people-talking)
6. [Show things when they are mentioned](#6-show-things-when-they-are-mentioned)
7. [Scenery and music-only parts](#7-scenery-and-music-only-parts)
8. [Music up, music down](#8-music-up-music-down)
9. [Voices and sound](#9-voices-and-sound)
10. [Subtitles](#10-subtitles)
11. [Picture](#11-picture)
12. [Review and export](#12-review-and-export)
13. [Working well with Claude](#13-working-well-with-claude)
14. [When something looks wrong](#14-when-something-looks-wrong)

## The idea

Claude cannot watch a video the way you do, and it cannot drag clips around in an editor. It is very good at reading and at writing code. So:

1. Turn the footage into things Claude can read: words with exact times, still frames, descriptions.
2. Write the edit as a text file: "show this clip from second 4 to 19, and the map when they say *here is the map*".
3. Let code do the exact work and [Remotion](https://remotion.dev) draw the result.

You watch, you say what is wrong in normal words, Claude changes a line. Nothing is ever baked in until the final export.

```
raw clips → working copies → words + times ─┐
                           → what is seen  ─┼→ the edit (edl.py) → timeline → Studio → final.mp4
your style (STYLE.md, style.json) ──────────┘        ↑                          │
                                                     └──── your corrections ────┘
```

---

## 1. Decide the style first

Most rounds of corrections come from taste that nobody said out loud. Ten minutes of questions save hours. Fill in `STYLE.md`:

| Ask | Why it matters | Where it goes |
|---|---|---|
| Who watches it, and where? | decides length, format, pace | `width`, `height` |
| Which 1–3 videos do you like, and what about them? | one example says more than ten adjectives | `STYLE.md` |
| Subtitles: none, same language, translated, two at once? Which look? | on screen all the time | `subtitles` |
| How should information appear: plain text, cards, photos, realistic screenshots? | the most corrected thing of all | `overlays` |
| Should things enter with movement? With a sound? | easy to overdo | `enter`, `sound` |
| How tight is the pace? Are pauses part of the charm? | sets the silence threshold | `cutting` |
| Which music, how loud, with or without singing? | sets the mood more than the pictures do | `audio` |
| What must never be shown? | people, addresses, screens, names | `STYLE.md` |

Choose between two or three concrete examples instead of describing. If you are unsure, build one minute and react to it.
Write every later correction in `STYLE.md` too. The second video then starts where the first one ended.

## 2. What good looks like

The technique makes the video possible. Taste decides whether people keep watching. These are starting points learned from a lot of corrections. They are not laws: if `STYLE.md` says otherwise, `STYLE.md` wins. The same page as sketches: [docs/TASTE.pdf](docs/TASTE.pdf).

| | Weak | Better | Why |
|---|---|---|---|
| **Fonts** | a new font for every title and label | one typeface for all your own text | it looks like one film, not a template |
| **Information** | a paragraph on screen | one fact, two short lines at most | people read it while listening |
| **Position** | in the middle, over the person | in the empty space, never on a face | the person is what they came for |
| **Subtitles** | words that jump, spin and change size | plain, steady, easy to read | they are on screen the whole time |
| **Showing a source** | an invented screenshot that is almost right | the real one, or plain text | people notice a fake at once |
| **Pop-ups** | one every few seconds, all alike | only when it adds something | the tenth one is invisible |
| **Big moments** | a huge title announces the surprise | the person says it | their face and voice do it better |
| **Scenery, when** | dropped into the middle of a conversation | when the talk ends, or the place changes | it should feel like a breath, not an interruption |
| **Scenery, which** | everything filmed on the way | the two or three best views, none alike | the weakest shot sets the level |
| **Slow parts** | played faster | made shorter | speed looks like impatience. A time-lapse on purpose is different |
| **Zooms** | in and out, to add energy | slowly, towards something worth seeing | movement says "look here" |
| **Songs** | many, switched suddenly | few, overlapping, or a pause between chapters | every change pulls people out |
| **People** | "his wife", unchecked facts, unkind moments | their own name, facts checked, nothing that would embarrass them | they have to live with the video |

**How to use this.** Claude checks the edit against the table before showing it. When unsure, do less: it is easier to add one thing than to find the one too many.

**How it becomes yours.** Watch, and react in plain words: "too much", "this feels cheap", "I love this bit". Claude turns the reaction into a rule in `STYLE.md`, applies it to every similar moment, and starts the next video from there. After two or three videos that file is your taste, written down.

## 3. Let Claude understand the footage

### Words
Whisper runs on your computer and gives **a time for every word**. Everything else depends on this: clean cuts, subtitles, images that appear on the right word.

- Do not force a language if people switch. The wrong setting produces confident nonsense.
- It mishears names, places and slang, and it invents phrases such as "Thank you." over silence or noise. Read it once and fix it in `work/corrections.json`. The times are kept.

### Pictures
Two ways, and you choose:

| | Contact sheets (local) | Cloud video model (your key) |
|---|---|---|
| How | Claude looks at a page of small frames per clip | a model gets a few frames, the audio and the transcript, and returns notes |
| Good for | up to a few dozen clips | many clips, several people talking, tone and music in the clip |
| Cost | your normal Claude usage | billed to your key |
| Sent to | Claude | Claude and the provider |

**Never upload someone's clips just because a key is available.** Faces and voices are in there. `analyze.py` first prints what would be sent and stops. It only continues with `--i-agree`, which Claude adds after you say yes. If other people appear in the clips, think about them too.

To keep cost and risk low: send frames every two seconds or so instead of the video, make them small (448 px wide is enough), cap the length of the answer, save every answer so nothing is paid for twice, and try two clips before sending all.

### What to look for
For each clip: what happens, is it talk or scenery, the usable part (the first and last second are often the camera being lowered), the best moment, and **cues**. Cues are things said to the editor or the audience that ask for an action:

- "I'll put the recipe here", often while pointing at an empty corner
- "let me say that again": use the later take
- "cut this", "this will be fast"
- names, places, prices and numbers worth showing

## 4. Build the story

- **Sort by the time of filming**, then decide. Chronological is the safe default, with the strongest moment near the end.
- **Plan before cutting.** One line per part: what it is, how long, what it leads to. Agree on it, then edit.
- **Every part needs a reason**: it tells something, shows something or changes the mood.
- **Keep the setup of a joke.** If a line only makes sense because of the one before, they stay or go together.
- **Do not show the same shot twice.** The builder warns you.
- **Opening:** a teaser of the best moments, a title, or straight into the first scene. All work. Pick one on purpose.

## 5. Cut people talking

```python
CLIP('IMG_0012', 2.0, 41.5, cut=['as I was saying', (18.2, 21.0)])
```

- **Silences** longer than `max_silence` (0.8 s) are removed. 0.4–0.5 feels fast, 1.2 calm. Keep a little air: 0.2 s after a word, 0.12 s before the next one.
- **Cut between words, never inside one.** Cuts that land inside a word move to its edge. Give the words to remove instead of seconds whenever you can.
- **Repeats and stumbles:** keep the better version. Do one separate pass over the transcript looking only for these.
- **Read what is left out loud.** A cut can be technically clean and still break the sentence.
- **A cut inside one shot makes the picture jump.** That is normal in vlogs. To hide it, cover the cut with another shot (section 6).
- `tighten=False` keeps the pauses when they matter: a surprise, a view, an emotional moment.

Every `cut` is printed with the words it removes, so a mistake is easy to see.

## 6. Show things when they are mentioned

Someone says "here is the photo" and points at the top right. This is how it gets there.

**1. Find the moment.** Use the words, not a guessed second:
```python
IMG('map.jpg', at='here is the map', pos='top-right')
```
It stays correct even if you later cut something before it. Use `offset=0.3` or `-0.2` to nudge it: appearing exactly on the word, or just after, feels natural. Much earlier gives it away.

**2. Find the place.** Open the frame of that moment with a ruler on it:
```
python frames.py IMG_0012 --at 14.2
```
Where is the hand pointing? Where are the faces, now and for the next few seconds? Put it where the hand points, or in the emptiest corner. Give a name (`'top-right'`) or a position in percent: `pos=(62, 8)`.

**3. Choose the size and time.** A quarter to a third of the width is readable without taking over (`width=30`). Leave it as long as it takes to read it twice, usually 2 to 5 seconds. If people talk about it for long, show it full screen.

**4. Get the real thing.** `photo.py` turns phone photos upright and removes their GPS data. If the image does not exist, ask the person. Do not invent a recipe or a ticket. Images from the internet have owners: check the licence and credit it.

**5. Check it.** `render.py stills` at that second, then look. Is a face covered? Can you read it on a phone? Does it touch the subtitles?

### What you can place

| | Use it for |
|---|---|
| `IMG('a.jpg', at=…)` | photos, screenshots, maps |
| `TEXT('Lisbon, day 2', at=…)` | a name, a place, a translation, a short fact |
| `CARD('Title', 'text', at=…, src='a.jpg')` | a recipe, a definition, a recommendation |
| `VIDEO('IMG_0020', 3, at=…)` | another clip over the voice, full screen or small (`pos='top-left', width=28`) |
| `GRID([('A', 0), ('B', 2)], at=…)` | two to nine clips at once |
| `CUSTOM('Arrow', at=…, x=60, y=40)` | anything you draw yourself in `remotion/src/custom.tsx` |
| `SOUND('click', at=…)` | a sound alone |

Looks (colours, corners, shadow, font) live in `style.json`, so one change updates every overlay. How something enters is `enter='cut'`, `'fade'`, `'pop'` or `'slide'`, with or without `sound='…'`. Pick one way and use it throughout. Mixed effects look accidental.

### Cover a cut, or show what is being described
`VIDEO(…, pos='full')` keeps the voice and swaps the picture. It is the most useful trick in this guide: it hides jumps, and it shows the waterfall while someone talks about the waterfall.

### Things that move with the story
For a route on a map, a counter or a growing chart, make a component in `custom.tsx`. Clips from phones carry the time and often the position, so a dot can follow the real route. If you show a map, credit its source.

## 7. Scenery and music-only parts

```python
CLIP('IMG_0031', 5.0, 8.5, 'music')       # clip muted, music up
CLIP('IMG_0032', 0.0, 6.0, 'ambient')     # waves, street, market: natural sound stays
```

- Give it a job: a change of place or time, a breath after a long talk.
- Use the **best few seconds** of each shot, usually 2 to 5. Vary wide, medium and close.
- With `beats.py`, music-only shots end on a beat. Not every beat needs a cut.
- To land a reveal on the moment the song opens up: `MUSIC('song', sync=('summit', 'drop'))`, where `'summit'` is the label of a clip.
- Keep movement going the same way between neighbouring shots, and avoid two nearly identical ones in a row.

## 8. Music up, music down

The music follows the edit by itself. With the default settings:

| Moment | Level | Change |
|---|---|---|
| Someone talks | about 0.10 | goes down over about 1.5 s, starting just before the first word |
| Only pictures | about 0.55 | rises over 0.7 s and arrives exactly on the cut |
| Natural sound | about 0.25 | |
| One song to the next | | both overlap for 2.5 s |
| New chapter | | the old song fades out, silence, the new one fades in: `after_silence=True` |

- **Going down should be slow, going up can be quick.** A sudden drop is what makes music sound "edited".
- Under speech the music should be felt rather than followed. If you notice the melody, it is too loud. Check on a phone speaker and with headphones.
- **Singing fights with talking.** Put an instrumental version next to the song, named `song_inst.mp3`. It plays under voices, and the full song plays when nobody talks. [Demucs](https://github.com/adefossez/demucs) can make one from a song you have the rights to.
- Change songs where the story changes, not at random. Fewer songs usually sound better than many.
- A song that is too short loops on a musical bar. If you can hear the loop, use a longer song.
- `start_at=42` skips a long intro. `under=` and `alone=` change the level of one song only, because some are recorded louder.
- **Rights:** use music you made, bought a licence for, or that is free to use with credit. "No copyright" in a title proves nothing. Keep the link and the licence text. A cover of a song also needs permission.

## 9. Voices and sound

- All clips are brought to about the same loudness (−20 LUFS) before editing, so nobody jumps out. Very quiet recordings are raised by at most 10 dB, because more only adds noise. If a voice was not recorded, no setting brings it back: use subtitles or a new recording.
- **Let sound cross the cut.** `carry=1` lets the last sentence run on over the next picture. `lead=0.8` lets the waves be heard before we see the sea. This makes hard cuts feel smooth.
- Every audio cut gets a tiny fade, or it clicks.
- `beep=[(12.1, 12.6)]` hides a word. Fix the subtitle too, with `FIXES`.
- Effects (`click`, `pop`, `ding`, `whoosh`) are included and off by default. Ask first: some people love them and some do not.
- The final file is set to −14 LUFS, a common level for online video.

## 10. Subtitles

Made from the corrected words, so they match the cuts. They are also saved as `work/subtitles.srt` to upload separately, which makes the video searchable and translatable.

- About 42 characters per line, up to 4.5 seconds. They break at pauses and at the end of sentences.
- Readable on anything: an outline or a box behind the text. Look at the brightest frame of the video.
- Keep the words as spoken. Put recurring mistakes in `FIXES`.
- Two languages: set `second_language` to true. The builder lists what is missing in `work/to_translate.json`. Translate it into `work/translations.json`.
- No subtitles on muted clips. Keep the bottom of the picture free.

## 11. Picture

- **HDR:** many phones film in HDR. A plain conversion turns grey and pale. `proxies.py` detects it and converts it properly.
- **Upside down or sideways:** phones get it wrong when filming the floor or the sky. Look at the contact sheet, then use `rotate=180`.
- **Vertical clips in a horizontal video:** crop to fill (`'crop'`), blurred sides (`'blur'`) or black sides (`'fit'`). When cropping, choose what stays with `focus=(50, 30)`, in percent from the top left.
- **Slow zoom:** `zoom=(1, 1.08)` gives life to a still shot. Subtle is enough.
- **Speed:** `speed=8` for a time-lapse, in `'music'` mode.
- **Transitions:** a hard cut is the normal one. Use `fade_out` and `fade_in` for a jump in time or the end.
- Render at the resolution you filmed in. Going higher adds file size, not detail.

## 12. Review and export

| | Speed | For |
|---|---|---|
| `render.py stills 12 40` | seconds | Claude checks its own work after each change |
| Studio (`npm run studio`) | live | you watch and scrub. It updates by itself |
| `render.py preview` | minutes | sending a small video to someone |
| `render.py final --approved` | long | once, when you are happy |

The final export is split into pieces and joined at the end. If it stops, run it again and it continues. It checks free space first, then the length and loudness of the result.

**Before exporting:** every overlay checked in a still · names spelled right · no private details in view · music credits ready · someone watched it from start to end, with sound.

## 13. Working well with Claude

**You**
- React while watching, with the time: "1:42 the map covers her face", "the part in the car is too long".
- Say why when you can. "Too slow" fixes one cut, "I want it calmer than this" fixes all of them.
- Say if a correction is for this moment or for always.

**Claude**
- Fixes every similar case, not only the one mentioned.
- Never removes content silently. It lists what it would cut and asks.
- Reads a vague request in the smallest sensible way, and says how it read it.
- Keeps the previous version, so "put it back" is easy.
- Checks with its own eyes before saying it is done, and says what it could not check. It cannot hear the mix, so you are the ears.

**A good first message**
> Use the vlog-editor skill on the clips in ~/Videos/lisbon. Ask me about the style first. Then show me your plan before you cut anything.

## 14. When something looks wrong

| You see | Usually |
|---|---|
| Grey, pale colours | an HDR clip converted without tone-mapping. Delete that working copy and run `proxies.py` again |
| `nobody says '…'` | the transcript has other words. The message shows what was heard |
| An image appears at the wrong second | the phrase is said twice. Use more words, or a narrower clip range |
| Subtitles over silence | invented by the speech model. Set that line to `""` in `work/corrections.json`, then `align.py` |
| Strange language in the transcript | a forced or wrongly detected language. Delete that transcript and run again, with or without `--language` |
| A word is cut off | its time is slightly wrong. Move the cut a little and add `exact=True` |
| Studio stutters | normal on long edits. Reload, lower the preview quality, or use `render.py preview` |
| The export stops, disk full | free space from working files, never from the originals. Then run it again |
| Music starts late | its synced moment is too early in the song for that scene. The builder says so |
