"""End-to-end generator for 'ASTRAL VEIL' — 1980s New Age space magic fantasy pilot.

Builds:
1. Original 56.0-second stereo 48 kHz 1980s analog synth soundtrack (`synth_audio.py`)
2. 1080x1920 vertical 24 fps animated H.264 + AAC pilot video (`video.mp4`) with
   8 continuous 7.0-second scenes, smooth camera choreography, dual-radius 1980s
   optical airbrush halation, velvety indigo-plum shadow lift, multi-depth stardust,
   cross-screen 4-point prismatic star glints, and a monumental two-line procedural
   1980s liquid-chrome finale title lockup (`ASTRAL VEIL`)
3. Official 1004x886 contact sheet (`keyframes.jpg`) using the exact RULES.txt
   ffprobe / awk / ffmpeg commands (removing temporary still-*.png files).
"""

from __future__ import annotations

import argparse
import math
import subprocess
import tempfile
import time
from pathlib import Path
import numpy as np
from PIL import Image

from synth_audio import synthesize_soundtrack
from title_chrome import composite_animated_title, render_chrome_title_rgba
from vfx_engine import SceneSpec, _make_stardust_field, prepare_scene_plates, render_scene_frame

WIDTH = 1080
HEIGHT = 1920
FPS = 24
SCENE_SEC = 7.0
NUM_SCENES = 8
DURATION_SEC = SCENE_SEC * NUM_SCENES  # 56.0 seconds
TRANSITION_SEC = 0.45  # smooth cross-dissolve ONLY at scene boundaries (far from D/16 + i*D/8)


def build_storyboard() -> list[SceneSpec]:
    """Define the 8 continuous 7.0-second scenes with tailored camera & 1980s optical VFX."""
    return [
        SceneSpec(
            index=0,
            name="The Call of the Star",
            plate_file="scene_01.jpg",
            zoom_start=1.02,
            zoom_end=1.08,
            pan_x_start=-0.10,
            pan_x_end=0.10,
            pan_y_start=0.05,
            pan_y_end=-0.05,
            glints=[
                (0.84, 0.47, 74.0, (0.94, 0.72, 1.00), 0.3),  # liquid-chrome staff crystal
                (0.57, 0.68, 66.0, (1.00, 0.90, 0.56), 1.9),  # golden sigil center
                (0.23, 0.08, 48.0, (0.64, 0.97, 1.00), 3.4),  # upper left cosmic star
            ],
            local_lights=[
                (0.57, 0.68, 180.0, (1.00, 0.84, 0.45), 0.16),  # warm sigil glow on spell hand
            ],
            particle_vel=(10.0, -24.0),
            tight_bloom=0.34,
            wide_bloom=0.32,
            shadow_lift=(0.048, 0.018, 0.105),
            color_boost=(1.05, 1.01, 1.07),
            saturation=1.20,
        ),
        SceneSpec(
            index=1,
            name="The Floating Crystal Sanctuary",
            plate_file="scene_02.jpg",
            zoom_start=1.03,
            zoom_end=1.09,
            pan_x_start=0.08,
            pan_x_end=-0.06,
            pan_y_start=0.16,
            pan_y_end=-0.14,
            glints=[
                (0.50, 0.18, 82.0, (1.00, 0.74, 1.00), 0.8),  # main amethyst spire crown
                (0.56, 0.59, 60.0, (0.68, 0.97, 1.00), 2.2),  # staff crystal
                (0.71, 0.52, 48.0, (0.66, 1.00, 0.96), 4.1),  # Star-Owl crest
            ],
            particle_vel=(-8.0, -28.0),
            tight_bloom=0.36,
            wide_bloom=0.34,
            shadow_lift=(0.045, 0.020, 0.105),
            color_boost=(1.04, 1.02, 1.08),
            saturation=1.20,
        ),
        SceneSpec(
            index=2,
            name="The Chrome Astrolabe Altar",
            plate_file="scene_03.jpg",
            zoom_start=1.03,
            zoom_end=1.085,
            pan_x_start=-0.14,
            pan_x_end=0.14,
            pan_y_start=-0.05,
            pan_y_end=0.07,
            glints=[
                (0.745, 0.56, 86.0, (1.00, 0.94, 0.72), 0.5),  # levitating Star-Key prism
                (0.16, 0.43, 66.0, (0.90, 0.72, 1.00), 2.5),   # staff crystal
                (0.74, 0.80, 52.0, (1.00, 0.90, 0.60), 3.8),   # altar crystal gleam
            ],
            local_lights=[
                # Warm golden-prism bounce light illuminating her gesturing hand & pedestal rim
                (0.72, 0.69, 195.0, (1.00, 0.88, 0.68), 0.28),
                (0.74, 0.56, 220.0, (0.72, 0.96, 1.00), 0.20),
            ],
            particle_vel=(6.0, -18.0),
            tight_bloom=0.36,
            wide_bloom=0.34,
            shadow_lift=(0.048, 0.020, 0.105),
            color_boost=(1.05, 1.02, 1.06),
            saturation=1.19,
        ),
        SceneSpec(
            index=3,
            name="The Astral Guardian Awakens",
            plate_file="scene_04.jpg",
            zoom_start=1.085,
            zoom_end=1.02,
            pan_x_start=0.0,
            pan_x_end=0.0,
            pan_y_start=0.16,
            pan_y_end=-0.12,
            glints=[
                (0.50, 0.31, 102.0, (0.68, 0.98, 1.00), 0.1),  # Guardian nova diamond core
                (0.49, 0.52, 62.0, (0.98, 0.68, 1.00), 1.7),   # raised staff crystal
                (0.50, 0.12, 54.0, (1.00, 0.54, 0.96), 3.1),   # magenta crown rune node
            ],
            particle_vel=(0.0, -34.0),
            tight_bloom=0.38,
            wide_bloom=0.36,
            shadow_lift=(0.048, 0.018, 0.112),
            color_boost=(1.05, 1.01, 1.08),
            saturation=1.22,
        ),
        SceneSpec(
            index=4,
            name="Unleashing the Star-Nova Spell",
            plate_file="scene_05.jpg",
            zoom_start=1.02,
            zoom_end=1.09,
            pan_x_start=0.12,
            pan_x_end=-0.10,
            pan_y_start=0.08,
            pan_y_end=-0.08,
            glints=[
                (0.24, 0.21, 94.0, (1.00, 0.92, 0.58), 0.2),   # Star-Nova geometric ring center
                (0.41, 0.38, 74.0, (1.00, 0.62, 0.96), 1.8),   # staff crystal blast point
                (0.71, 0.31, 50.0, (0.68, 0.98, 1.00), 3.4),   # Star-Owl crest
            ],
            particle_vel=(-18.0, -36.0),
            tight_bloom=0.38,
            wide_bloom=0.35,
            shadow_lift=(0.055, 0.016, 0.095),
            color_boost=(1.07, 1.01, 1.05),
            saturation=1.20,
        ),
        SceneSpec(
            index=5,
            name="Opening the Liquid-Chrome Gate",
            plate_file="scene_06.jpg",
            zoom_start=1.02,
            zoom_end=1.09,
            pan_x_start=-0.08,
            pan_x_end=0.08,
            pan_y_start=0.14,
            pan_y_end=-0.14,
            glints=[
                (0.50, 0.34, 88.0, (1.00, 0.92, 0.68), 0.4),   # spiral galaxy portal core
                (0.79, 0.32, 68.0, (0.92, 0.72, 1.00), 2.1),   # staff crystal
                (0.50, 0.12, 60.0, (0.66, 0.97, 1.00), 3.7),   # top stargate prism crown
            ],
            particle_vel=(14.0, -40.0),
            tight_bloom=0.36,
            wide_bloom=0.34,
            shadow_lift=(0.048, 0.020, 0.105),
            color_boost=(1.05, 1.02, 1.07),
            saturation=1.20,
        ),
        SceneSpec(
            index=6,
            name="The Sea of Singing Crystals",
            plate_file="scene_07.jpg",
            zoom_start=1.08,
            zoom_end=1.02,
            pan_x_start=-0.10,
            pan_x_end=0.10,
            pan_y_start=-0.08,
            pan_y_end=0.08,
            glints=[
                (0.46, 0.58, 66.0, (0.96, 0.80, 1.00), 0.6),   # staff crystal
                (0.28, 0.34, 58.0, (1.00, 0.78, 0.96), 2.0),   # floating amethyst spire
                (0.68, 0.64, 50.0, (0.66, 0.98, 1.00), 3.9),   # Star-Owl crest
            ],
            particle_vel=(12.0, -14.0),
            tight_bloom=0.34,
            wide_bloom=0.33,
            shadow_lift=(0.050, 0.020, 0.095),
            color_boost=(1.06, 1.02, 1.04),
            saturation=1.18,
        ),
        SceneSpec(
            index=7,
            name="Astral Veil Finale",
            plate_file="scene_08.jpg",
            zoom_start=1.055,
            zoom_end=1.02,
            pan_x_start=0.0,
            pan_x_end=0.0,
            pan_y_start=0.06,
            pan_y_end=-0.04,
            glints=[
                (0.22, 0.37, 78.0, (0.94, 0.74, 1.00), 0.5),   # staff crystal
                (0.50, 0.95, 70.0, (0.68, 0.98, 1.00), 1.9),   # crystal pedestal peak
                (0.73, 0.33, 52.0, (0.72, 0.98, 1.00), 3.3),   # Star-Owl crest
            ],
            particle_vel=(0.0, -22.0),
            tight_bloom=0.36,
            wide_bloom=0.34,
            shadow_lift=(0.048, 0.018, 0.105),
            color_boost=(1.05, 1.02, 1.07),
            saturation=1.20,
            show_title=True,
        ),
    ]


def extract_official_keyframes(video_path: Path, out_sheet: Path, qv: int = 3) -> Path:
    """Run the EXACT RULES.txt ffprobe/awk/ffmpeg commands to extract keyframes.jpg."""
    with tempfile.TemporaryDirectory(prefix="astral_stills_") as tmp:
        tmp_dir = Path(tmp)
        cmd = (
            f'D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "{video_path}") && '
            f'for i in 0 1 2 3 4 5 6 7; do '
            f'  T=$(awk -v i=$i -v d="$D" \'BEGIN {{ printf "%.3f", (i + 0.5) * d / 8 }}\'); '
            f'  ffmpeg -v error -y -ss "$T" -i "{video_path}" -frames:v 1 '
            f'    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" '
            f'    "{tmp_dir}/still-$i.png"; '
            f'done && '
            f'ffmpeg -v error -y -i "{tmp_dir}/still-%d.png" '
            f'  -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v {qv} "{out_sheet}"'
        )
        subprocess.run(["bash", "-lc", cmd], check=True)
    return out_sheet


def render_preview_sheet(
    assets_dir: Path,
    out_sheet: Path,
    bloom_mult: float = 1.0,
    sat_mult: float = 1.0,
    qv: int = 3,
    save_finale_full: Path | None = None,
) -> Path:
    """Fast preview: render the exact 8 scene midpoints (3.5s) & tile with official ffmpeg filter."""
    specs = build_storyboard()
    title_rgba, title_meta = render_chrome_title_rgba(WIDTH, HEIGHT)

    with tempfile.TemporaryDirectory(prefix="astral_prev_") as tmp:
        tmp_dir = Path(tmp)
        for spec in specs:
            g_pil, p_pil = prepare_scene_plates(
                spec, str(assets_dir / spec.plate_file), WIDTH, HEIGHT,
                bloom_mult=bloom_mult, sat_mult=sat_mult,
            )
            particles = _make_stardust_field(1984 + spec.index * 73)
            frame = render_scene_frame(
                spec, g_pil, p_pil, particles, local_t=SCENE_SEC * 0.5, scene_dur=SCENE_SEC,
                out_w=WIDTH, out_h=HEIGHT, bloom_mult=bloom_mult,
            )
            if spec.show_title:
                frame = composite_animated_title(frame, title_rgba, title_meta, SCENE_SEC * 0.5, SCENE_SEC)

            u8 = np.clip(frame * 255.0 + 0.5, 0, 255).astype(np.uint8)
            img = Image.fromarray(u8, mode="RGB")
            if spec.show_title and save_finale_full is not None:
                img.save(save_finale_full, "JPEG", quality=92)
            raw_png = tmp_dir / f"full-{spec.index}.png"
            still_png = tmp_dir / f"still-{spec.index}.png"
            img.save(raw_png)
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y", "-i", str(raw_png), "-frames:v", "1",
                    "-vf", "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
                    str(still_png),
                ],
                check=True,
            )
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", f"{tmp_dir}/still-%d.png",
                "-vf", "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", str(qv), str(out_sheet),
            ],
            check=True,
        )
    return out_sheet


def build_full_video(
    assets_dir: Path,
    out_video: Path,
    out_sheet: Path,
    bloom_mult: float = 1.0,
    sat_mult: float = 1.0,
    crf: int = 20,
    qv: int = 3,
) -> None:
    """Render full 56.0s 1080x1920 24fps H.264+AAC video.mp4 and extract official keyframes.jpg."""
    t_start = time.time()
    specs = build_storyboard()
    title_rgba, title_meta = render_chrome_title_rgba(WIDTH, HEIGHT)

    with tempfile.TemporaryDirectory(prefix="astral_build_") as tmp:
        tmp_dir = Path(tmp)
        wav_path = tmp_dir / "soundtrack.wav"
        print(f"[1/3] Synthesizing {DURATION_SEC:.1f}s 1980s New Age stereo synth soundtrack...")
        synthesize_soundtrack(wav_path, duration_sec=DURATION_SEC)

        print(f"[2/3] Pre-grading 8 key-art plates with dual-radius 1980s optical airbrush finish...")
        plates: list[tuple[Image.Image, Image.Image, np.ndarray]] = []
        for spec in specs:
            g_pil, p_pil = prepare_scene_plates(
                spec, str(assets_dir / spec.plate_file), WIDTH, HEIGHT,
                bloom_mult=bloom_mult, sat_mult=sat_mult,
            )
            particles = _make_stardust_field(1984 + spec.index * 73)
            plates.append((g_pil, p_pil, particles))

        total_frames = int(round(DURATION_SEC * FPS))
        print(f"[3/3] Rendering {total_frames} frames ({WIDTH}x{HEIGHT} @ {FPS}fps) -> {out_video.name}...")

        ffmpeg_cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
            "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest",
            str(out_video),
        ]
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        for f_idx in range(total_frames):
            t_sec = f_idx / FPS
            s_idx = min(NUM_SCENES - 1, int(t_sec // SCENE_SEC))
            local_t = t_sec - s_idx * SCENE_SEC

            spec = specs[s_idx]
            g_pil, p_pil, particles = plates[s_idx]
            frame = render_scene_frame(
                spec, g_pil, p_pil, particles, local_t, SCENE_SEC,
                out_w=WIDTH, out_h=HEIGHT, bloom_mult=bloom_mult,
            )
            if spec.show_title:
                frame = composite_animated_title(frame, title_rgba, title_meta, local_t, SCENE_SEC)

            # Smooth cross-dissolve ONLY across the last TRANSITION_SEC of scenes 0..6
            rem = SCENE_SEC - local_t
            if s_idx < NUM_SCENES - 1 and rem < TRANSITION_SEC:
                blend = 1.0 - (rem / TRANSITION_SEC)
                blend = 0.5 - 0.5 * math.cos(math.pi * blend)
                n_spec = specs[s_idx + 1]
                n_g, n_p, n_particles = plates[s_idx + 1]
                n_frame = render_scene_frame(
                    n_spec, n_g, n_p, n_particles, 0.0, SCENE_SEC,
                    out_w=WIDTH, out_h=HEIGHT, bloom_mult=bloom_mult,
                )
                if n_spec.show_title:
                    n_frame = composite_animated_title(n_frame, title_rgba, title_meta, 0.0, SCENE_SEC)
                frame = frame * (1.0 - blend) + n_frame * blend

            proc.stdin.write(np.clip(frame * 255.0 + 0.5, 0, 255).astype(np.uint8).tobytes())
            if (f_idx + 1) % (FPS * 7) == 0:
                print(f"      Scene {(f_idx + 1) // (FPS * 7)}/{NUM_SCENES} rendered ({time.time() - t_start:.1f}s)")

        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg exited with code {ret}")

    print(f"Extracting official keyframes sheet -> {out_sheet.name} ...")
    extract_official_keyframes(out_video, out_sheet, qv=qv)
    if out_sheet.stat().st_size > 1_048_576:
        print("keyframes.jpg exceeded 1 MiB at -q:v 3; re-running with -q:v 8 per RULES.txt")
        extract_official_keyframes(out_video, out_sheet, qv=8)

    print(
        f"Done in {time.time() - t_start:.1f}s | "
        f"{out_video.name}: {out_video.stat().st_size / (1024 * 1024):.2f} MiB | "
        f"{out_sheet.name}: {out_sheet.stat().st_size:,} bytes"
    )


def main() -> None:
    repo_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Generate ASTRAL VEIL pilot video and keyframes sheet.")
    parser.add_argument("--assets", type=Path, default=repo_root / "assets")
    parser.add_argument("--out-video", type=Path, default=repo_root / "video.mp4")
    parser.add_argument("--out-sheet", type=Path, default=repo_root / "keyframes.jpg")
    parser.add_argument("--bloom-mult", type=float, default=1.0)
    parser.add_argument("--sat-mult", type=float, default=1.0)
    parser.add_argument("--crf", type=int, default=18)
    parser.add_argument("--qv", type=int, default=3)
    parser.add_argument("--preview-sheet", type=Path, default=None, help="Fast render of 8-still preview sheet only.")
    parser.add_argument("--save-finale-full", type=Path, default=None, help="Save full-res Scene 8 preview frame.")
    args = parser.parse_args()

    if args.preview_sheet is not None:
        render_preview_sheet(
            args.assets, args.preview_sheet,
            bloom_mult=args.bloom_mult, sat_mult=args.sat_mult, qv=args.qv,
            save_finale_full=args.save_finale_full,
        )
        print(f"Preview sheet written: {args.preview_sheet} ({args.preview_sheet.stat().st_size:,} bytes)")
    else:
        build_full_video(
            args.assets, args.out_video, args.out_sheet,
            bloom_mult=args.bloom_mult, sat_mult=args.sat_mult, crf=args.crf, qv=args.qv,
        )


if __name__ == "__main__":
    main()
