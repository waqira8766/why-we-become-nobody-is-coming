"""Packages the runner payload (render_inputs_v3.zip): artwork inputs, extracted panels/kit,
processed narration, all FX bakes + Tone.js stems, fonts/brand/open-source assets, and the
current thumbnail/covers. Scripts/plans/subtitles travel via git instead (single source of truth)."""
import zipfile
from pathlib import Path

BASE = Path("/kaggle/working/nobody-is-coming")
OUT = BASE / "release_bundle/render_inputs_v3.zip"
OUT.parent.mkdir(parents=True, exist_ok=True)

INCLUDE_DIRS = [
    "inputs",
    "work/layers",
    "work/kit",
    "work/fx_out_v2",
    "assets/fonts",
    "assets/brand",
    "assets/opensrc/audio",
    "assets/opensrc/textures/paper001",
    "assets/opensrc/v1_textures",
]
INCLUDE_FILES = [
    "work/upscale_report.json",
    "audio/voiceover_processed.wav",
    "plan/landscape_plan_v2.json",
    "plan/shorts_plans_v2.json",
    "deliverables/thumbnail.png",
    "deliverables/short1_cover.png",
    "deliverables/short2_cover.png",
    "deliverables/short3_cover.png",
]

count = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
    for d in INCLUDE_DIRS:
        p = BASE / d
        if not p.exists():
            print(f"WARN missing dir {d}")
            continue
        for f in sorted(p.rglob("*")):
            if f.is_file():
                z.write(f, str(f.relative_to(BASE)))
                count += 1
    for f in INCLUDE_FILES:
        p = BASE / f
        if p.exists():
            z.write(p, f)
            count += 1
        else:
            print(f"WARN missing file {f}")

mb = OUT.stat().st_size / 1e6
print(f"PACKAGED {count} files -> {OUT} ({mb:.1f} MB)")
