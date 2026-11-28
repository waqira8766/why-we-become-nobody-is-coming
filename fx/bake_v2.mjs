import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { chromium } from 'playwright-core';

const BASE = '/kaggle/working/nobody-is-coming';
const FX_DIR = path.join(BASE, 'fx');
const FX_LIB = '/kaggle/working/shared-assets/fx-library-v2';
const OUT_ROOT = path.join(BASE, 'work/fx_out_v2');
fs.mkdirSync(OUT_ROOT, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.wasm': 'application/wasm', '.css': 'text/css', '.png': 'image/png',
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const u = (req.url || '/').split('?')[0];
      let fp = null;
      if (u === '/' || u === '/studio_v2.html') fp = path.join(FX_DIR, 'studio_v2.html');
      else if (u.startsWith('/node_modules/')) fp = path.join(FX_DIR, u.slice(1));
      else if (u.startsWith('/fx-library-v2/')) fp = path.join(FX_LIB, u.slice('/fx-library-v2/'.length));
      if (!fp || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) { res.writeHead(404); res.end('Not found'); return; }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port }));
  });
}

function savePng(dataUrl, outPath) {
  const buf = Buffer.from(dataUrl.split(',')[1], 'base64');
  fs.writeFileSync(outPath, buf);
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function isBaked(jobId) {
  const p = path.join(OUT_ROOT, jobId, 'bake.json');
  return fs.existsSync(p) && JSON.parse(fs.readFileSync(p, 'utf8')).status === 'ok';
}

// Upgraded hero-scale 3D objects (520x520 landscape, 440x440 portrait, tighter framing, fixed upright door_unlock, heroic key angle!)
const JOBS_3D = [
  { jobId: 'fx3d_calendar_16x9', id: 'calendar', theme: 'paper', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'turn', pad: 1.22 },
  { jobId: 'fx3d_trash_can_16x9', id: 'trash-can', theme: 'paper', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 16, pad: 1.24 },
  { jobId: 'fx3d_pocket_watch_16x9', id: 'pocket-watch', theme: 'obsidian', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'pulse', pad: 1.20 },
  { jobId: 'fx3d_mirror_16x9', id: 'mirror', theme: 'obsidian', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'turn', pad: 1.22 },
  { jobId: 'fx3d_balance_scale_16x9', id: 'balance-scale', theme: 'paper', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'scale_tip', pad: 1.20 },
  { jobId: 'fx3d_streetlamp_16x9', id: 'streetlamp', theme: 'obsidian', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'turn', pad: 1.24 },
  { jobId: 'fx3d_padlock_door_16x9', ids: ['padlock', 'door'], theme: 'paper', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'door_unlock', cueFrame: 18, elev: 14, azim: -26, pad: 1.26 },
  { jobId: 'fx3d_key_16x9', id: 'key', theme: 'obsidian', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 16, elev: 42, azim: -32, pad: 1.18 },
  { jobId: 'fx3d_kettle_16x9', id: 'kettle', theme: 'obsidian', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'kettle', pad: 1.20 },
  { jobId: 'fx3d_smartphone_16x9', id: 'smartphone', theme: 'paper', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'rapier', cueFrame: 16, pad: 1.24 },
  { jobId: 'fx3d_chair_16x9', id: 'chair', theme: 'paper', W: 520, H: 520, nFrames: 75, fps: 30, mode: 'turn', pad: 1.22 },
  // Native 9:16 Short 3D bakes
  { jobId: 'fx3d_calendar_9x16', id: 'calendar', theme: 'paper', W: 440, H: 440, nFrames: 60, fps: 30, mode: 'turn', pad: 1.22 },
  { jobId: 'fx3d_door_9x16', id: 'door', theme: 'paper', W: 440, H: 440, nFrames: 60, fps: 30, mode: 'turn', elev: 12, azim: -24, pad: 1.24 },
  { jobId: 'fx3d_mirror_9x16', id: 'mirror', theme: 'obsidian', W: 440, H: 440, nFrames: 60, fps: 30, mode: 'turn', pad: 1.22 },
  { jobId: 'fx3d_padlock_door_9x16', ids: ['padlock', 'door'], theme: 'obsidian', W: 440, H: 440, nFrames: 60, fps: 30, mode: 'door_unlock', cueFrame: 15, elev: 14, azim: -26, pad: 1.26 },
];

const JOBS_PAPER = [
  { jobId: 'paper_strike_language', kind: 'strike_language', W: 790, H: 320, nFrames: 90, dark: false },
  { jobId: 'paper_spotlight_circle', kind: 'spotlight_circle', W: 560, H: 380, nFrames: 90, dark: true },
  { jobId: 'paper_cage_arrow', kind: 'cage_arrow', W: 520, H: 260, nFrames: 75, dark: false },
];

const JOBS_MATTER = [
  {
    jobId: 'matter_blame_stack_16x9', W: 780, H: 360, nFrames: 180, dark: false,
    items: [
      { id: 'box2d', x: 210, y: 10, spawnFrame: 4, bw: 140, bh: 110, drawSize: 185, tilt: -5 },
      { id: 'card2d', x: 385, y: 10, spawnFrame: 28, bw: 145, bh: 105, drawSize: 182, tilt: 6 },
      { id: 'anchor2d', x: 560, y: 10, spawnFrame: 56, bw: 132, bh: 120, drawSize: 184, tilt: -6 },
      { id: 'phone2d', x: 305, y: 5, spawnFrame: 88, bw: 108, bh: 136, drawSize: 178, tilt: 9 },
      { id: 'chain2d', x: 475, y: 5, spawnFrame: 118, bw: 138, bh: 96, drawSize: 176, tilt: -5 },
    ],
  },
  {
    jobId: 'matter_blame_stack_9x16', W: 780, H: 380, nFrames: 180, dark: false,
    items: [
      { id: 'box2d', x: 260, y: 10, spawnFrame: 4, bw: 140, bh: 108, drawSize: 180, tilt: -4 },
      { id: 'card2d', x: 495, y: 10, spawnFrame: 28, bw: 140, bh: 104, drawSize: 178, tilt: 5 },
      { id: 'anchor2d', x: 380, y: 10, spawnFrame: 58, bw: 128, bh: 116, drawSize: 176, tilt: -6 },
      { id: 'phone2d', x: 315, y: 5, spawnFrame: 92, bw: 104, bh: 128, drawSize: 172, tilt: 8 },
      { id: 'chain2d', x: 445, y: 5, spawnFrame: 122, bw: 134, bh: 92, drawSize: 172, tilt: -5 },
    ],
  },
  {
    jobId: 'matter_sympathy_rain_16x9', W: 780, H: 360, nFrames: 165, dark: false,
    items: [
      { id: 'battery2d', x: 390, y: 180, spawnFrame: 0, bw: 150, bh: 98, drawSize: 192, tilt: 0 },
      { id: 'chat-bubble2d', x: 315, y: 5, spawnFrame: 16, bw: 124, bh: 106, drawSize: 176, tilt: -9 },
      { id: 'heart-sym2d', x: 465, y: 5, spawnFrame: 38, bw: 114, bh: 106, drawSize: 170, tilt: 8 },
      { id: 'notification2d', x: 390, y: 5, spawnFrame: 64, bw: 122, bh: 102, drawSize: 174, tilt: -7 },
      { id: 'chat-bubble2d', x: 260, y: 5, spawnFrame: 90, bw: 122, bh: 102, drawSize: 170, tilt: 10 },
    ],
  },
];

async function main() {
  const { server, port } = await startServer();
  const browser = await chromium.launch({
    executablePath: '/usr/bin/google-chrome', headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage({ viewport: { width: 900, height: 640 } });
  page.on('console', (m) => { if (m.type() === 'error') console.error('[ERR]', m.text()); });
  await page.goto(`http://127.0.0.1:${port}/studio_v2.html`, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => window.STUDIO && window.STUDIO.ready);
  console.log('STUDIO V2 READY');

  // 1. Anime.js v2 tracks
  const tracks = await page.evaluate(() => window.STUDIO.bakeAnimeTracks(30));
  fs.writeFileSync(path.join(OUT_ROOT, 'anime_tracks.json'), JSON.stringify(tracks));
  console.log('[ANIME V2 OK]', Object.keys(tracks));

  // 2. 3D + Rapier v2 bakes
  for (const job of JOBS_3D) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) { console.log('[SKIP 3D V2]', job.jobId); continue; }
    fs.mkdirSync(dir, { recursive: true });
    const t0 = Date.now();
    const info = await page.evaluate((j) => window.STUDIO.bake3dInit(j), job);
    const shadows = [], hashes = [];
    for (let f = 0; f < job.nFrames; f++) {
      const fr = await page.evaluate((k) => window.STUDIO.bake3dFrame(k), f);
      hashes.push(savePng(fr.dataUrl, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
      shadows.push(fr.shadow);
    }
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify({ status: 'ok', W: job.W, H: job.H, frames: job.nFrames, fps: job.fps, contactFrame: info.contactFrame, settleFrame: info.settleFrame, shadows, sha256_first: hashes[0] }, null, 2));
    console.log(`[3D V2 OK] ${job.jobId} (${job.nFrames}f, ${((Date.now()-t0)/1000).toFixed(1)}s)`);
  }

  // 3. Paper.js v2
  for (const job of JOBS_PAPER) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) continue;
    fs.mkdirSync(dir, { recursive: true });
    const urls = await page.evaluate((j) => window.STUDIO.bakePaperJob(j), job);
    urls.forEach((u, f) => savePng(u, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify({ status: 'ok', W: job.W, H: job.H, frames: urls.length, fps: 30 }, null, 2));
    console.log(`[PAPER V2 OK] ${job.jobId}`);
  }

  // 4. Chunky Matter.js v2
  for (const job of JOBS_MATTER) {
    const dir = path.join(OUT_ROOT, job.jobId);
    if (isBaked(job.jobId)) continue;
    fs.mkdirSync(dir, { recursive: true });
    const res = await page.evaluate((j) => window.STUDIO.bakeMatterJob(j), job);
    res.frames.forEach((u, f) => savePng(u, path.join(dir, `f${String(f).padStart(4, '0')}.png`)));
    fs.writeFileSync(path.join(dir, 'bake.json'), JSON.stringify({ status: 'ok', W: job.W, H: job.H, frames: res.frames.length, fps: 30, contacts: res.contacts }, null, 2));
    console.log(`[MATTER V2 OK] ${job.jobId} (contacts=${res.contacts.length})`);
  }

  await browser.close();
  server.close();
  console.log('=== ALL V2 FX BAKES COMPLETE ===');
}

main().catch((e) => { console.error(e); process.exit(1); });
