"""1980s New Age space-fantasy optical airbrush animation & VFX compositor (1080x1920).

Transforms original vertical key-art plates into smoothly animated 7.0-second
cinematic shots with an authentic 1980s analog airbrush & optical-printer finish:
- Choreographed eased 2.5D camera motion (push-in, crane-up, lateral drift)
- Dual-radius 1980s backlit airbrush halation (tight incandescent glow + wide
  velvety magenta/cyan/gold dreamlight veil)
- Velvety indigo-plum shadow lift (softens digital ink blacks into airbrush shadows)
  paired with skin-tone-protected neon/chrome saturation polish
- Optional local prism bounce-light lift (e.g. illuminating Still 3's gesturing hand)
- Multi-depth drifting golden, cyan, and magenta cosmic stardust bokeh
- Jewel-like 1980s cross-screen 4-point prismatic optical star glints
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
import numpy as np
from PIL import Image, ImageFilter

from title_chrome import draw_4pt_star


@dataclass
class SceneSpec:
    index: int
    name: str
    plate_file: str
    zoom_start: float = 1.02
    zoom_end: float = 1.09
    pan_x_start: float = 0.0
    pan_x_end: float = 0.0
    pan_y_start: float = 0.0
    pan_y_end: float = 0.0
    # 4-point cross-screen star glints: (x_norm, y_norm, radius_px, rgb, phase)
    glints: list[tuple[float, float, float, tuple[float, float, float], float]] = field(default_factory=list)
    # Optional warm/prism local light lift: (x_norm, y_norm, radius_px, rgb, strength)
    local_lights: list[tuple[float, float, float, tuple[float, float, float], float]] = field(default_factory=list)
    particle_vel: tuple[float, float] = (8.0, -24.0)
    tight_bloom: float = 0.30
    wide_bloom: float = 0.28
    shadow_lift: tuple[float, float, float] = (0.042, 0.018, 0.095)
    color_boost: tuple[float, float, float] = (1.04, 1.01, 1.06)
    saturation: float = 1.18
    show_title: bool = False


def _smooth_ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    sine_e = 0.5 - 0.5 * math.cos(math.pi * u)
    return 0.65 * u + 0.35 * sine_e


def prepare_scene_plates(
    spec: SceneSpec, plate_path: str, width: int = 1080, height: int = 1920, pad_scale: float = 1.12,
    bloom_mult: float = 1.0, sat_mult: float = 1.0,
) -> tuple[Image.Image, Image.Image]:
    """Pre-grade padded plate once with full 1980s dual-radius airbrush finish + pulse bloom."""
    pw = int(round(width * pad_scale))
    ph = int(round(height * pad_scale))
    im = Image.open(plate_path).convert("RGB")

    src_ar = im.width / im.height
    dst_ar = pw / ph
    if abs(src_ar - dst_ar) > 1e-3:
        if src_ar > dst_ar:
            new_w = int(round(im.height * dst_ar))
            x0 = (im.width - new_w) // 2
            im = im.crop((x0, 0, x0 + new_w, im.height))
        else:
            new_h = int(round(im.width / dst_ar))
            y0 = (im.height - new_h) // 2
            im = im.crop((0, y0, im.width, y0 + new_h))

    im_hi = im.resize((pw, ph), Image.Resampling.LANCZOS)
    arr = np.asarray(im_hi, dtype=np.float32) / 255.0

    # Dual-radius 1980s backlit optical airbrush halation maps
    luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    hi_tight = np.clip((luma - 0.50) / 0.50, 0.0, 1.0) ** 1.35
    hi_t_rgb = np.clip(arr * hi_tight[..., None] * 255.0, 0, 255).astype(np.uint8)
    t_small = Image.fromarray(hi_t_rgb, mode="RGB").resize((pw // 2, ph // 2), Image.Resampling.BILINEAR)
    tight_arr = (
        np.asarray(t_small.filter(ImageFilter.GaussianBlur(radius=9)).resize((pw, ph), Image.Resampling.BILINEAR), dtype=np.float32)
        / 255.0
    )

    hi_wide = np.clip((luma - 0.42) / 0.58, 0.0, 1.0) ** 1.55
    chroma = arr - luma[..., None]
    sat_hi = np.clip(luma[..., None] + chroma * 1.45, 0.0, 1.0)
    hi_w_rgb = np.clip(sat_hi * hi_wide[..., None] * 255.0, 0, 255).astype(np.uint8)
    w_small = Image.fromarray(hi_w_rgb, mode="RGB").resize((pw // 4, ph // 4), Image.Resampling.BILINEAR)
    wide_arr = (
        np.asarray(w_small.filter(ImageFilter.GaussianBlur(radius=14)).resize((pw, ph), Image.Resampling.BILINEAR), dtype=np.float32)
        / 255.0
    )

    # Bake full 1980s airbrush finish (without vignette, which applies in screen space) at overscan res
    graded = apply_80s_airbrush_finish(
        arr,
        tight_arr,
        wide_arr,
        tight_strength=spec.tight_bloom * bloom_mult,
        wide_strength=spec.wide_bloom * bloom_mult,
        shadow_lift=spec.shadow_lift,
        color_boost=spec.color_boost,
        saturation=spec.saturation * sat_mult,
        vignette=0.0,
    )
    graded_pil = Image.fromarray(np.clip(graded * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB")

    # Combined bloom map for subtle breathing halation animation during playback
    pulse_bloom = np.clip((tight_arr * 0.55 + wide_arr * 0.45) * 255.0, 0, 255).astype(np.uint8)
    pulse_pil = Image.fromarray(pulse_bloom, mode="RGB")
    return graded_pil, pulse_pil


_VIGNETTE_CACHE: dict[tuple[int, int, float], np.ndarray] = {}


def _get_vignette_mask(h: int, w: int, vignette: float) -> np.ndarray:
    key = (h, w, vignette)
    mask = _VIGNETTE_CACHE.get(key)
    if mask is None:
        yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        r2 = xx * xx + yy * yy
        mask = (1.0 - vignette * np.clip((r2 - 0.60) / 1.40, 0.0, 1.0))[..., None]
        _VIGNETTE_CACHE[key] = mask
    return mask


def _sample_camera_fast(
    graded_pil: Image.Image,
    pulse_pil: Image.Image,
    out_w: int,
    out_h: int,
    zoom: float,
    pan_x: float,
    pan_y: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Extract smoothly zoomed/panned 1080x1920 pre-graded frame + breathing bloom map."""
    pw, ph = graded_pil.size
    crop_w = pw / zoom
    crop_h = ph / zoom
    cx = pw * 0.5 + pan_x * (pw - crop_w) * 0.5
    cy = ph * 0.5 + pan_y * (ph - crop_h) * 0.5
    x0 = max(0.0, min(pw - crop_w, cx - crop_w * 0.5))
    y0 = max(0.0, min(ph - crop_h, cy - crop_h * 0.5))
    box = (x0, y0, x0 + crop_w, y0 + crop_h)

    inv255 = np.float32(1.0 / 255.0)
    frame = np.asarray(graded_pil.resize((out_w, out_h), Image.Resampling.BILINEAR, box=box), dtype=np.float32) * inv255
    pb = np.asarray(pulse_pil.resize((out_w, out_h), Image.Resampling.BILINEAR, box=box), dtype=np.float32) * inv255
    return frame, pb


def _make_stardust_field(seed: int, n_particles: int = 48) -> np.ndarray:
    """Create deterministic stardust particles: [x0, y0, depth, radius, phase, color_idx]."""
    rng = np.random.default_rng(seed)
    pts = np.zeros((n_particles, 6), dtype=np.float32)
    pts[:, 0] = rng.uniform(0.02, 0.98, n_particles)
    pts[:, 1] = rng.uniform(0.02, 0.98, n_particles)
    pts[:, 2] = rng.uniform(0.45, 1.35, n_particles)
    pts[:, 3] = rng.uniform(2.0, 5.8, n_particles)
    pts[:, 4] = rng.uniform(0.0, 2.0 * math.pi, n_particles)
    pts[:, 5] = rng.integers(0, 3, n_particles)
    return pts


def _composite_stardust(
    canvas: np.ndarray,
    particles: np.ndarray,
    t: float,
    vel: tuple[float, float],
    intensity: float = 0.54,
) -> None:
    """Add softly twinkling multi-plane cosmic stardust motes."""
    h, w, _ = canvas.shape
    palette = (
        (1.00, 0.90, 0.56),  # spun gold
        (0.52, 0.96, 1.00),  # electric cyan
        (1.00, 0.56, 0.94),  # hot neon magenta
    )
    vx, vy = vel
    for p in particles:
        x_norm, y_norm, depth, rad, phase, c_idx = p
        px = (x_norm * w + vx * depth * t + 14.0 * math.sin(t * 0.7 + phase)) % w
        py = (y_norm * h + vy * depth * t) % h
        twinkle = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * (1.8 + depth) + phase))
        alpha = twinkle * intensity * (0.55 + 0.45 * min(1.0, depth))

        r_int = int(math.ceil(rad * 2.4))
        ix, iy = int(px), int(py)
        x0, x1 = max(0, ix - r_int), min(w, ix + r_int + 1)
        y0, y1 = max(0, iy - r_int), min(h, iy + r_int + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d2 = (xx - px) ** 2 + (yy - py) ** 2
        spot = np.exp(-d2 / (2.0 * (rad * 0.65) ** 2)) + 0.35 * np.exp(-d2 / (2.0 * (rad * 1.45) ** 2))
        col = palette[int(c_idx)]
        for c in range(3):
            canvas[y0:y1, x0:x1, c] += spot * alpha * col[c]


def _apply_local_lights(
    canvas: np.ndarray,
    lights: list[tuple[float, float, float, tuple[float, float, float], float]],
    pulse: float = 1.0,
) -> None:
    """Add soft radial bounce light (e.g. warm prism illumination onto shaded hands/crystal)."""
    if not lights:
        return
    h, w, _ = canvas.shape
    for lx, ly, rad, rgb, strength in lights:
        cx, cy = lx * w, ly * h
        r_int = int(math.ceil(rad * 2.2))
        x0, x1 = max(0, int(cx) - r_int), min(w, int(cx) + r_int + 1)
        y0, y1 = max(0, int(cy) - r_int), min(h, int(cy) + r_int + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        falloff = np.exp(-d2 / (2.0 * (rad * 0.72) ** 2)) * strength * pulse
        patch = canvas[y0:y1, x0:x1]
        for c in range(3):
            # Screen-like luminous bounce lift
            patch[..., c] = 1.0 - (1.0 - patch[..., c]) * (1.0 - np.clip(falloff * rgb[c], 0.0, 0.7))


def apply_80s_airbrush_finish(
    rgb: np.ndarray,
    tight_b: np.ndarray,
    wide_b: np.ndarray,
    tight_strength: float,
    wide_strength: float,
    shadow_lift: tuple[float, float, float],
    color_boost: tuple[float, float, float],
    saturation: float,
    vignette: float = 0.13,
) -> np.ndarray:
    """Transform digital illustration into lush velvety 1980s optical airbrush film finish."""
    # 1. Velvety deep-space indigo-plum shadow lift (softens modern black ink outlines
    # into rich 1980s airbrushed cosmic shadows without washing out bright highlights!)
    luma0 = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    dark_w = np.clip(1.0 - luma0 / 0.28, 0.0, 1.0) ** 1.6
    graded = rgb.copy()
    graded[..., 0] += shadow_lift[0] * dark_w
    graded[..., 1] += shadow_lift[1] * dark_w
    graded[..., 2] += shadow_lift[2] * dark_w

    # 2. Dual-radius backlit 1980s optical airbrush halation (screen-blended)
    bloom_combined = np.clip(tight_b * tight_strength + wide_b * wide_strength, 0.0, 0.85)
    graded = 1.0 - (1.0 - np.clip(graded, 0.0, 1.0)) * (1.0 - bloom_combined)

    # 3. Skin-tone-protected neon/chrome saturation boost (keeps faces natural porcelain
    # while pushing cosmic magentas, electric cyans, amethysts, and spun gold!)
    r, g, b = graded[..., 0], graded[..., 1], graded[..., 2]
    # Soft peach/skin detector: R > G > B and moderate-warm chroma
    skin_mask = (
        np.clip((r - g) / 0.12, 0.0, 1.0)
        * np.clip((g - b) / 0.10, 0.0, 1.0)
        * np.clip((r - 0.35) / 0.25, 0.0, 1.0)
        * np.clip(1.0 - np.maximum(0.0, (b - 0.58) / 0.25), 0.0, 1.0)
    )
    eff_sat = saturation * (1.0 - 0.65 * skin_mask) + 1.04 * (0.65 * skin_mask)
    luma = (0.2126 * r + 0.7152 * g + 0.0722 * b)
    graded = luma[..., None] + (graded - luma[..., None]) * eff_sat[..., None]

    # Subtle 1980s magenta/cyan rim sheen in highlights & midtones (skin-protected)
    boost_r = 1.0 + (color_boost[0] - 1.0) * (1.0 - 0.7 * skin_mask)
    boost_g = 1.0 + (color_boost[1] - 1.0) * (1.0 - 0.7 * skin_mask)
    boost_b = 1.0 + (color_boost[2] - 1.0) * (1.0 - 0.7 * skin_mask)
    graded[..., 0] *= boost_r
    graded[..., 1] *= boost_g
    graded[..., 2] *= boost_b

    # 4. Crisp S-curve micro-contrast so 248x441 tiles pop with theatrical clarity
    graded = np.clip(graded, 0.0, 1.0)
    s_curve = graded * graded * (3.0 - 2.0 * graded)
    graded = 0.84 * graded + 0.16 * s_curve

    # 5. Soft velvety cosmic edge vignette
    if vignette > 0.0:
        h, w, _ = graded.shape
        graded *= _get_vignette_mask(h, w, vignette)

    return np.clip(graded, 0.0, 1.0)


def render_scene_frame(
    spec: SceneSpec,
    graded_pil: Image.Image,
    pulse_pil: Image.Image,
    particles: np.ndarray,
    local_t: float,
    scene_dur: float,
    out_w: int = 1080,
    out_h: int = 1920,
    bloom_mult: float = 1.0,
) -> np.ndarray:
    """Render one animated 1080x1920 RGB float32 frame with authentic 1980s optical finish."""
    u = _smooth_ease(local_t / scene_dur)
    zoom = spec.zoom_start + (spec.zoom_end - spec.zoom_start) * u
    sway_x = 0.035 * math.sin(2.0 * math.pi * local_t / scene_dur)
    sway_y = 0.025 * math.cos(2.0 * math.pi * local_t / scene_dur)
    pan_x = spec.pan_x_start + (spec.pan_x_end - spec.pan_x_start) * u + sway_x
    pan_y = spec.pan_y_start + (spec.pan_y_end - spec.pan_y_start) * u + sway_y

    frame, pb = _sample_camera_fast(graded_pil, pulse_pil, out_w, out_h, zoom, pan_x, pan_y)

    # Gentle breathing backlit optical pulse + velvety cosmic vignette
    b_delta = np.float32(0.08 * bloom_mult * (0.5 + 0.5 * math.sin(local_t * 1.45 + spec.index)))
    frame += pb * b_delta
    frame *= _get_vignette_mask(out_h, out_w, 0.13)
    np.clip(frame, 0.0, 1.0, out=frame)

    # Local warm/prismatic bounce light (e.g. Still 3 gesturing hand illumination)
    _apply_local_lights(frame, spec.local_lights, pulse=0.92 + 0.12 * math.sin(local_t * 1.6))

    # Multi-depth drifting cosmic stardust
    _composite_stardust(frame, particles, local_t, spec.particle_vel, intensity=0.52)

    # Crisp 1980s cross-screen 4-point prismatic optical star glints at chrome & crystal peaks
    for gx, gy, grad, gcol, gphase in spec.glints:
        g_int = 0.72 + 0.30 * math.sin(local_t * 1.9 + gphase)
        draw_4pt_star(
            frame,
            cx=gx * out_w,
            cy=gy * out_h,
            radius=grad,
            color=gcol,
            intensity=g_int,
            angle_rad=0.05 * math.sin(local_t * 0.8 + gphase),
            chromatic=True,
        )

    return np.clip(frame, 0.0, 1.0)
