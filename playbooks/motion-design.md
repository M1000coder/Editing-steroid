# Motion design — code it free, storyboard first

## Process
Storyboard → user validates → animate. One card per scene including
transition mid-frames. Validate the first 30–60s before a series.
Changing a storyboard line is free; re-rendering is not.
Voice timing locks first (script → voice → word timestamps →
storyboard → animation); music-first only when music is the spine.

## Free engines
- HyperFrames (HTML/CSS/GSAP → MP4, Apache-2.0): agent-friendly.
- Motion Canvas (MIT), Manim (MIT, math/science), Blender (GPL, 3D).
- FFmpeg + Pillow for frame-deterministic 2D. Remotion is free only
  for individuals/teams ≤3 — prefer the fully free stack.
- Timeline finish: Kdenlive / Shotcut (GPL), LosslessCut for trims.

## Grammar
- One hero element moves at a time; supporting elements react after.
  Stagger groups by a few frames so the eye reads in order.
- Ease-out entrances, ease-in exits. Elastic pops ≈0.35s with slight
  overshoot; restrained on serious subjects.
- Punch-in zoom 1→1.15 in ≈0.25s on a keyword, slow return; slow
  zoom 1→1.08 across a shot. Punching every sentence = motion sickness.
- One gadget maximum per video (velocity ramp, freeze ≈0.2s, RGB
  split 2–6px for 3–5 frames). Photosensitivity: ≤3 flashes/s, never
  repeated full-screen strobe.
- Named layouts reused: hook card, proof card, list, split-screen
  proof/presenter, full-screen CTA. Design tokens (palette 3 colours
  + 1 accent, caption style, title style) stored once.
- Background alive but subordinate: e.g. rotating sunburst
  1 revolution/20s from absolute time, low contrast behind text.
- 60fps when motion is fast; draft 540×960, one full 1080×1920
  render on the validated cut. Frame-deterministic: every animation
  a pure function of frame number, clamped interpolations.
- Dignity on serious subjects: no glitch/shake/phonk escalation, no
  re-enactment of violence, verified facts only.
