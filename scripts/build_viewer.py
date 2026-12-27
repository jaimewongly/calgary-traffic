"""Build the phone-friendly progress page served by GitHub Pages at /model/.

    python scripts/build_viewer.py r23_join5_s1
    python scripts/build_viewer.py r23_join5_s1 --runs D:/elsewhere/sim/macleod/runs --pictures DIR

The run is the diag seed of the adopted arm (its first seed: 1 for r1-r27, 6 for fresh seeds 6-10). Copies its jam map (GIF and PNG)
and drive-it page into docs/model/, draws the count-site chart from the arm's site table,
and writes docs/model/index.html and drivers.html.

Review 21 (finding 4): no number on either page is typed by hand. Scores come from the
seeds' ed.xml (and are checked against results.csv), the odd effects and their places from
the diag seed's stats.xml and sumo.log, the drivers' settings from the run's own route file
and options, the times from results.csv (or, for a page-only change, from git). The build
stops if the finished text holds a number that did not come from the runs, unless it is in
ALLOWED below with its source. Edit MILESTONES and CHANGES when a new result is adopted.

Nothing here may carry a local path or personal detail: the script refuses to
publish a file that contains a Windows user folder.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_facts import HOUR, Facts, FactsError, commit_time, street  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
OUT = ROOT / "docs" / "model"
REPO = "https://github.com/jaimewongly/calgary-traffic"

# (short label, variant in results.csv, what it was). Scored here from the variant's run folders on today's
# 73 count sites; the time is the variant's results.csv row.
MILESTONES = [
    ("Turn bans back", "odtp8_main", "first score on today's count sites: turn bans from the map put back in, an honest drop"),
    ("Photo lane fixes", "r11_odtp", "lanes at the Blackfoot, Glenmore and 58 Ave interchanges matched to aerial photos"),
    ("Macleod together", "r12_base", "both directions of Macleod go together at 39 Ave; nearby signals share the green-wave cycle"),
    ("39 Ave arrow", "r13_sbprot", "the southbound left at 39 Ave gets its own arrow"),
    ("Driveways out", "r14_net", "two driveways stopped being treated as signal legs (the same, within run-to-run noise)"),
    ("4 St turn out", "r15_nolag", "a rush-hour-banned left across Macleod removed"),
    ("5-run scoring", "r16_nolag", "the same model, now scored as the mean of more runs"),
    ("Glenmore weaves", "r17_len", "weaving sections on Glenmore lengthened to match the photos"),
    ("Pushy drivers", "r18_pushy", "drivers squeeze into tighter gaps and get impatient, as Jaime described; "
                                   "within run-to-run noise on its own, kept together with late merging"),
    ("Late merging", "r19_late", "drivers leave lane changes later, as Jaime described; within noise on its own, "
                                 "but with pushy drivers it passes the 5-run rule"),
    ("Crash fixes", "r23_join5", "two junctions rebuilt where side roads joined just before a signal"),
    ("Start lane", "r25_bestlocal", "cars start in a lane that leads where they're going, except on freeway "
                                    "entrances, where they take any free lane"),
    ("Elbow lane", "r26_elbow49", "Elbow Dr northbound past 50 Ave: the middle through lane no longer dead-ends in "
                                  "the 49 Ave left-turn bay"),
    ("42 Ave left arrow", "r28_lead", "Macleod & 42 Ave: westbound 42 Ave gets a protected left arrow. Scored on "
                                      "fresh runs (seeds 6-10)"),
    ("Longer ramp", "r31_wbramp", "the Glenmore westbound off-ramp to Macleod gets a longer two-lane stretch, as on the "
                                  "aerial photo"),
    ("Mainline route rule", "r33_mainline", "Glenmore westbound through trips stay on Glenmore instead of leaving at "
                                            "Macleod and coming straight back on"),
    ("Ramp lefts turn together", "r35_spui", "Glenmore & Macleod: the inner lane of each off-ramp turns left while the "
                                             "other ramp has its green"),
    ("39 Ave SE merge clear", "r37_keep39", "where Burnsland Rd merges into the 39 Ave SE queue, cars wait for room "
                                            "again before they pull in"),
    ("Elbow Drive loop", "r38_loopAB", "the one-way loop from Elbow Dr southbound to Lansdowne Ave gets its two real "
                                       "lanes, and loses the turns its island blocks"),
]

# review 35 / r31: pieces whose waiting time a change entry quotes, by name (edge ids hold '#', which tokens can't)
WAIT_PIECES = {"wbramp": ["40253559", "40253559_e", "464635546#0"]}
ENTRANCES = {"elbow": "465120934#0"}   # r38: the Elbow Dr SW north entrance
FLOW_PIECES = {"rampleft": ["464635539"]}   # the Glenmore WB off-ramp's left turn onto Macleod, at the stop line
# Review 30: every milestone is scored here on one count-site file, so the chart is one ruler. If that file
# changes, the whole chart and every "up from" would shift without a word. The build stops until this hash is
# set to the new file's and a CHANGES entry ("sites:<hash>") says what changed. A milestone whose results.csv
# row was scored on another file is marked in the table.
SITES_SHA = "1ac4fa37b2b6"
# Realistic ceiling from the count audit (plan/calibration-log.md: some counts disagree with each other).
CEILING = (70, 78)
# The old variant whose results.csv row was scored on the old targets: the same run both ways.
OLD_TARGETS_VARIANT = "odtp8_main"

# newest first: (source, text). Source: a results.csv variant, or "git:<rev>" for a page-only change, or a
# plain date for the time before results.csv. Tokens in the text are filled from the runs:
#   {g5:VAR} {g10:VAR} score   {stuck:VAR} {notin:VAR} from results.csv   {col:ARM} collisions, lowest to
#   highest seed   {seeds:ARM}   {brake1:ARM} emergency braking in the arm's first seed   {wrong1:ARM} cars
#   moved on from the wrong lane in its first seed   {gain:ARM} or {gain:ARM/REF} GEH<5 change in each seed
#   against the milestone before ARM (or REF), which must have run the same seeds
#   {newpass:ARM} or {newpass:ARM/REF} count sites, in words, that pass in every seed of ARM and passed in at
#   most one of REF's
CHANGES = [
    ("r38_loopAB", "From Elbow Dr southbound, a one-way loop leads to Lansdowne Ave. The aerial photo shows it has two "
                   "lanes, and an island that blocks some turns. The model had one lane there, and turns the island "
                   "doesn't allow. Now it has both lanes and only the real turns. That is where the cars waiting at "
                   "the Elbow Dr entrance were held up. In the first run, the entrance let in "
                   "{admit:r38_loopAB/elbow} cars between 4 and 5 pm, against {admit:r37_keep39/elbow} before, and "
                   "their wait outside fell from about {admitwait:r37_keep39/elbow} to {admitwait:r38_loopAB/elbow} "
                   "minutes. {g5:r38_loopAB} of counted roads match, against {g5:r37_keep39} on the same runs, "
                   "better in every run ({gain:r38_loopAB/r37_keep39} points). The average miss went from GEH "
                   "{mgeh:r37_keep39} to {mgeh:r38_loopAB}. Counts now passing in every run include "
                   "{newpass:r38_loopAB/r37_keep39}. One count slipped: {site:MACLEOD15_N} now gets "
                   "{flow:r38_loopAB/MACLEOD15_N} cars an hour, against {flow:r37_keep39/MACLEOD15_N} before (count "
                   "{count:MACLEOD15_N}). The pictures on this page are redrawn from the new model."),
    ("r37_keep39", "Where Burnsland Rd merges into the 39 Ave SE queue near Macleod Tr, the model's drivers pulled in "
                   "with no room and overlapped the car ahead. Now they wait for room. The score held: "
                   "{g5:r37_keep39} against {g5:r35_spui} on the same runs ({gain:r37_keep39/r35_spui} points, run "
                   "by run). The model's crash glitches fell from {coltot:r35_spui} to {coltot:r37_keep39} over the "
                   "{seeds:r37_keep39} runs."),
    ("r35_spui", "At Glenmore Tr and Macleod Tr, the left turns off the two Glenmore ramps now go at the same time: "
                 "the inner lane of each off-ramp turns left while the other ramp has its green. The aerial photo "
                 "shows the two turning paths side by side, never crossing. On the normal trip list it makes no "
                 "real difference to the score: {g5:r35_spui} against {g5:r33_mainline} on the same runs "
                 "({gain:r35_spui/r33_mainline} points, run by run), and the average miss is GEH {mgeh:r35_spui}, "
                 "against {mgeh:r33_mainline}. The model's crash glitches fell from "
                 "{coltot:r33_mainline} to {coltot:r35_spui} over the {seeds:r35_spui} runs. It was also tried as a "
                 "stress test, on a heavier trip list that used to jam at Glenmore. That is not the headline: "
                 "there it scored {g5:r34_jam43_spui} against {g5:r34_jam43} without the change, better in every "
                 "run ({gain:r34_jam43_spui/r34_jam43} points). The Glenmore entrance from the east let in "
                 "{flow:r34_jam43_spui/GLENMORE10_B} cars an hour, all of its count of {count:GLENMORE10_B}, "
                 "against {flow:r34_jam43/GLENMORE10_B} before. The pictures on this page are redrawn from the "
                 "new model."),
    ("r33_mainline", "Some cars going west on Glenmore Tr used to leave at Macleod and come straight back on, "
                     "because of how the trip list was built. They now stay on Glenmore: the left turn off the "
                     "ramp onto Macleod carries {pflow:r33_mainline/rampleft} cars an hour, down from "
                     "{pflow:r31_wbramp/rampleft}. "
                     "On {site:GLENMORE7_B} the model now carries {flow:r33_mainline/GLENMORE7_B} cars an hour, up "
                     "from {flow:r31_wbramp/GLENMORE7_B} (count {count:GLENMORE7_B}). The average miss over all "
                     "counted roads went down, from GEH {mgeh:r31_wbramp} to {mgeh:r33_mainline}. But the score fell, "
                     "from {g5:r31_wbramp} to {g5:r33_mainline} on the same runs ({gain:r33_mainline/r31_wbramp} "
                     "points, run by run). One count explains it. {site:MACLEOD13A_N} had passed only because a "
                     "ramp turn upstream was short of cars. Now the cars arrive, and it carries "
                     "{flow:r33_mainline/MACLEOD13A_N} cars an hour, a little over its count of "
                     "{count:MACLEOD13A_N}. The fault is in the trip list, not the roads: it sends "
                     "{plan:MACLEOD13A_N} cars an hour past that counter, more than were counted. "
                     "The pictures on this page are redrawn from the new model."),
    ("r31_wbramp", "The Glenmore Tr westbound off-ramp to Macleod Tr now has a longer two-lane stretch before the "
                   "lights, as on the aerial photo. Cars on it waited {wait:r28_lead/wbramp} seconds in all between "
                   "4 and 5 pm; now {wait:r31_wbramp/wbramp}. The score held: {g5:r31_wbramp} against "
                   "{g5:r28_lead} on the same runs ({gain:r31_wbramp/r28_lead} points, run by run)."),
    ("r28_lead", "At Macleod Tr and 42 Ave, drivers turning left from westbound 42 Ave now get their own arrow, "
                 "taken from the shared green. Before, they could only turn in gaps behind the eastbound traffic. "
                 "The target flows moved closer to the counts: on {site:42AVS2_B}, "
                 "{flow:r28_lead/42AVS2_B} cars an hour, up from {flow:r28_base/42AVS2_B} (count {count:42AVS2_B}); "
                 "on {site:42AVS2A_B}, {flow:r28_lead/42AVS2A_B}, up from {flow:r28_base/42AVS2A_B} (count "
                 "{count:42AVS2A_B}). The overall score barely moved. It was checked on {seeds:r28_lead} fresh runs "
                 "with new random traffic: {g5:r28_lead} of counted roads match, against {g5:r28_base} for the same "
                 "model without the arrow on the same runs. Run by run the change is {gain:r28_lead/r28_base} points, "
                 "within run-to-run noise. One count close to the line, {newpass:r28_lead/r28_base}, now passes in "
                 "every run. The pictures on this page are redrawn from the new model."),
    ("r26_elbow49", "On Elbow Dr northbound, just past 50 Ave, the middle through lane led only into the 49 Ave "
                    "left-turn bay, so through cars had to squeeze over. It now carries on north. "
                    "{g5:r26_elbow49} of counted roads match, up from {g5:r25_bestlocal}. Run by run the change is "
                    "{gain:r26_elbow49} points, within run-to-run noise by the 5-run rule. But the counts it aimed at "
                    "now pass in every run: {newpass:r26_elbow49}. The pictures on this page are redrawn from the "
                    "new model."),
    ("r25_bestlocal", "Cars now start in a lane that leads where they're going. On a freeway entrance they take any "
                      "free lane instead. {g5:r25_bestlocal} of counted roads match, up from {g5:r23_join5}. It is "
                      "better in every one of the {seeds:r25_bestlocal} runs: {gain:r25_bestlocal} points. Cars stuck "
                      "in the wrong lane fell from {wrong1:r23_join5} to {wrong1:r25_bestlocal} in the first run."),
    ("r23_join5", "The crash glitches are down: {col:r23_join5} per run, from {col:r19_late} after the pushier drivers. "
                  "Two junctions were rebuilt, at 75 Ave SW and 39 Ave SE, where a side road joined just before a "
                  "signal. The score held at {g5:r23_join5}. The pictures on this page are redrawn from the new model."),
    ("r19_late", "Drivers now change lanes later, the way you described merging: {g5:r19_late} of counted roads match, "
                 "up from {g5:r18_pushy}. Red-light running was tested and dropped (too much hard braking). "
                 "A fix for the crash glitches at 75 Ave and 39 Ave is being tested."),
    ("git:684003a", "New on this page: where the cars come from, with a map of the entrances."),
    ("r18_pushy", "Drivers are now pushier and more impatient, as you described: {g5:r18_pushy} of counted roads match, "
                  "up from {g5:r17_len}, and fewer cars get stuck."),
    ("git:207e585", "Your answers so far: drivers merge late (all the way to the end), sometimes run reds, and are pushy "
                    "and impatient. Each is being tested as a change to the model's drivers. The driver sheet now has "
                    "buttons, so you can answer the rest there."),
    ("git:344a97b", "The pictures now sit on a real street map, with big labels for the main roads."),
    ("r17_len", "The weaving sections on Glenmore, where cars merge on and off between ramps, now have the lengths "
                "measured from aerial photos. One Blackfoot counter was being compared with the wrong piece of road; "
                "it now uses the piece it really measures. <b>{g5:r17_len}.</b>"),
    ("git:4177a16", "The pictures now show the delay the score leaves out: cars waiting at the edge of the map to get in, "
                    "trips still on the road at 5 pm, and door-to-door trip times."),
    ("r16_nolag", "Every result now comes from {seeds:r16_nolag} runs instead of {seeds:r15_nolag}, with a stricter "
                  "rule for calling a change better. A rebuild script checks that the exact same model can be rebuilt "
                  "from scratch."),
    ("r15_nolag", "Removed a left turn across Macleod at 4 St that is banned at rush hour; the model had been letting "
                  "about 300 cars an hour make it, blocking two of the three northbound lanes. The 71 Ave slip lane is "
                  "right turn only again, and 42 Ave has its three lanes at Macleod. <b>{g5:r15_nolag}.</b>"),
    ("r14_net", "Two driveways at Macleod &amp; 39 Ave were being treated as legs of the traffic light; removed. "
                "<b>{g5:r14_net}</b>, the same within run-to-run noise."),
    ("r13_sbprot", "At Macleod &amp; 39 Ave the southbound left turn gets its own arrow, sized for its traffic. "
                   "<b>{g5:r13_sbprot}.</b>"),
    ("r12_base", "At Macleod &amp; 39 Ave both directions of Macleod now go together (before, each waited its turn), "
                 "and signals near the Macleod and Blackfoot green waves share their cycle. <b>{g5:r12_base}.</b>"),
    ("r11_odtp", "Lane layouts at the Blackfoot, Glenmore and 58 Ave interchanges matched to aerial photos. "
                 "<b>{g5:r11_odtp}.</b>"),
    ("odtp8_main", "Turn bans from OpenStreetMap put back in. The score dropped, but the model got more honest. "
                   "<b>{g5:odtp8_main}</b> on today's count sites."),
    ("Dec 22", "First calibrated model of the Macleod Trail area, scored on an older, rougher set of counts "
               "(see the note under the chart)."),
]

# Numbers allowed in the page text that do not come from the runs, each with where it comes from.
ALLOWED = [
    (r"\b\d{1,2}(?::\d\d)?\s?(?:[–-]\s?\d{1,2}(?::\d\d)?\s?)?(?:am|pm)\b", "clock times"),
    (r"\b\d{1,2}:\d\d\b", "clock times"),
    (r"\bDec \d{1,2}\b", "dates"),
    (r"every 15 minutes", "the departure table's time step"),
    (r"a 90-minute queue", "the waiting-cars note (run_reader.FOOTER), an example"),
    (r"\bGEH\s?[<≥]?\s?\d+", "the GEH test's own thresholds"),
    (r"\b(?:19|20)\d\d(?:–(?:19|20)\d\d)?\b", "years of the City's counts"),
    (r"\b\d+[A-Z]? (?:Ave|Avenue|St|Street)\b", "street names"),
    (r"\b5-run\b", "a step's name"),
    (r"0 to 50 km/h", "a description of accelerating"),
    (r"10-15 km/h over", "Jaime's question"),
    (r"(?:city gaps|gaps) are 1–1\.5 s", "a typical-gap note"),
    (r"about 300 cars an hour make it", "the 4 St finding (calibration log, review 15)"),
    (r"by about 800 cars an hour between two counts", "the City's Blackfoot counts (count audit)"),
    (r"scored 23%", "the Dec 22 score on the old targets (calibration log, keep-clear round)"),
    (r"1 reported crash on these roads per 10 weekday afternoons", "the City's incident feed (docs/data)"),
    (r"121 in 5 years", "the City's incident feed (docs/data)"),
    (r"the 19 places where a lane ends", "the network's lane-end check"),
    (r"½", "half"),
    (r"\br\d+_\w*?_s\d+\b", "run names"),
    (r"\b(?i:network|routes|count sites) [0-9a-f]{12}\b", "file hashes"),
]

# Open questions for Jaime: (question, why it matters). Remove one once she answers it,
# and add a CHANGES line saying what was done. {tokens} as in FILL below.
QUESTIONS = [
    ("When a driver is in the wrong lane near a turn, do they force their way over, or carry on and turn later?",
     "The model's drivers stop and wait for a gap. In the latest run, {wrong_lane} of the {stuck} cars moved on "
     "after standing 5 minutes were stuck in the wrong lane."),
    ("How fast do people really drive on Macleod and Glenmore at 4-5 pm when it's moving: at the limit, or 10-15 km/h over?",
     "The model's drivers average the limit, give or take {speed_sd}."),
    ("Around 4–5 pm, does southbound Elbow Drive back up north from Sifton Blvd toward the river? If so, roughly how far?",
     "If it does, the model is right to keep cars waiting there; if not, it's sending too many."),
    ("On a left turn on a green ball, do one or two cars usually go on the yellow?",
     "This changes how many lefts get through at Macleod's big intersections."),
]


class Fill:
    """formats a number from the runs and remembers it, so the page check can tell it from a typed one."""

    def __init__(self):
        self.made: set[str] = set()

    def __call__(self, v, fmt: str = ",") -> str:
        s = format(v, fmt)
        self.made.update(re.findall(r"\d+(?:[.,]\d+)*", s))
        return s

    def pct(self, v: float) -> str:
        return self(round(v), "d") + "%"

    def span(self, lo, hi, sep: str = " to ") -> str:
        return self(lo) if lo == hi else self(lo) + sep + self(hi)


def check_numbers(page: str, made: set[str], name: str) -> None:
    """stop if the visible text holds a number that neither came from the runs nor is in ALLOWED."""
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    for rx, _ in ALLOWED:
        t = re.sub(rx, " ", t)
    bad = sorted({m.group(0) for m in re.finditer(r"\d+(?:[.,]\d+)*", t)} - made)
    if bad:
        ctx = [re.search(r".{0,40}\b" + re.escape(b) + r"\b.{0,30}", t).group(0).strip() for b in bad[:8]]
        sys.exit(f"{name}: numbers not from the runs: {bad}\n  " + "\n  ".join(ctx) +
                 "\nFill them from the run (run_facts.py) or add them to ALLOWED with their source.")


def top(c: Counter, k: int = 3, fill: Fill | None = None) -> str:
    return ", ".join(f"{p} {fill(n) if fill else n}" for p, n in c.most_common(k))


def built_line(run: str) -> str:
    """'Built Dec 23, 9:40 pm from run r25_bestlocal_s1': the clock at build time (review 26, finding 1)."""
    from datetime import datetime
    from run_facts import clock_of
    return f"Built {clock_of(datetime.now().isoformat(timespec='minutes'))} from run {html.escape(run)}."


def milestones(f: Facts, F: Fill) -> list[dict]:
    out = []
    for label, var, note in MILESTONES:
        s = f.score(var)
        was = re.search(r"sites_sha=([0-9a-f]+)", f.result(var).get("note", ""))
        if was and was.group(1)[:12] != f.sites_sha:
            note += ". Adopted on another set of counts; scored here on today's"
        out.append({"label": label, "var": var, "note": note, "when": f.when(var), "g5": s["g5"], "g10": s["g10"],
                    "seeds": s["seeds"], "ids": s.get("seed_ids")})
    return out


def chart_svg(ms: list[dict], F: Fill) -> str:
    """One series, GEH<5 share by step, with the realistic ceiling as a band."""
    W, H, L, R, T, B = 380, 310, 60, 14, 18, 104   # sized for a phone: 1 unit is about 1 px
    n = len(ms)
    x = lambda i: L + i * (W - L - R) / (n - 1)
    y = lambda v: T + (1 - v / 80) * (H - T - B)
    g = [f'<rect x="{L}" y="{y(CEILING[1]):.1f}" width="{W - L - R}" height="{y(CEILING[0]) - y(CEILING[1]):.1f}" '
         f'class="band"/>',
         f'<text x="{W - R - 4}" y="{y(CEILING[1]) - 5:.1f}" text-anchor="end" class="note">realistic ceiling '
         f'{CEILING[0]}–{CEILING[1]}%</text>']
    for v in (0, 20, 40, 60, 80):
        g.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                 f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end" class="axis">{v}%</text>')
    pts = " ".join(f"{x(i):.1f},{y(m['g5']):.1f}" for i, m in enumerate(ms))
    g.append(f'<polyline points="{pts}" class="line"/>')
    for i, m in enumerate(ms):
        tip = html.escape(f"{m['label']} ({m['when']}): {m['g5']:.0f}% within GEH 5, {m['g10']:.0f}% within GEH 10. "
                          f"{m['note']}")
        g.append(f'<g class="pt"><circle cx="{x(i):.1f}" cy="{y(m["g5"]):.1f}" r="14" class="hit"><title>{tip}</title>'
                 f'</circle><circle cx="{x(i):.1f}" cy="{y(m["g5"]):.1f}" r="5" class="dot"/></g>')
        g.append(f'<text x="{x(i):.1f}" y="{H - B + 16}" class="xl" transform="rotate(-50 {x(i):.1f} {H - B + 16})" '
                 f'text-anchor="end">{html.escape(m["label"])}</text>')
    last, first = ms[-1], ms[0]
    g.append(f'<text x="{x(n - 1) - 8:.1f}" y="{y(last["g5"]) - 12:.1f}" text-anchor="end" class="val">{last["g5"]:.0f}%</text>')
    g.append(f'<text x="{x(0) + 8:.1f}" y="{y(first["g5"]) + 18:.1f}" class="val">{first["g5"]:.0f}%</text>')
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of count sites matched, by step: '
            f'{first["g5"]:.0f}% to {last["g5"]:.0f}%">' + "".join(g) + "</svg>")


def viewer_model_json(f: Facts) -> dict:
    """docs/data/model.json for the map page (review 35): what the model covers, from its own network and count
    sites, so the map lights the roads the model simulates instead of the first download box."""
    net = f.net
    (x0, y0), (x1, y1) = net.getBBoxXY()
    (w, s_), (e, n) = net.convertXY2LonLat(x0, y0), net.convertXY2LonLat(x1, y1)
    tls = []
    for t in net.getTrafficLights():
        nodes = {c[0].getEdge().getToNode() for c in t.getConnections()}
        for nd in nodes:
            lon, lat = net.convertXY2LonLat(*nd.getCoord())
            tls.append([round(lon, 6), round(lat, 6)])
    sections: dict[str, dict[str, float]] = {}
    dirs: dict[str, int] = {}
    for site in f.sites:   # two-way hourly targets, the sum of both directions of each counted section
        sec = sections.setdefault(site["section"], {})
        dirs[site["section"]] = dirs.get(site["section"], 0) + 1
        for h, v in site["hourly"].items():
            sec[h] = round(sec.get(h, 0.0) + float(v))
    # review 36: a section the model counts in one direction only (58AVS3) has no two-way target; the map shows
    # both ways, so it keeps the daily estimate there
    one_way = sorted(k for k, n_ in dirs.items() if n_ < 2)
    for k in one_way:
        sections.pop(k)
    # review 36: light other City-counted roads only where the model has the road: most of the section's points
    # within NEAR_M of a network edge. The box alone lit Deerfoot, 14 St SW, 11 St SE and Mission Rd.
    vols = json.loads((ROOT / "docs" / "data" / "volumes.geojson").read_text(encoding="utf-8"))
    counted = {site["section"] for site in f.sites}
    lit = []
    for ft in vols["features"]:
        name = ft["properties"]["name"]
        if name in counted:
            lit.append(name)
            continue
        pts = [pt for line in ft["geometry"]["coordinates"] for pt in line]
        if not pts:
            continue
        near = 0
        for lon, lat in pts:
            x, y = net.convertLonLat2XY(lon, lat)
            if any(q.getFunction() != "internal" and q.allows("passenger") for q, _ in net.getNeighboringEdges(x, y, NEAR_M)):
                near += 1
        if near >= LIT_SHARE * len(pts):
            lit.append(name)
    return {"run": f.run_name, "net": f.net_sha, "bbox": [round(w, 5), round(s_, 5), round(e, 5), round(n, 5)],
            "signals": len(net.getTrafficLights()), "signal_nodes": tls, "sections": sections,
            "one_way": one_way, "lit": sorted(set(lit))}


NEAR_M, LIT_SHARE = 25.0, 0.8   # review 36: a City road is "in the model" if 80% of its points lie within 25 m


def drop_line(f: Facts, F: Fill) -> str:
    """' Down from 67% at the last step ...' when the newest step scored lower than the one before (r33)."""
    if len(MILESTONES) < 2:
        return ""
    now, before = f.score(MILESTONES[-1][1]), f.score(MILESTONES[-2][1])
    if round(now["g5"]) >= round(before["g5"]):
        return ""
    return (f" That is down from {F.pct(before['g5'])} at the step before; \"What changed\" below says why.")


def seed_range(ids: list[int] | None, F: Fill) -> str:
    """'6–10' for consecutive seeds (review 35: say which runs a score is on)"""
    if not ids:
        return ""
    if ids == list(range(ids[0], ids[-1] + 1)) and len(ids) > 1:
        return f"{F(ids[0])}–{F(ids[-1])}"
    return ", ".join(F(i) for i in ids)


def runs_cell(m: dict, F: Fill) -> str:
    r = seed_range(m.get("ids"), F)
    return F(m["seeds"]) + (f"<span class='nt'>seeds {r}</span>" if r else "")


def table_html(ms: list[dict], F: Fill) -> str:
    # the notes sit in the step's cell, under its name: a sixth column did not fit a phone
    rows = "".join(f"<tr><td><b>{html.escape(m['label'])}</b><span class='nt'>{html.escape(m['note'])}</span></td>"
                   f"<td>{html.escape(m['when'].replace('Dec 23, ', ''))}</td>"
                   f"<td>{F.pct(m['g5'])}</td><td>{F.pct(m['g10'])}</td><td>{runs_cell(m, F)}</td></tr>" for m in ms)
    return ("<table class='ms'><thead><tr><th>Step, and what it was</th><th>When (Dec 23)</th><th>GEH 5</th>"
            f"<th>GEH 10</th><th>Runs</th></tr></thead><tbody>{rows}</tbody></table>")


def tokens(text: str, f: Facts, F: Fill) -> str:
    def one(m: re.Match) -> str:
        k, v, ref = m.group(1), m.group(2), m.group(3)
        if k == "g5":
            return F.pct(f.score(v)["g5"])
        if k == "g10":
            return F.pct(f.score(v)["g10"])
        if k == "stuck":
            return F(int(f.result(v)["stuck"]))
        if k == "notin":
            return F(int(f.result(v)["not_in"]))
        if k in ("admit", "admitwait"):
            # {admit:ARM/NAME} cars let in at that entrance 4-5 pm, {admitwait:ARM/NAME} their mean wait in minutes,
            # in ARM's first seed
            n_, w_ = f.entrance(v, ENTRANCES[ref])
            return F(n_) if k == "admit" else F(round(w_ / 60))
        if k == "coltot":   # collisions, summed over the arm's seeds (stats.xml)
            return F(sum(r["collisions"] for r in f.stats(v)))
        if k == "col":
            return F.span(*f.span(v, "collisions"))
        if k == "seeds":
            return F(f.score(v)["seeds"])
        if k == "brake1":   # in the arm's first (diag) seed: 1 for r1-r27, 6 for fresh seeds
            return F(f.stats_seed(v, f.first_seed(v))["braking"])
        if k == "wrong1":
            return F(f.stats_seed(v, f.first_seed(v))["wrongLane"])
        if k == "wait":
            # {wait:ARM/PIECES}: total waiting time on those pieces, 4-5 pm, mean over ARM's seeds (from ed.xml)
            return F(round(f.waiting(v, WAIT_PIECES[ref])))
        if k == "mgeh":
            # mean GEH over the count sites, as results.csv records it for that arm
            mm = re.search(r"mean_geh=([0-9.]+)", f.result(v).get("note", ""))
            if not mm:
                raise FactsError(f"{m.group(0)}: results.csv has no mean_geh for {v}")
            out = F(float(mm.group(1)), ".2f")
            F.made.update(re.findall(r"\d+", out))   # '7.00': the guard reads the '00' on its own
            return out
        if k == "pflow":
            # {pflow:ARM/PIECES}: cars an hour on those pieces, 4-5 pm, mean over ARM's seeds (from ed.xml)
            return F(round(f.piece_flow(v, FLOW_PIECES[ref])))
        if k == "plan":
            # {plan:SEC_DIR}: cars an hour the trip list sends past the site, from the adopted arm's site table
            row = next((r for r in f.site_table() if r["site"] == v.replace("_", " ")), None)
            if row is None:
                raise FactsError(f"{m.group(0)}: not in the site table")
            return F(round(float(row["plan"])))
        if k in ("site", "count", "flow"):
            # {site:SEC_DIR} the count site in words, {count:SEC_DIR} its 4-5 pm count, {flow:ARM/SEC_DIR} the
            # arm's mean 4-5 pm flow there over its seeds (review 30 / r28: the target counts, from the runs)
            key = ref if k == "flow" else v
            sec, _, dr = key.rpartition("_")
            site = next((x for x in f.sites if x["section"] == sec and x["dir"] == dr), None)
            if site is None:
                raise FactsError(f"{m.group(0)}: no count site {sec} {dr}")
            if k == "site":
                name = f.site_label(site)
                F.made.update(re.findall(r"\d+", name))
                return html.escape(name)
            if k == "count":
                return F(round(site["hourly"][str(HOUR)]))
            return F(round(f.score(v)["mean_flow"][site["edge"]]))
        if k in ("gain", "newpass"):
            # review 30: pair the same seeds. {gain:ARM/REF} names the reference arm (for fresh seeds: the base arm
            # run on the same seeds); {gain:ARM} uses the milestone before ARM. Stop unless the seeds match.
            arms = [m[1] for m in MILESTONES]
            if ref is None:
                if v not in arms or arms.index(v) == 0:
                    raise FactsError(f"{{{k}:{v}}}: {v} is not a milestone after the first; name a reference arm")
                ref = arms[arms.index(v) - 1]
            now, before = f.score(v), f.score(ref)
            if now.get("seed_ids") != before.get("seed_ids"):
                raise FactsError(f"{{{k}:{v}}}: {v} ran seeds {now.get('seed_ids')} and {ref} ran {before.get('seed_ids')}; "
                                 f"name a reference arm on the same seeds, as {{{k}:{v}/REF}}")
            if k == "gain":
                d = [F(round(a - b), "+d") for a, b in zip(now["per_seed"], before["per_seed"])]
                return ", ".join(d[:-1]) + " and " + d[-1] if len(d) > 1 else d[0]
            names = [f.site_label(s) for i, s in enumerate(f.sites)
                     if all(g[i] < 5 for g in now["gs"]) and sum(g[i] < 5 for g in before["gs"]) <= 1]
            if not names:
                raise FactsError(f"{{newpass:{v}}}: no site newly passes in every seed")
            for n in names:   # names come from the network, not typed
                F.made.update(re.findall(r"\d+", n))
            return " and ".join(html.escape(n) for n in names)
        raise FactsError(f"unknown token {{{k}:{v}}}")
    return re.sub(r"\{(\w+):(\w+)(?:/(\w+))?\}", one, text)


def changes_html(f: Facts, F: Fill) -> str:
    out = []
    for src, text in CHANGES:
        if src.startswith("sites:"):
            when = "Counts"     # a change of the count-site file (review 30)
        elif src.startswith("git:"):
            when = commit_time(src[4:])
        elif src in f.results:
            when = f.when(src)
        else:
            when = src
        out.append(f"<li><time>{html.escape(when)}</time>{tokens(text, f, F)}</li>")
    return "".join(out)


def site_causes_png(rows: list[dict], seeds: int, out: Path) -> None:
    """Why count sites miss, by road: stacked bars from the arm's site table (site_table.py)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    kinds = [("", "passes", "#257de0", "white"), ("plan off", "demand asks for too few cars", "#f47230", "#1d2330"),
             ("held out", "cars stuck waiting at an entrance", "#00b894", "#1d2330"),
             ("lost on way", "cars held in a queue on the way", "#f2a600", "#1d2330"),
             ("plan over", "demand asks for too many cars", "#b0446a", "white"),
             ("too many", "too many cars", "#9e9e9e", "#1d2330")]
    by = defaultdict(Counter)
    for r in rows:
        by[r["corridor"]][r["cause"]] += 1
    roads = sorted(by, key=lambda k: (-sum(by[k].values()), k))[::-1]
    fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=150)
    for yi, rd in enumerate(roads):
        left = 0
        for key, _, col, ink in kinds:
            n = by[rd][key]
            if not n:
                continue
            ax.barh(yi, n, left=left, color=col, edgecolor="white", linewidth=2, height=0.62)
            ax.text(left + n / 2, yi, str(n), ha="center", va="center", fontsize=10, fontweight="bold", color=ink)
            left += n
    ax.set_yticks(range(len(roads)), roads, fontsize=11)
    ax.set_xlabel("count sites", color="#666666", fontsize=11)
    ax.tick_params(colors="#666666")
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
    from matplotlib.patches import Patch
    ax.legend([Patch(color=c) for _, _, c, _ in kinds], [t for _, t, _, _ in kinds], loc="lower right",
              frameon=False, fontsize=10)
    ax.set_title(f"Why count sites miss, by road ({len(rows)} sites, 4–5 pm, {seeds} runs)", loc="left",
                 fontsize=13, fontweight="bold", color="#1d2330")
    fig.tight_layout()
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def jam_legend_html(leg: dict, F: Fill) -> str:
    """the jam map's legend as page text (review 21: in the GIF it was about 6 px high on a phone)."""
    sw = lambda col, w, dash=False: (f'<i class="sw" style="height:{3 * w:.1f}px;background:{col}"></i>' if not dash else
                                     f'<i class="sw dash" style="border-top-color:{col}"></i>')
    rows = "".join(f"<tr><td>{sw(c, w)}</td><td><b>{html.escape(n)}</b></td><td>{html.escape(a)}</td>"
                   f"<td>{html.escape(b)}</td></tr>"
                   for c, w, (n, a, b) in zip(leg["colours"], leg["widths"], leg["rows"]))
    for row in leg["rows"]:   # the class bands are jam_map.py's own (LEGEND_ROWS), carried in the legend file
        for cell in row:
            F.made.update(re.findall(r"\d+", cell))
    km = leg["frame_km"]          # review 26: the GIF's quarter-hour frames, not the PNG's half-hours
    # review 30: compare with 3:30-3:45, not the first quarter-hour, when the roads are still filling from empty
    first, last = km[min(2, len(km) - 2)], km[-1]
    s = leg["sites"]
    dots = (f'<li><svg class="mk" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6" fill="{leg["colours"][0]}" '
            f'stroke="#1d2330" stroke-width="1.6"/></svg> matches (GEH under 5): {F(s[0])}</li>'
            f'<li><svg class="mk" viewBox="0 0 16 16"><rect x="2.5" y="2.5" width="11" height="11" fill="{leg["colours"][1]}" '
            f'stroke="#1d2330" stroke-width="1.6"/></svg> close (5–10): {F(s[1])}</li>'
            f'<li><svg class="mk" viewBox="0 0 16 16"><path d="M3 3 13 13M13 3 3 13" stroke="#1d2330" stroke-width="5.5" '
            f'stroke-linecap="round"/><path d="M3 3 13 13M13 3 3 13" stroke="{leg["colours"][3]}" stroke-width="3" '
            f'stroke-linecap="round"/></svg> misses (over 10): {F(s[2])}</li>') if s else ""
    return f"""
  <p class="small"><b>{F(last[2][3], '.1f')} km</b> of main road had a standing queue at {last[0]}–{last[1]} pm, the
  last frame. At {first[0]}–{first[1]} it was {F(first[2][3], '.1f')} km. The first half-hour is left out of
  that comparison: the roads are still filling then. Each frame is a quarter-hour; the colours are the same in
  every frame.</p>
  <h3 class="lh">Roads</h3>
  <div class="tw"><table class="leg"><thead><tr><th></th><th></th><th>Between lights: speed</th>
  <th>Last {F(round(leg['approach_m']))} m into a light: delay per car</th></tr></thead><tbody>{rows}</tbody></table></div>
  <p class="small">A red light slows every approach. So in the last {F(round(leg['approach_m']))} m before a light,
  the colour says how many light cycles a car loses in those {F(round(leg['approach_m']))} m, not how fast it moves.
  Where the road behind is queued, the last {F(round(leg['approach_m']))} m are drawn at least as dark as that queue.
  The worse the colour, the thicker the line.</p>
  <ul class="keys">
   <li><span class="tri">▲</span> each direction is drawn on its own side of the road, on the right as you drive it.
   The arrows show which way it runs.</li>
   <li>{sw(leg['cut'], 1.2)} cut-through: a busy side street where almost no trip starts or ends. Other side streets
   are drawn only where they hold a standing queue.</li>
   <li>{sw(leg['muted'], 1, True)} {html.escape(leg['key_starved'])}</li>
   <li><span class="tri">△</span> {html.escape(leg['key_lift'])}</li>
   <li><span class="bdg">🚗 120 waiting</span> {html.escape(leg['key_badge'])}</li>
  </ul>
  <h3 class="lh">Count sites, {leg['site_hour'][0]}–{leg['site_hour'][1]} pm, in this one run (the last
  {F(leg['site_frames'])} frames)</h3>
  <ul class="keys">{dots}</ul>
  <p class="small">{html.escape(leg['footer'])}</p>"""


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="apple-touch-icon" href="../icon-180.png">
<link rel="icon" type="image/png" href="../icon-512.png">
<meta name="apple-mobile-web-app-title" content="YYC Traffic">
<title>Calgary traffic model · progress</title>
<meta name="description" content="How well a traffic simulation of south Calgary matches real counts, with pictures of where it jams.">
<style>
  :root { --bg:#eef0f3; --sheet:#fff; --ink:#1d2330; --muted:#687182; --line:#e3e6eb; --accent:#257de0;
    --band:rgba(37,125,224,.10); --shadow:0 2px 12px rgba(20,24,36,.10); }
  @media (prefers-color-scheme: dark) { :root { --bg:#1b1d22; --sheet:#22252c; --ink:#eef0f4; --muted:#9aa1ad;
    --line:#343843; --accent:#338ced; --band:rgba(51,140,237,.16); --shadow:0 2px 12px rgba(0,0,0,.4); } }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
    font:16px/1.5 Inter, "Segoe UI", system-ui, -apple-system, Roboto, sans-serif; }
  main { max-width:760px; margin:0 auto; padding:max(16px, env(safe-area-inset-top)) 14px 40px; }
  header h1 { font-size:26px; line-height:1.2; margin:8px 0 6px; }
  header p { color:var(--muted); margin:0 0 14px; }
  .card { background:var(--sheet); border-radius:16px; box-shadow:var(--shadow); padding:16px; margin:14px 0; }
  .card h2 { font-size:19px; margin:0 0 8px; }
  .ask { border:2px solid #c75a00; }
  ol.qs textarea { display:block; width:100%; box-sizing:border-box; margin-top:8px; font:inherit; font-size:16px; padding:8px 10px;
    border-radius:10px; border:1.5px solid var(--line); background:transparent; color:inherit; }
  .pick { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:8px; }
  .pick button { font:inherit; font-size:14px; padding:8px 12px; min-height:40px; border-radius:999px; border:1.5px solid var(--line);
    background:transparent; color:inherit; cursor:pointer; }
  .pick button.on { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:700; }
  #qcopy { width:100%; border:0; font:inherit; cursor:pointer; margin-top:6px; } ol.qs { padding-left:20px; margin:8px 0; } ol.qs li { margin:0 0 12px; }
  .stats { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }
  .stat b { display:block; font-size:28px; line-height:1.1; }
  .stat span { color:var(--muted); font-size:13px; }
  img { width:100%; height:auto; border-radius:10px; display:block; }
  .btn { display:block; text-align:center; background:var(--accent); color:#fff; text-decoration:none;
    font-weight:700; padding:14px; border-radius:12px; margin-top:12px; }
  .small { color:var(--muted); font-size:13px; }
  .note { background:var(--band); border-radius:10px; padding:8px 10px; font-size:14px; margin:10px 0 4px; }
  a { color:var(--accent); }
  svg { width:100%; height:auto; display:block; }
  svg .grid { stroke:var(--line); stroke-width:1; }
  svg .band { fill:var(--band); }
  svg .axis, svg .xl, svg .note { fill:var(--muted); font-size:11.5px; }
  svg .line { fill:none; stroke:var(--accent); stroke-width:2.5; stroke-linejoin:round; }
  svg .dot { fill:var(--accent); stroke:var(--sheet); stroke-width:2; }
  svg .hit { fill:transparent; }
  svg .val { fill:var(--ink); font-size:14px; font-weight:700; }
  details { margin-top:8px; } summary { cursor:pointer; color:var(--muted); font-size:14px; }
  table { border-collapse:collapse; width:100%; font-size:14px; margin-top:8px; }
  th, td { text-align:left; padding:6px 4px; border-bottom:1px solid var(--line); vertical-align:top; }
  .tw { overflow-x:auto; }
  table.ms { font-size:13px; } table.ms th, table.ms td { padding:6px 3px; } table.ms .nt { display:block; color:var(--muted); font-size:12.5px; margin-top:2px; }
  table.ms td:nth-child(2) { white-space:nowrap; }
  table.leg { font-size:13.5px; } table.leg th { font-weight:600; color:var(--muted); font-size:12.5px; }
  table.leg td:first-child { width:30px; vertical-align:middle; }
  i.sw { display:inline-block; width:26px; border-radius:3px; vertical-align:middle; }
  i.sw.dash { height:0; border-top:2px dashed; border-radius:0; }
  h3.lh { font-size:15px; margin:12px 0 2px; }
  ul.keys { list-style:none; padding:0; margin:6px 0; font-size:14px; } ul.keys li { margin:6px 0; }
  svg.mk { display:inline-block; width:16px; height:16px; vertical-align:-3px; margin-right:4px; }
  .tri { display:inline-block; width:26px; text-align:center; font-weight:700; }
  .bdg { display:inline-block; border:1.5px solid var(--ink); border-radius:7px; padding:0 5px; font-size:12px; font-weight:700;
    background:#fff; color:#1d2330; white-space:nowrap; }
  ol.log { list-style:none; padding:0; margin:0; }
  ol.log li { padding:10px 0; border-bottom:1px solid var(--line); }
  ol.log li:last-child { border-bottom:0; }
  ol.log time { display:block; color:var(--muted); font-size:13px; font-weight:600; }
  ul { padding-left:20px; margin:6px 0; } li { margin:4px 0; }
  footer { color:var(--muted); font-size:12.5px; margin-top:22px; }
  .built { margin:0; }
  #jamstill { width:100%; height:auto; border-radius:10px; display:block; }
  .pbtn { font:inherit; font-size:14px; font-weight:700; min-height:40px; padding:8px 14px; margin-top:8px; border-radius:999px;
    border:1.5px solid var(--line); background:transparent; color:inherit; cursor:pointer; }
</style>
</head>
<body>
<main>
<header>
  <p class="small built">__BUILT__</p>
  <h1>Calgary traffic model</h1>
  <p>A traffic simulation of south Calgary (Macleod Trail, Blackfoot, Glenmore, Elbow and Heritage), 3–5 pm on a weekday,
  checked against the City's traffic counts.</p>
</header>

<section class="card ask">
  <h2>Your input wanted</h2>
  <p>Questions only you can answer from driving here. Type a word or two, or tap "I don't know" or "I'll find out".
  Your answers stay saved on this phone. When you're ready, copy them and paste them to Claude.</p>
  <ol class="qs">__QUESTIONS__</ol>
  <button id="qcopy" class="btn">Copy my answers</button><p id="qcopied" class="small" aria-live="polite"></p>
  <p class="small">Answered questions move to "What changed" with what was done about them.</p>
</section>

<section class="card">
  <h2>How the drivers behave</h2>
  <p>Every assumption the model makes about drivers, in plain words, marked for whether it matches Calgary driving.
  It also counts the odd effects they cause, like hard braking and cars stuck in the wrong lane.</p>
  <a class="btn" href="drivers.html">Open the driver sheet</a>
</section>

<section class="card">
  <h2>Where it stands</h2>
  <div class="stats">
    <div class="stat"><b>__G5__</b><span>of __NSITES__ counted roads within GEH 5 (a close match); __G5RANGE__ across the __SEEDS__ runs (seeds __SEEDIDS__)</span></div>
    <div class="stat"><b>__G10__</b><span>within GEH 10 (a fair match)</span></div>
    <div class="stat"><b>__EVERY__</b><span>of the __NSITES__ pass in every one of the __SEEDS__ runs</span></div>
  </div>
  <p class="small">GEH is the usual traffic-engineering test of a modelled flow against a count; under 5 counts as a match.
  Each score is the mean of __SEEDS__ runs of the model with different random traffic.__DROP__
  For this area a realistic best is about __C0__–__C1__%, because some counts disagree with each other.</p>
</section>

<section class="card">
  <h2>Where it jams</h2>
  <div class="gifw"><a href="jam_map.gif"><img id="jamgif" src="jam_map.gif" __WH_jam_map.gif__ alt="Animated map of traffic on the model's roads, 3 to 5 pm, a quarter-hour a frame" loading="lazy"></a>
  <canvas id="jamstill" hidden aria-label="The jam map, paused"></canvas></div>
  <button id="jampause" class="pbtn" aria-pressed="false">❚❚ Pause</button>
  __JAMLEGEND__
  <p class="small"><a href="jam_map.png">The four half-hours side by side, full size</a></p>
</section>

<section class="card">
  <h2>Where the cars come from</h2>
  <a href="entrances.png"><img src="entrances.png" __WH_entrances.png__ alt="Map of the entrances, sized by cars per hour; red rings where cars wait to get in" loading="lazy"></a>
  <p><b>Where trips start and end.</b> About __EDGESHARE__ of the cars drive in at the edge of the map: __NENT__ main entrances,
  led by Glenmore from both sides and Macleod from the north and south. The other __INSHARE__ start on side streets
  or inside the map, at homes, offices and malls. In all, trips start on about __NROADS__ different roads. They end the same way,
  leaving at an edge or stopping inside.</p>
  <p><b>How many cars go where.</b> The model first lists every reasonable trip: through trips (for example Glenmore end to end),
  trips coming in, trips going out, and local ones. Each gets a sensible route. A SUMO tool then chooses how many cars take each one,
  so the totals on every counted road match the City's traffic counts (2019–2024). Where a count is a two-way total, the City's turning counts at intersections decide how it splits between the two directions.
  Daily counts become 4–5 pm numbers using each road's own hour-by-hour shares, from the count audit.</p>
  <p><b>When they leave.</b> The table is filled hour by hour, and within each hour departures are spaced evenly,
  about __P15LO__–__P15HI__ cars every 15 minutes, highest around __PEAK__. There's no rush of cars all at once at 3 pm.</p>
  <p><b>"Waiting to get in."</b> When a car's departure time comes, it appears on its first road. If that road is full of queued
  cars, it waits off the map until there's room. Those cars are real demand that can't get onto the map.</p>
  <p><b>Too few cars vs. cars stuck outside.</b> On <b>Blackfoot</b> the problem is the plan itself: __BFPLAN__ of the
  __PLANOFF__ sites where the trip list asks for the wrong number of cars are on Blackfoot, and __BFUNDER__ of those ask
  for fewer cars than were counted. Going south, the City's counters jump by about 800 cars an hour between two
  counts, and the fit can't match both with the trips it has. At <b>Elbow Drive</b> the cars
  exist, about __ELBOWH__ an hour, but the first stretch inside the map can't take them all, so some wait outside:
  __ELBOWW__ were still waiting at the end of the 2-hour run, of __NEVER__ at all entrances.</p>
</section>

<section class="card">
  <h2>Drive along</h2>
  <p>Real sampled trips through the model, on a street map: tap one to see where it was slow and where it stood still.</p>
  <a class="btn" href="drive.html">Open the drive-along map</a>
</section>

<section class="card">
  <h2>Score over time</h2>
  <p class="small">The first score on today's __NSITES__ count sites, then one point per adopted change. Every point
  is scored on the same count-site file (count sites __SITESHA__), so the line is one ruler.</p>
  __CHART__
  <p class="note"><b>Why the line starts at __FIRST__.</b> An earlier version, on Dec 22, scored 23% on an older, rougher
  set of counts, on which even a perfect model would miss many. The two aren't comparable: the first run on this chart
  scored __OLDSAME__ on the old counts and __FIRST__ on today's.</p>
  <details open><summary>What each step was</summary>__TABLE__</details>
</section>

<section class="card">
  <h2>What the misses have in common</h2>
  <a href="site_causes.png"><img src="site_causes.png" __WH_site_causes.png__ alt="Bar chart: why count sites miss, by road" loading="lazy"></a>
  <ul>
    <li>__ALLMISS__ miss is the model having <b>too few cars</b>; __OVERLINE__.</li>
    <li>The biggest single cause: the trip list asks for too few cars, and the model delivers exactly what it is asked.
    __BFPLAN__ of these __PLANOFF__ sites are on Blackfoot Trail.</li>
    <li>Next: __HELD__ sites miss because cars bound for them are still waiting to get in at an entrance, mostly Elbow Drive.
    They are on __HELDROADS__.</li>
  </ul>
  <p class="small">A miss is a site whose mean over the __SEEDS__ runs is outside GEH 5. <a href="site_table.csv">The table behind this chart</a> (one row per count site, from these
  runs).</p>
</section>

<section class="card">
  <h2>What changed</h2>
  <ol class="log">__CHANGES__</ol>
</section>

<footer>
  __BUILT__ Pictures and the odd-effects counts from run __RUN__ (__HASHES__), the first of the __SEEDS__ runs
  of the adopted model; scores and the chart of misses from all __SEEDS__. Background maps: Esri, HERE, Garmin, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>
  contributors. Traffic counts and signals: City of Calgary Open Data and CalTRACS turning counts. Simulation:
  <a href="https://eclipse.dev/sumo/">Eclipse SUMO</a>. Code: <a href="__REPO__">calgary-traffic on GitHub</a>.
  <a href="../">Home</a> · <a href="../counts.html">City traffic counts and crashes map</a>.
</footer>
</main>
<script>
(() => {
  // review 26: the GIF can be held still. Paused, the frame on screen is copied to a canvas and shown instead.
  const img = document.getElementById("jamgif"), still = document.getElementById("jamstill"),
        btn = document.getElementById("jampause");
  btn.addEventListener("click", () => {
    const pause = still.hidden;
    if (pause && !(img.complete && img.naturalWidth)) return;   // not loaded yet: nothing to hold
    if (pause) {
      still.width = img.naturalWidth; still.height = img.naturalHeight;
      still.getContext("2d").drawImage(img, 0, 0);
    }
    still.hidden = !pause; img.parentElement.hidden = pause;
    btn.textContent = pause ? "▶ Play" : "❚❚ Pause"; btn.setAttribute("aria-pressed", pause);
  });
})();
(() => {
  const KEY = "questions-answers-v1";
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
  const store = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) {} };
  const LABEL = {dunno: "I don't know", later: "I'll find out"};
  const qs = [...document.querySelectorAll("ol.qs li")];
  function paint() {
    qs.forEach(li => {
      const a = saved[li.dataset.q] || {};
      li.querySelector("textarea").value = a.text || "";
      li.querySelectorAll(".pick button").forEach(b => {
        const on = a.pick === b.dataset.a; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on);
      });
    });
  }
  qs.forEach(li => {
    const k = li.dataset.q;
    li.querySelector("textarea").addEventListener("input", e => {
      saved[k] = Object.assign({}, saved[k], {text: e.target.value}); store();
    });
    li.querySelectorAll(".pick button").forEach(b => b.addEventListener("click", () => {
      const cur = (saved[k] || {}).pick;
      saved[k] = Object.assign({}, saved[k], {pick: cur === b.dataset.a ? null : b.dataset.a}); store(); paint();
    }));
  });
  document.getElementById("qcopy").addEventListener("click", async () => {
    const lines = qs.map(li => {
      const a = saved[li.dataset.q] || {};
      const parts = [(a.text || "").trim(), a.pick ? LABEL[a.pick] : ""].filter(Boolean);
      return parts.length ? "- " + li.dataset.q + "\\n  " + parts.join(" / ") : null;
    }).filter(Boolean);
    const text = "My answers to the traffic questions:\\n" + (lines.join("\\n") || "(none yet)");
    const msg = document.getElementById("qcopied");
    try { await navigator.clipboard.writeText(text); }
    catch (e) { const t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select();
                document.execCommand("copy"); t.remove(); }
    msg.textContent = "Copied " + lines.length + " answers. Paste them to Claude.";
  });
  paint();
})();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- driver sheet
VERDICT = {"matches": ("Matches Calgary driving", "ok"), "probably not": ("Probably not", "no"),
           "unknown": ("Unknown", "unk"), "model shortcut": ("Model shortcut", "short")}

# Jaime's answers given in chat (her own picks in the browser override these)
PREFILL = {"Merging where a lane ends": "no", "Red light": "no", "Patience at side streets": "no"}


def driver_rows(f: Facts, F: Fill) -> list[tuple]:
    """(topic, what the drivers do, setting, verdict, note), every setting read from the run."""
    v = f.vtype
    num = lambda k, d: float(v.get(k, d))
    tau, gap, sigma = num("tau", 1.0), num("minGap", 2.5), num("sigma", 0.5)
    acc, dec = num("accel", 2.6), num("decel", 4.5)
    sf = re.match(r"normc\(([\d.]+),([\d.]+),([\d.]+),([\d.]+)\)", v.get("speedFactor", ""))
    sd, lo, hi = (float(sf.group(2)), float(sf.group(3)), float(sf.group(4))) if sf else (0.0, 1.0, 1.0)
    strat, coop, gain = num("lcStrategic", 1), num("lcCooperative", 1), num("lcSpeedGain", 1)
    keep, assertive, imp = num("lcKeepRight", 1), num("lcAssertive", 1), num("impatience", 0)
    red = num("jmDriveAfterRedTime", -1)
    step = float(f.arg("--step-length", "1"))
    prob = float(f.arg("--device.rerouting.probability"))
    period = float(f.arg("--device.rerouting.period"))
    adapt = float(f.arg("--device.rerouting.adaptation-steps", "180")) * float(f.arg("--device.rerouting.adaptation-interval", "1"))
    thr = float(f.arg("--device.rerouting.threshold.factor", "1"))
    prio = float(f.arg("--weights.priority-factor", "0"))
    blocker = float(f.arg("--ignore-junction-blocker"))
    tele = float(f.arg("--time-to-teleport"))
    g = lambda x: F(x, "g")
    dl = f.depart_lanes()
    return [
        ("Which lane a car starts in", "A car starts in a lane that leads where it's going. On a freeway entrance it "
                                       "takes any free lane instead, so the cars don't all queue in one lane.",
         f'start lane "best" for {F(dl["best"])} cars, "free" for {F(dl["free"])} that start on a freeway',
         "matches", "Before, every car took any free lane and many then had to change lanes at once."),
        ("Following distance", f"Keep about {g(tau)} second of travel time to the car ahead, plus {g(gap)} m when stopped.",
         f"SUMO's standard Krauss driver, {g(tau)} s gap", "matches", "Typical city gaps are 1–1.5 s."),
        ("Dawdling", "Each second, a driver may speed up a little less than they could, so traffic isn't perfectly smooth.",
         f"imperfection {g(sigma)} (SUMO's default is {g(0.5)})", "unknown", ""),
        ("Speed", f"Each driver picks a personal speed of the posted limit plus or minus about {g(round(sd * 100))}% "
                  f"({g(round(lo * 100))}–{g(round(hi * 100))}%).",
         f"City speed limits; spread ±{g(round(sd * 100))}%", "unknown",
         "Many Calgary drivers go 10-15 km/h over on Macleod and Glenmore, so the model may be a little slow."),
        ("Reaction time", f"No separate reaction delay: drivers look and decide every {g(step)} s, and the gap covers reacting.",
         f"{g(step)} s steps", "matches", ""),
        ("Speeding up and braking", f"Pull away briskly (0 to 50 km/h in about {g(round(50 / 3.6 / acc))} s); brake "
                                    f"comfortably at up to {g(dec)} m/s².",
         f"accel {g(acc)}, decel {g(dec)} m/s²", "matches", ""),
        ("Getting into the right lane", "Drivers change into their turning lane late, close to the turn (they look less "
                                        "far ahead than SUMO's default). If they can't get in, they stop at the end of "
                                        "the lane and wait for a gap.",
         f"strategic {g(strat)} (adopted Dec 23; SUMO's default is {g(1)})", "probably not",
         "Real drivers force their way in, or carry on and turn later; the model's drivers wait politely."),
        ("Letting people in", "Drivers will slow down to open a gap for someone changing lanes.",
         f"cooperative {g(coop)}" + (" (the most willing)" if coop >= 1 else ""), "matches",
         "Fits busy times, when most people let one in."),
        ("Squeezing into gaps", "Drivers accept lane-change gaps tighter than SUMO's default.",
         f"assertive {g(assertive)} (raised Dec 23)", "unknown", "Raised after you said drivers are pushy."),
        ("Passing slower cars", f"Drivers change lanes to get past slower cars, at {g(round(gain * 100))}% of SUMO's "
                                "usual eagerness.", f"speed gain {g(gain)}", "unknown", ""),
        ("Keeping right", "Drivers don't move back to the right lane after passing." if keep == 0 else
         "Drivers move back to the right lane after passing.", f"keep right {g(keep)}" + (" (off)" if keep == 0 else ""),
         "matches", "Normal for city roads here."),
        ("Merging where a lane ends", "Drivers leave the merge late, but they still merge as soon as they see a gap. "
                                      "Nowhere in the model do drivers use both lanes and take turns at the merge point "
                                      "(a zipper).",
         f"lane changes later (strategic {g(strat)}, the same setting as above); no zipper merges", "probably not",
         "Jaime: people go all the way to the end, then get in. Late lane changes tested and kept; "
         "they don't make a zipper."),
        ("Left turns on a green ball", "Drivers turn only when oncoming cars are far enough away, using SUMO's standard "
                                       "gap rules. A driver waiting inside the intersection can finish the turn when the "
                                       "light changes.",
         "SUMO's gap rules (default)", "unknown",
         "Real drivers often take the last left or two on the yellow; how closely the model copies that hasn't been checked."),
        ("Right on red", "Where it's allowed, drivers stop, then go when there's a gap.", "allowed where signs allow",
         "matches", ""),
        ("Yellow light", "A driver stops if they can stop comfortably, otherwise goes through.", "default", "matches", ""),
        ("Red light", "Nobody ever goes through a red." if red < 0 else
         f"Drivers may enter up to {g(red)} s into the red.", "never" if red < 0 else f"{g(red)} s", "probably not",
         "Jaime: sometimes people run a red. Tested: it caused far too much hard braking, so not kept for now."),
        ("Patience at side streets", "A driver waiting at a stop sign gets pushier the longer they wait.",
         f"impatience {g(imp)}, assertive {g(assertive)} (since Dec 23)", "probably not",
         "Jaime: drivers can be pushy and impatient. Tested and kept: fewer stuck cars."),
        ("Rerouting", f"{'Half' if prob == 0.5 else g(round(prob * 100)) + '%'} of the cars have a navigation app. Every "
                      f"{g(period / 60)} minutes they check the last {g(adapt / 60)} minutes of travel times, and switch if "
                      f"another route is at least {g(round((1 - 1 / thr) * 100))}% faster. Routes favour main roads over "
                      "side streets.",
         f"{g(round(prob * 100))}% of cars, {g(period / 60)} min, {g(round((1 - 1 / thr) * 100))}% faster, main roads ×{g(prio)}",
         "unknown", ""),
        ("A car stuck in the intersection", f"If a car sits in the intersection for {g(blocker)} s, the others treat it "
                                            "as if it weren't there and drive through.",
         f"{g(blocker)} s", "model shortcut", "This stops one stuck car locking up a whole junction."),
        (f"Stuck for {g(tele / 60)} minutes", f"A car that hasn't moved for {g(tele / 60)} minutes is lifted off the road "
                                              "and put back further along its route.",
         f"{g(tele / 60)} min", "model shortcut", "Shown on the jam map as triangles."),
        ("Crashes", "Cars can't really crash. When the road shapes force two cars to overlap, one is lifted off and put "
                    "back further along.", "default", "model shortcut", ""),
    ]


def funny_rows(f: Facts, F: Fill) -> list[tuple]:
    """odd effects in the diag seed, with places, from stats.xml and sumo.log."""
    st, ev = f.stats_seed(f.arm, f.diag_seed), f.events
    mv = ev["moved"]
    t = lambda c: top(c, 3, F)
    clo, chi = f.span(f.arm, "collisions")
    blo, bhi = f.span(f.arm, "braking")
    w = f.weaves()
    lane, n_top = ev["crash_lanes"].most_common(1)[0] if ev["crash_lanes"] else ("", 0)
    top_m = f.net.getEdge(lane).getLength() if lane and f.net.hasEdge(lane) else 0.0
    top_name = f.lane_street(lane + "_0") if lane else ""
    return [
        ("Cars moved on after standing 5 minutes", F(st["stuck"]),
         f"{F(st['jam'])} in ordinary jams ({t(mv['jam'])}); {F(st['wrongLane'])} stuck in the wrong lane, unable to get "
         f"into their turning lane ({t(mv['wrong lane'])}); {F(st['yield'])} waiting to pull out that never found a gap "
         f"({t(mv['yield'])}). Across the {F(f.seeds)} runs: {F.span(*f.span(f.arm, 'stuck'))}."),
        ("Hard braking (\"slammed on the brakes\")", F(st["braking"]),
         f"{t(ev['brake'])}. The hardest was {F(ev['max_decel'], 'g')} m/s²"
         + (", a full emergency stop" if ev["max_decel"] >= 9 else "") +
         f". Usually a car cutting into a gap that's too short, or a light changing. Across the {F(f.seeds)} runs: "
         f"{F.span(blo, bhi)}."),
        ("\"Crashes\" (cars overlapping)", F(st["collisions"]),
         f"{F.span(clo, chi)} a run across the {F(f.seeds)} runs. Far too many. Real life: the City's incident feed has about "
         "1 reported crash on these roads per 10 weekday afternoons, 3–5 pm (121 in 5 years, most at Glenmore &amp; "
         "Blackfoot). The feed misses minor ones, so the true number is somewhat higher, but nowhere near this. "
         f"The model's are quirks, not real crashes: {F(n_top)} of this run's {F(st['collisions'])} are on one "
         f"{F(round(top_m))} m piece of {top_name or 'an unnamed link'}, where cars bump into each other. Each car is "
         "lifted off and put back. "
         f"By place: {t(ev['crash'])}. The pushier drivers raised it to {tokens('{col:r19_late}', f, F)} a run; "
         f"rebuilding two junctions brought it back to {F.span(clo, chi)}."),
        ("Trouble at the Glenmore merges and weaves", F(w["stuck"]),
         f"Cars stuck there for 5 minutes: {F(w['stuck'])}. Across the {F(w['pieces'])} weave and merge pieces measured "
         f"from photos, the 4–5 pm average speed is {F(round(w['kmh_min']))}–{F(round(w['kmh_max']))} km/h. "
         f"{F(w['crash'])} of the crashes above are on these pieces."),
    ]


def funny_examples(f: Facts, F: Fill) -> list[str]:
    """two examples of the odd effects, with the street and the count from this run (review 30: the street names
    were typed, and in r26 all the wrong-lane cars were on Macleod, not Southland)."""
    mv = f.events["moved"]
    out = []
    if mv["yield"]:
        road, n = mv["yield"].most_common(1)[0]
        out.append(f"On {road}, a driver waits to pull out into traffic. The model's driver only goes when there's a "
                   f"proper gap, and nobody waves them in. After 5 minutes the model lifts them out. In this run that "
                   f"happened {F(n)} times on {road}. A real driver would have nosed in.")
    if mv["wrong lane"]:
        road, n = mv["wrong lane"].most_common(1)[0]
        tot = sum(mv["wrong lane"].values())
        out.append(f"On {road}, a driver who needs a turning lane is stuck in the queue beside it. A real driver "
                   f"squeezes in; the model's driver waits at the end of its lane until it's moved on. In this run "
                   f"{F(n)} of the {F(tot)} cars stuck in the wrong lane were on {road}.")
    return out

DRIVER_TEST = ("<p><b>Tested: pushier drivers.</b> We made drivers squeeze into tighter gaps and get impatient the longer "
               "they wait. Over 5 runs, {g5:r18_pushy} of counted roads matched, against {g5:r17_len} before. Cars stuck "
               "for 5 minutes fell from {stuck:r17_len} to {stuck:r18_pushy}, and cars waiting to get onto the map fell "
               "from {notin:r17_len} to {notin:r18_pushy}. It's kept.</p>"
               "<p><b>Tested: late merging.</b> Drivers now leave lane changes until later, as you described. "
               "{g5:r19_late} of counted roads matched, up from {g5:r18_pushy}, and fewer cars were left waiting to get "
               "in. It's kept. On its own each change was within run-to-run noise; the two together pass the 5-run "
               "rule. It doesn't make drivers take turns at the Glenmore on-ramps, though; a true zipper needs a change "
               "to how the merges are built.</p>"
               "<p><b>Tested: red-light running.</b> Letting drivers enter up to half a second into the red made hard "
               "braking jump from {brake1:r18_pushy} to {brake1:r19_red} in one run, and the score didn't improve. "
               "It's not kept.</p>")


def drivers_html(css: str, f: Facts, F: Fill, built: str) -> tuple[str, list, list, list]:
    drivers, funny = driver_rows(f, F), funny_rows(f, F)
    st = f.stats_seed(f.arm, f.diag_seed)
    w = f.weaves()
    rows = "".join(
        f'<li><div class="top"><b>{html.escape(t)}</b><span class="v {VERDICT[v][1]}">{VERDICT[v][0]}</span></div>'
        f'<p>{html.escape(d)}</p><p class="small">Setting: {html.escape(s)}{(" · " + html.escape(n)) if n else ""}</p>'
        f'<div class="pick" data-k="{html.escape(t)}"><span class="small">You:</span>'
        f'<button data-a="yes">Matches</button><button data-a="no">Doesn\'t match</button><button data-a="unsure">Not sure</button></div></li>'
        for t, d, s, v, n in drivers)
    fun = "".join(f"<tr><td>{t}</td><td><b>{n}</b></td><td>{wh}</td></tr>" for t, n, wh in funny)
    examples = funny_examples(f, F)
    ex = "".join(f"<li>{html.escape(x)}</li>" for x in examples)
    extra = """
  ul.dr { list-style:none; padding:0; margin:0; } ul.dr li { padding:12px 0; border-bottom:1px solid var(--line); }
  ul.dr li:last-child { border-bottom:0; } ul.dr p { margin:4px 0 0; }
  .top { display:flex; justify-content:space-between; gap:10px; align-items:baseline; }
  .v { font-size:12.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap; border:1.5px solid; }
  .v.ok { color:#0a7a2f; border-color:#0a7a2f; } .v.no { color:#b3261e; border-color:#b3261e; }
  .v.unk { color:var(--muted); border-color:var(--muted); } .v.short { color:#6a4ce2; border-color:#6a4ce2; }
  @media (prefers-color-scheme: dark) { .v.ok { color:#4ade80; border-color:#4ade80; } .v.no { color:#f28b82; border-color:#f28b82; }
    .v.short { color:#a99bf2; border-color:#a99bf2; } }
  td { vertical-align:top; }
  #copy { width:100%; border:0; font:inherit; cursor:pointer; margin-top:14px; }"""
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>How the model's drivers behave</title>
<style>{css}{extra}</style></head>
<body><main>
<p class="small"><a href="./">← Progress page</a></p>
<p class="small built">{built}</p>
<header><h1>How the model's drivers behave</h1>
<p>Every assumption the simulation makes about drivers, in plain words. Each one is marked with whether it seems to match
how people drive in Calgary. If you know better ("actually, drivers do this"), it can be changed and tested.</p></header>
<section class="card"><h2>The cars waiting at Elbow Drive aren't a merge problem</h2>
<p>The cars "waiting to get in" at Elbow Dr north aren't in a merge. The model has more cars heading for that entrance than the
first piece of road can hold, so they wait off the map. Part of that was the road: the loop from Elbow Dr to Lansdowne Ave had
one lane in the model instead of its two, and with both lanes about twice as many cars get in. The rest is how many cars the
model sends there, not how drivers merge. That part is being fixed in the demand.</p>
<p>Zipper merging does matter at the Glenmore merges and weaves, and at the 19 places where a lane ends outside a traffic light.
There, the model's drivers merge early, not zipper. Today that doesn't leave cars stuck: {F(w['stuck'])} were stuck 5 minutes on
the Glenmore weaves and merges in the latest run. It might once more cars use them.</p>{tokens(DRIVER_TEST, f, F)}</section>
<section class="card"><h2>The assumptions</h2>
<p class="small">Every setting below is read from the latest run of the adopted model ({html.escape(f.run_name)}).
Tap what you think for each one. Your picks stay saved on this phone. When you're done, copy them and paste them to Claude.
Answers you gave in chat are already filled in.</p>
<ul class="dr">{rows}</ul>
<button id="copy" class="btn">Copy my answers</button><p id="copied" class="small" aria-live="polite"></p></section>
<section class="card"><h2>Odd effects, counted</h2>
<p class="small">From one run of the adopted model ({html.escape(f.run_name)}), 3–5 pm, with {F(st['inserted'])} cars on
the road.</p>
<table><thead><tr><th>What</th><th>How many</th><th>Where</th></tr></thead><tbody>{fun}</tbody></table>
<h3>Two examples</h3><ul>{ex}</ul></section>
<script>
const PREFILL = {json.dumps(PREFILL)};
const KEY = "drivers-answers-v1";
let saved = {{}};
try {{ saved = JSON.parse(localStorage.getItem(KEY) || "{{}}"); }} catch (e) {{}}
const answers = Object.assign({{}}, PREFILL, saved);
const LABEL = {{yes: "Matches", no: "Doesn't match", unsure: "Not sure"}};
function paint() {{
  document.querySelectorAll(".pick").forEach(p => p.querySelectorAll("button").forEach(b => {{
    const on = answers[p.dataset.k] === b.dataset.a;
    b.classList.toggle("on", on); b.setAttribute("aria-pressed", on);
  }}));
}}
document.querySelectorAll(".pick button").forEach(b => b.addEventListener("click", () => {{
  const k = b.closest(".pick").dataset.k;
  answers[k] = answers[k] === b.dataset.a ? undefined : b.dataset.a;
  saved[k] = answers[k] || null;
  try {{ localStorage.setItem(KEY, JSON.stringify(saved)); }} catch (e) {{}}
  paint();
}}));
document.getElementById("copy").addEventListener("click", async () => {{
  const lines = [...document.querySelectorAll(".pick")].filter(p => answers[p.dataset.k])
      .map(p => "- " + p.dataset.k + ": " + LABEL[answers[p.dataset.k]]);
  const text = "My driver sheet answers:\\n" + (lines.join("\\n") || "(none picked yet)");
  const msg = document.getElementById("copied");
  try {{ await navigator.clipboard.writeText(text); msg.textContent = "Copied " + lines.length + " answers. Paste them to Claude."; }}
  catch (e) {{ const t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select();
         document.execCommand("copy"); t.remove(); msg.textContent = "Copied " + lines.length + " answers."; }}
}});
paint();
</script>
<footer>{built} Network {html.escape(f.net_sha)}, routes {html.escape(f.routes_sha)}. The simulation is <a href="https://eclipse.dev/sumo/">Eclipse SUMO</a>. "Setting" names are SUMO's own (lc… = lane changing).</footer>
</main></body></html>
"""
    return page, drivers, funny, examples


def drivers_md(drivers: list, funny: list, examples: list) -> str:
    out = ["# How the model's drivers behave", "",
           "Each assumption the simulation makes about drivers, and whether it seems to match Calgary driving.", "",
           "| What | What the model's drivers do | Setting | Calgary? | Note |", "|---|---|---|---|---|"]
    out += [f"| {t} | {d} | {st} | {VERDICT[v][0]} | {n} |" for t, d, st, v, n in drivers]
    out += ["", "## Odd effects, counted (one run, 3–5 pm)", "", "| What | How many | Where |", "|---|---|---|"]
    out += [f"| {t} | {n} | {w.replace('&amp;', '&')} |" for t, n, w in funny]
    out += ["", "Examples:", ""] + [f"- {x}" for x in examples]
    out += ["", "Generated by `scripts/build_viewer.py` from the adopted run (edit `driver_rows` there)."]
    return "\n".join(out) + "\n"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="the adopted arm's diag seed under <runs>/exp, e.g. r23_join5_s1")
    ap.add_argument("--runs", type=Path, default=SIM / "runs", help="folder holding exp/, results.csv and the site table")
    ap.add_argument("--pictures", type=Path, help="folder with jam_map.gif/.png/_legend.json, drive.html, entrances.png "
                                                  "(default: the run folder and <runs>)")
    ap.add_argument("--tables", type=Path, help="folder with site_table_<arm>.csv (default: <runs>)")
    ap.add_argument("--net", type=Path, help="the run's network (default: run.json's frozen copy)")
    ap.add_argument("--routes", type=Path, help="the run's route file (default: run.json's frozen copy)")
    a = ap.parse_args()
    built = built_line(a.run)
    try:
        f = Facts(a.runs, a.run, net=a.net, routes=a.routes)
        f.tables = a.tables or a.runs
        # review 26 (finding 1): the pages are built from the adopted model only. The newest milestone and the
        # newest change entry must name the arm being built, so the chart, the log and the headline agree.
        if MILESTONES[-1][1] != f.arm or CHANGES[0][0] != f.arm:
            sys.exit(f"{a.run} is not the newest milestone: MILESTONES ends at {MILESTONES[-1][1]} and CHANGES starts "
                     f"at {CHANGES[0][0]}. Add the adopted arm to both before building its pages.")
        if f.sites_sha != SITES_SHA:
            sys.exit(f"the count-site file is {f.sites_sha}, not {SITES_SHA}: every milestone would be rescored on it. "
                     "Set SITES_SHA and add a CHANGES entry ('sites:<hash>', what changed) first")
        f.check_headline()
        F = Fill()
        run = f.run
        pic = a.pictures
        files = {(pic / "jam_map.gif" if pic else run / "jam_map.gif"): "jam_map.gif",
                 (pic / "jam_map.png" if pic else run / "jam_map.png"): "jam_map.png",
                 (pic / "drive.html" if pic else a.runs / f"trips_{a.run}.html"): "drive.html",
                 (pic / "entrances.png" if pic else a.runs / f"entrances_{a.run}.png"): "entrances.png"}
        leg_p = pic / "jam_map_legend.json" if pic else run / "jam_map_legend.json"
        if not leg_p.exists():
            sys.exit(f"missing {leg_p}: rerun jam_map.py on {a.run}")
        leg = json.loads(leg_p.read_text(encoding="utf-8"))
        if leg["run"] != a.run:
            sys.exit(f"{leg_p.name} is from {leg['run']}, not {a.run}")
        OUT.mkdir(parents=True, exist_ok=True)
        private = re.compile(rb"[A-Za-z]:[\\/]+Users[\\/]", re.I)
        for src, name in files.items():
            if not src.exists():
                sys.exit(f"missing {src}")
            data = src.read_bytes()
            if src.suffix == ".html":
                if private.search(data):
                    sys.exit(f"{src.name} contains a local user path; not publishing it")
                if a.run.encode() not in data:
                    sys.exit(f"{src.name} is not from {a.run}")
            shutil.copyfile(src, OUT / name)

        ms = milestones(f, F)
        s = f.score(f.arm)
        old = f.result(OLD_TARGETS_VARIANT)
        rows = f.site_table()
        site_causes_png(rows, s["seeds"], OUT / "site_causes.png")
        # review 35: the page linked to plan/site-patterns.md, a write-up of r17_len. Publish this run's own table
        # beside its chart instead, written in the same step, so the two can't drift apart.
        with (OUT / "site_table.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        miss = [r for r in rows if r["cause"]]
        over = sum(r["over_under"] == "over" for r in miss)
        plan_off = [r for r in miss if r["cause"] == "plan off"]
        held = [r for r in miss if r["cause"] == "held out"]
        held_roads = [k for k, _ in Counter(r["corridor"] for r in held).most_common()]
        st = f.stats_seed(f.arm, f.diag_seed)
        from run_reader import Run
        from entrances_map import summary
        sm = summary(Run(run, net=f.net_path, routes=f.routes_path), f.net)
        tot = sm["total"]
        v = f.vtype
        sdm = re.match(r"normc\([\d.]+,([\d.]+)", v.get("speedFactor", ""))
        qfill = {"wrong_lane": F(st["wrongLane"]), "stuck": F(st["stuck"]),
                 "speed_sd": F(round(float(sdm.group(1)) * 100) if sdm else 0) + "%"}
        fill = {
            "__G5__": F.pct(s["g5"]), "__G10__": F.pct(s["g10"]), "__NSITES__": F(len(f.sites)),
            "__G5RANGE__": F(round(s["g5_min"])) + "–" + F.pct(s["g5_max"]), "__SEEDS__": F(s["seeds"]), "__DROP__": drop_line(f, F), "__SEEDIDS__": seed_range(s.get("seed_ids"), F),
            "__EVERY__": F(s["every"]), "__C0__": F(CEILING[0]), "__C1__": F(CEILING[1]),
            "__FIRST__": F.pct(ms[0]["g5"]), "__OLDSAME__": F.pct(float(old["geh5"])),
            "__JAMLEGEND__": jam_legend_html(leg, F),
            "__EDGESHARE__": ("two-thirds" if 0.62 <= sm["at_edge"] / tot <= 0.70 else F.pct(100 * sm["at_edge"] / tot)),
            "__INSHARE__": ("third" if 0.30 <= sm["inside_n"] / tot <= 0.38 else F.pct(100 * sm["inside_n"] / tot)),
            "__NENT__": F(len(sm["big"])), "__NROADS__": F(round(sm["start_roads"], -2)),
            "__P15LO__": F(round(sm["per15_min"], -2)), "__P15HI__": F(round(sm["per15_max"], -2)),
            "__PEAK__": f"{(int(sm['peak_from']) // 3600 - 1) % 12 + 1}:{int(sm['peak_from']) % 3600 // 60:02d}–"
                        f"{(int(sm['peak_from'] + 900) // 3600 - 1) % 12 + 1}:{int(sm['peak_from'] + 900) % 3600 // 60:02d}",
            "__ELBOWH__": F(round(sm["elbow_per_h"], -1)), "__ELBOWW__": F(sm["elbow_waiting"]),
            "__NEVER__": F(sm["never_in"]),
            "__ALLMISS__": "Every" if over == 0 else "Almost every",
            "__OVERLINE__": (f"none of the {F(len(miss))} is over the count" if over == 0 else
                             f"only {F(over)} of {F(len(miss))} {'is' if over == 1 else 'are'} over the count"),
            "__PLANOFF__": F(len(plan_off)),
            "__BFUNDER__": F(sum(r["corridor"] == "Blackfoot Tr" and float(r["plan"]) < float(r["count"]) for r in plan_off)), "__BFPLAN__": F(sum(r["corridor"] == "Blackfoot Tr" for r in plan_off)),
            "__HELD__": F(len(held)),
            "__HELDROADS__": ", ".join(held_roads[:-1]) + (" and " if len(held_roads) > 1 else "") + held_roads[-1]
                             if held_roads else "no road",
            "__CHART__": chart_svg(ms, F), "__TABLE__": table_html(ms, F), "__CHANGES__": changes_html(f, F),
            "__RUN__": html.escape(a.run), "__REPO__": REPO, "__BUILT__": built, "__SITESHA__": f.sites_sha,
            "__HASHES__": f"network {f.net_sha}, routes {f.routes_sha}",
            "__QUESTIONS__": "".join(
                f'<li data-q="{html.escape(q)}"><b>{html.escape(q)}</b><br><span class="small">'
                f'{html.escape(w.format(**qfill))}</span>'
                f'<textarea rows="2" placeholder="Your answer" aria-label="Your answer"></textarea>'
                f'<div class="pick"><button data-a="dunno">I don\'t know</button><button data-a="later">I\'ll find out</button></div></li>'
                for q, w in QUESTIONS),
        }
        vm = viewer_model_json(f)
        (ROOT / "docs" / "data" / "model.json").write_text(json.dumps(vm, separators=(",", ":")), encoding="utf-8")
        print(f"  map page: {len(vm['sections'])} counted sections with two-way targets (one-way: {vm['one_way']}), "
              f"{len(vm['lit'])} City roads lit, {vm['signals']} signals, box {vm['bbox']}")
        # review 30: give each picture its size, so the page does not jump about 750 px as they load
        from PIL import Image
        for name in ("jam_map.gif", "entrances.png", "site_causes.png"):
            with Image.open(OUT / name) as im:
                fill[f"__WH_{name}__"] = f'width="{im.width}" height="{im.height}"'
        page = PAGE
        for k, val in fill.items():
            page = page.replace(k, val)
        if re.search(r"__[A-Za-z0-9_.]+__", page):
            sys.exit(f"unfilled: {sorted(set(re.findall(r'__[A-Za-z0-9_.]+__', page)))}")
        css = re.search(r"<style>(.*?)</style>", PAGE, re.S).group(1)
        dpage, drivers, funny, examples = drivers_html(css, f, F, built)
    except FactsError as ex:
        sys.exit(str(ex))
    check_numbers(page, F.made, "index.html")
    check_numbers(dpage, F.made, "drivers.html")
    for name, text in (("index.html", page), ("drivers.html", dpage)):
        if private.search(text.encode()):
            sys.exit(f"{name} would contain a local user path")
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "drivers.html").write_text(dpage, encoding="utf-8")
    (ROOT / "plan" / "driver-behaviour.md").write_text(drivers_md(drivers, funny, examples), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: " + ", ".join(sorted(p.name for p in OUT.iterdir())))
    print(f"  {f.arm}: {s['g5']:.1f}% GEH<5 ({s['g5_min']:.1f}-{s['g5_max']:.1f}), {s['g10']:.1f}% GEH<10, "
          f"{s['every']}/{len(f.sites)} every seed; {len(miss)} misses, {over} over")


if __name__ == "__main__":
    main()
