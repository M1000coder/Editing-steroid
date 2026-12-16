#!/usr/bin/env python3
"""EditSteroid v2: free, local, one-click video editing on FFmpeg.

Standard library only. FFmpeg/ffprobe installed separately
(https://ffmpeg.org). No network, no telemetry, no voice cloning,
no watermark. MIT licensed; see ../LICENSE.

One click:  python3 editsteroid.py auto input.mp4 final.mp4 --srt subs.srt
"""
import argparse, difflib, json, re, subprocess, sys, tempfile
from pathlib import Path

# ---------- core helpers ----------
def run(cmd, capture=False):
    print("+", " ".join(map(str, cmd)), file=sys.stderr)
    r = subprocess.run(cmd, text=True, capture_output=capture)
    if r.returncode and not capture:
        raise SystemExit(f"command failed ({r.returncode}): {cmd[0]}")
    return r

def probe(path):
    r = run(["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)], capture=True)
    return json.loads(r.stdout or "{}")

def duration(path):
    return float(probe(path)["format"]["duration"])

def has_audio(path):
    return any(s.get("codec_type") == "audio" for s in probe(path).get("streams", []))

def esc_filter_path(p):
    return str(p).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")

ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "medium",
       "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
AENC = ["-c:a", "aac", "-b:a", "192k"]

# ---------- silence ----------
def detect_silences(path, noise="-35dB", min_dur=0.35):
    r = run(["ffmpeg", "-i", str(path), "-af",
             f"silencedetect=noise={noise}:d={min_dur}", "-f", "null", "-"],
            capture=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [(s, ends[i] if i < len(ends) else None) for i, s in enumerate(starts)]

def keep_segments(total, silences, pad=0.08, min_keep=0.25):
    """Invert silences into keep-segments, padded so words are never clipped."""
    cuts = []
    for s, e in silences:
        e = total if e is None else e
        cuts.append((max(0.0, s + pad), min(total, e - pad)))
    keep, cur = [], 0.0
    for s, e in sorted(cuts):
        if s > cur:
            keep.append((cur, s))
        cur = max(cur, e)
    if cur < total:
        keep.append((cur, total))
    return [(s, e) for s, e in keep if e - s >= min_keep]

def silence_cut(src, dst, noise="-35dB", min_silence=0.35, pad=0.08):
    total = duration(src)
    keep = keep_segments(total, detect_silences(src, noise, min_silence), pad=pad)
    if not keep:
        raise SystemExit("nothing left after silence cut; lower --noise")
    if len(keep) == 1 and keep[0][0] < 0.05 and total - keep[0][1] < 0.05:
        run(["ffmpeg", "-y", "-i", src, "-c", "copy", dst]); return keep, total
    parts, labels = [], []
    for i, (s, e) in enumerate(keep):
        parts.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    graph = ";".join(parts) + ";" + "".join(labels) + \
            f"concat=n={len(keep)}:v=1:a=1[v][a]"
    run(["ffmpeg", "-y", "-i", src, "-filter_complex", graph,
         "-map", "[v]", "-map", "[a]"] + ENC + AENC + [dst])
    return keep, total

# ---------- format / framing ----------
PRESETS = {"tiktok": (1080, 1920), "shorts": (1080, 1920), "reels": (1080, 1920),
           "vertical": (1080, 1920), "square": (1080, 1080),
           "portrait": (1080, 1350), "youtube": (1920, 1080), "wide": (1920, 1080)}

def format_video(src, dst, width, height, fps=60, mode="blur"):
    if mode == "crop":
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
              f"crop={width}:{height},fps={fps},setsar=1")
    elif mode == "pad":
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
              f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,fps={fps},setsar=1")
    else:  # blur fill: never crops a face, never black bars
        vf = (f"split[a][b];[a]scale={width}:{height}:force_original_aspect_ratio=increase,"
              f"crop={width}:{height},gblur=sigma=40[bg];"
              f"[b]scale={width}:{height}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},setsar=1")
    run(["ffmpeg", "-y", "-i", src, "-vf", vf] + ENC + AENC + [dst])

def punch_zoom(src, dst, factor=1.25):
    """Constant punch-in (jump-cut energy without reframing surprises)."""
    vf = (f"crop=iw/{factor}:ih/{factor},scale=trunc(iw*{factor}/2)*2:"
          f"trunc(ih*{factor}/2)*2,setsar=1")
    run(["ffmpeg", "-y", "-i", src, "-vf", vf] + ENC + AENC + [dst])

def pip(main, overlay, dst, width_frac=0.32, corner="br", margin=36):
    pos = {"br": f"W-w-{margin}:H-h-{margin}", "bl": f"{margin}:H-h-{margin}",
           "tr": f"W-w-{margin}:{margin}", "tl": f"{margin}:{margin}"}[corner]
    fc = (f"[1:v]scale=trunc(iw*{width_frac}/2)*2:-2[ov];"
          f"[0:v][ov]overlay={pos}:shortest=1[v]")
    run(["ffmpeg", "-y", "-i", main, "-i", overlay, "-filter_complex", fc,
         "-map", "[v]", "-map", "0:a?"] + ENC + AENC + [dst])

def hook_title(src, dst, text, seconds=3.0, size=64):
    safe = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    vf = (f"drawtext=text='{safe}':fontsize={size}:fontcolor=white:"
          f"borderw=6:bordercolor=black:x=(w-text_w)/2:y=h*0.12:"
          f"enable='lt(t,{seconds})'")
    run(["ffmpeg", "-y", "-i", src, "-vf", vf] + ENC + AENC + [dst])

def cover(src, dst, at=0.5, text=None, size=72):
    vf = "scale=1080:-2"
    if text:
        safe = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        vf += (f",drawtext=text='{safe}':fontsize={size}:fontcolor=white:"
               f"borderw=8:bordercolor=black:x=(w-text_w)/2:y=h*0.10")
    run(["ffmpeg", "-y", "-ss", str(at), "-i", src, "-vf", vf,
         "-frames:v", "1", "-q:v", "2", dst])

# ---------- audio ----------
def loudnorm(src, dst, target=-14.0):
    """Two-pass loudnorm: measure, then correct linearly (no pumping)."""
    m = measure_loudness(src)
    if m.get("input_i") not in (None, "-inf"):
        af = (f"loudnorm=I={target}:TP=-1.5:LRA=11:"
              f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
              f"offset={m['target_offset']}:linear=true,aresample=48000")
    else:
        af = f"loudnorm=I={target}:TP=-1.5:LRA=11,aresample=48000"
    run(["ffmpeg", "-y", "-i", src, "-af", af, "-c:v", "copy"] + AENC + [dst])

def measure_loudness(path):
    r = run(["ffmpeg", "-i", str(path), "-af",
             "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
             "-f", "null", "-"], capture=True)
    m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
    return json.loads(m.group(0)) if m else {}

def denoise(src, dst):
    run(["ffmpeg", "-y", "-i", src, "-af",
         "highpass=f=80,afftdn=nf=-25,lowpass=f=12000",
         "-c:v", "copy"] + AENC + [dst])

def duck(voice_video, music, dst, music_db=-18):
    """Music under voice: sidechain compression, voice stays king."""
    fc = (f"[1:a]volume={music_db}dB,aloop=loop=-1:size=2e9[mus];"
          f"[mus][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:"
          f"release=300[ducked];[0:a][ducked]amix=inputs=2:duration=first:normalize=0[a]")
    run(["ffmpeg", "-y", "-i", voice_video, "-i", music, "-filter_complex", fc,
         "-map", "0:v", "-map", "[a]", "-c:v", "copy"] + AENC + [dst])

def atempo_chain(factor):
    parts = []
    while factor > 2.0:
        parts.append("atempo=2.0"); factor /= 2.0
    while factor < 0.5:
        parts.append("atempo=0.5"); factor /= 0.5
    parts.append(f"atempo={factor:.4f}")
    return ",".join(parts)

def speed(src, dst, factor):
    run(["ffmpeg", "-y", "-i", src, "-filter_complex",
         f"[0:v]setpts=PTS/{factor}[v];[0:a]{atempo_chain(factor)}[a]",
         "-map", "[v]", "-map", "[a]"] + ENC + AENC + [dst])

def stabilize(src, dst):
    with tempfile.TemporaryDirectory() as td:
        trf = str(Path(td) / "transforms.trf")
        run(["ffmpeg", "-y", "-i", src, "-vf",
             f"vidstabdetect=shakiness=5:accuracy=15:result={trf}",
             "-f", "null", "-"])
        run(["ffmpeg", "-y", "-i", src, "-vf",
             f"vidstabtransform=input={trf}:smoothing=12,unsharp=5:5:0.8:3:3:0.4",
             "-c:v", "libx264", "-crf", "18", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart"] + AENC + [dst])


# ---------- SFX synthesis + voice polish (no assets needed, CC0 by construction) ----------
SFX_RECIPES = {
    # kind: (lavfi source, audio filter chain) — generated, so licence-free
    "pop":    ("sine=frequency=620:duration=0.12",
               "afade=t=out:st=0.02:d=0.10,volume=-6dB"),
    "click":  ("sine=frequency=1800:duration=0.05",
               "afade=t=out:st=0.01:d=0.04,volume=-10dB"),
    "ding":   ("sine=frequency=1320:duration=0.6",
               "afade=t=out:st=0.05:d=0.55,volume=-8dB"),
    "whoosh": ("anoisesrc=color=pink:duration=0.5:amplitude=0.6",
               "bandpass=f=900:width_type=o:width=1.2,afade=t=in:st=0:d=0.18,"
               "afade=t=out:st=0.22:d=0.28,volume=-10dB"),
    "riser":  ("sine=frequency=220:duration=1.2",
               "asetrate=44100*1.0,afade=t=in:st=0:d=1.0,volume=-12dB"),
    "boom":   ("sine=frequency=55:duration=0.8",
               "afade=t=out:st=0.05:d=0.75,volume=-4dB"),
    "swoosh-down": ("anoisesrc=color=pink:duration=0.4:amplitude=0.5",
               "bandpass=f=500:width_type=o:width=1.0,afade=t=in:st=0:d=0.08,"
               "afade=t=out:st=0.15:d=0.25,volume=-12dB"),
}

def make_sfx(kind, dst):
    src, af = SFX_RECIPES[kind]
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", src, "-af", af,
         "-ar", "48000", dst])

def place_sfx(video, sfx_file, dst, at, gain_db=-18):
    """Mix one SFX so its onset lands exactly at `at` seconds (frame sync)."""
    delay_ms = int(at * 1000)
    fc = (f"[1:a]adelay={delay_ms}|{delay_ms},volume={gain_db}dB[sfx];"
          f"[0:a][sfx]amix=inputs=2:duration=first:normalize=0[a]")
    run(["ffmpeg", "-y", "-i", video, "-i", sfx_file, "-filter_complex", fc,
         "-map", "0:v", "-map", "[a]", "-c:v", "copy"] + AENC + [dst])

def voice_polish(src, dst):
    """Voice chain: rumble cut, denoise, gentle compression, presence, loudnorm.
    Never clones or changes identity; only cleans the recording you own."""
    af = ("highpass=f=80,afftdn=nf=-22,"
          "equalizer=f=320:width_type=o:width=1:g=-3,deesser=i=0.4,"
          "acompressor=threshold=-18dB:ratio=3:attack=15:release=200:makeup=3,"
          "equalizer=f=3500:width_type=o:width=1.2:g=2,"
          "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000")
    run(["ffmpeg", "-y", "-i", src, "-af", af, "-c:v", "copy"] + AENC + [dst])

# ---------- captions: SRT <-> ASS karaoke ----------
def parse_srt_time(t):
    h, m, rest = t.strip().split(":"); s, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

def fmt_srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def parse_srt(text):
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        for i, l in enumerate(lines):
            if "-->" in l:
                a, b = l.split("-->")
                cues.append({"start": parse_srt_time(a), "end": parse_srt_time(b),
                             "text": " ".join(lines[i + 1:]).strip()})
                break
    return cues

def write_srt(cues):
    return "\n\n".join(f"{i}\n{fmt_srt_time(c['start'])} --> {fmt_srt_time(c['end'])}\n{c['text']}"
                       for i, c in enumerate(cues, 1)) + "\n"

def group_words(cues, max_words=3):
    """Split long cues into 1-3 word cards, time split proportionally."""
    out = []
    for c in cues:
        words = c["text"].split()
        if len(words) <= max_words:
            out.append(c); continue
        chunks = [words[i:i + max_words] for i in range(0, len(words), max_words)]
        span = c["end"] - c["start"]; total = sum(len(x) for x in chunks); t = c["start"]
        for ch in chunks:
            d = span * len(ch) / total
            out.append({"start": t, "end": t + d, "text": " ".join(ch)}); t += d
    return out

def script_to_cues(text, wpm=165.0, max_words=3):
    """Timed caption cues from a plain script (estimate; verify by ear)."""
    words = text.split(); cues, t = [], 0.0
    per = 60.0 / wpm
    for i in range(0, len(words), max_words):
        ch = words[i:i + max_words]; d = max(0.45, len(ch) * per)
        cues.append({"start": t, "end": t + d, "text": " ".join(ch)}); t += d
    return cues

def srt_to_ass(cues, keyword_color="&H00D7FF", font="DejaVu Sans", size=54):
    """Black-pill style ASS: bold, thick outline, bottom safe zone."""
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, "
            "SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
            "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: Default,{font},{size},&HFFFFFF,{keyword_color},&H000000,"
            "&H80000000,-1,0,0,0,100,100,0,0,1,5,0,2,60,60,260,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, "
            "MarginV, Effect, Text\n")
    def at(t):
        cs = int(round(t * 100)); h, cs = divmod(cs, 360000)
        m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"
    lines = []
    for c in cues:
        txt = c["text"].replace("{", "(").replace("}", ")")
        # colour the longest word (usually the keyword) — simple, honest heuristic
        words = txt.split()
        if len(words) > 1:
            k = max(range(len(words)), key=lambda i: len(words[i].strip(".,!?")))
            words[k] = "{\\c" + keyword_color + "&}" + words[k] + "{\\c&HFFFFFF&}"
            txt = " ".join(words)
        lines.append(f"Dialogue: 0,{at(c['start'])},{at(c['end'])},Default,,0,0,0,,{txt}")
    return head + "\n".join(lines) + "\n"

def burn_captions(src, sub, dst, font="DejaVu Sans", size=16):
    if str(sub).lower().endswith(".ass"):
        vf = f"ass={esc_filter_path(sub)}"
    else:
        style = (f"FontName={font},FontSize={size},PrimaryColour=&HFFFFFF,"
                 "OutlineColour=&H000000,BorderStyle=1,Outline=3,Shadow=0,"
                 "Alignment=2,MarginV=60")
        vf = f"subtitles={esc_filter_path(sub)}:force_style='{style}'"
    run(["ffmpeg", "-y", "-i", src, "-vf", vf] + ENC + ["-c:a", "copy", dst])

def transcript_similarity(script_text, srt_text):
    norm = lambda s: re.sub(r"[^a-z0-9à-ÿ ]", " ", s.lower()).split()
    a, b = norm(script_text), norm(" ".join(c["text"] for c in parse_srt(srt_text)))
    return difflib.SequenceMatcher(None, a, b).ratio()

# ---------- analysis / QC ----------
def detect_scenes(path, threshold=0.35):
    r = run(["ffmpeg", "-i", str(path), "-vf",
             f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
            capture=True)
    return sorted({round(float(x), 2)
                   for x in re.findall(r"pts_time:([\d.]+)", r.stderr)})

def qc_report(path):
    total = duration(path); info = probe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    sil = detect_silences(path) if has_audio(path) else []
    lead = sil[0][1] if sil and sil[0][0] < 0.1 and sil[0][1] else 0.0
    long_sil = [(round(s, 2), round(e or total, 2)) for s, e in sil
                if (e or total) - s > 0.6]
    r = run(["ffmpeg", "-i", str(path), "-vf",
             "blackdetect=d=0.2:pix_th=0.10,freezedetect=n=-60dB:d=1.5",
             "-an", "-f", "null", "-"], capture=True)
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
    freezes = re.findall(r"freeze_start: ([\d.]+)", r.stderr)
    loud = measure_loudness(path) if has_audio(path) else {}
    issues = []
    if lead and lead > 0.3: issues.append(f"leading silence {lead:.2f}s: trim the hook")
    if long_sil: issues.append(f"{len(long_sil)} silence(s) >0.6s: tighten")
    if blacks: issues.append(f"{len(blacks)} black segment(s)")
    if freezes: issues.append(f"{len(freezes)} frozen segment(s) >1.5s")
    li = float(loud.get("input_i", -99)) if loud else None
    if li is not None and not (-16.5 <= li <= -11.5):
        issues.append(f"loudness {li:.1f} LUFS (target ~-14)")
    if v.get("width", 0) < 720: issues.append("low resolution: deliver full res")
    return {"duration_s": round(total, 2), "width": v.get("width"),
            "height": v.get("height"), "codec": v.get("codec_name"),
            "leading_silence_s": round(lead or 0, 2),
            "long_silences": long_sil, "black_segments": len(blacks),
            "frozen_segments": len(freezes),
            "loudness_lufs": li, "true_peak_db": loud.get("input_tp"),
            "issues": issues,
            "verdict": "READY" if not issues else "FIX: " + "; ".join(issues)}

def storyboard(script_text, wpm=165.0):
    scenes = [s.strip() for s in re.split(r"\n\s*\n", script_text) if s.strip()]
    t, out = 0.0, []
    for i, s in enumerate(scenes, 1):
        words = len(s.split()); dur = max(1.2, words / wpm * 60)
        out.append({"scene": i, "start_s": round(t, 2), "end_s": round(t + dur, 2),
                    "words": words, "voice": s,
                    "visual": "ONE idea, readable in 1s; proof on screen" if i == 1
                              else "ONE idea, readable in 1s",
                    "caption_keywords": [], "sfx": "only on element entry"})
        t += dur
    return {"total_s": round(t, 2), "wpm": wpm, "scenes": out}

# ---------- one-click auto pipeline ----------
def auto(src, dst, preset="tiktok", srt=None, music=None, title=None,
         fps=60, do_silence=True, do_denoise=False):
    steps = []
    with tempfile.TemporaryDirectory() as td:
        cur = src
        def nxt(name):
            return str(Path(td) / name)
        if do_silence and has_audio(cur):
            out = nxt("1-tight.mp4"); keep, total = silence_cut(cur, out)
            steps.append(f"silence-cut: kept {sum(e-s for s,e in keep):.1f}s/{total:.1f}s")
            cur = out
        if do_denoise:
            out = nxt("2-clean.mp4"); denoise(cur, out)
            steps.append("denoise"); cur = out
        w, h = PRESETS[preset]
        out = nxt("3-format.mp4"); format_video(cur, out, w, h, fps=fps)
        steps.append(f"format {preset} {w}x{h}@{fps}"); cur = out
        if title:
            out = nxt("4-title.mp4"); hook_title(cur, out, title)
            steps.append("hook title 3s"); cur = out
        if srt:
            cues = group_words(parse_srt(Path(srt).read_text(encoding="utf-8")))
            ass = nxt("caps.ass"); Path(ass).write_text(srt_to_ass(cues), encoding="utf-8")
            out = nxt("5-caps.mp4"); burn_captions(cur, ass, out)
            steps.append(f"captions: {len(cues)} cards 1-3 words"); cur = out
        if music:
            out = nxt("6-duck.mp4"); duck(cur, music, out)
            steps.append("music ducked under voice"); cur = out
        loudnorm(cur, dst)
        steps.append("loudnorm -14 LUFS")
    report = qc_report(dst)
    return {"output": dst, "steps": steps, "qc": report}

# ---------- CLI ----------
def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    def add(name, fn, *args):
        s = sub.add_parser(name); s.set_defaults(fn=fn)
        for x in args: s.add_argument(*x[0], **x[1])
        return s
    IO = ((("input",), {}), (("output",), {}))
    add("probe", lambda a: print(json.dumps(probe(a.input), indent=2)), (("input",), {}))
    add("auto", lambda a: print(json.dumps(auto(
        a.input, a.output, a.preset, a.srt, a.music, a.title, a.fps,
        not a.no_silence, a.denoise), indent=2, ensure_ascii=False)),
        *IO, (("--preset",), {"default": "tiktok", "choices": sorted(PRESETS)}),
        (("--srt",), {}), (("--music",), {}), (("--title",), {}),
        (("--fps",), {"type": int, "default": 60}),
        (("--no-silence",), {"action": "store_true"}),
        (("--denoise",), {"action": "store_true"}))
    add("silence-cut", lambda a: print(silence_cut(a.input, a.output, a.noise,
        a.min_silence, a.pad)), *IO, (("--noise",), {"default": "-35dB"}),
        (("--min-silence",), {"type": float, "default": 0.35}),
        (("--pad",), {"type": float, "default": 0.08}))
    add("vertical", lambda a: format_video(a.input, a.output, a.width, a.height, a.fps),
        *IO, (("--width",), {"type": int, "default": 1080}),
        (("--height",), {"type": int, "default": 1920}),
        (("--fps",), {"type": int, "default": 60}))
    add("format", lambda a: format_video(a.input, a.output, *PRESETS[a.preset],
        fps=a.fps, mode=a.mode), *IO,
        (("--preset",), {"default": "tiktok", "choices": sorted(PRESETS)}),
        (("--mode",), {"default": "blur", "choices": ["blur", "crop", "pad"]}),
        (("--fps",), {"type": int, "default": 60}))
    add("loudnorm", lambda a: loudnorm(a.input, a.output, a.target), *IO,
        (("--target",), {"type": float, "default": -14.0}))
    add("denoise", lambda a: denoise(a.input, a.output), *IO)
    add("duck", lambda a: duck(a.input, a.music, a.output, a.music_db),
        (("input",), {}), (("music",), {}), (("output",), {}),
        (("--music-db",), {"type": float, "default": -18}))
    add("speed", lambda a: speed(a.input, a.output, a.factor), *IO,
        (("--factor",), {"type": float, "required": True}))
    add("stabilize", lambda a: stabilize(a.input, a.output), *IO)
    add("punch-zoom", lambda a: punch_zoom(a.input, a.output, a.factor), *IO,
        (("--factor",), {"type": float, "default": 1.25}))
    add("pip", lambda a: pip(a.input, a.overlay, a.output, a.width_frac, a.corner),
        (("input",), {}), (("overlay",), {}), (("output",), {}),
        (("--width-frac",), {"type": float, "default": 0.32}),
        (("--corner",), {"default": "br", "choices": ["br", "bl", "tr", "tl"]}))
    add("hook-title", lambda a: hook_title(a.input, a.output, a.text, a.seconds),
        *IO, (("--text",), {"required": True}),
        (("--seconds",), {"type": float, "default": 3.0}))
    add("cover", lambda a: cover(a.input, a.output, a.at, a.text), *IO,
        (("--at",), {"type": float, "default": 0.5}), (("--text",), {}))
    add("sfx", lambda a: make_sfx(a.kind, a.output), (("output",), {}),
        (("--kind",), {"required": True, "choices": sorted(SFX_RECIPES)}))
    add("sfx-place", lambda a: place_sfx(a.input, a.sfx, a.output, a.at, a.gain_db),
        (("input",), {}), (("sfx",), {}), (("output",), {}),
        (("--at",), {"type": float, "required": True}),
        (("--gain-db",), {"type": float, "default": -18}))
    add("voice-polish", lambda a: voice_polish(a.input, a.output), *IO)
    add("captions", lambda a: burn_captions(a.input, a.srt, a.output, a.font, a.size),
        (("input",), {}), (("srt",), {}), (("output",), {}),
        (("--font",), {"default": "DejaVu Sans"}),
        (("--size",), {"type": int, "default": 16}))
    add("srt-group", lambda a: Path(a.output).write_text(write_srt(group_words(
        parse_srt(Path(a.input).read_text(encoding="utf-8")), a.max_words)),
        encoding="utf-8"), *IO, (("--max-words",), {"type": int, "default": 3}))
    add("srt-from-script", lambda a: Path(a.output).write_text(write_srt(
        script_to_cues(Path(a.input).read_text(encoding="utf-8"), a.wpm, a.max_words)),
        encoding="utf-8"), *IO, (("--wpm",), {"type": float, "default": 165.0}),
        (("--max-words",), {"type": int, "default": 3}))
    add("srt-to-ass", lambda a: Path(a.output).write_text(srt_to_ass(group_words(
        parse_srt(Path(a.input).read_text(encoding="utf-8")))), encoding="utf-8"), *IO)
    add("transcript-check", lambda a: print(json.dumps({"similarity": round(
        transcript_similarity(Path(a.script).read_text(encoding="utf-8"),
        Path(a.srt).read_text(encoding="utf-8")), 3)}, indent=2)),
        (("script",), {}), (("srt",), {}))
    add("scenes", lambda a: print(json.dumps(
        {"scene_cuts_s": detect_scenes(a.input, a.threshold)}, indent=2)),
        (("input",), {}), (("--threshold",), {"type": float, "default": 0.35}))
    add("qc", lambda a: print(json.dumps(qc_report(a.input), indent=2)),
        (("input",), {}))
    add("hook-check", lambda a: print(json.dumps(
        {k: qc_report(a.input)[k] for k in
         ("duration_s", "leading_silence_s", "long_silences", "loudness_lufs",
          "verdict")}, indent=2)), (("input",), {}))
    add("contact-sheet", lambda a: run(["ffmpeg", "-y", "-i", a.input, "-vf",
        f"fps=1/{a.every},scale=320:-1,tile={a.cols}x{a.rows}",
        "-frames:v", "1", a.output]), *IO,
        (("--every",), {"type": float, "default": 2.0}),
        (("--cols",), {"type": int, "default": 5}),
        (("--rows",), {"type": int, "default": 4}))
    def _sb(a):
        data = storyboard(Path(a.script).read_text(encoding="utf-8"), a.wpm)
        Path(a.output).write_text(json.dumps(data, indent=2, ensure_ascii=False),
                                  encoding="utf-8")
        print(f"{len(data['scenes'])} scenes, ~{data['total_s']}s -> {a.output}")
    add("storyboard", _sb, (("script",), {}), (("output",), {}),
        (("--wpm",), {"type": float, "default": 165.0}))
    def _concat(a):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            for name in a.inputs:
                f.write(f"file '{Path(name).resolve()}'\n")
            lst = f.name
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst] + ENC + AENC
            + [a.output])
    add("concat", _concat, (("output",), {}), (("inputs",), {"nargs": "+"}))
    add("trim", lambda a: run(["ffmpeg", "-y", "-ss", str(a.start), "-i", a.input,
        "-t", str(a.length)] + ENC + AENC + [a.output]), *IO,
        (("--start",), {"type": float, "default": 0.0}),
        (("--length",), {"type": float, "required": True}))
    add("gif", lambda a: run(["ffmpeg", "-y", "-i", a.input, "-vf",
        f"fps={a.fps},scale={a.width}:-1:flags=lanczos,split[s0][s1];"
        "[s0]palettegen[p];[s1][p]paletteuse", a.output]), *IO,
        (("--fps",), {"type": int, "default": 12}),
        (("--width",), {"type": int, "default": 480}))
    a = p.parse_args()
    a.fn(a)

if __name__ == "__main__":
    main()
