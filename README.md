# Why We Become — The Day You Realize Nobody Is Coming to Save You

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

## v3 — Artistic Cinema (GitHub Actions rendered)
`render-v3.yml` renders the 16:9 master + 3 native Shorts on GitHub Actions runners from
`build-assets/render_inputs_v3.zip` (Flow artwork, extracted panels, processed narration, baked
Seven-tool FX, fonts, CC0 assets). Music: "Ambient Piano Loop" by Peng Punker (youkon), CC0 (freesound #425985).
Paper texture: ambientCG Paper001 (CC0). Fixes over v2: ink-only panel compositing (no rectangles),
3D-hero scenes, gated quote bar & VS bubble, larger labels, continuous breathing motion,
4 rotating artistic transitions, animated word-timed subtitles.
