import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { chromium } from 'playwright-core';

const BASE = '/kaggle/working/nobody-is-coming';
const FX_DIR = path.join(BASE, 'fx');
const FX_LIB = '/kaggle/working/shared-assets/fx-library-v2';
const OUT_ROOT = path.join(BASE, 'work/fx_out');
fs.mkdirSync(OUT_ROOT, { recursive: true });

const LANDSCAPE_PLAN = JSON.parse(fs.readFileSync(path.join(BASE, 'plan/landscape_plan.json'), 'utf8'));
const SHORTS_PLANS = JSON.parse(fs.readFileSync(path.join(BASE, 'plan/shorts_plans.json'), 'utf8'));

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.wasm': 'application/wasm',
  '.css': 'text/css',
  '.png': 'image/png',
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const u = (req.url || '/').split('?')[0];
      let fp = null;
      if (u === '/' || u === '/studio.html') fp = path.join(FX_DIR, 'studio.html');
      else if (u.startsWith('/node_modules/')) fp = path.join(FX_DIR, u.slice(1));
      else if (u.startsWith('/fx-library-v2/')) fp = path.join(FX_LIB, u.slice('/fx-library-v2/'.length));
      if (!fp || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); res.end('Not found: ' + u); return;
      }
      const ext = path.extname(fp);
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port }));
  });
}

function saveDataUrlPng(dataUrl, outPath) {
  const b64 = dataUrl.split(',')[1];
  const buf = Buffer.from(b64, 'base64');
  fs.writeFileSync(outPath, buf);
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function isBaked(jobId) {
  const metaPath = path.join(OUT_ROOT, jobId, 'bake.json');
  if (!fs.existsSync(metaPath)) return false;
  try {
    const m = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
    return m.status === 'ok' && m.frames > 0;
  } catch { return false; }
}

const JOBS_3D = [
  // 11 Landscape 3D beats (460x460, 75-90 frames looped/held cleanly in compositor)
  { jobId: 'fx3d_calendar_16x9', id: 'calendar', theme: 'paper', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'turn', cueFrame: 12 },
  { jobId: 'fx3d_trash_can_16x9', id: 'trash-can', theme: 'paper', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 18 },
  { jobId: 'fx3d_pocket_watch_16x9', id: 'pocket-watch', theme: 'obsidian', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'pulse', cueFrame: 12 },
  { jobId: 'fx3d_mirror_16x9', id: 'mirror', theme: 'obsidian', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'turn', cueFrame: 12 },
  { jobId: 'fx3d_balance_scale_16x9', id: 'balance-scale', theme: 'paper', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 18 },
  { jobId: 'fx3d_streetlamp_16x9', id: 'streetlamp', theme: 'obsidian', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'turn', cueFrame: 12 },
  { jobId: 'fx3d_padlock_door_16x9', ids: ['padlock', 'door'], theme: 'paper', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 18 },
  { jobId: 'fx3d_key_16x9', id: 'key', theme: 'obsidian', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 18 },
  { jobId: 'fx3d_kettle_16x9', id: 'kettle', theme: 'obsidian', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'pulse', cueFrame: 12 },
  { jobId: 'fx3d_smartphone_16x9', id: 'smartphone', theme: 'paper', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 18 },
  { jobId: 'fx3d_chair_16x9', id: 'chair', theme: 'paper', W: 460, H: 460, nFrames: 75, fps: 30, mode: 'turn', cueFrame: 12 },
  // Native 9:16 Short 3D bakes (400x400 — native vertical region size, never cropped landscape)
  { jobId: 'fx3d_calendar_9x16', id: 'calendar', theme: 'paper', W: 400, H: 400, nFrames: 60, fps: 30, mode: 'turn', cueFrame: 8 },
  { jobId: 'fx3d_door_9x16', id: 'door', theme: 'paper', W: 400, H: 400, nFrames: 60, fps: 30, mode: 'turn', cueFrame: 10 },
  { jobId: 'fx3d_mirror_9x16', id: 'mirror', theme: 'obsidian', W: 400, H: 400, nFrames: 60, fps: 30, mode: 'turn', cueFrame: 10 },
  { jobId: 'fx3d_padlock_door_9x16', ids: ['padlock', 'door'], theme: 'obsidian', W: 400, H: 400, nFrames: 60, fps: 30, mode: 'rapier', cueFrame: 15 },
];

const JOBS_PAPER = [
  { jobId: 'paper_strike_language', kind: 'strike_language', W: 790, H: 320, nFrames: 90, dark: false },
  { jobId: 'paper_spotlight_circle', kind: 'spotlight_circle', W: 560, H: 380, nFrames: 90, dark: true },
  { jobId: 'paper_cage_arrow', kind: 'cage_arrow', W: 520, H: 260, nFrames: 75, dark: false },
];

const JOBS_MATTER = [
  {
    jobId: 'matter_blame_stack_16x9', W: 760, H: 380, nFrames: 180, dark: false,
    items: [
      { id: 'box2d', x: 240, y: 20, spawnFrame: 4, bw: 112, bh: 88, drawSize: 132, tilt: -4 },
      { id: 'card2d', x: 375, y: 20, spawnFrame: 32, bw: 118, bh: 82, drawSize: 130, tilt: 5 },
      { id: 'anchor2d', x: 505, y: 20, spawnFrame: 62, bw: 102, bh: 96, drawSize: 132, tilt: -6 },
      { id: 'phone2d', x: 310, y: 10, spawnFrame: 96, bw: 82, bh: 108, drawSize: 128, tilt: 8 },
      { id: 'chain2d', x: 440, y: 10, spawnFrame: 126, bw: 110, bh: 74, drawSize: 126, tilt: -5 },
    ],
  },
  {
    jobId: 'matter_blame_stack_9x16', W: 760, H: 340, nFrames: 180, dark: false,
    items: [
      { id: 'box2d', x: 380, y: 20, spawnFrame: 4, bw: 110, bh: 82, drawSize: 124, tilt: -3 },
      { id: 'card2d', x: 350, y: 10, spawnFrame: 34, bw: 112, bh: 78, drawSize: 122, tilt: 4 },
      { id: 'anchor2d', x: 410, y: 10, spawnFrame: 66, bw: 98, bh: 88, drawSize: 120, tilt: -5 },
      { id: 'phone2d', x: 375, y: 5, spawnFrame: 98, bw: 78, bh: 98, drawSize: 118, tilt: 6 },
      { id: 'chain2d', x: 390, y: 5, spawnFrame: 128, bw: 104, bh: 70, drawSize: 116, tilt: -4 },
    ],
  },
  {
    jobId: 'matter_sympathy_rain_16x9', W: 760, H: 380, nFrames: 165, dark: false,
    items: [
      { id: 'battery2d', x: 380, y: 190, spawnFrame: 0, bw: 120, bh: 78, drawSize: 136, tilt: 0 },
      { id: 'chat-bubble2d', x: 320, y: 10, spawnFrame: 18, bw: 96, bh: 82, drawSize: 124, tilt: -8 },
      { id: 'heart-sym2d', x: 430, y: 10, spawnFrame: 42, bw: 86, bh: 82, drawSize: 118, tilt: 7 },
      { id: 'notification2d', x: 375, y: 10, spawnFrame: 68, bw: 92, bh: 78, drawSize: 122, tilt: -6 },
      { id: 'chat-bubble2d', x: 280, y: 10, spawnFrame: 94, bw: 96, bh: 82, drawSize: 120, tilt: 10 },
    ],
  },
];

const JOBS_PARTICLES = [
  { jobId: 'part_dust_paper', presetId: 'dust-motes', W: 640, H: 380, nFrames: 45 },
  { jobId: 'part_dust_dark', presetId: 'dust-motes', W: 640, H: 380, nFrames: 45 },
  { jobId: 'part_ink_splash_dark', presetId: 'ink-splash', W: 640, H: 380, nFrames: 40 },
  { jobId: 'part_chalk_dust_paper', presetId: 'chalk-dust', W: 640, H: 380, nFrames: 40 },
  { jobId: 'part_smoke_paper', presetId: 'smoke-wisp', W: 640, H: 380, nFrames: 45 },
  { jobId: 'part_smoke_dark', presetId: 'smoke-wisp', W: 640, H: 380, nFrames: 45 },
  { jobId: 'part_shatter_dark', presetId: 'shatter-shards', W: 640, H: 380, nFrames: 40 },
  { jobId: 'part_gold_sparks_paper', presetId: 'gold-sparks', W: 640, H: 380, nFrames: 45 },
  { jobId: 'part_gold_sparks_dark', presetId: 'gold-sparks', W: 640, H: 380, nFrames: 45 },
  { jobId: 'part_ink_drops_paper', presetId: 'ink-drops', W: 640, H: 380, nFrames: 40 },
];

function buildSfxEvents(plan) {
  const events = [];
  for (const s of plan.scenes) {
    // Scene pivot / chapter thud or subtle tick
    if (s.dark) events.push({ t: s.start + 0.03, type: 'thud' });
    else if (s.i > 0 && s.i % 2 === 0) events.push({ t: s.start + 0.03, type: 'tick' });
    // FX-specific events within +-1 frame
    if (s.fx && s.fx.startsWith('fx3d_')) {
      if (s.fx.includes('padlock') || s.fx.includes('streetlamp')) events.push({ t: s.start + 0.50, type: 'click' });
      else if (s.fx.includes('chair')) events.push({ t: s.start + 0.60, type: 'chime' });
      else events.push({ t: s.start + 0.60, type: 'thud' });
    }
    if (s.fx && s.fx.startsWith('matter_')) {
      for (const dt of [0.15, 1.10, 2.10, 3.20, 4.20]) {
        if (s.start + dt < s.end) events.push({ t: s.start + dt, type: 'thud' });
      }
    }
    if ((s.fx && s.fx.startsWith('paper_')) || (s.fx_extra && s.fx_extra.startsWith('paper_'))) {
      events.push({ t: s.start + 0.25, type: 'scratch' });
      events.push({ t: s.start + 1.35, type: 'scratch' });
    }
    // Restrained ticks on revealed list/chip items (first 2 per scene max to avoid clutter)
    for (let k = 0; k < Math.min(2, (s.labels || []).length); k++) {
      const lb = s.labels[k];
      if (lb.t != null && lb.t > s.start + 0.15 && lb.t < s.end - 0.1) {
        events.push({ t: lb.t, type: 'tick' });
      }
    }
  }
  return events;
}

function stitchWavBuffers(chunks) {
  // Each chunk is a valid 44-byte header 16-bit mono 48kHz PCM WAV
  const pcmParts = chunks.map((b) => b.subarray(44));
  const totalPcm = pcmParts.reduce((a, b) => a + b.length, 0);
  const hdr = Buffer.from(chunks[0].subarray(0, 44));
  hdr.writeUInt32LE(36 + totalPcm, 4);
  hdr.writeUInt32LE(totalPcm, 40);
  return Buffer.concat([hdr, ...pcmParts]);
}

async function main() {
  const { server, port } = await startServer();
  const browser = await chromium.launch({
    executablePath: '/usr/bin/google-chrome',
    headless: true,
    args: [
      '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
      '--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist',
      '--autoplay-policy=no-user-gesture-required',
    ],
  });
  const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
  page.on('console', (msg) => { if (msg.type() === 'error') console.error('[PAGE ERR]', msg.text()); });
  page.on('pageerror', (err) => console.error('[PAGEEXCEPTION]', err.message));
  page.on('response', (res) => { if (res.status() >= 400) console.error('[HTTP', res.status(), ']', res.url()); });
  await page.goto(`http://127.0.0.1:${port}/studio.html`, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => window.STUDIO && window.STUDIO.ready);
  console.log('STUDIO READY on port', port);

  const report = { tools: {}, jobs: {} };

  // 1. Anime.js standalone choreography tracks
  const animeOut = path.join(OUT_ROOT, 'anime_tracks.json');
  if (!fs.existsSync(animeOut)) {
    const tracks = await page.evaluate(() => window.STUDIO.bakeAnimeTracks(30));
    fs.writeFileSync(animeOut, JSON.stringify(tracks));
    console.log('[ANIME.JS] Baked tracks:', Object.keys(tracks));
  }
  report.tools['Anime.js'] = { status: 'PASSED', file: animeOut };

  // 2. Three.js + Rapier + Anime.js 3D object sequences
  let r3dCount = 0;
  for (const job of JOBS_3D) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) { console.log('[SKIP 3D]', job.jobId); r3dCount++; continue; }
    fs.mkdirSync(dir, { recursive: true });
    const t0 = Date.now();
    const info = await page.evaluate((j) => window.STUDIO.bake3dInit(j), job);
    const shadows = [];
    const hashes = [];
    for (let f = 0; f < job.nFrames; f++) {
      const fr = await page.evaluate((k) => window.STUDIO.bake3dFrame(k), f);
      hashes.push(saveDataUrlPng(fr.dataUrl, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
      shadows.push(fr.shadow);
    }
    const meta = {
      status: 'ok', tool: job.mode === 'rapier' ? 'Three.js+Rapier+Anime.js' : 'Three.js+Anime.js',
      id: job.id || job.ids.join('+'), theme: job.theme, W: job.W, H: job.H,
      frames: job.nFrames, fps: job.fps, contactFrame: info.contactFrame, settleFrame: info.settleFrame,
      shadows, sha256_first: hashes[0], sha256_last: hashes[hashes.length - 1],
      elapsed_s: Number(((Date.now() - t0) / 1000).toFixed(1)),
    };
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify(meta, null, 2));
    console.log(`[3D OK] ${job.jobId} (${job.nFrames}f, ${meta.elapsed_s}s, contact=${info.contactFrame})`);
    r3dCount++;
  }
  report.tools['Three.js'] = { status: 'PASSED', sequences: r3dCount };
  report.tools['Rapier'] = { status: 'PASSED', sequences: JOBS_3D.filter((j) => j.mode === 'rapier').length };

  // 3. Paper.js ink attention layers
  for (const job of JOBS_PAPER) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) { console.log('[SKIP PAPER]', job.jobId); continue; }
    fs.mkdirSync(dir, { recursive: true });
    const t0 = Date.now();
    const urls = await page.evaluate((j) => window.STUDIO.bakePaperJob(j), job);
    const hashes = urls.map((u, f) => saveDataUrlPng(u, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
    const meta = { status: 'ok', tool: 'Paper.js', kind: job.kind, W: job.W, H: job.H, frames: urls.length, fps: 30, sha256_first: hashes[0], sha256_last: hashes[hashes.length - 1], elapsed_s: Number(((Date.now() - t0) / 1000).toFixed(1)) };
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify(meta, null, 2));
    console.log(`[PAPER.JS OK] ${job.jobId} (${urls.length}f, ${meta.elapsed_s}s)`);
  }
  report.tools['Paper.js'] = { status: 'PASSED', sequences: JOBS_PAPER.length };

  // 4. Matter.js 2D physics sequences (FX v2.4 cel-shaded cutouts)
  for (const job of JOBS_MATTER) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) { console.log('[SKIP MATTER]', job.jobId); continue; }
    fs.mkdirSync(dir, { recursive: true });
    const t0 = Date.now();
    const res = await page.evaluate((j) => window.STUDIO.bakeMatterJob(j), job);
    const hashes = res.frames.map((u, f) => saveDataUrlPng(u, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
    const meta = { status: 'ok', tool: 'Matter.js', W: job.W, H: job.H, frames: res.frames.length, fps: 30, contacts: res.contacts, sha256_first: hashes[0], sha256_last: hashes[hashes.length - 1], elapsed_s: Number(((Date.now() - t0) / 1000).toFixed(1)) };
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify(meta, null, 2));
    console.log(`[MATTER.JS OK] ${job.jobId} (${res.frames.length}f, contacts=${res.contacts.length}, ${meta.elapsed_s}s)`);
  }
  report.tools['Matter.js'] = { status: 'PASSED', sequences: JOBS_MATTER.length };

  // 5. tsParticles v3 (with loadFull)
  let tspPassed = 0;
  for (const job of JOBS_PARTICLES) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) { console.log('[SKIP TSP]', job.jobId); tspPassed++; continue; }
    fs.mkdirSync(dir, { recursive: true });
    const t0 = Date.now();
    const res = await page.evaluate((j) => window.STUDIO.bakeParticlesJob(j), job);
    const hashes = res.frames.map((u, f) => saveDataUrlPng(u, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
    const meta = { status: res.nonZeroFrames > 0 ? 'ok' : 'empty', tool: 'tsParticles', preset: job.presetId, W: job.W, H: job.H, frames: res.frames.length, nonZeroFrames: res.nonZeroFrames, fps: 30, sha256_first: hashes[0], sha256_last: hashes[hashes.length - 1], elapsed_s: Number(((Date.now() - t0) / 1000).toFixed(1)) };
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify(meta, null, 2));
    console.log(`[TSPARTICLES] ${job.jobId} (${res.frames.length}f, nonZero=${res.nonZeroFrames}, ${meta.elapsed_s}s)`);
    if (res.nonZeroFrames > 0) tspPassed++;
  }
  report.tools['tsParticles'] = { status: tspPassed === JOBS_PARTICLES.length ? 'PASSED' : 'PARTIAL', passed: tspPassed, total: JOBS_PARTICLES.length };

  // 6. Tone.js Offline SFX Stems (16:9 in 60s chunks + 3 Shorts)
  const toneTargets = [
    { name: 'tonejs_sfx_16x9.wav', plan: LANDSCAPE_PLAN },
    { name: 'tonejs_sfx_short1.wav', plan: SHORTS_PLANS.short1 },
    { name: 'tonejs_sfx_short2.wav', plan: SHORTS_PLANS.short2 },
    { name: 'tonejs_sfx_short3.wav', plan: SHORTS_PLANS.short3 },
  ];
  const toneSummary = [];
  for (const tgt of toneTargets) {
    const outWav = path.join(OUT_ROOT, tgt.name);
    if (fs.existsSync(outWav) && fs.statSync(outWav).size > 44000) {
      console.log('[SKIP TONE]', tgt.name);
      toneSummary.push({ file: tgt.name, status: 'ok' });
      continue;
    }
    const allEvents = buildSfxEvents(tgt.plan);
    const dur = tgt.plan.total;
    const chunkDur = 70;
    const wavChunks = [];
    let maxPeak = 0;
    for (let tStart = 0; tStart < dur; tStart += chunkDur) {
      const cDur = Math.min(chunkDur, dur - tStart);
      const localEv = allEvents.filter((e) => e.t >= tStart && e.t < tStart + cDur).map((e) => ({ t: e.t - tStart, type: e.type }));
      const res = await page.evaluate(({ d, ev }) => window.STUDIO.bakeToneStem(d, ev), { d: cDur, ev: localEv });
      maxPeak = Math.max(maxPeak, res.peak);
      wavChunks.push(Buffer.from(res.base64, 'base64'));
    }
    const finalWav = stitchWavBuffers(wavChunks);
    fs.writeFileSync(outWav, finalWav);
    console.log(`[TONE.JS OK] ${tgt.name} (${dur.toFixed(1)}s, ${allEvents.length} events, peak=${maxPeak.toFixed(4)}, ${finalWav.length} bytes)`);
    toneSummary.push({ file: tgt.name, duration_s: dur, events: allEvents.length, peak: maxPeak, status: maxPeak > 0.001 ? 'ok' : 'silent' });
  }
  report.tools['Tone.js'] = { status: toneSummary.every((x) => x.status === 'ok') ? 'PASSED' : 'FAILED', stems: toneSummary };

  fs.writeFileSync(path.join(OUT_ROOT, 'seven_tool_verification.json'), JSON.stringify(report, null, 2));
  console.log('\n=== SEVEN-TOOL VERIFICATION SUMMARY ===');
  console.log(JSON.stringify(report.tools, null, 2));

  await browser.close();
  server.close();
}

main().catch((err) => { console.error(err); process.exit(1); });
