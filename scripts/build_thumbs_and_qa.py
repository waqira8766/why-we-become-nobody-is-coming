import json
import re
import subprocess
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/kaggle/working/nobody-is-coming")
INPUTS = BASE / "inputs"
DELIV = BASE / "deliverables"
QA_DIR = BASE / "qa"
FONTS = BASE / "assets/fonts"
DELIV.mkdir(parents=True, exist_ok=True)
QA_DIR.mkdir(parents=True, exist_ok=True)

def clean_corner_watermark(bgr, portrait=False):
    h, w = bgr.shape[:2]
    out = bgr.copy()
    if portrait:
        # On 9:16 covers, AI badge / sparkle sits strictly in bottom-right [x:86%..99%, y:93%..99%]
        x0, x1 = int(w * 0.86), w
        y0, y1 = int(h * 0.93), h
        # Sample clean background just to the left of the badge
        ref = bgr[y0:y1, max(0, x0 - (x1 - x0)):x0]
        med = np.median(ref.reshape(-1, 3), axis=0)
        patch = out[y0:y1, x0:x1]
        diff = np.max(np.abs(patch.astype(np.float32) - med), axis=2)
        mask = (diff > 10).astype(np.uint8) * 255
        if mask.sum() > 0:
            mask = cv2.dilate(mask, np.ones((15, 15), np.uint8))
            out[y0:y1, x0:x1] = cv2.inpaint(patch, mask, 9, cv2.INPAINT_TELEA)
        return out
    # On 16:9 landscape thumbnails, Gemini sparkle sits inside [w*0.86..w*0.96, h*0.77..h*0.93]
    x0, x1 = int(w * 0.86), int(w * 0.96)
    y0, y1 = int(h * 0.77), int(h * 0.93)
    patch = out[y0:y1, x0:x1]
    gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY).astype(np.float32)
    bg_est = cv2.GaussianBlur(gray, (0, 0), 22)
    mask = ((gray - bg_est) > 12).astype(np.uint8) * 255
    if mask.sum() > 0:
        mask = cv2.dilate(mask, np.ones((19, 19), np.uint8))
        out[y0:y1, x0:x1] = cv2.inpaint(patch, mask, 11, cv2.INPAINT_TELEA)
    return out

def render_hook_cover(src_path, out_path, preview_path, size_wh, preview_wh, lines, dark_bg=True, top_mode=False, y_override=None):
    img = cv2.imread(str(src_path))
    assert img is not None, f"Missing {src_path}"
    img = clean_corner_watermark(img, portrait=top_mode)
    img = cv2.resize(img, size_wh, interpolation=cv2.INTER_LANCZOS4)
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)

    W, H = size_wh
    fsize = 112 if not top_mode else 104
    font = ImageFont.truetype(str(FONTS / "Montserrat-Black.ttf"), fsize)
    base_col = (247, 244, 238) if dark_bg else (22, 21, 15)
    rust_col = (200, 98, 60)
    shadow_col = (10, 10, 8) if dark_bg else (247, 244, 238)

    if top_mode:
        y = y_override if y_override is not None else 240
        for txt, is_rust in lines:
            tw = draw.textlength(txt, font=font)
            x = (W - tw) / 2
            draw.text((x + 4, y + 4), txt, font=font, fill=shadow_col)
            draw.text((x, y), txt, font=font, fill=rust_col if is_rust else base_col)
            y += int(fsize * 1.12)
    else:
        x = 64
        y = y_override if y_override is not None else 148
        for txt, is_rust in lines:
            draw.text((x + 4, y + 4), txt, font=font, fill=shadow_col)
            draw.text((x, y), txt, font=font, fill=rust_col if is_rust else base_col)
            y += int(fsize * 1.12)

    pil.save(str(out_path))
    pil.resize(preview_wh, Image.Resampling.LANCZOS).save(str(preview_path))
    print(f"[COVER OK] {out_path} + feed preview {preview_path}")

def probe_video(mp4):
    res = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt",
        "-of", "json", str(mp4)
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    return json.loads(res.stdout)

def measure_lufs(mp4):
    res = subprocess.run([
        "ffmpeg", "-i", str(mp4), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", res.stderr)
    return json.loads(m.group(0)) if m else {}

def export_montage(mp4, times, out_jpg, cols=3, thumb_w=480):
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
    # 1. Build final Thumbnail (1280x720) + 3 Vertical Covers (1080x1920)
    if (INPUTS / "THUMB-A.png").exists():
        render_hook_cover(
            INPUTS / "THUMB-A.png", DELIV / "thumbnail.png", QA_DIR / "thumbnail_160x90.png",
            (1280, 720), (160, 90), [("NOBODY", True), ("IS", False), ("COMING", False)], dark_bg=True, top_mode=False
        )
    covers = [
        ("S1-COVER-A.png", "short1_cover.png", "s1_180x320.png", [("STILL", False), ("WAITING?", True)], True, 240),
        ("S2-COVER-A.png", "short2_cover.png", "s2_180x320.png", [("YOUR EGO", False), ("SHIELD", True)], False, 155),
        ("S3-COVER-A.png", "short3_cover.png", "s3_180x320.png", [("IT WAS", False), ("UNLOCKED", True)], False, 220),
    ]
    for src, dst, prev, lines, dark, yov in covers:
        if (INPUTS / src).exists():
            render_hook_cover(INPUTS / src, DELIV / dst, QA_DIR / prev, (1080, 1920), (180, 320), lines, dark_bg=dark, top_mode=True, y_override=yov)

    # 2. Hard-Fail Delivery QA Gate on all rendered MP4s
    lp = json.loads((BASE / "plan/landscape_plan.json").read_text())
    sp = json.loads((BASE / "plan/shorts_plans.json").read_text())
    targets = [
        ("16x9", DELIV / "nobody_is_coming_16x9_master.mp4", 1920, 1080, lp["total"], BASE / "subtitles/nobody_is_coming_16x9.srt",
         [2.0, 6.0, 36.0, 98.5, 130.0, 202.0, 224.0, 298.0, 372.0, 408.0, 483.0, 610.0]),
        ("short1", DELIV / "nobody_is_coming_short1_9x16.mp4", 1080, 1920, sp["short1"]["total"], BASE / "subtitles/nobody_is_coming_short1.srt",
         [0.5, 5.5, 13.0, 26.0, 36.0, 45.0]),
        ("short2", DELIV / "nobody_is_coming_short2_9x16.mp4", 1080, 1920, sp["short2"]["total"], BASE / "subtitles/nobody_is_coming_short2.srt",
         [1.0, 15.0, 25.0, 39.0, 46.0, 50.5]),
        ("short3", DELIV / "nobody_is_coming_short3_9x16.mp4", 1080, 1920, sp["short3"]["total"], BASE / "subtitles/nobody_is_coming_short3.srt",
         [0.5, 8.0, 18.0, 27.0, 36.5, 42.0]),
    ]

    qa_report = {}
    for name, mp4, exp_w, exp_h, exp_dur, srt_p, times in targets:
        if not mp4.exists():
            qa_report[name] = {"status": "MISSING"}
            continue
        info = probe_video(mp4)
        vstr = next(s for s in info["streams"] if s["codec_type"] == "video")
        astr = next(s for s in info["streams"] if s["codec_type"] == "audio")
        dur = float(info["format"]["duration"])
        lufs = measure_lufs(mp4)
        inp_i = float(lufs.get("input_i", -99))
        checks = {
            "resolution": (vstr["width"] == exp_w and vstr["height"] == exp_h),
            "fps_30": (vstr["r_frame_rate"] == "30/1"),
            "pix_fmt_yuv420p": (vstr["pix_fmt"] == "yuv420p"),
            "duration_within_0_5s": (abs(dur - exp_dur) <= 0.5),
            "lufs_in_range": (-17.5 <= inp_i <= -14.5),
            "separate_subtitles_present": (srt_p.exists() and srt_p.stat().st_size > 100),
            "audio_present": (astr is not None),
        }
        qa_report[name] = {
            "file": str(mp4),
            "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
            "width": vstr["width"], "height": vstr["height"],
            "fps": vstr["r_frame_rate"], "duration_s": round(dur, 3),
            "expected_duration_s": exp_dur, "lufs": inp_i,
            "checks": checks,
            "passed": all(checks.values()),
        }
        export_montage(mp4, times, QA_DIR / f"qa_{name}_montage.jpg", cols=3 if name != "16x9" else 4, thumb_w=360 if exp_w < exp_h else 440)

    (QA_DIR / "qa_report.json").write_text(json.dumps(qa_report, indent=2))
    print(json.dumps(qa_report, indent=2))

if __name__ == "__main__":
    main()
