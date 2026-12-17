# Editing Steroid 💉🎬

**One file. Any AI. Pro video editing in 3 clicks — 100% free.**

![Editing Steroid — 9:16 video timeline with word-by-word captions, SFX markers and a QC READY badge](assets/hero.svg)

**Problem:** Pro short-form editing usually means paid tools, and a plain AI edit skips the hook, caption timing and final checks.
**Result:** A free skill, playbooks and local code that enforce a hook in frame 1, word-by-word captions, SFX on the exact frame, and a QC gate before delivery.
**Try it:** Give [`skill/SKILL.md`](skill/SKILL.md) to your AI, paste the TAC prompt from [`prompts/TAC_PROMPT.txt`](prompts/TAC_PROMPT.txt), then describe your video.

Give this pack to Claude, ChatGPT, Gemini, Muse, DeepSeek, Grok,
Copilot, Mistral, Qwen, Perplexity or a local model, and it edits
like a short-form pro: hook + proof in frame 1, word-synced captions,
silence-free voice in long natural blocks, expert SFX placed on the
exact frame, motion design as code, and a QC gate that re-transcribes
the final render before delivery. No paid tool required, ever.

> "Steroid" is a metaphor for performance. This pack contains
> instructions and free local code. It does not train a model, clone
> a voice, or unlock any paid plan.

## Start in 3 clicks (beginner-proof)

1. Download this repo (green **Code** button → **Download ZIP**), unzip.
2. Give your AI **one file**: `skill/SKILL.md` (upload it, or paste it).
3. Paste the TAC prompt from `prompts/TAC_PROMPT.txt`, describe your video.

The AI guides you one step at a time, in simple words, shows a
storyboard before rendering, and never asks for a password, code or
card. Full guide: [START_HERE.md](START_HERE.md) ·
Per-AI install: [INSTALL_BY_AI.md](INSTALL_BY_AI.md)

## One-click editing (free local code)

`tools/editsteroid.py` — Python standard library + FFmpeg, MIT,
offline, no watermark, no telemetry:

```bash
# THE one click: silence-cut -> vertical -> hook title -> captions
# -> music ducked under voice -> loudnorm -> QC verdict
python3 tools/editsteroid.py auto input.mp4 final.mp4 --srt subs.srt --title "WATCH THIS"

python3 tools/editsteroid.py qc final.mp4            # READY / FIX report
python3 tools/editsteroid.py voice-polish raw.mp4 clean.mp4
python3 tools/editsteroid.py sfx pop.wav --kind pop  # licence-free SFX
python3 tools/editsteroid.py sfx-place v.mp4 pop.wav out.mp4 --at 1.20
python3 tools/editsteroid.py duck v.mp4 music.mp3 out.mp4
python3 tools/editsteroid.py format master.mp4 yt.mp4 --preset youtube
python3 tools/editsteroid.py storyboard script.txt storyboard.json
python3 tools/editsteroid.py transcript-check script.txt final.srt
```

30 commands: probe, auto, silence-cut, vertical, format, loudnorm,
denoise, voice-polish, duck, sfx, sfx-place, speed, stabilize,
punch-zoom, pip, hook-title, cover, captions, srt-group,
srt-from-script, srt-to-ass, transcript-check, scenes, qc,
hook-check, contact-sheet, storyboard, concat, trim, gif.

## What it makes your AI do

- **Hook first**: frame 1 = promise + proof, staggered motion/sound/
  caption, readable muted in 1 second. No logo intro, no "hey guys".
- **One idea per shot**, new visual element every 2–4s synced to the
  word, pattern interrupt every 3–5s, honest re-hook at 40–50%.
- **Captions that carry the video muted**: 1–3 words per card,
  keyword in colour, real word-level timestamps, safe zones.
- **Voice with zero dead air**: long continuous blocks, soft joins,
  no abrupt cuts; choppiness comes from segment count, not the voice.
- **Expert sound**: one discreet SFX per element, onset exactly on
  the appearance frame, tiered levels, music ducked or absent,
  -14 LUFS, mono phone check.
- **Storyboard before render**, validated by you; editable handoff
  (script, storyboard, stems, SRT, licence list), never baked-only.
- **QC gate**: re-transcription diff, contact sheet looked at,
  loudness/black/freeze/silence measured, fresh verifier with veto.

## The free stack it combines (licences checked 2026-12-16)

| Job | Free tool | Licence |
|---|---|---|
| Cut / convert / mix / burn captions | FFmpeg | LGPL/GPL by build |
| Silence cutting | auto-editor | Unlicense |
| Word-level captions | faster-whisper / WhisperX / whisper.cpp | MIT / BSD-2 / MIT |
| Scene detection | PySceneDetect | BSD-3 |
| Motion design as code | HyperFrames · Motion Canvas · Manim | Apache-2.0 · MIT · MIT |
| Timeline editors | Kdenlive · Shotcut · LosslessCut | GPL |
| 3D / capture | Blender · OBS Studio | GPL |
| Free assets | Pexels · Pixabay · Openverse CC0 · Freesound | per file |

Full map with links, traps and paid-tool free equivalents:
[TOOLS_MAP.md](TOOLS_MAP.md). Watch out: Remotion is free only for
individuals/teams up to 3; some TTS voices and model weights have
non-commercial licences — always check the exact file you ship.

## Playbooks

[Hooks & retention](playbooks/hooks-retention.md) ·
[Storytelling](playbooks/storytelling.md) ·
[Captions](playbooks/captions.md) ·
[Voice & sound / SFX](playbooks/voice-sound.md) ·
[Motion design](playbooks/motion-design.md) ·
[Formats & platforms](playbooks/formats-platforms.md) ·
[Export & QC](playbooks/export-qc.md) ·
[Analytics loop](playbooks/analytics-retention.md) ·
[Copyright-safe assets](playbooks/copyright-safe.md)

## Honest limits

Instructions + method + local code, not model training. A small free
model with this pack edits far above its weight on guided tasks; it
does not become a frontier model, and quotas/menus stay those of
your service. Style inspiration from creators is fine; copying their
footage, music, text or voice identity is not. Numbers in the
playbooks are starting thresholds — validate against your own
retention data.

## Licence

MIT — see [LICENSE](LICENSE). Use it, remix it, ship it. Keep it free.
