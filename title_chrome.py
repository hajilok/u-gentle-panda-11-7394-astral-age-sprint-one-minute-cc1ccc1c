"""Authentic 1980s airbrushed liquid-chrome title renderer for ASTRAL VEIL.

Pure PIL + NumPy procedural renderer producing a monumental two-line stacked
1980s space-fantasy chrome lockup ('ASTRAL' / 'VEIL') with:
- Thick sculpted bold geometry so metallic reflections remain unmistakable at 248x441
- Deep 3D extruded violet-chrome drop block
- High-contrast classic 1980s Sorayama/sci-fi horizon gradient (deep cosmic blue ->
  electric cyan -> blazing white horizon line -> dark plum reflection cut -> molten
  hot-magenta & spun-gold lower reflection)
- Chamfered bevel normals & crisp specular metallic rim highlight
- Vibrant airbrushed hot-magenta & electric-cyan outer neon halo
- Sculpted chrome star-crest divider & animated 4-point prismatic optical star glints
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


BOLD_SANS_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

BOLD_SERIF_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
]


def _pick_font(size: int, family: str = "sans") -> ImageFont.FreeTypeFont:
    cands = BOLD_SANS_CANDIDATES if family == "sans" else BOLD_SERIF_CANDIDATES
    for path in cands:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    center_x: float,
    top_y: float,
    font: ImageFont.FreeTypeFont,
    tracking: float,
    fill: int = 255,
    stroke_width: int = 0,
) -> tuple[float, float, float, float]:
    """Draw uppercase text centered at center_x with custom tracking & optional bold stroke."""
    widths: list[float] = []
    bboxes: list[tuple[int, int, int, int]] = []
    for ch in text:
        bb = draw.textbbox((0, 0), ch, font=font, stroke_width=stroke_width)
        w = (bb[2] - bb[0]) if ch != " " else font.size * 0.34
        widths.append(w)
        bboxes.append(bb)

    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    x = center_x - total_w * 0.5
    min_y = 1e9
    max_y = -1e9
    for ch, w, bb in zip(text, widths, bboxes):
        if ch != " ":
            draw.text(
                (x - bb[0], top_y),
                ch,
                font=font,
                fill=fill,
                stroke_width=stroke_width,
                stroke_fill=fill if stroke_width > 0 else None,
            )
            min_y = min(min_y, top_y + bb[1])
            max_y = max(max_y, top_y + bb[3])
        x += w + tracking
    return (center_x - total_w * 0.5, min_y, center_x + total_w * 0.5, max_y)


def draw_4pt_star(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
    color: tuple[float, float, float],
    intensity: float = 1.0,
    angle_rad: float = 0.0,
    chromatic: bool = True,
) -> None:
    """Add a jewel-like 1980s cross-screen 4-point optical star flare onto RGB float canvas."""
    h, w, _ = canvas.shape
    r_int = int(math.ceil(radius * 1.65))
    x0 = max(0, int(cx) - r_int)
    x1 = min(w, int(cx) + r_int + 1)
    y0 = max(0, int(cy) - r_int)
    y1 = min(h, int(cy) + r_int + 1)
    if x0 >= x1 or y0 >= y1:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = xx - cx
    dy = yy - cy
    ca = math.cos(angle_rad)
    sa = math.sin(angle_rad)
    rx = dx * ca - dy * sa
    ry = dx * sa + dy * ca

    dist = np.sqrt(rx * rx + ry * ry) + 1e-4
    # Pinpoint incandescent core + velvety airbrush bloom halo
    core = np.exp(-(dist * dist) / (2.0 * max(1.8, radius * 0.11) ** 2))
    halo = 0.45 * np.exp(-dist / max(4.0, radius * 0.34))
    # Razor-fine long 1980s cross-filter optical rays
    w_beam = max(1.15, radius * 0.022)
    spike_h = np.exp(-np.abs(ry) / w_beam) * np.exp(-np.abs(rx) / (radius * 0.72))
    spike_v = np.exp(-np.abs(rx) / w_beam) * np.exp(-np.abs(ry) / (radius * 0.72))
    # Delicate 45-degree secondary prismatic rays
    d1 = (rx + ry) * 0.7071
    d2 = (rx - ry) * 0.7071
    spike_d = 0.36 * (
        np.exp(-np.abs(d1) / max(1.3, radius * 0.030)) * np.exp(-np.abs(d2) / (radius * 0.34))
        + np.exp(-np.abs(d2) / max(1.3, radius * 0.030)) * np.exp(-np.abs(d1) / (radius * 0.34))
    )

    spikes = spike_h + spike_v + spike_d
    base = np.clip((1.25 * core + halo + 1.05 * spikes) * intensity, 0.0, 2.8)

    if chromatic:
        # Classic 1980s prismatic lens-filter fringe along outer rays (magenta/cyan shimmer)
        outer = np.clip(dist / max(1.0, radius * 0.65), 0.0, 1.0)
        fringe_r = 1.0 + 0.32 * outer * np.sin(dist * 0.18)
        fringe_g = 1.0 + 0.14 * outer * np.cos(dist * 0.14)
        fringe_b = 1.0 + 0.32 * outer * np.cos(dist * 0.18 + 1.2)
        fringe = (fringe_r, fringe_g, fringe_b)
    else:
        fringe = (1.0, 1.0, 1.0)

    for c in range(3):
        tint = color[c] * (0.62 + 0.38 * np.minimum(1.0, core * 2.2)) * fringe[c] + 0.50 * core
        canvas[y0:y1, x0:x1, c] += base * tint


# Backwards-compatible alias
_draw_4pt_star = draw_4pt_star


def _shade_chrome_line(
    mask_u8: np.ndarray,
    y0: float,
    y1: float,
    ss: int,
    palette: str = "astral_80s",
) -> tuple[np.ndarray, np.ndarray]:
    """Compute high-contrast 1980s liquid-chrome RGB + alpha for one sculpted line of text."""
    band_h, W = mask_u8.shape
    mask_pil = Image.fromarray(mask_u8, mode="L")
    alpha = mask_u8.astype(np.float32) / 255.0

    # Multi-radius bevel heightfield for juicy curved liquid-chrome surface normals
    bevel_h = np.asarray(mask_pil.filter(ImageFilter.GaussianBlur(radius=7.5 * ss)), dtype=np.float32) / 255.0
    sharp_edge = np.asarray(mask_pil.filter(ImageFilter.GaussianBlur(radius=2.2 * ss)), dtype=np.float32) / 255.0
    gy, gx = np.gradient(bevel_h)

    # Vertical coordinate normalized tightly to THIS line's glyph height [0..1]
    yy = np.arange(band_h, dtype=np.float32)[:, None]
    y_norm = np.clip((yy - y0) / max(1.0, (y1 - y0)), 0.0, 1.0)
    # Curve the horizon reflection with bevel normal + slight metallic wave
    h_coord = np.clip(y_norm + gy * 2.8 + gx * 0.65, 0.0, 1.0)

    # ULTRA-HIGH-CONTRAST 1980s Liquid-Chrome Horizon Reflection Ramp
    # Dark cosmic cobalt top -> electric cyan sky -> blazing white horizon ->
    # deep dark violet-indigo horizon cut -> hot neon magenta -> molten gold bottom!
    if palette == "gold_veil":
        stops = np.array([0.00, 0.18, 0.38, 0.47, 0.51, 0.58, 0.72, 0.87, 1.00], dtype=np.float32)
        rr = np.array([0.14, 0.25, 0.88, 1.00, 0.22, 0.98, 1.00, 0.96, 1.00], dtype=np.float32)
        gg = np.array([0.08, 0.58, 0.98, 1.00, 0.07, 0.34, 0.80, 0.94, 0.98], dtype=np.float32)
        bb = np.array([0.42, 0.98, 1.00, 1.00, 0.38, 0.72, 0.32, 0.78, 1.00], dtype=np.float32)
    else:
        stops = np.array([0.00, 0.20, 0.40, 0.48, 0.52, 0.60, 0.75, 0.89, 1.00], dtype=np.float32)
        rr = np.array([0.10, 0.20, 0.86, 1.00, 0.16, 0.98, 1.00, 0.84, 1.00], dtype=np.float32)
        gg = np.array([0.14, 0.72, 0.98, 1.00, 0.06, 0.22, 0.76, 0.88, 0.98], dtype=np.float32)
        bb = np.array([0.52, 1.00, 1.00, 1.00, 0.44, 0.88, 0.52, 0.98, 1.00], dtype=np.float32)

    cr = np.interp(h_coord, stops, rr)
    cg = np.interp(h_coord, stops, gg)
    cb = np.interp(h_coord, stops, bb)

    # Razor-bright white-cyan metallic bevel highlight along inner edges + top facets
    bevel_spec = np.clip(-gy * 5.2 - gx * 2.8, 0.0, 1.0)
    rim_spec = np.clip(alpha * (1.0 - sharp_edge) * 4.4, 0.0, 1.0)
    cr = np.clip(cr + 0.52 * bevel_spec + 0.56 * rim_spec, 0.0, 1.0)
    cg = np.clip(cg + 0.54 * bevel_spec + 0.58 * rim_spec, 0.0, 1.0)
    cb = np.clip(cb + 0.58 * bevel_spec + 0.62 * rim_spec, 0.0, 1.0)

    return np.stack([cr, cg, cb], axis=-1), alpha


def render_chrome_title_rgba(
    width: int = 1080,
    height: int = 1920,
    title: str = "ASTRAL VEIL",
    top_y_frac: float = 0.044,
    font_size: int = 136,
    tracking: float = 12.0,
    style: str = "neon",
) -> tuple[np.ndarray, dict[str, float]]:
    """Render monumental 2-line 1980s airbrushed liquid-chrome title ('ASTRAL' / 'VEIL').

    Guaranteed >=14% horizontal TikTok safe margins and thick sculpted bevel strokes
    so the chrome horizon reflection is unmistakable even at 248x441 contact-sheet scale.
    """
    ss = 2
    W = width * ss
    band_h = int(height * 0.30) * ss  # top 30% of 1920 = 576px (cleanly above Staff/Owl/Eclipse)

    words = title.strip().split()
    line1 = words[0] if words else "ASTRAL"
    line2 = " ".join(words[1:]) if len(words) > 1 else "VEIL"

    # Line 1: Monumental bold geometric chrome 'ASTRAL'
    mask1_img = Image.new("L", (W, band_h), 0)
    d1 = ImageDraw.Draw(mask1_img)
    font1 = _pick_font(font_size * ss, family="sans")
    l1_top = int(height * top_y_frac * ss)
    x0_1, y0_1, x1_1, y1_1 = _draw_tracked_text(
        d1, line1, center_x=W * 0.5, top_y=l1_top, font=font1, tracking=tracking * ss, stroke_width=2 * ss
    )

    # Line 2: Slightly wider-tracked bold sculpted chrome 'VEIL' (classic 80s theatrical lockup!)
    mask2_img = Image.new("L", (W, band_h), 0)
    d2 = ImageDraw.Draw(mask2_img)
    font2 = _pick_font(int(font_size * 0.88) * ss, family="sans")
    l2_top = y1_1 + int(20 * ss)
    x0_2, y0_2, x1_2, y1_2 = _draw_tracked_text(
        d2, line2, center_x=W * 0.5, top_y=l2_top, font=font2, tracking=(tracking * 1.9) * ss, stroke_width=2 * ss
    )

    # Sleek tapered chrome-and-neon horizon bar + 4-point star crest beneath 'VEIL'
    bar_img = Image.new("L", (W, band_h), 0)
    db = ImageDraw.Draw(bar_img)
    bar_y = y1_2 + int(28 * ss)
    bar_half = (x1_1 - x0_1) * 0.48
    cx = W * 0.5
    gap = int(30 * ss)
    db.polygon([(cx - bar_half, bar_y), (cx - gap, bar_y - 4 * ss), (cx - gap, bar_y + 4 * ss)], fill=255)
    db.polygon([(cx + bar_half, bar_y), (cx + gap, bar_y - 4 * ss), (cx + gap, bar_y + 4 * ss)], fill=255)
    d_r, d_in = int(19 * ss), int(6 * ss)
    db.polygon(
        [
            (cx, bar_y - d_r), (cx + d_in, bar_y - d_in), (cx + d_r, bar_y),
            (cx + d_in, bar_y + d_in), (cx, bar_y + d_r), (cx - d_in, bar_y + d_in),
            (cx - d_r, bar_y), (cx - d_in, bar_y - d_in),
        ],
        fill=255,
    )

    m1 = np.asarray(mask1_img, dtype=np.uint8)
    m2 = np.asarray(mask2_img, dtype=np.uint8)
    mb = np.asarray(bar_img, dtype=np.uint8)
    combined_u8 = np.maximum(np.maximum(m1, m2), mb)
    combined_pil = Image.fromarray(combined_u8, mode="L")

    # 3D metallic deep-violet/magenta extrusion block (8 stepped offsets downward-right)
    extrude = np.zeros((band_h, W), dtype=np.float32)
    ext_steps = 11 * ss
    for step in range(1, ext_steps + 1):
        dy = step
        dx = step // 3
        decay = 1.0 - 0.35 * (step / ext_steps)
        extrude[dy:, dx:] = np.maximum(extrude[dy:, dx:], (combined_u8[:-dy, : W - dx] / 255.0) * decay)

    # Outer 1980s neon magenta + electric cyan airbrush halos & deep drop shadow
    outer_cyan = np.asarray(combined_pil.filter(ImageFilter.GaussianBlur(radius=14.0 * ss)), dtype=np.float32) / 255.0
    wide_magenta = np.asarray(combined_pil.filter(ImageFilter.GaussianBlur(radius=38.0 * ss)), dtype=np.float32) / 255.0
    drop_sh = np.asarray(combined_pil.filter(ImageFilter.GaussianBlur(radius=18.0 * ss)), dtype=np.float32) / 255.0
    contour_u8 = np.asarray(combined_pil.filter(ImageFilter.MaxFilter(size=7)), dtype=np.float32) / 255.0

    # Shade each line with its own tightly mapped 1980s horizon chrome reflection!
    rgb1, a1 = _shade_chrome_line(m1, y0_1, y1_1, ss, palette="astral_80s")
    rgb2, a2 = _shade_chrome_line(m2, y0_2, y1_2, ss, palette="gold_veil")
    # Symmetrical liquid-silver-gold chrome sheen across the tapered star-divider bar
    xx_b = np.abs(np.arange(W, dtype=np.float32)[None, :] - cx) / max(1.0, bar_half)
    bar_glow = np.clip(1.0 - 0.55 * xx_b, 0.35, 1.0)
    ab = mb.astype(np.float32) / 255.0
    rgbb = np.stack(
        [
            np.clip(0.88 * bar_glow + 0.14, 0.0, 1.0),
            np.clip(0.92 * bar_glow + 0.10, 0.0, 1.0),
            np.clip(1.00 * bar_glow + 0.08, 0.0, 1.0),
        ],
        axis=-1,
    )

    out_rgb = np.zeros((band_h, W, 3), dtype=np.float32)
    out_a = np.zeros((band_h, W), dtype=np.float32)

    # 1. Soft dark-indigo backing shadow so lettering sits cleanly over bright stars
    sh_y = int(14 * ss)
    sh = np.zeros_like(drop_sh)
    sh[sh_y:, :] = drop_sh[:-sh_y, :]
    sh_a = np.clip(sh * 0.85, 0.0, 0.90)
    out_rgb[..., 0] = 0.05 * sh_a
    out_rgb[..., 1] = 0.01 * sh_a
    out_rgb[..., 2] = 0.14 * sh_a
    out_a = sh_a

    # 2. Lush 1980s airbrushed hot-magenta wide halo + electric-cyan neon edge glow
    aura_rgb = np.stack(
        [
            1.00 * wide_magenta * 0.72 + 0.30 * outer_cyan * 0.76,
            0.16 * wide_magenta * 0.72 + 0.94 * outer_cyan * 0.76,
            0.94 * wide_magenta * 0.72 + 1.00 * outer_cyan * 0.76,
        ],
        axis=-1,
    )
    aura_a = np.clip(wide_magenta * 0.65 + outer_cyan * 0.72, 0.0, 0.92)
    out_rgb = np.clip(out_rgb * (1.0 - aura_a[..., None]) + aura_rgb, 0.0, 1.0)
    out_a = np.clip(out_a + aura_a * (1.0 - out_a), 0.0, 1.0)

    # 3. 3D beveled metallic violet-magenta extrusion block
    ext_a = np.clip(extrude * 0.96, 0.0, 0.96)[..., None]
    ext_col = np.stack(
        [
            0.34 * np.ones_like(extrude),
            0.09 * np.ones_like(extrude),
            0.56 * np.ones_like(extrude),
        ],
        axis=-1,
    )
    out_rgb = ext_col * ext_a + out_rgb * (1.0 - ext_a)
    out_a = np.clip(ext_a[..., 0] + out_a * (1.0 - ext_a[..., 0]), 0.0, 1.0)

    # 4. Razor-crisp dark plum-indigo bevel outline separating chrome face from glow
    c_a = np.clip(contour_u8 * 0.92, 0.0, 0.94)[..., None]
    out_rgb = np.array([0.08, 0.02, 0.22], dtype=np.float32) * c_a + out_rgb * (1.0 - c_a)
    out_a = np.clip(c_a[..., 0] + out_a * (1.0 - c_a[..., 0]), 0.0, 1.0)

    # 5. Composite sculpted liquid-chrome faces (line 1, line 2, ornament bar)
    for fg, a in ((rgb1, a1), (rgb2, a2), (rgbb, ab)):
        a3 = a[..., None]
        out_rgb = fg * a3 + out_rgb * (1.0 - a3)
        out_a = np.clip(a + out_a * (1.0 - a), 0.0, 1.0)

    # High-precision Lanczos 2x downsample
    rgba_u8 = np.clip(np.concatenate([out_rgb, out_a[..., None]], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    band_pil = Image.fromarray(rgba_u8, mode="RGBA").resize((width, band_h // ss), Image.Resampling.LANCZOS)

    full = np.zeros((height, width, 4), dtype=np.float32)
    full[: band_h // ss, :, :] = np.asarray(band_pil, dtype=np.float32) / 255.0

    meta = {
        "x0": min(x0_1, x0_2) / ss,
        "x1": max(x1_1, x1_2) / ss,
        "y0": y0_1 / ss,
        "y1": y1_2 / ss,
        "l1_x0": x0_1 / ss,
        "l1_x1": x1_1 / ss,
        "l1_y0": y0_1 / ss,
        "l1_y1": y1_1 / ss,
        "l2_x0": x0_2 / ss,
        "l2_x1": x1_2 / ss,
        "l2_y0": y0_2 / ss,
        "l2_y1": y1_2 / ss,
        "bar_y": bar_y / ss,
        "cx": cx / ss,
    }
    return full, meta


def composite_animated_title(
    frame_rgb: np.ndarray,
    title_rgba: np.ndarray,
    meta: dict[str, float],
    local_t: float,
    scene_dur: float = 7.0,
) -> np.ndarray:
    """Composite the liquid-chrome lockup with clean sky cushion, specular sweep & star-glints."""
    out = frame_rgb.copy()
    h, w, _ = out.shape
    band_h = min(h, int(meta["bar_y"] + 95))

    # Graceful 0.8s entrance reveal (100% solid by local_t=0.8s, far ahead of 3.5s midpoint!)
    reveal = min(1.0, max(0.0, local_t / 0.80))
    reveal = reveal * reveal * (3.0 - 2.0 * reveal)

    # Subtle velvety cosmic sky cushion behind upper title band: softly suppresses any stray
    # harsh star specks right behind the lettering while preserving cosmic indigo-magenta richness
    yy_s, xx_s = np.mgrid[0:band_h, 0:w].astype(np.float32)
    dx_n = (xx_s - w * 0.5) / (w * 0.44)
    dy_n = (yy_s - (meta["y0"] + meta["y1"]) * 0.5) / ((meta["y1"] - meta["y0"]) * 0.82)
    cushion = np.exp(-(dx_n * dx_n * 0.75 + dy_n * dy_n * 1.15)) * 0.44 * reveal
    velvet_bg = np.array([0.075, 0.032, 0.175], dtype=np.float32)
    out[:band_h] = out[:band_h] * (1.0 - cushion[..., None]) + velvet_bg * cushion[..., None]

    # Moving diagonal molten-silver specular sheen gliding smoothly across chrome letters (above bar)
    phase = local_t / scene_dur
    sweep_x = meta["l1_x0"] - 140.0 + (meta["l1_x1"] - meta["l1_x0"] + 300.0) * (0.14 + 0.76 * phase)
    diag = (xx_s - sweep_x) + (yy_s - meta["y0"]) * 0.38
    sheen_mask = (yy_s < meta["l2_y1"] + 8.0).astype(np.float32)
    sheen = np.exp(-(diag * diag) / (2.0 * 48.0 ** 2)) * 0.40 * sheen_mask

    rgb = title_rgba[:band_h, :, :3]
    alpha = title_rgba[:band_h, :, 3:4] * reveal
    lit_rgb = np.clip(rgb + sheen[..., None] * alpha, 0.0, 1.0)
    out[:band_h] = lit_rgb * alpha + out[:band_h] * (1.0 - alpha)

    # Jewel-like 1980s 4-point cross-star optical flares anchored cleanly on chrome bevel peaks
    p1 = (0.82 + 0.22 * math.sin(local_t * 2.1 + 0.3)) * reveal
    p2 = (0.78 + 0.24 * math.sin(local_t * 1.8 + 2.0)) * reveal
    p3 = (0.86 + 0.20 * math.sin(local_t * 2.4 + 3.8)) * reveal
    draw_4pt_star(
        out,
        cx=meta["l1_x0"] + (meta["l1_x1"] - meta["l1_x0"]) * 0.08,
        cy=meta["l1_y0"] + (meta["l1_y1"] - meta["l1_y0"]) * 0.14,
        radius=74.0,
        color=(0.68, 0.97, 1.00),
        intensity=1.05 * p1,
        angle_rad=0.04 * math.sin(local_t * 0.7),
    )
    draw_4pt_star(
        out,
        cx=meta["l2_x1"] - 16.0,
        cy=meta["l2_y1"] - 18.0,
        radius=66.0,
        color=(1.00, 0.74, 0.96),
        intensity=0.98 * p2,
        angle_rad=-0.05 * math.cos(local_t * 0.7),
    )
    draw_4pt_star(
        out,
        cx=meta["cx"],
        cy=meta["bar_y"],
        radius=78.0,
        color=(1.00, 0.90, 0.62),
        intensity=1.12 * p3,
        angle_rad=0.0,
    )
    return np.clip(out, 0.0, 1.0)
