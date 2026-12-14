# Claude vlog editor, with taste

Give Claude a folder of raw clips. It listens to them, looks at them, proposes a cut, and builds it with you: silences out,
music that steps back when someone talks, subtitles, and the photo appearing at the moment you say "here is the photo".

It edits by writing a short text file, so any change is one sentence away: "shorter", "move the map to the left", "put that clip back".

**The taste is yours.** Claude first asks how you want your video to look and sound, writes it down, and follows it. Where you have no
preference, it uses a short list of things that tend to look good, and it learns from every correction.

- **[The method in one picture](docs/ONEPAGER.pdf)** and **[what good looks like](docs/TASTE.pdf)**: two pages of sketches, also below
- **[GUIDE.md](GUIDE.md)**: the method explained. Useful even if you use other tools
- **SKILL.md, scripts/, template/**: the part Claude Code uses

## Install

You need [Claude Code](https://claude.com/claude-code), [ffmpeg](https://ffmpeg.org), Node 18+ and Python 3.10+.

```bash
git clone https://github.com/alexmartiguiu/claude-vlog-editor-with-taste.git ~/.claude/skills/vlog-editor
python3 -m venv ~/.claude/skills/vlog-editor/.venv
~/.claude/skills/vlog-editor/.venv/bin/pip install -r ~/.claude/skills/vlog-editor/requirements.txt
```

Then open Claude Code and say:

> Use the vlog-editor skill to edit the clips in ~/Videos/my-trip

Works best on a Mac. On Windows and Linux, clips filmed in HDR need an ffmpeg build that includes `zscale` (the script tells you if yours does not).

## What leaves your computer

| | |
|---|---|
| Speech to text | Nothing. It runs on your machine. It downloads a model the first time |
| Claude reading transcripts and still frames | Sent to Claude, as in any Claude conversation |
| Cloud video analysis (optional, off by default) | Small frames and speech audio go to the provider of **your** API key. Claude shows you the list and asks first. Your provider bills you |
| Original videos, GPS positions | Never sent |

Your key is read from the `GEMINI_API_KEY` environment variable. Do not write it in a file you share.

## Good to know

- **Music:** use songs you have the right to use, and keep the credits their licence asks for. None are included.
- **Remotion**, which draws the video, is free for individuals and small teams. Larger companies need a licence: see [remotion.dev/license](https://www.remotion.dev/license).
- The final export needs a few GB of free space and can take longer than the video itself.
- Licence: [MIT](LICENSE). Use it, change it, share it.

## In pictures

[![The method: clips, words and frames, the edit, watching, the film](docs/ONEPAGER.png)](docs/ONEPAGER.pdf)

[![What good looks like: thirteen weak and better pairs](docs/TASTE.png)](docs/TASTE.pdf)
