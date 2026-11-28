import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

SRC = Path("/kaggle/working/nobody-is-coming")
STAGE = Path("/kaggle/working/nobody-is-coming-repo")
REL_DIR = Path("/kaggle/working/nobody-is-coming/release_bundle")

# Load GITHUB_TOKEN securely from .env (never written to repo or logs)
env = {}
for ln in Path("/kaggle/working/opencode/.env").read_text().splitlines():
    if "=" in ln and not ln.strip().startswith("#"):
        k, v = ln.split("=", 1)
        env[k.strip()] = v.strip()
GH_TOKEN = env["GITHUB_TOKEN"]
OWNER = "waqira8766"
REPO = "why-we-become-nobody-is-coming"
TAG = "v2-artistic-20261128"

# 1. Stage clean reproducible repo
if STAGE.exists():
    shutil.rmtree(STAGE)
STAGE.mkdir(parents=True)
REL_DIR.mkdir(parents=True, exist_ok=True)

copy_dirs = ["scripts", "plan", "subtitles", "qa"]
for d in copy_dirs:
    shutil.copytree(SRC / d, STAGE / d)

# Copy fx source only (exclude node_modules)
(STAGE / "fx").mkdir()
for fn in ["package.json", "package-lock.json", "studio.html", "studio_v2.html", "bake_all.mjs", "bake_v2.mjs"]:
    if (SRC / "fx" / fn).exists():
        shutil.copy2(SRC / "fx" / fn, STAGE / "fx" / fn)

# Copy top-level docs & aligned transcript
for fn in ["seo.md", "shorts_scripts.md", "transcript.txt", "transcript_timed.txt", "voiceover.json"]:
    shutil.copy2(SRC / fn, STAGE / fn)

# Copy verification summary JSON
(STAGE / "qa/seven_tool_verification.json").write_text((SRC / "work/fx_out/seven_tool_verification.json").read_text())

# Write clean README.md
(STAGE / "README.md").write_text("""# Why We Become — The Day You Realize Nobody Is Coming to Save You

Complete **Artistic Cinema v2** production package: 1 landscape episode (`1920×1080`, `30 fps`, `10m 16.1s`) + 3 native vertical Shorts (`1080×1920`, `30 fps`), rendered locally with resumable chunk checkpoints, verified **Deepgram nova-3** word-level alignment, **Google Flow** artwork (`34/34` sheets, covers & animation kit), and full **7-tool JS/3D compliance** (`Three.js`, `Rapier`, `Anime.js`, `Paper.js`, `Matter.js`, `tsParticles`, `Tone.js`).

## Release Deliverables (`v2-artistic-20261128`)
- `nobody_is_coming_16x9_master_v2.mp4` — `1920×1080 @ 30fps`, `616.13s`, `-16.04 LUFS`, `90.0 MB`
- `nobody_is_coming_short1_9x16_v2.mp4` — `1080×1920 @ 30fps`, `46.27s`, `-16.08 LUFS`, `7.71 MB`
- `nobody_is_coming_short2_9x16_v2.mp4` — `1080×1920 @ 30fps`, `51.77s`, `-16.33 LUFS`, `8.78 MB`
- `nobody_is_coming_short3_9x16_v2.mp4` — `1080×1920 @ 30fps`, `43.37s`, `-16.04 LUFS`, `7.29 MB`
- `thumbnail.png` (`1280×720`) + `short1_cover.png`, `short2_cover.png`, `short3_cover.png` (`1080×1920`)
- `subtitles_all.zip` (`.srt` + `.ass` files for all 4 masters)
- `qa_montages_and_reports.zip` (encoded QA montages + technical JSON reports)
- `SHA256SUMS.txt`

## Repository Layout
- `scripts/` — Audio DSP chain, Deepgram nova-3 alignment, panel/kit extractor, lo-fi BGM + Tone.js mixer, Artistic Cinema v2 compositor, thumbnail & QA runner
- `fx/` — Seven-tool JS/3D Chromium baker (`Three.js`, `Rapier`, `Anime.js`, `Paper.js`, `Matter.js`, `tsParticles`, `Tone.js`)
- `plan/` — Landscape & Shorts scene plans, Google Flow Bundle 1 & Bundle 2 prompts, panel sync review, seven-tool coverage ledger
- `subtitles/` — Word-timed `.ass` and `.srt` files
- `qa/` — Encoded QA montages and verified hard-fail QA reports
- `seo.md` — YouTube titles, descriptions, verified chapter timestamps, tags, and Shorts SEO
""")

(STAGE / ".gitignore").write_text(".env\n*.env\nnode_modules/\nwork/\ninputs/\naudio/\ndeliverables/\nrelease_bundle/\n__pycache__/\n")

# 2. STRICT CREDENTIAL / SECRET SCAN across EVERY file in STAGE
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"ntn_[A-Za-z0-9]{20,}"),
    re.compile(r"secret_[A-Za-z0-9]{20,}"),
    re.compile(r"DEEPGRAM_API_KEY\s*=\s*['\"]?[0-9a-f]{16,}", re.I),
    re.compile(r"GITHUB_TOKEN\s*=\s*['\"]?[A-Za-z0-9_]{16,}", re.I),
    re.compile(r"NOTION_TOKEN\s*=\s*['\"]?[A-Za-z0-9_]{16,}", re.I),
    re.compile(r"MISTRAL_API_KEY\s*=\s*['\"]?[A-Za-z0-9_]{16,}", re.I),
]
# Also explicitly check exact env values from /kaggle/working/opencode/.env
EXACT_SECRETS = [v for v in env.values() if len(v) >= 12]

hits = []
for fp in STAGE.rglob("*"):
    if fp.is_file() and fp.suffix.lower() not in (".png", ".jpg", ".jpeg", ".mp4", ".zip"):
        txt = fp.read_text(errors="ignore")
        for pat in SECRET_PATTERNS:
            if pat.search(txt):
                hits.append((str(fp), pat.pattern))
        for sec in EXACT_SECRETS:
            if sec in txt:
                hits.append((str(fp), "EXACT_ENV_SECRET_MATCH"))

if hits:
    raise RuntimeError(f"CREDENTIAL GATE FAILED! Refusing to publish. Matches: {hits}")
print("CREDENTIAL SCAN PASSED: 0 secret matches across all staged repository files!")

# 3. Build Release Asset Bundle + SHA256SUMS.txt
sub_zip = REL_DIR / "subtitles_all.zip"
with zipfile.ZipFile(sub_zip, "w", zipfile.ZIP_DEFLATED) as z:
    for fp in sorted((SRC / "subtitles").glob("*")):
        if fp.is_file():
            z.write(fp, fp.name)

qa_zip = REL_DIR / "qa_montages_and_reports.zip"
with zipfile.ZipFile(qa_zip, "w", zipfile.ZIP_DEFLATED) as z:
    for fp in sorted((SRC / "qa").glob("*")):
        if fp.is_file():
            z.write(fp, fp.name)
    z.write(SRC / "work/fx_out/seven_tool_verification.json", "seven_tool_verification.json")

release_assets = [
    SRC / "deliverables/nobody_is_coming_16x9_master_v2.mp4",
    SRC / "deliverables/nobody_is_coming_short1_9x16_v2.mp4",
    SRC / "deliverables/nobody_is_coming_short2_9x16_v2.mp4",
    SRC / "deliverables/nobody_is_coming_short3_9x16_v2.mp4",
    SRC / "deliverables/thumbnail.png",
    SRC / "deliverables/short1_cover.png",
    SRC / "deliverables/short2_cover.png",
    SRC / "deliverables/short3_cover.png",
    sub_zip,
    qa_zip,
    SRC / "seo.md",
    SRC / "transcript_timed.txt",
    SRC / "plan/panel_sync_review.md",
    SRC / "plan/seven_tool_ledger.md",
]

sha_lines = []
for a in release_assets:
    assert a.exists(), f"Missing release asset: {a}"
    h = hashlib.sha256()
    with open(a, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    sha_lines.append(f"{h.hexdigest()}  {a.name}")
sha_file = REL_DIR / "SHA256SUMS.txt"
sha_file.write_text("\n".join(sha_lines) + "\n")
release_assets.append(sha_file)

# 4. Create Public GitHub Repo via REST API (idempotent if already exists)
def gh_api(method, url, payload=None, content_type="application/json", raw_bytes=None):
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "wwb-publisher",
    }
    data = raw_bytes
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = content_type
    elif raw_bytes is not None:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return e.code, body

st, res = gh_api("POST", "https://api.github.com/user/repos", {
    "name": REPO,
    "description": "Why We Become — The Day You Realize Nobody Is Coming to Save You (Artistic Cinema v2 16:9 + 3 Native 9:16 Shorts)",
    "private": False,
    "has_issues": True,
    "has_wiki": False,
})
if st in (200, 201):
    print(f"CREATED PUBLIC REPO: {res['html_url']}")
elif st == 422:
    print(f"Repo already exists: https://github.com/{OWNER}/{REPO}")
else:
    raise RuntimeError(f"GitHub repo create failed ({st}): {res}")

# 5. Init git, commit cleanly, and push to main (using transient askpass / url without storing token in .git/config!)
subprocess.run(["git", "init", "-b", "main"], cwd=STAGE, check=True, stdout=subprocess.PIPE)
subprocess.run(["git", "config", "user.name", "Why We Become Pipeline"], cwd=STAGE, check=True)
subprocess.run(["git", "config", "user.email", "pipeline@whywebecome.local"], cwd=STAGE, check=True)
subprocess.run(["git", "add", "-A"], cwd=STAGE, check=True)
subprocess.run(["git", "commit", "-m", "Artistic Cinema v2 production source, plans, subtitles, QA & 7-tool FX pipeline"], cwd=STAGE, check=True, stdout=subprocess.PIPE)
sha_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=STAGE, text=True).strip()
print("COMMIT SHA:", sha_commit)

push_url = f"https://x-access-token:{GH_TOKEN}@github.com/{OWNER}/{REPO}.git"
subprocess.run(["git", "push", "-f", push_url, "main:main"], cwd=STAGE, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
print(f"PUSHED main -> https://github.com/{OWNER}/{REPO}")

# 6. Create GitHub Release & Upload ALL Release Assets
rel_body = f"""## Why We Become — The Day You Realize Nobody Is Coming to Save You (Artistic Cinema v2)

- **Reviewed Commit:** `{sha_commit}`
- **16:9 Full Episode Master (`nobody_is_coming_16x9_master_v2.mp4`):** `1920×1080`, `30 fps`, `yuv420p`, `616.13s` (`10m 16.1s`), **`-16.04 LUFS`**, `90.0 MB`
- **Short 1 (`nobody_is_coming_short1_9x16_v2.mp4`):** `1080×1920`, `30 fps`, `46.27s`, **`-16.08 LUFS`**, `7.71 MB`
- **Short 2 (`nobody_is_coming_short2_9x16_v2.mp4`):** `1080×1920`, `30 fps`, `51.77s`, **`-16.33 LUFS`**, `8.78 MB`
- **Short 3 (`nobody_is_coming_short3_9x16_v2.mp4`):** `1080×1920`, `30 fps`, `43.37s`, **`-16.04 LUFS`**, `7.29 MB`
- **Thumbnails & Covers:** `thumbnail.png` (`1280×720`) + `short1_cover.png` / `short2_cover.png` / `short3_cover.png` (`1080×1920`)
- **Seven-Tool Compliance:** `Three.js` (15 hero 3D sequences), `Rapier` (6 rigid-body sims + upright swinging door & dropping padlock), `Anime.js` (choreography tracks), `Paper.js` (3 hand-inked attention layers), `Matter.js` (3 chunky cel-shaded 2D physics stacks), `tsParticles` (`loadFull`, 10/10 non-zero sequences), `Tone.js` (4 offline 48 kHz WAV SFX stems).
- **Animated Word-Timed Subtitles:** Burned-in Montserrat ExtraBold active-word captions (Rust Orange `#C8623C`) + separate `.srt`/`.ass` archive (`subtitles_all.zip`).
"""

st, rel = gh_api("POST", f"https://api.github.com/repos/{OWNER}/{REPO}/releases", {
    "tag_name": TAG,
    "target_commitish": sha_commit,
    "name": f"The Day You Realize Nobody Is Coming to Save You — Artistic Cinema v2 ({TAG})",
    "body": rel_body,
    "draft": False,
    "prerelease": False,
})
if st not in (200, 201):
    # Check if tag already exists and fetch release
    st2, rel = gh_api("GET", f"https://api.github.com/repos/{OWNER}/{REPO}/releases/tags/{TAG}")
    if st2 != 200:
        raise RuntimeError(f"Release create failed ({st}): {rel}")

upload_base = rel["upload_url"].split("{")[0]
print(f"RELEASE READY: {rel['html_url']}")

uploaded = []
for asset in release_assets:
    fname = asset.name
    ct = "video/mp4" if fname.endswith(".mp4") else ("image/png" if fname.endswith(".png") else ("application/zip" if fname.endswith(".zip") else "text/plain"))
    u_url = f"{upload_base}?name={urllib.parse.quote(fname)}"
    raw = asset.read_bytes()
    ust, ures = gh_api("POST", u_url, content_type=ct, raw_bytes=raw)
    if ust in (200, 201):
        dl = ures["browser_download_url"]
        print(f"  [UPLOADED] {fname} ({len(raw)/1e6:.2f} MB) -> {dl}", flush=True)
        uploaded.append({"name": fname, "size_bytes": len(raw), "url": dl})
    else:
        raise RuntimeError(f"Asset upload failed for {fname} ({ust}): {ures}")

summary = {
    "repo_url": f"https://github.com/{OWNER}/{REPO}",
    "commit_sha": sha_commit,
    "release_url": rel["html_url"],
    "tag": TAG,
    "assets": uploaded,
}
(SRC / "release_bundle/release_published.json").write_text(json.dumps(summary, indent=2))
print("\n=== PUBLIC RELEASE PUBLISHED SUCCESSFULLY ===")
print(json.dumps(summary, indent=2))
