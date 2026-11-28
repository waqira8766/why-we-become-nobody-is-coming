"""v3 runner QA: probes the 4 v3 MP4s (resolution/fps/pixfmt/duration/LUFS), exports encoded
frame montages incl. transition midpoints, and writes qa/qa_report_v3.json. Runs on the GH runner."""
import json
import re
import subprocess
from pathlib import Path
import cv2
import numpy as np

BASE = Path(__file__).resolve().parents[1]
DELIV = BASE / "deliverables"
QA = BASE / "qa"
QA.mkdir(exist_ok=True)


def probe(mp4):
    res = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt",
        "-of", "json", str(mp4)
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    return json.loads(res.stdout)


def measure_lufs(mp4):
    res = subprocess.run(
        ["ffmpeg", "-i", str(mp4), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", res.stderr)
    return json.loads(m.group(0)) if m else {}


def montage(mp4, times, out_jpg, cols=4, thumb_w=480):
    cap = cv2.VideoCapture(str(mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round(t * fps))))
        ok, fr = cap.read()
        if ok:
            h, w = fr.shape[:2]
            th = int(round(h * (thumb_w / w)))
            sm = cv2.resize(fr, (thumb_w, th), interpolation=cv2.INTER_AREA)
            cv2.putText(sm, f"{t:6.2f}s", (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (60, 98, 200), 2)
            frames.append(sm)
    cap.release()
    if not frames:
        return
    rows = (len(frames) + cols - 1) // cols
    th, tw = frames[0].shape[:2]
    grid = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
    for idx, fr in enumerate(frames):
        r, c = divmod(idx, cols)
        grid[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = fr
    cv2.imwrite(str(out_jpg), grid, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"[QA MONTAGE] {out_jpg} ({len(frames)} frames)")


def main():
    lp = json.loads((BASE / "plan/landscape_plan_v2.json").read_text())
    sp = json.loads((BASE / "plan/shorts_plans_v2.json").read_text())
    targets = [
        ("16x9", DELIV / "nobody_is_coming_16x9_master_v3.mp4", 1920, 1080, lp["total"],
         [6.2, 33.7, 86.0, 130.5, 226.5, 308.0, 372.6, 439.6, 463.5, 483.7, 588.0, 614.5]),
        ("short1", DELIV / "nobody_is_coming_short1_9x16_v3.mp4", 1080, 1920, sp["short1"]["total"],
         [0.6, 5.4, 13.5, 25.0, 35.8, 45.2]),
        ("short2", DELIV / "nobody_is_coming_short2_9x16_v3.mp4", 1080, 1920, sp["short2"]["total"],
         [1.2, 16.5, 24.5, 39.8, 47.5, 50.6]),
        ("short3", DELIV / "nobody_is_coming_short3_9x16_v3.mp4", 1080, 1920, sp["short3"]["total"],
         [0.8, 7.6, 26.8, 32.5, 38.8, 42.2]),
    ]
    qa = {}
    for name, mp4, exp_w, exp_h, exp_dur, times in targets:
        if not mp4.exists():
            qa[name] = {"status": "MISSING"}
            continue
        info = probe(mp4)
        v = next(s for s in info["streams"] if s["codec_type"] == "video")
        a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
        dur = float(info["format"]["duration"])
        lufs = measure_lufs(mp4)
        inp_i = float(lufs.get("input_i", -99))
        checks = {
            "resolution": (v["width"] == exp_w and v["height"] == exp_h),
            "fps_30": (v["r_frame_rate"] == "30/1"),
            "pix_fmt_yuv420p": (v["pix_fmt"] == "yuv420p"),
            "duration_within_0_5s": (abs(dur - exp_dur) <= 0.5),
            "lufs_in_range": (-17.5 <= inp_i <= -14.5),
            "audio_present": (a is not None),
        }
        qa[name] = {
            "file": str(mp4),
            "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
            "width": v["width"], "height": v["height"], "fps": v["r_frame_rate"],
            "duration_s": round(dur, 3), "expected_duration_s": exp_dur,
            "lufs": inp_i, "checks": checks, "passed": all(checks.values()),
        }
        montage(mp4, times, QA / f"qa_{name}_v3_montage.jpg", cols=4 if name == "16x9" else 3,
                thumb_w=480 if name == "16x9" else 360)
    (QA / "qa_report_v3.json").write_text(json.dumps(qa, indent=2))
    print(json.dumps(qa, indent=2))
    if not all(q.get("passed") for q in qa.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
