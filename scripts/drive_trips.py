"""Drive along: sample trips from a run, drawn on a street map.

Picks a handful of simulated cars by route pattern (Heritage -> north on
Macleod to Glenmore, Blackfoot northbound end to end, a 42 Ave crossing,
Glenmore westbound through, Southland -> Macleod) plus a few random trips, and
writes one self-contained HTML page (Leaflet, data inlined). The panel lists
each trip: from/to streets, depart time, travel time, free-flow time, time spent
stopped and number of stops. Tap a trip to see its route coloured by speed and
a marker at every place it stood still.

For each pattern the trip shown is the typical one (median delay) of all
sampled cars that match it; the panel says how many matched.

Needs per-car positions from the run: run experiment.py with --fcd-sample
(e.g. 0.02 = 2 % of cars, written to <run>/fcd.xml.gz; 3 % of a jammed 3-5 pm run was 25 MB).
The network comes from the run's run.json, or --net.

Run:
  .venv/Scripts/python scripts/experiment.py "myrun" --hours 2 --detail --fcd-sample 0.02
  .venv/Scripts/python scripts/drive_trips.py sim/macleod/runs/exp/myrun
      -> sim/macleod/runs/trips_myrun.html (gitignored)
  --docs        also write docs/trips.html (for GitHub/GitLab pages; commit it yourself)
  --random N    number of random trips (default 3), --seed S
  --net FILE    network, if the run has no run.json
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


def analyse(vid: str, pts: list, net, begin: float, end: float) -> dict | None:
    if pts[0][0] <= begin + 1 or pts[-1][0] >= end - 1:
        return None                                   # started before the window or never arrived
    for p, q in zip(pts, pts[1:]):
        if q[0] - p[0] > 1.5 or dist_m(p[1:3], q[1:3]) > 80:
            return None                               # teleported / gap
    ff = 0.0
    wait = 0.0
    stops = []
    run = None
    names: list[list] = []                            # [road, metres, lon0, lat0, lon1, lat1]
    path = []
    dt = pts[1][0] - pts[0][0] if len(pts) > 1 else 1.0
    for i, (t, x, y, v, lane) in enumerate(pts):
        try:
            ln = net.getLane(lane)
            lim = ln.getSpeed()
            edge = ln.getEdge()
        except Exception:
            lim, edge = 13.9, None
        ff += v * dt / lim if lim else 0
        ratio = v / lim if lim else 1
        cls = 0 if ratio >= 0.7 else 1 if ratio >= 0.5 else 2 if ratio >= 0.3 else 3
        path.append([round(y, 5), round(x, 5), cls])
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
    # keep the path small: drop points while the car stands still or nothing changes
    slim = [path[0]]
    for p in path[1:-1]:
        if p[2] != slim[-1][2] or abs(p[0] - slim[-1][0]) + abs(p[1] - slim[-1][1]) > 0.0004:
            slim.append(p)
    slim.append(path[-1])
    full_first = next((net.getLane(p[4]).getEdge().getName() for p in pts if _named(net, p[4])), first)
    full_last = next((net.getLane(p[4]).getEdge().getName() for p in reversed(pts) if _named(net, p[4])), last)
    tt = pts[-1][0] - pts[0][0] + dt
    length = sum(p[3] * dt for p in pts)
    return {"id": vid, "depart": pts[0][0], "arrive": pts[-1][0] + dt, "tt": tt, "ff": ff, "wait": wait,
            "nstops": len(stops), "length": length, "from": short(full_first), "to": short(full_last),
            "seq": seq, "path": slim,
            "stops": [[round(s[2], 5), round(s[1], 5), round(s[3]), clock(s[0]), short(s[4]) if s[4] else "", s[5]]
                      for s in places]}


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

    return [("Heritage → north on Macleod → Glenmore", "her", [t for t in trips if her_mac_glen(t)]),
            ("Blackfoot northbound, end to end", "bf", [t for t in trips if blackfoot_nb(t)]),
            ("Across on 42 Ave", "42", [t for t in trips if ave42(t)]),
            ("Glenmore westbound, through", "gm", [t for t in trips if glenmore_wb(t)]),
            ("Southland → Macleod", "sl", [t for t in trips if southland_mac(t)])]


def typical(cands: list[dict]) -> dict:
    """the trip with the median delay among the matches (prefer 4-5 pm departures)."""
    peak = [t for t in cands if 57600 <= t["depart"] < 61200] or cands
    peak = sorted(peak, key=lambda t: t["tt"] - t["ff"])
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
    --s0:#2f9e5a; --s1:#e9c43b; --s2:#ef7a2e; --s3:#b3261e; --shadow:0 2px 12px rgba(20,24,36,.12); }
  [data-theme="dark"] { --bg:#1b1d22; --sheet:#22252c; --ink:#eef0f4; --muted:#9aa1ad; --line:#343843; --chip:#2a2e36;
    --tile:#2a2e36; --accent:#8ab4f8; --badge-bg:#1f2c3d; --badge-ink:#8ab4f8; --route:#8ab4f8;
    --s0:#3fbf6f; --s1:#f2d04a; --s2:#f5893a; --s3:#e5483d; --shadow:0 2px 12px rgba(0,0,0,.4); }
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
  .title { flex:1; padding:12px 16px; display:flex; gap:10px; align-items:baseline; min-width:0; }
  .title b { font-size:17px; white-space:nowrap; }
  .title span { color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .iconbtn { width:48px; height:48px; border:0; color:var(--ink); font-size:20px; cursor:pointer; }
  .sheet { position:fixed; z-index:1000; left:0; right:0; bottom:0; max-height:50vh; background:var(--sheet);
    border-radius:22px 22px 0 0; box-shadow:0 -4px 20px rgba(0,0,0,.12); padding:10px 16px calc(16px + env(safe-area-inset-bottom)); overflow-y:auto; }
  .grab { width:40px; height:4px; border-radius:2px; background:var(--line); margin:0 auto 10px; }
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
  .legend i.stop { width:11px; height:11px; border-radius:50%; background:var(--ink); opacity:.8; }
  .badge { display:inline-block; background:var(--badge-bg); color:var(--badge-ink); font-weight:600; font-size:11px;
    letter-spacing:.04em; padding:3px 8px; border-radius:6px; text-transform:uppercase; }
  .note { color:var(--muted); font-size:12.5px; margin-top:12px; }
  .leaflet-tooltip { background:var(--chip); color:var(--ink); border:0; box-shadow:var(--shadow); border-radius:10px; }
  .leaflet-tooltip-top:before { border-top-color:var(--chip); }
  @media (min-width: 900px) {
    .sheet { left:16px; right:auto; bottom:16px; width:420px; border-radius:20px; max-height:calc(100vh - 110px); }
    .top { right:auto; width:420px; }
  }
</style>
</head>
<body>
<div id="map" aria-label="Map of sample trips"></div>
<div class="top">
  <div class="card title"><span>Macleod model</span><span>›</span><b>Drive along</b><span>· __RUN__</span></div>
  <button class="card iconbtn" id="theme" title="Light or dark" aria-label="Switch light or dark">◐</button>
</div>
<section class="sheet" aria-label="Sample trips">
  <div class="grab"></div>
  <div class="sub">__N__ simulated cars, __WINDOW__. Tap one to see where it was slow and where it stood still.</div>
  <div class="legend"><span><i style="background:var(--s0)"></i>≥70% of limit</span><span><i style="background:var(--s1)"></i>50–70%</span>
    <span><i style="background:var(--s2)"></i>30–50%</span><span><i style="background:var(--s3)"></i>&lt;30%</span><span><i class="stop"></i>stood still (size = time)</span><span>○ start ● end</span></div>
  <div id="list"></div>
  <p class="note"><span class="badge">Simulation</span> __NOTE__</p>
</section>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
        integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<script>
const TRIPS = __DATA__;
(function () {
  const $ = (id) => document.getElementById(id);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  let theme = localStorage.getItem("cts-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.dataset.theme = theme;
  const map = L.map("map", { zoomControl: false, minZoom: 11, maxZoom: 18 });
  L.control.zoom({ position: "topright" }).addTo(map);
  const tiles = {
    light: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    dark: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    lightLabels: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
    darkLabels: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
  };
  const attrib = 'Esri, HERE, Garmin, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · SUMO simulation';
  map.createPane("labels"); map.getPane("labels").style.zIndex = 450; map.getPane("labels").style.pointerEvents = "none";
  let base, labels;
  function setTiles() {
    if (base) { map.removeLayer(base); map.removeLayer(labels); }
    base = L.tileLayer(tiles[theme], { attribution: attrib, maxZoom: 19, maxNativeZoom: 16 }).addTo(map);
    labels = L.tileLayer(tiles[theme + "Labels"], { pane: "labels", maxZoom: 19, maxNativeZoom: 16 }).addTo(map);
  }
  setTiles();
  const all = L.featureGroup().addTo(map), sel = L.featureGroup().addTo(map);
  const mm = (s) => Math.floor(s / 60) + ":" + String(Math.round(s % 60)).padStart(2, "0");
  let current = -1;

  function drawAll() {
    all.clearLayers();
    TRIPS.forEach((t, i) => {
      const l = L.polyline(t.path.map((p) => [p[0], p[1]]), { color: css("--muted"), weight: 3, opacity: 0.45 }).addTo(all);
      l.on("click", () => pick(i));
    });
  }
  function pick(i, fit = true) {
    current = i;
    document.querySelectorAll(".trip").forEach((el, j) => el.setAttribute("aria-selected", j === i));
    sel.clearLayers();
    const t = TRIPS[i], cols = ["--s0", "--s1", "--s2", "--s3"].map(css), p = t.path;
    L.polyline(p.map((q) => [q[0], q[1]]), { color: css("--sheet"), weight: 10, opacity: 0.9 }).addTo(sel);
    let run = [p[0]];
    for (let k = 1; k < p.length; k++) {
      run.push(p[k]);
      if (k === p.length - 1 || p[k + 1][2] !== p[k][2]) {
        L.polyline(run.map((q) => [q[0], q[1]]), { color: cols[p[k][2]], weight: 6, lineCap: "round" }).addTo(sel);
        run = [p[k]];
      }
    }
    const end = (q, txt, fill) => L.circleMarker([q[0], q[1]], { radius: 8, color: css("--ink"), weight: 3, fillColor: fill, fillOpacity: 1 })
      .bindTooltip(txt, { direction: "top" }).addTo(sel);
    end(p[0], "Start · " + t.from + " · " + t.departClock + " pm", css("--sheet"));
    end(p[p.length - 1], "End · " + t.to, css("--accent"));
    t.stops.forEach((s) => {
      L.circleMarker([s[0], s[1]], { radius: Math.min(3 + Math.sqrt(s[2]) * 0.6, 13), color: css("--sheet"), weight: 2,
        fillColor: css("--ink"), fillOpacity: 0.8 })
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
      <div class="nums">
        <div><b>${t.departClock}</b><span>left (pm)</span></div>
        <div><b class="${t.tt > 1.6 * t.ff ? "late" : ""}">${mm(t.tt)}</b><span>took · free ${mm(t.ff)}</span></div>
        <div><b>${mm(t.wait)}</b><span>stood still</span></div>
        <div><b>${t.nstops}</b><span>stops</span></div>
      </div>
    </div>`).join("");
  document.querySelectorAll(".trip").forEach((el) => {
    el.addEventListener("click", () => pick(+el.dataset.i));
    el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") pick(+el.dataset.i); });
  });
  let rz; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { map.invalidateSize(); if (current >= 0) pick(current); }, 200); });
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


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--net", type=Path)
    ap.add_argument("--random", type=int, default=3)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, help="default: sim/macleod/runs/trips_<run>.html")
    ap.add_argument("--docs", action="store_true", help="also write docs/trips.html")
    ap.add_argument("--note", default="", help="extra text for the page footer")
    a = ap.parse_args()
    run = a.run
    fcd = next((p for p in [run / "fcd.xml.gz", run / "fcd.xml"] if p.exists()), None)
    if fcd is None:
        sys.exit(f"no fcd.xml.gz in {run}: re-run it with experiment.py --fcd-sample 0.02")
    meta = json.loads((run / "run.json").read_text(encoding="utf-8")) if (run / "run.json").exists() else {}
    net_path = a.net or Path(meta.get("net", SIM / "macleod.net.xml"))
    begin, end = meta.get("begin", 54000), meta.get("end", 61200)
    print(f"reading {net_path}")
    net = sumolib.net.readNet(str(net_path), withInternal=True)
    print(f"reading {fcd}")
    cars = read_fcd(fcd)
    trips = [t for vid, pts in cars.items() if len(pts) > 30 and (t := analyse(vid, pts, net, begin, end))]
    print(f"{len(cars)} sampled cars, {len(trips)} complete trips inside {clock(begin)}-{clock(end)}")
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
    rng = random.Random(a.seed)
    pool = [t for t in trips if t["id"] not in used and t["length"] > 1500]
    for t in rng.sample(pool, min(a.random, len(pool))):
        chosen.append({**t, "kind": "Random trip", "matches": 1})
    out = []
    for t in chosen:
        via = [short(n[0]) for n in t["seq"] if n[0] and n[1] >= 250]
        via = [v for i, v in enumerate(via) if i == 0 or via[i - 1] != v][:5]
        out.append({k: t[k] for k in ("kind", "matches", "from", "to", "nstops", "path", "stops")} |
                   {"id": t["id"], "departClock": clock(t["depart"]), "tt": round(t["tt"]), "ff": round(t["ff"]),
                    "wait": round(t["wait"]), "via": " · ".join(via) or "side streets"})
        print(f"  {t['kind']:<40} {t['id']:<22} {clock(t['depart'])} {out[-1]['from']} -> {out[-1]['to']}: "
              f"{mmss(t['tt'])} (free {mmss(t['ff'])}), stood {mmss(t['wait'])}, {t['nstops']} stops")
    if not out:
        sys.exit("no trips to show")
    note = (f"Sampled cars from run <b>{run.name}</b> (network {Path(net_path).parent.name}/{Path(net_path).name}). "
            "Free-flow time = the same path driven at the speed limit. Stood still = time below 0.1 m/s; "
            f"a stop is standing still {MIN_STOP}+ s. {a.note}")
    html = (PAGE.replace("__RUN__", run.name).replace("__N__", str(len(out)))
            .replace("__WINDOW__", f"{clock(begin)}–{clock(end)} pm").replace("__NOTE__", note)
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
