"""Procedural 1980s New Age space-fantasy stereo synthesizer (48 kHz WAV).

Generates a continuous 56-second original soundtrack synced to the 8 x 7.0s
scenes of 'ASTRAL VEIL' using pure NumPy DSP: detuned analog poly-synth pads,
DX7-style FM crystal bell arpeggios, resonant cosmic sub-bass, astral shimmer
risers at scene boundaries, and a stereo multi-tap reverb/delay tail.
"""

from __future__ import annotations

import math
import wave
from pathlib import Path
import numpy as np

SAMPLE_RATE = 48000
DURATION_SEC = 56.0
SCENE_SEC = 7.0


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _poly_pad_note(
    n_samples: int,
    freq: float,
    sr: int,
    detune_cents: tuple[float, ...] = (-9.0, 0.0, 9.5),
    brightness: float = 1.0,
    phase_seed: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Warm 1980s analog poly-synth voice using band-limited harmonic synthesis."""
    t = np.arange(n_samples, dtype=np.float64) / sr
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    # Gentle LFO filter shimmer
    lfo = 0.5 + 0.5 * np.sin(2.0 * math.pi * 0.19 * t + phase_seed)

    for idx, cents in enumerate(detune_cents):
        f = freq * (2.0 ** (cents / 1200.0))
        ph = phase_seed + idx * 1.37
        # Analog saw/triangle blend via soft upper harmonics (LPF-shaped)
        sig = (
            1.00 * np.sin(2.0 * math.pi * f * t + ph)
            + (0.42 * brightness) * np.sin(2.0 * math.pi * 2.0 * f * t + ph * 1.4)
            + (0.24 * brightness * (0.6 + 0.4 * lfo)) * np.sin(2.0 * math.pi * 3.0 * f * t + ph * 1.9)
            + (0.13 * brightness * (0.4 + 0.6 * lfo)) * np.sin(2.0 * math.pi * 4.0 * f * t + ph * 2.3)
            + (0.06 * brightness * lfo) * np.sin(2.0 * math.pi * 5.0 * f * t + ph * 2.7)
        )
        pan = 0.25 + 0.5 * (idx / max(1, len(detune_cents) - 1))
        left += sig * math.cos(pan * math.pi * 0.5)
        right += sig * math.sin(pan * math.pi * 0.5)

    scale = 1.0 / len(detune_cents)
    return left * scale, right * scale


def _fm_crystal_bell(freq: float, dur: float, sr: int, velocity: float = 1.0) -> np.ndarray:
    """Classic 1980s DX7-inspired crystalline FM chime."""
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float64) / sr
    # Inharmonic crystalline bell ratio (3.5x + octave shimmer)
    mod_freq = freq * 3.5
    mod_index = 2.4 * np.exp(-t * 4.2)
    carrier = np.sin(2.0 * math.pi * freq * t + mod_index * np.sin(2.0 * math.pi * mod_freq * t))
    shimmer = 0.28 * np.sin(2.0 * math.pi * freq * 2.0 * t) * np.exp(-t * 2.8)
    attack = np.minimum(1.0, t / 0.008)
    decay = np.exp(-t * 2.15)
    return velocity * (carrier + shimmer) * attack * decay


def _stereo_reverb(left: np.ndarray, right: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    """Lush multi-tap stereo cosmic reverb/delay using vectorized shifted sums."""
    wet_l = np.zeros_like(left)
    wet_r = np.zeros_like(right)
    taps = [
        (0.083, 0.26, True),
        (0.149, 0.21, False),
        (0.237, 0.17, True),
        (0.351, 0.14, False),
        (0.517, 0.11, True),
        (0.733, 0.08, False),
        (1.021, 0.055, True),
    ]
    n = len(left)
    for delay_sec, gain, swap in taps:
        d = int(delay_sec * sr)
        if d >= n:
            continue
        if swap:
            wet_l[d:] += right[:-d] * gain
            wet_r[d:] += left[:-d] * gain
        else:
            wet_l[d:] += left[:-d] * gain
            wet_r[d:] += right[:-d] * gain

    # Soft low-pass smoothing on reverb tail (simple 5-tap moving average)
    kernel = np.array([0.12, 0.22, 0.32, 0.22, 0.12], dtype=np.float64)
    wet_l = np.convolve(wet_l, kernel, mode="same")
    wet_r = np.convolve(wet_r, kernel, mode="same")
    return left + 0.62 * wet_l, right + 0.62 * wet_r


def synthesize_soundtrack(output_wav: Path, duration_sec: float = DURATION_SEC) -> Path:
    """Synthesize the full 8-scene 1980s New Age space-fantasy soundtrack."""
    sr = SAMPLE_RATE
    total_samples = int(round(duration_sec * sr))
    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)

    # 8 scenes (7.0s each) — Lydian / cosmic space-magic chord progression (MIDI notes)
    # (pad_notes, bass_midi, arp_notes, pad_brightness, arp_rate_hz, energy)
    scenes = [
        # Scene 1: Hero Hook (F#m9 -> cosmic mystery)
        ([54, 61, 64, 68, 73], 42, [66, 69, 73, 76, 80, 76, 73, 69], 0.95, 2.5, 0.85),
        # Scene 2: Crystal Sanctuary (Dmaj9 -> luminous expanse)
        ([50, 57, 61, 64, 66], 38, [62, 66, 69, 73, 76, 78, 73, 69], 1.10, 2.8, 0.88),
        # Scene 3: Astrolabe Altar (Bm9 -> crystalline wonder)
        ([47, 54, 57, 61, 66], 35, [71, 74, 78, 81, 85, 81, 78, 74], 1.05, 3.0, 0.82),
        # Scene 4: Astral Guardian Awakens (G#m9 -> dark awe & tension)
        ([44, 51, 56, 59, 63, 68], 32, [68, 71, 75, 78, 80, 75, 71, 68], 1.35, 3.6, 1.00),
        # Scene 5: Weaving the Star-Sigil (Emaj9#11 -> blazing spell climax)
        ([52, 59, 63, 66, 70, 76], 40, [64, 68, 71, 75, 78, 82, 83, 78], 1.50, 4.5, 1.08),
        # Scene 6: Astral Gate Flight (F#maj9 -> triumphant ascent)
        ([54, 61, 65, 68, 73, 78], 42, [66, 70, 73, 77, 80, 85, 80, 77], 1.45, 4.0, 1.05),
        # Scene 7: Sea of Singing Crystals (Amaj9 -> serene celestial horizon)
        ([45, 52, 56, 59, 64, 68], 33, [69, 73, 76, 80, 83, 80, 76, 73], 1.00, 2.2, 0.80),
        # Scene 8: Returning Hero Finale (F#add9 -> iconic triumphant resolve)
        ([54, 61, 66, 68, 73, 78], 42, [66, 73, 78, 80, 85, 90, 85, 78], 1.35, 2.6, 1.02),
    ]

    scene_len = duration_sec / len(scenes)
    rng = np.random.default_rng(1984)

    for s_idx, (chord, bass_midi, arp_notes, bright, arp_hz, energy) in enumerate(scenes):
        t0 = s_idx * scene_len
        t1 = min(duration_sec, (s_idx + 1) * scene_len + 0.85)  # overlap tail for lush crossfade
        i0 = int(round(t0 * sr))
        i1 = min(total_samples, int(round(t1 * sr)))
        n = i1 - i0
        if n <= 0:
            continue

        # Smooth envelope (fast 0.15s bloom on Scene 1 so audio starts alive immediately)
        t_local = np.arange(n, dtype=np.float64) / sr
        fade_in = 0.18 if s_idx == 0 else 0.75
        fade_out = 1.25 if s_idx == len(scenes) - 1 else 0.90
        env = np.minimum(1.0, t_local / fade_in) * np.minimum(1.0, np.maximum(0.0, (t1 - t0 - t_local) / fade_out))
        env = np.sin(env * math.pi * 0.5)  # equal-power curve

        # 1. Lush poly-synth chord pad
        pad_l = np.zeros(n, dtype=np.float64)
        pad_r = np.zeros(n, dtype=np.float64)
        for c_i, midi in enumerate(chord):
            vl, vr = _poly_pad_note(n, midi_to_hz(midi), sr, brightness=bright, phase_seed=s_idx * 3.1 + c_i * 0.9)
            pad_l += vl
            pad_r += vr
        pad_gain = 0.145 * energy / math.sqrt(len(chord))
        left[i0:i1] += pad_l * env * pad_gain
        right[i0:i1] += pad_r * env * pad_gain

        # 2. Warm analog sub-bass with subtle octave pulse
        bass_f = midi_to_hz(bass_midi)
        pulse = 0.78 + 0.22 * np.sin(2.0 * math.pi * (0.5 if s_idx not in (3, 4, 5) else 1.15) * t_local)
        bass = (
            0.85 * np.sin(2.0 * math.pi * bass_f * t_local)
            + 0.22 * np.sin(2.0 * math.pi * 2.0 * bass_f * t_local)
        ) * pulse * env * (0.16 * energy)
        left[i0:i1] += bass
        right[i0:i1] += bass

        # 3. Sparkling FM crystal bell arpeggio
        step_sec = 1.0 / arp_hz
        n_steps = int((scene_len - 0.15) / step_sec)
        for k in range(n_steps):
            note_t = t0 + 0.18 + k * step_sec
            start_idx = int(round(note_t * sr))
            if start_idx >= total_samples:
                break
            midi = arp_notes[k % len(arp_notes)]
            # Occasional sparkling octave-up accent
            if k % 5 == 4:
                midi += 12
            bell = _fm_crystal_bell(midi_to_hz(midi), dur=1.45, sr=sr, velocity=0.065 * energy)
            end_idx = min(total_samples, start_idx + len(bell))
            seg = bell[: end_idx - start_idx]
            pan = 0.22 + 0.56 * ((k % 7) / 6.0)
            left[start_idx:end_idx] += seg * math.cos(pan * math.pi * 0.5)
            right[start_idx:end_idx] += seg * math.sin(pan * math.pi * 0.5)

        # 4. Celestial stardust shimmer whoosh at scene transition
        if s_idx > 0:
            w_dur = 1.4
            w_n = int(w_dur * sr)
            w_start = max(0, i0 - int(0.55 * sr))
            w_end = min(total_samples, w_start + w_n)
            wn = w_end - w_start
            if wn > 0:
                wt = np.arange(wn, dtype=np.float64) / sr
                w_env = np.sin(math.pi * wt / (wn / sr)) ** 2
                # Filtered cosmic shimmer chord sweep
                sweep_f = 520.0 + 960.0 * (wt / w_dur)
                phase = 2.0 * math.pi * np.cumsum(sweep_f) / sr
                noise = rng.standard_normal(wn)
                # Smooth noise into soft airy breath
                air = np.convolve(noise, np.ones(19) / 19.0, mode="same")
                shimmer = (0.018 * np.sin(phase) + 0.022 * air) * w_env
                left[w_start:w_end] += shimmer
                right[w_start:w_end] += shimmer * 0.92

    # 5. Stereo lush cosmic reverb + soft mastering limiter
    left, right = _stereo_reverb(left, right, sr)

    # Gentle final tail fade only in last 0.6s so ending rings cleanly
    tail = int(0.6 * sr)
    if tail < total_samples:
        fade = np.linspace(1.0, 0.0, tail)
        left[-tail:] *= fade
        right[-tail:] *= fade

    # Soft tanh saturation + peak normalize to -1.5 dBFS
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    target = 0.84
    left = np.tanh((left / peak) * 1.15) * (target / math.tanh(1.15))
    right = np.tanh((right / peak) * 1.15) * (target / math.tanh(1.15))

    stereo = np.stack([left, right], axis=1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return output_wav


if __name__ == "__main__":
    out = Path("/tmp/astral_veil_test.wav")
    synthesize_soundtrack(out)
    print(f"Synthesized {out} ({out.stat().st_size:,} bytes)")
