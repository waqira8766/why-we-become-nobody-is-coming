"""Clean-Frame Resumable Motion-First Compositor (16:9 Landscape & 9:16 Native Vertical Shorts).
Strictly honors Clean-Frame Priority: NO persistent headers, footers, progress bars, edge bands, or burned-in captions.
Composites: FSRCNN 4x panels (ink-then-fill + empty-gap parallax), Three.js+Rapier 3D layers, Matter.js 2D stacks,
Paper.js ink strokes, tsParticles layers, Anime.js-driven independent Kit cutouts, semantic diagrams, and canonical end card."""
import bisect
import functools
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(2)

BASE = Path("/kaggle/working/nobody-is-coming")
WORK = BASE / "work"
FONTS = BASE / "assets/fonts"
BRAND = BASE / "assets/brand"
FX_OUT = WORK / "fx_out"
LAYERS = WORK / "layers"
KIT_DIR = WORK / "kit"
V1_DIR = Path("/kaggle/working/shared-assets/reusable-v1/wwb-asset-library-v1")
FPS = 30

# BGR Palette (Why We Become)
PAPER = (238, 244, 247)
INK = (15, 21, 22)
RUST = (60, 98, 200)
GOLD = (58, 179, 232)
WHITE = (244, 247, 250)
MUTED = {False: (114, 121, 127), True: (155, 164, 174)}
SOFT = {False: (221, 231, 239), True: (40, 49, 55)}

def ease(u):
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3

def spring(u):
    u = max(0.0, min(1.0, u))
    return (1.0 - (1.0 + 7.0 * u) * math.exp(-7.0 * u)) / (1.0 - 8.0 * math.exp(-7.0))

def clamp(u, a=0.0, b=1.0):
    return min(b, max(a, u))

@functools.lru_cache(maxsize=256)
def get_font(size, weight="ExtraBold"):
    return ImageFont.truetype(str(FONTS / f"Montserrat-{weight}.ttf"), size)

def text_w(t, size, weight="ExtraBold"):
    return ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(t, font=get_font(size, weight))

@functools.lru_cache(maxsize=1200)
def glyph(t, size=34, col=INK, width=800, weight="ExtraBold", align="left"):
    longest = max((text_w(w, size, weight) for w in t.split()), default=0)
    while longest > width and size > 12:
        size -= 2
        longest = max((text_w(w, size, weight) for w in t.split()), default=0)
    f = get_font(size, weight)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    ls = []
    for part in t.split("\n"):
        cur = ""
        for word in part.split():
            z = (cur + " " + word).strip()
            if d.textlength(z, font=f) > width and cur:
                ls.append(cur)
                cur = word
            else:
                cur = z
        if cur:
            ls.append(cur)
    if not ls:
        ls = [" "]
    ht = round(size * 1.18)
    ww = min(width, math.ceil(max(d.textlength(z, font=f) for z in ls))) + 10
    im = Image.new("RGBA", (ww, len(ls) * ht + 14))
    d = ImageDraw.Draw(im)
    for i, z in enumerate(ls):
        x = 3 if align == "left" else (ww - d.textlength(z, font=f)) / 2
        d.text((x, i * ht - size * 0.1), z, font=f, fill=col[::-1] + (255,))
    return np.ascontiguousarray(np.asarray(im)[:, :, [2, 1, 0, 3]])

def blit(f, im, x, y, alpha=1.0):
    if im is None or alpha <= 0.003:
        return
    H, W = f.shape[:2]
    x, y = int(round(x)), int(round(y))
    h, w = im.shape[:2]
    xa, ya = max(0, x), max(0, y)
    xb, yb = min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya:
        return
    src = im[ya - y:yb - y, xa - x:xb - x]
    a = src[:, :, 3:4].astype(np.float32) * (min(1.0, alpha) / 255.0)
    dst = f[ya:yb, xa:xb]
    dst[:] = (dst * (1.0 - a) + src[:, :, :3] * a).astype(np.uint8)

def draw_text(f, t, x, y, size=34, col=INK, width=800, alpha=1.0, weight="ExtraBold", center=False):
    g = glyph(t, size, col, width, weight, "center" if center else "left")
    blit(f, g, x - g.shape[1] / 2 if center else x, y, alpha)
    return g.shape[0], g.shape[1]

def draw_line(f, a, b, col=RUST, th=4, p=1.0):
    if p <= 0:
        return
    a = np.array(a, float)
    b = a + (np.array(b, float) - a) * min(1.0, p)
    cv2.line(f, tuple(a.astype(int)), tuple(b.astype(int)), col, th, cv2.LINE_AA)

def draw_path(f, pts, col=RUST, th=5, p=1.0, arrow=False):
    if p <= 0:
        return
    pts = np.array(pts, float)
    lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    left = lens.sum() * min(1.0, p)
    out = [pts[0]]
    for i, L in enumerate(lens):
        if left >= L:
            out.append(pts[i + 1])
            left -= L
        else:
            out.append(pts[i] + (pts[i + 1] - pts[i]) * (left / max(L, 0.001)))
            break
    out = np.array(out)
    cv2.polylines(f, [out.astype(np.int32)], False, col, th, cv2.LINE_AA)
    if arrow and len(out) > 1 and p > 0.94:
        v = out[-1] - out[-2]
        v = v / max(np.linalg.norm(v), 0.001)
        n = np.array([-v[1], v[0]])
        tip = out[-1]
        cv2.fillConvexPoly(f, np.array([tip + v * 4, tip - v * 20 + n * 11, tip - v * 20 - n * 11], np.int32), col, cv2.LINE_AA)

def draw_rect(f, x, y, w, h, col, r=13, alpha=1.0):
    if alpha <= 0.003 or w <= 2 or h <= 2:
        return
    x, y, w, h = map(int, (x, y, w, h))
    r = min(r, w // 2, h // 2)
    y0, y1, x0, x1 = max(0, y - 2), min(f.shape[0], y + h + 2), max(0, x - 2), min(f.shape[1], x + w + 2)
    if y1 <= y0 or x1 <= x0:
        return
    roi = f[y0:y1, x0:x1].copy()
    ox, oy = x - x0, y - y0
    cv2.rectangle(roi, (ox + r, oy), (ox + w - r, oy + h), col, -1)
    cv2.rectangle(roi, (ox, oy + r), (ox + w, oy + h - r), col, -1)
    for cx, cy in [(ox + r, oy + r), (ox + w - r, oy + r), (ox + r, oy + h - r), (ox + w - r, oy + h - r)]:
        cv2.circle(roi, (cx, cy), r, col, -1, cv2.LINE_AA)
    if alpha >= 0.999:
        f[y0:y1, x0:x1] = roi
    else:
        f[y0:y1, x0:x1] = cv2.addWeighted(f[y0:y1, x0:x1], 1.0 - alpha, roi, alpha, 0)

def contact_shadow(f, s, ox, oy, dark):
    if not s or s.get("op", 0) <= 0.002:
        return
    w = max(4, s["w"] * (1.0 - min(0.5, s.get("lift", 0))) * 0.92)
    cx, cy = ox + s["x"], oy + s["y"]
    x0, y0 = max(0, int(cx - w - 12)), max(0, int(cy - w * 0.16 - 12))
    x1, y1 = min(f.shape[1], int(cx + w + 12)), min(f.shape[0], int(cy + w * 0.16 + 12))
    if x1 <= x0 or y1 <= y0:
        return
    lay = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.ellipse(lay, (int(cx - x0), int(cy - y0)), (int(w), max(3, int(w * 0.16))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 3.5) * s["op"] * (0.55 if dark else 1.0)
    shade = np.array((0, 0, 0) if dark else INK, np.float32)
    roi = f[y0:y1, x0:x1]
    roi[:] = (roi * (1.0 - lay[:, :, None]) + shade * lay[:, :, None]).astype(np.uint8)

def make_bg(W, H, seed=12):
    rng = np.random.default_rng(seed)
    grain = rng.normal(0, 0.55, (H, W, 1))
    return {
        False: np.clip(np.array(PAPER)[None, None, :] + grain, 0, 255).astype(np.uint8),
        True: np.clip(np.array(INK)[None, None, :] + grain * 0.45, 0, 255).astype(np.uint8),
    }

def premul_resize(a, size):
    al = a[:, :, 3:4].astype(np.float32) / 255.0
    pm = a[:, :, :3].astype(np.float32) * al
    interp = cv2.INTER_AREA if size[0] < a.shape[1] else cv2.INTER_CUBIC
    pm = cv2.resize(pm, size, interpolation=interp)
    al = np.clip(cv2.resize(al, size, interpolation=interp), 0, 1)[:, :, None]
    rgb = np.where(al > 1e-3, pm / np.maximum(al, 1e-3), 0)
    return np.dstack([np.clip(rgb, 0, 255), np.clip(al * 255, 0, 255)]).astype(np.uint8)

def rotate_rgba(im, deg):
    h, w = im.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1.0)
    return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

UPSCALE_REPORT = None
def get_report():
    global UPSCALE_REPORT
    if UPSCALE_REPORT is None:
        UPSCALE_REPORT = json.loads((WORK / "upscale_report.json").read_text())
    return UPSCALE_REPORT

ANIME_TRACKS = None
def get_anime_tracks():
    global ANIME_TRACKS
    if ANIME_TRACKS is None and (FX_OUT / "anime_tracks.json").exists():
        ANIME_TRACKS = json.loads((FX_OUT / "anime_tracks.json").read_text())
    return ANIME_TRACKS or {}

@functools.lru_cache(maxsize=24)
def load_hero(art, bw, bh):
    p = LAYERS / f"{art}.png"
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise FileNotFoundError(f"Missing extracted panel: {p}")
    rep = get_report().get(art)
    if rep:
        x0, y0, x1, y1 = rep["bbox"]
        x0, y0 = max(0, x0 - 8), max(0, y0 - 8)
        x1, y1 = min(a.shape[1], x1 + 8), min(a.shape[0], y1 + 8)
        a = a[y0:y1, x0:x1]
    h, w = a.shape[:2]
    sc = min(bw / max(1, w), bh / max(1, h))
    a = premul_resize(a, (max(1, round(w * sc)), max(1, round(h * sc))))
    gray = cv2.cvtColor(a[:, :, :3], cv2.COLOR_BGR2GRAY)
    ink = a.copy()
    ink[:, :, :3] = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    ink[:, :, 3] = (a[:, :, 3] * np.clip((220 - gray.astype(np.float32)) / 80.0, 0, 1)).astype(np.uint8)
    ah, aw = a.shape[:2]
    yy, xx = np.mgrid[0:ah, 0:aw]
    d = np.minimum(np.minimum(xx, aw - 1 - xx), np.minimum(yy, ah - 1 - yy)).astype(np.float32)
    feath = np.clip(d / 18.0, 0, 1)
    a[:, :, 3] = (a[:, :, 3] * feath).astype(np.uint8)
    ink[:, :, 3] = (ink[:, :, 3] * feath).astype(np.uint8)
    # Split parallax ONLY at genuinely empty vertical gap
    colmax = a[:, :, 3].max(0)
    lo, hi = int(aw * 0.28), int(aw * 0.72)
    parts = [(0, aw)]
    empty = np.convolve((colmax < 6).astype(np.int32), np.ones(9, np.int32), mode="same") == 9
    cand = [c for c in range(lo, hi) if empty[c]]
    if cand:
        cut = cand[len(cand) // 2]
        parts = [(0, cut), (cut, aw)]
    return a, ink, parts

@functools.lru_cache(maxsize=24)
def load_kit_cutout(aid, max_h):
    p = KIT_DIR / f"{aid}.png"
    if not p.exists():
        return None
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    h, w = im.shape[:2]
    sc = max_h / max(1, h)
    return premul_resize(im, (max(1, round(w * sc)), max(1, round(h * sc))))

@functools.lru_cache(maxsize=32)
def fx_meta(eid):
    p = FX_OUT / eid / "bake.json"
    return json.loads(p.read_text()) if p.exists() else None

_fx_cache = {}
def fx_frame(eid, k):
    key = (eid, k)
    if key not in _fx_cache:
        if len(_fx_cache) > 48:
            _fx_cache.clear()
        p = FX_OUT / eid / f"f{k:04d}.png"
        _fx_cache[key] = cv2.imread(str(p), cv2.IMREAD_UNCHANGED) if p.exists() else None
    return _fx_cache[key]

def draw_hero(f, s, t, cx, cy, bw, bh, side, instant=False):
    a, ink, parts = load_hero(s["art"], bw, bh)
    ah, aw = a.shape[:2]
    r = t - s["start"]
    D = max(0.5, s["end"] - s["start"])
    u = clamp(r / D)
    if instant:
        r = max(r, 1.2)
    x = cx - aw / 2
    y = cy - ah / 2
    ent = spring(r / 0.85)
    px = (1.0 - ent) * 44 * side
    drift = (ease(u) - 0.5) * 12 * (1 if s["i"] % 2 == 0 else -1)
    reveal = ease(r / 0.70)
    fill = ease((r - 0.16) / 0.78)
    for j, (o0, o1) in enumerate(parts):
        dy = (1.0 - spring(max(0, r - j * 0.1) / 0.85)) * (22 if j == 0 else -24) + (ease(u) - 0.5) * (4 if j == 0 else -5)
        dx = px + drift * (0.8 if j == 0 else 1.0)
        cap = min(o1, int(aw * reveal))
        if cap > o0:
            if fill < 0.999:
                blit(f, ink[:, o0:cap], x + o0 + dx, y + dy, 1.0 - fill)
            blit(f, a[:, o0:cap], x + o0 + dx, y + dy, fill)

def draw_fx_layer(f, eid, r, ox, oy, dark, loop_hold=True, alpha=1.0):
    m = fx_meta(eid)
    if not m or m.get("frames", 0) <= 0:
        return
    k = int(round(r * FPS))
    if loop_hold:
        k = min(m["frames"] - 1, max(0, k))
    else:
        k = max(0, k) % m["frames"]
    im = fx_frame(eid, k)
    if im is None:
        return
    if "shadows" in m and k < len(m["shadows"]):
        contact_shadow(f, m["shadows"][k], ox, oy, dark)
    blit(f, im, ox, oy, alpha)

def draw_kit_extra(f, extra_key, r, cx, cy, dark):
    if not extra_key:
        return
    if extra_key == "anime_steering_wheel":
        im = load_kit_cutout("kit-prop-02-steering-wheel", 220)
        tr = get_anime_tracks().get("anime_steering_wheel")
        if im is not None and tr:
            st = tr[min(len(tr) - 1, max(0, int(round(r * FPS))))]
            sc = max(0.05, st["scale"])
            rim = premul_resize(im, (max(4, int(im.shape[1] * sc)), max(4, int(im.shape[0] * sc))))
            rim = rotate_rgba(rim, st["rotDeg"])
            blit(f, rim, cx - rim.shape[1] / 2, cy - rim.shape[0] / 2, st["alpha"])
    elif extra_key.startswith("paper_"):
        draw_fx_layer(f, extra_key, r, cx - 260, cy - 130, dark, loop_hold=True)
    elif extra_key.startswith("kit_"):
        mapping = {
            "kit_ticket_wait": "kit-prop-01-train-ticket",
            "kit_mirror_gaze": "kit-char-08-mirror-gaze",
            "kit_shield_hide": "kit-prop-03-cracked-shield",
            "kit_quiet_silence": "kit-char-04-quiet-silence",
            "kit_rescue_pull": "kit-char-09-rescue-pull",
            "kit_put_phone_down": "kit-char-06-put-phone-down",
            "kit_carry_weight": "kit-char-05-carry-weight",
        }
        aid = mapping.get(extra_key)
        if aid:
            im = load_kit_cutout(aid, 210)
            if im is not None:
                a = spring((r - 0.35) / 0.55)
                if a > 0.01:
                    blit(f, im, cx - im.shape[1] / 2, cy - im.shape[0] / 2 + (1.0 - a) * 24, a)

def fit_size(txt, size, width, weight="ExtraBold", min_size=22, max_lines=2):
    while size > min_size:
        wide = max((text_w(w, size, weight) for w in txt.split()), default=0) > width
        g = glyph(txt, size, INK, width, weight) if not wide else None
        if not wide and g.shape[0] <= max_lines * round(size * 1.18) + 14:
            break
        size -= 2
    return size

def draw_diagram(f, s, t, x, y, w=790, h=320):
    kind = s["kind"]
    L = s["labels"]
    n = len(L)
    if n == 0:
        return
    dark = s["dark"]
    fg = WHITE if dark else INK
    mu = MUTED[dark]
    so = SOFT[dark]
    rev = [spring((t - lb["t"]) / 0.48) if lb.get("t") is not None else 0.0 for lb in L]
    cur = -1
    for i, lb in enumerate(L):
        if lb.get("t") is not None and t >= lb["t"]:
            cur = i
    r = t - s["start"]

    if kind == "quote":
        a0 = max(rev[0], 0.0)
        draw_text(f, "\u201c", x - 6, y - 44, 150, RUST, 180, alpha=a0, weight="Black")
        sz = 48 if n == 1 else (42 if n == 2 else 34)
        yy = y + 26
        for i, lb in enumerate(L):
            a = rev[i]
            z = fit_size(lb["text"], sz, w - 104, max_lines=2)
            if a > 0:
                hh, ww = draw_text(f, lb["text"], x + 84 + (1 - a) * 22, yy, z, RUST if (i == cur and n > 1) else fg, w - 104, alpha=a)
                if i == cur:
                    draw_line(f, (x + 88, yy + hh + 2), (x + 88 + min(ww, w - 114), yy + hh + 2), GOLD, 3, ease((t - lb["t"] - 0.18) / 0.65))
            else:
                hh = round(z * 1.18) + 14
            yy += max(hh, round(z * 1.18) + 14) + 16
        cv2.line(f, (int(x + 56), int(y + 30)), (int(x + 56), int(y + 30 + (min(yy, y + h) - y - 36) * ease(r / 0.55))), RUST, 4, cv2.LINE_AA)
    elif kind in ("list", "strike"):
        gap = 12
        rh = min(84, (h - (n - 1) * gap) / max(1, n))
        z = 36 if rh >= 70 else (31 if rh >= 56 else 26)
        for i, lb in enumerate(L):
            a = rev[i]
            if a <= 0:
                continue
            yy = y + i * (rh + gap)
            xx = x + (1 - a) * 44
            if kind == "list":
                act = i == cur
                draw_rect(f, xx, yy, w - 8, rh, RUST if act else so, r=12, alpha=a)
                draw_text(f, f"{i + 1:02d}", xx + 18, yy + rh / 2 - 16, 24, WHITE if act else mu, 66, alpha=a, weight="Black")
                draw_text(f, lb["text"], xx + 82, yy + rh / 2 - z * 0.70, z, WHITE if act else fg, w - 104, alpha=a)
            else:
                draw_rect(f, xx, yy, w - 8, rh, so, r=12, alpha=a)
                ty = yy + rh / 2 - z * 0.70
                hh, ww = draw_text(f, lb["text"], xx + 26, ty, z, fg, w - 64, alpha=a)
                p = ease((t - lb["t"] - 0.42) / 0.35)
                uy = min(yy + rh - 7, ty + z * 1.04 + 4)
                draw_line(f, (xx + 18, uy + 2), (xx + 32 + ww, uy - 2), RUST, 5, p)
                if p > 0.96:
                    ym = yy + rh / 2
                    cv2.line(f, (int(xx + w - 48), int(ym - 11)), (int(xx + w - 26), int(ym + 11)), RUST, 5, cv2.LINE_AA)
                    cv2.line(f, (int(xx + w - 26), int(ym - 11)), (int(xx + w - 48), int(ym + 11)), RUST, 5, cv2.LINE_AA)
    elif kind == "chips":
        z = 36 if n <= 3 else 31
        ph = round(z * 2.05)
        cx, cy = x, y + 10
        for i, lb in enumerate(L):
            tw = text_w(lb["text"], z) + 50
            if cx + tw > x + w and cx > x:
                cx = x
                cy += ph + 16
            a = rev[i]
            if a > 0:
                act = i == cur
                sc = 0.84 + 0.16 * a
                ww, hh = tw * sc, ph * sc
                ox, oy = cx + (tw - ww) / 2, cy + (ph - hh) / 2
                draw_rect(f, ox, oy, ww, hh, RUST if act else so, r=int(hh / 2), alpha=min(1.0, a * 1.25))
                draw_text(f, lb["text"], cx + 25, cy + ph / 2 - z * 0.68, z, WHITE if act else fg, int(tw), alpha=a)
            cx += tw + 16
    elif kind == "vs":
        cw = (w - 84) / 2
        ch = min(h - 16, 220)
        for i in range(min(n, 2)):
            a = rev[i]
            if a <= 0:
                continue
            xx = x + i * (cw + 84)
            act = i == cur
            yy = y + 12 + (1 - a) * 26
            draw_rect(f, xx, yy, cw, ch, so, r=16, alpha=a)
            cv2.rectangle(f, (int(xx), int(yy + ch - 8)), (int(xx + cw * ease((t - L[i]["t"]) / 0.55)), int(yy + ch)), RUST if act else mu, -1)
            z = fit_size(L[i]["text"], 42, int(cw - 36), max_lines=3)
            g = glyph(L[i]["text"], z, RUST if act else fg, int(cw - 36), "ExtraBold", "center")
            blit(f, g, xx + (cw - g.shape[1]) / 2, yy + (ch - g.shape[0]) / 2 - 4, a)
        pv = ease(r / 0.45)
        cx0, cy0 = int(x + cw + 42), int(y + 12 + ch / 2)
        if pv > 0:
            cv2.circle(f, (cx0, cy0), int(32 * pv), RUST, -1, cv2.LINE_AA)
            draw_text(f, "VS", cx0, cy0 - 16, 24, WHITE, 76, alpha=pv, weight="Black", center=True)
    elif kind == "arrow":
        bw_ = (w - 110) / 2
        bh_ = 165
        yy = y + 36
        if rev[0] > 0:
            draw_rect(f, x, yy, bw_, bh_, so, r=16, alpha=rev[0])
            g = glyph(L[0]["text"], fit_size(L[0]["text"], 36, int(bw_ - 34), max_lines=3), mu if n > 1 and cur >= 1 else fg, int(bw_ - 34), "ExtraBold", "center")
            blit(f, g, x + (bw_ - g.shape[1]) / 2, yy + (bh_ - g.shape[0]) / 2, rev[0])
        if n > 1:
            p = ease((t - L[1]["t"] + 0.30) / 0.50) if L[1].get("t") is not None else 0.0
            draw_path(f, [(x + bw_ + 12, yy + bh_ / 2), (x + bw_ + 55, yy + bh_ / 2 - 24), (x + bw_ + 98, yy + bh_ / 2)], RUST, 6, p, True)
            if rev[1] > 0:
                x2 = x + bw_ + 110
                draw_rect(f, x2, yy, bw_, bh_, RUST, r=16, alpha=rev[1])
                g = glyph(L[1]["text"], fit_size(L[1]["text"], 36, int(bw_ - 34), max_lines=3), WHITE, int(bw_ - 34), "ExtraBold", "center")
                blit(f, g, x2 + (bw_ - g.shape[1]) / 2, yy + (bh_ - g.shape[0]) / 2, rev[1])
    elif kind == "big":
        z = 104
        while z > 48 and text_w(L[0]["text"].upper(), z, "Black") > w - 20:
            z -= 4
        a = rev[0]
        if a > 0:
            g = glyph(L[0]["text"].upper(), z, RUST, w, "Black")
            sc = 0.9 + 0.1 * a
            gg = cv2.resize(g, (max(1, int(g.shape[1] * sc)), max(1, int(g.shape[0] * sc))), interpolation=cv2.INTER_AREA)
            blit(f, gg, x, y + 16 + (g.shape[0] - gg.shape[0]) / 2, a)
            draw_line(f, (x + 4, y + 26 + g.shape[0]), (x + 4 + min(w - 20, text_w(L[0]["text"].upper(), z, "Black")), y + 26 + g.shape[0]), GOLD, 6, ease((t - L[0]["t"] - 0.12) / 0.55))
            yy = y + 54 + g.shape[0]
            for i in range(1, n):
                if rev[i] > 0:
                    draw_text(f, L[i]["text"], x + (1 - rev[i]) * 18, yy, 36, fg, w, alpha=rev[i])
                    yy += 56
    elif kind == "question":
        pv = rev[0]
        cx0, cy0 = x + 70, y + 92
        if pv > 0:
            cv2.circle(f, (int(cx0), int(cy0)), int(68 * (0.7 + 0.3 * pv)), RUST, -1, cv2.LINE_AA)
            draw_text(f, "?", cx0, cy0 - 58, 100, WHITE, 130, alpha=pv, weight="Black", center=True)
            for i, lb in enumerate(L):
                if rev[i] > 0:
                    draw_text(f, lb["text"], x + 174 + (1 - rev[i]) * 20, y + 40 + i * 80, fit_size(lb["text"], 42, w - 184, max_lines=2), fg if i else (RUST if dark else INK), w - 184, alpha=rev[i])

def make_end_card(W, H):
    raw = cv2.imread(str(BRAND / "subscribe-end-card.jpeg"))
    if W > H:
        return cv2.resize(raw, (W, H), interpolation=cv2.INTER_LANCZOS4)
    # Portrait: scale width cleanly preserving exact aspect ratio (never stretch!) on warm paper
    bg = make_bg(W, H, seed=99)[False]
    eh, ew = raw.shape[:2]
    tw = 940
    th = int(round(eh * (tw / ew)))
    rs = cv2.resize(raw, (tw, th), interpolation=cv2.INTER_LANCZOS4)
    ox = (W - tw) // 2
    oy = (H - th) // 2
    bg[oy:oy + th, ox:ox + tw] = rs
    return bg

class Renderer:
    def __init__(self, plan, portrait=False):
        self.plan = plan
        self.W = plan["width"]
        self.H = plan["height"]
        self.portrait = portrait
        self.S = plan["scenes"]
        self.starts = [s["start"] for s in self.S]
        self.vo_end = plan["vo_end"]
        self.total = plan["total"]
        self.BG = make_bg(self.W, self.H)
        self.END = make_end_card(self.W, self.H)

    def title_glyph(self, s, fg):
        if self.portrait:
            sz, mw, maxh = 80, 820, 220
        else:
            feat = s["layout"] == "feature"
            sz, mw, maxh = (88 if feat else 78), (1680 if feat else 805), 215
        im = glyph(s["title"], sz, fg, mw, "Black")
        while im.shape[0] > maxh and sz > 48:
            sz -= 2
            im = glyph(s["title"], sz, fg, mw, "Black")
        return im

    def scene_frame(self, i, t):
        s = self.S[i]
        r = t - s["start"]
        dark = s["dark"]
        f = self.BG[dark].copy()
        fg = WHITE if dark else INK

        if self.portrait:
            # CLEAN-FRAME NATIVE 9:16 COMPOSITION (NO top header, NO footer, NO progress bar, NO burned captions!)
            # Safe invisible margins: top y>=200, right x<=880, bottom caption safe-zone y<=1380
            im = self.title_glyph(s, fg)
            a = spring(r / 0.45)
            blit(f, im, 86, 200 + (1 - a) * 18, a)
            draw_line(f, (86, 428), (226, 428), RUST, 6, ease((r - 0.14) / 0.55))

            # Optional tsParticles layer inside hero region (never in caption zone!)
            if s.get("particles"):
                draw_fx_layer(f, s["particles"], r, 160, 470, dark, loop_hold=False, alpha=0.85)

            # Hero artwork centered in y=475..920 (instant on scene 0 so frame 0 carries the hook!)
            draw_hero(f, s, t, 480, 695, 790, 430, 1, instant=(i == 0))

            # Diagram or Native 9:16 3D / Matter.js / Paper.js in y=955..1355
            fx = s.get("fx")
            if fx and fx.startswith("fx3d_"):
                draw_fx_layer(f, fx, r, 86, 955, dark, loop_hold=True)
                # Clean multi-line bullet labels beside 400x400 3D box (zero pill clipping)
                self.draw_fx_labels(f, s, t, 502, 995, 380)
            elif fx and fx.startswith("matter_"):
                draw_fx_layer(f, fx, r, 86, 980, dark, loop_hold=True)
            else:
                draw_diagram(f, s, t, 86, 980, 790, 350)

            if s.get("fx_extra"):
                draw_kit_extra(f, s["fx_extra"], r, 620, 1140, dark)
        else:
            # CLEAN-FRAME 16:9 LANDSCAPE COMPOSITION (NO top header/divider, NO bottom progress bar, NO burned captions!)
            # Safe invisible margins: outer 95px, bottom caption safe lane y<=890
            feat = s["layout"] == "feature"
            tx = 100 if (feat or s["layout"] == "right") else 1020
            im = self.title_glyph(s, fg)
            a = spring(r / 0.52)
            blit(f, im, tx, 120 + (1 - a) * 20, a)
            draw_line(f, (tx, 344), (tx + 150, 344), RUST, 5, ease((r - 0.16) / 0.65))

            # Optional tsParticles in art region (strictly above y=870)
            if s.get("particles"):
                px = 1140 if (not feat and s["layout"] == "right") else 180
                draw_fx_layer(f, s["particles"], r, px, 220, dark, loop_hold=False, alpha=0.82)

            if feat:
                draw_hero(f, s, t, 360, 610, 520, 460, -1)
            else:
                hx = 1410 if s["layout"] == "right" else 510
                draw_hero(f, s, t, hx, 490, 880, 640, 1 if s["layout"] == "right" else -1)

            fx = s.get("fx")
            gx = 660 if feat else tx
            gw = 1150 if feat else 790
            if fx and fx.startswith("fx3d_"):
                draw_fx_layer(f, fx, r, gx, 385, dark, loop_hold=True)
                self.draw_fx_labels(f, s, t, gx + 472, 425, max(320, gw - 472))
            elif fx and fx.startswith("matter_"):
                # Place compact chips in upper zone (y=375..525) and Matter.js stack cleanly below (y=535..890)
                s_chips = dict(s, kind="chips")
                draw_diagram(f, s_chips, t, gx, 375, gw, 165)
                draw_fx_layer(f, fx, r, gx, 520, dark, loop_hold=True)
            elif fx and fx.startswith("paper_"):
                draw_diagram(f, s, t, gx, 395, gw, 350)
                draw_fx_layer(f, fx, r, gx, 415, dark, loop_hold=True)
            else:
                draw_diagram(f, s, t, gx, 410, gw, 380)

            if s.get("fx_extra"):
                ex = (gx + gw - 150) if s["fx_extra"].startswith("kit_") or s["fx_extra"].startswith("anime_") else (gx + 260)
                draw_kit_extra(f, s["fx_extra"], r, ex, 715, dark)
        return f

    def draw_fx_labels(self, f, s, t, x, y, w):
        dark = s["dark"]
        fg = WHITE if dark else INK
        L = s["labels"]
        rev = [spring((t - lb["t"]) / 0.48) if lb.get("t") is not None else 0.0 for lb in L]
        cur = -1
        for i, lb in enumerate(L):
            if lb.get("t") is not None and t >= lb["t"]:
                cur = i
        yy = y
        for i, lb in enumerate(L):
            a = rev[i]
            z = fit_size(lb["text"], 34, w - 40, max_lines=2)
            if a > 0:
                cv2.circle(f, (int(x + 10), int(yy + z * 0.62)), int(8 * a), RUST if i == cur else MUTED[dark], -1, cv2.LINE_AA)
                hh, _ = draw_text(f, lb["text"], x + 32 + (1 - a) * 18, yy, z, RUST if i == cur else fg, w - 40, alpha=a)
            else:
                hh = glyph(lb["text"], z, fg, w - 40).shape[0]
            yy += hh + 18

    def frame(self, t):
        if t >= self.vo_end:
            a = ease((t - self.vo_end) / 0.60)
            if a < 1.0:
                return cv2.addWeighted(self.scene_frame(len(self.S) - 1, self.vo_end - 0.02), 1.0 - a, self.END, a, 0)
            return self.END.copy()
        i = max(0, bisect.bisect_right(self.starts, t) - 1)
        f = self.scene_frame(i, t)
        r = t - self.S[i]["start"]
        tdur = 0.18 if self.portrait else 0.24
        if i > 0 and r < tdur:
            prev = self.scene_frame(i - 1, self.S[i]["start"] - 0.02)
            a = ease(r / tdur)
            if i % 4 == 0 and self.S[i]["dark"] == self.S[i - 1]["dark"]:
                if self.portrait:
                    b = int(self.H * a)
                    f[b:, :] = prev[b:, :]
                    cv2.line(f, (0, b), (self.W, b), RUST, 3)
                else:
                    b = int(self.W * a)
                    f[:, b:] = prev[:, b:]
                    cv2.line(f, (b, 0), (b, self.H), RUST, 3)
            else:
                f = cv2.addWeighted(prev, 1.0 - a, f, a, 0)
        return f

def render_resumable(target_name, plan, portrait, audio_wav, out_mp4, chunk_sec=30):
    chunks_dir = WORK / f"chunks_{target_name}"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    rend = Renderer(plan, portrait=portrait)
    total_frames = int(round(plan["total"] * FPS))
    step = chunk_sec * FPS
    chunk_files = []

    t_all = time.time()
    for seg_idx, f0 in enumerate(range(0, total_frames, step)):
        f1 = min(total_frames, f0 + step)
        cfile = chunks_dir / f"seg_{seg_idx:03d}.mp4"
        done_flag = chunks_dir / f"seg_{seg_idx:03d}.done"
        chunk_files.append(cfile)
        if done_flag.exists() and cfile.exists() and cfile.stat().st_size > 10000:
            print(f"[{target_name}] SKIP chunk {seg_idx:03d} ({f0}-{f1})", flush=True)
            continue
        tmp_mp4 = chunks_dir / f"seg_{seg_idx:03d}.tmp.mp4"
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{rend.W}x{rend.H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-threads", "2", str(tmp_mp4)
        ]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        try:
            for k in range(f0, f1):
                p.stdin.write(rend.frame(k / FPS).tobytes())
        finally:
            p.stdin.close()
        rc = p.wait()
        assert rc == 0, f"ffmpeg failed on {target_name} chunk {seg_idx}"
        os.replace(tmp_mp4, cfile)
        done_flag.write_text(f"{f0}:{f1}\n")
        print(f"[{target_name}] DONE chunk {seg_idx:03d} ({f0}-{f1}/{total_frames}) in {time.time()-t0:.1f}s", flush=True)

    # Concat chunks losslessly + mux mastered audio with faststart
    concat_txt = chunks_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve()}'" for c in chunk_files) + "\n")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_final = str(out_mp4) + ".tmp.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(audio_wav),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart", tmp_final
    ], check=True)
    os.replace(tmp_final, out_mp4)
    print(f"=== FINISHED {target_name} -> {out_mp4} in {time.time()-t_all:.1f}s ===", flush=True)

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    lp = json.loads((BASE / "plan/landscape_plan.json").read_text())
    sp = json.loads((BASE / "plan/shorts_plans.json").read_text())
    out_dir = BASE / "deliverables"
    mix_dir = WORK / "audio_mix"

    if mode in ("all", "shorts"):
        for skey in ("short1", "short2", "short3"):
            render_resumable(skey, sp[skey], True, mix_dir / f"{skey}_master.wav", out_dir / f"nobody_is_coming_{skey}_9x16.mp4", chunk_sec=25)
    if mode in ("all", "16x9"):
        render_resumable("16x9", lp, False, mix_dir / "16x9_master.wav", out_dir / "nobody_is_coming_16x9_master.mp4", chunk_sec=30)

if __name__ == "__main__":
    main()
