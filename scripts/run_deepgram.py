import json
import urllib.request
from pathlib import Path

import os

dg_key = os.environ["DEEPGRAM_API_KEY"]

base = Path("/kaggle/working/nobody-is-coming")
flac = base / "audio/voiceover_processed.flac"
meta = json.loads((base / "audio/audio_meta.json").read_text())

url = "https://api.deepgram.com/v1/listen?model=nova-3&smart_format=true&punctuate=true&paragraphs=true&utterances=true"
req = urllib.request.Request(
    url,
    data=flac.read_bytes(),
    headers={
        "Authorization": f"Token {dg_key}",
        "Content-Type": "audio/flac",
    },
    method="POST",
)
with urllib.request.urlopen(req, timeout=180) as resp:
    dg = json.loads(resp.read().decode("utf-8"))

(base / "audio/deepgram_raw.json").write_text(json.dumps(dg, indent=2))
alt = dg["results"]["channels"][0]["alternatives"][0]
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
    for u in dg["results"].get("utterances", [])
]
paragraphs = []
for p_obj in alt.get("paragraphs", {}).get("paragraphs", []):
    sents = [
        {"start": round(float(s["start"]), 3), "end": round(float(s["end"]), 3), "text": s["text"]}
        for s in p_obj.get("sentences", [])
    ]
    paragraphs.append({
        "start": round(float(p_obj["start"]), 3),
        "end": round(float(p_obj["end"]), 3),
        "sentences": sents,
    })

vo = {
    "audio_file": meta["processed_wav"],
    "audio_sha256": meta["processed_sha256"],
    "duration": meta["processed_duration_s"],
    "model": "nova-3",
    "transcript": alt.get("transcript", ""),
    "word_count": len(words),
    "words": words,
    "utterances": utterances,
    "paragraphs": paragraphs,
}
(base / "voiceover.json").write_text(json.dumps(vo, indent=2))

lines_out = []
for p in paragraphs:
    for s in p["sentences"]:
        lines_out.append(f"[{s['start']:7.2f}s - {s['end']:7.2f}s] {s['text']}")
    lines_out.append("")
(base / "transcript_timed.txt").write_text("\n".join(lines_out) + "\n")
(base / "transcript.txt").write_text(alt.get("transcript", "") + "\n")

avg_conf = sum(w["confidence"] for w in words) / max(1, len(words))
low_conf = [w for w in words if w["confidence"] < 0.85]
print(f"SUCCESS: {len(words)} words, {len(utterances)} utterances, {len(paragraphs)} paragraphs, avg_conf={avg_conf:.4f}, low_conf(<0.85)={len(low_conf)}")
