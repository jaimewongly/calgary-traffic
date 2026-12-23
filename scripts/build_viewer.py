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
]
CEILING = (70, 78)   # realistic ceiling from the count audit

# newest first: (when, what changed, in plain words)
CHANGES = [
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
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="run folder name under sim/macleod/runs/exp, e.g. r17_len_s1")
    a = ap.parse_args()
    run = SIM / "runs" / "exp" / a.run
    OUT.mkdir(parents=True, exist_ok=True)
    files = {run / "jam_map.gif": "jam_map.gif", run / "jam_map.png": "jam_map.png",
             SIM / "runs" / f"trips_{a.run}.html": "drive.html", ROOT / "plan" / "site_causes.png": "site_causes.png"}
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
            .replace("__RUN__", html.escape(a.run)).replace("__REPO__", REPO))
    if private.search(page.encode()):
        sys.exit("page would contain a local user path")
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: " + ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
