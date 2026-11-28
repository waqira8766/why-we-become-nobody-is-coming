import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.request
import urllib.error
from pathlib import Path

BASE_DIR = Path("/kaggle/working/nobody-is-coming")
AUDIO_DIR = BASE_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

RAW_SRC = Path("/tmp/opencode/uploads/e396d568-cfbe-43f8-9421-01828357ff54/Nobody_Is_Coming_Full_Voiceover.wav")
RAW_DST = AUDIO_DIR / "voiceover_raw.wav"
PROC_WAV = AUDIO_DIR / "voiceover_processed.wav"
PROC_FLAC = AUDIO_DIR / "voiceover_processed.flac"
DG_RAW = AUDIO_DIR / "deepgram_raw.json"
VO_JSON = BASE_DIR / "voiceover.json"
META_JSON = AUDIO_DIR / "audio_meta.json"

# Load DEEPGRAM_API_KEY from /kaggle/working/opencode/.env
def load_env(path="/kaggle/working/opencode/.env"):
    env = {}
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env

def run(cmd):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{res.stderr}")
    return res

def probe_duration(path):
    res = run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path)
    ])
    return float(res.stdout.strip())

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def measure_loudness(path):
    res = subprocess.run(
        ["ffmpeg", "-i", str(path), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", res.stderr)
    return json.loads(m.group(0)) if m else {}

def main():
    if not RAW_DST.exists():
        shutil.copy2(RAW_SRC, RAW_DST)
    raw_dur = probe_duration(RAW_DST)
    print(f"Raw audio duration: {raw_dur:.3f}s")

    # 7-Stage Broadcast Vocal Chain (per Why We Become playbook)
    pre_chain = ",".join([
        "aresample=48000",
        "highpass=f=80",
        "equalizer=f=220:width_type=o:width=1.2:g=2.5",
        "equalizer=f=3500:width_type=o:width=1.5:g=-2.2",
        "equalizer=f=10000:width_type=o:width=1.0:g=1.8",
        "acompressor=threshold=0.12:ratio=3.2:attack=15:release=220",
        "silenceremove=stop_periods=-1:stop_duration=0.4:stop_threshold=-45dB",
    ])

    # Pass 1: measure loudnorm stats after pre_chain for clean two-pass EBU R128 lock
    p1 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(RAW_DST), "-af", f"{pre_chain},loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", p1.stderr)
    if m:
        stats = json.loads(m.group(0))
        ln_filter = (
            f"loudnorm=I=-16:LRA=11:TP=-1.0:linear=true:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}"
        )
    else:
        ln_filter = "loudnorm=I=-16:LRA=11:TP=-1.0"

    full_chain = f"{pre_chain},{ln_filter}"
    run([
        "ffmpeg", "-y", "-i", str(RAW_DST),
        "-af", full_chain,
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le",
        str(PROC_WAV)
    ])
    run([
        "ffmpeg", "-y", "-i", str(PROC_WAV),
        "-c:a", "flac",
        str(PROC_FLAC)
    ])

    proc_dur = probe_duration(PROC_WAV)
    proc_hash = sha256_file(PROC_WAV)
    final_lufs = measure_loudness(PROC_WAV)
    print(f"Processed audio duration: {proc_dur:.3f}s | LUFS: {final_lufs.get('input_i')} | TP: {final_lufs.get('input_tp')}")

    meta = {
        "raw_path": str(RAW_DST),
        "raw_duration_s": round(raw_dur, 3),
        "processed_wav": str(PROC_WAV),
        "processed_flac": str(PROC_FLAC),
        "processed_duration_s": round(proc_dur, 3),
        "processed_sha256": proc_hash,
        "loudness": final_lufs,
    }
    META_JSON.write_text(json.dumps(meta, indent=2))

    # Call Deepgram nova-3
    env = load_env()
    dg_key = env["DEEPGRAM_API_KEY"]
    url = "https://api.deepgram.com/v1/listen?model=nova-3&smart_format=true&punctuate=true&paragraphs=true&utterances=true"
    audio_bytes = PROC_FLAC.read_bytes()
    req = urllib.request.Request(
        url,
        data=audio_bytes,
        headers={
            "Authorization": f"Token {dg_key}",
            "Content-Type": "audio/flac",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            dg_data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Deepgram HTTP {e.code}: {body}")

    DG_RAW.write_text(json.dumps(dg_data, indent=2))

    alt = dg_data["results"]["channels"][0]["alternatives"][0]
    words = [
        {
            "word": w.get("word", ""),
            "punctuated_word": w.get("punctuated_word", w.get("word", "")),
            "start": round(float(w["start"]), 3),
            "end": round(float(w["end"]), 3),
            "confidence": round(float(w.get("confidence", 0.0)), 4),
        }
        for w in alt.get("words", [])
    ]
    utterances = [
        {
            "start": round(float(u["start"]), 3),
            "end": round(float(u["end"]), 3),
            "transcript": u.get("transcript", ""),
        }
        for u in dg_data["results"].get("utterances", [])
    ]
    vo = {
        "audio_file": str(PROC_WAV),
        "audio_sha256": proc_hash,
        "duration": round(proc_dur, 3),
        "model": "nova-3",
        "transcript": alt.get("transcript", ""),
        "word_count": len(words),
        "words": words,
        "utterances": utterances,
    }
    VO_JSON.write_text(json.dumps(vo, indent=2))
    print(f"SUCCESS: Deepgram nova-3 transcribed {len(words)} words across {len(utterances)} utterances -> {VO_JSON}")

if __name__ == "__main__":
    main()
