import json
from pathlib import Path

BASE = Path("/kaggle/working/nobody-is-coming")
PLAN_DIR = BASE / "plan"
PLAN_DIR.mkdir(parents=True, exist_ok=True)

# Load verified catalogs for strict ID validation
v1_mf = json.loads(Path("/kaggle/working/shared-assets/reusable-v1/wwb-asset-library-v1/manifest.json").read_text())
v1_ids = {x["id"] for x in v1_mf}
fx_idx = json.loads(Path("/kaggle/working/shared-assets/fx-library-v2/index.json").read_text())
fx3d_ids = {x["id"] for x in fx_idx["objects3d"]}
fx2d_ids = {x["id"] for x in fx_idx["objects2d"]}
fxp_ids = {x["id"] for x in fx_idx["particles"]}

NEGATIVE_PROMPT = (
    "AI slop, generic AI-generated aesthetic, overly futuristic sci-fi style, neon purple and blue gradients, "
    "excessive glow, rainbow lighting, oversaturated colors, cyberpunk visuals, dark tech backgrounds, "
    "floating particles everywhere, random abstract shapes, generic holograms, fake interfaces, fake app screens, "
    "distorted or invented Google logos, incorrect branding, unofficial-looking assets, distorted product imagery, "
    "illegible text, misspelled words, garbled letters, random numbers, cluttered layouts, excessive text, tiny text, "
    "poor contrast, inconsistent typography, cheap-looking 3D, plastic textures, warped objects, low-detail models, "
    "flickering, morphing logos, jittery animation, unnatural movement, abrupt cuts, excessive camera shake, "
    "excessive zooms, overused transitions, motion blur that hides details, repetitive scenes, muddy lighting, "
    "low resolution, compression artifacts, visual noise, letterboxing, black bars, top or bottom banners, "
    "decorative borders, progress bars, subtitles or burned-in captions, watermarks, distorted voice, robotic narration, "
    "incorrect pronunciation of “Antigravity,” distracting music, overpowering sound effects, unsupported claims, "
    "misleading plan comparisons, promises of guaranteed model access, fake endorsements. Top bars, bottom bars, "
    "black bars, letterboxing, pillarboxing, top banners, bottom banners, headers, footers, borders, frames, "
    "overlays along the edges, progress bars, caption strips, subtitle bars, embedded captions, watermarks, "
    "logos fixed to the top or bottom."
)

# 1. REUSE AUDIT (Every ID verified against actual manifests)
reused_v1_poses = [
    "wwb-v1-character-poses-004-overwhelmed-crouch",
    "wwb-v1-character-poses-005-reach-up",
    "wwb-v1-character-poses-006-seated-lean-back",
    "wwb-v1-character-poses-007-exhausted-bend",
    "wwb-v1-character-poses-010-shrug",
    "wwb-v1-character-poses-011-confused",
    "wwb-v1-character-poses-012-walk-right",
    "wwb-v1-character-poses-013-run-right",
    "wwb-v1-character-poses-015-seated-knees-up",
    "wwb-v1-character-poses-016-meditate",
    "wwb-v1-character-poses-018-sad-slump",
    "wwb-v1-character-poses-019-hands-on-hips",
    "wwb-v1-character-poses-020-arms-crossed",
    "wwb-v1-character-poses-021-facepalm",
    "wwb-v1-character-poses-024-cold-self-hug",
    "wwb-v1-character-poses-025-throw-object",
    "wwb-v1-character-poses-028-dejected-stand",
    "wwb-v1-character-poses-032-look-up",
    "wwb-v1-character-poses-033-sit-on-edge",
    "wwb-v1-character-poses-034-arms-out",
]

reused_v1_props_arch = [
    "wwb-v1-architecture-pathways-003-doorway-square",
    "wwb-v1-architecture-pathways-013-doorway-door-open",
    "wwb-v1-architecture-pathways-014-doorway-wide-open",
    "wwb-v1-architecture-pathways-015-doorway-door-closed",
    "wwb-v1-architecture-pathways-036-bridge-arched",
    "wwb-v1-architecture-pathways-039-door-swing",
    "wwb-v1-architecture-pathways-041-stairs-wide-rust",
    "wwb-v1-environment-boundaries-001-door-closed",
    "wwb-v1-environment-boundaries-002-door-ajar",
    "wwb-v1-environment-boundaries-011-chair-wood",
    "wwb-v1-environment-boundaries-012-chair-office",
    "wwb-v1-environment-boundaries-014-bench-long",
    "wwb-v1-environment-boundaries-016-phone-a",
    "wwb-v1-environment-boundaries-027-notebook-closed",
    "wwb-v1-environment-boundaries-039-barricade",
    "wwb-v1-emotions-connections-001-speech-empty",
    "wwb-v1-emotions-connections-002-thought-empty",
    "wwb-v1-emotions-connections-003-speech-shout",
    "wwb-v1-emotions-connections-024-hands-disconnect",
    "wwb-v1-emotions-connections-027-chain-break-rust",
    "wwb-v1-emotions-connections-030-rope-break",
    "wwb-v1-emotions-connections-034-ripple-center",
    "wwb-v1-emotions-connections-054-hub-network",
]

reused_v1_fx = [
    "wwb-v1-textures-motion-fx-001-brush-black-01",
    "wwb-v1-textures-motion-fx-002-brush-rust-01",
    "wwb-v1-textures-motion-fx-005-brush-rust-diagonal",
    "wwb-v1-textures-motion-fx-008-ink-bloom-01",
    "wwb-v1-textures-motion-fx-010-ink-bloom-03",
    "wwb-v1-textures-motion-fx-013-splatter-field-mixed",
    "wwb-v1-textures-motion-fx-014-torn-edge-black-01",
    "wwb-v1-textures-motion-fx-016-torn-edge-rust",
    "wwb-v1-textures-motion-fx-018-dust-cloud-01",
    "wwb-v1-textures-motion-fx-022-speed-lines-black",
    "wwb-v1-textures-motion-fx-023-impact-burst-large",
    "wwb-v1-textures-motion-fx-025-speed-impact-rust",
    "wwb-v1-textures-motion-fx-028-smoke-cloud-large",
    "wwb-v1-textures-motion-fx-029-swoosh-rust-crescent",
]

reused_fx3d = [
    "calendar",
    "trash-can",
    "pocket-watch",
    "mirror",
    "balance-scale",
    "streetlamp",
    "padlock",
    "door",
    "key",
    "kettle",
    "smartphone",
    "chair",
]

reused_fx2d = [
    "box2d",
    "card2d",
    "anchor2d",
    "chain2d",
    "lock2d",
    "unlock2d",
    "chat-bubble2d",
    "notification2d",
    "heart-sym2d",
    "battery2d",
    "phone2d",
    "calendar2d",
    "key2d",
    "door2d",
    "bridge2d",
]

reused_particles = [
    "dust-motes",
    "ink-splash",
    "chalk-dust",
    "smoke-wisp",
    "shatter-shards",
    "gold-sparks",
    "ink-drops",
]

# Verify EVERY ID exists
for x in reused_v1_poses + reused_v1_props_arch + reused_v1_fx:
    assert x in v1_ids, f"Missing V1 ID: {x}"
for x in reused_fx3d:
    assert x in fx3d_ids, f"Missing FX 3D ID: {x}"
for x in reused_fx2d:
    assert x in fx2d_ids, f"Missing FX 2D ID: {x}"
for x in reused_particles:
    assert x in fxp_ids, f"Missing FX Particle ID: {x}"
print("ALL REUSED ASSET IDS VERIFIED 100% AGAINST MANIFESTS!")

# 2. LANDSCAPE CONTACT SHEETS (13 sheets = 117 panels, <150 words each)
landscape_sheets = [
    (
        "LS-01", "Ch 1: The Waiting Room Illusion (0:00-0:54)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman sitting chin-in-hand on right; left 40% open. "
        "P2: Stickman staring at blank wall calendar on left; right 40% open. "
        "P3: Stickman gazing up at falling rust star on right; left 40% open. "
        "P4: Stickman standing tired in shallow pit on left; right 40% open. "
        "P5: Empty closed doorway on right with faint light under crack; left 40% open. "
        "P6: Stickman shrugging defensively at desk on left; right 40% open. "
        "P7: Stickman peering down empty horizon on right; left 40% open. "
        "P8: Obsidian #16150F: lone stickman small on right, empty dark room; left 40% open. "
        "P9: Stickman stepping out of tangled rust thought cloud on left; right 40% open."
    ),
    (
        "LS-02", "Ch 2A: Childhood Rescue System (0:54-1:39)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Small kid stickman standing beside tall protective shadow on right; left 40% open. "
        "P2: Kid stickman scraped knee, gentle giant hand reaching down on left; right 40% open. "
        "P3: Kid stickman raising hand at school desk on right; left 40% open. "
        "P4: Teacher figure pointing toward blackboard diagram on left; right 40% open. "
        "P5: Authority figure guiding small stickman along straight dotted path on right; left 40% open. "
        "P6: Stickman walking carefree behind larger figure carrying heavy box on left; right 40% open. "
        "P7: Stickman suddenly grown tall standing alone on ledge on right; left 40% open. "
        "P8: Torn rope safety net snapping underneath on left; right 40% open. "
        "P9: Crumpled notebook pages tossed beside empty desk on right; left 40% open."
    ),
    (
        "LS-03", "Ch 2B: The Savior Delusion & Empty Tracks (1:39-2:15)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman holding blank letter looking puzzled on left; right 40% open. "
        "P2: Stickman scanning far horizon with hand above eyes on right; left 40% open. "
        "P3: Stickman sitting upright at office desk staring at closed boss door on left; right 40% open. "
        "P4: Stickman holding empty half-puzzle piece waiting on right; left 40% open. "
        "P5: Stickman waking up in bed checking chest for spark on left; right 40% open. "
        "P6: Stickman sitting alone on wooden train platform bench on right; left 40% open. "
        "P7: Close-up stickman clutching rust-tinted paper ticket on left; right 40% open. "
        "P8: Long empty rusted railroad tracks fading into blank paper on right; left 40% open. "
        "P9: Obsidian #16150F: lone stickman on station bench, empty rails; left 40% open."
    ),
    (
        "LS-04", "Ch 2C: Handing Away Your Power (2:15-2:40)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman watching rust sand drain beside bench on left; right 40% open. "
        "P2: Stickman handing glowing rust key into empty fog on right; left 40% open. "
        "P3: Stickman slouched back in armchair with arms limp on left; right 40% open. "
        "P4: Stickman scrolling glowing smartphone hunched on sofa on right; left 40% open. "
        "P5: Stickman turning away from ringing phone on table on left; right 40% open. "
        "P6: Stickman seated in sterile waiting-room row of empty chairs on right; left 40% open. "
        "P7: Stickman tapping foot under ticking wall clock on left; right 40% open. "
        "P8: Shadowy puppet strings softly tied to stickman wrists on right; left 40% open. "
        "P9: Obsidian #16150F: stickman silhouette with faint rust glow inside head on left; right 40% open."
    ),
    (
        "LS-05", "Ch 3A: Comfort of Being a Victim & Ego Risk (2:40-3:26)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman sitting beside unused toolbox and ladder on right; left 40% open. "
        "P2: Stickman wrapping soft rust blanket tighter around slumped shoulders on left; right 40% open. "
        "P3: Stickman dropping heavy sack of excuses beside feet on right; left 40% open. "
        "P4: Stickman sprinting forward all-in toward high wall on left; right 40% open. "
        "P5: Stickman standing exposed in wide open empty arena on right; left 40% open. "
        "P6: Obsidian #16150F: sharp rust crack jolting stickman chest on left; right 40% open. "
        "P7: Stickman staring uneasily into standing mirror on right; left 40% open. "
        "P8: Stickman flinching back from honest reflection on left; right 40% open. "
        "P9: Stickman hugging knees defensively while rain clouds gather on right; left 40% open."
    ),
    (
        "LS-06", "Ch 3B: The Brain's Quiet Deal & Blame List (3:26-4:03)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman shaking hands with his own shadow on left; right 40% open. "
        "P2: Shadow whispering softly into stickman ear on right; left 40% open. "
        "P3: Stickman pointing accusingly at falling coins on left; right 40% open. "
        "P4: Stickman pointing back toward small stormy house on right; left 40% open. "
        "P5: Stickman gesturing angrily at silhouette crowd on left; right 40% open. "
        "P6: Stickman glaring at tangled smartphone feed lines on right; left 40% open. "
        "P7: Stickman shrugging beside sketched double helix on left; right 40% open. "
        "P8: Stickman daydreaming giant heroic shadow on wall behind him on right; left 40% open. "
        "P9: Stickman polishing fragile rust crown safely on shelf on left; right 40% open."
    ),
    (
        "LS-07", "Ch 3C: Hidden Payoff & Tuesday Morning Reality (4:03-4:40)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman crouching behind oversized cracked shield on right; left 40% open. "
        "P2: Stickman sighing with faint temporary relief cloud on left; right 40% open. "
        "P3: Stickman stepping back outside open arena rope on right; left 40% open. "
        "P4: Stickman watching empty arena from distant bleachers on left; right 40% open. "
        "P5: Stickman pausing to look down at own hands on right; left 40% open. "
        "P6: Uneven starting line with stickman further back on track on left; right 40% open. "
        "P7: Stickman carrying weathered scarred backpack on right; left 40% open. "
        "P8: Stickman sitting at plain morning table with coffee mug on left; right 40% open. "
        "P9: Obsidian #16150F: lone stickman facing stark bright morning window on right; left 40% open."
    ),
    (
        "LS-08", "Ch 4A: The Spotlight Effect & Everyone's Own Movie (4:40-5:25)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Obsidian #16150F: stickman frozen under bright spotlight cone on right; left 40% open. "
        "P2: Stickman sweating under imaginary staring eyes on left; right 40% open. "
        "P3: Stickman tripping nervously glancing around on right; left 40% open. "
        "P4: Spotlight snapping off over quiet paper room on left; right 40% open. "
        "P5: Crowd each walking inside own separate spotlight bubble on right; left 40% open. "
        "P6: Stranger stressed over envelope stack at desk on left; right 40% open. "
        "P7: Stranger awake at dark bedside staring up on right; left 40% open. "
        "P8: Friend hugging briefly then climbing own heavy hill on left; right 40% open. "
        "P9: Stickman standing quietly alone on wide street on right; left 40% open."
    ),
    (
        "LS-09", "Ch 4B: Radical Freedom & Unlocked Cage (5:25-6:16)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Obsidian #16150F: stickman sitting knees-up feeling small chill on left; right 40% open. "
        "P2: Stickman slowly lifting head as warm rust dawn line appears on right; left 40% open. "
        "P3: Stickman standing tall arms slightly open on empty paper horizon on left; right 40% open. "
        "P4: Stickman tearing up blank permission slip on right; left 40% open. "
        "P5: Stickman building wooden blocks calmly with no audience on left; right 40% open. "
        "P6: Stickman wobbling while learning bicycle unbothered on right; left 40% open. "
        "P7: Stickman walking away from cramped tilted room on left; right 40% open. "
        "P8: Stickman noticing open unlatched cage door right in front on right; left 40% open. "
        "P9: Stickman stepping boldly out of unlocked cage onto open path on left; right 40% open."
    ),
    (
        "LS-10", "Ch 5A: Rule 1 — Audit Your Language (6:16-7:25)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman sweeping cluttered productivity apps off desk on right; left 40% open. "
        "P2: Stickman standing at three-path signpost with calm stance on left; right 40% open. "
        "P3: Stickman inspecting floating empty speech bubbles with magnifier on right; left 40% open. "
        "P4: Stickman slumped passively in car backseat staring out window on left; right 40% open. "
        "P5: Stickman climbing decisively into front driver seat on right; left 40% open. "
        "P6: Stickman walking calmly into office carrying exit blueprint roll on left; right 40% open. "
        "P7: Stickman eyeing running shoes beside warm couch honestly on right; left 40% open. "
        "P8: Stickman gripping rust-accented steering wheel firmly forward on left; right 40% open. "
        "P9: Obsidian #16150F: stickman holding bright rust steering wheel upright on right; left 40% open."
    ),
    (
        "LS-11", "Ch 5B: Rule 2 — Stop Announcing Your Struggle (7:25-8:15)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman venting into smartphone beside floating hearts on left; right 40% open. "
        "P2: Stickman smiling briefly as steam leaks from chest on right; left 40% open. "
        "P3: Stickman sinking onto couch beside unfinished desk on left; right 40% open. "
        "P4: Stickman walking lighter while heavy boulder stays unmoved on right; left 40% open. "
        "P5: Obsidian #16150F: stickman standing still, finger to lips on left; right 40% open. "
        "P6: Stickman closing curtains quietly over desk on right; left 40% open. "
        "P7: Warm rust energy condensing inside calm stickman chest on left; right 40% open. "
        "P8: Stickman channeling focused spark into workbench task on right; left 40% open. "
        "P9: Stickman checking off stacked bricks quietly on left; right 40% open."
    ),
    (
        "LS-12", "Ch 6: Rule 3 — Become Your Own Rescue (8:15-9:05)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Stickman looking across table at smaller weary twin on right; left 40% open. "
        "P2: Smaller twin beside spilled papers and midnight phone glow on left; right 40% open. "
        "P3: Stickman firmly taking phone from twin on right; left 40% open. "
        "P4: Stickman sketching clear step plan with twin on left; right 40% open. "
        "P5: Stickman bracing feet pulling twin up from mud on right; left 40% open. "
        "P6: Stickman waking sharply at dawn beside alarm clock on left; right 40% open. "
        "P7: Stickman stacking plain bricks steadily in quiet room on right; left 40% open. "
        "P8: Stickman making uncomfortable phone call standing tall on left; right 40% open. "
        "P9: Stickman leaving phone in hallway closing workroom door on right; left 40% open."
    ),
    (
        "LS-13", "Ch 7: Become the Cavalry (9:05-10:12)",
        "16:9 3x3 grid (thin borders), no text. "
        "Ink doodle, paper #F7F4EE, charcoal & rust #C8623C wash, "
        "hoodie stickman. Bottom 20% clear. "
        "P1: Faint golden spark fading on rainy hill on left; right 40% open. "
        "P2: Stickman scanning quiet room taking deep steady breath on right; left 40% open. "
        "P3: Obsidian #16150F: stickman stepping into rust light as own rescuer on left; right 40% open. "
        "P4: Stickman hand over chest feeling heavy pause on right; left 40% open. "
        "P5: Stickman lifting large stone cleanly onto both shoulders on left; right 40% open. "
        "P6: Stickman crossing arched bridge toward warm horizon on right; left 40% open. "
        "P7: Stickman closing laptop setting phone face-down on left; right 40% open. "
        "P8: Stickman opening heavy door toward avoided task on right; left 40% open. "
        "P9: Calm final portrait: stickman upright in wooden chair facing viewer, rust glow on left; right 40% open."
    ),
]

# 3. THREE LANDSCAPE THUMBNAIL CONCEPTS (16:9 1920x1080, <200 words, no text)
thumbnails = [
    (
        "THUMB-A (RECOMMENDED — Best Pick)",
        "Hidden Truth / Self-Recognition",
        "NOBODY IS COMING",
        "Format: 16:9 landscape thumbnail, 1920x1080, single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) watercolor wash and restrained warm gold (#E8B33A) rim light on dark obsidian (#16150F) textured background. "
        "Character: canonical stickman (round white head, charcoal hoodie with rust-orange lining), large on the right side occupying 50% of frame height, seated hunched on an empty waiting-room bench, clutching a crumpled paper ticket, eyes wide in dawning realization as he stares toward an empty doorway. "
        "Story: the exact psychological moment of realizing the waiting room never opens — behind the empty doorway stands only blank darkness, while a bright rust-orange unlocked latch glows quietly right beside his own hand. "
        "Focal detail: vivid rust-orange (#C8623C) highlight on the unlocked door handle and the glowing ticket edge. "
        "Composition: dramatic light/dark contrast, one focal story, left 35% clean empty dark obsidian space reserved for bold hook text, bottom-right corner plain for YouTube timestamp. "
        "Mood: tense, stark, unforgettable self-recognition."
    ),
    (
        "THUMB-B",
        "Contradiction",
        "THE CAGE WAS OPEN",
        "Format: 16:9 landscape thumbnail, 1920x1080, single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal ink outlines, rust-orange (#C8623C) watercolor wash on warm off-white paper (#F7F4EE). "
        "Character: canonical stickman (round white head, charcoal hoodie with rust-orange lining), large on the right half at 48% frame height, sitting dejected inside a minimalist hand-drawn iron cage gripping the bars with slumped shoulders and tired eyes. "
        "Story: directly beside him, the heavy cage door is wide open with a vivid rust-orange padlock lying unlocked on the floor — he was never trapped, only waiting for someone else to open it. "
        "Focal detail: single vivid rust-orange (#C8623C) wash on the open cage door edge and unlatched padlock. "
        "Composition: crisp high contrast, simple readable silhouette at 160x90 px, left 35% clean empty warm paper reserved for hook text, bottom-right corner uncluttered. "
        "Mood: jarring, ironic, instantly relatable."
    ),
    (
        "THUMB-C",
        "Consequence / Self-Recognition",
        "STOP WAITING",
        "Format: 16:9 landscape thumbnail, 1920x1080, single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, heavy charcoal outlines, rust-orange (#C8623C) watercolor wash on warm off-white paper (#F7F4EE). "
        "Character: canonical stickman (round white head, charcoal hoodie with rust-orange lining), large on the right at 52% frame height, kneeling at the edge of a dark cracked pit reaching his own hand down to pull an identical tired version of himself up out of the hole. "
        "Story: nobody walked through the door, so he became his own rescue — stark hand-to-hand grasp bridging the dark pit and warm paper ground. "
        "Focal detail: vivid rust-orange (#C8623C) accent glowing at the clasped hands where he rescues himself. "
        "Composition: strong diagonal contrast, reads instantly at tiny feed size, left 35% clean empty paper for hook text, bottom-right corner kept completely plain. "
        "Mood: raw, empowering, psychologically gripping."
    ),
]

# 4. SHORTS 2x2 PORTRAIT SHEETS (10 sheets total: S1=3, S2=4, S3=3; <140 words each)
short_sheets = [
    # Short 1: 0.08s - 43.85s (43.77s speech + 2.5s end = 46.27s)
    (
        "S1-01", "Short 1 — Waiting Room Illusion (0:00-0:15)",
        "9:16 vertical (1080x1920), 2x2 grid (4 panels, thin ink borders), no text/letters. "
        "Editorial ink doodle, warm paper #F7F4EE, charcoal lines, rust #C8623C wash. "
        "Canonical stickman (charcoal hoodie, rust collar). Bottom 25% clear. "
        "P1 (TL): Stickman seated chin-in-hand mid-center; top 35% clean paper for headline. "
        "P2 (TR): Stickman staring up at blank calendar page on lower-mid; top 35% clean. "
        "P3 (BL): Stickman holding empty cup waiting for falling rust star mid-left; top 35% clear. "
        "P4 (BR): Stickman stuck waist-deep in sketched pit looking toward closed door; top 35% clean."
    ),
    (
        "S1-02", "Short 1 — Waiting Room Illusion (0:15-0:33)",
        "9:16 vertical (1080x1920), 2x2 grid (4 panels, thin ink borders), no text/letters. "
        "Editorial ink doodle, warm paper #F7F4EE, charcoal lines, rust #C8623C wash. "
        "Canonical stickman (charcoal hoodie, rust collar). Bottom 25% clear. "
        "P1 (TL): Closed door with thin empty shadow beneath, no footsteps; top 35% clean paper. "
        "P2 (TR): Stickman crossing arms pretending confidence at desk; top 35% clean. "
        "P3 (BL): Stickman peering anxiously out window toward blank horizon; top 35% clean. "
        "P4 (BR): Faint translucent rescue hand fading into empty mist above stickman; top 35% clear."
    ),
    (
        "S1-03", "Short 1 — Waiting Room Illusion (0:33-0:44)",
        "Format: 9:16 vertical portrait (1080x1920), exact 2x2 grid (4 panels, thin ink borders), no text, no letters. "
        "Style: editorial ink doodle, charcoal outlines, rust-orange #C8623C wash. "
        "Character: stickman in charcoal hoodie with rust collar (per reference sheet). Bottom 25% clear. "
        "P1 (TL): Obsidian #16150F: lone stickman standing stark center-mid; top 35% clean dark space. "
        "P2 (TR): Obsidian #16150F: empty wide doorway with zero silhouettes; top 35% clear. "
        "P3 (BL): Warm paper #F7F4EE, three distant tiny silhouettes walking own separate paths away; top 35% clear. "
        "P4 (BR): Obsidian #16150F: stickman slowly raising head with steady rust rim light; top 35% clear."
    ),
    # Short 2: 185.38s - 234.66s (49.28s speech + 2.5s end = 51.78s)
    (
        "S2-01", "Short 2 — The Ego Shield (0:00-0:13)",
        "9:16 vertical (1080x1920), 2x2 grid (4 panels, thin ink borders), no text/letters. "
        "Editorial ink doodle, warm paper #F7F4EE, charcoal lines, rust #C8623C wash. "
        "Canonical stickman (charcoal hoodie, rust collar). Bottom 25% clear. "
        "P1 (TL): Stickman dropping heavy excuse sack at feet mid-center; top 35% clean paper. "
        "P2 (TR): Stickman leaning forward sprinting full effort; top 35% clean. "
        "P3 (BL): Stickman hitting tall blank brick wall empty-handed; top 35% clean. "
        "P4 (BR): Stickman standing exposed in center of bare open floor; top 35% clean."
    ),
    (
        "S2-02", "Short 2 — The Ego Shield (0:13-0:25)",
        "Format: 9:16 vertical portrait (1080x1920), exact 2x2 grid (4 panels, thin ink borders), no text, no letters. "
        "Style: editorial ink doodle, charcoal outlines, rust-orange #C8623C wash. "
        "Character: stickman in charcoal hoodie with rust collar (per reference sheet). Bottom 25% clear. "
        "P1 (TL): Obsidian #16150F: sharp rust shock crack across stickman chest; top 35% clear. "
        "P2 (TR): Warm paper #F7F4EE, stickman standing tense before tall mirror; top 35% clear. "
        "P3 (BL): Stickman recoiling from mirror reflection with wide eyes; top 35% clean. "
        "P4 (BR): Stickman curling protective arms around head beneath rust shield outline; top 35% clear."
    ),
    (
        "S2-03", "Short 2 — The Ego Shield (0:25-0:38)",
        "9:16 vertical (1080x1920), 2x2 grid (4 panels, thin ink borders), no text/letters. "
        "Editorial ink doodle, warm paper #F7F4EE, charcoal lines, rust #C8623C wash. "
        "Canonical stickman (charcoal hoodie, rust collar). Bottom 25% clear. "
        "P1 (TL): Stickman shaking hands with his own quiet shadow; top 35% clean. "
        "P2 (TR): Shadow whispering into stickman ear to slow down; top 35% clean. "
        "P3 (BL): Stickman pointing away at tumbling coins and stormy cloud; top 35% clean. "
        "P4 (BR): Stickman pointing annoyed at tangled phone wires and distant crowd; top 35% clean."
    ),
    (
        "S2-04", "Short 2 — The Ego Shield (0:38-0:49)",
        "Format: 9:16 vertical portrait (1080x1920), exact 2x2 grid (4 panels, thin ink borders), no text, no letters. "
        "Style: editorial ink doodle, charcoal outlines, rust-orange #C8623C wash. "
        "Character: stickman in charcoal hoodie with rust collar (per reference sheet). Bottom 25% clear. "
        "P1 (TL): Stickman shrugging defensively behind stacked excuse boxes; top 35% clean. "
        "P2 (TR): Stickman gazing up at giant imaginary heroic shadow on wall; top 35% clear. "
        "P3 (BL): Fragile glowing glass bubble protecting small rust crown on shelf; top 35% clean. "
        "P4 (BR): Obsidian #16150F: stickman hiding safely behind cracked rust shield; top 35% clear."
    ),
    # Short 3: 335.80s - 376.68s (40.88s speech + 2.5s end = 43.38s)
    (
        "S3-01", "Short 3 — Unlocked Cage Freedom (0:00-0:13)",
        "Format: 9:16 vertical portrait (1080x1920), exact 2x2 grid (4 panels, thin ink borders), no text, no letters. "
        "Style: editorial ink doodle, charcoal outlines, rust-orange #C8623C wash. "
        "Character: stickman in charcoal hoodie with rust collar (per reference sheet). Bottom 25% clear. "
        "P1 (TL): Obsidian #16150F: spotlight fading off stickman as eyes open wide; top 35% clear. "
        "P2 (TR): Warm paper #F7F4EE, stickman standing tall arms outstretched breathing fresh air; top 35% clear. "
        "P3 (BL): Stickman ripping blank permission paper cleanly in two; top 35% clear. "
        "P4 (BR): Stickman laying first foundation brick quietly in empty room; top 35% clear."
    ),
    (
        "S3-02", "Short 3 — Unlocked Cage Freedom (0:13-0:28)",
        "9:16 vertical (1080x1920), 2x2 grid (4 panels, thin ink borders), no text/letters. "
        "Editorial ink doodle, warm paper #F7F4EE, charcoal lines, rust #C8623C wash. "
        "Canonical stickman (charcoal hoodie, rust collar). Bottom 25% clear. "
        "P1 (TL): Stickman clumsily practicing sketchpad smiling calmly alone; top 35% clear. "
        "P2 (TR): Stickman lacing running shoes with steady posture; top 35% clear. "
        "P3 (BL): Stickman walking calmly away from tiny cramped box room; top 35% clear. "
        "P4 (BR): Crowd walking past absorbed in own thoughts, stickman moving freely forward; top 35% clear."
    ),
    (
        "S3-03", "Short 3 — Unlocked Cage Freedom (0:28-0:41)",
        "Format: 9:16 vertical portrait (1080x1920), exact 2x2 grid (4 panels, thin ink borders), no text, no letters. "
        "Style: editorial ink doodle, charcoal outlines, rust-orange #C8623C wash. "
        "Character: stickman in charcoal hoodie with rust collar (per reference sheet). Bottom 25% clear. "
        "P1 (TL): Stickman standing tall on wide open blank paper road with zero walls; top 35% clear. "
        "P2 (TR): Close-up hand-drawn iron cage door slightly ajar with unlocked rust latch; top 35% clear. "
        "P3 (BL): Stickman sitting inside open cage glancing sideways in sudden surprise; top 35% clear. "
        "P4 (BR): Obsidian #16150F: stickman pushing open cage door wide into warm rust light; top 35% clear."
    ),
]

# 5. VERTICAL COVER CONCEPTS (2 per Short = 6 covers, 1080x1920, <180 words, no text)
short_covers = [
    (
        "S1-COVER-A (RECOMMENDED)", "Short 1", "Self-Recognition", "STILL WAITING?",
        "Format: 9:16 vertical cover (1080x1920), single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) watercolor wash on dark obsidian (#16150F) background with warm rim light. "
        "Character: canonical stickman (round white head, charcoal hoodie with rust lining), large in middle-center at 40% frame height, sitting hunched on a lone waiting bench staring at an empty unopening doorway. "
        "Focal detail: vivid rust-orange glow under the sealed doorframe and crumpled ticket in his hand. "
        "Composition: focal story inside central 1080x1350 crop, upper third clean empty dark obsidian for hook text, bottom 25% and right UI column plain. Readable at 180x320 px."
    ),
    (
        "S1-COVER-B", "Short 1", "Consequence", "NOBODY COMES",
        "Format: 9:16 vertical cover (1080x1920), single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) watercolor wash on warm paper (#F7F4EE). "
        "Character: canonical stickman (round white head, charcoal hoodie with rust lining), centered at 42% frame height, peering out of a deep sketched pit toward an empty horizon where no rescue hand appears. "
        "Focal detail: single vivid rust-orange edge along the pit rim above his fingertips. "
        "Composition: focal story inside central 1080x1350 area, upper third clean empty paper for hook text, bottom 25% and right side completely clear."
    ),
    (
        "S2-COVER-A (RECOMMENDED)", "Short 2", "Hidden Truth", "YOUR EGO SHIELD",
        "Format: 9:16 vertical cover (1080x1920), single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) wash on warm paper (#F7F4EE). "
        "Character: canonical stickman (round white head, charcoal hoodie with rust lining), large in middle-center at 42% frame height, peeking nervously from behind a heavy cracked rust-highlighted shield while his own giant heroic shadow looms behind him. "
        "Focal detail: vivid rust-orange crack splitting the shield center. "
        "Composition: centered inside 1080x1350 safe crop, clean empty upper third for hook text, bottom 25% and right UI column plain. Reads clearly at 180x320 px."
    ),
    (
        "S2-COVER-B", "Short 2", "Contradiction", "SECRET COMFORT",
        "Format: 9:16 vertical cover (1080x1920), single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, heavy charcoal outlines, rust-orange (#C8623C) wash on obsidian (#16150F) with warm rim light. "
        "Character: canonical stickman (round white head, charcoal hoodie with rust lining), centered at 40% frame height, staring tensely into a cracked hand-drawn mirror whose reflection looks exhausted and unmasked. "
        "Focal detail: vivid rust-orange fracture line running straight down the mirror glass. "
        "Composition: key story within central 1080x1350 crop, upper third clean dark space for hook text, bottom 25% and right column kept uncluttered."
    ),
    (
        "S3-COVER-A (RECOMMENDED)", "Short 3", "Contradiction", "IT WAS UNLOCKED",
        "Format: 9:16 vertical cover (1080x1920), single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) watercolor wash on warm paper (#F7F4EE). "
        "Character: canonical stickman (round white head, charcoal hoodie with rust lining), large in middle-center at 42% frame height, pushing open the wide unlatched door of an iron cage with surprised wide eyes. "
        "Focal detail: bright rust-orange unlocked padlock dangling open on the swinging door. "
        "Composition: focal story inside central 1080x1350 crop, upper third clean empty paper for hook text, bottom 25% and right UI column clear. Crisp at 180x320 px."
    ),
    (
        "S3-COVER-B", "Short 3", "Self-Recognition", "NO ONE WATCHES",
        "Format: 9:16 vertical cover (1080x1920), single scene, no grid, no text, no letters. "
        "Style: bold editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) wash and soft gold (#E8B33A) accent on obsidian (#16150F). "
        "Character: canonical stickman (round white head, charcoal hoodie with rust lining), centered at 40% frame height, stepping calmly out of a switched-off spotlight ring into warm rust dawn light. "
        "Focal detail: vivid rust-orange doorway of light opening ahead of his stride. "
        "Composition: focal action inside central 1080x1350 area, upper third clean empty obsidian for hook text, bottom 25% and right column plain."
    ),
]

# 6. BUNDLE 2 — ONLY MISSING ANIMATION KIT SHEETS (Square 1:1 3x3 isolated asset sheets)
kit_sheets = [
    (
        "KIT-CHAR-01",
        "Missing Character Action Poses (9/9 cells occupied — shared across 16:9 + all 3 Shorts)",
        "Format: 1:1 square isolated-asset sheet (2048x2048), exact 3x3 grid with generous wide clean gutters, uniform warm off-white paper (#F7F4EE) background, no text, no labels, no numbers, no ground shadows crossing cells. "
        "Style: Why We Become editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) lining accents. "
        "Character: canonical stickman (round white head, charcoal hoodie with rust collar trim, per stickman-reference-sheet.jpeg), consistent scale and proportions across all 9 cells, fully isolated non-overlapping silhouettes centered inside each cell. "
        "Cell 1 (R1C1): Seated profile holding small paper train ticket staring right. "
        "Cell 2 (R1C2): Crouching behind a small handheld rust-edged buckler shield held forward. "
        "Cell 3 (R1C3): Leaning forward gripping an invisible steering wheel firmly with both hands. "
        "Cell 4 (R2C1): Standing calm, one finger gently pressed to lips in quiet silence. "
        "Cell 5 (R2C2): Standing upright carrying a heavy stone weight balanced steadily across both shoulders. "
        "Cell 6 (R2C3): Bending forward firmly placing a smartphone down away from body. "
        "Cell 7 (R3C1): Reaching one hand forward pushing open a door/latch confidently. "
        "Cell 8 (R3C2): Standing profile gazing intently into an empty space directly ahead, hand raised slightly. "
        "Cell 9 (R3C3): Kneeling on one knee reaching both hands downward firmly to pull someone up.",
        [
            ("R1C1", "kit-char-01-ticket-wait", "Ch 2 (126.03s) — sitting at train station holding ticket"),
            ("R1C2", "kit-char-02-shield-hide", "Ch 3 / Short 2 (245.94s) — helplessness as emotional shield"),
            ("R1C3", "kit-char-03-driver-steer", "Ch 5 (435.75s) — steal the steering wheel back from excuses"),
            ("R2C1", "kit-char-04-quiet-silence", "Ch 5 (477.91s) — Go silent. Keep your problems private"),
            ("R2C2", "kit-char-05-carry-weight", "Ch 7 (570.14s) — weight of your future rests on your shoulders"),
            ("R2C3", "kit-char-06-put-phone-down", "Ch 6 & Ch 7 (541.21s, 598.15s) — put the phone in another room / down"),
            ("R3C1", "kit-char-07-push-door-open", "Ch 4 / Short 3 (373.48s) — open the unlocked cage door yourself"),
            ("R3C2", "kit-char-08-mirror-gaze", "Ch 3 / Short 2 (200.43s) — look in the mirror"),
            ("R3C3", "kit-char-09-rescue-pull", "Ch 6 (521.76s) — pull them out of the mud / own rescue"),
        ],
    ),
    (
        "KIT-PROP-01",
        "Missing Script-Specific Metaphor Props (6/9 cells occupied; R3C1–R3C3 EXPLICITLY EMPTY)",
        "Format: 1:1 square isolated-asset sheet (2048x2048), exact 3x3 grid with generous wide clean gutters, uniform warm off-white paper (#F7F4EE) background, no text, no letters, no numbers, no shadows crossing cells. "
        "Style: Why We Become editorial ink doodle, thick charcoal ink outlines, subtle rust-orange (#C8623C) watercolor accents, crisp isolated silhouettes centered inside each occupied cell for clean alpha extraction. "
        "Cell 1 (R1C1): Isolated vintage notched paper train ticket stub with rust border accent. "
        "Cell 2 (R1C2): Isolated front-view round car steering wheel with charcoal rim and rust center hub. "
        "Cell 3 (R1C3): Isolated hand-drawn kite shield with a subtle rust crack down the middle. "
        "Cell 4 (R2C1): Isolated minimalist iron bar cage with its front latch door swung wide open. "
        "Cell 5 (R2C2): Isolated hanging overhead stage spotlight lamp housing with short cord. "
        "Cell 6 (R2C3): Isolated crumpled paper wad with faint notebook lines. "
        "Cell 7 (R3C1): COMPLETELY EMPTY plain warm paper #F7F4EE. "
        "Cell 8 (R3C2): COMPLETELY EMPTY plain warm paper #F7F4EE. "
        "Cell 9 (R3C3): COMPLETELY EMPTY plain warm paper #F7F4EE.",
        [
            ("R1C1", "kit-prop-01-train-ticket", "Ch 2 (126.03s) — ticket for train never scheduled to arrive"),
            ("R1C2", "kit-prop-02-steering-wheel", "Ch 5 (435.75s) — Anime.js turn: steal steering wheel back"),
            ("R1C3", "kit-prop-03-cracked-shield", "Ch 3 / Short 2 (245.94s) — Matter.js/Anime.js emotional shield"),
            ("R2C1", "kit-prop-04-open-cage", "Ch 4 / Short 3 (370.17s) — unlocked cage door metaphor"),
            ("R2C2", "kit-prop-05-stage-spotlight", "Ch 4 (295.46s) — spotlight effect overhead cone switch-off"),
            ("R2C3", "kit-prop-06-crumpled-syllabus", "Ch 2 (97.56s) — Matter.js drop into trash-can"),
            ("R3C1", "UNUSED (EMPTY)", "Intentionally blank cell"),
            ("R3C2", "UNUSED (EMPTY)", "Intentionally blank cell"),
            ("R3C3", "UNUSED (EMPTY)", "Intentionally blank cell"),
        ],
    ),
]

# Validate EVERY prompt's word count strictly
for sid, label, pr in landscape_sheets:
    wc = len(pr.split())
    assert wc < 150, f"{sid} too long: {wc} words"
    print(f"  {sid}: {wc} words (limit <150) OK")
for tid, angle, hook, pr in thumbnails:
    wc = len(pr.split())
    assert wc < 200, f"{tid} too long: {wc} words"
    print(f"  {tid}: {wc} words (limit <200) OK")
for sid, label, pr in short_sheets:
    wc = len(pr.split())
    assert wc < 140, f"{sid} too long: {wc} words"
    print(f"  {sid}: {wc} words (limit <140) OK")
for cid, sh, angle, hook, pr in short_covers:
    wc = len(pr.split())
    assert wc < 180, f"{cid} too long: {wc} words"
    print(f"  {cid}: {wc} words (limit <180) OK")

# Write Bundle 1 Markdown
b1_lines = [
    "# Bundle 1 — Production Images (Copy-Paste Google Flow Prompts)",
    "",
    "- **Episode:** The Day You Realize Nobody Is Coming to Save You",
    "- **Reference Image Conditioning (ALL prompts):** Attach `stickman-reference-sheet.jpeg` (round white head, charcoal hoodie with rust-orange lining, warm off-white paper `#F7F4EE`).",
    "- **Totals:** 13 Landscape 3×3 sheets (117 panels) + 3 Landscape thumbnail concepts + 10 Vertical 2×2 Short sheets (40 portrait panels) + 6 Vertical cover concepts = **32 Flow generations**.",
    "",
    "## Negative Prompt (Apply to All Generations)",
    "```txt",
    NEGATIVE_PROMPT,
    "```",
    "",
    "## Part A — 13 Landscape 3×3 Contact Sheets (16:9, 1920×1080)",
]
for sid, label, pr in landscape_sheets:
    b1_lines += [f"### {sid} — {label}", "```txt", pr, "```", ""]

b1_lines += ["## Part B — 3 Landscape Thumbnail Concepts (16:9, 1920×1080; Hook Text Added in Code)"]
for tid, angle, hook, pr in thumbnails:
    b1_lines += [f"### {tid} | Angle: {angle} | Code Hook Text: `{hook}`", "```txt", pr, "```", ""]

b1_lines += ["## Part C — 10 Vertical 2×2 Short Contact Sheets (9:16, 1080×1920)"]
for sid, label, pr in short_sheets:
    b1_lines += [f"### {sid} — {label}", "```txt", pr, "```", ""]

b1_lines += ["## Part D — 6 Vertical Cover Concepts (9:16, 1080×1920; Hook Text Added in Code)"]
for cid, sh, angle, hook, pr in short_covers:
    b1_lines += [f"### {cid} ({sh}) | Angle: {angle} | Code Hook Text: `{hook}`", "```txt", pr, "```", ""]

(PLAN_DIR / "prompts_bundle1_production.md").write_text("\n".join(b1_lines) + "\n")

# Write Bundle 2 Markdown
b2_lines = [
    "# Bundle 2 — Animation Kit Images (Reuse Audit First, Missing Only)",
    "",
    "## 1. Audited Reused Assets (DO NOT GENERATE — Already Verified on Disk)",
    "",
    "### Category Status",
    "- **Effect Materials (`textures-motion-fx` + `tsParticles`):** **FULLY COVERED** (14 V1 cutouts + 7 FX v2.4 tsParticles presets). **0 sheets requested.**",
    "- **3D Objects (`FX Asset Library v2.4`, Three.js + Rapier):** **FULLY COVERED** (12 verified v2.4 models covering 11 landscape + 5 Short 3D beats). **0 new models or reference sheets requested.**",
    "- **2D Physics Objects (`FX Asset Library v2.4`, Matter.js):** **COVERED** (15 verified v2.4 2D physics props) + 6 missing script-specific metaphor props in `KIT-PROP-01`.",
    "- **Character Actions (`WWB-Transparent-Asset-Library-v1`):** 20 V1 poses reused; 9 missing script-specific action poses requested in `KIT-CHAR-01`.",
    "",
    "### Exact Reused Asset IDs",
    "- **V1 Character Poses (20):** " + ", ".join(f"`{x}`" for x in reused_v1_poses),
    "- **V1 Architecture, Props & Emotion Cutouts (23):** " + ", ".join(f"`{x}`" for x in reused_v1_props_arch),
    "- **V1 Effect Materials (14 — FULLY COVERED):** " + ", ".join(f"`{x}`" for x in reused_v1_fx),
    "- **FX v2.4 3D Objects (12 — FULLY COVERED):** " + ", ".join(f"`{x}`" for x in reused_fx3d),
    "- **FX v2.4 2D Matter.js Objects (15):** " + ", ".join(f"`{x}`" for x in reused_fx2d),
    "- **FX v2.4 tsParticles Presets (7 — FULLY COVERED):** " + ", ".join(f"`{x}`" for x in reused_particles),
    "",
    "## 2. Missing Animation Kit Prompts (2 Square Sheets Total — Shared Across 16:9 + All 3 Shorts)",
]
for kid, title, pr, cmap in kit_sheets:
    b2_lines += [f"### {kid} — {title}", "```txt", pr, "```", "", "| Cell | Asset ID | Script Beat / Use |", "| --- | --- | --- |"]
    for cell, aid, use in cmap:
        b2_lines.append(f"| {cell} | `{aid}` | {use} |")
    b2_lines.append("")

(PLAN_DIR / "prompts_bundle2_kit.md").write_text("\n".join(b2_lines) + "\n")

# Write SEO.md with REAL timestamps from voiceover.json
seo_md = """# SEO Package — The Day You Realize Nobody Is Coming to Save You

## 16:9 Long-Form Episode

### Title Options
1. **The Day You Realize Nobody Is Coming to Save You** *(Primary — locked)*
2. Why You Are Secretly Waiting for Someone to Save You (Psychology Explained)
3. The Brutal Psychological Truth That Finally Sets You Free

### Description
Somewhere in the back of your mind, you are still waiting — for the right Monday, a lucky break, or someone to walk through the door and pull you out of the hole.

In this episode of **Why We Become**, we break down the psychology of the **Savior Delusion**, the hidden ego payoff of helplessness, why the **Spotlight Effect** keeps you frozen, and the three practical rules of radical self-responsibility that turn silence and pressure into real momentum.

### Chapters (Verified Processed Audio Timestamps)
- 00:00 The Waiting Room Illusion
- 00:54 How Childhood Programmed the Savior Delusion
- 02:40 The Secret Payoff of Playing the Victim
- 04:40 The Spotlight Effect & Why Nobody Is Watching
- 06:16 Rule 1: Audit Your Language (Passenger vs. Driver)
- 07:25 Rule 2: Stop Announcing Your Struggle
- 08:15 Rule 3: Become Your Own Rescue
- 09:05 Become the Cavalry

### Tags
psychology, human behavior, why we become, nobody is coming to save you, savior delusion, spotlight effect, self responsibility, learned helplessness, personal growth psychology, stop waiting, victim mentality psychology, radical ownership, self discipline, mental traps

### Pinned Comment
Be honest — what is the one thing you've been waiting for "the right Monday" to handle? Write it down below and go do step one today.

---

## 9:16 Vertical Shorts SEO

### Short 1 — Why You're Still Waiting for Someone to Save You (`0:00–0:44` + 2.5s ending = `46.3s`)
- **Title:** Nobody Is Coming to Save You (The Waiting Room Trap)
- **Hook Text (Cover):** `STILL WAITING?`
- **Description:** Waiting for the right Monday or a lucky break feels harmless — until you realize the door never opens. #psychology #whywebecome #selfimprovement #mindset #humanbehavior

### Short 2 — Why Being a Victim Feels Secretly Comfortable (`3:05–3:55` + 2.5s ending = `51.8s`)
- **Title:** The Hidden Ego Shield Behind Every Excuse
- **Hook Text (Cover):** `YOUR EGO SHIELD`
- **Description:** Your brain's #1 job isn't to make you successful — it's to protect your ego from failure. Here is the quiet deal it makes with you. #psychology #ego #whywebecome #mindset #selfawareness

### Short 3 — The Door to the Cage Was Unlocked the Whole Time (`5:36–6:17` + 2.5s ending = `43.4s`)
- **Title:** The Cheat Code of Realizing Nobody Is Watching You
- **Hook Text (Cover):** `IT WAS UNLOCKED`
- **Description:** If nobody is coming to save you and nobody is watching you fail, you are completely free. #psychology #spotlighteffect #whywebecome #freedom #selfgrowth
"""
(BASE / "seo.md").write_text(seo_md)

# Write Shorts Scripts & Exact Ranges
shorts_md = """# 9:16 Vertical Shorts — Verified Narration Ranges (Zero Re-Voicing)

All three Shorts slice contiguous speech directly from `/kaggle/working/nobody-is-coming/audio/voiceover_processed.wav` (processed Elio voice, `-16.05 LUFS`), preserving original words and voice with zero synthesis, followed by the 2.5s canonical portrait subscribe ending.

## Short 1: Nobody Is Coming to Save You (The Waiting Room Trap)
- **Audio Range:** `0.08s – 43.85s` (`43.77s` speech + `2.50s` ending = **`46.27s`**)
- **Portrait Art:** `S1-01`, `S1-02`, `S1-03` (3 × 2×2 sheets = 12 panels) + `S1-COVER-A`
- **3D Beats (FX v2.4 native 9:16):** `calendar` (`4.56s`), `door` (`12.16s`)
- **Script (aligned):**
  "Somewhere in the back of your mind, you are still waiting. Waiting for the right Monday. Waiting for a lucky break. Waiting for someone to finally notice how hard you are struggling. Walk through that door and pull you out of the hole you are in. Maybe you do not admit it out loud, maybe you tell yourself you are independent, you tell yourself you are grinding. But deep down, there is a quiet voice hoping that a mentor or a partner, a sudden wave of motivation or a stroke of luck is going to show up and fix the mess. Here is the brutal psychological truth that most people die without ever accepting: nobody is coming. Not your friends, not your family, not your boss, not the universe."

## Short 2: The Hidden Ego Shield Behind Every Excuse
- **Audio Range:** `185.38s – 234.66s` (`49.28s` speech + `2.50s` ending = **`51.78s`**)
- **Portrait Art:** `S2-01`, `S2-02`, `S2-03`, `S2-04` (4 × 2×2 sheets = 16 panels) + `S2-COVER-A`
- **3D + Physics Beats (FX v2.4 native 9:16):** `mirror` (3D, `200.43s`), `box2d`/`anchor2d` Matter.js vertical blame stack (`221.46s–229.30s`)
- **Script (aligned):**
  "Think about what happens the moment you drop every excuse and decide to go all in. If you give a goal 100% of your effort, your focus, and your time and you still fail, you have nowhere left to hide. Your ego takes a direct hit. You have to look in the mirror and face the terrifying possibility that right now you are not good enough yet. Your brain hates that feeling more than almost anything else. Its number one job is not to make you successful. Its number one job is to protect your ego from pain. So your brain makes a quiet deal with you. It whispers: do not try too hard. Blame the economy. Blame your upbringing. Blame the toxic people around you. Blame the algorithm. Blame your genetics. Because as long as something outside of you is to blame, your potential stays untouched."

## Short 3: The Cheat Code of Realizing Nobody Is Watching You
- **Audio Range:** `335.80s – 376.68s` (`40.88s` speech + `2.50s` ending = **`43.38s`**)
- **Portrait Art:** `S3-01`, `S3-02`, `S3-03` (3 × 2×2 sheets = 12 panels) + `S3-COVER-A`
- **3D Beats (FX v2.4 native 9:16):** `padlock` + `door` (3D + Rapier unlock swing, `370.17s`)
- **Script (aligned):**
  "If nobody is coming to save you and nobody is really watching you, do you realize what that actually means? It means you are completely free. You do not need anyone's permission to reinvent yourself. You do not need to wait for applause before you start building. You do not need to worry about looking foolish while you learn a new skill, start a business, get in shape, or walk away from a life that no longer fits you. The exact same indifference that makes you feel alone is the ultimate cheat code. No one is coming to rescue you, which means no one is coming to stop you either. The door to the cage has been unlocked the entire time. You were just waiting for someone else to walk over and open it."
"""
(BASE / "shorts_scripts.md").write_text(shorts_md)

# Write Episode Plan JSON including 7-tool coverage ledger & 11 landscape + 5 short 3D beats
episode_plan = {
    "title": "The Day You Realize Nobody Is Coming to Save You",
    "channel": "Why We Become",
    "audio": {
        "raw_wav": "/kaggle/working/nobody-is-coming/audio/voiceover_raw.wav",
        "processed_wav": "/kaggle/working/nobody-is-coming/audio/voiceover_processed.wav",
        "processed_duration_s": 612.649,
        "lufs": -16.05,
        "true_peak_db": -0.97,
        "stt_model": "deepgram-nova-3",
        "word_count": 1855,
    },
    "render_target": "local-kaggle-resumable",
    "budget": {
        "landscape_sheets": 13,
        "landscape_panels": 117,
        "landscape_thumbnails": 3,
        "short_sheets": {"S1": 3, "S2": 4, "S3": 3, "total": 10},
        "short_covers": 6,
        "kit_sheets_missing": 2,
    },
    "reused_assets": {
        "v1_character_poses": reused_v1_poses,
        "v1_props_architecture_emotions": reused_v1_props_arch,
        "v1_effect_materials_fully_covered": reused_v1_fx,
        "fx_v2_3d_fully_covered": reused_fx3d,
        "fx_v2_2d_matterjs": reused_fx2d,
        "fx_v2_particles_fully_covered": reused_particles,
    },
    "seven_tool_ledger_planned": [
        {"tool": "Anime.js", "cue": "Waiting for the right Monday / steal the steering wheel back", "scene": "LS-01 / LS-10 / S1", "asset_id": "calendar / kit-prop-02-steering-wheel", "status": "Planned"},
        {"tool": "Paper.js", "cue": "I have to / I cannot -> I choose", "scene": "LS-10 (402.96s-424.67s)", "asset_id": "code-drawn strike-through & circle mask", "status": "Planned"},
        {"tool": "Matter.js", "cue": "Blame the economy... upbringing... toxic people... algorithm... genetics", "scene": "LS-06 (221.46s-229.30s) & S2", "asset_id": "box2d, card2d, anchor2d, chain2d", "status": "Planned"},
        {"tool": "Three.js", "cue": "11 landscape + 5 Short 3D metaphor beats", "scene": "LS-01..LS-13, S1..S3", "asset_id": ", ".join(reused_fx3d), "status": "Planned"},
        {"tool": "Rapier", "cue": "syllabus thrown in trash / balance scale / unlocked padlock / phone down", "scene": "LS-02, LS-07, LS-09, LS-12, S3", "asset_id": "trash-can, balance-scale, padlock, smartphone", "status": "Planned"},
        {"tool": "tsParticles", "cue": "nobody is coming / excuse impacts / pressure steam / unlocked freedom", "scene": "LS-01, LS-06, LS-09, LS-11, LS-13", "asset_id": ", ".join(reused_particles), "status": "Planned"},
        {"tool": "Tone.js", "cue": "offline SFX stem synced within +-1 frame to visual events", "scene": "All 16:9 + 9:16 masters", "asset_id": "tonejs_sfx_stem.wav", "status": "Planned"},
    ],
    "landscape_3d_beats": [
        {"id": "3D-01", "time": "4.56s-10.50s", "cue": "Waiting for the right Monday", "object": "calendar", "driver": "Anime.js", "particles": "dust-motes"},
        {"id": "3D-02", "time": "97.56s-101.50s", "cue": "The syllabus was thrown in the trash", "object": "trash-can", "driver": "Rapier", "particles": "chalk-dust"},
        {"id": "3D-03", "time": "126.03s-134.91s", "cue": "sitting at a train station holding a ticket", "object": "pocket-watch", "driver": "Anime.js", "particles": "dust-motes"},
        {"id": "3D-04", "time": "200.43s-206.03s", "cue": "look in the mirror and face the terrifying possibility", "object": "mirror", "driver": "Anime.js", "particles": "shatter-shards"},
        {"id": "3D-05", "time": "245.94s-254.17s", "cue": "hidden payoff of helplessness... emotional shield", "object": "balance-scale", "driver": "Rapier", "particles": "chalk-dust"},
        {"id": "3D-06", "time": "295.46s-307.46s", "cue": "giant spotlight shining over our heads... they are not", "object": "streetlamp", "driver": "Anime.js", "particles": "dust-motes"},
        {"id": "3D-07", "time": "370.17s-376.68s", "cue": "The door to the cage has been unlocked the entire time", "object": "padlock+door", "driver": "Rapier+Anime.js", "particles": "gold-sparks"},
        {"id": "3D-08", "time": "435.75s-445.13s", "cue": "own your choices... steal the steering wheel back", "object": "key", "driver": "Rapier", "particles": "ink-splash"},
        {"id": "3D-09", "time": "480.79s-489.65s", "cue": "Let the pressure build inside of you... Pressure is the fuel", "object": "kettle", "driver": "Anime.js", "particles": "smoke-wisp"},
        {"id": "3D-10", "time": "541.21s-545.45s", "cue": "Put the phone in another room", "object": "smartphone", "driver": "Rapier", "particles": "chalk-dust"},
        {"id": "3D-11", "time": "606.96s-612.16s", "cue": "the person you have been waiting for is sitting in your chair right now", "object": "chair", "driver": "Anime.js", "particles": "gold-sparks"},
    ],
}
(PLAN_DIR / "episode_plan.json").write_text(json.dumps(episode_plan, indent=2))
print("ALL PLANNING FILES WRITTEN & VALIDATED SUCCESSFULLY!")
