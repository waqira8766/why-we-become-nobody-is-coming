# Bundle 2 — Animation Kit Images (Reuse Audit First, Missing Only)

## 1. Audited Reused Assets (DO NOT GENERATE — Already Verified on Disk)

### Category Status
- **Effect Materials (`textures-motion-fx` + `tsParticles`):** **FULLY COVERED** (14 V1 cutouts + 7 FX v2.4 tsParticles presets). **0 sheets requested.**
- **3D Objects (`FX Asset Library v2.4`, Three.js + Rapier):** **FULLY COVERED** (12 verified v2.4 models covering 11 landscape + 5 Short 3D beats). **0 new models or reference sheets requested.**
- **2D Physics Objects (`FX Asset Library v2.4`, Matter.js):** **COVERED** (15 verified v2.4 2D physics props) + 6 missing script-specific metaphor props in `KIT-PROP-01`.
- **Character Actions (`WWB-Transparent-Asset-Library-v1`):** 20 V1 poses reused; 9 missing script-specific action poses requested in `KIT-CHAR-01`.

### Exact Reused Asset IDs
- **V1 Character Poses (20):** `wwb-v1-character-poses-004-overwhelmed-crouch`, `wwb-v1-character-poses-005-reach-up`, `wwb-v1-character-poses-006-seated-lean-back`, `wwb-v1-character-poses-007-exhausted-bend`, `wwb-v1-character-poses-010-shrug`, `wwb-v1-character-poses-011-confused`, `wwb-v1-character-poses-012-walk-right`, `wwb-v1-character-poses-013-run-right`, `wwb-v1-character-poses-015-seated-knees-up`, `wwb-v1-character-poses-016-meditate`, `wwb-v1-character-poses-018-sad-slump`, `wwb-v1-character-poses-019-hands-on-hips`, `wwb-v1-character-poses-020-arms-crossed`, `wwb-v1-character-poses-021-facepalm`, `wwb-v1-character-poses-024-cold-self-hug`, `wwb-v1-character-poses-025-throw-object`, `wwb-v1-character-poses-028-dejected-stand`, `wwb-v1-character-poses-032-look-up`, `wwb-v1-character-poses-033-sit-on-edge`, `wwb-v1-character-poses-034-arms-out`
- **V1 Architecture, Props & Emotion Cutouts (23):** `wwb-v1-architecture-pathways-003-doorway-square`, `wwb-v1-architecture-pathways-013-doorway-door-open`, `wwb-v1-architecture-pathways-014-doorway-wide-open`, `wwb-v1-architecture-pathways-015-doorway-door-closed`, `wwb-v1-architecture-pathways-036-bridge-arched`, `wwb-v1-architecture-pathways-039-door-swing`, `wwb-v1-architecture-pathways-041-stairs-wide-rust`, `wwb-v1-environment-boundaries-001-door-closed`, `wwb-v1-environment-boundaries-002-door-ajar`, `wwb-v1-environment-boundaries-011-chair-wood`, `wwb-v1-environment-boundaries-012-chair-office`, `wwb-v1-environment-boundaries-014-bench-long`, `wwb-v1-environment-boundaries-016-phone-a`, `wwb-v1-environment-boundaries-027-notebook-closed`, `wwb-v1-environment-boundaries-039-barricade`, `wwb-v1-emotions-connections-001-speech-empty`, `wwb-v1-emotions-connections-002-thought-empty`, `wwb-v1-emotions-connections-003-speech-shout`, `wwb-v1-emotions-connections-024-hands-disconnect`, `wwb-v1-emotions-connections-027-chain-break-rust`, `wwb-v1-emotions-connections-030-rope-break`, `wwb-v1-emotions-connections-034-ripple-center`, `wwb-v1-emotions-connections-054-hub-network`
- **V1 Effect Materials (14 — FULLY COVERED):** `wwb-v1-textures-motion-fx-001-brush-black-01`, `wwb-v1-textures-motion-fx-002-brush-rust-01`, `wwb-v1-textures-motion-fx-005-brush-rust-diagonal`, `wwb-v1-textures-motion-fx-008-ink-bloom-01`, `wwb-v1-textures-motion-fx-010-ink-bloom-03`, `wwb-v1-textures-motion-fx-013-splatter-field-mixed`, `wwb-v1-textures-motion-fx-014-torn-edge-black-01`, `wwb-v1-textures-motion-fx-016-torn-edge-rust`, `wwb-v1-textures-motion-fx-018-dust-cloud-01`, `wwb-v1-textures-motion-fx-022-speed-lines-black`, `wwb-v1-textures-motion-fx-023-impact-burst-large`, `wwb-v1-textures-motion-fx-025-speed-impact-rust`, `wwb-v1-textures-motion-fx-028-smoke-cloud-large`, `wwb-v1-textures-motion-fx-029-swoosh-rust-crescent`
- **FX v2.4 3D Objects (12 — FULLY COVERED):** `calendar`, `trash-can`, `pocket-watch`, `mirror`, `balance-scale`, `streetlamp`, `padlock`, `door`, `key`, `kettle`, `smartphone`, `chair`
- **FX v2.4 2D Matter.js Objects (15):** `box2d`, `card2d`, `anchor2d`, `chain2d`, `lock2d`, `unlock2d`, `chat-bubble2d`, `notification2d`, `heart-sym2d`, `battery2d`, `phone2d`, `calendar2d`, `key2d`, `door2d`, `bridge2d`
- **FX v2.4 tsParticles Presets (7 — FULLY COVERED):** `dust-motes`, `ink-splash`, `chalk-dust`, `smoke-wisp`, `shatter-shards`, `gold-sparks`, `ink-drops`

## 2. Missing Animation Kit Prompts (2 Square Sheets Total — Shared Across 16:9 + All 3 Shorts)
### KIT-CHAR-01 — Missing Character Action Poses (9/9 cells occupied — shared across 16:9 + all 3 Shorts)
```txt
Format: 1:1 square isolated-asset sheet (2048x2048), exact 3x3 grid with generous wide clean gutters, uniform warm off-white paper (#F7F4EE) background, no text, no labels, no numbers, no ground shadows crossing cells. Style: Why We Become editorial ink doodle, thick charcoal outlines, rust-orange (#C8623C) lining accents. Character: canonical stickman (round white head, charcoal hoodie with rust collar trim, per stickman-reference-sheet.jpeg), consistent scale and proportions across all 9 cells, fully isolated non-overlapping silhouettes centered inside each cell. Cell 1 (R1C1): Seated profile holding small paper train ticket staring right. Cell 2 (R1C2): Crouching behind a small handheld rust-edged buckler shield held forward. Cell 3 (R1C3): Leaning forward gripping an invisible steering wheel firmly with both hands. Cell 4 (R2C1): Standing calm, one finger gently pressed to lips in quiet silence. Cell 5 (R2C2): Standing upright carrying a heavy stone weight balanced steadily across both shoulders. Cell 6 (R2C3): Bending forward firmly placing a smartphone down away from body. Cell 7 (R3C1): Reaching one hand forward pushing open a door/latch confidently. Cell 8 (R3C2): Standing profile gazing intently into an empty space directly ahead, hand raised slightly. Cell 9 (R3C3): Kneeling on one knee reaching both hands downward firmly to pull someone up.
```

| Cell | Asset ID | Script Beat / Use |
| --- | --- | --- |
| R1C1 | `kit-char-01-ticket-wait` | Ch 2 (126.03s) — sitting at train station holding ticket |
| R1C2 | `kit-char-02-shield-hide` | Ch 3 / Short 2 (245.94s) — helplessness as emotional shield |
| R1C3 | `kit-char-03-driver-steer` | Ch 5 (435.75s) — steal the steering wheel back from excuses |
| R2C1 | `kit-char-04-quiet-silence` | Ch 5 (477.91s) — Go silent. Keep your problems private |
| R2C2 | `kit-char-05-carry-weight` | Ch 7 (570.14s) — weight of your future rests on your shoulders |
| R2C3 | `kit-char-06-put-phone-down` | Ch 6 & Ch 7 (541.21s, 598.15s) — put the phone in another room / down |
| R3C1 | `kit-char-07-push-door-open` | Ch 4 / Short 3 (373.48s) — open the unlocked cage door yourself |
| R3C2 | `kit-char-08-mirror-gaze` | Ch 3 / Short 2 (200.43s) — look in the mirror |
| R3C3 | `kit-char-09-rescue-pull` | Ch 6 (521.76s) — pull them out of the mud / own rescue |

### KIT-PROP-01 — Missing Script-Specific Metaphor Props (6/9 cells occupied; R3C1–R3C3 EXPLICITLY EMPTY)
```txt
Format: 1:1 square isolated-asset sheet (2048x2048), exact 3x3 grid with generous wide clean gutters, uniform warm off-white paper (#F7F4EE) background, no text, no letters, no numbers, no shadows crossing cells. Style: Why We Become editorial ink doodle, thick charcoal ink outlines, subtle rust-orange (#C8623C) watercolor accents, crisp isolated silhouettes centered inside each occupied cell for clean alpha extraction. Cell 1 (R1C1): Isolated vintage notched paper train ticket stub with rust border accent. Cell 2 (R1C2): Isolated front-view round car steering wheel with charcoal rim and rust center hub. Cell 3 (R1C3): Isolated hand-drawn kite shield with a subtle rust crack down the middle. Cell 4 (R2C1): Isolated minimalist iron bar cage with its front latch door swung wide open. Cell 5 (R2C2): Isolated hanging overhead stage spotlight lamp housing with short cord. Cell 6 (R2C3): Isolated crumpled paper wad with faint notebook lines. Cell 7 (R3C1): COMPLETELY EMPTY plain warm paper #F7F4EE. Cell 8 (R3C2): COMPLETELY EMPTY plain warm paper #F7F4EE. Cell 9 (R3C3): COMPLETELY EMPTY plain warm paper #F7F4EE.
```

| Cell | Asset ID | Script Beat / Use |
| --- | --- | --- |
| R1C1 | `kit-prop-01-train-ticket` | Ch 2 (126.03s) — ticket for train never scheduled to arrive |
| R1C2 | `kit-prop-02-steering-wheel` | Ch 5 (435.75s) — Anime.js turn: steal steering wheel back |
| R1C3 | `kit-prop-03-cracked-shield` | Ch 3 / Short 2 (245.94s) — Matter.js/Anime.js emotional shield |
| R2C1 | `kit-prop-04-open-cage` | Ch 4 / Short 3 (370.17s) — unlocked cage door metaphor |
| R2C2 | `kit-prop-05-stage-spotlight` | Ch 4 (295.46s) — spotlight effect overhead cone switch-off |
| R2C3 | `kit-prop-06-crumpled-syllabus` | Ch 2 (97.56s) — Matter.js drop into trash-can |
| R3C1 | `UNUSED (EMPTY)` | Intentionally blank cell |
| R3C2 | `UNUSED (EMPTY)` | Intentionally blank cell |
| R3C3 | `UNUSED (EMPTY)` | Intentionally blank cell |

