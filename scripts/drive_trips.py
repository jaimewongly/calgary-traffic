"""Drive along: sample trips from a run, drawn on a street map.

Picks a handful of simulated cars by route pattern (Heritage -> north on
Macleod past Glenmore, Blackfoot northbound end to end, a 42 Ave crossing,
Glenmore westbound through, Southland -> Macleod) plus a few random trips, and
writes one self-contained HTML page (Leaflet, data inlined). The panel lists
each trip: from/to streets, depart time, travel time, free-flow time, time spent
stopped and number of stops. Tap a trip to see its route coloured by speed and
a marker at every place it stood still.

For each pattern the trip shown is the typical one (median door-to-door
delay: waiting to get onto the map plus time lost driving) of all sampled cars
that match it; the panel says how many matched. Cars still driving at the end
of the run, and cars the model moved on after they stood 5 minutes, are kept.
Two more cards: the unluckiest sampled trip, and one car that never got onto
the map at all (its planned route, dashed).

With tripinfo.xml and the route file (experiment.py --diag, read by
run_reader.py) each car shows when it wanted to leave, when it got on the
road and when it arrived. Without tripinfo.xml the page still works from the
FCD alone, with a note in the footer.

Needs per-car positions from the run: run experiment.py with --fcd-sample
(e.g. 0.02 = 2 % of cars, written to <run>/fcd.xml.gz; 3 % of a jammed 3-5 pm run was 25 MB).
The network and route file are the run's frozen copies (run.json "frozen"), or --net and --routes,
checked against their recorded hashes (run_reader.checked_inputs; review 26, finding 4).

Run:
  .venv/Scripts/python scripts/experiment.py "myrun" --hours 2 --detail --fcd-sample 0.02
  .venv/Scripts/python scripts/drive_trips.py sim/macleod/runs/exp/myrun
      -> sim/macleod/runs/trips_myrun.html (gitignored)
  --docs        also write docs/trips.html (for GitHub/GitLab pages; commit it yourself)
  --random N    number of random trips (default 3), --seed S
  --net FILE --routes FILE   the run's network and route file, if run.json has no frozen copies
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import random
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import sumolib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_reader import FOOTER, NO_DIAG, WAIT_LONG, ReaderError, Run  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
STOP_SPEED = 0.1          # m/s, SUMO's "waiting" threshold
MIN_STOP = 3              # seconds standing still to count as a stop
SHORT = {"Trail": "Tr", "Drive": "Dr", "Avenue": "Ave", "Street": "St", "Road": "Rd", "Boulevard": "Blvd"}


def short(name: str) -> str:
    return " ".join(SHORT.get(w, w) for w in name.split()) if name else "unnamed street"


def road(name: str) -> str:
    """Road without quadrant: 'Macleod Trail SW' -> 'Macleod Trail'."""
    p = name.split()
    return " ".join(p[:-1]) if p and p[-1] in ("S", "SW", "SE", "N", "NW", "NE") else name


def clock(t: float) -> str:
    h, rem = divmod(int(round(t)), 3600)
    return f"{(h - 1) % 12 + 1}:{rem // 60:02d}"


def mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def read_fcd(path: Path) -> dict[str, list]:
    cars: dict[str, list] = defaultdict(list)
    with gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb") as fh:
        t = 0.0
        for ev, el in ET.iterparse(fh, events=("start", "end")):
            if ev == "start" and el.tag == "timestep":
                t = float(el.get("time"))
            elif ev == "end" and el.tag == "vehicle":
                cars[el.get("id")].append((t, float(el.get("x")), float(el.get("y")),
                                           float(el.get("speed")), el.get("lane", "")))
                el.clear()
            elif ev == "end" and el.tag == "timestep":
                el.clear()
    return cars


def dist_m(a, b) -> float:
    """lon/lat points -> metres (small distances)."""
    dx = (b[0] - a[0]) * 111320 * math.cos(math.radians(a[1]))
    dy = (b[1] - a[1]) * 110540
    return math.hypot(dx, dy)


def _limit(net, lane: str):
    try:
        ln = net.getLane(lane)
        return ln.getSpeed(), ln.getEdge()
    except Exception:
        return 13.9, None


def speed_class(ratio: float) -> int:
    return 0 if ratio >= 0.7 else 1 if ratio >= 0.5 else 2 if ratio >= 0.3 else 3


def analyse(vid: str, pts: list, net, end: float, info=None, moves: list | None = None) -> dict | None:
    """One sampled car. Kept even if it was still driving at the end, or the model moved it on.

    Review 26 (finding 5): a move is taken from sumo.log (run_reader.moved_on, `moves` = this car's times),
    not guessed from the track; SUMO usually puts a moved car down 11-46 m ahead in the same second, which
    the old gap rule (over 1.5 s or 80 m) missed. At each move the line is cut and the two ends joined by a
    thin dashed line. Any other break in the track (a gap over 1.5 s or a jump over 80 m) is only cut."""
    moves = sorted(moves or [])          # (time, "stuck" or "crash")
    driving = info.still_driving if info is not None else pts[-1][0] >= end - 1
    ff = wait = 0.0
    stops = []
    run = None
    names: list[list] = []                            # [road, metres, lon0, lat0, lon1, lat1]
    path: list[list] = []                             # [lat, lon, class, jump]
    gaps: list[list] = []                             # [lat0, lon0, lat1, lon1, seconds]
    dts = [min(q[0] - p[0], 1.0) for p, q in zip(pts, pts[1:])] + [1.0]
    # speed class per 75 m of path: distance over the time spent in it (stops included), against the limit
    bin_pts, b_d, b_t, b_l = [], 0.0, 0.0, 0.0

    def close_bin():
        nonlocal bin_pts, b_d, b_t, b_l
        if bin_pts:
            cls = speed_class(b_d / b_l if b_l else 1.0)
            for q in bin_pts:
                q[2] = cls
        bin_pts, b_d, b_t, b_l = [], 0.0, 0.0, 0.0

    for i, (t, x, y, v, lane) in enumerate(pts):
        dt = dts[i]
        jump = 0
        why = next((w for tm, w in moves if i and pts[i - 1][0] < tm <= t), None)
        moved = why is not None
        if i and (moved or t - pts[i - 1][0] > 1.5 or dist_m(pts[i - 1][1:3], (x, y)) > 80):
            jump = 1
            close_bin()
            if moved:
                gaps.append([round(pts[i - 1][2], 5), round(pts[i - 1][1], 5), round(y, 5), round(x, 5),
                             round(t - pts[i - 1][0]), why])
            if run is not None:
                stops.append(run); run = None
        lim, edge = _limit(net, lane)
        ff += v * dt / lim if lim else 0
        q = [round(y, 5), round(x, 5), 0, jump]
        path.append(q)
        bin_pts.append(q); b_d += v * dt; b_t += dt; b_l += lim * dt
        if b_d >= 75:
            close_bin()
        if v < STOP_SPEED:
            wait += dt
            if run is None:
                run = [t, x, y, 0.0, edge.getName() if edge is not None and not edge.isSpecial() else ""]
            run[3] += dt
        elif run is not None:
            stops.append(run); run = None
        if edge is not None and not edge.getID().startswith(":"):
            nm = road(edge.getName())
            if names and names[-1][0] == nm:
                names[-1][1] += v * dt; names[-1][4:] = [x, y]
            else:
                names.append([nm, v * dt, x, y, x, y])
    close_bin()
    if run is not None:
        stops.append(run)
    stops = [s for s in stops if s[3] >= MIN_STOP]
    # one marker per place: stop-and-go in the same queue (within 60 m) is merged, the count kept
    places: list[list] = []
    for s in stops:
        if places and dist_m(places[-1][1:3], s[1:3]) < 60:
            places[-1][3] += s[3]; places[-1][5] += 1
        else:
            places.append(s + [1])
    # merge repeated short runs on the same road, drop unnamed bits < 120 m
    seq = []
    for n in names:
        if seq and seq[-1][0] == n[0]:
            seq[-1][1] += n[1]; seq[-1][4:] = n[4:]
        elif n[1] >= 120 or (seq == [] and n[0]):
            seq.append(list(n))
    named = [n for n in names if n[0]]
    if not named:
        return None
    first = next(n[0] for n in names if n[0])
    last = next(n[0] for n in reversed(names) if n[0])
    # keep the path small: drop points while the car stands still or nothing changes (keep both ends of a gap)
    slim = [path[0]]
    for k in range(1, len(path) - 1):
        p_, nxt = path[k], path[k + 1]
        if p_[3] or nxt[3] or p_[2] != slim[-1][2] or abs(p_[0] - slim[-1][0]) + abs(p_[1] - slim[-1][1]) > 0.0004:
            slim.append(p_)
    slim.append(path[-1])
    full_first = next((net.getLane(p[4]).getEdge().getName() for p in pts if _named(net, p[4])), first)
    full_last = next((net.getLane(p[4]).getEdge().getName() for p in reversed(pts) if _named(net, p[4])), last)
    # Review 21: a trip born on an unnamed ramp read "Blackfoot Tr SE -> Blackfoot Tr SE". Name the ramp by
    # the road it joins at its far end instead.
    from_lbl = end_label(net, pts, 0, full_first)
    to_lbl = end_label(net, pts, -1, full_last)
    got_in = info.got_in if info is not None else pts[0][0]
    wanted = info.wanted if info is not None else got_in
    arrive = None if driving else (info.arrival if info is not None else pts[-1][0] + 1.0)
    tt = (info.duration if info is not None else pts[-1][0] - pts[0][0] + 1.0)
    d2d = (arrive if arrive is not None else end) - wanted
    length = info.route_length if info is not None else sum(p[3] * d for p, d in zip(pts, dts))
    return {"id": vid, "depart": got_in, "wanted": wanted, "arrive": arrive, "driving": driving,
            "tt": tt, "ff": ff, "wait": wait, "wait_out": got_in - wanted, "d2d": d2d, "delay": d2d - ff,
            "nstops": len(stops), "length": length, "from": from_lbl, "to": to_lbl, "entrance": info.entrance if info else "",
            "seq": seq, "path": slim, "gaps": gaps,
            "stops": [[round(s[2], 5), round(s[1], 5), round(s[3]), clock(s[0]), short(s[4]) if s[4] else "", s[5]]
                      for s in places]}


def end_label(net, pts: list, k: int, named: str) -> str:
    """the trip's first (k=0) or last (k=-1) road. An unnamed first or last piece (a ramp, a service road)
    is named after the other roads at its outer junction."""
    try:
        e = net.getLane(pts[k][4]).getEdge()
    except Exception:
        return short(named)
    if e.isSpecial() or e.getName():
        return short(e.getName() or named)
    node = e.getFromNode() if k == 0 else e.getToNode()
    near = [x.getName() for x in list(node.getIncoming()) + list(node.getOutgoing())
            if x.getName() and road(x.getName()) != road(named)]
    kind = "ramp" if "link" in e.getType() else "side road"
    if near:
        return f"{kind} {'from' if k == 0 else 'to'} {short(near[0])}"
    return f"{kind} {'onto' if k == 0 else 'off'} {short(named)}"


def _named(net, lane: str) -> bool:
    try:
        e = net.getLane(lane).getEdge()
        return bool(e.getName()) and not e.isSpecial()
    except Exception:
        return False


def metres_on(trip: dict, key: str) -> tuple[float, float, float]:
    """metres on a road, and its net northward / eastward progress (metres)."""
    m = dn = de = 0.0
    for nm, d, x0, y0, x1, y1 in trip["seq"]:
        if key in nm:
            m += d
            dn += (y1 - y0) * 110540
            de += (x1 - x0) * 111320 * math.cos(math.radians(y0))
    return m, dn, de


def order(trip: dict, *keys: str) -> bool:
    idx = []
    for k in keys:
        i = next((i for i, n in enumerate(trip["seq"]) if k in n[0] and n[1] >= 150), None)
        if i is None or (idx and i < idx[-1]):
            return False
        idx.append(i)
    return True


def patterns(trips: list[dict], glenmore_lat: float) -> list[tuple[str, str, list]]:
    def her_mac_glen(t):
        m, dn, _ = metres_on(t, "Macleod Trail")
        ends_north = any("Glenmore" in n[0] for n in t["seq"]) or max(p[0] for p in t["path"]) >= glenmore_lat - 0.002
        return order(t, "Heritage", "Macleod") and dn > 1200 and ends_north

    def blackfoot_nb(t):
        m, dn, _ = metres_on(t, "Blackfoot")
        return m > 3000 and dn > 2500

    def ave42(t):
        m, _, de = metres_on(t, "42 Avenue")
        return m > 500 and abs(de) > 450

    def glenmore_wb(t):
        m, _, de = metres_on(t, "Glenmore Trail")
        return m > 1800 and de < -1500

    def southland_mac(t):
        # Review 13: a Blackfoot-Heritage-Fairmount trip that touched both
        # roads for 150 m got this label. Drive a real stretch of each.
        return order(t, "Southland", "Macleod") and metres_on(t, "Southland")[0] >= 600 \
            and metres_on(t, "Macleod Trail")[0] >= 600

    # review 13 and 21: "end to end" was wrong (the trip started on Heritage); say what the rule checks
    return [("Heritage → north on Macleod, past Glenmore", "her", [t for t in trips if her_mac_glen(t)]),
            ("North on Blackfoot for 3 km or more", "bf", [t for t in trips if blackfoot_nb(t)]),
            ("Across on 42 Ave", "42", [t for t in trips if ave42(t)]),
            ("Glenmore westbound, through", "gm", [t for t in trips if glenmore_wb(t)]),
            ("Southland → Macleod", "sl", [t for t in trips if southland_mac(t)])]


def typical(cands: list[dict]) -> dict:
    """the trip with the median door-to-door delay among the matches (prefer 4-5 pm starts). Cars still
    driving at the end count with their delay so far, which is at least what they would end with."""
    peak = [t for t in cands if 57600 <= t["wanted"] < 61200] or cands
    peak = sorted(peak, key=lambda t: t["delay"])
    return peak[len(peak) // 2]


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Drive along · __RUN__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
      integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<style>
  :root { --bg:#eef0f3; --sheet:#fff; --ink:#1d2330; --muted:#687182; --line:#e3e6eb; --chip:#fff; --tile:#f2f4f7;
    --accent:#1d2330; --badge-bg:#e8f1fb; --badge-ink:#1f5b99; --route:#1f5b99;
    --s0:#2c7fb8; --s1:#e3b40f; --s2:#e66101; --s3:#6b0f1a; --shadow:0 2px 12px rgba(20,24,36,.12); }
  [data-theme="dark"] { --bg:#1b1d22; --sheet:#22252c; --ink:#eef0f4; --muted:#9aa1ad; --line:#343843; --chip:#2a2e36;
    --tile:#2a2e36; --accent:#8ab4f8; --badge-bg:#1f2c3d; --badge-ink:#8ab4f8; --route:#8ab4f8;
    --s0:#5aa9e6; --s1:#f5d142; --s2:#f08a24; --s3:#e8384f; --shadow:0 2px 12px rgba(0,0,0,.4); }
  * { box-sizing: border-box; }
  html, body { margin:0; height:100%; background:var(--bg); color:var(--ink);
    font:15px/1.4 Inter, "Segoe UI", system-ui, -apple-system, Roboto, sans-serif; }
  #map { position:fixed; inset:0; background:var(--bg); }
  .leaflet-container { background:var(--bg); font:inherit; }
  .leaflet-control-attribution { font-size:10px; }
  .leaflet-bar { border:0 !important; box-shadow:var(--shadow) !important; border-radius:14px !important; overflow:hidden; }
  .leaflet-bar a { background:var(--chip) !important; color:var(--ink) !important; width:40px !important; height:40px !important; line-height:40px !important; border-color:var(--line) !important; }
  .leaflet-top.leaflet-right { top: calc(max(14px, env(safe-area-inset-top)) + 58px); }
  [data-theme="dark"] .leaflet-control-attribution { background:rgba(34,37,44,.8); color:#9aa1ad; }
  .top { position:fixed; top:max(14px, env(safe-area-inset-top)); left:14px; right:14px; z-index:1000; display:flex; gap:10px; pointer-events:none; }
  .card { background:var(--chip); border-radius:16px; box-shadow:var(--shadow); pointer-events:auto; }
  .title { flex:1; padding:8px 14px; display:flex; flex-direction:column; justify-content:center; min-width:0; text-decoration:none; color:inherit; }
  .title b { font-size:17px; line-height:1.2; }
  .title span { color:var(--muted); font-size:12.5px; line-height:1.3; overflow-wrap:anywhere; }
  .iconbtn { width:48px; height:48px; border:0; color:var(--ink); font-size:20px; cursor:pointer; }
  .sheet { position:fixed; z-index:1000; left:0; right:0; bottom:0; max-height:50vh; background:var(--sheet);
    border-radius:22px 22px 0 0; box-shadow:0 -4px 20px rgba(0,0,0,.12); padding:10px 16px calc(16px + env(safe-area-inset-bottom)); overflow-y:auto; }
  .grab { display:block; width:100%; height:28px; margin:-6px 0 4px; padding:0; border:0; background:none; cursor:grab; touch-action:none; }
  .grab::before { content:""; display:block; width:44px; height:5px; border-radius:3px; background:var(--muted); opacity:.55; margin:0 auto; }
  .sheet.small { max-height:none; height:132px; overflow:hidden; } .sheet.big { max-height:none; height:86vh; }
  .sub { color:var(--muted); margin:2px 0 8px; font-size:13.5px; }
  .trip { border-top:1px solid var(--line); padding:10px 4px; cursor:pointer; }
  .trip[aria-selected="true"] { background:var(--tile); border-radius:12px; border-top-color:transparent; }
  .trip[aria-selected="true"] + .trip { border-top-color:transparent; }
  .trip .k { font-size:12px; letter-spacing:.05em; text-transform:uppercase; color:var(--muted); }
  .trip .r { font-weight:600; }
  .nums { display:grid; grid-template-columns:repeat(4, 1fr); gap:6px; margin-top:6px; }
  .nums div { font-variant-numeric:tabular-nums; }
  .nums b { display:block; font-size:17px; }
  .nums span { color:var(--muted); font-size:11.5px; }
  .late { color:var(--s3); }
  .legend { display:flex; gap:12px; flex-wrap:wrap; color:var(--muted); font-size:12.5px; margin:6px 0 4px; }
  .legend i { display:inline-block; width:18px; height:5px; border-radius:3px; vertical-align:middle; margin-right:5px; }
  .legend i.stop { width:11px; height:11px; border-radius:50%; background:var(--s3); opacity:.9; }
  .legend i.dash { height:0; border-top:2px dashed var(--muted); border-radius:0; }
  .legend i.badge-i { width:auto; height:auto; padding:0 4px; font-style:normal; font-size:10px; border:1.5px solid var(--ink); border-radius:6px; background:#fff; color:#1d2330; }
  .times { color:var(--muted); font-size:12.5px; margin:2px 0 0; font-variant-numeric:tabular-nums; }
  .of { font-size:12.5px; margin-top:4px; }
  .head { font-size:13.5px; margin:2px 0 6px; }
  .wbadge { background:#fff; color:#1d2330; border:1.5px solid #1d2330; border-radius:8px; padding:2px 7px; font-weight:700;
    font-size:12px; white-space:nowrap; box-shadow:0 1px 4px rgba(0,0,0,.25); }
  .badge { display:inline-block; background:var(--badge-bg); color:var(--badge-ink); font-weight:600; font-size:11px;
    letter-spacing:.04em; padding:3px 8px; border-radius:6px; text-transform:uppercase; }
  .note { color:var(--muted); font-size:12.5px; margin-top:12px; }
  .leaflet-tooltip { background:var(--chip); color:var(--ink); border:0; box-shadow:var(--shadow); border-radius:10px; }
  .leaflet-tooltip-top:before { border-top-color:var(--chip); }
  @media (min-width: 900px) {
    .sheet { left:16px; right:auto; bottom:16px; width:420px; border-radius:20px; max-height:calc(100vh - 110px); }
    .top { right:auto; width:420px; }
  }
  .road-label span { display:inline-block; transform:translate(-50%,-50%); white-space:nowrap; font-weight:800;
    font-size:15px; letter-spacing:.02em; color:var(--ink); padding:2px 8px; border-radius:8px;
    background:color-mix(in srgb, var(--sheet) 82%, transparent); box-shadow:0 1px 3px rgba(0,0,0,.18); }
</style>
</head>
<body>
<div id="map" aria-label="Map of sample trips"></div>
<div class="top">
  <a class="card title" href="./" aria-label="Back to the progress page"><b>Drive along</b><span>‹ Calgary traffic model · __BUILT__</span></a>
  <button class="card iconbtn" id="theme" title="Light or dark" aria-label="Switch light or dark">◐</button>
</div>
<section class="sheet" aria-label="Sample trips">
  <button class="grab" id="grab" aria-label="Show more or less of the trip list" aria-expanded="true"></button>
  <div class="head">__HEAD__</div>
  <div class="sub">__N__ of them below, __WINDOW__. Tap one to see where it was slow and where it stood still.</div>
  <div class="legend"><span>Speed over each 75 m, stops included:</span><span><i style="background:var(--s0);height:3px"></i>≥70% of limit</span><span><i style="background:var(--s1);height:5px"></i>50–70%</span>
    <span><i style="background:var(--s2);height:7px"></i>30–50%</span><span><i style="background:var(--s3);height:9px"></i>&lt;30% (the thicker, the slower)</span><span><i class="stop"></i>stood still (size = time)</span><span>○ start ● end</span>
    <span><i class="dash"></i>the model moved the car on</span></div>
  <div id="list"></div>
  <p class="note"><span class="badge">Simulation</span> __NOTE__</p>
  <p class="note">__FOOTER__</p>
</section>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
        integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<script>
const TRIPS = __DATA__;
const ROADS = __ROADS__;
const END = "__END__";
const WEIGHT = [4, 6, 8, 10];   // line width by speed class: colour is never the only cue (review 21)
(function () {
  const $ = (id) => document.getElementById(id);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  let theme = localStorage.getItem("cts-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.dataset.theme = theme;
  const map = L.map("map", { zoomControl: false, minZoom: 11, maxZoom: 18 });
  L.control.zoom({ position: "topright" }).addTo(map);
  // A real street map underneath (Jaime: "the road overlaid on the map so you can quickly see, oh, they did take this").
  // Esri World Street Map: every street with its name, no key, and it loads from a file opened on a phone.
  // Dark mode keeps the dark grey canvas with its street-name layer.
  const tiles = {
    light: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"],
    dark: ["https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
           "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}"],
  };
  const attrib = 'Esri, HERE, Garmin, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · SUMO simulation';
  map.createPane("labels"); map.getPane("labels").style.zIndex = 450; map.getPane("labels").style.pointerEvents = "none";
  map.createPane("basemapLabels"); map.getPane("basemapLabels").style.zIndex = 250; map.getPane("basemapLabels").style.pointerEvents = "none";
  let base = [];
  function setTiles() {
    base.forEach((l) => map.removeLayer(l));
    base = tiles[theme].map((u, i) => L.tileLayer(u, { attribution: i ? "" : attrib, maxZoom: 19, maxNativeZoom: 18,
      pane: i ? "basemapLabels" : "tilePane", opacity: theme === "light" ? 0.85 : 1 }).addTo(map));
  }
  setTiles();
  // Big labels for the main roads, so the page reads at a glance
  const roadLabels = L.featureGroup().addTo(map);
  map.createPane("roadLabels"); map.getPane("roadLabels").style.zIndex = 350; map.getPane("roadLabels").style.pointerEvents = "none";
  ROADS.forEach((r) => L.marker([r[1], r[2]], { pane: "roadLabels", interactive: false,
    icon: L.divIcon({ className: "road-label", html: "<span>" + r[0] + "</span>", iconSize: null }) }).addTo(roadLabels));
  map.on("zoomend", () => { const z = map.getZoom(); roadLabels.eachLayer((m) => { const el = m.getElement(); if (el) el.style.display = z >= 12 && z <= 16 ? "" : "none"; }); });
  const all = L.featureGroup().addTo(map), sel = L.featureGroup().addTo(map);
  const mm = (s) => Math.floor(s / 60) + ":" + String(Math.round(s % 60)).padStart(2, "0");
  let current = -1;

  function drawAll() {
    all.clearLayers();
    TRIPS.forEach((t, i) => {
      const l = L.polyline(segs(t.path).map((g) => g.map((p) => [p[0], p[1]])),
        { color: css("--muted"), weight: 3, opacity: 0.45, dashArray: t.outside ? "6 6" : null }).addTo(all);
      l.on("click", () => pick(i));
    });
  }
  // split a path at the points that follow a gap (p[3] = 1)
  function segs(p) {
    const out = [[]];
    p.forEach((q) => { if (q[3] && out[out.length - 1].length) out.push([]); out[out.length - 1].push(q); });
    return out;
  }
  function pick(i, fit = true) {
    current = i;
    document.querySelectorAll(".trip").forEach((el, j) => el.setAttribute("aria-selected", j === i));
    sel.clearLayers();
    const t = TRIPS[i], cols = ["--s0", "--s1", "--s2", "--s3"].map(css), p = t.path;
    if (t.outside) {
      L.polyline(p.map((q) => [q[0], q[1]]), { color: css("--muted"), weight: 4, dashArray: "8 7", opacity: 0.95 })
        .bindTooltip("Planned route · never got onto the map", { sticky: true }).addTo(sel);
      L.marker([p[0][0], p[0][1]], { icon: L.divIcon({ className: "", html: '<div class="wbadge">🚗 ' + t.badge + '</div>',
        iconSize: null, iconAnchor: [0, 30] }) })
        .bindTooltip("Waiting to get in here · " + t.from, { direction: "top" }).addTo(sel);
      L.circleMarker([p[0][0], p[0][1]], { radius: 7, color: css("--ink"), weight: 3, fillColor: css("--sheet"), fillOpacity: 1 }).addTo(sel);
    } else {
      segs(p).forEach((g) => L.polyline(g.map((q) => [q[0], q[1]]), { color: css("--sheet"), weight: 14, opacity: 0.9 }).addTo(sel));
      segs(p).forEach((g) => {
        let run = [g[0]];
        for (let k = 1; k < g.length; k++) {
          run.push(g[k]);
          if (k === g.length - 1 || g[k + 1][2] !== g[k][2]) {
            L.polyline(run.map((q) => [q[0], q[1]]), { color: cols[g[k][2]], weight: WEIGHT[g[k][2]], lineCap: "round" }).addTo(sel);
            run = [g[k]];
          }
        }
      });
      t.gaps.forEach((g) => L.polyline([[g[0], g[1]], [g[2], g[3]]], { color: css("--ink"), weight: 2, dashArray: "4 5", opacity: 0.8 })
        .bindTooltip(g[5] === "crash" ? "overlapped another car here; the model lifted it off and put it back further on"
                     : "stood here 5 minutes; the model moved the car on", { sticky: true }).addTo(sel));
    }
    const end = (q, txt, fill) => L.circleMarker([q[0], q[1]], { radius: 8, color: css("--ink"), weight: 3, fillColor: fill, fillOpacity: 1 })
      .bindTooltip(txt, { direction: "top" }).addTo(sel);
    if (!t.outside) {
      end(p[0], "Start · " + t.from + " · got on the road " + t.departClock + " pm", css("--sheet"));
      end(p[p.length - 1], t.driving ? "Still driving at " + END + " · " + t.to : "End · " + t.to, css("--accent"));
    }
    t.stops.forEach((s) => {
      L.circleMarker([s[0], s[1]], { radius: Math.min(3 + Math.sqrt(s[2]) * 0.6, 13), color: css("--sheet"), weight: 2,
        fillColor: css("--s3"), fillOpacity: 0.9 })
        .bindTooltip("Stood " + mm(s[2]) + (s[5] > 1 ? " (" + s[5] + " stops)" : "") + " from " + s[3] + " pm" + (s[4] ? " · " + s[4] : ""),
          { direction: "top" }).addTo(sel);
    });
    if (fit) {
      const sheet = document.querySelector(".sheet"), wide = innerWidth >= 900;
      map.fitBounds(sel.getBounds(), { paddingTopLeft: [wide ? 460 : 20, 80], paddingBottomRight: [20, wide ? 20 : sheet.offsetHeight + 20] });
    }
  }
  $("list").innerHTML = TRIPS.map((t, i) => `
    <div class="trip" role="button" tabindex="0" aria-selected="false" data-i="${i}">
      <div class="k">${t.kind}${t.matches > 1 ? " · typical of " + t.matches + " sampled" : ""}</div>
      <div class="r">${t.from} → ${t.to}</div>
      <div class="sub" style="margin:0">via ${t.via}</div>
      <div class="times">${t.times}</div>
      ${t.note ? `<div class="of">${t.note}</div>` : ""}
      ${t.outside ? `
      <div class="nums">
        <div><b class="late">${mm(t.d2d)}</b><span>waited so far</span></div>
        <div><b>${t.planKm}</b><span>km planned</span></div>
      </div>` : `
      <div class="nums">
        <div><b class="${t.d2d > 1.6 * t.ff ? "late" : ""}">${mm(t.d2d)}</b><span>${t.driving ? "so far, door to door" : "door to door"}</span></div>
        <div><b>${mm(t.tt)}</b><span>on the road · free ${mm(t.ff)}</span></div>
        <div><b>${mm(t.wait)}</b><span>stood still</span></div>
        <div><b>${t.nstops}</b><span>stops</span></div>
      </div>
      ${t.waitOut >= 30 ? `<div class="of late">of which ${mm(t.waitOut)} waiting to get onto the map</div>` : ""}`}
    </div>`).join("");
  document.querySelectorAll(".trip").forEach((el) => {
    el.addEventListener("click", () => pick(+el.dataset.i));
    el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") pick(+el.dataset.i); });
  });
  let rz; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { map.invalidateSize(); if (current >= 0) pick(current); }, 200); });
  // The grab bar: tap to cycle the list between half, small and tall; or drag it (review 13 and 21: it did nothing)
  const sheet = document.querySelector(".sheet"), grab = $("grab");
  const setSize = (sz) => {
    sheet.classList.toggle("small", sz === "small"); sheet.classList.toggle("big", sz === "big");
    sheet.style.height = ""; grab.setAttribute("aria-expanded", sz !== "small");
    if (sz !== "big" && current >= 0) setTimeout(() => pick(current), 220);
  };
  let size = "half", drag = null;
  grab.addEventListener("pointerdown", (e) => { drag = { y: e.clientY, h: sheet.offsetHeight, moved: false }; grab.setPointerCapture(e.pointerId); });
  grab.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dy = drag.y - e.clientY;
    if (Math.abs(dy) > 6) drag.moved = true;
    if (drag.moved) { sheet.classList.remove("small", "big"); sheet.style.maxHeight = "none";
      sheet.style.height = Math.max(110, Math.min(innerHeight * 0.9, drag.h + dy)) + "px"; }
  });
  grab.addEventListener("pointerup", () => {
    if (!drag) return;
    const moved = drag.moved, h = sheet.offsetHeight; drag = null; sheet.style.maxHeight = "";
    if (moved) size = h < innerHeight * 0.3 ? "small" : h > innerHeight * 0.65 ? "big" : "half";
    else size = { half: "small", small: "big", big: "half" }[size];
    setSize(size);
  });
  grab.addEventListener("click", (e) => { if (e.detail === 0) { size = { half: "small", small: "big", big: "half" }[size]; setSize(size); } });
  drawAll();
  map.fitBounds(all.getBounds(), { padding: [20, 20] });
  pick(0);
  $("theme").onclick = () => {
    theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = theme; localStorage.setItem("cts-theme", theme);
    setTiles(); drawAll(); if (current >= 0) pick(current, false);
  };
})();
</script>
</body>
</html>
"""


def km(m: float) -> str:
    return f"{m / 1000:.1f}"


def route_length(net, edges: list[str]) -> float:
    """metres along a route, the distance inside each junction included (review 21: the plan added up the road
    pieces only and came out 13-28% short of the driven length). Needs the net read withInternal=True.
    Checked on 200 arrived cars: within 0.4% of tripinfo's routeLength (pieces alone: 17% short)."""
    total = 0.0
    for a, b in zip(edges, edges[1:] + [None]):
        if not net.hasEdge(a):
            continue
        ea = net.getEdge(a)
        total += ea.getLength()
        if b is None or not net.hasEdge(b):
            continue
        best = None
        for c in ea.getOutgoing().get(net.getEdge(b), []):
            v, L, guard = c.getViaLaneID(), 0.0, 0
            while v and guard < 8:      # an internal lane can be split in two; follow it to the end
                ln = net.getLane(v)
                L += ln.getLength()
                oc = ln.getOutgoing()
                v = oc[0].getViaLaneID() if oc and oc[0].getViaLaneID() else None
                guard += 1
            best = L if best is None else min(best, L)
        total += best or 0.0
    return total


def route_line(net, edges: list[str]) -> list[list]:
    pts: list[list] = []
    for eid in edges:
        try:
            sh = net.getEdge(eid).getShape()
        except Exception:
            continue
        for x, y in sh:
            lon, lat = net.convertXY2LonLat(x, y)
            q = [round(lat, 5), round(lon, 5), 0, 0]
            if not pts or abs(q[0] - pts[-1][0]) + abs(q[1] - pts[-1][1]) > 0.0003:
                pts.append(q)
    return pts


def fcd_share(meta: dict) -> float:
    args = meta.get("args", [])
    if "--device.fcd.probability" in args:
        try:
            return float(args[args.index("--device.fcd.probability") + 1])
        except (IndexError, ValueError):
            pass
    return 0.02


# name in the network -> (label, where along the road, 0 = south/west end); spread so labels don't collide
MAIN_ROADS = {"Macleod Trail": ("Macleod Tr", 0.2), "Blackfoot Trail": ("Blackfoot Tr", 0.45),
              "Glenmore Trail": ("Glenmore Tr", 0.12), "Elbow Drive": ("Elbow Dr", 0.75),
              "Heritage Drive": ("Heritage Dr", 0.85)}


def road_labels(net) -> list:
    """One big label per main road, at its chosen point along it."""
    out = []
    for full, (short, f) in MAIN_ROADS.items():
        pts = []
        for e in net.getEdges():
            if e.getFunction() != "internal" and e.getName().startswith(full):
                sh = e.getShape(); x, y = sh[len(sh) // 2]
                lon, lat = net.convertXY2LonLat(x, y)
                pts.append((lat, lon))
        if not pts:
            continue
        ns = (max(p[0] for p in pts) - min(p[0] for p in pts)) > (max(p[1] for p in pts) - min(p[1] for p in pts)) * 0.7
        pts.sort(key=lambda p: p[0] if ns else p[1])
        lat, lon = pts[int(f * (len(pts) - 1))]
        out.append([short, round(lat, 6), round(lon, 6)])
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--net", type=Path, help="the run's network (default: run.json's frozen copy)")
    ap.add_argument("--routes", type=Path, help="the run's route file (default: run.json's frozen copy)")
    ap.add_argument("--random", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, help="default: sim/macleod/runs/trips_<run>.html")
    ap.add_argument("--docs", action="store_true", help="also write docs/trips.html")
    ap.add_argument("--note", default="", help="extra text for the page footer")
    a = ap.parse_args()
    run = a.run
    fcd = next((p for p in [run / "fcd.xml.gz", run / "fcd.xml"] if p.exists()), None)
    if fcd is None:
        sys.exit(f"no fcd.xml.gz in {run}: re-run it with experiment.py --diag (or --fcd-sample 0.02)")
    try:
        rr = Run(run, net=a.net, routes=a.routes)
    except ReaderError as ex:
        sys.exit(str(ex))
    meta = rr.meta
    net_path = rr.net_path
    begin, end = rr.begin, rr.end
    END = clock(end)
    print(f"reading {net_path}")
    net = sumolib.net.readNet(str(net_path), withInternal=True)
    print(f"reading {fcd}")
    cars = read_fcd(fcd)
    moves: dict[str, list[float]] = defaultdict(list)
    for tm, _, vid, why in rr.moved_on():
        moves[vid].append((tm, why))
    trips = [t for vid, pts in cars.items()
             if len(pts) > 30 and (t := analyse(vid, pts, net, end, rr.cars.get(vid), moves.get(vid)))]
    n_drv = sum(1 for t in trips if t["driving"]); n_gap = sum(1 for t in trips if t["gaps"])
    sampled_moves = sum(len(moves[v]) for v in cars if v in moves)
    marked = sum(len(t["gaps"]) for t in trips)
    print(f"{len(cars)} sampled cars, {len(trips)} trips kept ({n_drv} still driving at {END}, {n_gap} moved on by the "
          f"model: {marked} of the log's {sampled_moves} moves of sampled cars marked)")
    if rr.has_trips:
        smp = [c for c in rr.cars.values() if c.sampled]
        arrived = sum(1 for c in smp if c.arrival is not None)
        w5 = sum(1 for c in smp if c.wait_outside(end) > WAIT_LONG)
        share = fcd_share(meta)
        about = round(len(rr.never) * share)
        head = (f"Of {len(smp):,} sampled cars: {arrived:,} arrived, {len(smp) - arrived:,} were still driving at {END}, "
                f"{w5:,} waited over 5 minutes to get in. About {about:,} more never got onto the map.")
        print(head + f" (all cars: {len(rr.never):,} never got in; stats.xml waiting {rr.stats.get('waiting')}, "
                     f"loaded - inserted {rr.stats.get('loaded', 0) - rr.stats.get('inserted', 0)})")
    else:
        print(f"no tripinfo.xml in {run}: {rr.stats_line()}")
        head = f"{len(trips):,} sampled cars. {rr.stats_line().capitalize()}." if rr.stats else f"{len(trips):,} sampled cars."
    glen = [net.convertXY2LonLat(*e.getShape()[0])[1] for e in net.getEdges() if "Glenmore" in e.getName()]
    glen_lat = statistics.median(glen) if glen else 90
    chosen, used = [], set()
    for label, _, cands in patterns(trips, glen_lat):
        cands = [t for t in cands if t["id"] not in used]
        print(f"  {label}: {len(cands)} matching")
        if cands:
            t = typical(cands)
            used.add(t["id"])
            chosen.append({**t, "kind": label, "matches": len(cands)})
    rest = [t for t in trips if t["id"] not in used]
    if rest:
        t = max(rest, key=lambda t: t["delay"])
        used.add(t["id"])
        chosen.append({**t, "kind": "Unluckiest sampled trip", "matches": 1})
    rng = random.Random(a.seed)
    pool = [t for t in trips if t["id"] not in used and t["length"] > 1500]
    rng.shuffle(pool)
    pairs = {(t["from"], t["to"]) for t in chosen}
    for t in pool:
        if sum(1 for c in chosen if c["kind"] == "Random trip") >= a.random:
            break
        if (t["from"], t["to"]) in pairs:
            continue          # review 13: no repeated from/to pair among the random trips
        pairs.add((t["from"], t["to"]))
        chosen.append({**t, "kind": "Random trip", "matches": 1})
    # unfinished cars: planned length of the last route
    plan_len = {}
    drv = {t["id"] for t in chosen if t["driving"]}
    for vid, (edges, _) in rr.last_routes(drv).items():
        plan_len[vid] = route_length(net, edges)
    out = []
    for t in chosen:
        via = [short(n[0]) for n in t["seq"] if n[0] and n[1] >= 250]
        if not via:   # review 21: a trip that never left Elbow Drive read "via side streets"
            via = [short(n[0]) for n in t["seq"] if n[0]]
        via = [v for i, v in enumerate(via) if i == 0 or via[i - 1] != v][:5]
        note = ""
        if t["kind"] == "Unluckiest sampled trip" and t["length"] < 1000 and t["tt"] > 1200:
            ent = net.getEdge(t["entrance"]).getName() if t.get("entrance") and net.hasEdge(t["entrance"]) else ""
            where = short(road(ent)) if ent else "its entrance"
            note = (f"It covered only {round(t['length']):,} m in {round(t['tt'] / 60)} minutes on the road, after "
                    f"{round(t['wait_out'] / 60)} minutes waiting outside: the queue at the model's {where} entrance. "
                    "That is a fault of the model (too many cars sent there), not of the real street.")
        if t["driving"]:
            pl = plan_len.get(t["id"])
            last = f"still driving at {END} · {round(t['tt'] / 60)} min in · {km(t['length'])}" + \
                   (f" of {km(pl)} km done" if pl else " km done")
        else:
            last = f"arrived {clock(t['arrive'])}"
        times = (f"wanted to leave {clock(t['wanted'])} · got on the road {clock(t['depart'])} · " if rr.has_trips
                 else f"got on the road {clock(t['depart'])} · ") + last
        if t["gaps"]:
            times += f" · the model moved it on {len(t['gaps'])}×" if len(t["gaps"]) > 1 else " · the model moved it on once"
        out.append({k: t[k] for k in ("kind", "matches", "from", "to", "nstops", "path", "stops", "gaps", "driving")} |
                   {"id": t["id"], "departClock": clock(t["depart"]), "tt": round(t["tt"]), "ff": round(t["ff"]),
                    "wait": round(t["wait"]), "d2d": round(t["d2d"]), "waitOut": round(t["wait_out"]), "times": times,
                    "via": " · ".join(via) or "unnamed roads only", "note": note})
        print(f"  {t['kind']:<40} {t['id']:<22} {clock(t['wanted'])}/{clock(t['depart'])} {out[-1]['from']} -> "
              f"{out[-1]['to']}: door to door {mmss(t['d2d'])} (waited {mmss(t['wait_out'])}, free {mmss(t['ff'])}), "
              f"stood {mmss(t['wait'])}, {t['nstops']} stops{' STILL DRIVING' if t['driving'] else ''}"
              f"{' MOVED ON' if t['gaps'] else ''}")
    # one car that never got onto the map: at the busiest entrance, the median wanted time there
    if rr.never:
        ent = rr.waiting_at(end)
        busiest = max(ent, key=ent.get)
        cands = sorted((c for c in rr.never if c.entrance == busiest and c.edges), key=lambda c: c.wanted)
        if cands:
            c = cands[len(cands) // 2]
            line = route_line(net, c.edges)
            e0 = net.getEdge(c.edges[0]) if net.hasEdge(c.edges[0]) else None
            e1 = next((net.getEdge(e) for e in reversed(c.edges) if net.hasEdge(e) and net.getEdge(e).getName()), None)
            named = [road(net.getEdge(e).getName()) for e in c.edges if net.hasEdge(e) and net.getEdge(e).getName()]
            via = [short(v) for i, v in enumerate(named) if i == 0 or named[i - 1] != v][1:5]
            plan_m = route_length(net, c.edges)
            if line:
                out.append({"kind": "Still waiting", "matches": 1, "outside": True, "id": c.id,
                            "from": short(e0.getName()) if e0 and e0.getName() else "edge of the map",
                            "to": short(e1.getName()) if e1 and e1.getName() else "unnamed street",
                            "via": " · ".join(via) or "side streets", "path": line, "stops": [], "gaps": [],
                            "driving": False, "nstops": 0, "tt": 0, "ff": 0, "wait": 0, "waitOut": round(end - c.wanted),
                            "d2d": round(end - c.wanted), "planKm": km(plan_m), "departClock": "",
                            "badge": f"{ent[busiest]:,} waiting",
                            "times": f"wanted to leave {clock(c.wanted)} · still outside at {END}"})
                print(f"  Still waiting: {c.id} at {busiest} ({ent[busiest]} waiting there), wanted {clock(c.wanted)}")
    if not out:
        sys.exit("no trips to show")
    note = (f"Sampled cars from run <b>{run.name}</b> (network {rr.net_sha}, routes {rr.inputs['routes'][1]}). "
            "Door to door = waiting to get onto the map plus time on the road. "
            "Free-flow time = the same path driven at the speed limit. Stood still = time below 0.1 m/s; "
            f"a stop is standing still {MIN_STOP}+ s. {a.note}")
    footer = FOOTER if rr.has_trips else NO_DIAG + " " + FOOTER
    from datetime import datetime
    t = datetime.now()
    built = f"Built {t:%b} {t.day}, {(t.hour - 1) % 12 + 1}:{t.minute:02d} {'am' if t.hour < 12 else 'pm'} from run {run.name}"
    html = (PAGE.replace("__BUILT__", built).replace("__RUN__", run.name).replace("__N__", str(len(out)))
            .replace("__WINDOW__", f"{clock(begin)}–{clock(end)} pm").replace("__NOTE__", note)
            .replace("__HEAD__", head).replace("__FOOTER__", footer).replace("__END__", END)
            .replace("__ROADS__", json.dumps(road_labels(net), separators=(",", ":")))
            .replace("__DATA__", json.dumps(out, separators=(",", ":"))))
    runs = run.parent.parent if run.parent.name == "exp" else run.parent
    dest = a.out or runs / f"trips_{run.name}.html"
    dest.write_text(html, encoding="utf-8")
    print(f"wrote {dest} ({dest.stat().st_size // 1024} KB)")
    if a.docs:
        d = ROOT / "docs" / "trips.html"
        d.write_text(html, encoding="utf-8")
        print(f"wrote {d}")


if __name__ == "__main__":
    main()
