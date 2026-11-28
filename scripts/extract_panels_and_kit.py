import json
import os
import sys
from pathlib import Path
import cv2
import numpy as np

BASE = Path("/kaggle/working/nobody-is-coming")
INPUTS = BASE / "inputs"
WORK = BASE / "work"
LAYERS = WORK / "layers"
NATIVE = WORK / "native"
QA_GRID = WORK / "qa_grid"
KIT_OUT = WORK / "kit"
for d in (LAYERS, NATIVE, QA_GRID, KIT_OUT):
    d.mkdir(parents=True, exist_ok=True)

REPORT_PATH = WORK / "upscale_report.json"

import os as _os
UPSCALE = float(_os.environ.get("WWB_UPSCALE", "4"))
def upscale_4x(img):
    k = int(UPSCALE)
    l = cv2.resize(img, (img.shape[1] * k, img.shape[0] * k), interpolation=cv2.INTER_LANCZOS4)
    sharp = cv2.addWeighted(l, 1.14, cv2.GaussianBlur(l, (0, 0), 0.9), -0.14, 0)
    return sharp, f"lanczos{int(UPSCALE)}x-unsharp"

def remove_corner_sparkle(img):
    h, w = img.shape[:2]
    bw, bh = max(24, int(w * 0.055)), max(24, int(h * 0.075))
    patch_l = img[h - bh:h, max(0, w - 2 * bw):w - bw]
    patch_t = img[max(0, h - 2 * bh):h - bh, w - bw:w]
    med = np.median(np.concatenate([patch_l.reshape(-1, 3), patch_t.reshape(-1, 3)]), axis=0)
    corner = img[h - bh:h, w - bw:w]
    diff = np.max(np.abs(corner.astype(np.float32) - med), axis=2)
    mask = (diff > 18).astype(np.uint8) * 255
    if mask.sum() > 0:
        mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
        out = img.copy()
        out[h - bh:h, w - bw:w] = cv2.inpaint(corner, mask, 5, cv2.INPAINT_TELEA)
        return out
    return img

def detect_grid_boxes(img, rows, cols):
    """Ink-border-aware panel detector: locates actual drawn rectangular frames first,
    then falls back to dark-line-guided row/col gutter detection so white margins never fool the crop."""
    H, W = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Detect crisp dark ink borders
    dark = (gray < 150).astype(np.uint8) * 255
    # Close tiny gaps along borders
    dark_closed = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cnts, _ = cv2.findContours(dark_closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    exp_w, exp_h = W / cols, H / rows
    boxes = []
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        if 0.62 * exp_w <= w <= 1.15 * exp_w and 0.55 * exp_h <= h <= 1.15 * exp_h:
            boxes.append((x, y, x + w, y + h))
    if len(boxes) == rows * cols:
        # Sort into row-major order cleanly
        boxes.sort(key=lambda b: b[1])
        ordered = []
        for r in range(rows):
            row_b = sorted(boxes[r * cols:(r + 1) * cols], key=lambda b: b[0])
            for x0, y0, x1, y1 in row_b:
                # Inset slightly inside the drawn black frame border
                ins_x = max(6, int((x1 - x0) * 0.022))
                ins_y = max(6, int((y1 - y0) * 0.028))
                ordered.append((x0 + ins_x, y0 + ins_y, x1 - ins_x, y1 - ins_y))
        return ordered

    # Fallback: find row/col cuts guided by horizontal/vertical long dark line projections near expected thirds/halves
    h_ink = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(25, W // (cols * 3)), 1)))
    v_ink = cv2.morphologyEx(dark, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(25, H // (rows * 3)))))
    h_prof = h_ink.mean(axis=1)
    v_prof = v_ink.mean(axis=0)

    def find_bands(prof, n, total):
        # Find outer start/end ink borders
        nz = np.where(prof > 12)[0]
        lo_edge = int(nz[0]) if len(nz) and nz[0] < total * 0.15 else 0
        hi_edge = int(nz[-1]) if len(nz) and nz[-1] > total * 0.85 else total - 1
        span = hi_edge - lo_edge
        cuts = [lo_edge]
        for k in range(1, n):
            est = int(lo_edge + span * k / n)
            rad = max(24, int(span * 0.08))
            a, b = max(lo_edge + 10, est - rad), min(hi_edge - 10, est + rad)
            seg = prof[a:b]
            # Look for the bright gutter (minimum ink) between the two adjacent dark frame peaks
            peaks = np.where(seg > 15)[0]
            if len(peaks) >= 2:
                # Midpoint between the leftmost and rightmost border peak in this seam window
                mid = a + int((peaks[0] + peaks[-1]) // 2)
                cuts.append(mid)
            else:
                cuts.append(est)
        cuts.append(hi_edge)
        return cuts

    ys = find_bands(h_prof, rows, H)
    xs = find_bands(v_prof, cols, W)
    cells = []
    for r in range(rows):
        for c in range(cols):
            x0, x1 = xs[c], xs[c + 1]
            y0, y1 = ys[r], ys[r + 1]
            ins_x = max(8, int((x1 - x0) * 0.032))
            ins_y = max(8, int((y1 - y0) * 0.038))
            cells.append((x0 + ins_x, y0 + ins_y, x1 - ins_x, y1 - ins_y))
    return cells

def strip_frame_lines(a8):
    """Remove leftover straight panel border strokes in outer 14% band without touching drawn figures."""
    H, W = a8.shape
    m = (a8 > 40).astype(np.uint8)
    K = cv2.getStructuringElement
    out = a8.copy()
    occ = (a8 > 150).astype(np.float32)
    hl = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(cv2.MORPH_RECT, (max(3, int(W * 0.45)), 1)))
    vl = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(cv2.MORPH_RECT, (1, max(3, int(H * 0.45)))))
    hl &= ~cv2.dilate(cv2.morphologyEx(hl, cv2.MORPH_OPEN, K(cv2.MORPH_RECT, (1, max(3, int(H * 0.016))))), K(cv2.MORPH_RECT, (5, 5))) & 1
    vl &= ~cv2.dilate(cv2.morphologyEx(vl, cv2.MORPH_OPEN, K(cv2.MORPH_RECT, (max(3, int(W * 0.016)), 1))), K(cv2.MORPH_RECT, (5, 5))) & 1
    by, bx = int(H * 0.14), int(W * 0.14)
    hl[by:H - by, :] = 0
    vl[:, bx:W - bx] = 0
    keep = np.zeros_like(m)
    cuts = {"top": [], "bot": [], "lf": [], "rt": []}
    off = 14
    for mask, horiz in ((hl, True), (vl, False)):
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask, 8)
        for k in range(1, n):
            x, y, w, h = st[k, :4]
            if horiz:
                ya, yb = y - off, y + h + off
                fl = (occ[ya, x:x + w].mean() if ya >= 0 else 0.0, occ[yb, x:x + w].mean() if yb < H else 0.0)
                L = w / W; side = "top" if (y + h / 2) < H / 2 else "bot"; edge = min(y, H - y - h) < H * 0.10
            else:
                xa, xb = x - off, x + w + off
                fl = (occ[y:y + h, xa].mean() if xa >= 0 else 0.0, occ[y:y + h, xb].mean() if xb < W else 0.0)
                L = h / H; side = "lf" if (x + w / 2) < W / 2 else "rt"; edge = min(x, W - x - w) < W * 0.10
            if max(fl) < 0.35:
                keep[lab == k] = 1
                if L >= 0.72 and edge:
                    cuts[side].append((y, y + h) if horiz else (x, x + w))
    out[cv2.dilate(keep, K(cv2.MORPH_RECT, (11, 11))) > 0] = 0
    pad = 8
    if cuts["top"]: out[:max(b for a, b in cuts["top"]) + pad] = 0
    if cuts["bot"]: out[min(a for a, b in cuts["bot"]) - pad:] = 0
    if cuts["lf"]: out[:, :max(b for a, b in cuts["lf"]) + pad] = 0
    if cuts["rt"]: out[:, min(a for a, b in cuts["rt"]) - pad:] = 0
    return out

def make_matte(b, mode="auto"):
    """v3 matte. Light/paper panels -> 'ink' mode (delta-only alpha, NO hull fill) so paper-toned
    panels composite as pure line-art onto the canvas with zero visible rectangle edge.
    Dark/obsidian panels -> 'block' mode (hull fill kept, deeper edge feather + gutter trim)."""
    hh, ww = b.shape[:2]
    o = int(0.03 * min(hh, ww))
    t = max(8, int(0.05 * min(hh, ww)))
    sample = np.median(np.concatenate([
        b[o:o + t, o:ww - o].reshape(-1, 3),
        b[hh - o - t:hh - o, o:ww - o].reshape(-1, 3),
        b[o:hh - o, o:o + t].reshape(-1, 3),
        b[o:hh - o, ww - o - t:ww - o].reshape(-1, 3),
    ]), axis=0)
    is_dark = float(np.mean(sample)) < 95.0
    if mode == "auto":
        mode = "block" if is_dark else "ink"
    delta = np.max(np.abs(b.astype(np.float32) - sample), axis=2)
    lo_thr = 16.0 if is_dark else 7.0
    alpha = np.clip((delta - lo_thr) / 30.0, 0, 1).astype(np.float32)
    if mode == "ink":
        # ink-only: catch faint pencil strokes too, then remove border strokes
        soft = np.clip((delta - 4.0) / 22.0, 0, 1).astype(np.float32)
        alpha = np.maximum(alpha, soft * 0.9)
        e = max(8, int(0.018 * min(hh, ww)))
        alpha[:e] = 0; alpha[-e:] = 0; alpha[:, :e] = 0; alpha[:, -e:] = 0
        a8 = strip_frame_lines((alpha * 255).astype(np.uint8))
        ns, lab, st, _ = cv2.connectedComponentsWithStats((a8 > 60).astype(np.uint8), 8)
        for j in range(1, ns):
            if st[j, cv2.CC_STAT_AREA] < 90:
                a8[lab == j] = 0
        return a8, sample.tolist(), "ink"

    # block mode (dark panels)
    e = max(14, int(0.038 * min(hh, ww))) if is_dark else max(10, int(0.022 * min(hh, ww)))
    alpha[:e] = 0; alpha[-e:] = 0; alpha[:, :e] = 0; alpha[:, -e:] = 0
    if is_dark:
        bright_edge = (b.mean(axis=2) > 190)
        ex = int(0.07 * ww); ey = int(0.07 * hh)
        alpha[:ey, :][bright_edge[:ey, :]] = 0
        alpha[-ey:, :][bright_edge[-ey:, :]] = 0
        alpha[:, :ex][bright_edge[:, :ex]] = 0
        alpha[:, -ex:][bright_edge[:, -ex:]] = 0
    alpha = strip_frame_lines((alpha * 255).astype(np.uint8)).astype(np.float32) / 255.0
    solid = (alpha > 0.38).astype(np.uint8) * 255
    ct, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hull = np.zeros_like(solid)
    for cnt in ct:
        if cv2.contourArea(cnt) > 480:
            cv2.drawContours(hull, [cnt], -1, 255, -1)
    alpha = np.maximum(alpha, cv2.GaussianBlur(hull, (5, 5), 0) / 255.0)
    a8 = strip_frame_lines((np.clip(alpha, 0, 1) * 255).astype(np.uint8))
    ns, lab, st, _ = cv2.connectedComponentsWithStats((a8 > 80).astype(np.uint8), 8)
    for j in range(1, ns):
        if st[j, cv2.CC_STAT_AREA] < 140:
            a8[lab == j] = 0
    return a8, sample.tolist(), "block"

def content_bbox(a8):
    m = cv2.morphologyEx((a8 > 128).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)) > 0
    H, W = m.shape
    rows = np.where(m.sum(1) >= max(3, int(W * 0.006)))[0]
    cols = np.where(m.sum(0) >= max(3, int(H * 0.006)))[0]
    if len(rows) and len(cols):
        return [max(0, int(cols.min()) - 10), max(0, int(rows.min()) - 10), min(W, int(cols.max()) + 11), min(H, int(rows.max()) + 11)]
    return [0, 0, W, H]

def atomic_png(path, img):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    tmp = str(path) + ".tmp"
    with open(tmp, "wb") as f:
        f.write(buf.tobytes())
    os.replace(tmp, path)

def main():
    force = "--force" in sys.argv
    report = json.loads(REPORT_PATH.read_text()) if (REPORT_PATH.exists() and not force) else {}

    jobs = [(f"LS-{i:02d}", 3, 3) for i in range(1, 14)]
    jobs += [(f"S1-{i:02d}", 2, 2) for i in range(1, 4)]
    jobs += [(f"S2-{i:02d}", 2, 2) for i in range(1, 5)]
    jobs += [(f"S3-{i:02d}", 2, 2) for i in range(1, 4)]

    for key, rows, cols in jobs:
        src = INPUTS / f"{key}.png"
        if not src.exists():
            continue
        if not force and all((LAYERS / f"{key}-{p}.png").exists() and f"{key}-{p}" in report for p in range(1, rows * cols + 1)):
            continue

        img = cv2.imread(str(src))
        img = remove_corner_sparkle(img)
        cells = detect_grid_boxes(img, rows, cols)

        ov = img.copy()
        for idx, (x0, y0, x1, y1) in enumerate(cells, 1):
            cv2.rectangle(ov, (x0, y0), (x1, y1), (0, 0, 255), 2)
            cv2.putText(ov, str(idx), (x0 + 8, y0 + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.imwrite(str(QA_GRID / f"{key}.jpg"), ov, [cv2.IMWRITE_JPEG_QUALITY, 82])

        for p, (x0, y0, x1, y1) in enumerate(cells, 1):
            name = f"{key}-{p}"
            crop = img[y0:y1, x0:x1]
            cv2.imwrite(str(NATIVE / f"{name}.png"), crop)
            up, method = upscale_4x(crop)
            a8, bg_sample, matte_mode = make_matte(up)
            bb = content_bbox(a8)
            rgba = np.dstack([up, a8])
            atomic_png(LAYERS / f"{name}.png", rgba)
            report[name] = {
                "sheet": key, "panel": p, "method": method,
                "native_wh": [crop.shape[1], crop.shape[0]],
                "upscaled_wh": [up.shape[1], up.shape[0]],
                "bbox": bb, "bg_bgr": [round(float(x), 1) for x in bg_sample],
                "is_dark_bg": bool(np.mean(bg_sample) < 95), "matte_mode": matte_mode,
            }
        REPORT_PATH.write_text(json.dumps(report, indent=2))
        print(f"[EXTRACTED] {key} ({rows*cols} panels)", flush=True)

    # Kit sheets
    kit_defs = [
        ("KIT-CHAR-01", [
            "kit-char-01-ticket-wait", "kit-char-02-shield-hide", "kit-char-03-driver-steer",
            "kit-char-04-quiet-silence", "kit-char-05-carry-weight", "kit-char-06-put-phone-down",
            "kit-char-07-push-door-open", "kit-char-08-mirror-gaze", "kit-char-09-rescue-pull",
        ]),
        ("KIT-PROP-01", [
            "kit-prop-01-train-ticket", "kit-prop-02-steering-wheel", "kit-prop-03-cracked-shield",
            "kit-prop-04-open-cage", "kit-prop-05-stage-spotlight", "kit-prop-06-crumpled-syllabus",
            None, None, None,
        ]),
    ]
    kit_manifest = {}
    for kname, ids in kit_defs:
        src = INPUTS / f"{kname}.png"
        if not src.exists():
            continue
        img = cv2.imread(str(src))
        img = remove_corner_sparkle(img)
        H, W = img.shape[:2]
        cw, ch = W // 3, H // 3
        for idx, aid in enumerate(ids):
            if aid is None:
                continue
            r, c = divmod(idx, 3)
            pad = max(12, int(min(cw, ch) * 0.04))
            crop = img[r * ch + pad:(r + 1) * ch - pad, c * cw + pad:(c + 1) * cw - pad]
            up, method = upscale_4x(crop)
            a8, _, matte_mode = make_matte(up)
            bb = content_bbox(a8)
            x0, y0, x1, y1 = bb
            rgba = np.dstack([up, a8])[y0:y1, x0:x1]
            out_p = KIT_OUT / f"{aid}.png"
            atomic_png(out_p, rgba)
            kit_manifest[aid] = {"sheet": kname, "cell": f"R{r+1}C{c+1}", "path": str(out_p), "wh": [rgba.shape[1], rgba.shape[0]], "method": method}
        print(f"[EXTRACTED KIT] {kname} -> {sum(1 for x in ids if x)} cutouts", flush=True)

    (WORK / "kit_manifest.json").write_text(json.dumps(kit_manifest, indent=2))
    print(f"DONE EXTRACTION: {len(report)} panels + {len(kit_manifest)} kit cutouts", flush=True)

if __name__ == "__main__":
    main()
