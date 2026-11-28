import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

BASE = Path("/kaggle/working/nobody-is-coming")
OUT_GFLOW = Path("/kaggle/working/gflow-out/nobody-is-coming")
INPUTS_DIR = BASE / "inputs"
OUT_GFLOW.mkdir(parents=True, exist_ok=True)
INPUTS_DIR.mkdir(parents=True, exist_ok=True)

REF_IMG = "/kaggle/working/.opencode/skills/faceless-video-why-we-become-production-playbook/stickman.jpeg"
PROJECT_ID = "ae6f7cc9-1846-41e3-b0d2-cfc7a47b2c81"
MANIFEST_PATH = BASE / "plan/gflow_manifest.json"

# Import prompts directly from build_plan_and_bundles.py
sys.path.insert(0, str(BASE / "scripts"))
import build_plan_and_bundles as bpb

# Build prioritized queue (core 29 production images first, then 5 alt concepts)
jobs = []
# 1. 13 Landscape 3x3 sheets
for sid, label, pr in bpb.landscape_sheets:
    jobs.append({"id": sid, "aspect": "16:9", "group": "landscape_sheets", "prompt": pr})
# 2. 2 Missing Animation Kit square sheets
for kid, label, pr, _ in bpb.kit_sheets:
    jobs.append({"id": kid, "aspect": "1:1", "group": "animation_kit", "prompt": pr})
# 3. 10 Vertical 2x2 Short sheets
for sid, label, pr in bpb.short_sheets:
    jobs.append({"id": sid, "aspect": "9:16", "group": "short_sheets", "prompt": pr})
# 4. Recommended covers & thumbnails first
jobs.append({"id": "THUMB-A", "aspect": "16:9", "group": "thumbnails", "prompt": bpb.thumbnails[0][3]})
for cid, sh, angle, hook, pr in bpb.short_covers:
    if "RECOMMENDED" in cid:
        clean_id = cid.split()[0]
        jobs.append({"id": clean_id, "aspect": "9:16", "group": "short_covers", "prompt": pr})
# 5. Alternative thumbnail & cover concepts
jobs.append({"id": "THUMB-B", "aspect": "16:9", "group": "thumbnails", "prompt": bpb.thumbnails[1][3]})
jobs.append({"id": "THUMB-C", "aspect": "16:9", "group": "thumbnails", "prompt": bpb.thumbnails[2][3]})
for cid, sh, angle, hook, pr in bpb.short_covers:
    if "RECOMMENDED" not in cid:
        clean_id = cid.split()[0]
        jobs.append({"id": clean_id, "aspect": "9:16", "group": "short_covers", "prompt": pr})

env = os.environ.copy()
env["PATH"] = f"/root/.local/bin:{env.get('PATH', '')}"
env["GFLOW_CLI_HOME"] = "/kaggle/working/.gflow"
env["GFLOW_CLI_OUTPUT_DIR"] = "/kaggle/working/gflow-out"
env["DISPLAY"] = ":99"

manifest = {}
if MANIFEST_PATH.exists():
    try:
        manifest = json.loads(MANIFEST_PATH.read_text())
    except Exception:
        manifest = {}

def save_manifest():
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2))

def run_one(job):
    jid = job["id"]
    out_file = OUT_GFLOW / f"{jid}.png"
    dst_file = INPUTS_DIR / f"{jid}.png"

    if out_file.exists() and out_file.stat().st_size > 20000:
        if not dst_file.exists():
            shutil.copy2(out_file, dst_file)
        if jid not in manifest or manifest[jid].get("status") != "ok":
            manifest[jid] = {
                "status": "ok",
                "group": job["group"],
                "aspect": job["aspect"],
                "gflow_path": str(out_file),
                "input_path": str(dst_file),
                "size_bytes": out_file.stat().st_size,
            }
            save_manifest()
        print(f"[SKIP] {jid} already exists ({out_file.stat().st_size} bytes)", flush=True)
        return True

    for attempt in range(1, 4):
        print(f"[GEN {attempt}/3] {jid} ({job['aspect']})...", flush=True)
        cmd = [
            "/root/.local/bin/gflow", "image", "i2i",
            job["prompt"],
            "--ref", REF_IMG,
            "--aspect", job["aspect"],
            "--model", "nano2",
            "--project", PROJECT_ID,
            "--out-file", str(out_file),
            "--json",
        ]
        t0 = time.time()
        res = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=240)
        elapsed = time.time() - t0
        if res.returncode == 0 and out_file.exists() and out_file.stat().st_size > 20000:
            shutil.copy2(out_file, dst_file)
            parsed = {}
            try:
                jstart = res.stdout.find("{")
                if jstart >= 0:
                    parsed = json.loads(res.stdout[jstart:])
            except Exception:
                pass
            img_meta = (parsed.get("images") or [{}])[0]
            manifest[jid] = {
                "status": "ok",
                "group": job["group"],
                "aspect": job["aspect"],
                "gflow_path": str(out_file),
                "input_path": str(dst_file),
                "size_bytes": out_file.stat().st_size,
                "media_name": img_meta.get("media_name"),
                "dimensions": img_meta.get("dimensions"),
                "elapsed_s": round(elapsed, 1),
            }
            save_manifest()
            print(f"[OK] {jid} in {elapsed:.1f}s ({out_file.stat().st_size} bytes, {img_meta.get('dimensions')})", flush=True)
            return True
        else:
            err_snip = (res.stdout[-400:] + "\n" + res.stderr[-400:]).strip()
            print(f"[WARN] {jid} attempt {attempt} failed (rc={res.returncode}, {elapsed:.1f}s): {err_snip[:300]}", flush=True)
            time.sleep(6 * attempt)

    manifest[jid] = {"status": "failed", "group": job["group"], "aspect": job["aspect"]}
    save_manifest()
    return False

def main():
    ok = 0
    failed = []
    for idx, job in enumerate(jobs, 1):
        print(f"=== Job {idx}/{len(jobs)}: {job['id']} ===", flush=True)
        if run_one(job):
            ok += 1
        else:
            failed.append(job["id"])
        time.sleep(2.0)
    print(f"\nDONE: {ok}/{len(jobs)} succeeded, failed={failed}", flush=True)

if __name__ == "__main__":
    main()
