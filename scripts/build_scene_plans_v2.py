import json
import math
import re
from pathlib import Path

BASE = Path("/kaggle/working/nobody-is-coming")
VO = json.loads((BASE / "voiceover.json").read_text())
WORDS = VO["words"]
DURATION = VO["duration"]

DISPLAY_FIXES = {}
for i, w in enumerate(WORDS):
    if i > 0 and w["word"].lower() == "cavalry" and WORDS[i - 1]["word"].lower() == "that":
        DISPLAY_FIXES[i - 1] = "the"
    if w["word"].lower() == "discipline" and i + 1 < len(WORDS) and WORDS[i + 1]["word"].lower() == "calm":
        DISPLAY_FIXES[i] = "disciplined,"

def word_text(i):
    return DISPLAY_FIXES.get(i, WORDS[i]["punctuated_word"])

def find_cue(phrase_words, t_min, t_max):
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

def build_caption_groups(t0, t1, max_words=6, pause_gap=0.28):
    w_slice = []
    for i, w in enumerate(WORDS):
        if w["end"] > t0 - 0.02 and w["start"] < t1 + 0.02:
            w_slice.append({
                "text": word_text(i),
                "start": round(max(0.0, w["start"] - t0), 3),
                "end": round(max(0.05, min(t1 - t0, w["end"] - t0)), 3),
            })
    groups = []
    cur = []
    for item in w_slice:
        if cur:
            gap = item["start"] - cur[-1]["end"]
            prev_end_punct = bool(re.search(r"[.?!]$", cur[-1]["text"]))
            if len(cur) >= max_words or gap > pause_gap or prev_end_punct:
                groups.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur})
                cur = []
        cur.append(item)
    if cur:
        groups.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur})
    return groups

CHAPTERS = [
    {"id": 1, "name": "The Waiting Room Illusion", "start": 0.00},
    {"id": 2, "name": "The Savior Delusion", "start": 54.81},
    {"id": 3, "name": "The Hidden Payoff of Helplessness", "start": 160.91},
    {"id": 4, "name": "The Spotlight Effect & Freedom", "start": 280.69},
    {"id": 5, "name": "Rule 1 & Rule 2: Language & Silence", "start": 376.83},
    {"id": 6, "name": "Rule 3: Become Your Own Rescue", "start": 495.65},
    {"id": 7, "name": "Become the Cavalry", "start": 545.45},
]

# 88 dynamic, narration-timed landscape scenes utilizing 88 distinct Flow panels + bespoke animated engines!
RAW_LANDSCAPE = [
    # CH 1 (LS-01-1..9)
    ("S01", 0.00, 4.56, "LS-01-1", "quote", "Still Waiting", [("Somewhere in the back of your mind...", ["back", "of", "your"]), ("You are still waiting", ["still", "waiting"])], False, "right", 1, None, None, "part_dust_paper"),
    ("S02", 4.56, 7.76, "LS-01-2", "list", "Waiting For...", [("The right Monday", ["right", "monday"]), ("A lucky break", ["lucky", "break"])], False, "left", 1, "fx3d_calendar_16x9", None, None),
    ("S03", 7.76, 12.16, "LS-01-4", "quote", "Hoping To Be Seen", [("Waiting for someone to notice", ["finally", "notice"]), ("How hard you are struggling", ["struggling"])], False, "right", 1, None, None, None),
    ("S04", 12.16, 15.63, "LS-01-5", "arrow", "The Rescue Door", [("Trapped in the hole", ["walk", "through"]), ("Someone pulls you out", ["pull", "you"])], False, "left", 1, None, None, None),
    ("S05", 15.63, 22.91, "LS-01-6", "vs", "What You Say Out Loud", [("I am independent", ["independent"]), ("I am grinding", ["grinding"])], False, "right", 1, None, None, None),
    ("S06", 22.91, 33.13, "LS-01-7", "chips", "The Quiet Voice", [("A mentor", ["mentor"]), ("A partner", ["partner"]), ("Motivation", ["motivation"]), ("Stroke of luck", ["luck"])], False, "left", 1, None, None, "part_dust_paper"),
    ("S07", 33.13, 39.21, "LS-01-8", "big", "The Brutal Truth", [("NOBODY IS COMING", ["nobody", "is", "coming"]), ("Most people die never accepting this", ["most", "people"])], True, "feature", 1, None, None, "part_ink_splash_dark"),
    ("S08", 39.21, 44.26, "LS-01-3", "strike", "Not One Of Them", [("Your friends & family", ["friends"]), ("Your boss", ["boss"]), ("The universe", ["universe"])], True, "right", 1, None, None, None),
    ("S09", 44.26, 54.81, "LS-01-9", "arrow", "Why You Stay Trapped", [("Brain wants this illusion", ["brain", "secretly"]), ("Killing it saves your life", ["killing", "it"])], False, "left", 1, None, None, None),

    # CH 2 (LS-02, LS-03, LS-04)
    ("S10", 54.81, 63.49, "LS-02-1", "quote", "Early Programming", [("Programmed before you had a choice", ["programmed"]), ("Think back to being a kid", ["kid"])], False, "right", 2, None, None, None),
    ("S11", 63.49, 70.78, "LS-02-2", "arrow", "Built To Rescue You", [("Something went wrong", ["went", "wrong"]), ("Your parents stepped in", ["parents"])], False, "left", 2, None, None, None),
    ("S12", 70.78, 76.22, "LS-02-3", "arrow", "School Reinforced It", [("Stuck on a problem", ["problem", "in", "school"]), ("Teacher gave the answer", ["teacher"])], False, "right", 2, None, None, None),
    ("S13", 76.22, 80.14, "LS-02-5", "quote", "Authority Fixed It", [("Broke a rule -> told how to fix it", ["authority", "figure"])], False, "left", 2, None, None, None),
    ("S14", 80.14, 90.04, "LS-02-6", "timeline", "18 Years of Survival", [("Wait for instructions", ["wait", "for", "instructions"]), ("Follow the path", ["follow", "the", "path"]), ("Let older hands carry it", ["heavy", "lifting"])], False, "right", 2, None, None, None),
    ("S15", 90.04, 95.96, "LS-02-7", "switch", "Overnight Adult", [("Safety net ON", ["became", "an", "adult"]), ("Safety net GONE", ["safety", "net"])], False, "left", 2, None, None, None),
    ("S16", 95.96, 99.89, "LS-02-9", "strike", "Gone Overnight", [("The teachers vanished", ["teachers"]), ("Syllabus in the trash", ["syllabus"])], False, "right", 2, "fx3d_trash_can_16x9", None, "part_chalk_dust_paper"),
    ("S17", 99.89, 107.50, "LS-03-1", "big", "The Subconscious Lag", [("SAVIOR DELUSION", ["savior", "delusion"]), ("Your mind never got the memo", ["never", "got"])], False, "left", 2, None, None, None),
    ("S18", 107.50, 112.28, "LS-03-2", "quote", "Scanning the Horizon", [("Still searching for a parental figure", ["parental", "figure"])], False, "right", 2, None, None, None),
    ("S19", 112.28, 116.84, "LS-03-3", "arrow", "At Work", [("Wait to be noticed", ["recognize", "your", "worth"]), ("Handed a promotion", ["promotion"])], False, "left", 2, None, None, None),
    ("S20", 116.84, 121.72, "LS-03-4", "arrow", "In Love", [("Wait for the right person", ["right", "person"]), ("To make you feel whole", ["feel", "whole"])], False, "right", 2, None, None, None),
    ("S21", 121.72, 126.03, "LS-03-5", "quote", "Waiting To Feel Ready", [("Wake up magically disciplined", ["magically", "feel"])], False, "left", 2, None, None, None),
    ("S22", 126.03, 135.00, "LS-03-9", "tracks", "The Empty Station", [("Holding a ticket on empty tracks", ["holding", "a", "ticket"]), ("Train never scheduled to arrive", ["never", "even", "scheduled"])], True, "right", 2, "fx3d_pocket_watch_16x9", "kit_ticket_wait", "part_dust_dark"),
    ("S23", 135.00, 148.87, "LS-04-2", "meter", "Handing Away Your Power", [("Waiting for rescue", ["while", "you", "are", "waiting"]), ("Personal power left", ["hand", "away"])], False, "left", 2, None, None, None),
    ("S24", 148.87, 153.31, "LS-04-4", "list", "Excuses To Delay", [("Scroll for another hour", ["scroll"]), ("Put off the hard conversation", ["hard", "conversation"])], False, "right", 2, None, None, None),
    ("S25", 153.31, 160.91, "LS-04-6", "quote", "The Waiting Room", [("Comfortable in the waiting room of your own life", ["waiting", "room"])], False, "left", 2, None, None, None),

    # CH 3 (LS-04-9, LS-05, LS-06, LS-07)
    ("S26", 160.91, 169.27, "LS-04-9", "question", "A Darker Reward", [("What secret reward does your brain get?", ["secret", "reward"])], True, "right", 3, None, None, None),
    ("S27", 169.27, 178.31, "LS-05-1", "timeline", "Decades Stuck", [("10 Years", ["ten"]), ("20 Years", ["twenty"]), ("30 Years (tools right in front)", ["thirty"])], False, "left", 3, None, None, None),
    ("S28", 178.31, 185.38, "LS-05-2", "big", "Not Weak. Not Stupid.", [("SECRETLY COMFORTABLE", ["secretly", "comfortable"]), ("Being a victim feels safe", ["victim"])], False, "right", 3, None, None, None),
    ("S29", 185.38, 190.41, "LS-05-3", "arrow", "Drop Every Excuse", [("Drop every excuse", ["drop", "every"]), ("Go 100% all in", ["all", "in"])], False, "left", 3, None, None, None),
    ("S30", 190.41, 198.27, "LS-05-5", "meter", "Total Exposure", [("Effort, focus & time: 100%", ["100%"]), ("Places left to hide: 0%", ["nowhere", "left"])], False, "right", 3, None, None, None),
    ("S31", 198.27, 206.35, "LS-05-6", "quote", "Direct Ego Hit", [("Look in the mirror", ["look", "in", "the", "mirror"]), ("Right now you are not good enough yet", ["not", "good", "enough"])], True, "left", 3, "fx3d_mirror_16x9", "kit_mirror_gaze", "part_shatter_dark"),
    ("S32", 206.35, 216.12, "LS-05-9", "vs", "Your Brain's #1 Job", [("Make you successful", ["successful"]), ("Protect your ego", ["protect", "your", "ego"])], False, "right", 3, None, None, None),
    ("S33", 216.12, 221.46, "LS-06-1", "quote", "The Quiet Deal", [("It whispers: do not try too hard", ["try", "too", "hard"])], False, "left", 3, None, None, None),
    ("S34", 221.46, 229.46, "LS-06-3", "chips", "Stack of Excuses", [("Economy", ["economy"]), ("Upbringing", ["upbringing"]), ("Toxic people", ["toxic"]), ("Algorithm & genetics", ["algorithm"])], False, "right", 3, "matter_blame_stack_16x9", None, "part_chalk_dust_paper"),
    ("S35", 229.46, 239.78, "LS-06-8", "arrow", "The Sleeping Giant", [("Blame stays outside", ["outside", "of", "you"]), ("Potential stays untouched", ["sleeping", "giant"])], False, "left", 3, None, None, None),
    ("S36", 239.78, 243.54, "LS-06-9", "quote", "Risk-Free Pride", [("Keep your pride without risking embarrassment", ["pride"])], False, "right", 3, None, None, None),
    ("S37", 243.54, 254.25, "LS-07-1", "big", "Hidden Payoff", [("EMOTIONAL SHIELD", ["emotional", "shield"]), ("Tiny hit of relief from helplessness", ["hit", "of", "relief"])], False, "left", 3, "fx3d_balance_scale_16x9", "anime_shield_pop", "part_chalk_dust_paper"),
    ("S38", 254.25, 260.82, "LS-07-3", "quote", "Off the Hook", [("Never feel the discomfort of failing", ["discomfort"]), ("Because you never entered the arena", ["entered", "the", "arena"])], False, "right", 3, None, None, None),
    ("S39", 260.82, 266.67, "LS-07-5", "question", "Check Your Own Life", [("Where is a real problem now a permanent excuse?", ["permanent", "excuse"])], False, "left", 3, None, None, None),
    ("S40", 266.67, 274.90, "LS-07-6", "list", "Hard Truths Can Be Real", [("Life is unfair", ["unfair"]), ("Some started 10 miles ahead", ["10", "miles"]), ("Things you did not deserve", ["did", "not", "deserve"])], False, "right", 3, None, None, None),
    ("S41", 274.90, 280.69, "LS-07-9", "big", "Tuesday Morning", [("STILL YOUR REALITY", ["tuesday", "morning"]), ("Pain is real — and still yours to carry", ["all", "of", "that"])], True, "left", 3, None, None, None),

    # CH 4 (LS-08, LS-09)
    ("S42", 280.69, 295.46, "LS-08-1", "spotlight", "The Spotlight Effect", [("We think everyone is watching", ["spotlight", "effect"])], True, "right", 4, "fx3d_streetlamp_16x9", "paper_spotlight_circle", "part_dust_dark"),
    ("S43", 295.46, 305.30, "LS-08-2", "chips", "Imaginary Audience", [("Watching mistakes", ["mistakes"]), ("Judging failures", ["failures"]), ("Noticing how tired you are", ["tired"])], False, "left", 4, None, None, None),
    ("S44", 305.30, 310.98, "LS-08-4", "switch", "Here Is the Truth", [("Watching you", ["they", "are", "not"]), ("Own main character", ["main", "character"])], False, "right", 4, None, None, None),
    ("S45", 310.98, 318.61, "LS-08-6", "list", "Consumed By Their Own Movie", [("Own bills & insecurities", ["own", "bills"]), ("Health scares & 2 AM regrets", ["two", "in", "the", "morning"])], False, "left", 4, None, None, None),
    ("S46", 318.61, 325.88, "LS-08-8", "quote", "Even People Who Love You", [("Can carry your pain for minutes", ["carry", "your", "pain"]), ("Then return to their own battles", ["own", "battles"])], False, "right", 4, None, None, None),
    ("S47", 325.88, 335.80, "LS-09-1", "chips", "Sit With It", [("It stings", ["stings"]), ("Feels cold", ["cold"]), ("Feels lonely", ["lonely"]), ("Now flip it", ["flip", "it"])], True, "left", 4, None, None, None),
    ("S48", 335.80, 344.84, "LS-09-3", "big", "Flip the Frame", [("COMPLETELY FREE", ["completely", "free"]), ("Nobody saving you & nobody watching", ["nobody", "is", "really"])], False, "feature", 4, None, None, "part_gold_sparks_paper"),
    ("S49", 344.84, 351.68, "LS-09-4", "list", "Zero Permission Needed", [("Reinvent yourself", ["reinvent"]), ("Build without waiting for applause", ["applause"])], False, "right", 4, None, None, None),
    ("S50", 351.68, 360.41, "LS-09-6", "chips", "Look Foolish In Peace", [("Learn a new skill", ["new", "skill"]), ("Start a business", ["business"]), ("Get in shape", ["in", "shape"]), ("Walk away", ["walk", "away"])], False, "left", 4, None, None, None),
    ("S51", 360.41, 370.17, "LS-09-7", "vs", "The Ultimate Cheat Code", [("No one coming to rescue", ["rescue", "you"]), ("No one coming to stop you", ["stop", "you"])], False, "right", 4, None, None, None),
    ("S52", 370.17, 376.83, "LS-09-9", "quote", "The Unlocked Cage", [("The door was unlocked the entire time", ["door", "to", "the", "cage"]), ("Waiting for someone else to open it", ["waiting", "for", "someone"])], False, "left", 4, "fx3d_padlock_door_16x9", "paper_cage_arrow", "part_gold_sparks_paper"),

    # CH 5 (LS-10, LS-11)
    ("S53", 376.83, 392.34, "LS-10-1", "strike", "Tomorrow Morning", [("Complicated morning routine", ["morning", "routine"]), ("10 new productivity apps", ["productivity", "apps"]), ("Shift how you operate", ["complete", "shift"])], False, "right", 5, None, None, None),
    ("S54", 392.34, 402.96, "LS-10-2", "big", "Three Rules", [("RULE 1: AUDIT LANGUAGE", ["audit", "your", "language"]), ("Watch every word for 24 hours", ["twenty", "four", "hours"])], False, "left", 5, None, None, None),
    ("S55", 402.96, 415.79, "LS-10-4", "vs", "Passenger vs Driver", [("I have to / I can't", ["have", "to"]), ("I choose to", ["driver"])], False, "right", 5, "paper_strike_language", None, None),
    ("S56", 415.79, 424.83, "LS-10-6", "arrow", "Reframe Work", [("I have to go to this job", ["job", "i", "hate"]), ("I choose the paycheck while building my exit", ["paycheck"])], False, "left", 5, None, None, None),
    ("S57", 424.83, 433.27, "LS-10-7", "arrow", "Reframe Habits", [("I can't work out today", ["work", "out"]), ("I choose comfort over health right now", ["comfort", "matters"])], False, "right", 5, None, None, None),
    ("S58", 433.27, 445.29, "LS-10-9", "quote", "Steal the Steering Wheel", [("Own your choices — even bad ones", ["own", "your", "choices"]), ("Can't fix a problem you refuse to own", ["refuse", "to", "own"])], True, "left", 5, "fx3d_key_16x9", "anime_steering_wheel", "part_ink_splash_dark"),
    ("S59", 445.29, 457.39, "LS-11-1", "big", "Rule Number Two", [("STOP ANNOUNCING STRUGGLE", ["announcing", "your", "struggle"]), ("Venting sets a dangerous trap", ["vent"])], False, "right", 5, None, None, None),
    ("S60", 457.39, 467.31, "LS-11-2", "loop", "The Sympathy Trap", [("Vent your pain", ["sympathy"]), ("Hit of relief", ["wave", "of", "relief"]), ("Kills your drive", ["kills", "your", "drive"])], False, "left", 5, "matter_sympathy_rain_16x9", None, "part_smoke_paper"),
    ("S61", 467.31, 477.91, "LS-11-4", "vs", "Talking vs Solving", [("Walk away feeling lighter", ["feeling", "lighter"]), ("Reality moved 0 millimeters", ["single", "millimeter"])], False, "right", 5, None, None, None),
    ("S62", 477.91, 489.81, "LS-11-5", "meter", "Go Silent. Keep Pressure.", [("Leaked through complaints", ["problems", "private"]), ("Stored pressure -> fuel", ["pressure", "is", "the", "fuel"])], True, "left", 5, "fx3d_kettle_16x9", "kit_quiet_silence", "part_smoke_dark"),
    ("S63", 489.81, 495.65, "LS-11-9", "arrow", "New Comfort", [("Other people's sympathy", ["sympathy"]), ("Your own real progress", ["own", "progress"])], False, "right", 5, None, None, None),

    # CH 6 (LS-12)
    ("S64", 495.65, 509.55, "LS-12-1", "big", "Rule Number Three", [("BECOME YOUR OWN RESCUE", ["own", "rescue"]), ("Imagine someone you deeply love in your exact life", ["deeply", "love"])], False, "left", 6, None, None, None),
    ("S65", 509.55, 515.61, "LS-12-2", "chips", "Same Exact Life", [("Same habits", ["same", "habits"]), ("Same bank account", ["bank", "account"]), ("Same stress", ["same", "stress"]), ("Same wasted hours", ["wasted", "hours"])], False, "right", 6, None, None, None),
    ("S66", 515.61, 521.76, "LS-12-3", "strike", "What You Would NOT Say", [("Scroll until midnight", ["scroll"]), ("Feed them excuses", ["excuses"])], False, "left", 6, None, None, None),
    ("S67", 521.76, 531.74, "LS-12-5", "arrow", "Pull Them Out", [("Sit down & build a clear plan", ["clear", "plan"]), ("Treat yourself as someone to save", ["responsible", "for", "saving"])], False, "right", 6, None, "kit_rescue_pull", None),
    ("S68", 531.74, 538.06, "LS-12-6", "quote", "Show Up Anyway", [("Wake up on time — not for inspiration", ["wake", "up"]), ("Because they need you to show up", ["show", "up"])], False, "left", 6, None, None, None),
    ("S69", 538.06, 545.45, "LS-12-9", "list", "Do the Quiet Work", [("Do the boring work", ["boring", "work"]), ("Make the uncomfortable call", ["phone", "call"]), ("Phone in another room", ["another", "room"])], False, "right", 6, "fx3d_smartphone_16x9", "kit_put_phone_down", "part_chalk_dust_paper"),

    # CH 7 (LS-13)
    ("S70", 545.45, 553.58, "LS-13-1", "vs", "Not Motivation", [("Motivation disappears", ["unreliable"]), ("Decision holds", ["things", "get", "hard"])], False, "left", 7, None, None, None),
    ("S71", 553.58, 565.02, "LS-13-3", "big", "The Turning Point", [("BECOME THE CAVALRY", ["become", "the", "cavalry"]), ("Look around: cavalry never arrives", ["cavalry", "is", "never"])], True, "feature", 7, None, None, "part_gold_sparks_dark"),
    ("S72", 565.02, 579.35, "LS-13-5", "meter", "Let It Feel Heavy", [("Weight on your shoulders", ["two", "shoulders"]), ("Strength built from it", ["makes", "you", "strong"])], False, "right", 7, None, "kit_carry_weight", "part_ink_drops_paper"),
    ("S73", 579.35, 594.96, "LS-13-6", "bridge", "Crossing the Bridge", [("Stopped blaming the past", ["blaming", "the", "past"]), ("Stopped waiting for miracles", ["miracle"]), ("Accepted full ownership", ["full", "ownership"])], False, "left", 7, None, None, None),
    ("S74", 594.96, 606.96, "LS-13-8", "chips", "Now It Is Your Turn", [("Close this video", ["close"]), ("Put phone down", ["phone", "down"]), ("Handle one avoided thing today", ["handle", "it"])], False, "right", 7, None, None, None),
    ("S75", 606.96, DURATION, "LS-13-9", "quote", "Sitting In Your Chair", [("The person you waited for your entire life", ["person", "you", "have", "been"]), ("Is sitting in your chair right now", ["sitting", "in", "your", "chair"])], False, "feature", 7, "fx3d_chair_16x9", None, "part_gold_sparks_paper"),
]

# Expanded Shorts utilizing ALL 40 vertical panels (11 / 14 / 11 scenes!)
SHORTS_RAW = {
    "short1": {
        "title": "Nobody Is Coming to Save You",
        "t0": 0.08, "t1": 43.85,
        "scenes": [
            ("S1_01", 0.08, 4.56, "S1-01-1", "quote", "Still Waiting", [("You are still waiting", ["still", "waiting"])], False, "std", 1, None, None, "part_dust_paper"),
            ("S1_02", 4.56, 6.40, "S1-01-2", "list", "Waiting For...", [("The right Monday", ["right", "monday"])], False, "std", 1, "fx3d_calendar_9x16", None, None),
            ("S1_03", 6.40, 7.76, "S1-01-3", "quote", "Waiting For Luck", [("A lucky break", ["lucky", "break"])], False, "std", 1, None, None, None),
            ("S1_04", 7.76, 12.16, "S1-01-4", "quote", "Struggling Alone", [("Waiting for someone to notice", ["finally", "notice"])], False, "std", 1, None, None, None),
            ("S1_05", 12.16, 15.63, "S1-02-1", "arrow", "The Rescue Door", [("Walk through door", ["walk", "through"]), ("Pull you out", ["pull", "you"])], False, "std", 1, "fx3d_door_9x16", None, None),
            ("S1_06", 15.63, 22.91, "S1-02-2", "vs", "The Mask", [("Independent", ["independent"]), ("Grinding", ["grinding"])], False, "std", 1, None, None, None),
            ("S1_07", 22.91, 28.00, "S1-02-3", "chips", "Quietly Hoping", [("Mentor", ["mentor"]), ("Partner", ["partner"])], False, "std", 1, None, None, None),
            ("S1_08", 28.00, 33.13, "S1-02-4", "chips", "Fix the Mess", [("Motivation", ["motivation"]), ("Stroke of luck", ["luck"])], False, "std", 1, None, None, None),
            ("S1_09", 33.13, 39.21, "S1-03-1", "big", "Brutal Truth", [("NOBODY IS COMING", ["nobody", "is", "coming"])], True, "std", 1, None, None, "part_ink_splash_dark"),
            ("S1_10", 39.21, 41.80, "S1-03-3", "strike", "Not One Of Them", [("Friends & family", ["friends"]), ("Your boss", ["boss"])], False, "std", 1, None, None, None),
            ("S1_11", 41.80, 43.85, "S1-03-4", "big", "Not Even Luck", [("NOT THE UNIVERSE", ["universe"])], True, "std", 1, None, None, "part_dust_dark"),
        ],
    },
    "short2": {
        "title": "The Hidden Ego Shield",
        "t0": 185.38, "t1": 234.66,
        "scenes": [
            ("S2_01", 185.38, 190.41, "S2-01-1", "quote", "Drop Every Excuse", [("Decide to go all in", ["all", "in"])], False, "std", 1, None, None, None),
            ("S2_02", 190.41, 194.80, "S2-01-2", "meter", "100% Effort", [("Effort, focus & time", ["100%"])], False, "std", 1, None, None, None),
            ("S2_03", 194.80, 198.27, "S2-01-4", "quote", "Still Fail", [("Nowhere left to hide", ["nowhere", "left"])], False, "std", 1, None, None, None),
            ("S2_04", 198.27, 200.43, "S2-02-1", "big", "Direct Hit", [("EGO TAKES THE HIT", ["ego"])], True, "std", 1, None, None, "part_shatter_dark"),
            ("S2_05", 200.43, 206.35, "S2-02-2", "quote", "Look In the Mirror", [("Not good enough yet", ["not", "good", "enough"])], True, "std", 1, "fx3d_mirror_9x16", None, None),
            ("S2_06", 206.35, 212.84, "S2-02-3", "vs", "Brain's #1 Job", [("Make you succeed", ["successful"]), ("Protect your ego", ["protect"])], False, "std", 1, None, None, None),
            ("S2_07", 212.84, 216.12, "S2-02-4", "quote", "Protection Mode", [("Shield ego from pain", ["protect", "your", "ego"])], False, "std", 1, None, None, None),
            ("S2_08", 216.12, 221.46, "S2-03-1", "quote", "The Quiet Deal", [("Do not try too hard", ["try", "too", "hard"])], False, "std", 1, None, None, None),
            ("S2_09", 221.46, 229.46, "S2-03-3", "chips", "Blame Everything", [("Economy", ["economy"]), ("Upbringing", ["upbringing"]), ("Toxic people", ["toxic"]), ("Algorithm & genetics", ["algorithm"])], False, "std", 1, "matter_blame_stack_9x16", None, "part_chalk_dust_paper"),
            ("S2_10", 229.46, 232.00, "S2-04-2", "arrow", "Outside Blame", [("Blame outside", ["outside"]), ("Potential untouched", ["potential"])], False, "std", 1, None, None, None),
            ("S2_11", 232.00, 234.66, "S2-04-4", "big", "Safe Illusion", [("EGO PROTECTED", ["untouched"])], True, "std", 1, None, None, None),
        ],
    },
    "short3": {
        "title": "The Unlocked Cage",
        "t0": 335.80, "t1": 376.68,
        "scenes": [
            ("S3_01", 335.80, 342.36, "S3-01-1", "question", "Flip the Reality", [("Nobody saving you. Nobody watching.", ["nobody", "is", "really"])], True, "std", 1, None, None, None),
            ("S3_02", 342.36, 344.84, "S3-01-2", "big", "What It Means", [("COMPLETELY FREE", ["completely", "free"])], False, "std", 1, None, None, "part_gold_sparks_paper"),
            ("S3_03", 344.84, 348.15, "S3-01-3", "strike", "No Permission", [("Need permission", ["permission"])], False, "std", 1, None, None, None),
            ("S3_04", 348.15, 351.68, "S3-01-4", "quote", "Start Building", [("No waiting for applause", ["applause"])], False, "std", 1, None, None, None),
            ("S3_05", 351.68, 355.50, "S3-02-1", "chips", "Look Foolish", [("Learn a new skill", ["new", "skill"]), ("Start a business", ["business"])], False, "std", 1, None, None, None),
            ("S3_06", 355.50, 360.41, "S3-02-3", "chips", "Rebuild Freely", [("Get in shape", ["in", "shape"]), ("Walk away", ["walk", "away"])], False, "std", 1, None, None, None),
            ("S3_07", 360.41, 365.53, "S3-02-4", "switch", "The Cheat Code", [("Feels alone", ["alone"]), ("Ultimate cheat code", ["cheat", "code"])], False, "std", 1, None, None, None),
            ("S3_08", 365.53, 370.17, "S3-03-1", "vs", "Two Sides", [("No one rescues you", ["rescue"]), ("No one stops you", ["stop", "you"])], False, "std", 1, None, None, None),
            ("S3_09", 370.17, 373.48, "S3-03-2", "quote", "The Cage Door", [("Unlocked the entire time", ["unlocked"])], False, "std", 1, None, None, None),
            ("S3_10", 373.48, 376.68, "S3-03-4", "quote", "Open It Yourself", [("Waiting for someone else", ["waiting"]), ("Push it open now", ["open", "it"])], True, "std", 1, "fx3d_padlock_door_9x16", "paper_cage_arrow", "part_gold_sparks_dark"),
        ],
    },
}

def resolve_scenes(raw_list, t_offset=0.0):
    out = []
    for idx, row in enumerate(raw_list):
        sid, st, en, art, kind, title, lbls, dark, layout, ch, fx3d, fx2d, part = row
        resolved_lbls = []
        for l_idx, (ltext, toks) in enumerate(lbls):
            ct = find_cue(toks, st, en)
            if ct is None:
                ct = round(st + 0.25 + l_idx * min(1.1, (en - st - 0.4) / max(1, len(lbls))), 3)
            if ct < en - 0.04:
                resolved_lbls.append({"text": ltext, "t": round(ct - t_offset, 3)})
        out.append({
            "i": idx, "key": sid,
            "start": round(st - t_offset, 3), "end": round(en - t_offset, 3),
            "art": art, "kind": kind, "title": title, "labels": resolved_lbls,
            "dark": dark, "layout": layout, "chapter": ch,
            "fx": fx3d, "fx_extra": fx2d, "particles": part,
        })
    return out

lp_scenes = resolve_scenes(RAW_LANDSCAPE, 0.0)
lp = {
    "title": "The Day You Realize Nobody Is Coming to Save You",
    "width": 1920, "height": 1080, "fps": 30,
    "vo_end": round(DURATION, 3), "end_card_dur": 3.5, "total": round(DURATION + 3.5, 3),
    "chapters": CHAPTERS, "scenes": lp_scenes,
    "captions": build_caption_groups(0.0, DURATION, max_words=6, pause_gap=0.28),
}
(BASE / "plan/landscape_plan_v2.json").write_text(json.dumps(lp, indent=2))

sp = {}
for skey, sdata in SHORTS_RAW.items():
    t0, t1 = sdata["t0"], sdata["t1"]
    sdur = round(t1 - t0, 3)
    scs = resolve_scenes(sdata["scenes"], t_offset=t0)
    scs[0]["start"] = 0.0
    scs[-1]["end"] = sdur
    sp[skey] = {
        "id": skey, "title": sdata["title"], "width": 1080, "height": 1920, "fps": 30,
        "source_t0": t0, "source_t1": t1, "vo_end": sdur, "end_card_dur": 2.5, "total": round(sdur + 2.5, 3),
        "scenes": scs,
        "captions": build_caption_groups(t0, t1, max_words=4, pause_gap=0.24),
    }
(BASE / "plan/shorts_plans_v2.json").write_text(json.dumps(sp, indent=2))
print(f"V2 PLANS READY: Landscape={len(lp_scenes)} scenes ({len(lp['captions'])} caption groups) | Shorts={[len(v['scenes']) for v in sp.values()]}")
