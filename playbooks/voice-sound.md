# Voice & sound — expert SFX and voice, 100% free

## Voice: blocks, not phrases
Generate/record narration in long continuous blocks (whole argument
sections), never sentence by sentence. Reference measurement: an 82s
narration in 4 blocks (3 joins) replaced ~45 phrase segments; join
clicks fell >20× and pauses became natural (median 0.26s). Choppiness
comes from segment count, not from the voice.
- 20–40ms crossfades at unavoidable cuts; matched loudness; keep
  natural breaths. Never cut flush against a word. Never splice a
  sentence that was never said.
- Pace: presenter 150–175 wpm, no silence >0.25s in punchy shorts;
  energetic explainer up to ≈210–225 wpm if intelligibility holds.
- Style/pace/energy may follow a reference; NEVER clone a creator's
  exact voice identity, even if asked.
- Derush from a verbatim transcript (fluffs and false takes kept,
  timecoded). Transcribe speech groups separately: whole-file ASR
  merges repeated takes and hides false starts.

## Clean the voice you own
```bash
python3 tools/editsteroid.py voice-polish raw.mp4 clean.mp4
python3 tools/editsteroid.py denoise noisy.mp4 clean.mp4
python3 tools/editsteroid.py loudnorm clean.mp4 final.mp4   # -14 LUFS
```
Chain: rumble cut (80Hz) → FFT denoise → gentle compression →
presence EQ → loudnorm -14 LUFS, true peak ≤-1.5 dB. Check mono
phone playback; most viewers hear a phone speaker.

## SFX: one discreet sound per element
- Onset lands EXACTLY on the appearance frame; 50ms early reads as
  an error. Pre-trim head/tail silence from every sound.
- Tiered levels: element pops can sit extremely low (validated mix:
  SFX RMS ≈-52 dBFS vs voice ≈-17 dBFS); transition whoosh ≈-6 dB
  under voice; signature sound ≈-12 dB. Start discreet.
- Verify by comparing mix vs voice-only stem: +2 to +4 dB lift on
  the transient. Measuring the master alone misleads.
- SFX on its own stem; riser 1–1.5s cut dead at payoff; mute
  music/SFX 0.2–0.4s before a key line (voice stays).
- J/L-cuts: next voice starts ≈0.3s before the picture, or reverse.

## Free SFX without licence fear
Generated sounds are licence-free by construction:
```bash
python3 tools/editsteroid.py sfx pop.wav --kind pop
python3 tools/editsteroid.py sfx whoosh.wav --kind whoosh
python3 tools/editsteroid.py sfx-place video.mp4 pop.wav out.mp4 --at 1.20
```
Kinds: pop, click, ding, whoosh, riser, boom, swoosh-down.
Recorded libraries: Openverse (filter CC0), Pixabay, Freesound
(per-sound licence — check every file, credit CC-BY, exclude
non-commercial for commercial work). Keep 10–15 curated sounds with
licence + date recorded per sound.

## Music
Only with a licence covering your use; streaming tracks are never
embeddable. Duck under speech (sidechain ≈-8 dB, release long enough
to avoid pumping): `editsteroid.py duck video.mp4 music.mp3 out.mp4`.
Cut on hype beats only, never every beat. Silence under a strong
voice is a valid design — music is a choice, not a default.
