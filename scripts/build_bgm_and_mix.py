import json
import math
import subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

BASE = Path("/kaggle/working/nobody-is-coming")
AUDIO_DIR = BASE / "audio"
FX_OUT = BASE / "work/fx_out"
MIX_DIR = BASE / "work/audio_mix"
MIX_DIR.mkdir(parents=True, exist_ok=True)

SR = 48000

def generate_ambient_lofi_bed(duration_s, out_wav):
    """Synthesize a warm, restrained, zero-copyright lo-fi electric-piano pad bed at 48kHz."""
    if out_wav.exists() and out_wav.stat().st_size > 100000:
        return
    n = int(math.ceil(duration_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    # Warm contemplative minor9 progression (Am9 -> Fmaj7 -> Dm9 -> Em7, 8s per chord = 32s loop)
    chords = [
        [220.00, 261.63, 329.63, 392.00, 493.88],
        [174.61, 220.00, 261.63, 329.63, 392.00],
        [146.83, 174.61, 220.00, 261.63, 329.63],
        [164.81, 196.00, 246.94, 293.66, 392.00],
    ]
    bar_len = 8.0
    sig = np.zeros(n, dtype=np.float32)
    # Synthesize 32s seamless loop and tile for speed & low RAM
    loop_s = bar_len * len(chords)
    ln = int(loop_s * SR)
    lt = np.arange(ln, dtype=np.float32) / SR
    loop = np.zeros(ln, dtype=np.float32)
    for ci, freqs in enumerate(chords):
        i0 = int(ci * bar_len * SR)
        i1 = int((ci + 1) * bar_len * SR)
        tt = lt[i0:i1] - ci * bar_len
        env = np.minimum(1.0, tt / 1.2) * np.exp(-tt * 0.16) * np.minimum(1.0, (bar_len - tt) / 0.8)
        pad = np.zeros_like(tt)
        for f in freqs:
            pad += 0.14 * np.sin(2 * np.pi * f * tt) + 0.03 * np.sin(2 * np.pi * (f * 2) * tt)
        # Subtle warm sub-bass root
        pad += 0.16 * np.sin(2 * np.pi * (freqs[0] * 0.5) * tt)
        loop[i0:i1] = pad * env

    # Low-pass filter for warm lo-fi tone (cut harshness above 1100 Hz)
    b, a = butter(3, 1100 / (SR / 2), btype="low")
    loop = filtfilt(b, a, loop).astype(np.float32)
    # Soft analog warmth
    rng = np.random.default_rng(42)
    crackle = rng.normal(0, 0.0018, ln).astype(np.float32)
    loop = np.tanh((loop + crackle) * 1.1) * 0.55

    reps = int(math.ceil(n / ln))
    sig = np.tile(loop, reps)[:n]
    # Gentle 2s fade in / 2.5s fade out
    fi = min(n, int(2.0 * SR))
    fo = min(n, int(2.5 * SR))
    sig[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    sig[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    wavfile.write(str(out_wav), SR, np.clip(sig * 32767, -32768, 32767).astype(np.int16))

def load_mono_f32(path, target_len=None):
    sr, data = wavfile.read(str(path))
    assert sr == SR, f"Expected {SR}Hz, got {sr}Hz in {path}"
    if data.ndim > 1:
        data = data.mean(axis=1)
    x = data.astype(np.float32) / 32768.0
    if target_len is not None:
        if len(x) < target_len:
            x = np.pad(x, (0, target_len - len(x)))
        else:
            x = x[:target_len]
    return x

def sidechain_duck_100hz(vo, bgm, duck_db=-22.0, open_db=-14.0):
    """Smooth speech ducking at 100Hz control rate (per playbook — avoids huge full-rate convolutions)."""
    hop = SR // 100
    n_ctrl = int(math.ceil(len(vo) / hop))
    vo_pad = np.pad(vo, (0, n_ctrl * hop - len(vo)))
    rms = np.sqrt(np.mean(vo_pad.reshape(n_ctrl, hop) ** 2, axis=1))
    # Smooth attack/release envelope at 100Hz
    env = np.zeros(n_ctrl, dtype=np.float32)
    cur = 0.0
    for i in range(n_ctrl):
        active = 1.0 if rms[i] > 0.012 else 0.0
        alpha = 0.22 if active > cur else 0.045
        cur += alpha * (active - cur)
        env[i] = cur
    gain_duck = 10 ** (duck_db / 20.0)
    gain_open = 10 ** (open_db / 20.0)
    ctrl_gain = gain_open * (1.0 - env) + gain_duck * env
    full_gain = np.repeat(ctrl_gain, hop)[:len(bgm)]
    return bgm * full_gain

def loudnorm_lock(in_wav, out_wav):
    # Two-pass EBU R128 lock strictly to -16 LUFS
    p1 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(in_wav), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
    )
    import re
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", p1.stderr)
    if m:
        st = json.loads(m.group(0))
        af = (
            f"loudnorm=I=-16:LRA=11:TP=-1.0:linear=true:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}"
        )
    else:
        af = "loudnorm=I=-16:LRA=11:TP=-1.0"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(in_wav), "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True
    )

def mix_target(name, vo_path, t0, t1, total_dur, sfx_path):
    raw_mix = MIX_DIR / f"{name}_pre.wav"
    final_wav = MIX_DIR / f"{name}_master.wav"
    bed_wav = MIX_DIR / f"{name}_bgm.wav"
    generate_ambient_lofi_bed(total_dur, bed_wav)

    n_total = int(round(total_dur * SR))
    vo_full = load_mono_f32(vo_path)
    i0, i1 = int(round(t0 * SR)), int(round(t1 * SR))
    vo_slice = vo_full[i0:min(len(vo_full), i1)].copy()
    # Gentle 15ms edge fade on Short slices so cuts never click
    if t0 > 0:
        fe = min(len(vo_slice), int(0.015 * SR))
        vo_slice[:fe] *= np.linspace(0, 1, fe, dtype=np.float32)
        vo_slice[-fe:] *= np.linspace(1, 0, fe, dtype=np.float32)
    vo = np.zeros(n_total, dtype=np.float32)
    vo[:min(n_total, len(vo_slice))] = vo_slice[:min(n_total, len(vo_slice))]

    bgm = load_mono_f32(bed_wav, n_total)
    bgm_ducked = sidechain_duck_100hz(vo, bgm, duck_db=-22.0, open_db=-15.0)
    sfx = load_mono_f32(sfx_path, n_total) if sfx_path.exists() else np.zeros(n_total, dtype=np.float32)

    mixed = np.clip(vo + bgm_ducked + sfx * 0.65, -0.98, 0.98)
    wavfile.write(str(raw_mix), SR, (mixed * 32767).astype(np.int16))
    loudnorm_lock(raw_mix, final_wav)
    print(f"[MIXED] {name} -> {final_wav} ({total_dur:.2f}s)", flush=True)

def main():
    lp = json.loads((BASE / "plan/landscape_plan.json").read_text())
    sp = json.loads((BASE / "plan/shorts_plans.json").read_text())
    vo_wav = AUDIO_DIR / "voiceover_processed.wav"

    mix_target("16x9", vo_wav, 0.0, lp["vo_end"], lp["total"], FX_OUT / "tonejs_sfx_16x9.wav")
    for skey, sdata in sp.items():
        mix_target(skey, vo_wav, sdata["source_t0"], sdata["source_t1"], sdata["total"], FX_OUT / f"tonejs_sfx_{skey}.wav")

if __name__ == "__main__":
    main()
