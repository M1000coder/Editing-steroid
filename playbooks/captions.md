# Captions — the video must work muted

## Format
- 1–3 words per card, word-synced, keyword in colour (1–2 keywords
  per line: names and numbers). Emphasizing everything emphasizes
  nothing.
- Black pill or thick outline (8–12px stroke), heavy type, readable
  at 540px wide in bright light. Verify the font licence for video.
- Safe zones: centre-low, above platform UI, clear of side buttons.
  Cross-platform: use the intersection of all safe areas.
- Huge drop text for one keyword: 2–4 words, ≈0.6s, inside safe zone.
- Ship a complete SRT alongside for accessibility (≤4–5 words/line).

## Timing truth
Timestamps come from real word-level ASR (faster-whisper / WhisperX /
whisper.cpp, all free) — never invented by dividing a line evenly.
Maintain a proper-noun dictionary (names, brands, places) applied to
every transcript pass. Never chunk across two sentences.

## This repo's tools
```bash
python3 tools/editsteroid.py srt-group subs.srt grouped.srt --max-words 3
python3 tools/editsteroid.py srt-to-ass grouped.srt caps.ass
python3 tools/editsteroid.py captions video.mp4 caps.ass captioned.mp4
python3 tools/editsteroid.py transcript-check script.txt final.srt
```
`srt-from-script` estimates timing from a script when no ASR exists —
label it an estimate and verify by ear before publishing.

## QC
Re-transcribe the FINAL render, diff against the script
(`transcript-check` similarity + sentinel words: hook, names, CTA).
Watch fully muted on a phone. Caption errors kill trust faster than
any visual flaw.
