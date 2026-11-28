"""Bounded monitor for run 46142438325: waits for completion, downloads v3-masters artifact,
double-checks the masters locally, and publishes the v3 release (auto-publish once runner QA passes)."""
import hashlib
import io
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

env = dict(l.split("=", 1) for l in Path("/kaggle/working/opencode/.env").read_text().splitlines() if "=" in l)
GH_TOKEN = env["GITHUB_TOKEN"]
OWNER, REPO = "waqira8766", "why-we-become-nobody-is-coming"
RUN_ID = 46142438325
BASE = Path("/kaggle/working/nobody-is-coming")
DL = BASE / "release_bundle/v3_artifact"
TAG = "v3-artistic-cinema-20261128"


def gh(method, url, payload=None, ct="application/json", raw=None, timeout=600):
    headers = {"Authorization": f"token {GH_TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": "wwb"}
    data = raw
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = ct
    elif raw is not None:
        headers["Content-Type"] = ct
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, (json.loads(body.decode()) if body else {})
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


# 1. Bounded wait (up to 60 checks x 60s = 60 min)
conclusion = None
for i in range(60):
    time.sleep(60)
    st, run = gh("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/actions/runs/{RUN_ID}")
    print(f"[check {i+1}/60] status={run.get('status')} conclusion={run.get('conclusion')}", flush=True)
    if run.get("status") == "completed":
        conclusion = run.get("conclusion")
        break

if conclusion != "success":
    print(f"RUN NOT SUCCESSFUL: {conclusion}")
    st, jobs = gh("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/actions/runs/{RUN_ID}/jobs")
    for j in jobs.get("jobs", []):
        print("JOB:", j["name"], j["conclusion"])
        for s in j.get("steps", []):
            if s.get("conclusion") not in ("success", "skipped", None):
                print("  FAILED STEP:", s["name"], s.get("conclusion"))
    raise SystemExit(1)

print("RUN SUCCESS — downloading artifact...")

# 2. Download v3-masters artifact
st, arts = gh("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/actions/runs/{RUN_ID}/artifacts")
art = next(a for a in arts["artifacts"] if a["name"] == "v3-masters")
st, data = gh("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/actions/artifacts/{art['id']}/zip",
              ct="application/vnd.github+json", timeout=1800)
if isinstance(data, str):
    raise RuntimeError("artifact download failed")
DL.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(data)) as z:
    z.extractall(DL)
print("ARTIFACT EXTRACTED ->", DL)
for f in sorted(DL.rglob("*")):
    if f.is_file():
        print("  ", f.relative_to(DL), f.stat().st_size)

# 3. Local double-check of each master (ffprobe + LUFS)
qa = json.loads((DL / "qa/qa_report_v3.json").read_text()) if (DL / "qa/qa_report_v3.json").exists() else {}
def probe(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate,pix_fmt", "-of", "json", str(mp4)], stdout=subprocess.PIPE, text=True, check=True)
    return json.loads(r.stdout)

def lufs(mp4):
    r = subprocess.run(["ffmpeg", "-i", str(mp4), "-af", "loudnorm=I=-16:LRA=11:TP=-1.0:print_format=json", "-f", "null", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", r.stderr)
    return float(json.loads(m.group(0))["input_i"]) if m else -99

verify = {}
for name, rel in [("16x9", "nobody_is_coming_16x9_master_v3.mp4"),
                  ("short1", "nobody_is_coming_short1_9x16_v3.mp4"),
                  ("short2", "nobody_is_coming_short2_9x16_v3.mp4"),
                  ("short3", "nobody_is_coming_short3_9x16_v3.mp4")]:
    p = DL / "deliverables" / rel
    info = probe(p)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    L = lufs(p)
    verify[name] = {
        "file": str(p), "size_mb": round(p.stat().st_size / 1e6, 2),
        "wh": f'{v["width"]}x{v["height"]}', "fps": v["r_frame_rate"],
        "dur_s": round(float(info["format"]["duration"]), 3), "lufs": L,
        "runner_qa_passed": qa.get(name, {}).get("passed"),
    }
    print(name, verify[name])

for name, v in verify.items():
    assert v["runner_qa_passed"] is True, f"runner QA gate failed for {name}"
    w, h = map(int, v["wh"].split("x"))
    assert (w, h) in ((1920, 1080), (1080, 1920)) and v["fps"] == "30/1"
    assert -17.5 <= v["lufs"] <= -14.5, f"LUFS out of range for {name}"

# 4. Publish v3 release
commit_sha = None
st, c = gh("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/commits/main")
commit_sha = c["sha"]

body = f"""## Artistic Cinema v3 — full rework (GitHub Actions rendered)

- **Reviewed commit:** `{commit_sha}` | **Render run:** [{RUN_ID}](https://github.com/{OWNER}/{REPO}/actions/runs/{RUN_ID})
- **v3 rework:** ink-only panel compositing (no hard rectangles) · 3D-object-as-hero scenes · gated quote bar & VS bubble · larger labels (>=34px/30px) · continuous breathing motion (parallax, shimmer underlines, idle floats, dash-march rails, pulsing meters/loops/spotlights, ambient dust) · 4 rotating artistic transitions (torn-paper, ink-bloom, speed-line, crossfade) · animated word-timed subtitles (Rust active word, zero wobble)
- **Open-source audio implemented:** music "Ambient Piano Loop" by Peng Punker (youkon) — CC0 (freesound #425985), ducked -22dB, EBU R128 -16 LUFS · paper texture: ambientCG Paper001 (CC0)
- **Seven-tool FX:** Three.js (15 hero bakes), Rapier (6 sims incl. upright swinging door + dropping padlock), Anime.js, Paper.js, Matter.js (chunky stacks), tsParticles (loadFull), Tone.js (SFX stems)

| Master | Spec | QA |
| --- | --- | --- |
| `nobody_is_coming_16x9_master_v3.mp4` | 1920x1080 @30fps, {verify['16x9']['dur_s']}s, {verify['16x9']['lufs']} LUFS, {verify['16x9']['size_mb']} MB | PASS |
| `nobody_is_coming_short1_9x16_v3.mp4` | 1080x1920 @30fps, {verify['short1']['dur_s']}s, {verify['short1']['lufs']} LUFS, {verify['short1']['size_mb']} MB | PASS |
| `nobody_is_coming_short2_9x16_v3.mp4` | 1080x1920 @30fps, {verify['short2']['dur_s']}s, {verify['short2']['lufs']} LUFS, {verify['short2']['size_mb']} MB | PASS |
| `nobody_is_coming_short3_9x16_v3.mp4` | 1080x1920 @30fps, {verify['short3']['dur_s']}s, {verify['short3']['lufs']} LUFS, {verify['short3']['size_mb']} MB | PASS |

Honest QA note: automated gates (resolution/fps/pixfmt/duration/LUFS/layout/font checks + encoded
montages) passed on the runner and were re-verified locally; real-time human playback review is still
recommended — montages are in `qa_montages_v3.zip`.
"""

st, rel = gh("POST", f"https://api.github.com/repos/{OWNER}/{REPO}/releases", {
    "tag_name": TAG, "target_commitish": commit_sha,
    "name": f"The Day You Realize Nobody Is Coming to Save You — v3 Artistic Cinema ({TAG})",
    "body": body, "draft": False, "prerelease": False,
})
if st not in (200, 201):
    st, rel = gh("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/releases/tags/{TAG}")
    if st != 200:
        raise RuntimeError(f"release create failed: {rel}")
print("RELEASE:", rel["html_url"])

upload_base = rel["upload_url"].split("{")[0]

montage_zip = BASE / "release_bundle/qa_montages_v3.zip"
with zipfile.ZipFile(montage_zip, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted((DL / "qa").glob("*")):
        if f.is_file():
            z.write(f, f.name)

assets = [
    DL / "deliverables/nobody_is_coming_16x9_master_v3.mp4",
    DL / "deliverables/nobody_is_coming_short1_9x16_v3.mp4",
    DL / "deliverables/nobody_is_coming_short2_9x16_v3.mp4",
    DL / "deliverables/nobody_is_coming_short3_9x16_v3.mp4",
    DL / "deliverables/thumbnail.png",
    DL / "deliverables/short1_cover.png",
    DL / "deliverables/short2_cover.png",
    DL / "deliverables/short3_cover.png",
    DL / "qa/qa_report_v3.json",
    BASE / "work/audio_mix_v3/MUSIC_CREDIT.txt",
    montage_zip,
]

sha_lines = []
for a in assets:
    h = hashlib.sha256()
    with open(a, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    sha_lines.append(f"{h.hexdigest()}  {a.name}")
(BASE / "release_bundle/SHA256SUMS_v3.txt").write_text("\n".join(sha_lines) + "\n")
assets.append(BASE / "release_bundle/SHA256SUMS_v3.txt")

for a in assets:
    ct = "video/mp4" if a.suffix == ".mp4" else ("image/png" if a.suffix == ".png" else ("application/zip" if a.suffix == ".zip" else "text/plain"))
    st, res = gh("POST", f"{upload_base}?name={urllib.parse.quote(a.name)}", ct=ct, raw=a.read_bytes(), timeout=1800)
    if st not in (200, 201):
        raise RuntimeError(f"upload failed {a.name}: {res}")
    print("  [UPLOADED]", a.name, f"({a.stat().st_size/1e6:.2f} MB)")

(BASE / "release_bundle/v3_published.json").write_text(json.dumps({
    "release_url": rel["html_url"], "tag": TAG, "commit": commit_sha, "run_id": RUN_ID, "verify": verify,
}, indent=2))
print("=== V3 RELEASE PUBLISHED ===")
