# Export & QC gate — never deliver unverified

## Export
Vertical 1080×1920 full res (never a preview), H.264 + AAC 192k,
CRF ≈18, yuv420p, faststart, 60fps when motion is fast, loudness
≈-14 LUFS integrated, true peak ≤-1.5 dBTP. Keep editable sources
separate and indexed: script, storyboard JSON, voice stem, SFX stem,
captions SRT, asset licence list, build script.

## One-click + QC in this repo
```bash
python3 tools/editsteroid.py auto in.mp4 final.mp4 --srt subs.srt --title "HOOK"
python3 tools/editsteroid.py qc final.mp4
python3 tools/editsteroid.py contact-sheet final.mp4 sheet.jpg
python3 tools/editsteroid.py scenes final.mp4
```
`auto` = silence-cut → format → hook title → captions → duck music →
loudnorm → QC report. `qc` checks leading silence, long silences,
black/frozen segments, loudness, resolution, and returns READY/FIX.

## Numbered gate (report the score, max ≈3 passes then human call)
1. Re-transcribe final render, diff vs script, proper-noun dictionary,
   sentinel words (hook, names, CTA), clean ending.
2. Loudness/true peak measured; mono phone playback; no unintended
   gap above the style threshold.
3. Contact sheet 1 frame/2s actually LOOKED at; full-res key frames:
   hook, titles, proof, CTA, final frame; transition mid-frames.
4. Captions readable muted at phone size; SFX onset on appearance
   frames; join clicks/pause stats for narration.
5. Technical probe: duration, fps, codecs, faststart, sound present.
6. Fresh verifier with veto (human or separate agent) from frames +
   metrics, timecoded notes. The editor does not grade their own work.
7. Report tested / untested / unverifiable honestly. Never claim a
   sound was "heard" when it was only measured.
