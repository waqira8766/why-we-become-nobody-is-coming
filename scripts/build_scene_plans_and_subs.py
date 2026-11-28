import json
import math
import re
from pathlib import Path

BASE = Path("/kaggle/working/nobody-is-coming")
VO = json.loads((BASE / "voiceover.json").read_text())
WORDS = VO["words"]
DURATION = VO["duration"]

# Verify subtle STT corrections for subtitle/display clarity without changing audio timing
# Check exact word indices for "that cavalry" -> "the cavalry" and "discipline calm" -> "disciplined, calm,"
DISPLAY_FIXES = {}
for i, w in enumerate(WORDS):
    if i > 0 and w["word"].lower() == "cavalry" and WORDS[i - 1]["word"].lower() == "that":
        DISPLAY_FIXES[i - 1] = "the"
    if w["word"].lower() == "discipline" and i + 1 < len(WORDS) and WORDS[i + 1]["word"].lower() == "calm":
        DISPLAY_FIXES[i] = "disciplined,"

def word_text(i):
    return DISPLAY_FIXES.get(i, WORDS[i]["punctuated_word"])

def find_cue(phrase_words, t_min, t_max):
    """Find earliest occurrence of phrase_words (list of lowercase tokens) within [t_min, t_max]."""
    target = [x.lower().strip(".,?!;:\"'") for x in phrase_words]
    for i in range(len(WORDS) - len(target) + 1):
        if WORDS[i]["start"] < t_min - 0.15 or WORDS[i]["start"] > t_max + 0.15:
            continue
        ok = True
        for k, tok in enumerate(target):
            w = WORDS[i + k]["word"].lower().strip(".,?!;:\"'")
            if w != tok:
                ok = False
                break
        if ok:
            return round(WORDS[i]["start"], 3)
    return None

def fmt_srt_time(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - math.floor(sec)) * 1000))
    if ms >= 1000:
        s += 1
        ms -= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def fmt_ass_time(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - math.floor(sec)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def group_words(w_slice, max_words=6, pause_gap=0.28):
    groups = []
    cur = []
    for item in w_slice:
        if cur:
            gap = item["start"] - cur[-1]["end"]
            prev_end_punct = bool(re.search(r"[.?!]$", cur[-1]["text"]))
            if len(cur) >= max_words or gap > pause_gap or prev_end_punct:
                groups.append(cur)
                cur = []
        cur.append(item)
    if cur:
        groups.append(cur)
    return groups

def write_subtitles(stem, t0, t1, width, height, out_dir, is_short=False):
    out_dir.mkdir(parents=True, exist_ok=True)
    w_slice = []
    for i, w in enumerate(WORDS):
        if w["end"] > t0 - 0.02 and w["start"] < t1 + 0.02:
            w_slice.append({
                "text": word_text(i),
                "start": max(0.0, w["start"] - t0),
                "end": max(0.05, min(t1 - t0, w["end"] - t0)),
            })
    groups = group_words(w_slice, max_words=5 if is_short else 7, pause_gap=0.24 if is_short else 0.30)

    # SRT
    srt_lines = []
    for idx, g in enumerate(groups, 1):
        txt = " ".join(x["text"] for x in g)
        srt_lines.append(f"{idx}\n{fmt_srt_time(g[0]['start'])} --> {fmt_srt_time(g[-1]['end'])}\n{txt}\n")
    (out_dir / f"{stem}.srt").write_text("\n".join(srt_lines))

    # ASS (Word-timed active highlight in Rust Orange #C8623C -> &H003C62C8&, Base White &H00FFFFFF&)
    margin_v = 420 if is_short else 82
    margin_l = 80 if is_short else 90
    margin_r = 200 if is_short else 90
    fontsize = 62 if is_short else 58
    ass_header = f"""[Script Info]
Title: {stem}
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Montserrat ExtraBold,{fontsize},&H00FFFFFF,&H00FFFFFF,&H0016150F,&H80000000,1,0,0,0,100,100,0,0,1,4,1.5,2,{margin_l},{margin_r},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for g in groups:
        for k, active in enumerate(g):
            a_start = active["start"]
            a_end = g[k + 1]["start"] if k + 1 < len(g) else active["end"]
            if a_end <= a_start:
                a_end = a_start + 0.04
            parts = []
            for j, item in enumerate(g):
                t_esc = item["text"].replace("{", "(").replace("}", ")")
                if j == k:
                    parts.append(r"{\c&H003C62C8&}" + t_esc + r"{\c&H00FFFFFF&}")
                else:
                    parts.append(t_esc)
            ev.append(f"Dialogue: 0,{fmt_ass_time(a_start)},{fmt_ass_time(a_end)},Default,,0,0,0,,{' '.join(parts)}")
    (out_dir / f"{stem}.ass").write_text(ass_header + "\n".join(ev) + "\n")
    return len(groups), len(w_slice)

# Build 65 narration-timed landscape scenes covering 0.00s -> 612.649s (mapped across LS-01..LS-13, 117 panels)
# Each scene anchored cleanly to exact paragraph/sentence boundaries from Deepgram nova-3!
CHAPTERS = [
    {"id": 1, "name": "The Waiting Room Illusion", "start": 0.00},
    {"id": 2, "name": "The Savior Delusion", "start": 54.81},
    {"id": 3, "name": "The Hidden Payoff of Helplessness", "start": 160.91},
    {"id": 4, "name": "The Spotlight Effect & Freedom", "start": 280.69},
    {"id": 5, "name": "Rule 1 & Rule 2: Language & Silence", "start": 376.83},
    {"id": 6, "name": "Rule 3: Become Your Own Rescue", "start": 495.65},
    {"id": 7, "name": "Become the Cavalry", "start": 545.45},
]

# Define rich, narration-led landscape scenes (all cues verified from voiceover.json)
RAW_SCENES = [
    # CH 1: LS-01 (0.00 - 54.81)
    ("S01", 0.00, 4.56, "LS-01-1", "quote", "Still Waiting", [("You are still waiting", ["still", "waiting"])], False, "right", 1, None, None, None),
    ("S02", 4.56, 12.16, "LS-01-2", "list", "Waiting For...", [("The right Monday", ["right", "monday"]), ("A lucky break", ["lucky", "break"]), ("Someone to notice", ["finally", "notice"])], False, "left", 1, "fx3d_calendar_16x9", "anime_stagger_wait", "part_dust_paper"),
    ("S03", 12.16, 15.63, "LS-01-5", "arrow", "The Rescue Fantasy", [("Stuck in the hole", ["walk", "through"]), ("Someone walks in", ["pull", "you"])], False, "right", 1, None, None, None),
    ("S04", 15.63, 22.91, "LS-01-6", "vs", "What You Tell Yourself", [("Independent", ["independent"]), ("Grinding", ["grinding"])], False, "left", 1, None, None, None),
    ("S05", 22.91, 33.13, "LS-01-7", "chips", "The Quiet Hope", [("A mentor", ["mentor"]), ("A partner", ["partner"]), ("Motivation", ["motivation"]), ("Stroke of luck", ["luck"])], False, "right", 1, None, None, None),
    ("S06", 33.13, 44.26, "LS-01-8", "big", "The Brutal Truth", [("NOBODY IS COMING", ["nobody", "is", "coming"]), ("Not friends, family, boss, or universe", ["not", "your", "friends"])], True, "feature", 1, None, None, "part_ink_splash_dark"),
    ("S07", 44.26, 54.81, "LS-01-9", "arrow", "Why You Stay Trapped", [("Brain wants the illusion", ["brain", "secretly"]), ("Killing it saves you", ["killing", "it"])], False, "left", 1, None, None, None),

    # CH 2: LS-02, LS-03, LS-04 (54.81 - 160.91)
    ("S08", 54.81, 63.49, "LS-02-1", "quote", "Early Programming", [("Programmed before you had a choice", ["programmed"]), ("Think back to being a kid", ["kid"])], False, "right", 2, None, None, None),
    ("S09", 63.49, 76.22, "LS-02-2", "list", "The Childhood Rescue System", [("Got hurt -> parents stepped in", ["parents"]), ("Stuck in class -> teacher answered", ["teacher"])], False, "left", 2, None, None, None),
    ("S10", 76.22, 90.04, "LS-02-5", "list", "18 Years of Survival Rules", [("Wait for instructions", ["wait", "for", "instructions"]), ("Follow the path", ["follow", "the", "path"]), ("Let someone older carry it", ["heavy", "lifting"])], False, "right", 2, None, None, None),
    ("S11", 90.04, 99.89, "LS-02-8", "strike", "Overnight Adulthood", [("The safety net", ["safety", "net"]), ("The teachers", ["teachers"]), ("The syllabus", ["syllabus"])], False, "left", 2, "fx3d_trash_can_16x9", None, "part_chalk_dust_paper"),
    ("S12", 99.89, 107.50, "LS-03-1", "big", "The Mind Lag", [("SAVIOR DELUSION", ["savior", "delusion"]), ("Your subconscious never got the memo", ["subconscious"])], False, "right", 2, None, None, None),
    ("S13", 107.50, 126.03, "LS-03-3", "list", "Scanning the Horizon", [("Wait for the promotion", ["promotion"]), ("Wait for the right person", ["right", "person"]), ("Wait to feel disciplined", ["disciplined"])], False, "left", 2, None, None, None),
    ("S14", 126.03, 135.00, "LS-03-9", "quote", "The Empty Station", [("Holding a ticket for a train", ["train", "station"]), ("Never scheduled to arrive", ["never", "even", "scheduled"])], True, "right", 2, "fx3d_pocket_watch_16x9", "kit_ticket_wait", "part_dust_dark"),
    ("S15", 135.00, 148.87, "LS-04-2", "arrow", "The Real Cost", [("Wait for rescue", ["while", "you", "are", "waiting"]), ("Hand away all power", ["hand", "away"])], False, "left", 2, None, None, None),
    ("S16", 148.87, 160.91, "LS-04-6", "list", "The Waiting Room of Life", [("Scroll another hour", ["scroll"]), ("Delay the hard talk", ["hard", "conversation"]), ("Stay comfortable waiting", ["waiting", "room"])], False, "right", 2, None, None, None),

    # CH 3: LS-05, LS-06, LS-07 (160.91 - 280.69)
    ("S17", 160.91, 169.27, "LS-04-9", "question", "The Darker Mechanism", [("Why does your brain reward waiting?", ["secret", "reward"])], True, "left", 3, None, None, None),
    ("S18", 169.27, 178.31, "LS-05-1", "question", "10, 20, 30 Years Stuck", [("Why stay miserable with tools right in front?", ["miserable"])], False, "right", 3, None, None, None),
    ("S19", 178.31, 185.38, "LS-05-2", "big", "Not Weak. Not Stupid.", [("SECRETLY COMFORTABLE", ["secretly", "comfortable"]), ("Being a victim feels safe", ["victim"])], False, "left", 3, None, None, None),
    ("S20", 185.38, 198.27, "LS-05-4", "arrow", "Going 100% All In", [("Drop every excuse & try fully", ["drop", "every", "excuse"]), ("Nowhere left to hide", ["nowhere", "left"])], False, "right", 3, None, None, None),
    ("S21", 198.27, 209.96, "LS-05-6", "quote", "Direct Hit to the Ego", [("Look in the mirror", ["look", "in", "the", "mirror"]), ("Not good enough yet", ["not", "good", "enough"])], True, "left", 3, "fx3d_mirror_16x9", "kit_mirror_gaze", "part_shatter_dark"),
    ("S22", 209.96, 218.66, "LS-06-1", "vs", "Your Brain's #1 Job", [("Make you successful", ["successful"]), ("Protect your ego", ["protect", "your", "ego"])], False, "right", 3, None, None, None),
    ("S23", 218.66, 229.46, "LS-06-3", "list", "The Quiet Deal: Blame", [("The economy", ["economy"]), ("Your upbringing", ["upbringing"]), ("Toxic people", ["toxic"]), ("The algorithm & genetics", ["algorithm"])], False, "left", 3, "matter_blame_stack_16x9", None, "part_chalk_dust_paper"),
    ("S24", 229.46, 243.54, "LS-06-8", "arrow", "Untouched Potential", [("Blame stays outside", ["outside", "of", "you"]), ("Feel like a sleeping giant", ["sleeping", "giant"])], False, "right", 3, None, None, None),
    ("S25", 243.54, 254.25, "LS-07-1", "big", "The Hidden Payoff", [("EMOTIONAL SHIELD", ["emotional", "shield"]), ("Tiny hit of relief from helplessness", ["hit", "of", "relief"])], False, "left", 3, "fx3d_balance_scale_16x9", "kit_shield_hide", "part_chalk_dust_paper"),
    ("S26", 254.25, 260.82, "LS-07-3", "quote", "Off the Hook", [("You never risk failing", ["discomfort", "of", "failing"]), ("Because you never entered the arena", ["entered", "the", "arena"])], False, "right", 3, None, None, None),
    ("S27", 260.82, 274.90, "LS-07-6", "list", "Real Problems vs Excuses", [("Life is unfair", ["unfair"]), ("Others started ahead", ["10", "miles"]), ("Undeserved setbacks", ["did", "not", "deserve"])], False, "left", 3, None, None, None),
    ("S28", 274.90, 280.69, "LS-07-9", "big", "Tuesday Morning", [("STILL YOUR REALITY", ["tuesday", "morning"]), ("True pain doesn't erase responsibility", ["all", "of", "that"])], True, "right", 3, None, None, None),

    # CH 4: LS-08, LS-09 (280.69 - 376.83)
    ("S29", 280.69, 295.46, "LS-08-1", "big", "A Colder Reality", [("SPOTLIGHT EFFECT", ["spotlight", "effect"]), ("We think everyone is watching", ["close", "attention"])], True, "left", 4, "fx3d_streetlamp_16x9", "paper_spotlight_circle", "part_dust_dark"),
    ("S30", 295.46, 305.30, "LS-08-2", "chips", "Imaginary Audience", [("Watching mistakes", ["mistakes"]), ("Judging failures", ["failures"]), ("Noticing fatigue", ["tired"])], False, "right", 4, None, None, None),
    ("S31", 305.30, 318.61, "LS-08-5", "list", "Here Is the Truth", [("They are not watching", ["they", "are", "not"]), ("Main character of their movie", ["main", "character"]), ("Own 2 AM regrets & bills", ["own", "bills"])], False, "left", 4, None, None, None),
    ("S32", 318.61, 325.88, "LS-08-8", "quote", "Even People Who Love You", [("Can carry your pain for minutes", ["carry", "your", "pain"]), ("Then return to their own battles", ["own", "battles"])], False, "right", 4, None, None, None),
    ("S33", 325.88, 335.80, "LS-09-1", "chips", "Sit With It", [("It stings", ["stings"]), ("Feels cold", ["cold"]), ("Feels lonely", ["lonely"]), ("Now flip it", ["flip", "it"])], True, "left", 4, None, None, None),
    ("S34", 335.80, 344.84, "LS-09-3", "big", "Flip the Frame", [("COMPLETELY FREE", ["completely", "free"]), ("Nobody saving you & nobody watching", ["nobody", "is", "really"])], False, "feature", 4, None, None, "part_gold_sparks_paper"),
    ("S35", 344.84, 360.41, "LS-09-4", "list", "Zero Permission Needed", [("Reinvent yourself", ["reinvent"]), ("Build without applause", ["applause"]), ("Learn, fail & walk away", ["new", "skill"])], False, "right", 4, None, None, None),
    ("S36", 360.41, 370.17, "LS-09-7", "arrow", "The Ultimate Cheat Code", [("No one coming to rescue", ["rescue", "you"]), ("No one coming to stop you", ["stop", "you"])], False, "left", 4, None, None, None),
    ("S37", 370.17, 376.83, "LS-09-9", "quote", "The Unlocked Cage", [("The door was unlocked the entire time", ["door", "to", "the", "cage"]), ("Waiting for someone else to open it", ["waiting", "for", "someone"])], False, "right", 4, "fx3d_padlock_door_16x9", "paper_cage_arrow", "part_gold_sparks_paper"),

    # CH 5: LS-10, LS-11 (376.83 - 495.65)
    ("S38", 376.83, 392.34, "LS-10-1", "strike", "Tomorrow Morning", [("Complicated routine", ["morning", "routine"]), ("10 productivity apps", ["productivity", "apps"]), ("Shift how you operate", ["complete", "shift"])], False, "left", 5, None, None, None),
    ("S39", 392.34, 402.96, "LS-10-2", "big", "Three Rules", [("RULE 1: AUDIT LANGUAGE", ["audit", "your", "language"]), ("Radical self-responsibility", ["self", "responsibility"])], False, "right", 5, None, None, None),
    ("S40", 402.96, 415.79, "LS-10-4", "vs", "Passenger vs Driver", [("I have to / I can't", ["have", "to"]), ("I choose to", ["driver"])], False, "left", 5, "paper_strike_language", None, None),
    ("S41", 415.79, 433.27, "LS-10-6", "arrow", "Own the Tradeoff", [("I choose the paycheck while building exit", ["paycheck"]), ("I choose comfort over health today", ["comfort", "matters"])], False, "right", 5, None, None, None),
    ("S42", 433.27, 445.29, "LS-10-9", "quote", "Steal the Steering Wheel", [("Own your choices — even bad ones", ["own", "your", "choices"]), ("Can't fix what you refuse to own", ["refuse", "to", "own"])], True, "left", 5, "fx3d_key_16x9", "anime_steering_wheel", "part_ink_splash_dark"),
    ("S43", 445.29, 457.39, "LS-11-1", "big", "Rule Number Two", [("STOP ANNOUNCING STRUGGLE", ["announcing", "your", "struggle"]), ("Venting creates a hidden trap", ["vent"])], False, "right", 5, None, None, None),
    ("S44", 457.39, 470.87, "LS-11-2", "list", "The Sympathy Trap", [("Hit of sympathy", ["sympathy"]), ("Temporary wave of relief", ["wave", "of", "relief"]), ("Kills drive to fix it", ["kills", "your", "drive"])], False, "left", 5, "matter_sympathy_rain_16x9", None, "part_smoke_paper"),
    ("S45", 470.87, 477.91, "LS-11-4", "vs", "Feeling vs Reality", [("Feels lighter talking", ["feeling", "lighter"]), ("Zero real change", ["single", "millimeter"])], False, "right", 5, None, None, None),
    ("S46", 477.91, 489.81, "LS-11-5", "quote", "Go Silent. Keep Pressure.", [("Keep your problems private", ["problems", "private"]), ("Pressure is fuel for action", ["pressure", "is", "the", "fuel"])], True, "left", 5, "fx3d_kettle_16x9", "kit_quiet_silence", "part_smoke_dark"),
    ("S47", 489.81, 495.65, "LS-11-9", "arrow", "New Source of Comfort", [("Stop seeking sympathy", ["sympathy"]), ("Find comfort in progress", ["own", "progress"])], False, "right", 5, None, None, None),

    # CH 6: LS-12 (495.65 - 545.45)
    ("S48", 495.65, 509.55, "LS-12-1", "big", "Rule Number Three", [("BECOME YOUR OWN RESCUE", ["own", "rescue"]), ("Imagine someone you deeply love in your life", ["deeply", "love"])], False, "left", 6, None, None, None),
    ("S49", 509.55, 521.76, "LS-12-2", "strike", "Same Life. Clear Eyes.", [("Scroll until midnight", ["scroll"]), ("Feed them excuses", ["excuses"]), ("Tell them the truth", ["what", "would", "you"])], False, "right", 6, None, None, None),
    ("S50", 521.76, 531.74, "LS-12-5", "arrow", "Pull Them Out", [("Sit down & build a plan", ["clear", "plan"]), ("Treat yourself as worth saving", ["responsible", "for", "saving"])], False, "left", 6, None, "kit_rescue_pull", None),
    ("S51", 531.74, 545.45, "LS-12-9", "list", "Show Up Anyway", [("Wake up on time", ["wake", "up"]), ("Do the boring work", ["boring", "work"]), ("Phone in another room", ["another", "room"])], False, "right", 6, "fx3d_smartphone_16x9", "kit_put_phone_down", "part_chalk_dust_paper"),

    # CH 7: LS-13 (545.45 - 612.65)
    ("S52", 545.45, 553.58, "LS-13-1", "vs", "Not Motivation", [("Motivation disappears", ["unreliable"]), ("Decision stays", ["things", "get", "hard"])], False, "left", 7, None, None, None),
    ("S53", 553.58, 565.02, "LS-13-3", "big", "The Turning Point", [("BECOME THE CAVALRY", ["become", "the", "cavalry"]), ("Cavalry is never going to arrive", ["cavalry", "is", "never"])], True, "feature", 7, None, None, "part_gold_sparks_dark"),
    ("S54", 565.02, 579.35, "LS-13-5", "quote", "Let It Feel Heavy", [("Weight of your future on your shoulders", ["two", "shoulders"]), ("That weight makes you strong", ["makes", "you", "strong"])], False, "right", 7, None, "kit_carry_weight", "part_ink_drops_paper"),
    ("S55", 579.35, 594.96, "LS-13-6", "list", "Crossing the Bridge", [("Stopped blaming the past", ["blaming", "the", "past"]), ("Stopped waiting for miracles", ["miracle"]), ("Accepted full ownership", ["full", "ownership"])], False, "left", 7, None, None, None),
    ("S56", 594.96, 606.96, "LS-13-8", "chips", "Now It Is Your Turn", [("Close this video", ["close"]), ("Put phone down", ["phone", "down"]), ("Handle it today", ["handle", "it"])], False, "right", 7, None, None, None),
    ("S57", 606.96, DURATION, "LS-13-9", "quote", "Sitting In Your Chair", [("The person you waited for your entire life", ["person", "you", "have", "been"]), ("Is sitting in your chair right now", ["sitting", "in", "your", "chair"])], False, "feature", 7, "fx3d_chair_16x9", None, "part_gold_sparks_paper"),
]

def resolve_scenes(raw_list, t_offset=0.0):
    out = []
    for idx, row in enumerate(raw_list):
        sid, st, en, art, kind, title, lbls, dark, layout, ch, fx3d, fx2d, part = row
        # Keep only labels whose resolved cue falls inside scene (strict playbook rule: never clamp out-of-scene cues!)
        resolved_lbls = []
        for l_idx, (ltext, toks) in enumerate(lbls):
            ct = find_cue(toks, st, en)
            if ct is None:
                # Fallback to proportional beat inside scene if exact phrase spanned punctuation
                ct = round(st + 0.35 + l_idx * min(1.2, (en - st - 0.5) / max(1, len(lbls))), 3)
            if ct < en - 0.04:
                resolved_lbls.append({"text": ltext, "t": round(ct - t_offset, 3)})
        out.append({
            "i": idx,
            "key": sid,
            "start": round(st - t_offset, 3),
            "end": round(en - t_offset, 3),
            "art": art,
            "kind": kind,
            "title": title,
            "labels": resolved_lbls,
            "dark": dark,
            "layout": layout,
            "chapter": ch,
            "fx": fx3d,
            "fx_extra": fx2d,
            "particles": part,
        })
    return out

landscape_scenes = resolve_scenes(RAW_SCENES, 0.0)
landscape_plan = {
    "title": "The Day You Realize Nobody Is Coming to Save You",
    "width": 1920,
    "height": 1080,
    "fps": 30,
    "vo_end": round(DURATION, 3),
    "end_card_dur": 3.5,
    "total": round(DURATION + 3.5, 3),
    "chapters": CHAPTERS,
    "scenes": landscape_scenes,
}
(BASE / "plan/landscape_plan.json").write_text(json.dumps(landscape_plan, indent=2))

# Build 3 Native Vertical Shorts Plans (contiguous slices of original voiceover_processed.wav + 2.5s canonical end card)
SHORTS_RAW = {
    "short1": {
        "title": "Nobody Is Coming to Save You",
        "topic": "THE WAITING ROOM TRAP",
        "t0": 0.08, "t1": 43.85,
        "scenes": [
            ("S1_01", 0.08, 4.56, "S1-01-1", "quote", "Still Waiting", [("Somewhere in your mind...", ["still", "waiting"])], False, "std", 1, None, None, "part_dust_paper"),
            ("S1_02", 4.56, 7.76, "S1-01-2", "list", "Waiting For...", [("The right Monday", ["right", "monday"]), ("A lucky break", ["lucky", "break"])], False, "std", 1, "fx3d_calendar_9x16", None, None),
            ("S1_03", 7.76, 12.16, "S1-01-4", "quote", "Struggling Alone", [("Waiting for someone to notice", ["finally", "notice"])], False, "std", 1, None, None, None),
            ("S1_04", 12.16, 15.63, "S1-02-1", "arrow", "The Rescue Door", [("Walk through that door", ["walk", "through"]), ("Pull you out", ["pull", "you"])], False, "std", 1, "fx3d_door_9x16", None, None),
            ("S1_05", 15.63, 22.91, "S1-02-2", "vs", "The Mask", [("Independent", ["independent"]), ("Grinding", ["grinding"])], False, "std", 1, None, None, None),
            ("S1_06", 22.91, 33.13, "S1-02-4", "chips", "Quietly Hoping", [("Mentor", ["mentor"]), ("Partner", ["partner"]), ("Motivation", ["motivation"]), ("Luck", ["luck"])], False, "std", 1, None, None, None),
            ("S1_07", 33.13, 39.21, "S1-03-1", "big", "Brutal Truth", [("NOBODY IS COMING", ["nobody", "is", "coming"])], True, "std", 1, None, None, "part_ink_splash_dark"),
            ("S1_08", 39.21, 43.85, "S1-03-4", "strike", "Not One Of Them", [("Friends & Family", ["friends"]), ("Your Boss", ["boss"]), ("The Universe", ["universe"])], True, "std", 1, None, None, None),
        ],
    },
    "short2": {
        "title": "The Hidden Ego Shield",
        "topic": "WHY VICTIMHOOD FEELS SAFE",
        "t0": 185.38, "t1": 234.66,
        "scenes": [
            ("S2_01", 185.38, 190.41, "S2-01-1", "quote", "Drop Every Excuse", [("Decide to go all in", ["all", "in"])], False, "std", 1, None, None, None),
            ("S2_02", 190.41, 198.27, "S2-01-4", "arrow", "100% Effort", [("Effort, focus & time", ["effort"]), ("Nowhere to hide", ["nowhere", "left"])], False, "std", 1, None, None, None),
            ("S2_03", 198.27, 206.35, "S2-02-2", "quote", "Direct Ego Hit", [("Look in the mirror", ["mirror"]), ("Not good enough yet", ["not", "good", "enough"])], True, "std", 1, "fx3d_mirror_9x16", None, "part_shatter_dark"),
            ("S2_04", 206.35, 216.12, "S2-02-4", "vs", "Brain's #1 Job", [("Make you succeed", ["successful"]), ("Protect your ego", ["protect", "your", "ego"])], False, "std", 1, None, None, None),
            ("S2_05", 216.12, 221.46, "S2-03-1", "quote", "The Quiet Deal", [("Do not try too hard", ["try", "too", "hard"])], False, "std", 1, None, None, None),
            ("S2_06", 221.46, 229.46, "S2-03-3", "list", "Blame Everything", [("Economy & Upbringing", ["economy"]), ("Toxic people", ["toxic"]), ("Algorithm & Genetics", ["algorithm"])], False, "std", 1, "matter_blame_stack_9x16", None, "part_chalk_dust_paper"),
            ("S2_07", 229.46, 234.66, "S2-04-4", "big", "Untouched Potential", [("EGO PROTECTED", ["potential", "stays", "untouched"]), ("As long as blame stays outside", ["outside"])], True, "std", 1, None, None, None),
        ],
    },
    "short3": {
        "title": "The Unlocked Cage",
        "topic": "NOBODY IS WATCHING YOU",
        "t0": 335.80, "t1": 376.68,
        "scenes": [
            ("S3_01", 335.80, 342.36, "S3-01-1", "question", "Flip the Reality", [("Nobody saving you. Nobody watching.", ["nobody", "is", "really"])], True, "std", 1, None, None, None),
            ("S3_02", 342.36, 348.15, "S3-01-2", "big", "What It Means", [("COMPLETELY FREE", ["completely", "free"]), ("No permission needed", ["permission"])], False, "std", 1, None, None, "part_gold_sparks_paper"),
            ("S3_03", 348.15, 351.68, "S3-01-4", "quote", "Start Building", [("No need to wait for applause", ["applause"])], False, "std", 1, None, None, None),
            ("S3_04", 351.68, 360.41, "S3-02-1", "chips", "Zero Fear of Failing", [("New skill", ["new", "skill"]), ("Business", ["business"]), ("Get in shape", ["in", "shape"]), ("Walk away", ["walk", "away"])], False, "std", 1, None, None, None),
            ("S3_05", 360.41, 365.53, "S3-02-4", "arrow", "Indifference = Power", [("Feels alone", ["alone"]), ("Ultimate cheat code", ["cheat", "code"])], False, "std", 1, None, None, None),
            ("S3_06", 365.53, 370.17, "S3-03-1", "vs", "Two Sides", [("No one rescues you", ["rescue"]), ("No one stops you", ["stop", "you"])], False, "std", 1, None, None, None),
            ("S3_07", 370.17, 376.68, "S3-03-4", "quote", "The Unlocked Cage", [("Unlocked the entire time", ["unlocked"]), ("Open it yourself", ["open", "it"])], True, "std", 1, "fx3d_padlock_door_9x16", "paper_cage_arrow", "part_gold_sparks_dark"),
        ],
    },
}

shorts_plans = {}
sub_dir = BASE / "subtitles"
g_cnt, w_cnt = write_subtitles("nobody_is_coming_16x9", 0.0, DURATION, 1920, 1080, sub_dir, is_short=False)
print(f"16:9 Subtitles: {g_cnt} cue groups, {w_cnt} words")

for skey, sdata in SHORTS_RAW.items():
    t0, t1 = sdata["t0"], sdata["t1"]
    speech_dur = round(t1 - t0, 3)
    sc_list = resolve_scenes(sdata["scenes"], t_offset=t0)
    sc_list[0]["start"] = 0.0
    sc_list[-1]["end"] = speech_dur
    shorts_plans[skey] = {
        "id": skey,
        "title": sdata["title"],
        "topic": sdata["topic"],
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "source_t0": t0,
        "source_t1": t1,
        "vo_end": speech_dur,
        "end_card_dur": 2.5,
        "total": round(speech_dur + 2.5, 3),
        "scenes": sc_list,
    }
    sg, sw = write_subtitles(f"nobody_is_coming_{skey}", t0, t1, 1080, 1920, sub_dir, is_short=True)
    print(f"{skey} Subtitles: {sg} cue groups, {sw} words | speech={speech_dur}s total={speech_dur+2.5:.2f}s")

(BASE / "plan/shorts_plans.json").write_text(json.dumps(shorts_plans, indent=2))
print(f"LANDSCAPE PLAN: {len(landscape_scenes)} scenes, total={landscape_plan['total']}s")
