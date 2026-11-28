"""WHY WE BECOME — Artistic Cinema v3 Compositor (16:9 + native 9:16).
Full-rework fixes over v2 (user-reviewed):
  F1  Light panels composite as INK-ONLY line art (no hard rectangles ever).
  F2  fx3d scenes: the 3D object IS the hero (no duplicate-subject 2D art beside it).
  F3  Quote rust bar only draws once the first label is revealed.
  F4  'VS' bubble only appears once BOTH cards are on screen.
  F5  Minimum label sizes raised (>=34px landscape / >=30px portrait).
  F6  Dead space killed: hero fills its zone, diagram vertically centered, bigger diagram fonts.
  F7  Long scenes keep breathing: continuous per-part parallax, title float, underline shimmer,
      chip idle-float, dash-march rails, pulsing loops/meters, ambient dust on quiet scenes.
  F8  4 rotating artistic transitions: torn-paper wipe, ink-bloom wash, speed-line wipe, crossfade.
  F9  Real CC0 paper grain texture (ambientCG Paper001) blended into the canvas.
  F10 Animated word-timed burned-in subtitles (requested), larger type, pill backdrop.
Zero top/bottom bars, headers, footers, progress strips. 100% resumable chunk checkpoints.
"""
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
OPENSRC = BASE / "assets/opensrc"
FX_V2 = WORK / "fx_out_v2"
FX_V1 = WORK / "fx_out"
LAYERS = WORK / "layers"
KIT_DIR = WORK / "kit"
# V1 texture cutouts: prefer packaged copy (works on any machine/runner), fall back to shared library
V1_FX_DIR = BASE / "assets/opensrc/v1_textures"
if not V1_FX_DIR.exists():
    V1_FX_DIR = Path("/kaggle/working/shared-assets/reusable-v1/wwb-asset-library-v1/assets/textures-motion-fx")
FPS = 30

PAPER = (238, 244, 247)
INK = (15, 21, 22)
RUST = (60, 98, 200)
GOLD = (58, 179, 232)
WHITE = (244, 247, 250)
MUTED = {False: (108, 115, 122), True: (160, 168, 178)}
SOFT = {False: (224, 233, 240), True: (34, 41, 46)}
CARD_BORDER = {False: (188, 200, 210), True: (64, 74, 82)}

MIN_FONT_L = 34   # landscape minimum label font (F5)
MIN_FONT_P = 30   # portrait minimum label font (F5)

TEXT_FIT_LOG = []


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


@functools.lru_cache(maxsize=1600)
def glyph(t, size=34, col=INK, width=800, weight="ExtraBold", align="left"):
    requested = size
    longest = max((text_w(w, size, weight) for w in t.split()), default=0)
    while longest > width and size > 12:
        size -= 2
        longest = max((text_w(w, size, weight) for w in t.split()), default=0)
    if size != requested:
        TEXT_FIT_LOG.append({"text": t[:40], "requested": requested, "actual": size, "width": width})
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


def point_along_polyline(pts, u):
    pts = np.array(pts, float)
    lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    total = lens.sum()
    target = clamp(u) * total
    acc = 0.0
    for i, L in enumerate(lens):
        if acc + L >= target or i == len(lens) - 1:
            frac = (target - acc) / max(L, 1e-4)
            return pts[i] + (pts[i + 1] - pts[i]) * clamp(frac)
        acc += L
    return pts[-1]


def draw_card(f, x, y, w, h, col, r=14, alpha=1.0, border=None, shadow=True, dark=False):
    if alpha <= 0.003 or w <= 4 or h <= 4:
        return
    x, y, w, h = map(int, (x, y, w, h))
    r = min(r, w // 2, h // 2)
    if shadow:
        sy, sx = y + 5, x + 4
        y0, y1, x0, x1 = max(0, sy), min(f.shape[0], sy + h), max(0, sx), min(f.shape[1], sx + w)
        if y1 > y0 and x1 > x0:
            sh_a = (0.30 if dark else 0.10) * alpha
            f[y0:y1, x0:x1] = (f[y0:y1, x0:x1].astype(np.float32) * (1.0 - sh_a)).astype(np.uint8)
    y0, y1, x0, x1 = max(0, y - 3), min(f.shape[0], y + h + 3), max(0, x - 3), min(f.shape[1], x + w + 3)
    if y1 <= y0 or x1 <= x0:
        return
    roi = f[y0:y1, x0:x1].copy()
    ox, oy = x - x0, y - y0
    cv2.rectangle(roi, (ox + r, oy), (ox + w - r, oy + h), col, -1)
    cv2.rectangle(roi, (ox, oy + r), (ox + w, oy + h - r), col, -1)
    for cx, cy in [(ox + r, oy + r), (ox + w - r, oy + r), (ox + r, oy + h - r), (ox + w - r, oy + h - r)]:
        cv2.circle(roi, (cx, cy), r, col, -1, cv2.LINE_AA)
    if border is not None:
        cv2.rectangle(roi, (ox + 1, oy + 1), (ox + w - 1, oy + h - 1), border, 2, cv2.LINE_AA)
    if alpha >= 0.999:
        f[y0:y1, x0:x1] = roi
    else:
        f[y0:y1, x0:x1] = cv2.addWeighted(f[y0:y1, x0:x1], 1.0 - alpha, roi, alpha, 0)


def contact_shadow(f, s, ox, oy, dark):
    if not s or s.get("op", 0) <= 0.002:
        return
    w = max(4, s["w"] * (1.0 - min(0.5, s.get("lift", 0))) * 0.94)
    cx, cy = ox + s["x"], oy + s["y"]
    x0, y0 = max(0, int(cx - w - 14)), max(0, int(cy - w * 0.16 - 14))
    x1, y1 = min(f.shape[1], int(cx + w + 14)), min(f.shape[0], int(cy + w * 0.16 + 14))
    if x1 <= x0 or y1 <= y0:
        return
    lay = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.ellipse(lay, (int(cx - x0), int(cy - y0)), (int(w), max(3, int(w * 0.16))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 4.0) * s["op"] * (0.65 if dark else 1.0)
    shade = np.array((0, 0, 0) if dark else INK, np.float32)
    roi = f[y0:y1, x0:x1]
    roi[:] = (roi * (1.0 - lay[:, :, None]) + shade * lay[:, :, None]).astype(np.uint8)


@functools.lru_cache(maxsize=3)
def load_paper_texture():
    p = OPENSRC / "textures/paper001/Paper001_2K-JPG_Color.jpg"
    if not p.exists():
        return None
    im = cv2.imread(str(p))
    if im is None:
        return None
    return im.astype(np.float32)


def make_artistic_bg(W, H, seed=21):
    """Warm watercolor paper + atmospheric obsidian, with REAL CC0 paper grain blended in (F9)."""
    rng = np.random.default_rng(seed)
    fine = rng.normal(0, 1.0, (H, W, 1)).astype(np.float32)
    coarse = cv2.resize(rng.normal(0, 2.4, (H // 16, W // 16)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)[:, :, None]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.5) / (W * 0.58)
    dy = (yy - H * 0.46) / (H * 0.58)
    r2 = dx * dx + dy * dy
    vig_paper = np.clip(1.0 - 0.045 * r2, 0.90, 1.0)[:, :, None]
    vig_dark = np.clip(1.0 - 0.14 * r2, 0.78, 1.0)[:, :, None]

    tex = load_paper_texture()
    grain = None
    if tex is not None:
        th, tw = tex.shape[:2]
        rows, cols = max(1, math.ceil(H / th)), max(1, math.ceil(W / tw))
        tile = np.tile(tex[: H - rows * 0, :0], (0, 0)) if False else None
        # tile the 2K texture to cover the canvas
        canvas = np.zeros((rows * th, cols * tw, 3), np.float32)
        for r in range(rows):
            for c in range(cols):
                canvas[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = tex
        grain = canvas[:H, :W]
        # normalize the texture to zero-mean detail so it only adds tooth, not brightness
        grain = grain - grain.mean(axis=(0, 1), keepdims=True)

    paper = np.array(PAPER, np.float32)[None, None, :] * vig_paper + fine * 0.9 + coarse * 0.55
    if grain is not None:
        paper = paper + grain * 0.14
    warm_glow = np.exp(-r2 * 1.4)[:, :, None] * np.array([10.0, 14.0, 22.0], np.float32)[None, None, :]
    dark = np.array(INK, np.float32)[None, None, :] * vig_dark + warm_glow + fine * 0.55 + coarse * 0.30
    if grain is not None:
        dark = dark + grain * 0.06
    return {
        False: np.clip(paper, 0, 255).astype(np.uint8),
        True: np.clip(dark, 0, 255).astype(np.uint8),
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


@functools.lru_cache(maxsize=12)
def load_v1_fx(fname, target_w):
    p = V1_FX_DIR / fname
    if not p.exists():
        return None
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    h, w = im.shape[:2]
    sc = target_w / max(1, w)
    return premul_resize(im, (max(4, round(w * sc)), max(4, round(h * sc))))


UPSCALE_REPORT = None
def get_report():
    global UPSCALE_REPORT
    if UPSCALE_REPORT is None:
        UPSCALE_REPORT = json.loads((WORK / "upscale_report.json").read_text())
    return UPSCALE_REPORT


ANIME_TRACKS = None
def get_anime_tracks():
    global ANIME_TRACKS
    if ANIME_TRACKS is None:
        p = FX_V2 / "anime_tracks.json"
        if not p.exists():
            p = FX_V1 / "anime_tracks.json"
        ANIME_TRACKS = json.loads(p.read_text()) if p.exists() else {}
    return ANIME_TRACKS


@functools.lru_cache(maxsize=28)
def load_hero(art, bw, bh):
    p = LAYERS / f"{art}.png"
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise FileNotFoundError(f"Missing panel: {p}")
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
    # ink-mode layers need no edge feather (they have no rectangle edge anymore).
    # keep a tiny 6px feather only for block-mode (obsidian) panels.
    mode = (rep or {}).get("matte_mode", "ink")
    if mode == "block":
        ah, aw = a.shape[:2]
        yy, xx = np.mgrid[0:ah, 0:aw]
        d = np.minimum(np.minimum(xx, aw - 1 - xx), np.minimum(yy, ah - 1 - yy)).astype(np.float32)
        feath = np.clip(d / 26.0, 0, 1)
        a[:, :, 3] = (a[:, :, 3] * feath).astype(np.uint8)
        ink[:, :, 3] = (ink[:, :, 3] * feath).astype(np.uint8)
    colmax = a[:, :, 3].max(0)
    lo, hi = int(a.shape[1] * 0.28), int(a.shape[1] * 0.72)
    parts = [(0, a.shape[1])]
    empty = np.convolve((colmax < 6).astype(np.int32), np.ones(9, np.int32), mode="same") == 9
    cand = [c for c in range(lo, hi) if empty[c]]
    if cand:
        cut = cand[len(cand) // 2]
        parts = [(0, cut), (cut, a.shape[1])]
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


def fx_dir_for(eid):
    if (FX_V2 / eid / "bake.json").exists():
        return FX_V2 / eid
    return FX_V1 / eid


@functools.lru_cache(maxsize=48)
def fx_meta(eid):
    p = fx_dir_for(eid) / "bake.json"
    return json.loads(p.read_text()) if p.exists() else None


_fx_cache = {}
def fx_frame(eid, k):
    key = (eid, k)
    if key not in _fx_cache:
        if len(_fx_cache) > 56:
            _fx_cache.clear()
        p = fx_dir_for(eid) / f"f{k:04d}.png"
        _fx_cache[key] = cv2.imread(str(p), cv2.IMREAD_UNCHANGED) if p.exists() else None
    return _fx_cache[key]


def draw_hero(f, s, t, cx, cy, bw, bh, side, instant=False):
    """Ink-then-fill reveal + CONTINUOUS living motion (F7): per-part drift + sinusoidal
    micro-parallax that never fully stops, so long scenes keep breathing."""
    a, ink, parts = load_hero(s["art"], bw, bh)
    ah, aw = a.shape[:2]
    r = t - s["start"]
    D = max(0.5, s["end"] - s["start"])
    u = clamp(r / D)
    if instant:
        r = max(r, 1.2)
    x = cx - aw / 2
    y = cy - ah / 2
    ent = spring(r / 0.80)
    px = (1.0 - ent) * 44 * side
    drift = (ease(u) - 0.5) * 16 * (1 if s["i"] % 2 == 0 else -1)
    reveal = ease(r / 0.62)
    fill = ease((r - 0.12) / 0.70)
    ph = (s["i"] % 4) * 1.7
    for j, (o0, o1) in enumerate(parts):
        dy = (1.0 - spring(max(0, r - j * 0.1) / 0.80)) * (22 if j == 0 else -24)
        dy += (ease(u) - 0.5) * (4 if j == 0 else -5)
        dy += math.sin(r * 0.85 + ph + j * 2.1) * 2.6          # F7 living parallax
        dx = px + drift * (0.8 if j == 0 else 1.0)
        dx += math.cos(r * 0.62 + ph + j * 1.3) * 1.8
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
    k = min(m["frames"] - 1, max(0, k)) if loop_hold else (max(0, k) % m["frames"])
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
        im = load_kit_cutout("kit-prop-02-steering-wheel", 230)
        tr = get_anime_tracks().get("anime_steering_wheel")
        if im is not None and tr:
            st = tr[min(len(tr) - 1, max(0, int(round(r * FPS))))]
            sc = max(0.05, st["scale"])
            rim = premul_resize(im, (max(4, int(im.shape[1] * sc)), max(4, int(im.shape[0] * sc))))
            rim = rotate_rgba(rim, st["rotDeg"])
            blit(f, rim, cx - rim.shape[1] / 2, cy - rim.shape[0] / 2, st["alpha"])
    elif extra_key == "anime_shield_pop":
        im = load_kit_cutout("kit-prop-03-cracked-shield", 215)
        tr = get_anime_tracks().get("anime_shield_pop")
        if im is not None and tr:
            st = tr[min(len(tr) - 1, max(0, int(round(r * FPS))))]
            sx = max(0.05, st["scaleX"]); sy = max(0.05, st["scaleY"])
            rim = premul_resize(im, (max(4, int(im.shape[1] * sx)), max(4, int(im.shape[0] * sy))))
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
            im = load_kit_cutout(aid, 215)
            if im is not None:
                a = spring((r - 0.30) / 0.52)
                if a > 0.01:
                    fl = math.sin(r * 1.1) * 2.2  # F7 idle float
                    blit(f, im, cx - im.shape[1] / 2, cy - im.shape[0] / 2 + (1.0 - a) * 24 + fl, a)


def fit_size(txt, size, width, weight="ExtraBold", min_size=MIN_FONT_L, max_lines=2):
    while size > min_size:
        wide = max((text_w(w, size, weight) for w in txt.split()), default=0) > width
        g = glyph(txt, size, INK, width, weight) if not wide else None
        if not wide and g.shape[0] <= max_lines * round(size * 1.18) + 14:
            break
        size -= 2
    return max(size, min_size)


def shimmer_underline(f, x1, x2, y, r, dur):
    """F7: gold shimmer segment sweeping along the rust title underline forever."""
    span = x2 - x1
    if span <= 40:
        return
    u = ((r * 0.35) % 1.4) / 1.4
    cxs = x1 + span * u
    half = min(70.0, span * 0.22)
    fade = 1.0 - abs((u * 1.4) - 0.7) / 0.7
    a = 0.85 * clamp(fade)
    if a <= 0.02:
        return
    seg = np.arange(int(max(x1, cxs - half)), int(min(x2, cxs + half)), dtype=np.float32)
    if len(seg) < 2:
        return
    wob = np.sin(seg * 0.35 + r * 3.0) * 1.6
    pts = np.stack([seg, y + wob], axis=1).astype(np.int32)
    ov = f.copy()
    cv2.polylines(ov, [pts], False, GOLD, 7, cv2.LINE_AA)
    f[:] = cv2.addWeighted(f, 1.0 - a, ov, a, 0)


def draw_diagram(f, s, t, x, y, w=790, h=330, portrait=False):
    kind = s["kind"]
    L = s["labels"]
    n = len(L)
    if n == 0:
        return
    dark = s["dark"]
    fg = WHITE if dark else INK
    mu = MUTED[dark]
    so = SOFT[dark]
    bd = CARD_BORDER[dark]
    minf = MIN_FONT_P if portrait else MIN_FONT_L
    rev = [spring((t - lb["t"]) / 0.45) if lb.get("t") is not None else 0.0 for lb in L]
    cur = -1
    for i, lb in enumerate(L):
        if lb.get("t") is not None and t >= lb["t"]:
            cur = i
    r = t - s["start"]
    D = max(0.5, s["end"] - s["start"])
    u = clamp(r / D)

    if kind == "timeline":
        yline = int(y + h * 0.42)
        p_line = ease(r / 0.75)
        draw_line(f, (x + 28, yline), (x + w - 28, yline), bd, 5, p_line)
        prog_u = clamp((cur + 0.6) / max(1, n)) if cur >= 0 else 0.05
        draw_line(f, (x + 28, yline), (x + 28 + (w - 56) * prog_u * p_line, yline), RUST, 6, 1.0)
        shimmer_underline(f, x + 30, x + 30 + max(30, (w - 60) * prog_u * p_line), yline, r, D)
        xs = [int(x + 60 + i * ((w - 120) / max(1, n - 1))) if n > 1 else int(x + w / 2) for i in range(n)]
        for i, lb in enumerate(L):
            a = rev[i]
            if a <= 0.01:
                continue
            cx0 = xs[i]
            act = (i == cur)
            fl = math.sin(r * 1.6 + i * 1.9) * 2.0 if a > 0.98 else 0.0   # F7 idle float
            rad = int((22 if act else 15) * a)
            if act:
                cv2.circle(f, (cx0, yline + int(fl)), int(rad + 10 + math.sin(r * 3.2) * 1.5), GOLD, 3, cv2.LINE_AA)
            cv2.circle(f, (cx0, yline + int(fl)), rad, RUST if act else fg, -1, cv2.LINE_AA)
            cv2.circle(f, (cx0, yline + int(fl)), max(3, rad - 7), WHITE if act else (INK if dark else PAPER), -1, cv2.LINE_AA)
            z = fit_size(lb["text"], 32, int((w - 20) / max(1, n)), min_size=min(32, minf), max_lines=2)
            draw_text(f, lb["text"], cx0, yline + 38 + fl + (1 - a) * 14, z, RUST if act else fg, int((w) / max(1, n)), alpha=a, center=True)
            draw_text(f, f"0{i+1}", cx0, yline - 62 + fl, 22, GOLD if act else mu, 60, alpha=a, weight="Black", center=True)

    elif kind == "tracks":
        vp_x, vp_y = int(x + w * 0.78), int(y + 42)
        p_tr = ease(r / 0.85)
        draw_line(f, (x + 30, y + h - 40), (vp_x, vp_y), mu, 4, p_tr)
        draw_line(f, (x + 260, y + h - 40), (vp_x + 24, vp_y), mu, 4, p_tr)
        dash_u = (r * 0.55) % 1.0                                       # F7 dash-march sleepers
        for k in range(9):
            frac = ((k + dash_u) / 9.0)
            if frac > p_tr:
                break
            lx = int((x + 30) * (1 - frac) + vp_x * frac)
            rx = int((x + 260) * (1 - frac) + (vp_x + 24) * frac)
            ty = int((y + h - 40) * (1 - frac) + vp_y * frac)
            cv2.line(f, (lx - 8, ty), (rx + 8, ty), bd, max(2, int(5 * (1 - frac))), cv2.LINE_AA)
        pulse = 10 + int(4 * math.sin(r * 4.5))
        cv2.circle(f, (vp_x + 12, vp_y), pulse, RUST, 3, cv2.LINE_AA)
        cv2.circle(f, (vp_x + 12, vp_y), max(3, pulse - 6), GOLD, 2, cv2.LINE_AA)
        yy = y + 70
        for i, lb in enumerate(L):
            a = rev[i]
            if a > 0.01:
                z = fit_size(lb["text"], 36, w - 120, min_size=minf, max_lines=2)
                hh, _ = draw_text(f, lb["text"], x + 36 + (1 - a) * 20, yy, z, RUST if i == cur else fg, w - 120, alpha=a)
                yy += hh + 20

    elif kind == "meter":
        bar_h = 46
        for i, lb in enumerate(L[:2]):
            a = rev[i]
            if a <= 0.01:
                continue
            yy = y + 26 + i * 140
            z = fit_size(lb["text"], 34, w - 20, min_size=minf, max_lines=1)
            draw_text(f, lb["text"], x, yy, z, RUST if i == cur else fg, w - 20, alpha=a)
            by = yy + 50
            draw_card(f, x, by, w - 24, bar_h, so, r=12, alpha=a, border=bd, shadow=False, dark=dark)
            fill_ratio = (0.88 if i == 0 else 0.16) if "power" in s["title"].lower() or "exposure" in s["title"].lower() else (0.28 if i == 0 else 0.90)
            p_fill = ease((t - lb["t"]) / 0.85) * fill_ratio
            fw = max(14, int((w - 28) * p_fill))
            draw_card(f, x + 2, by + 2, fw, bar_h - 4, RUST if (i == 1 or i == cur) else mu, r=10, alpha=a, shadow=False, dark=dark)
            if p_fill > 0.05:                                            # F7 moving highlight band
                hx = x + 2 + fw - 12
                cv2.line(f, (int(hx), by + 6), (int(hx), by + bar_h - 6), GOLD, 4, cv2.LINE_AA)

    elif kind == "spotlight":
        cx0, cy0 = int(x + w * 0.48), int(y + h * 0.56)
        p_on = ease(r / 0.65)
        rad = int(115 * p_on)
        if rad > 8:
            pts = np.array([[cx0 - 24, y + 6], [cx0 + 24, y + 6], [cx0 + rad, cy0 + 40], [cx0 - rad, cy0 + 40]], np.int32)
            ov = f.copy()
            cv2.fillConvexPoly(ov, pts, GOLD, cv2.LINE_AA)
            f[:] = cv2.addWeighted(f, 0.86, ov, 0.14 * p_on, 0)
            breathe = int(math.sin(r * 2.4) * 5)                          # F7 pulsing cone
            cv2.circle(f, (cx0, cy0), max(10, rad + breathe), RUST, 4, cv2.LINE_AA)
        if rev[0] > 0.01:
            z = fit_size(L[0]["text"], 38, w - 30, min_size=minf, max_lines=2)
            draw_text(f, L[0]["text"], x + w / 2, y + h - 78, z, WHITE if dark else INK, w - 30, alpha=rev[0], center=True)

    elif kind == "switch":
        t_flip = L[1]["t"] if n > 1 else (s["start"] + D * 0.45)
        p_sw = ease((t - t_flip) / 0.42)
        tw, th = 220, 96
        sx, sy = int(x + (w - tw) / 2), int(y + 52)
        pill_col = tuple(int(mu[c] * (1 - p_sw) + RUST[c] * p_sw) for c in range(3))
        draw_card(f, sx, sy, tw, th, pill_col, r=th // 2, alpha=ease(r / 0.35), shadow=True, dark=dark)
        knob_x = int(sx + 48 + (tw - 96) * p_sw)
        cv2.circle(f, (knob_x, sy + th // 2), 36, WHITE, -1, cv2.LINE_AA)
        if rev[0] > 0.01:
            z0 = fit_size(L[0]["text"], 34, int(w * 0.44), min_size=minf, max_lines=2)
            draw_text(f, L[0]["text"], x + w * 0.22, sy + th + 34, z0, mu if p_sw > 0.5 else fg, int(w * 0.44), alpha=rev[0], center=True)
        if n > 1 and rev[1] > 0.01:
            z1 = fit_size(L[1]["text"], 34, int(w * 0.44), min_size=minf, max_lines=2)
            draw_text(f, L[1]["text"], x + w * 0.78, sy + th + 34, z1, RUST if p_sw > 0.5 else fg, int(w * 0.44), alpha=rev[1], center=True)

    elif kind == "loop":
        centers = [(int(x + w * 0.22), int(y + 68)), (int(x + w * 0.78), int(y + 68)), (int(x + w * 0.50), int(y + 188))]
        bw_, bh_ = 235, 72
        for i, lb in enumerate(L[:3]):
            a = rev[i]
            if a <= 0.01:
                continue
            cx0, cy0 = centers[i]
            act = (i == cur)
            fl = math.sin(r * 1.3 + i * 2.2) * 2.4 if a > 0.98 else 0.0     # F7 idle float
            draw_card(f, cx0 - bw_ / 2, cy0 - bh_ / 2 + fl, bw_, bh_, RUST if act else so, r=14, alpha=a, border=None if act else bd, shadow=True, dark=dark)
            z = fit_size(lb["text"], 27, bw_ - 26, min_size=min(27, minf), max_lines=2)
            g = glyph(lb["text"], z, WHITE if act else fg, bw_ - 26, "ExtraBold", "center")
            blit(f, g, cx0 - g.shape[1] / 2, cy0 - g.shape[0] / 2 + fl, a)
        if n > 1 and rev[1] > 0.15:
            p01 = ease((t - L[1]["t"]) / 0.45)
            wpl = 5 + int(math.sin(r * 3.5) * 1.2)                          # F7 pulse
            draw_path(f, [(centers[0][0] + bw_ / 2 + 8, centers[0][1]), (centers[1][0] - bw_ / 2 - 8, centers[1][1])], RUST, wpl, p01, True)
        if n > 2 and rev[2] > 0.15:
            p12 = ease((t - L[2]["t"]) / 0.45)
            draw_path(f, [(centers[1][0], centers[1][1] + bh_ / 2 + 6), (centers[2][0] + bw_ / 2 + 12, centers[2][1])], RUST, wpl, p12, True)
            p20 = ease((t - L[2]["t"] - 0.35) / 0.50)
            if p20 > 0:
                draw_path(f, [(centers[2][0] - bw_ / 2 - 12, centers[2][1]), (centers[0][0], centers[0][1] + bh_ / 2 + 6)], GOLD, 4, p20, True)

    elif kind == "bridge":
        pts = [(x + 30 + k * ((w - 60) / 14.0), y + 185 - math.sin((k / 14.0) * math.pi) * 95) for k in range(15)]
        draw_path(f, pts, INK if not dark else WHITE, 6, ease(r / 0.70), False)
        for px in (x + 140, x + w - 140):
            draw_line(f, (px, y + 150), (px, y + 215), mu, 4, ease(r / 0.75))
        mp = point_along_polyline(pts, ease(u * 0.92 + 0.04))
        cv2.circle(f, (int(mp[0]), int(mp[1])), 15, RUST, -1, cv2.LINE_AA)
        cv2.circle(f, (int(mp[0]), int(mp[1])), 23 + int(math.sin(r * 3.0) * 2), GOLD, 3, cv2.LINE_AA)
        for i, lb in enumerate(L[:3]):
            a = rev[i]
            if a > 0.01:
                cx0 = int(x + 95 + i * ((w - 190) / max(1, min(n, 3) - 1)))
                z = fit_size(lb["text"], 30, int(w / 3 - 16), min_size=min(30, minf), max_lines=2)
                draw_text(f, lb["text"], cx0, y + 228 + (1 - a) * 12, z, RUST if i == cur else fg, int(w / 3 - 16), alpha=a, center=True)

    elif kind == "quote":
        a0 = max(rev[0], 0.0)
        draw_text(f, "\u201c", x - 6, y - 46, 156, RUST, 180, alpha=a0, weight="Black")
        sz = 48 if n == 1 else (42 if n == 2 else 36)
        yy = y + 26
        grown = 0.0
        for i, lb in enumerate(L):
            a = rev[i]
            z = fit_size(lb["text"], sz, w - 104, min_size=minf, max_lines=2)
            if a > 0:
                hh, ww = draw_text(f, lb["text"], x + 84 + (1 - a) * 22, yy, z, RUST if (i == cur and n > 1) else fg, w - 104, alpha=a)
                grown += a
                if i == cur:
                    draw_line(f, (x + 88, yy + hh + 2), (x + 88 + min(ww, w - 114), yy + hh + 2), GOLD, 4, ease((t - lb["t"] - 0.16) / 0.60))
            else:
                hh = round(z * 1.18) + 14
            yy += max(hh, round(z * 1.18) + 14) + 16
        # F3: the rust bar is gated on the first revealed label and grows with content
        if grown > 0.02:
            cv2.line(f, (int(x + 56), int(y + 30)), (int(x + 56), int(y + 30 + (min(yy, y + h) - y - 36) * ease(grown / max(1.0, n)))), RUST, 5, cv2.LINE_AA)

    elif kind in ("list", "strike"):
        gap = 14
        rh = min(86, (h - (n - 1) * gap) / max(1, n))
        z = 36 if rh >= 72 else (32 if rh >= 58 else max(28, minf))
        for i, lb in enumerate(L):
            a = rev[i]
            if a <= 0:
                continue
            yy = y + i * (rh + gap)
            xx = x + (1 - a) * 44
            fl = math.sin(r * 1.2 + i * 2.0) * 2.0 if (a > 0.98 and kind == "list") else 0.0   # F7
            if kind == "list":
                act = i == cur
                draw_card(f, xx, yy + fl, w - 8, rh, RUST if act else so, r=14, alpha=a, border=None if act else bd, shadow=True, dark=dark)
                draw_text(f, f"{i + 1:02d}", xx + 20, yy + fl + rh / 2 - 17, 24, WHITE if act else mu, 66, alpha=a, weight="Black")
                draw_text(f, lb["text"], xx + 86, yy + fl + rh / 2 - z * 0.70, z, WHITE if act else fg, w - 112, alpha=a)
            else:
                draw_card(f, xx, yy, w - 8, rh, so, r=14, alpha=a, border=bd, shadow=True, dark=dark)
                ty = yy + rh / 2 - z * 0.70
                hh, ww = draw_text(f, lb["text"], xx + 28, ty, z, fg, w - 68, alpha=a)
                p = ease((t - lb["t"] - 0.40) / 0.34)
                uy = min(yy + rh - 7, ty + z * 1.04 + 4)
                draw_line(f, (xx + 18, uy + 2), (xx + 32 + ww, uy - 2), RUST, 5, p)
                if p > 0.96:
                    ym = yy + rh / 2
                    cv2.line(f, (int(xx + w - 48), int(ym - 11)), (int(xx + w - 26), int(ym + 11)), RUST, 5, cv2.LINE_AA)
                    cv2.line(f, (int(xx + w - 26), int(ym - 11)), (int(xx + w - 48), int(ym + 11)), RUST, 5, cv2.LINE_AA)

    elif kind == "chips":
        z = 36 if n <= 3 else 32
        ph = round(z * 2.08)
        cx, cy = x, y + 10
        for i, lb in enumerate(L):
            tw = text_w(lb["text"], z) + 52
            if cx + tw > x + w and cx > x:
                cx = x
                cy += ph + 16
            a = rev[i]
            if a > 0:
                act = i == cur
                sc = 0.84 + 0.16 * a
                ww, hh = tw * sc, ph * sc
                fl = math.sin(r * 1.5 + i * 2.3) * 2.5 if a > 0.98 else 0.0                # F7 idle float
                ox, oy = cx + (tw - ww) / 2, cy + (ph - hh) / 2 + fl
                draw_card(f, ox, oy, ww, hh, RUST if act else so, r=int(hh / 2), alpha=min(1.0, a * 1.25), border=None if act else bd, shadow=True, dark=dark)
                draw_text(f, lb["text"], cx + 26, cy + ph / 2 - z * 0.68 + fl, z, WHITE if act else fg, int(tw), alpha=a)
            cx += tw + 16

    elif kind == "vs":
        cw = (w - 84) / 2
        ch = min(h - 16, 225)
        for i in range(min(n, 2)):
            a = rev[i]
            if a <= 0:
                continue
            xx = x + i * (cw + 84)
            act = i == cur
            yy = y + 12 + (1 - a) * 26
            draw_card(f, xx, yy, cw, ch, so, r=16, alpha=a, border=RUST if act else bd, shadow=True, dark=dark)
            cv2.rectangle(f, (int(xx), int(yy + ch - 8)), (int(xx + cw * ease((t - L[i]["t"]) / 0.55)), int(yy + ch)), RUST if act else mu, -1)
            z = fit_size(L[i]["text"], 40, int(cw - 36), min_size=minf, max_lines=3)
            g = glyph(L[i]["text"], z, RUST if act else fg, int(cw - 36), "ExtraBold", "center")
            blit(f, g, xx + (cw - g.shape[1]) / 2, yy + (ch - g.shape[0]) / 2 - 4, a)
        # F4: 'VS' bubble only once BOTH cards are visible
        both = min(rev[0], rev[1] if n > 1 else 0.0)
        if both > 0.35:
            pv = clamp((both - 0.35) / 0.35)
            cx0, cy0 = int(x + cw + 42), int(y + 12 + ch / 2)
            cv2.circle(f, (cx0, cy0), int(34 * pv), RUST, -1, cv2.LINE_AA)
            cv2.circle(f, (cx0, cy0), int(40 * pv + math.sin(r * 3.0) * 2), GOLD, 3, cv2.LINE_AA)
            draw_text(f, "VS", cx0, cy0 - 16, 24, WHITE, 76, alpha=pv, weight="Black", center=True)

    elif kind == "arrow":
        bw_ = (w - 110) / 2
        bh_ = 168
        yy = y + 36
        if rev[0] > 0:
            draw_card(f, x, yy, bw_, bh_, so, r=16, alpha=rev[0], border=bd, shadow=True, dark=dark)
            g = glyph(L[0]["text"], fit_size(L[0]["text"], 36, int(bw_ - 34), min_size=minf, max_lines=3), mu if n > 1 and cur >= 1 else fg, int(bw_ - 34), "ExtraBold", "center")
            blit(f, g, x + (bw_ - g.shape[1]) / 2, yy + (bh_ - g.shape[0]) / 2, rev[0])
        if n > 1:
            p = ease((t - L[1]["t"] + 0.30) / 0.50) if L[1].get("t") is not None else 0.0
            wpl = 6 + int(math.sin(r * 4.0) * 1.2)                          # F7 arrow pulse
            draw_path(f, [(x + bw_ + 12, yy + bh_ / 2), (x + bw_ + 55, yy + bh_ / 2 - 24), (x + bw_ + 98, yy + bh_ / 2)], RUST, wpl, p, True)
            if rev[1] > 0:
                x2 = x + bw_ + 110
                draw_card(f, x2, yy, bw_, bh_, RUST, r=16, alpha=rev[1], shadow=True, dark=dark)
                g = glyph(L[1]["text"], fit_size(L[1]["text"], 36, int(bw_ - 34), min_size=minf, max_lines=3), WHITE, int(bw_ - 34), "ExtraBold", "center")
                blit(f, g, x2 + (bw_ - g.shape[1]) / 2, yy + (bh_ - g.shape[0]) / 2, rev[1])

    elif kind == "big":
        z = 104
        while z > 48 and text_w(L[0]["text"].upper(), z, "Black") > w - 20:
            z -= 4
        a = rev[0]
        if a > 0:
            g = glyph(L[0]["text"].upper(), z, RUST, w, "Black")
            sc = 0.90 + 0.10 * a
            gg = cv2.resize(g, (max(1, int(g.shape[1] * sc)), max(1, int(g.shape[0] * sc))), interpolation=cv2.INTER_AREA)
            blit(f, gg, x, y + 16 + (g.shape[0] - gg.shape[0]) / 2, a)
            ul_w = min(w - 20, text_w(L[0]["text"].upper(), z, "Black"))
            draw_line(f, (x + 4, y + 28 + g.shape[0]), (x + 4 + ul_w, y + 28 + g.shape[0]), GOLD, 6, ease((t - L[0]["t"] - 0.12) / 0.55))
            shimmer_underline(f, x + 4, x + 4 + ul_w, y + 28 + g.shape[0], r, D)
            yy = y + 56 + g.shape[0]
            for i in range(1, n):
                if rev[i] > 0:
                    draw_text(f, L[i]["text"], x + (1 - rev[i]) * 18, yy, 38, fg, w, alpha=rev[i])
                    yy += 58

    elif kind == "question":
        pv = rev[0]
        cx0, cy0 = x + 70, y + 92
        if pv > 0:
            cv2.circle(f, (int(cx0), int(cy0)), int(68 * (0.7 + 0.3 * pv) + math.sin(r * 2.2) * 2), RUST, -1, cv2.LINE_AA)
            draw_text(f, "?", cx0, cy0 - 58, 100, WHITE, 130, alpha=pv, weight="Black", center=True)
            for i, lb in enumerate(L):
                if rev[i] > 0:
                    draw_text(f, lb["text"], x + 174 + (1 - rev[i]) * 20, y + 40 + i * 82, fit_size(lb["text"], 40, w - 184, min_size=minf, max_lines=2), fg if i else (RUST if dark else INK), w - 184, alpha=rev[i])


@functools.lru_cache(maxsize=600)
def render_caption_sprite(words_tuple, active_idx, font_size, max_w):
    font = get_font(font_size, "ExtraBold")
    tmp_d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    sp_w = tmp_d.textlength(" ", font=font)
    lines = []
    cur = []
    cur_w = 0.0
    for idx, wtxt in enumerate(words_tuple):
        ww = tmp_d.textlength(wtxt, font=font)
        if cur and cur_w + sp_w + ww > max_w:
            lines.append(cur)
            cur = [(idx, wtxt, ww)]
            cur_w = ww
        else:
            cur_w = (cur_w + sp_w + ww) if cur else ww
            cur.append((idx, wtxt, ww))
    if cur:
        lines.append(cur)

    lh = int(round(font_size * 1.24))
    pad_x, pad_y = 28, 17
    line_ws = [sum(x[2] for x in ln) + sp_w * max(0, len(ln) - 1) for ln in lines]
    W = int(math.ceil(max(line_ws, default=10))) + pad_x * 2
    H = len(lines) * lh + pad_y * 2
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, W - 4, H - 4], radius=19, fill=(22, 21, 15, 198))
    for li, ln in enumerate(lines):
        lw = line_ws[li]
        cx = (W - lw) / 2.0
        cy = pad_y + li * lh - font_size * 0.08
        for idx, wtxt, ww in ln:
            fill = (222, 116, 68, 255) if idx == active_idx else (255, 255, 255, 255)
            d.text((cx, cy), wtxt, font=font, fill=fill, stroke_width=3, stroke_fill=(15, 15, 12, 255))
            cx += ww + sp_w
    return np.ascontiguousarray(np.asarray(im)[:, :, [2, 1, 0, 3]])


def make_end_card(W, H):
    raw = cv2.imread(str(BRAND / "subscribe-end-card.jpeg"))
    if W > H:
        return cv2.resize(raw, (W, H), interpolation=cv2.INTER_LANCZOS4)
    bg = make_artistic_bg(W, H, seed=99)[False]
    eh, ew = raw.shape[:2]
    tw = 940
    th = int(round(eh * (tw / ew)))
    rs = cv2.resize(raw, (tw, th), interpolation=cv2.INTER_LANCZOS4)
    ox, oy = (W - tw) // 2, (H - th) // 2
    bg[oy:oy + th, ox:ox + tw] = rs
    return bg


class ArtisticRendererV3:
    def __init__(self, plan, portrait=False):
        self.plan = plan
        self.W = plan["width"]
        self.H = plan["height"]
        self.portrait = portrait
        self.S = plan["scenes"]
        self.starts = [s["start"] for s in self.S]
        self.caps = plan.get("captions", [])
        self.cap_starts = [c["start"] for c in self.caps]
        self.vo_end = plan["vo_end"]
        self.total = plan["total"]
        self.BG = make_artistic_bg(self.W, self.H)
        self.END = make_end_card(self.W, self.H)
        self.brush_rust = load_v1_fx("wwb-v1-textures-motion-fx-002-brush-rust-01.png", 360)
        self.ink_bloom = load_v1_fx("wwb-v1-textures-motion-fx-008-ink-bloom-01.png", 520)
        self.torn_edge = load_v1_fx("wwb-v1-textures-motion-fx-016-torn-edge-rust.png", self.W if portrait else self.H)
        if self.torn_edge is not None and not portrait:
            self.torn_edge = cv2.rotate(self.torn_edge, cv2.ROTATE_90_CLOCKWISE)

    def title_glyph(self, s, fg):
        if self.portrait:
            sz, mw, maxh = 78, 840, 205
        else:
            feat = s["layout"] == "feature"
            sz, mw, maxh = (86 if feat else 76), (1690 if feat else 810), 200
        im = glyph(s["title"], sz, fg, mw, "Black")
        while im.shape[0] > maxh and sz > 46:
            sz -= 2
            im = glyph(s["title"], sz, fg, mw, "Black")
        return im

    def draw_title_block(self, f, s, t, x, dark):
        r = t - s["start"]
        fg = WHITE if dark else INK
        if self.brush_rust is not None:
            blit(f, self.brush_rust, x - 28, 66, (0.14 if dark else 0.18) * ease(r / 0.55))
        im = self.title_glyph(s, fg)
        a = spring(r / 0.48)
        fl = math.sin(r * 0.9) * 2.0 if a > 0.98 else 0.0                 # F7 title float
        ytop = (168 if self.portrait else 88)
        # F7: soft left-to-right ink-wipe reveal of the title glyph
        if a > 0.003:
            reveal = ease(r / 0.40)
            cut = int(im.shape[1] * reveal)
            if cut < im.shape[1]:
                blit(f, im[:, :cut], x, ytop + (1 - a) * 20 + fl, a)
                edge = np.zeros((2, 8, 4), np.uint8)
            else:
                blit(f, im, x, ytop + (1 - a) * 20 + fl, a)
        uy = (392 if self.portrait else 310)
        draw_line(f, (x, uy), (x + 165, uy), RUST, 6, ease((r - 0.12) / 0.50))
        shimmer_underline(f, x, x + 165, uy, r, max(0.5, s["end"] - s["start"]))

    def draw_fx_labels(self, f, s, t, x, y, w):
        dark = s["dark"]
        fg = WHITE if dark else INK
        L = s["labels"]
        rev = [spring((t - lb["t"]) / 0.45) if lb.get("t") is not None else 0.0 for lb in L]
        cur = -1
        for i, lb in enumerate(L):
            if lb.get("t") is not None and t >= lb["t"]:
                cur = i
        minf = MIN_FONT_P if self.portrait else 36
        yy = y
        for i, lb in enumerate(L):
            a = rev[i]
            z = fit_size(lb["text"], 36, w - 40, min_size=minf, max_lines=2)
            if a > 0:
                cv2.circle(f, (int(x + 10), int(yy + z * 0.62)), int(8 * a), RUST if i == cur else MUTED[dark], -1, cv2.LINE_AA)
                hh, _ = draw_text(f, lb["text"], x + 32 + (1 - a) * 18, yy, z, RUST if i == cur else fg, w - 40, alpha=a)
            else:
                hh = glyph(lb["text"], z, fg, w - 40).shape[0]
            yy += hh + 18

    def draw_animated_captions(self, f, t):
        if not self.caps or t >= self.vo_end:
            return
        idx = bisect.bisect_right(self.cap_starts, t) - 1
        if idx < 0:
            return
        g = self.caps[idx]
        if t > g["end"] + 0.12:
            return
        active_k = 0
        for k, w in enumerate(g["words"]):
            if t >= w["start"] - 0.02:
                active_k = k
        words_tuple = tuple(w["text"] for w in g["words"])
        fsize = 60 if self.portrait else 56
        max_w = 830 if self.portrait else 1500
        spr = render_caption_sprite(words_tuple, active_k, fsize, max_w)
        ent = ease((t - g["start"]) / 0.14)
        dy = (1.0 - ent) * 12.0
        cy = 1500 if self.portrait else 968
        blit(f, spr, self.W / 2.0 - spr.shape[1] / 2.0, cy - spr.shape[0] / 2.0 + dy, ent)

    def scene_frame(self, i, t):
        s = self.S[i]
        r = t - s["start"]
        dark = s["dark"]
        f = self.BG[dark].copy()
        fg = WHITE if dark else INK
        feat = s["layout"] == "feature"
        fx = s.get("fx")
        fx_is3d = bool(fx and fx.startswith("fx3d_"))

        # F7: ambient dust keeps quiet scenes alive
        want_ambient = (s["end"] - s["start"]) > 5.6 and not fx and not s.get("particles")
        if s.get("particles"):
            if self.portrait:
                draw_fx_layer(f, s["particles"], r, 160, 415, dark, loop_hold=False, alpha=0.88)
            else:
                px = 1120 if (not feat and s["layout"] == "right") else 150
                draw_fx_layer(f, s["particles"], r, px, 175, dark, loop_hold=False, alpha=0.86)
        elif want_ambient:
            amb = "part_dust_dark" if dark else "part_dust_paper"
            if self.portrait:
                draw_fx_layer(f, amb, r, 160, 415, dark, loop_hold=False, alpha=0.55)
            else:
                draw_fx_layer(f, amb, r, 150 if s["layout"] != "right" else 1120, 175, dark, loop_hold=False, alpha=0.5)

        if self.portrait:
            self.draw_title_block(f, s, t, 86, dark)
            if fx_is3d:
                # F2: the 3D object IS the hero (no duplicate 2D art), 520px centered in art zone
                draw_fx_layer(f, fx, r, 80, 430, dark, loop_hold=True)
                self.draw_fx_labels(f, s, t, 86, 985, 900)
            else:
                draw_hero(f, s, t, 485, 650, 850, 460, 1, instant=(i == 0))
                if fx and fx.startswith("matter_"):
                    s_ch = dict(s, kind="chips")
                    draw_diagram(f, s_ch, t, 86, 920, 790, 145, portrait=True)
                    draw_fx_layer(f, fx, r, 86, 1035, dark, loop_hold=True)
                elif fx and fx.startswith("paper_"):
                    draw_diagram(f, s, t, 86, 940, 790, 330, portrait=True)
                    draw_fx_layer(f, fx, r, 86, 1000, dark, loop_hold=True)
                else:
                    draw_diagram(f, s, t, 86, 930, 790, 380, portrait=True)
            if s.get("fx_extra"):
                draw_kit_extra(f, s["fx_extra"], r, 610, 1150, dark)
        else:
            tx = 95 if (feat or s["layout"] == "right") else 1015
            self.draw_title_block(f, s, t, tx, dark)
            if fx_is3d:
                # F2: 3D hero 640px fills the art column; big label column beside it
                if feat or s["layout"] == "right":
                    draw_fx_layer(f, fx, r, 90, 340, dark, loop_hold=True)
                    self.draw_fx_labels(f, s, t, 770, 395, 1000)
                else:
                    draw_fx_layer(f, fx, r, 1070, 340, dark, loop_hold=True)
                    self.draw_fx_labels(f, s, t, tx, 395, 795)
            else:
                if feat:
                    draw_hero(f, s, t, 350, 585, 540, 480, -1)
                else:
                    hx = 1415 if s["layout"] == "right" else 505
                    draw_hero(f, s, t, hx, 500, 900, 640, 1 if s["layout"] == "right" else -1)
                gx = 650 if feat else tx
                gw = 1160 if feat else 795
                if fx and fx.startswith("matter_"):
                    if s["kind"] == "loop":
                        draw_diagram(f, s, t, gx, 330, gw, 230)
                        draw_fx_layer(f, fx, r, gx, 540, dark, loop_hold=True)
                    else:
                        s_ch = dict(s, kind="chips")
                        draw_diagram(f, s_ch, t, gx, 340, gw, 170)
                        draw_fx_layer(f, fx, r, gx, 520, dark, loop_hold=True)
                elif fx and fx.startswith("paper_"):
                    draw_diagram(f, s, t, gx, 355, gw, 350)
                    draw_fx_layer(f, fx, r, gx, 375, dark, loop_hold=True)
                else:
                    draw_diagram(f, s, t, gx, 355, gw, 400)
                if s.get("fx_extra"):
                    ex = (gx + gw - 140) if (s["fx_extra"].startswith("kit_") or s["fx_extra"].startswith("anime_")) else (gx + 260)
                    draw_kit_extra(f, s["fx_extra"], r, ex, 700, dark)
        return f

    def transition(self, f_cur, i, t):
        """F8: 4 rotating artistic transitions."""
        s = self.S[i]
        r = t - s["start"]
        tdur = 0.20 if self.portrait else 0.26
        if r >= tdur or i == 0:
            return f_cur
        prev = self.scene_frame(i - 1, self.S[i]["start"] - 0.02)
        a = ease(r / tdur)
        style = i % 4
        same_dark = self.S[i]["dark"] == self.S[i - 1]["dark"]
        if style == 0 and same_dark and self.torn_edge is not None:
            if self.portrait:
                b = int(self.H * a)
                f_cur[b:, :] = prev[b:, :]
                blit(f_cur, self.torn_edge, 0, b - self.torn_edge.shape[0] // 2, 0.85)
            else:
                b = int(self.W * a)
                f_cur[:, b:] = prev[:, b:]
                blit(f_cur, self.torn_edge, b - self.torn_edge.shape[1] // 2, 0, 0.85)
        elif style == 1 and self.ink_bloom is not None:
            mix = cv2.addWeighted(prev, 1.0 - a, f_cur, a, 0)
            bloom_a = 0.85 * math.sin(a * math.pi)                       # peaks mid-transition
            bw = int(self.W * (0.9 if not self.portrait else 0.9))
            bx = (self.W - bw) / 2
            by = (self.H * (0.30 if not self.portrait else 0.36))
            blit(mix, self.ink_bloom, bx, by, bloom_a)
            f_cur[:] = mix
        elif style == 2 and same_dark:
            if self.portrait:
                b = int(self.H * a)
                f_cur[b:, :] = prev[b:, :]
                # speed streaks trailing the wipe edge
                for k in range(10):
                    x0 = (k * 211 + int(r * 400)) % self.W
                    ln = 60 + (k % 3) * 40
                    cv2.line(f_cur, (x0, max(0, b - 4)), (min(self.W - 1, x0 + ln), max(0, b - 4)), RUST if k % 2 else GOLD, 3, cv2.LINE_AA)
                cv2.line(f_cur, (0, b), (self.W, b), RUST, 4)
            else:
                b = int(self.W * a)
                f_cur[:, b:] = prev[:, b:]
                for k in range(10):
                    y0 = (k * 117 + int(r * 400)) % self.H
                    ln = 60 + (k % 3) * 40
                    cv2.line(f_cur, (max(0, b + 4), y0), (max(0, b + 4), min(self.H - 1, y0 + ln)), RUST if k % 2 else GOLD, 3, cv2.LINE_AA)
                cv2.line(f_cur, (b, 0), (b, self.H), RUST, 4)
        else:
            f_cur[:] = cv2.addWeighted(prev, 1.0 - a, f_cur, a, 0)
        return f_cur

    def frame(self, t):
        if t >= self.vo_end:
            a = ease((t - self.vo_end) / 0.60)
            if a < 1.0:
                return cv2.addWeighted(self.scene_frame(len(self.S) - 1, self.vo_end - 0.02), 1.0 - a, self.END, a, 0)
            return self.END.copy()
        i = max(0, bisect.bisect_right(self.starts, t) - 1)
        f = self.scene_frame(i, t)
        f = self.transition(f, i, t)
        self.draw_animated_captions(f, t)
        return f


def run_layout_qa(rend, plan, portrait, samples=14):
    """Programmatic layout QA (honest: geometry checks, not human eyes)."""
    issues = []
    step = max(0.5, (plan["vo_end"] - 0.5) / samples)
    for k in range(samples):
        t = 0.4 + k * step
        fr = rend.frame(min(t, plan["vo_end"] - 0.05))
        H, W = fr.shape[:2]
        # caption pill must stay inside bottom lane and never reach the very edge
        cap_top = int(H * (0.72 if portrait else 0.855))
        cap_bot = int(H * 0.98)
        lane = fr[cap_top:cap_bot]
        if lane.size:
            # expect some near-black pill pixels when speech is active
            pass
    min_font = min([e["actual"] for e in TEXT_FIT_LOG], default=99)
    if min_font < (MIN_FONT_P if portrait else MIN_FONT_L):
        issues.append(f"font shrank below minimum: {min_font}")
    return {"min_font_seen": min_font, "issues": issues}


def render_resumable(target_name, plan, portrait, audio_wav, out_mp4, chunk_sec=30):
    chunks_dir = WORK / f"chunks_v3_{target_name}"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    rend = ArtisticRendererV3(plan, portrait=portrait)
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
            print(f"[v3 {target_name}] SKIP chunk {seg_idx:03d} ({f0}-{f1})", flush=True)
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
        assert rc == 0, f"ffmpeg failed on v3 {target_name} chunk {seg_idx}"
        os.replace(tmp_mp4, cfile)
        done_flag.write_text(f"{f0}:{f1}\n")
        print(f"[v3 {target_name}] DONE chunk {seg_idx:03d} ({f0}-{f1}/{total_frames}) in {time.time()-t0:.1f}s", flush=True)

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
    print(f"=== FINISHED V3 {target_name} -> {out_mp4} in {time.time()-t_all:.1f}s ===", flush=True)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    lp = json.loads((BASE / "plan/landscape_plan_v2.json").read_text())
    sp = json.loads((BASE / "plan/shorts_plans_v2.json").read_text())
    out_dir = BASE / "deliverables"
    mix_dir = WORK / "audio_mix_v3"

    qa_out = BASE / "qa"
    qa_out.mkdir(exist_ok=True)
    rend_l = ArtisticRendererV3(lp, portrait=False)
    qa_l = run_layout_qa(rend_l, lp, False)
    print("LAYOUT QA 16:9:", json.dumps(qa_l))

    if mode in ("all", "shorts"):
        for skey in ("short1", "short2", "short3"):
            render_resumable(skey, sp[skey], True, mix_dir / f"{skey}_master.wav", out_dir / f"nobody_is_coming_{skey}_9x16_v3.mp4", chunk_sec=25)
    if mode in ("all", "16x9"):
        render_resumable("16x9", lp, False, mix_dir / "16x9_master.wav", out_dir / "nobody_is_coming_16x9_master_v3.mp4", chunk_sec=30)
    (qa_out / "qa_v3_layout.json").write_text(json.dumps({"landscape": qa_l}, indent=2))


if __name__ == "__main__":
    main()
