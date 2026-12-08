[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?ref=41fw6r6c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/hajilok/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?ref=41fw6r6c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/hajilok/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?ref=41fw6r6c)

# ASTRAL VEIL — Astral Age Sprint: One Minute of Star Magic

Entry for [make.fun](https://make.fun/r/41fw6r6c) bounty **Astral Age Sprint: One Minute of Star Magic** (`u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c`).

## Overview

**ASTRAL VEIL** is a 56-second vertical (`1080×1920`, H.264 + 48 kHz stereo AAC) pilot for an original 1980s New Age space magic fantasy series. Every visual plate, character design, liquid-chrome title lockup, optical VFX layer, and analog synth soundtrack track was created specifically for this entry with zero borrowed media, stock assets, real-person likenesses, or external IP.

- **Recurring Original Characters**: The Hooded Astral Weaver (midnight-indigo constellation cloak with liquid-chrome edging, silver crescent circlet, glowing turquoise eyes, and liquid-chrome armillary amethyst staff) and her translucent prism-crystal Star-Owl familiar, culminating in an encounter with an original liquid-chrome & crystal seraph Astral Guardian.
- **8 Continuous Animated Scenes (`7.0s` each)**:
  1. *The Call of the Star* — Zero-fade opening hero hook
  2. *The Floating Crystal Sanctuary* — Wide establishing crystal citadel & chrome causeway
  3. *The Chrome Astrolabe Altar* — Crystal cathedral discovery & Star-Key orrery
  4. *The Astral Guardian Awakens* — Low-angle cosmic confrontation
  5. *Unleashing the Star-Nova Spell* — Dynamic diagonal starfire climax
  6. *Opening the Liquid-Chrome Gate* — Soaring vertical portal ascent
  7. *The Sea of Singing Crystals* — Twin ringed planets over a mirrored astral ocean
  8. *Astral Veil Finale* — Returning-hero poster climax with procedural 1980s liquid-chrome typography

## Repository Layout

- `main.py` — make.fun `program/v1` standard-library entrypoint (copies `keyframes.jpg` to `$MAKEFUN_OUTPUT_DIR/entry.png` and prints the output path)
- `video.mp4` — Final 56.0s `1080×1920` H.264 (`yuv420p`) + 48 kHz stereo AAC vertical pilot video
- `keyframes.jpg` — Official `1004×886` 8-still sheet extracted from `video.mp4` using the exact `RULES.txt` `ffprobe`/`awk`/`ffmpeg` pipeline
- `generate_video.py` — End-to-end deterministic video compositor & official keyframe extractor
- `vfx_engine.py` — 2.5D camera choreography, 1980s optical airbrush halation, multi-depth stardust, and 4-point optical star glints
- `title_chrome.py` — Super-sampled procedural 1980s liquid-chrome title typography renderer (`ASTRAL VEIL`)
- `synth_audio.py` — Pure NumPy 48 kHz stereo 1980s New Age poly-synth, FM crystal bell arpeggio, sub-bass, and stereo reverb synthesizer
- `assets/` — Original vertical 9:16 key-art plates (`scene_01.jpg`–`scene_08.jpg`) and `prompts.json` manifest

## Rebuild Locally

```bash
python3 generate_video.py
python3 main.py
```
