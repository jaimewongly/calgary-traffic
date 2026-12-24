"""Where it jams: phone-sized snapshots of a run, 3-5 pm.

Each panel is one time slice. Main roads are coloured by how fast cars move
compared with the speed limit, except the last 150 m into a traffic light,
which is coloured by the delay per car there against that light's cycle.
Side streets are only drawn where they hold a standing queue, or in purple where traffic cuts through. The
counted roads are drawn as dots by the 4-5 pm GEH against the City's counts
(circle <5, square 5-10, cross >10). Colours get darker as it gets worse, and
lines get thicker, so colour is never the only cue. Each direction is drawn on
its own right-hand side, at half width, with a small arrow on the longer pieces
(review 26: on one line, the worse direction hid the other).

The GIF has no legend in it: jam_map_legend.json, written beside it, holds the
legend for the progress page (build_viewer.py).

Cars that want to enter but find the road ahead full wait outside the map;
each entrance with 20 or more waiting gets a white badge with the count
(entrances within 350 m share one). A hollow triangle marks a place where the
model moved 3 or more cars on after they stood 5 minutes, and a thin dashed
grey main road is one that got under half the cars planned for it (they were
held up earlier). Those come from tripinfo.xml, the route file, and sumo.log,
which experiment.py --diag writes for seed 1 (read by run_reader.py). Without
tripinfo.xml the map still draws, with a note in the footer.

Needs the run's 15-minute edge data (ed15.xml), which experiment.py writes
with --detail or --diag. The network, route file and signal plan are the run's frozen copies
(run.json "frozen"), or --net, --routes and --signals; each is checked against its recorded hash
(run_reader.checked_inputs) and the map stops if one differs, or if the run has a road piece the
network does not (review 26, finding 4).

Run:
  .venv/Scripts/python scripts/experiment.py "myrun" --hours 2 --detail
  .venv/Scripts/python scripts/jam_map.py sim/macleod/runs/exp/myrun
      -> <run>/jam_map.png (grid, one panel per 30 min) and <run>/jam_map.gif (15-min frames)
  options: --step 15 (8 panels instead of 4), --metric occupancy, --net FILE,
           --begin 54000 --end 61200, --geh-hour 16, --out-prefix PATH
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import textwrap
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.offsetbox import AnnotationBbox, DrawingArea, HPacker, TextArea  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
import sumolib  # noqa: E402
from sumolib.geomhelper import move2side  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_reader import FOOTER, NO_DIAG, ReaderError, Run, driving_long_at  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"

# Review 21 (finding 6): a scale that gets darker as it gets worse, checked with the
# dataviz palette validator (all pairs, light surface): worst colour-blind pair 8.8
# (purple against blue, deutan), worst of the four road colours 13.5 (yellow against
# orange, deutan); the old green/yellow/orange/red scored 4.5. Line width is the
# second cue: the worse the class, the thicker the line. drive_trips.py uses the same.
GOOD, FAIR, POOR, BAD = "#2c7fb8", "#e3b40f", "#e66101", "#6b0f1a"
CLASS_W = [1.0, 1.2, 1.5, 1.9]       # line-width factor by class
ARROW_MIN_M, ARROW_GAP_M = 120.0, 700.0   # direction arrows: on pieces this long, this far apart per direction
INK, MUTED, BG, STREET = "#1d2330", "#687182", "#ffffff", "#d9dde3"
MAJOR = ("highway.motorway", "highway.primary", "highway.secondary", "highway.tertiary", "link")
# Review 21 (finding 1) and review 13: on a piece that ends at a traffic light, slow
# average speed is mostly the red light, so it is classed by the delay per car against
# that light's cycle. Everywhere else, by speed against the limit. The legend says both.
DELAY_CUTS = [0.5, 1.0, 2.0]         # delay per car, in cycles of the light
APPROACH_M = 150.0                   # "into a light": the last 150 m before the stop line
BEHIND_MIN_CARS, BEHIND_SHARE = 1.5, 1 / 3   # review 30: what counts as a queue behind the last 150 m
CHECK_MIN_M = 20.0                   # review 30: the "standing at over half the limit" stop skips shorter pieces
METRICS = {  # (attribute, class edges low->high badness, labels)
    "speed": ("speed ÷ limit; last 150 m into a light: delay per car, in light cycles", [0.7, 0.5, 0.3],
              ["moving: ≥70% of limit · at a light, under ½ cycle", "slow: 50–70% · at a light, ½–1 cycle",
               "queue: 30–50% · at a light, 1–2 cycles", "standing queue: <30% · at a light, over 2 cycles"]),
    "occupancy": ("lane occupancy", [10, 20, 35], ["<10% occupied", "10–20%", "20–35%", ">35% (queue)"]),
}
# The same, split for the HTML legend on the progress page (written to jam_map_legend.json)
LEGEND_ROWS = [("moving", "70% of the limit or more", "under half a cycle (an ordinary red)"),
               ("slow", "50–70% of the limit", "half to one cycle"),
               ("queue", "30–50% of the limit", "1–2 cycles: misses a green"),
               ("standing queue", "under 30% of the limit", "over 2 cycles: misses 2+ greens")]
LABELS = [  # (match on edge name, label text)
    ("Macleod Trail", "Macleod Tr"), ("Blackfoot Trail", "Blackfoot Tr"), ("Glenmore Trail", "Glenmore Tr"),
    ("Heritage Drive", "Heritage Dr"), ("42 Avenue", "42 Ave"), ("58 Avenue", "58 Ave"),
    ("Elbow Drive", "Elbow Dr"),
]


# Side streets: hide below this many cars/h (a few stopped cars on an empty
# street read as "jammed" by speed alone); draw as cut-through traffic when
# busy and almost no trip starts or ends there (Jaime's question, Dec 23).
# "Present" is the mean number of cars on the street (review 8: a standing
# queue has few cars entering, so a cars/h filter hid the worst queues).
SIDE_MIN_PRESENT, CUT_MIN_PER_H, CUT_MAX_ENDS = 1.5, 150.0, 0.2
# A main road held back upstream ("few cars reached here") must also be under this lane occupancy (%).
OCC_CRAWL = 15.0
CUT = "#7b3fbf"
# Review 17 (4d): badges for cars waiting outside, lifts, starved roads.
BADGE_MIN, BADGE_MERGE_M = 20, 350.0   # review 35: the same 350 m as entrances_map.MERGE_M, so both say 953
LIFT_MIN = 3
STARVED_SHARE, STARVED_MIN_PER_H = 0.5, 120.0
KEY_BADGE = ("cars waiting to get in: the road ahead is full, so the model holds them at the edge. "
             "In real life they would be queued further back, off this map.")
KEY_LIFT = "3 or more cars stood here 5 minutes in that frame's time, and the model moved them on"   # review 35: frames are quarter-hours (GIF) or half-hours (PNG)
KEY_STARVED = "few cars reached here (held up earlier)"
SHORT = {"Trail": "Tr", "Drive": "Dr", "Avenue": "Ave", "Street": "St", "Road": "Rd", "Boulevard": "Blvd",
         "Crescent": "Cres"}


def street(name: str) -> str:
    """'Elbow Drive SW' -> 'Elbow Dr'."""
    p = name.split()
    if p and p[-1] in ("S", "SW", "SE", "N", "NW", "NE"):
        p = p[:-1]
    return " ".join(SHORT.get(w, w) for w in p)


def clock(t: float) -> str:
    h, m = divmod(int(t) // 60, 60)
    return f"{(h - 1) % 12 + 1}:{m:02d}"


def car_icon(scale: float = 1.0) -> DrawingArea:
    """a small side-on car, ink colour, for the waiting badge."""
    w, h = 15 * scale, 9 * scale
    da = DrawingArea(w, h, 0, 0)
    da.add_artist(FancyBboxPatch((0.5 * scale, 2.2 * scale), 14 * scale, 3.6 * scale,
                                 boxstyle=f"round,pad=0,rounding_size={1.4 * scale}", fc=INK, ec="none"))
    da.add_artist(FancyBboxPatch((3.6 * scale, 5.0 * scale), 7.2 * scale, 3.4 * scale,
                                 boxstyle=f"round,pad=0,rounding_size={1.4 * scale}", fc=INK, ec="none"))
    for cx in (3.8, 11.2):
        da.add_artist(Circle((cx * scale, 2.2 * scale), 1.8 * scale, fc=INK, ec="white", lw=0.8 * scale))
    return da


def badge_box(text: str, fs: float, scale: float = 1.0) -> HPacker:
    return HPacker(children=[car_icon(scale), TextArea(text, textprops=dict(fontsize=fs, color=INK, fontweight="bold"))],
                   align="center", pad=0, sep=3 * scale)


BADGE_PROPS = dict(boxstyle="round,pad=0.35,rounding_size=0.6", fc="white", ec=INK, lw=1.2)


def read_intervals(path: Path) -> list[tuple[float, float, dict]]:
    txt = path.read_text(encoding="utf-8")
    out = []
    for blk in re.finditer(r'<interval begin="([\d.]+)" end="([\d.]+)"[^>]*>(.*?)</interval>', txt, flags=re.S):
        d = {m.group(1): {k: float(v) for k, v in re.findall(r'(\w+)="([-\d.eE]+)"', m.group(2))}
             for m in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', blk.group(3))}
        out.append((float(blk.group(1)), float(blk.group(2)), d))
    return out


def merge(blocks: list[dict]) -> dict:
    """Combine 15-minute edge records: counts add up, speed/occupancy weighted by time on the edge."""
    acc: dict[str, dict] = defaultdict(lambda: defaultdict(float))
    for d in blocks:
        for eid, x in d.items():
            a = acc[eid]
            w = x.get("sampledSeconds", 0.0)
            a["w"] += w
            a["speed"] += x.get("speed", 0.0) * w
            a["occupancy"] += x.get("occupancy", 0.0)
            a["n"] += 1
            a["entered"] += x.get("entered", 0.0) + x.get("departed", 0.0)
            a["ends"] += x.get("departed", 0.0) + x.get("arrived", 0.0)
            a["timeLoss"] += x.get("timeLoss", 0.0)
    out = {}
    hours = 0.25 * len(blocks)
    for eid, a in acc.items():
        out[eid] = {"sampledSeconds": a["w"], "speed": a["speed"] / a["w"] if a["w"] else 0.0,
                    "delay": a["timeLoss"] / a["entered"] if a["entered"] else 0.0,
                    "occupancy": a["occupancy"] / len(blocks), "entered": a["entered"],
                    "per_hour": a["entered"] / hours if hours else 0.0,
                    "present": a["w"] / (hours * 3600) if hours else 0.0,
                    "ends_share": a["ends"] / a["entered"] if a["entered"] else 1.0}
    return out


SITES_FILE = SIM / "count_sites.json"


def geh_by_site(run: Path, hour: int, ed15: list) -> list[tuple[dict, float]]:
    sites = json.loads(Path(SITES_FILE).read_text(encoding="utf-8"))
    b, e = hour * 3600, (hour + 1) * 3600
    hourly = None
    if (run / "ed.xml").exists():
        for ib, ie, d in read_intervals(run / "ed.xml"):
            if ib == b and ie == e:
                hourly = d
    if hourly is None:  # fall back to the 15-minute data
        blocks = [d for ib, ie, d in ed15 if b <= ib < e]
        hourly = {k: {"entered": v["entered"], "departed": 0.0} for k, v in merge(blocks).items()} if len(blocks) == 4 else None
    if hourly is None:
        print(f"no edge data for {hour}:00-{hour + 1}:00: count-site dots skipped")
        return []
    res = []
    for s in sites:
        c = s["hourly"][str(hour)]
        x = hourly.get(s["edge"], {})
        m = x.get("entered", 0.0) + x.get("departed", 0.0)
        res.append((s, math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0))
    return res


def along(sh: list, frac: float):
    """(x, y, unit dx, unit dy) at a fraction of a line's length, or None for a line of no length."""
    L = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(sh, sh[1:]))
    acc = 0.0
    for p, q in zip(sh, sh[1:]):
        dl = math.hypot(q[0] - p[0], q[1] - p[1])
        if dl > 0 and acc + dl >= L * frac:
            f = (L * frac - acc) / dl
            return p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1]), (q[0] - p[0]) / dl, (q[1] - p[1]) / dl
        acc += dl
    return (sh[0][0], sh[0][1], 1.0, 0.0) if sh else None


def colour_for(val: float, metric: str) -> str:
    cuts = METRICS[metric][1]
    if metric == "speed":
        return GOOD if val >= cuts[0] else FAIR if val >= cuts[1] else POOR if val >= cuts[2] else BAD
    return GOOD if val < cuts[0] else FAIR if val < cuts[1] else POOR if val < cuts[2] else BAD


def badness(val: float, metric: str) -> int:
    return [GOOD, FAIR, POOR, BAD].index(colour_for(val, metric))


def site_style(g: float) -> tuple[str, str]:
    """count-site dot: colour and shape (shape is the second cue: circle pass, square near, cross miss)."""
    return (GOOD, "o") if g < 5 else (FAIR, "s") if g < 10 else (BAD, "X")


def delay_class(cycles: float) -> int:
    return sum(cycles >= c for c in DELAY_CUTS)


def read_cycles(add_files: list) -> dict[str, float]:
    """tls id -> cycle length (s), from the run's additional files (last program loaded wins)."""
    out: dict[str, float] = {}
    for f in add_files:
        p = Path(f)
        if not p.exists() or p.suffix != ".xml":
            continue
        for m in re.finditer(r'<tlLogic\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</tlLogic>', p.read_text(encoding="utf-8"), re.S):
            durs = [float(d) for d in re.findall(r'<phase\b[^>]*\bduration="([\d.]+)"', m.group(2))]
            if durs:
                out[m.group(1)] = sum(durs)
    return out


BASEMAP_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
BASEMAP_CREDIT = "Background map: Esri, HERE, Garmin, © OpenStreetMap contributors."
BASEMAP_ALPHA = 0.32


def basemap(net, z: int = 14, cache_dir: Path | None = None):
    """A faint grey street map behind the model's roads (Jaime: you couldn't see the
    surrounding roads). Esri World Street Map tiles for the network's box, stitched,
    turned grey so it never competes with the jam colours, cached under runs/.
    Returns (image array, extent in network x/y) or None when offline."""
    import io
    import math as _m
    import numpy as np
    from PIL import Image as _I
    cache = (cache_dir or SIM / "runs") / f"basemap_z{z}.png"
    (x0, y0), (x1, y1) = net.getBBoxXY()
    pad = 600
    lo0, la0 = net.convertXY2LonLat(x0 - pad, y0 - pad)
    lo1, la1 = net.convertXY2LonLat(x1 + pad, y1 + pad)
    n = 2 ** z
    tx = lambda lon: (lon + 180) / 360 * n
    ty = lambda lat: (1 - _m.log(_m.tan(_m.radians(lat)) + 1 / _m.cos(_m.radians(lat))) / _m.pi) / 2 * n
    X0, X1 = int(tx(lo0)), int(tx(lo1))
    Y0, Y1 = int(ty(la1)), int(ty(la0))
    if not cache.exists():
        try:
            import requests
            mosaic = _I.new("RGB", ((X1 - X0 + 1) * 256, (Y1 - Y0 + 1) * 256), "white")
            for X in range(X0, X1 + 1):
                for Y in range(Y0, Y1 + 1):
                    r = requests.get(BASEMAP_URL.format(z=z, x=X, y=Y), timeout=20,
                                     headers={"User-Agent": "calgary-traffic jam map"})
                    r.raise_for_status()
                    mosaic.paste(_I.open(io.BytesIO(r.content)).convert("RGB"), ((X - X0) * 256, (Y - Y0) * 256))
            mosaic.convert("L").save(cache)
        except Exception as ex:   # no network: draw without it
            print(f"  (no background map: {ex})")
            return None
    img = np.asarray(_I.open(cache).convert("L"))
    lon = lambda X: X / n * 360 - 180
    lat = lambda Y: _m.degrees(_m.atan(_m.sinh(_m.pi * (1 - 2 * Y / n))))
    ax0, ay1 = net.convertLonLat2XY(lon(X0), lat(Y0))
    ax1, ay0 = net.convertLonLat2XY(lon(X1 + 1), lat(Y1 + 1))
    return img, (ax0, ax1, ay0, ay1)


class Map:
    def __init__(self, net_path: Path, add_files: list | None = None, cache_dir: Path | None = None):
        print(f"reading {net_path}")
        self.net = sumolib.net.readNet(str(net_path), withPrograms=True)
        self.edges = {e.getID(): e for e in self.net.getEdges()}
        # incoming edge -> cycle (s) of the light it ends at: the net's own program, replaced by the run's
        # signal file where it has one
        cyc = {}
        for t in self.net.getTrafficLights():
            progs = t.getPrograms()
            if progs:
                cyc[t.getID()] = sum(ph.duration for ph in list(progs.values())[-1].getPhases())
        cyc.update(read_cycles(add_files or []))
        self.cycle: dict[str, float] = {}
        for t in self.net.getTrafficLights():
            for in_lane, _, _ in t.getConnections():
                eid = in_lane.getEdge().getID()
                if t.getID() in cyc and cyc[t.getID()] > 0:
                    self.cycle[eid] = max(self.cycle.get(eid, 0.0), cyc[t.getID()])
        print(f"  {len(self.cycle)} signal approaches, cycles from {len(cyc)} lights")
        self.bg = [e.getShape() for e in self.net.getEdges() if e.allows("passenger")]
        self.basemap = basemap(self.net, cache_dir=cache_dir)
        (x0, y0), (x1, y1) = self.net.getBBoxXY()
        self.box = (x0, x1, y0, y1)
        self.labels = []
        for key, text in LABELS:
            es = [e for e in self.net.getEdges() if key in e.getName() and self.major(e)]
            if not es:
                continue
            xs = sorted(p[0] for e in es for p in e.getShape()); ys = sorted(p[1] for e in es for p in e.getShape())
            cx, cy = xs[len(xs) // 2], ys[len(ys) // 2]
            span_x, span_y = xs[-1] - xs[0], ys[-1] - ys[0]
            # put the label at the middle of the road (or 1/3 along for long N-S roads, to avoid the others)
            if span_y > span_x:
                cy = ys[0] + 0.62 * span_y if "Macleod" in key else ys[0] + 0.38 * span_y
            best = min(es, key=lambda e: min((p[0] - cx) ** 2 + (p[1] - cy) ** 2 for p in e.getShape()))
            sh = best.getShape()
            (ax, ay), (bx, by) = sh[0], sh[-1]
            ang = math.degrees(math.atan2(by - ay, bx - ax))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            mx, my = sh[len(sh) // 2] if len(sh) > 2 else ((ax + bx) / 2, (ay + by) / 2)
            # nudge to the side of the road so the label doesn't cover the colour
            nx, ny = -math.sin(math.radians(ang)), math.cos(math.radians(ang))
            self.labels.append((text, mx + 110 * nx, my + 110 * ny, ang))

    def entrance_point(self, eid: str):
        """start of an entrance road and the outward direction (unit vector), or None."""
        e = self.edges.get(eid)
        if e is None:
            return None
        sh = e.getShape()
        (ax_, ay_) = sh[0]
        # heading over the first ~40 m, so a short first piece still gives a direction
        bx, by = sh[-1]
        acc = 0.0
        for (px, py), (qx, qy) in zip(sh, sh[1:]):
            acc += math.hypot(qx - px, qy - py)
            if acc >= 40:
                bx, by = qx, qy
                break
        L = math.hypot(bx - ax_, by - ay_)
        if L < 1e-6:
            return ax_, ay_, 0.0, 1.0
        return ax_, ay_, (ax_ - bx) / L, (ay_ - by) / L

    def badges(self, waiting: dict[str, int]) -> list[tuple]:
        """merge entrances within 350 m; keep groups with 20+ cars. -> [(x, y, ux, uy, n, label)]"""
        pts = []
        for eid, n in sorted(waiting.items(), key=lambda kv: -kv[1]):
            ep = self.entrance_point(eid)
            if ep is None:
                sys.exit(f"{n} cars waiting at {eid}, which is not in the network")
            e = self.edges[eid]
            pts.append([ep, n, street(e.getName()) if e.getName() else ""])
        groups: list[list] = []   # [anchor (x,y,ux,uy), total, [names], members]
        for ep, n, name in pts:   # biggest first, so the anchor is the busiest entrance
            g = next((g for g in groups if math.hypot(g[0][0] - ep[0], g[0][1] - ep[1]) <= BADGE_MERGE_M), None)
            if g is None:
                groups.append([ep, n, [name] if name else [], 1])
            else:
                g[1] += n; g[3] += 1
                if name and name not in g[2]:
                    g[2].append(name)
        out = []
        for ep, n, names, members in groups:
            if n < BADGE_MIN:
                continue
            label = f"{n:,} waiting" + (f" · {names[0]}" if members > 1 and names else "")
            out.append((*ep, n, label))
        return out

    def lift_points(self, lifts: list[tuple], b: float, e: float) -> list[tuple[float, float, int]]:
        by_edge: dict[str, int] = defaultdict(int)
        for t, lane, *_ in lifts:
            if b <= t < e:
                by_edge[lane.rsplit("_", 1)[0]] += 1
        out = []
        for eid, n in by_edge.items():
            ed = self.edges.get(eid)
            if ed is None or n < LIFT_MIN:
                continue
            x, y = ed.getShape()[-1]        # cars stand at the end of the road, at the junction
            out.append((x, y, n))
        return out

    @staticmethod
    def major(e) -> bool:
        t = e.getType()
        return any(k in t for k in MAJOR)

    def approach_chain(self, eid: str) -> list[str]:
        """the last APPROACH_M before a light: the stop-line piece, then the pieces behind it while the road
        is a single chain (one main road in, no other light), until 150 m from the stop line."""
        chain, cur, dist = [eid], self.edges[eid], self.edges[eid].getLength()
        while dist < APPROACH_M:
            preds = [q for q in cur.getIncoming() if q.getFunction() != "internal" and self.major(q)]
            if len(preds) != 1 or preds[0].getID() in self.cycle or preds[0].getID() in chain:
                break
            cur = preds[0]
            chain.append(cur.getID())
            dist += cur.getLength()
        return chain

    def classify(self, data: dict, metric: str, starved: set) -> dict[str, int]:
        """edge -> class 0..3 for every piece with traffic.

        Review 21 (finding 1), following review 13: the last 150 m into a traffic light is classed by the delay
        per car on it (summed over its pieces) against the light's cycle; a red light slows every approach,
        so speed there says little. Everywhere else, speed against the limit. No piece is skipped: a short
        stop-line piece shares the class of the approach it ends."""
        k = {}
        for eid, x in data.items():
            e = self.edges.get(eid)
            if e is None or x["sampledSeconds"] < 30 or eid in starved:
                continue
            k[eid] = badness(x["speed"] / e.getSpeed() if metric == "speed" else x["occupancy"], metric)
        if metric != "speed":
            return k
        if not hasattr(self, "_chains"):
            self._chains = {eid: self.approach_chain(eid) for eid in self.cycle if eid in self.edges}
        at_light: dict[str, int] = {}
        for eid, chain in self._chains.items():
            if eid not in k:
                continue
            d = sum(data[c].get("delay", 0.0) for c in chain if c in data)
            c3 = delay_class(d / self.cycle[eid])
            # Review 26 (finding 3): the delay is measured inside the last 150 m only, so a queue that creeps up
            # one green at a time never reads as more than a cycle or two there. A stop-line group is never drawn
            # better than the queued main-road piece directly behind it (classed by speed, not itself a stop line).
            # Review 30: only a real queue counts: the piece behind holds at least BEHIND_MIN_CARS on average and
            # carries at least BEHIND_SHARE of the approach's cars (a 0.2 m link one car used painted 178 m of
            # Macleod dark red while it ran at 53% of the limit).
            appr = data[eid].get("entered", 0.0)
            behind = [k[q.getID()] for q in self.edges[chain[-1]].getIncoming()
                      if q.getFunction() != "internal" and self.major(q) and q.getID() in k
                      and q.getID() not in self.cycle and q.getID() not in chain
                      and data[q.getID()].get("present", 0.0) >= BEHIND_MIN_CARS
                      and data[q.getID()].get("entered", 0.0) >= BEHIND_SHARE * appr]
            # ... and the queue must run across the back of the window: the farthest piece of the 150 m is itself
            # queued by speed (42 Ave SE at Blackfoot: moving at 67% at the back, a short Blackfoot piece behind).
            if behind and max(behind) >= 2 and k.get(chain[-1], 0) >= 2:
                c3 = max(c3, max(behind))
            for c in chain:
                if c in k:
                    at_light[c] = max(at_light.get(c, 0), c3)
        k.update(at_light)
        # Review 30: a build stop. "Standing queue" at over half the limit means a rule fired on the wrong thing.
        # Pieces under CHECK_MIN_M are left out: a 0.3 m joint inside a crawling queue can read 53% from a few
        # cars, and is under one pixel on the map.
        bad = [(eid, data[eid]["speed"] / self.edges[eid].getSpeed()) for eid, c in k.items()
               if c == 3 and self.major(self.edges[eid]) and self.edges[eid].getLength() >= CHECK_MIN_M
               and data[eid]["speed"] > 0.5 * self.edges[eid].getSpeed()]
        if bad:
            raise SystemExit("drawn 'standing queue' at over half the limit: " +
                             ", ".join(f"{e} ({100 * r:.0f}%)" for e, r in bad[:8]))
        return k

    def jam_km(self, data: dict, metric: str, starved: set | None = None) -> list[float]:
        """main-road km in each class (both directions counted)."""
        out = [0.0, 0.0, 0.0, 0.0]
        for eid, c in self.classify(data, metric, starved or set()).items():
            e = self.edges[eid]
            if self.major(e):
                out[c] += e.getLength() / 1000
        return out

    def draw(self, ax, data: dict, metric: str, sites: list, title: str, lw_scale: float = 1.0,
             badges: list | None = None, lifts: list | None = None, starved: set | None = None,
             sides: bool = True, view: tuple | None = None) -> None:
        """sides: each direction drawn on its own right-hand side, at half width, with direction arrows (review 26,
        finding 2). view: (x0, x1, y0, y1) to draw a part of the map instead of all of it."""
        cut = []
        starved = starved or set()
        thin = []
        cls = self.classify(data, metric, starved)
        ax.set_facecolor(BG)
        x0, x1, y0, y1 = view or self.box
        # room above and below the map for the waiting badges
        pad_lo, pad_hi = (220, 330) if badges and view is None else (0, 0)
        ax.set_xlim(x0 - 50, x1 + 50); ax.set_ylim(y0 - 50 - pad_lo, y1 + 50 + pad_hi)
        ax.set_aspect("equal")
        ax.apply_aspect()
        pos, (fw, fh) = ax.get_position(), ax.figure.get_size_inches()
        upp = max((x1 - x0 + 100) / (pos.width * fw * 72), (y1 - y0 + 100 + pad_lo + pad_hi) / (pos.height * fh * 72))
        half = 0.5 if sides else 1.0

        def side(shape, w_pt):
            """the line moved to the right of travel by half its own width and a small gap, in map units"""
            return move2side(shape, (w_pt / 2 + 0.35 * lw_scale) * upp) if sides else shape
        if self.basemap is not None:
            img, ext = self.basemap
            ax.imshow(img, extent=ext, cmap="gray", vmin=0, vmax=255, alpha=BASEMAP_ALPHA, zorder=0.5,
                      interpolation="bilinear", origin="upper")
        ax.add_collection(LineCollection(self.bg, colors=STREET, linewidths=0.5 * lw_scale, zorder=1))
        segs = [[], [], [], []]
        widths = [[], [], [], []]
        thin_w = 1.5 * lw_scale * (0.7 if sides else 1.0)
        cut_w = 2.2 * lw_scale * (0.65 if sides else 1.0)
        for eid in starved:
            if eid in self.edges:
                thin.append(side(self.edges[eid].getShape(), thin_w))
        arrows = []
        for eid, k in cls.items():
            e, x = self.edges[eid], data[eid]
            # Review 13 found ordinary red lights read as jams on every approach. That is now handled by
            # classing approaches by delay against the cycle (classify), so the legend's bands hold as drawn.
            if not self.major(e):
                if x.get("present", 1e9) < SIDE_MIN_PRESENT:
                    continue  # near-empty street: a car or two at a stop sign is not a jam
                queued = k == 3 and x["occupancy"] >= 25 and e.getLength() >= 60
                if not queued and "residential" in e.getType() and x.get("per_hour", 0) >= CUT_MIN_PER_H \
                        and x.get("ends_share", 1) < CUT_MAX_ENDS:
                    cut.append(side(e.getShape(), cut_w))   # cut-through: busy street, almost nobody starts or ends here
                    continue
                if not queued:
                    continue  # side streets only when there is a real queue (not just a stop sign)
            base = (0.9 + 0.55 * min(e.getLaneNumber(), 4)) if self.major(e) else 1.0
            w = base * CLASS_W[k] * lw_scale * half
            segs[k].append(side(e.getShape(), w))
            widths[k].append(w)
            if sides and self.major(e) and e.getLength() >= ARROW_MIN_M:
                arrows.append((e.getLength(), segs[k][-1], w))
        for k, col in enumerate([GOOD, FAIR, POOR, BAD]):  # worst drawn on top
            if segs[k]:
                ax.add_collection(LineCollection(segs[k], colors=col, linewidths=widths[k], zorder=2 + k,
                                                 capstyle="round"))
        if cut:
            ax.add_collection(LineCollection(cut, colors=CUT, linewidths=cut_w, zorder=7, capstyle="round"))
        if thin:
            ax.add_collection(LineCollection(thin, colors=MUTED, linewidths=thin_w, zorder=6,
                                             linestyles=(0, (3, 2))))
        # one small arrowhead per direction on the long pieces, so the reader can tell which way a queue runs
        placed_arrows: list[tuple[float, float, float, float]] = []
        for _, sh, w in sorted(arrows, key=lambda t: -t[0]):
            pt = along(sh, 0.5)
            if pt is None:
                continue
            mx, my, ux, uy = pt
            if any(math.hypot(mx - ax_, my - ay_) < ARROW_GAP_M and ux * bx + uy * by > 0.5
                   for ax_, ay_, bx, by in placed_arrows):
                continue
            placed_arrows.append((mx, my, ux, uy))
            ang = math.degrees(math.atan2(uy, ux))
            ax.scatter([mx], [my], s=(7.0 * lw_scale) ** 2, marker=(3, 0, ang - 90), c=INK, edgecolors="white",
                       linewidths=0.5, zorder=8)
        markers = []
        for x, y, n in lifts or []:
            markers.append((x, y))
            ax.scatter([x], [y], s=46 * lw_scale, marker="^", facecolors="white", edgecolors=INK,
                       linewidths=1.3, zorder=13)
        halo = [pe.withStroke(linewidth=3, foreground="white")]
        for text, x, y, ang in self.labels:
            ax.text(x, y, text, rotation=ang, ha="center", va="center", fontsize=8.5 * lw_scale ** 0.5,
                    color=INK, fontweight="bold", zorder=10, path_effects=halo, rotation_mode="anchor")
        for s, g in sites:
            e = self.edges.get(s["edge"])
            if e is None:
                sys.exit(f"count site edge {s['edge']} is not in the network")
            if sides:
                # review 30: on the piece's own drawn line, half way along (13 of 73 dots, put 45 m off the chord,
                # sat nearer another road than their own)
                kk = cls.get(e.getID(), 0)
                w = (0.9 + 0.55 * min(e.getLaneNumber(), 4)) * CLASS_W[kk] * lw_scale * half
                mx, my = along(side(e.getShape(), w), 0.5)[:2]
            else:
                sh = e.getShape()
                (ax0, ay0), (bx, by) = sh[0], sh[-1]
                L = math.hypot(bx - ax0, by - ay0) or 1
                # right-hand side of travel, so both directions show
                px, py = (by - ay0) / L * 45, -(bx - ax0) / L * 45
                mx, my = (ax0 + bx) / 2 + px, (ay0 + by) / 2 + py
            markers.append((mx, my))
            col, mk = site_style(g)
            ax.scatter([mx], [my], s=(60 if mk == "o" else 70) * lw_scale, c=col, marker=mk, edgecolors=INK,
                       linewidths=1.4, zorder=12)
        fs = (7.0 if lw_scale < 1.1 else 8.0) * lw_scale ** 0.5
        W = x1 - x0
        placed = []
        for x, y, ux, uy, n, label in badges or []:
            # just outside the start of the entrance road, an arrow pointing in; the box grows away from
            # the nearest side of the panel so it stays inside it.
            bx = min(max(x + ux * 260, x0), x1)
            by = min(max(y + uy * 260, y0 - 120), y1 + 200)
            hx = 0.0 if bx < x0 + 0.35 * W else 1.0 if bx > x0 + 0.65 * W else 0.5
            hy = 0.0 if uy > 0.5 else 1.0 if uy < -0.5 else 0.5
            ab = AnnotationBbox(badge_box(label, fs, 0.8 * lw_scale ** 0.5), (x, y), xybox=(bx, by),
                                boxcoords="data", xycoords="data", frameon=True, bboxprops=BADGE_PROPS,
                                box_alignment=(hx, hy),
                                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.1, shrinkA=0, shrinkB=1,
                                                mutation_scale=8),
                                zorder=20 + min(n, 99999) / 1e5, annotation_clip=False)
            ax.add_artist(ab)
            placed.append((ab, bx, by, hx, hy))
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(title, fontsize=(12.5 if lw_scale < 1.1 else 13) * lw_scale ** 0.5, color=INK, fontweight="bold", loc="left", pad=4)
        if placed:
            self.untangle(ax, placed, markers)

    @staticmethod
    def untangle(ax, placed: list, markers: list | None = None) -> None:
        """move a badge (smaller counts first) that overlaps another badge, a marker (triangle or count dot;
        review 30) or leaves the panel."""
        from matplotlib.transforms import Bbox
        fig = ax.figure
        r = fig.canvas.get_renderer()
        frame = ax.get_window_extent(r)
        dy = (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.03
        pad = 6 * fig.dpi / 72
        done = [Bbox.from_extents(px - pad, py - pad, px + pad, py + pad)
                for px, py in (ax.transData.transform(p) for p in markers or [])]
        for ab, bx, by, hx, hy in placed:   # biggest first
            W = ax.get_xlim()[1] - ax.get_xlim()[0]
            tries = [(bx, by, hx, hy)] + [(bx, by, h, hy) for h in (0.0, 1.0, 0.5) if h != hx] + \
                    [(bx + k * 0.1 * W, by, 0.0, hy) for k in (1, 2, 3)] + \
                    [(bx - k * 0.1 * W, by, 1.0, hy) for k in (1, 2, 3)] + \
                    [(bx, by + k * dy * (1 if hy <= 0.5 else -1), h, hy) for k in (1, 2, 3) for h in (hx, 0.0, 1.0)]
            # then beside the entrance, and below it (never above the panel: that is the title band)
            ax_, ay_ = ab.xy
            tries += [(ax_ + k * 0.06 * W, ay_ - j * dy, 0.0, 0.5) for j in (0, 1, 2, 3) for k in (1, 2)] + \
                     [(ax_ - k * 0.06 * W, ay_ - j * dy, 1.0, 0.5) for j in (0, 1, 2, 3) for k in (1, 2)]
            fallback = ok = None
            for x, y, h, v in tries:
                ab.xybox = (x, y)
                ab.box_alignment = (h, v)
                ab.update_positions(r)
                bb = ab.patch.get_window_extent(r)
                inside = bb.x0 >= frame.x0 - 2 and bb.x1 <= frame.x1 + 2 and bb.y1 <= frame.y1 and bb.y0 >= frame.y0
                # the arrow (anchor to box centre) must not cross another badge either
                px, py = ax.transData.transform(ab.xy)
                cx, cy = (bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2
                line = [(px + (cx - px) * k / 12, py + (cy - py) * k / 12) for k in range(13)]
                hits = any(o.x0 <= qx <= o.x1 and o.y0 <= qy <= o.y1 for o in done for qx, qy in line)
                if inside and fallback is None:
                    fallback = (x, y, h, v)
                if inside and not hits and not any(bb.overlaps(o) for o in done):
                    ok = (x, y, h, v)
                    break
            x, y, h, v = ok or fallback or tries[0]
            ab.xybox = (x, y); ab.box_alignment = (h, v); ab.update_positions(r)
            done.append(ab.patch.get_window_extent(r))



def legend(fig, metric: str, sites: list, hour: int, y: float, fs: float = 11, stacked: bool = False,
           starved: bool = False) -> None:
    """stacked: road key above the count-site key (narrow GIF frames)."""
    name, _, labels = METRICS[metric]
    # half width, as drawn (each direction on its own side; review 30: this legend still showed full width)
    h1 = [Line2D([], [], color=c, lw=1.8 * w, solid_capstyle="round") for c, w in zip([GOOD, FAIR, POOR, BAD], CLASS_W)]
    h1.append(Line2D([], [], color=CUT, lw=1.8, solid_capstyle="round"))
    labels = list(labels) + ["cut-through side street (side streets shown only when queued or cut through)"]
    h1.append(Line2D([], [], color=INK, marker=(3, 0, -90), ls="", ms=7, mec="white", mew=0.5))
    labels.append("each direction is drawn on its own side, on the right as you drive; the arrow shows which way")
    if starved:
        h1.append(Line2D([], [], color=MUTED, lw=1.4, ls=(0, (3, 2))))
        labels.append(KEY_STARVED)
    y1 = y + ((fs * 2.9 + 6) / 72 / fig.get_figheight() if stacked and sites else 0)
    fig.legend(h1, labels, loc="lower left", bbox_to_anchor=(0.02, y1), ncol=1, frameon=False, fontsize=fs,
               title=f"Roads: {name}", title_fontsize=fs, alignment="left", handlelength=1.6)
    if sites:
        n = [sum(1 for _, g in sites if lo <= g < hi) for lo, hi in [(0, 5), (5, 10), (10, 1e9)]]
        h2 = [Line2D([], [], marker=mk, ls="", ms=10, mfc=c, mec=INK, mew=1.4) for c, mk in map(site_style, (0, 7, 20))]
        fig.legend(h2, [f"GEH <5 ({n[0]})", f"5–10 ({n[1]})", f">10 ({n[2]})"],
                   loc="lower left" if stacked else "lower right",
                   bbox_to_anchor=(0.02 if stacked else 0.98, y), ncol=3 if stacked else 1, frameon=False, fontsize=fs,
                   title=f"Count sites, {clock(hour * 3600)}–{clock((hour + 1) * 3600)} pm (4–5 pm panels only)",
                   title_fontsize=fs, alignment="left", handletextpad=0.2)


def wrap(text: str, fig, fs: float, indent_in: float = 0.0) -> str:
    """wrap to the figure's width (about 0.55 x font size per character)."""
    chars = int((fig.get_figwidth() - 0.35 - indent_in) * 72 / (0.53 * fs))
    return "\n".join(textwrap.wrap(text, max(chars, 30)))


def keys(fig, fs: float, badge: bool, lift: bool, footer: str) -> float:
    """badge and lift keys and the footer, bottom up from the figure's bottom edge; returns inches used."""
    H = fig.get_figheight()
    lh = fs * 1.32 / 72            # line height, inches
    y = 0.12                       # inches from the bottom
    txt = wrap(footer, fig, fs * 0.88)
    fig.text(0.02, y / H, txt, fontsize=fs * 0.88, color=MUTED, va="bottom", ha="left", linespacing=1.3)
    y += (txt.count("\n") + 1) * lh * 0.88 + 0.16
    icon_w = 1.25 if badge else 0.4    # inches reserved left of the key text
    rows = []
    if lift:
        rows.append(("lift", KEY_LIFT))
    if badge:
        rows.append(("badge", KEY_BADGE))
    for kind, text in rows:
        t = wrap(text, fig, fs, icon_w)
        nl = t.count("\n") + 1
        fig.text(0.02 + icon_w / fig.get_figwidth(), y / H, t, fontsize=fs, color=INK, va="bottom", ha="left",
                 linespacing=1.3)
        cy = (y + nl * lh / 2) / H
        if kind == "badge":
            ab = AnnotationBbox(badge_box("120 waiting", fs * 0.8, 0.85), (0.02 + 0.55 / fig.get_figwidth(), cy),
                                xycoords="figure fraction", frameon=True, bboxprops=BADGE_PROPS)
            fig.add_artist(ab)
        else:
            fig.add_artist(Line2D([0.02 + 0.2 / fig.get_figwidth()], [cy], marker="^", ms=8, mfc="white", mec=INK,
                                  mew=1.3, transform=fig.transFigure))
        y += nl * lh + 0.12
    return y


def to_palette(img, flat: list[int]):
    """RGB image -> P image on the given palette, each colour to its exact nearest entry, no dithering.
    (Pillow's quantize(palette=...) is approximate: it moved pure white and the darkest red to neighbours.)"""
    import numpy as np
    from PIL import Image
    pal = np.array(flat, dtype=np.int32).reshape(-1, 3)
    a = np.asarray(img.convert("RGB"), dtype=np.int32)
    key = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    uniq, inv = np.unique(key.ravel(), return_inverse=True)
    cols = np.stack([(uniq >> 16) & 255, (uniq >> 8) & 255, uniq & 255], axis=1)
    best = np.empty(len(uniq), dtype=np.uint8)
    for k in range(0, len(uniq), 4096):
        d = ((cols[k:k + 4096, None, :] - pal[None, :, :]) ** 2).sum(axis=2)
        best[k:k + 4096] = d.argmin(axis=1)
    out = Image.fromarray(best[inv].reshape(key.shape), "P")
    out.putpalette(flat)
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path, help="run folder, e.g. sim/macleod/runs/exp/base")
    ap.add_argument("--net", type=Path, help="network file (default: run.json's frozen copy)")
    ap.add_argument("--routes", type=Path, help="route file (default: run.json's frozen copy)")
    ap.add_argument("--signals", type=Path, help="signal plan the run loaded (default: run.json's frozen copy)")
    ap.add_argument("--metric", choices=list(METRICS), default="speed")
    ap.add_argument("--step", type=int, choices=[15, 30, 60], default=30, help="minutes per PNG panel")
    ap.add_argument("--gif-step", type=int, choices=[15, 30, 60], default=15, help="minutes per GIF frame")
    ap.add_argument("--begin", type=float, default=54000)
    ap.add_argument("--end", type=float, default=61200)
    ap.add_argument("--geh-hour", type=int, default=16)
    ap.add_argument("--sites", default=None, help="count-site file for the GEH dots (default sim/macleod/count_sites.json)")
    ap.add_argument("--out-prefix", type=Path, help="default: <run>/jam_map")
    ap.add_argument("--no-gif", action="store_true", help="PNG only")
    a = ap.parse_args()
    if a.sites:
        global SITES_FILE
        SITES_FILE = Path(a.sites)
    run = a.run
    ed15p = run / "ed15.xml"
    if not ed15p.exists():
        sys.exit(f"{ed15p} not found: this run has no 15-minute edge data. "
                 f"Re-run it with experiment.py --detail (e.g. --hours 2 --detail for 3-5 pm).")
    try:
        rr = Run(run, net=a.net, routes=a.routes, signals=a.signals, need=("net", "routes", "tls"))
    except ReaderError as ex:
        sys.exit(str(ex))
    net = rr.net_path
    end_t = min(a.end, rr.end)
    if rr.has_trips:
        tot = rr.totals()
        print(f"{tot['wanted']:,} wanted to travel, {tot['got_in']:,} got onto the map, {tot['never_in']:,} never did "
              f"(stats.xml: waiting {rr.stats.get('waiting')}, loaded - inserted "
              f"{rr.stats.get('loaded', 0) - rr.stats.get('inserted', 0)}); "
              f"{tot['waited_long']:,} waited over 5 min to get in; {tot['driving_long']:,} driving over 20 min at the end")
        headline = (f"At {clock(end_t)}, {tot['never_in']:,} of {tot['wanted']:,} cars "
                    f"({100 * tot['never_in'] / max(tot['wanted'], 1):.0f}%) were still waiting to get onto the map, "
                    f"and {driving_long_at(rr, end_t):,} had been driving for over 20 minutes.")
        footer = FOOTER
    else:
        print(f"no tripinfo.xml in {run}: {rr.stats_line()}")
        s = rr.stats
        headline = (f"At {clock(end_t)}, {s['waiting']:,} of {s['inserted'] + s['waiting']:,} cars were still waiting "
                    f"to get onto the map." if "waiting" in s else "")
        footer = NO_DIAG + " " + FOOTER
    footer += " " + BASEMAP_CREDIT
    every_lift = rr.moved_on()
    lifts = [x for x in every_lift if x[3] == "stuck"]   # review 30: crashes are not "stood 5 minutes"
    if every_lift:
        print(f"{len(every_lift)} cars lifted off (sumo.log; stats.xml says {rr.stats.get('teleports')}): "
              f"{len(lifts)} stood too long, {len(every_lift) - len(lifts)} crashes (not drawn)")
    ed15 = read_intervals(ed15p)
    have = sorted({ib for ib, _, _ in ed15})
    m = Map(net, [rr.signals_path], run.parent.parent if run.parent.name == "exp" else run.parent)
    # review 26 (finding 4): a piece in the run but not in the network used to be skipped without a word
    gone = sorted({eid for _, _, d in ed15 for eid in d if eid not in m.edges}
                  | {lane.rsplit("_", 1)[0] for _, lane, *_ in every_lift if not lane.startswith(":")
                     and lane.rsplit("_", 1)[0] not in m.edges})
    if gone:
        sys.exit(f"{len(gone)} road pieces of the run are not in {net.name} (e.g. {', '.join(gone[:5])}): "
                 "this is not the network the run used")
    sites = geh_by_site(run, a.geh_hour, ed15)
    prefix = a.out_prefix or run / "jam_map"
    # review 21: the file name is every network there has ever been; the hash names this one
    title_run = f"{run.name} · network {rr.net_sha}"
    plan = rr.plan_entries(m.net, a.begin, a.end, 900) if rr.has_trips else {}
    geh_b, geh_e = a.geh_hour * 3600, (a.geh_hour + 1) * 3600

    def starved_in(b: float, e: float, d: dict) -> set:
        if not plan:
            return set()
        want: dict[str, int] = defaultdict(int)
        for k, pe_ in plan.items():
            if b <= k < e:
                for eid, n in pe_.items():
                    want[eid] += n
        hours = (e - b) / 3600
        out = set()
        for eid, n in want.items():
            ed = m.edges.get(eid)
            if ed is None:
                sys.exit(f"route file edge {eid} is not in {net.name}")
            if not m.major(ed) or n / hours < STARVED_MIN_PER_H or ed.getLength() < 40:
                continue
            x = d.get(eid)
            got = x["entered"] if x else 0.0
            if got < STARVED_SHARE * n and (x is None or x["occupancy"] < OCC_CRAWL):
                out.add(eid)
        return out

    def slices(step: int):
        out = []
        t = a.begin
        while t < a.end:
            blocks = [d for ib, _, d in ed15 if t <= ib < t + step * 60]
            if blocks:
                out.append((t, t + step * 60, merge(blocks)))
            else:
                print(f"no 15-minute data for {clock(t)}: skipped (run covers {clock(have[0])}-{clock(ed15[-1][1])})")
            t += step * 60
        return out

    def extras(b: float, e: float, d: dict):
        w = rr.waiting_at(e) if rr.has_trips else {}
        st = starved_in(b, e, d)
        return (m.badges(w), m.lift_points(lifts, b, e), st, sum(w.values()),
                sites if b >= geh_b and e <= geh_e else [])

    def panel_title(b: float, e: float, nwait: int) -> str:
        return f"{clock(b)}–{clock(e)} pm" + (f" · {nwait:,} waiting outside" if rr.has_trips else "")

    # ---- PNG grid ----
    sl = slices(a.step)
    if not sl:
        sys.exit("no data in the chosen time window")
    ncol = 2 if len(sl) <= 4 else 4
    nrow = math.ceil(len(sl) / ncol)
    x0, x1, y0, y1 = m.box
    aspect = (y1 - y0) / (x1 - x0)
    pw = 4.2 if ncol == 2 else 3.6
    fig, axs = plt.subplots(nrow, ncol, figsize=(pw * ncol, pw * aspect * nrow + 4.3), squeeze=False)
    fig.patch.set_facecolor(BG)
    ex = [extras(b, e, d) for b, e, d in sl]
    kms = [(b, e, m.jam_km(d, a.metric, x[2])) for (b, e, d), x in zip(sl, ex)]
    if a.metric == "speed" and len(kms) > 1:
        # review 30: not against the first panel, when the roads are still filling from empty
        ref = kms[1]
        headline += (f" Standing queue on main roads: {kms[-1][2][3]:.1f} km at {clock(kms[-1][0])}–{clock(kms[-1][1])}, "
                     f"{ref[2][3]:.1f} km at {clock(ref[0])}–{clock(ref[1])}.")
    any_badge = any(x[0] for x in ex); any_lift = any(x[1] for x in ex); any_starved = any(x[2] for x in ex)
    for ax in list(axs.flat)[len(sl):]:
        ax.set_visible(False)
    H = fig.get_figheight()
    fig.text(0.02, 1 - 0.12 / H, f"Where it jams, {clock(a.begin)}–{clock(a.end)} pm", ha="left", va="top",
             fontsize=19, fontweight="bold", color=INK)
    hl = wrap(headline, fig, 12) if headline else ""
    nl = hl.count("\n") + 1 if hl else 0
    if hl:
        fig.text(0.02, 1 - 0.55 / H, hl, fontsize=12, color=INK, va="top", linespacing=1.3)
    fig.text(0.02, 1 - (0.62 + nl * 0.22) / H, title_run, fontsize=10, color=MUTED, va="top")
    top = 1 - (1.05 + nl * 0.22) / H
    used = keys(fig, 11, any_badge, any_lift, footer)
    legend(fig, a.metric, sites, a.geh_hour, (used + 0.05) / H, fs=11, stacked=True, starved=any_starved)
    fig.subplots_adjust(left=0.01, right=0.99, top=top, bottom=(used + (3.1 if sites else 2.3)) / H, wspace=0.03, hspace=0.1)
    for ax, (b, e, d), (bd, lf, st, nw, ss) in zip(axs.flat, sl, ex):
        print(f"  {clock(b)}-{clock(e)}: {nw} waiting, {len(bd)} badges, {len(lf)} lift places, {len(st)} starved roads")
        if st:
            print("    few cars reached: " + ", ".join(sorted({m.edges[x].getName() or x for x in st})))
        m.draw(ax, d, a.metric, ss, panel_title(b, e, nw), badges=bd, lifts=lf, starved=st)
    png = prefix.with_suffix(".png")
    fig.savefig(png, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"wrote {png}")
    if a.no_gif:
        return

    # ---- GIF, one bigger frame per slice ----
    # Review 21 (finding 2): the legend is not in the frames any more. At phone width its text was about
    # 6 px high; the progress page shows it as text under the picture, from jam_map_legend.json.
    from PIL import Image
    frames = []
    frame_km, site_frames = [], 0
    for b, e, d in slices(a.gif_step):
        bd, lf, st, nw, ss = extras(b, e, d)
        frame_km.append([clock(b), clock(e), [round(v, 2) for v in m.jam_km(d, a.metric, st)]])
        site_frames += bool(ss)
        fig = plt.figure(figsize=(5.4, 5.4 * aspect + 1.25))
        fig.patch.set_facecolor(BG)
        H = fig.get_figheight()
        fig.text(0.02, 1 - 0.12 / H, f"Where it jams · {run.name}", fontsize=10, color=MUTED, va="top")
        if rr.has_trips:
            line = (f"At {clock(e)}: {nw:,} cars waiting to get onto the map, "
                    f"{driving_long_at(rr, e):,} driving for over 20 minutes.")
            fig.text(0.02, 1 - 0.36 / H, wrap(line, fig, 9.5), fontsize=9.5, color=INK, va="top", linespacing=1.3)
        ax = fig.add_axes([0.01, 0.1 / H, 0.98, 1 - 1.15 / H])
        m.draw(ax, d, a.metric, ss, panel_title(b, e, nw), lw_scale=1.25, badges=bd, lifts=lf, starved=st)
        fig.canvas.draw()
        frames.append(Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB"))
        plt.close(fig)
    gif = prefix.with_suffix(".gif")
    # Review 21: each frame got its own 256 colours, and purple (cut-through) seldom made the cut, so it turned
    # the grey of "few cars reached here". One palette for every frame, with the key colours in it exactly.
    keyc = [GOOD, FAIR, POOR, BAD, CUT, INK, MUTED, BG, STREET, "#000000"]
    rgb = [tuple(int(h[k:k + 2], 16) for k in (1, 3, 5)) for h in keyc]
    strip = Image.new("RGB", (frames[0].width, len(frames) * frames[0].height))
    for k, f in enumerate(frames):
        strip.paste(f, (0, k * f.height))
    rest = strip.quantize(colors=256 - len(rgb), method=Image.Quantize.MEDIANCUT).getpalette()[:3 * (256 - len(rgb))]
    flat = [c for t in rgb for c in t] + rest
    pal = [to_palette(f, flat) for f in frames]
    for k, q in enumerate(pal):   # the key colours must survive in every frame that drew them
        have = {c for _, c in q.convert("RGB").getcolors(256)}
        orig = {c for _, c in frames[k].getcolors(1 << 24)}
        lost = [keyc[i] for i, c in enumerate(rgb) if c in orig and c not in have]
        if lost:
            sys.exit(f"GIF frame {k}: key colours {lost} lost in the palette")
    pal[0].save(gif, save_all=True, append_images=pal[1:], duration=[1400] * (len(pal) - 1) + [2800], loop=0,
                optimize=True)
    # the legend for the page, as data (build_viewer.py renders it as HTML)
    n_sites = [sum(1 for _, g in sites if lo <= g < hi) for lo, hi in [(0, 5), (5, 10), (10, 1e9)]] if sites else []
    leg = {"run": run.name, "net_sha": rr.net_sha, "metric": a.metric,
           "colours": [GOOD, FAIR, POOR, BAD], "widths": CLASS_W, "cut": CUT, "muted": MUTED,
           "rows": [list(r) for r in LEGEND_ROWS], "delay_cuts": DELAY_CUTS, "approach_m": APPROACH_M,
           "sites": n_sites, "site_hour": [clock(geh_b), clock(geh_e)],
           "jam_km": [[clock(b), clock(e), [round(v, 2) for v in km]] for b, e, km in kms],
           "frame_km": frame_km, "site_frames": site_frames,
           "key_badge": KEY_BADGE, "key_lift": KEY_LIFT, "key_starved": KEY_STARVED, "footer": footer,
           "headline": headline, "frames": len(frames), "frame_ms": 1400}
    (prefix.parent / (prefix.name + "_legend.json")).write_text(json.dumps(leg, indent=1, ensure_ascii=False),
                                                                encoding="utf-8")
    print(f"wrote {gif} ({len(frames)} frames)")


if __name__ == "__main__":
    main()
