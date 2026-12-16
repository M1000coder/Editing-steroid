# Formats & platforms (verify current specs before publishing)

- TikTok / Reels / Shorts: 1080×1920, hook frame 1, captions in
  safe zones (avoid bottom description + right action rail),
  -14 LUFS, cover frame with 2–4 word title.
- YouTube long: 1920×1080, chapters, retention re-hooks every
  60–90s, end screen CTA, thumbnail readable at small size.
- Square 1080×1080 / portrait 1080×1350 for feeds.
One master, many exports:
```bash
python3 tools/editsteroid.py format master.mp4 tiktok.mp4 --preset tiktok
python3 tools/editsteroid.py format master.mp4 yt.mp4 --preset youtube --mode pad
python3 tools/editsteroid.py cover final.mp4 cover.jpg --at 0.5 --text "HOOK"
python3 tools/editsteroid.py gif final.mp4 teaser.gif
```
Blur-fill (default) never crops a face and never shows black bars;
crop only when the subject is centred and safe; pad for screen
recordings where every pixel matters. Deliver full resolution;
platforms recompress, previews lie.
