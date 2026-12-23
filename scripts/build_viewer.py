"""Build the phone-friendly progress page served by GitHub Pages at /model/.

    python scripts/build_viewer.py r17_len_s1

Copies the run's jam map (GIF and PNG) and drive-it page into docs/model/, plus the
count-site chart from plan/, and writes docs/model/index.html with the score history
and a plain-language log of what changed. Edit MILESTONES and CHANGES below when a
new result is adopted, then rerun.

Nothing here may carry a local path or personal detail: the script refuses to
publish a file that contains a Windows user folder.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
OUT = ROOT / "docs" / "model"
REPO = "https://github.com/jaimewongly/calgary-traffic"

# (short label, when, GEH<5 %, GEH<10 % or None, note). Audited count targets from the
# turn-ban step on; the first point used the earlier targets.
MILESTONES = [
    ("First model", "Dec 22", 23, None, "first calibrated model, earlier count targets"),
    ("Turn bans back", "Dec 23, 2:45 am", 33, 59, "after a night of demand and lane fixes, turn bans from the map were put back in: an honest drop"),
    ("Photo lane fixes", "3:00 am", 36, 64, "lanes at the Blackfoot, Glenmore and 58 Ave interchanges matched to aerial photos"),
    ("Macleod together", "4:00 am", 47, 65, "both directions of Macleod go together at 39 Ave; nearby signals share the green-wave cycle"),
    ("39 Ave arrow", "5:00 am", 50, 72, "the southbound left at 39 Ave gets its own arrow"),
    ("Driveways out", "6:05 am", 48, 72, "two driveways stopped being treated as signal legs (same within run-to-run noise)"),
    ("4 St turn out", "7:05 am", 50, 73, "a rush-hour-banned left across Macleod removed"),
    ("5-run scoring", "8:05 am", 50, 73, "results now averaged over 5 runs instead of 3"),
    ("Glenmore weaves", "9:00 am", 51, 72, "weaving sections on Glenmore lengthened to match the photos"),
    ("Pushy drivers", "noon", 54, 73, "drivers squeeze into tighter gaps and get impatient, as Jaime described"),
    ("Late merging", "evening", 58, 74, "drivers leave lane changes later, as Jaime described"),
    ("Crash fixes", "late evening", 59, 74, "two junctions rebuilt where side roads joined just before a signal"),
]
CEILING = (70, 78)   # realistic ceiling from the count audit

# newest first: (when, what changed, in plain words)
CHANGES = [
    ("Dec 23, late evening", "The crash glitches are down: 16 to 22 per run, from 31 to 37 after the pushier drivers. Two junctions "
                             "were rebuilt, at 75 Ave SW and 39 Ave SE, where a side road joined just before a signal. The score "
                             "held at 59%. The pictures on this page are redrawn from the new model."),
    ("Dec 23, evening", "Drivers now change lanes later, the way you described merging: 58% of counted roads match, up from 54%. "
                        "Red-light running was tested and dropped (too much hard braking). A fix for the crash glitches at "
                        "75 Ave and 39 Ave is being tested."),
    ("Dec 23, afternoon", "New on this page: where the cars come from, with a map of the entrances."),
    ("Dec 23, noon", "Drivers are now pushier and more impatient, as you described: 54% of counted roads match, up from 51%, "
                     "and fewer cars get stuck."),
    ("Dec 23, 10 am", "Your answers so far: drivers merge late (all the way to the end), sometimes run reds, and are pushy and impatient. "
                      "Each is being tested as a change to the model's drivers. The driver sheet now has buttons, so you can answer the rest there."),
    ("Dec 23, morning", "The pictures now sit on a real street map, with big labels for the main roads."),
    ("Dec 23, 9 am", "The weaving sections on Glenmore, where cars merge on and off between ramps, now have the lengths "
                     "measured from aerial photos. One Blackfoot counter was being compared with the wrong piece of road; "
                     "it now uses the piece it really measures. <b>51%.</b>"),
    ("Dec 23, 9 am", "The pictures now show the delay the score leaves out: cars waiting at the edge of the map to get in, "
                     "trips still on the road at 5 pm, and door-to-door trip times."),
    ("Dec 23, 8 am", "Every result now comes from 5 runs instead of 3, with a stricter rule for calling a change better. "
                     "A rebuild script checks that the exact same model can be rebuilt from scratch."),
    ("Dec 23, 7 am", "Removed a left turn across Macleod at 4 St that is banned at rush hour; the model had been letting "
                     "about 300 cars an hour make it, blocking two of the three northbound lanes. The 71 Ave slip lane is "
                     "right turn only again, and 42 Ave has its three lanes at Macleod. <b>50%.</b>"),
    ("Dec 23, 6 am", "Two driveways at Macleod &amp; 39 Ave were being treated as legs of the traffic light; removed. "
                     "<b>48%</b>, the same within run-to-run noise."),
    ("Dec 23, 5 am", "At Macleod &amp; 39 Ave the southbound left turn gets its own arrow, sized for its traffic. <b>50%.</b>"),
    ("Dec 23, 4 am", "At Macleod &amp; 39 Ave both directions of Macleod now go together (before, each waited its turn), "
                     "and signals near the Macleod and Blackfoot green waves share their cycle. <b>47%.</b>"),
    ("Dec 23, 3 am", "Lane layouts at the Blackfoot, Glenmore and 58 Ave interchanges matched to aerial photos. <b>36%.</b>"),
    ("Dec 23, 2 am", "Turn bans from OpenStreetMap put back in. The score dropped, but the model got more honest. <b>33%.</b>"),
    ("Dec 22", "First calibrated model of the Macleod Trail area. <b>23%.</b>"),
]


def chart_svg() -> str:
    """One series, GEH<5 share by step, with the realistic ceiling as a band."""
    W, H, L, R, T, B = 380, 310, 60, 14, 18, 104   # sized for a phone: 1 unit is about 1 px
    n = len(MILESTONES)
    x = lambda i: L + i * (W - L - R) / (n - 1)
    y = lambda v: T + (1 - v / 80) * (H - T - B)
    g = [f'<rect x="{L}" y="{y(CEILING[1]):.1f}" width="{W - L - R}" height="{y(CEILING[0]) - y(CEILING[1]):.1f}" '
         f'class="band"/>',
         f'<text x="{W - R - 4}" y="{y(CEILING[1]) - 5:.1f}" text-anchor="end" class="note">realistic ceiling '
         f'{CEILING[0]}–{CEILING[1]}%</text>']
    for v in (0, 20, 40, 60, 80):
        g.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                 f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end" class="axis">{v}%</text>')
    pts = " ".join(f"{x(i):.1f},{y(m[2]):.1f}" for i, m in enumerate(MILESTONES))
    g.append(f'<polyline points="{pts}" class="line"/>')
    for i, (lab, when, v, v10, note) in enumerate(MILESTONES):
        tip = html.escape(f"{lab} ({when}): {v}% within GEH 5" + (f", {v10}% within GEH 10" if v10 else "") + f". {note}")
        g.append(f'<g class="pt"><circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="14" class="hit"><title>{tip}</title></circle>'
                 f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="5" class="dot"/></g>')
        g.append(f'<text x="{x(i):.1f}" y="{H - B + 16}" class="xl" transform="rotate(-50 {x(i):.1f} {H - B + 16})" '
                 f'text-anchor="end">{html.escape(lab)}</text>')
    last = MILESTONES[-1]
    g.append(f'<text x="{x(n - 1) - 8:.1f}" y="{y(last[2]) - 12:.1f}" text-anchor="end" class="val">{last[2]}%</text>')
    g.append(f'<text x="{x(0) + 8:.1f}" y="{y(MILESTONES[0][2]) + 18:.1f}" class="val">{MILESTONES[0][2]}%</text>')
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of count sites matched, by step: '
            f'{MILESTONES[0][2]}% to {last[2]}%">' + "".join(g) + "</svg>")


def table_html() -> str:
    rows = "".join(f"<tr><td>{html.escape(l)}</td><td>{html.escape(w)}</td><td>{v}%</td><td>{v10 if v10 else '–'}"
                   f"{'%' if v10 else ''}</td></tr>" for l, w, v, v10, _ in MILESTONES)
    return ("<table><thead><tr><th>Step</th><th>When</th><th>Within GEH 5</th><th>Within GEH 10</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>")


# Driver behaviour sheet: (topic, what the model's drivers do, our setting, verdict, note)
# verdict: "matches" | "probably not" | "unknown" | "model shortcut"
DRIVERS = [
    ("Following distance", "Keep about 1 second of travel time to the car ahead, plus 2.5 m when stopped.",
     "SUMO's standard Krauss driver, 1 s gap", "matches", "Typical city gaps are 1–1.5 s."),
    ("Dawdling", "Each second, a driver may speed up a little less than they could, so traffic isn't perfectly smooth.",
     "imperfection 0.2 (SUMO's default is 0.5)", "unknown", ""),
    ("Speed", "Each driver picks a personal speed of the posted limit plus or minus about 10% (80–120%).",
     "City speed limits; spread ±10%", "unknown", "Many Calgary drivers go 10–15 km/h over on Macleod and Glenmore, so the model may be a little slow."),
    ("Reaction time", "No separate reaction delay: drivers look and decide once a second, and the 1 s gap covers reacting.",
     "1 s steps", "matches", ""),
    ("Speeding up and braking", "Pull away briskly (0 to 50 km/h in about 5 s); brake comfortably at up to 4.5 m/s².",
     "accel 2.6, decel 4.5 m/s²", "matches", ""),
    ("Getting into the right lane", "Drivers move into their turning lane well ahead. If they can't, they stop at the end of the lane and wait for a gap.",
     "strategic 1 (default)", "probably not", "Real drivers force their way in, or carry on and turn later; the model's drivers wait politely."),
    ("Letting people in", "Drivers will slow down to open a gap for someone changing lanes.",
     "cooperative 1 (the most willing)", "matches", "Fits busy times, when most people let one in."),
    ("Squeezing into gaps", "Drivers accept lane-change gaps a bit tighter than SUMO's default.",
     "assertive 2.5 (since Dec 23; was 1.5)", "unknown", "Raised after you said drivers are pushy."),
    ("Passing slower cars", "Drivers change lanes to get past slower cars, at half SUMO's usual eagerness.",
     "speed gain 0.5", "unknown", ""),
    ("Keeping right", "Drivers don't move back to the right lane after passing.",
     "keep right 0 (off)", "matches", "Normal for city roads here."),
    ("Merging where a lane ends", "Drivers merge early, as soon as they see a gap. Nowhere in the model do drivers use both lanes and take turns at the merge point (a zipper).",
     "lane changes later, strategic 0.3 (since Dec 23); no zipper merges", "probably not", "Jaime: people go all the way to the end, then get in. Late lane changes tested and kept. Measured: at the Macleod on-ramp to Glenmore eastbound, the ramp lane is 5% full and the lane beside it 17%."),
    ("Left turns on a green ball", "Drivers turn only when oncoming cars are far enough away, using SUMO's standard gap rules. A driver waiting inside the intersection can finish the turn when the light changes.",
     "SUMO's gap rules (default)", "unknown", "Real drivers often take the last left or two on the yellow; how closely the model copies that hasn't been checked."),
    ("Right on red", "Where it's allowed, drivers stop, then go when there's a gap.",
     "allowed where signs allow", "matches", ""),
    ("Yellow light", "A driver stops if they can stop comfortably, otherwise goes through.",
     "default", "matches", ""),
    ("Red light", "Nobody ever goes through a red.",
     "never", "probably not", "Jaime: sometimes people run a red. Tested: it caused far too much hard braking, so not kept for now."),
    ("Patience at side streets", "A driver waiting at a stop sign never gets pushier, however long they wait.",
     "impatience 0.5, assertive 2.5 (since Dec 23)", "probably not", "Jaime: drivers can be pushy and impatient. Tested and kept: fewer stuck cars."),
    ("Rerouting", "Half the cars have a navigation app. Every 2 minutes they check the last 5 minutes of travel times, and switch if another route is at least 20% faster. Routes favour main roads over side streets.",
     "50% of cars, 2 min, 20% faster, main roads ×3", "unknown", ""),
    ("A car stuck in the intersection", "If a car sits in the intersection for 20 s, the others treat it as if it weren't there and drive through.",
     "20 s", "model shortcut", "This stops one stuck car locking up a whole junction."),
    ("Stuck for 5 minutes", "A car that hasn't moved for 5 minutes is lifted off the road and put back further along its route.",
     "5 min", "model shortcut", "Shown on the jam map as triangles."),
    ("Crashes", "Cars can't really crash. When the road shapes force two cars to overlap, one is lifted off and put back further along.",
     "default", "model shortcut", ""),
]

# Odd effects counted in the diag run (seed 1 of the current best), 3-5 pm
FUNNY = [
    ("Cars moved on after standing 5 minutes", "192",
     "89 in ordinary jams (Macleod 29, Elbow Dr 20, 94 Ave SE 20); 47 stuck in the wrong lane, unable to get into their turning lane "
     "(Southland Dr 23, Macleod 23); 38 waiting to pull out that never found a gap (94 Ave SE 17, Elbow Dr 9)."),
    ("Hard braking (\"slammed on the brakes\")", "22",
     "14 on Macleod. The hardest was 9 m/s², a full emergency stop. Usually a car cutting into a gap that's too short, or a light changing."),
    ("\"Crashes\" (cars overlapping)", "18 (now 16–22)",
     "Far too many. Real life: the City's incident feed has about 1 reported crash on these roads per 10 weekday afternoons, 3–5 pm "
     "(121 in 5 years, most at Glenmore &amp; Blackfoot). The feed misses minor ones, so the true number is somewhat higher, but nowhere near 18. "
     "The model's are quirks, not real crashes: 6 happen at one junction near 75 Ave SW &amp; Macleod, on the same route every 20 minutes, "
     "and 6 on a 7 m piece of 39 Ave SE, where cars bump into each other. Each car is lifted off and put back. "
     "The pushier drivers raised it to 31–37 a run. Rebuilding those two junctions brought it back to 16–22. The rest are "
     "scattered; still too many, and still glitches, not real crashes."),
    ("Trouble at the Glenmore merges and weaves", "0",
     "Cars weave at 47–74 km/h with none stuck."),
]

FUNNY_EXAMPLES = [
    "On 94 Ave SE, near Southland, a driver waits to pull into the queue. The model's driver only goes when there's a "
    "proper gap, never gets impatient, and nobody waves them in. After 5 minutes the model lifts them out. A real driver would have nosed in.",
    "On Southland Dr, a driver who needs the left-turn lane is stuck in the queue beside it. A real driver squeezes in; "
    "the model's driver waits at the end of its lane until it's moved on.",
]

# Jaime's answers given in chat (her own picks in the browser override these)
PREFILL = {"Merging where a lane ends": "no", "Red light": "no", "Patience at side streets": "no"}

VERDICT = {"matches": ("Matches Calgary driving", "ok"), "probably not": ("Probably not", "no"),
           "unknown": ("Unknown", "unk"), "model shortcut": ("Model shortcut", "short")}

DRIVER_TEST = ("<p><b>Tested: pushier drivers.</b> We made drivers squeeze into tighter gaps and get impatient the longer "
               "they wait. Over 5 runs, 54% of counted roads matched, against 51% before. Cars stuck for 5 minutes fell from 202 to 163, "
               "and cars waiting to get onto the map fell from 2,256 to 2,104. It's kept.</p>"
               "<p><b>Tested: late merging.</b> Drivers now leave lane changes until later, as you described. 58% of counted roads "
               "matched, up from 54%, and fewer cars were left waiting to get in. It's kept. It doesn't make drivers take turns at "
               "the Glenmore on-ramps, though; a true zipper needs a change to how the merges are built.</p>"
               "<p><b>Tested: red-light running.</b> Letting drivers enter up to half a second into the red made hard braking jump "
               "from 18 to 401 in one run, and the score didn't improve. It's not kept.</p>")

# Open questions for Jaime: (question, why it matters). Remove one once she answers it,
# and add a CHANGES line saying what was done.
QUESTIONS = [
    ("When a driver is in the wrong lane near a turn, do they force their way over, or carry on and turn later?",
     "The model's drivers stop and wait for a gap. This causes 47 of the 192 cars that get stuck for 5 minutes."),
    ("How fast do people really drive on Macleod and Glenmore at 4-5 pm when it's moving: at the limit, or 10-15 km/h over?",
     "The model's drivers average the limit, give or take 10%."),
    ("Around 4–5 pm, does southbound Elbow Drive back up north from Sifton Blvd toward the river? If so, roughly how far?",
     "If it does, the model is right to keep cars waiting there; if not, it's sending too many."),
    ("On a left turn on a green ball, do one or two cars usually go on the yellow?",
     "This changes how many lefts get through at Macleod's big intersections."),
]   # filled in when the pushier-driver test is scored


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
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
  a { color:var(--accent); }
  svg { width:100%; height:auto; display:block; }
  svg .grid { stroke:var(--line); stroke-width:1; }
  svg .band { fill:var(--band); }
  svg .axis, svg .xl, svg .note { fill:var(--muted); font-size:11.5px; }
  svg .line { fill:none; stroke:var(--accent); stroke-width:2.5; stroke-linejoin:round; }
  svg .dot { fill:var(--accent); stroke:var(--sheet); stroke-width:2; }
  svg .hit { fill:transparent; cursor:pointer; }
  svg .pt:hover .dot { r:7; }
  svg .val { fill:var(--ink); font-size:14px; font-weight:700; }
  details { margin-top:8px; } summary { cursor:pointer; color:var(--muted); font-size:14px; }
  table { border-collapse:collapse; width:100%; font-size:14px; margin-top:8px; }
  th, td { text-align:left; padding:6px 4px; border-bottom:1px solid var(--line); }
  ol.log { list-style:none; padding:0; margin:0; }
  ol.log li { padding:10px 0; border-bottom:1px solid var(--line); }
  ol.log li:last-child { border-bottom:0; }
  ol.log time { display:block; color:var(--muted); font-size:13px; font-weight:600; }
  ul { padding-left:20px; margin:6px 0; } li { margin:4px 0; }
  footer { color:var(--muted); font-size:12.5px; margin-top:22px; }
</style>
</head>
<body>
<main>
<header>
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
    <div class="stat"><b>__G5__%</b><span>of 73 counted roads within GEH 5 (a close match)</span></div>
    <div class="stat"><b>__G10__%</b><span>within GEH 10 (a fair match)</span></div>
    <div class="stat"><b>__FIRST__%</b><span>where it started</span></div>
  </div>
  <p class="small">GEH is the usual traffic-engineering test of a modelled flow against a count; under 5 counts as a match.
  For this area a realistic best is about __C0__–__C1__%, because some counts disagree with each other.</p>
</section>

<section class="card">
  <h2>Where it jams</h2>
  <a href="jam_map.gif"><img src="jam_map.gif" alt="Animated map of traffic speeds and queues, 3 to 5 pm" loading="lazy"></a>
  <p class="small">Green is free-flowing, yellow slow, orange crawling, red jammed. Tags at the edge count the cars
  waiting to get onto the map. <a href="jam_map.png">Full-size still</a></p>
</section>

<section class="card">
  <h2>Where the cars come from</h2>
  <a href="entrances.png"><img src="entrances.png" alt="Map of the entrances, sized by cars per hour; red rings where cars wait to get in" loading="lazy"></a>
  <p><b>Where trips start and end.</b> About two-thirds of the cars drive in at the edge of the map: 11 main entrances,
  led by Glenmore from both sides and Macleod from the north and south. The other third start on side streets
  or inside the map, at homes, offices and malls. In all, trips start on about 800 different roads. They end the same way,
  leaving at an edge or stopping inside.</p>
  <p><b>How many cars go where.</b> The model first lists every reasonable trip: through trips (for example Glenmore end to end),
  trips coming in, trips going out, and local ones. Each gets a sensible route. A SUMO tool then chooses how many cars take each one,
  so the totals on every counted road match the City's traffic counts (2019–2024). The City's turning counts at intersections are used to time the signals.
  Daily counts become 4–5 pm numbers using the hour-by-hour shape from Macleod's permanent counter.</p>
  <p><b>When they leave.</b> The table is filled hour by hour, and within each hour departures are spread at random,
  about 7,300–8,200 cars every 15 minutes, highest around 4:15–4:30. There's no rush of cars all at once at 3 pm.</p>
  <p><b>"Waiting to get in."</b> When a car's departure time comes, it appears on its first road. If that road is full of queued
  cars, it waits off the map until there's room. Those cars are real demand that can't get onto the map.</p>
  <p><b>Too few cars vs. cars stuck outside.</b> On <b>Blackfoot</b> the problem is the plan itself. Going south, the City's
  counters jump by about 800 cars an hour between two counts, so cars must be joining from Glenmore. But the trip list has
  almost no Glenmore-to-Blackfoot trips, so the fit can't add them, and Blackfoot gets too few cars. At <b>Elbow Drive</b> the cars
  exist, about 870 an hour, but the first stretch inside the map backs up from the Sifton signal, so they wait outside
  (1,323 over the 2-hour run). A new trip table being tested sends a more realistic number there, and almost none have to wait.</p>
</section>

<section class="card">
  <h2>Drive along</h2>
  <p>Real sampled trips through the model, on a street map: tap one to see where it was slow and where it stood still.</p>
  <a class="btn" href="drive.html">Open the drive-along map</a>
</section>

<section class="card">
  <h2>Score over time</h2>
  __CHART__
  <p class="small">Each point is one adopted change. Tap a point for what it was; tap a picture to open it full size.</p>
  <details><summary>Show as a table</summary>__TABLE__</details>
</section>

<section class="card">
  <h2>What the misses have in common</h2>
  <a href="site_causes.png"><img src="site_causes.png" alt="Bar chart: why count sites miss, by road" loading="lazy"></a>
  <ul>
    <li>Almost every miss is the model having <b>too few cars</b>; only 2 of 36 are over the count.</li>
    <li>The biggest single cause: the trip list asks for too few cars, and the model delivers exactly what it is asked.
    8 of these 17 sites are on Blackfoot Trail.</li>
    <li>Next: cars stuck waiting to get in at the Elbow Drive entrance, which shows up across Elbow, 42 Ave, Glenmore and Macleod.</li>
  </ul>
  <p class="small"><a href="__REPO__/blob/main/plan/site-patterns.md">Full write-up and the table of all 73 sites</a></p>
</section>

<section class="card">
  <h2>What changed</h2>
  <ol class="log">__CHANGES__</ol>
</section>

<footer>
  Pictures from run __RUN__. Background maps: Esri, HERE, Garmin, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>
  contributors. Traffic counts and signals: City of Calgary Open Data and CalTRACS turning counts. Simulation:
  <a href="https://eclipse.dev/sumo/">Eclipse SUMO</a>. Code: <a href="__REPO__">calgary-traffic on GitHub</a>.
  <a href="../">The Calgary Signals map</a>.
</footer>
</main>
<script>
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


def drivers_html(css: str) -> str:
    rows = "".join(
        f'<li><div class="top"><b>{html.escape(t)}</b><span class="v {VERDICT[v][1]}">{VERDICT[v][0]}</span></div>'
        f'<p>{html.escape(d)}</p><p class="small">Setting: {html.escape(st)}{(" · " + html.escape(n)) if n else ""}</p>'
        f'<div class="pick" data-k="{html.escape(t)}"><span class="small">You:</span>'
        f'<button data-a="yes">Matches</button><button data-a="no">Doesn\'t match</button><button data-a="unsure">Not sure</button></div></li>'
        for t, d, st, v, n in DRIVERS)
    funny = "".join(f"<tr><td>{t}</td><td><b>{n}</b></td><td>{w}</td></tr>" for t, n, w in FUNNY)
    ex = "".join(f"<li>{html.escape(x)}</li>" for x in FUNNY_EXAMPLES)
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
  .pick { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:8px; }
  .pick button { font:inherit; font-size:14px; padding:8px 12px; min-height:40px; border-radius:999px; border:1.5px solid var(--line);
    background:transparent; color:inherit; cursor:pointer; }
  .pick button.on { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:700; }
  #copy { width:100%; border:0; font:inherit; cursor:pointer; margin-top:14px; }"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>How the model's drivers behave</title>
<style>{css}{extra}</style></head>
<body><main>
<p class="small"><a href="./">← Progress page</a></p>
<header><h1>How the model's drivers behave</h1>
<p>Every assumption the simulation makes about drivers, in plain words. Each one is marked with whether it seems to match
how people drive in Calgary. If you know better ("actually, drivers do this"), it can be changed and tested.</p></header>
<section class="card"><h2>The cars waiting at Elbow Drive aren't a merge problem</h2>
<p>The cars "waiting to get in" at Elbow Dr north aren't in a merge. The model has more cars heading for that entrance than the
first piece of road can hold, so they wait off the map. That's a problem with how many cars the model sends there, not with how
drivers merge. It's being fixed in the demand.</p>
<p>Zipper merging does matter at the Glenmore merges and weaves, and at the 19 places where a lane ends outside a traffic light.
There, the model's drivers merge early, not zipper. Today that doesn't cause jams: the Glenmore weaves flow at 47–74 km/h. It might
once more cars use them.</p>{DRIVER_TEST}</section>
<section class="card"><h2>The assumptions</h2>
<p class="small">Tap what you think for each one. Your picks stay saved on this phone. When you're done, copy them and paste them to Claude.
Answers you gave in chat are already filled in.</p>
<ul class="dr">{rows}</ul>
<button id="copy" class="btn">Copy my answers</button><p id="copied" class="small" aria-live="polite"></p></section>
<section class="card"><h2>Odd effects, counted</h2>
<p class="small">From one run of the current best model, 3–5 pm, with about 58,000 cars on the road.</p>
<table><thead><tr><th>What</th><th>How many</th><th>Where</th></tr></thead><tbody>{funny}</tbody></table>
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
<footer>The simulation is <a href="https://eclipse.dev/sumo/">Eclipse SUMO</a>. "Setting" names are SUMO's own (lc… = lane changing).</footer>
</main></body></html>
"""


def drivers_md() -> str:
    out = ["# How the model's drivers behave", "",
           "Each assumption the simulation makes about drivers, and whether it seems to match Calgary driving.", "",
           "| What | What the model's drivers do | Setting | Calgary? | Note |", "|---|---|---|---|---|"]
    out += [f"| {t} | {d} | {st} | {VERDICT[v][0]} | {n} |" for t, d, st, v, n in DRIVERS]
    out += ["", "## Odd effects, counted (one run, 3–5 pm)", "", "| What | How many | Where |", "|---|---|---|"]
    out += [f"| {t} | {n} | {w.replace('&amp;', '&')} |" for t, n, w in FUNNY]
    out += ["", "Examples:", ""] + [f"- {x}" for x in FUNNY_EXAMPLES]
    out += ["", "Generated by `scripts/build_viewer.py` (edit `DRIVERS` there)."]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="run folder name under sim/macleod/runs/exp, e.g. r17_len_s1")
    a = ap.parse_args()
    run = SIM / "runs" / "exp" / a.run
    OUT.mkdir(parents=True, exist_ok=True)
    files = {run / "jam_map.gif": "jam_map.gif", run / "jam_map.png": "jam_map.png",
             SIM / "runs" / f"trips_{a.run}.html": "drive.html", ROOT / "plan" / "site_causes.png": "site_causes.png",
             SIM / "runs" / f"entrances_{a.run}.png": "entrances.png"}
    private = re.compile(rb"[A-Za-z]:[\\/]+Users[\\/]", re.I)
    for src, name in files.items():
        if not src.exists():
            sys.exit(f"missing {src}")
        data = src.read_bytes()
        if src.suffix == ".html" and private.search(data):
            sys.exit(f"{src.name} contains a local user path; not publishing it")
        shutil.copyfile(src, OUT / name)
    last = MILESTONES[-1]
    changes = "".join(f"<li><time>{html.escape(w)}</time>{t}</li>" for w, t in CHANGES)
    page = (PAGE.replace("__G5__", str(last[2])).replace("__G10__", str(last[3]))
            .replace("__FIRST__", str(MILESTONES[0][2])).replace("__C0__", str(CEILING[0])).replace("__C1__", str(CEILING[1]))
            .replace("__CHART__", chart_svg()).replace("__TABLE__", table_html()).replace("__CHANGES__", changes)
            .replace("__RUN__", html.escape(a.run))
            .replace("__QUESTIONS__", "".join(
                f'<li data-q="{html.escape(q)}"><b>{html.escape(q)}</b><br><span class="small">{html.escape(w)}</span>'
                f'<textarea rows="2" placeholder="Your answer" aria-label="Your answer"></textarea>'
                f'<div class="pick"><button data-a="dunno">I don\'t know</button><button data-a="later">I\'ll find out</button></div></li>'
                for q, w in QUESTIONS)).replace("__REPO__", REPO))
    if private.search(page.encode()):
        sys.exit("page would contain a local user path")
    (OUT / "index.html").write_text(page, encoding="utf-8")
    css = re.search(r"<style>(.*?)</style>", PAGE, re.S).group(1)
    (OUT / "drivers.html").write_text(drivers_html(css), encoding="utf-8")
    (ROOT / "plan" / "driver-behaviour.md").write_text(drivers_md(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: " + ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
