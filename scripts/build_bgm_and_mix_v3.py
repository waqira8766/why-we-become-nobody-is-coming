"""v3 audio mix: REAL CC0 music (Erokia 'Ambient Piano Loop', freesound #425985, CC0) tiled with
equal-power crossfades, low-passed to sit under the narration, 100Hz-rate sidechain ducking (-22dB),
Tone.js SFX stems mixed at 0.6, two-pass EBU R128 lock to -16 LUFS. Zero synthesized music."""
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

BASE = Path(__file__).resolve().parents[1]
AUDIO_DIR = BASE / "audio"
FX_OUT = BASE / "work/fx_out_v2"
MIX_DIR = BASE / "work/audio_mix_v3"
SRC_PIANO = BASE / "assets/opensrc/audio/piano_loop_c.mp3"
MUSIC_CREDIT = "Ambient Piano Loop by Peng Punker (youkon) — CC0, freesound.org #425985"

SR = 48000
XFADE_S = 2.0


def decode_mono_f32(path, sr=SR):
    fd, tmp = tempfile.mkstemp(suffix=".wav", prefix="wwb_dec_")
    os.close(fd)
    out = Path(tmp)
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", str(out)],
            check=True,
        )
        sr2, data = wavfile.read(str(out))
    finally:
        out.unlink(missing_ok=True)
    assert sr2 == sr
    if data.ndim > 1:
        data = data.mean(axis=1)
    return data.astype(np.float32) / 32768.0


def tile_with_xfade(loop, total_samples):
    """Seamless equal-power crossfade tiling of the CC0 loop."""
    lx = int(XFADE_S * SR)
    ln = len(loop)
    out = np.zeros(total_samples, dtype=np.float32)
    pos = 0
    prev_tail = None
    while pos < total_samples:
        chunk = loop.copy()
        if prev_tail is not None and lx > 0:
            n = min(lx, len(chunk), total_samples - pos)
            t = np.linspace(0, 1, n, dtype=np.float32)
            # equal-power crossfade
            chunk[:n] = prev_tail[:n] * np.cos(t * math.pi / 2) + chunk[:n] * np.sin(t * math.pi / 2)
        end = min(len(chunk), total_samples - pos)
        out[pos:pos + end] += chunk[:end]
        pos += ln
        prev_tail = chunk[-lx:].copy() if lx > 0 else None
    return out


def lowpass(x, hz, order=3):
    b, a = butter(order, hz / (SR / 2), btype="low")
    return filtfilt(b, a, x).astype(np.float32)


def sidechain_duck_100hz(vo, bgm, duck_db=-22.0, open_db=-14.5):
    hop = SR // 100
    n_ctrl = int(math.ceil(len(vo) / hop))
    vo_pad = np.pad(vo, (0, n_ctrl * hop - len(vo)))
    rms = np.sqrt(np.mean(vo_pad.reshape(n_ctrl, hop) ** 2, axis=1))
    env = np.zeros(n_ctrl, dtype=np.float32)
    cur = 0.0
    for i in range(n_ctrl):
        active = 1.0 if rms[i] > 0.011 else 0.0
        alpha = 0.22 if active > cur else 0.045
        cur += alpha * (active - cur)
        env[i] = cur
    ctrl_gain = (10 ** (open_db / 20.0)) * (1.0 - env) + (10 ** (duck_db / 20.0)) * env
    full_gain = np.repeat(ctrl_gain, hop)[:len(bgm)]
    return bgm * full_gain


def loudnorm_lock(in_wav, out_wav):
    p1 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(in_wav), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
    )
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
        check=True,
    )


def load_slice(vo_path, t0, t1):
    full = decode_mono_f32(vo_path)
    i0, i1 = int(round(t0 * SR)), int(round(t1 * SR))
    x = full[i0:min(len(full), i1)].copy()
    fe = min(len(x), int(0.015 * SR))
    if t0 > 0 and fe > 0:
        x[:fe] *= np.linspace(0, 1, fe, dtype=np.float32)
        x[-fe:] *= np.linspace(1, 0, fe, dtype=np.float32)
    return x


def mix_target(name, vo_path, t0, t1, total_dur, sfx_path):
    MIX_DIR.mkdir(parents=True, exist_ok=True)
    raw_mix = MIX_DIR / f"{name}_pre.wav"
    final_wav = MIX_DIR / f"{name}_master.wav"

    n_total = int(round(total_dur * SR))
    vo_slice = load_slice(vo_path, t0, t1)
    vo = np.zeros(n_total, dtype=np.float32)
    vo[:min(n_total, len(vo_slice))] = vo_slice[:min(n_total, len(vo_slice))]

    piano = decode_mono_f32(SRC_PIANO)
    piano = lowpass(piano, 2400.0)
    bed = tile_with_xfade(piano, n_total)
    bed = lowpass(bed, 2000.0)
    fi = min(n_total, int(2.0 * SR))
    fo = min(n_total, int(2.5 * SR))
    bed[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    bed[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)

    bed_ducked = sidechain_duck_100hz(vo, bed)
    sfx = decode_mono_f32(sfx_path, SR) if sfx_path.exists() else np.zeros(n_total, dtype=np.float32)
    sfx = sfx[:n_total] if len(sfx) >= n_total else np.pad(sfx, (0, n_total - len(sfx)))

    mixed = np.clip(vo + bed_ducked + sfx * 0.6, -0.98, 0.98)
    wavfile.write(str(raw_mix), SR, (mixed * 32767).astype(np.int16))
    loudnorm_lock(raw_mix, final_wav)
    print(f"[MIXED v3] {name} -> {final_wav} ({total_dur:.2f}s) | music: {MUSIC_CREDIT}", flush=True)


def main():
    lp = json.loads((BASE / "plan/landscape_plan_v2.json").read_text())
    sp = json.loads((BASE / "plan/shorts_plans_v2.json").read_text())
    vo_wav = AUDIO_DIR / "voiceover_processed.wav"

    mix_target("16x9", vo_wav, 0.0, lp["vo_end"], lp["total"], FX_OUT / "tonejs_sfx_16x9.wav")
    for skey, sdata in sp.items():
        mix_target(skey, vo_wav, sdata["source_t0"], sdata["source_t1"], sdata["total"], FX_OUT / f"tonejs_sfx_{skey}.wav")
    (MIX_DIR / "MUSIC_CREDIT.txt").write_text(MUSIC_CREDIT + "\n")


if __name__ == "__main__":
    main()
