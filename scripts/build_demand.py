"""Turn the City's counts into simulated cars for the Macleod PM peak.

1. Count targets: each counted road section is matched to the SUMO edges
   that carry it (one per direction). The daily two-way count (ADWT) becomes
   hourly one-way targets:
     - Macleod Trail: the measured northbound/southbound 15-minute weekday
       profile from the nearest permanent station (2019).
     - Other roads: a 50/50 split and the average weekday shape. This is an
       assumption, flagged in the output.
2. Candidate routes: many random trips across the network, routed by SUMO.
3. routeSampler picks routes from the candidates so the counted edges match
   the targets hour by hour.

Writes to sim/macleod/: counts.edgedata.xml (targets), count_sites.json
(which edge is which count), candidates.rou.xml, demand.rou.xml.

Run:  .venv/Scripts/python scripts/build_demand.py
"""
from __future__ import annotations

import json
import random
import math
import re
import subprocess
import sys
import warnings
from pathlib import Path

import sumo
import sumolib

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
NET = SIM / "macleod.net.xml"
TOOLS = Path(sumo.SUMO_HOME) / "tools"

BEGIN_H, END_H = 15, 19          # simulate 3-7 pm; 3-4 pm is warm-up
MATCH_M = 45                     # edge must pass this close to the count point
MIN_INSIDE_M = 150               # skip sections with less than this inside the network

# City section-name prefix -> start of the street name in OpenStreetMap
PREFIX = {"MACLEOD": "Macleod", "ELBOW": "Elbow", "HERITAGE": "Heritage", "SOUTHL": "Southland",
          "GLENMORE": "Glenmore", "BLACKF": "Blackfoot", "SIFTON": "Sifton", "FAIRMOUNT": "Fairmount"}


# Sections whose City name differs from the OSM street name at the count point.
# FAIRMOUNT1 runs from Fairmount Dr north across the Glenmore interchange to
# 61 Ave SE; OSM calls that stretch Centre Street S. It is the only count on the
# Centre St / Fairmount Dr crossing of Glenmore, so it bounds the (uncounted)
# ramp traffic there.
SECTION_STREET = {"FAIRMOUNT1": "Centre Street"}


def street_for(section: str) -> str | None:
    if section in SECTION_STREET:
        return SECTION_STREET[section]
    m = re.match(r"(\d+)AV", section)
    if m:
        return f"{m.group(1)} Avenue"
    alpha = re.match(r"[A-Z]+", section)
    return PREFIX.get(alpha.group(0)) if alpha else None


def bearing(a, b) -> float:
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360


def point_on_edge(net, e, xy) -> tuple[float, float]:
    """Distance from xy to the edge, and the edge's bearing there."""
    best = (1e9, 0.0)
    shape = e.getShape()
    for (x1, y1), (x2, y2) in zip(shape, shape[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((xy[0] - x1) * dx + (xy[1] - y1) * dy) / (dx * dx + dy * dy or 1)))
        d = math.dist(xy, (x1 + t * dx, y1 + t * dy))
        if d < best[0]:
            best = (d, bearing((x1, y1), (x2, y2)))
    return best


def hourly_shares(profiles: dict, lat: float, road: str) -> tuple[dict, str]:
    """{direction_key: [24 hourly shares of ADWT]} and a note on where they came from."""
    def hours(per15):
        return [sum(per15[h * 4:h * 4 + 4]) for h in range(24)]

    if road == "Macleod":
        # Nearest permanent station on Macleod (both are on the corridor).
        stations = {"Macleod Tr S North of 53 Av": 51.0005, "Macleod Tr S North of Heritage Dr": 50.9800}
        name = min(stations, key=lambda s: abs(stations[s] - lat))
        dirs = profiles[name]["directions"]
        both = sum(d["weekday_total"] for d in dirs.values())
        out = {}
        for k, d in dirs.items():
            tot = sum(d["per_15min"])
            out[k] = [v / tot * d["weekday_total"] / both for v in hours(d["per_15min"])]
        return out, f"measured N/S profile ({name}, {profiles[name]['year']})"
    # Average shape over all station-directions, split 50/50.
    avg = [0.0] * 24
    n = 0
    for st in profiles.values():
        for d in st["directions"].values():
            tot = sum(d["per_15min"])
            for h, v in enumerate(hours(d["per_15min"])):
                avg[h] += v / tot
            n += 1
    return {"A": [v / n / 2 for v in avg], "B": [v / n / 2 for v in avg]}, "assumed 50/50, average shape"


def match_edges(net, edges, road: str, xy, sec_bearing: float) -> dict:
    """{"A": edge along the section's drawing direction, "B": edge against it}."""
    cands = []
    for e in edges:
        if not e.getName().lower().startswith(road.lower()) or "link" in e.getType():
            continue
        d, b = point_on_edge(net, e, xy)
        if d < MATCH_M and e.getLength() > 20:
            diff = abs((b - sec_bearing + 180) % 360 - 180)
            cands.append((d, "A" if diff < 45 else "B" if diff > 135 else None, e, spans(e, xy)))
    # A count is on the main carriageway: when a freeway and its frontage
    # road share a name, keep only the highest road class.
    rank = lambda e: next((i for i, t in enumerate(("motorway", "trunk", "primary", "secondary", "tertiary"))
                           if e.getType().startswith("highway." + t)), 9)
    if cands:
        top = min(rank(c[2]) for c in cands)
        cands = [c for c in cands if rank(c[2]) == top]
    # Prefer a piece that runs past the point (not one that merely ends near
    # it, on the other side of a junction). Counters sit mid-block, and OSM
    # cuts a road into short pieces at every driveway, ramp nose and turn bay;
    # a short piece beside a split carries only part of the flow. So among the
    # pieces about as close as the nearest one, take the longest.
    per_dir = {}
    for side in ("A", "B"):
        cs = [c for c in cands if c[1] == side]
        if not cs:
            continue
        cs.sort(key=lambda c: (not c[3], c[0]))
        best = cs[0]
        near = [c for c in cs if c[3] == best[3] and c[0] <= best[0] + 15]
        per_dir[side] = max(near, key=lambda c: c[2].getLength())[2]
    return per_dir


def spans(e, xy, margin: float = 5.0) -> bool:
    """Does the point project onto the inside of the edge, not past its ends?"""
    shape = e.getShape()
    pos, best = 0.0, (1e9, 0.0)
    for (x1, y1), (x2, y2) in zip(shape, shape[1:]):
        dx, dy = x2 - x1, y2 - y1
        seg = math.hypot(dx, dy) or 1
        t = max(0, min(1, ((xy[0] - x1) * dx + (xy[1] - y1) * dy) / (seg * seg)))
        d = math.dist(xy, (x1 + t * dx, y1 + t * dy))
        if d < best[0]:
            best = (d, pos + t * seg)
        pos += seg
    return margin < best[1] < pos - margin


def count_sites(net) -> list[dict]:
    vols = json.loads((ROOT / "docs" / "data" / "volumes.geojson").read_text(encoding="utf-8"))["features"]
    profiles = json.loads((ROOT / "docs" / "data" / "profiles.json").read_text(encoding="utf-8"))
    (x0, y0, x1, y1) = net.getBoundary()
    edges = [e for e in net.getEdges() if e.getFunction() != "internal" and e.getName()]
    sites = []
    for f in vols:
        sec, adwt = f["properties"]["name"], f["properties"]["adwt"]
        road = street_for(sec)
        if not road or not adwt:
            continue
        pts = [net.convertLonLat2XY(x, y) for line in f["geometry"]["coordinates"] for x, y in line]
        inside = [p for p in pts if x0 + 150 < p[0] < x1 - 150 and y0 + 150 < p[1] < y1 - 150]
        if len(inside) < 2:
            continue
        cum = [0.0]
        for a, b in zip(inside, inside[1:]):
            cum.append(cum[-1] + math.dist(a, b))
        if cum[-1] < MIN_INSIDE_M:
            continue  # the counted stretch lies (almost) outside the network
        # Count point: halfway along the section by length. (The middle *vertex*
        # is not: City polylines bunch their vertices on curves and interchange
        # loops, which put the point at one end of the section, beside a junction
        # whose turns change the flow: 58 Av, Glenmore east of Blackfoot.) If the
        # middle falls on a junction, or where OSM and the City geometry part,
        # step outwards until both directions match.
        def at(frac):
            i = next(k for k in range(1, len(cum)) if cum[k] >= cum[-1] * frac)
            (ax, ay), (bx, by) = inside[i - 1], inside[i]
            t = (cum[-1] * frac - cum[i - 1]) / ((cum[i] - cum[i - 1]) or 1)
            return (ax + t * (bx - ax), ay + t * (by - ay)), bearing((ax, ay), (bx, by))

        best = None
        for frac in (0.5, 0.45, 0.55, 0.4, 0.6, 0.35, 0.65, 0.3, 0.7, 0.25, 0.75, 0.2, 0.8):
            xy, sec_bearing = at(frac)
            per_dir = match_edges(net, edges, road, xy, sec_bearing)
            if best is None or len(per_dir) > len(best[1]):
                best = (xy, per_dir)
            if len(per_dir) == 2:
                break
        xy, per_dir = best
        if not per_dir:
            continue
        lat = net.convertXY2LonLat(*xy)[1]
        shares, how = hourly_shares(profiles, lat, road.split()[0])
        for side, e in per_dir.items():
            # Macleod: map compass direction (N/S) to this edge's heading.
            if "N" in shares:
                heading = point_on_edge(net, e, xy)[1]
                key = "N" if (heading < 90 or heading > 270) else "S"
            else:
                key = side
            sites.append({"section": sec, "road": road, "edge": e.getID(), "dir": key, "adwt": adwt,
                          "year": f["properties"]["year"], "source": how,
                          "hourly": {h: round(adwt * shares[key][h]) for h in range(BEGIN_H, END_H)},
                          "_d": point_on_edge(net, e, xy)[0]})
    # One edge, one count: a long OSM edge can run past the end of a section
    # into the next (Glenmore EB across Elbow Dr). Keep the section whose
    # count point lies on the edge; drop the one that only reaches it.
    owner = {}
    for s in sites:
        if s["edge"] not in owner or s["_d"] < owner[s["edge"]]["_d"]:
            owner[s["edge"]] = s
    sites = [s for s in sites if owner[s["edge"]] is s]
    for s in sites:
        del s["_d"]
    return sites


def write_targets(sites: list[dict]) -> Path:
    """Hourly count targets for routeSampler."""
    out = SIM / "counts.edgedata.xml"
    lines = ["<data>"]
    for h in range(BEGIN_H, END_H):
        lines.append(f'  <interval id="h{h}" begin="{h * 3600}" end="{(h + 1) * 3600}">')
        seen = set()
        for s in sites:
            if s["edge"] in seen:
                continue  # one target per edge
            seen.add(s["edge"])
            lines.append(f'    <edge id="{s["edge"]}" entered="{s["hourly"][h]}"/>')
        lines.append("  </interval>")
    lines.append("</data>")
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# Where trips start and end. Most traffic enters and leaves on the big roads at
# the edge of the study area; a smaller share starts or ends inside (homes,
# Chinook Centre, offices). Weights per edge, by road type.
FRINGE_W = {"motorway": 60, "trunk": 40, "primary": 25, "secondary": 12, "tertiary": 2.5,
            "unclassified": 0.8, "residential": 0.4, "service": 0.1}
# Inside the area, trips start and end on local streets and driveways (service
# roads: malls, offices, parkades), not mid-block on an arterial. With weight on
# arterials, routeSampler learned to end trips just before a busy stretch to
# match the counts upstream without loading the road ahead (1,500 cars an hour
# "vanished" in one 120 m block of Macleod).
INTERIOR_W = {"motorway": 0.0, "trunk": 0.0, "primary": 0.0, "secondary": 0.0, "tertiary": 0.02,
              "unclassified": 0.04, "residential": 0.03, "service": 0.06}


def write_weights(net) -> tuple[str, set, set]:
    """Write trip-end weights; return the prefix and the fringe source and sink edges."""
    def kind(e):
        t = e.getType().replace("highway.", "").split("|")[0]
        return t.replace("_link", "") if "_link" in t else t

    xmin, ymin, xmax, ymax = net.getBoundary()

    MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary"}

    def at_edge(node, k: str) -> bool:
        """A real way in or out of the area, as opposed to a cul-de-sac in the
        middle of a neighbourhood. Major roads only dead-end where the crop cut
        them; small streets count only within 250 m of the network boundary."""
        if k in MAJOR:
            return True
        x, y = node.getCoord()
        return min(x - xmin, xmax - x, y - ymin, ymax - y) < 250

    src, dst = [], []
    fringe_src: set[str] = set()
    fringe_dst: set[str] = set()
    for e in net.getEdges():
        if e.getFunction() == "internal" or not e.allows("passenger"):
            continue
        k = kind(e)
        if "_link" in e.getType():
            continue  # ramps are not trip ends
        rev = {x.getID() for x in e.getFromNode().getIncoming() if x.getFromNode() == e.getToNode()}
        is_source = all(x.getID() in rev for x in e.getFromNode().getIncoming()) and at_edge(e.getFromNode(), k)
        rev2 = {x.getID() for x in e.getToNode().getOutgoing() if x.getToNode() == e.getFromNode()}
        is_sink = all(x.getID() in rev2 for x in e.getToNode().getOutgoing()) and at_edge(e.getToNode(), k)
        w_in = INTERIOR_W.get(k, 0.02)
        src.append((e.getID(), FRINGE_W.get(k, 0.5) if is_source else w_in))
        dst.append((e.getID(), FRINGE_W.get(k, 0.5) if is_sink else w_in))
        if is_source:
            fringe_src.add(e.getID())
        if is_sink:
            fringe_dst.add(e.getID())
    prefix = SIM / "weights"
    for suffix, rows in (("src", src), ("dst", dst)):
        body = "\n".join(f'    <edge id="{i}" value="{w}"/>' for i, w in rows)
        Path(f"{prefix}.{suffix}.xml").write_text(
            f'<edgedata>\n  <interval begin="0" end="86400">\n{body}\n  </interval>\n</edgedata>\n', encoding="utf-8")
    return str(prefix), fringe_src, fringe_dst


# Trips that start or end inside the area (not at its edge) come from homes,
# shops and offices. Without a limit, routeSampler piles them up wherever they
# help fill a count: short trips from the streets right beside a Glenmore ramp
# fill Glenmore's counts while loading only the (uncounted) ramp. In the round-16
# demand, Fairview alone sent 2,290 cars/h up its two Glenmore ramps (Fairmount
# Dr carries 694/h per direction) and the cells beside Glenmore sent out 2-3
# times as many cars as came home, the reverse of a PM peak.
# Ceiling per 500 m cell, cars per hour per km of local street (residential,
# unclassified, tertiary): ITE Trip Generation land use 210 (single-family
# detached), PM peak hour 0.99 trips per dwelling, 63% in / 37% out; about 130
# dwellings per km of street (15 m lots on both sides). That gives ~48 out and
# ~82 in per km; --trip-end-cap scales both (shops and offices generate more).
TRIP_END_RATE = {"out": 48.0, "in": 82.0}
CELL_M = 500.0
LOCAL = ("residential", "unclassified", "tertiary", "living_street")


def local_km_per_cell(net) -> dict[tuple[int, int], float]:
    km: dict[tuple[int, int], float] = {}
    for e in net.getEdges():
        t = e.getType().replace("highway.", "").split("|")[0]
        if e.getFunction() == "internal" or t not in LOCAL or e.getID().startswith("-"):
            continue  # count a two-way street once (OSM's reverse direction is "-id")
        c = cell_of(e.getFromNode())
        km[c] = km.get(c, 0.0) + e.getLength() / 1000
    return km


def cell_of(node) -> tuple[int, int]:
    x, y = node.getCoord()
    return int(x // CELL_M), int(y // CELL_M)


# Practical hourly capacity per lane by road type, for the guards. Lower than
# the 1,800/h saturation flow because these roads are interrupted by signals,
# yields and stop signs (a one-lane collector with a junction every block
# carries a few hundred cars an hour, not 1,800). Arterials must allow at least
# what the counts show they carry: Macleod moves about 1,000 per lane per hour.
LANE_CAP = {"motorway": 2000, "motorway_link": 1500, "trunk": 1800, "primary": 1300,
            "primary_link": 800, "secondary": 1000, "secondary_link": 700, "tertiary": 600,
            "tertiary_link": 500, "unclassified": 400, "residential": 350, "service": 200}


def lane_cap(e) -> float:
    return LANE_CAP.get(e.getType().replace("highway.", "").split("|")[0], 400)


def tt_args(run: str | None) -> list[str]:
    """Feedback: route the candidate trips on the hourly travel times measured
    in an earlier simulation run, so roads the simulation found jammed look
    slow and the sampler leans on routes that actually work."""
    if not run:
        return []
    f = SIM / "runs" / run / "seed1" / "edgedata.xml"
    if not f.exists():
        raise SystemExit(f"no travel times at {f}")
    print(f"  routing candidates on travel times measured in run '{run}'")
    return ["--duarouter-weight-files", str(f), "--duarouter-weight-attribute", "traveltime"]


def trip_ends(routes: Path, net, fringe_src: set, fringe_dst: set) -> dict:
    """{hour: (interior starts per cell, interior ends per cell)} from a sampled demand file."""
    import xml.etree.ElementTree as ET
    res: dict = {h: ({}, {}) for h in range(BEGIN_H, END_H)}
    for f in ET.parse(routes).getroot().iter("flow"):
        fb, fe = float(f.get("begin")), float(f.get("end"))
        ed = f.find("route").get("edges").split()
        for h in range(BEGIN_H, END_H):
            ov = max(0.0, min((h + 1) * 3600, fe) - max(h * 3600, fb))
            if not ov:
                continue
            n = float(f.get("number")) * ov / (fe - fb)
            o_, d_ = res[h]
            if ed[0] not in fringe_src:
                c = cell_of(net.getEdge(ed[0]).getFromNode())
                o_[c] = o_.get(c, 0.0) + n
            if ed[-1] not in fringe_dst:
                c = cell_of(net.getEdge(ed[-1]).getToNode())
                d_[c] = d_.get(c, 0.0) + n
    return res


def main(seed: int = 42, tt_from: str | None = None, reuse: bool = False,
         trip_end_cap: float = 0.0, out_name: str = "demand.rou.xml") -> None:
    net = sumolib.net.readNet(str(NET))
    sites = count_sites(net)
    (SIM / "count_sites.json").write_text(json.dumps(sites, indent=1), encoding="utf-8")
    secs = {s["section"] for s in sites}
    print(f"Count targets: {len(sites)} edge-directions from {len(secs)} counted sections")
    for s in sites:
        if s["road"] == "Macleod Trail" or s["road"] == "Macleod":
            pass
    print(f"  Macleod with measured direction split: {sum('measured' in s['source'] for s in sites)}; "
          f"others 50/50: {sum('assumed' in s['source'] for s in sites)}")
    targets = write_targets(sites)

    cand = SIM / "candidates.rou.xml"
    prefix, fringe_src, fringe_dst = write_weights(net)
    if reuse and cand.exists():
        print("Candidate routes: reusing candidates.rou.xml")
    else:
      print("Candidate routes (random trips, routed)...")
      subprocess.run([sys.executable, str(TOOLS / "randomTrips.py"), "-n", str(NET),
                      "-r", str(cand), "-o", str(SIM / "candidates.trips.xml"),
                      "-b", str(BEGIN_H * 3600), "-e", str(END_H * 3600), "-p", "0.15",
                      "--weights-prefix", prefix, "--min-distance", "1200", "--seed", str(seed),
                      "--validate", "--remove-loops", "--duarouter-weights.priority-factor", "3",
                      *tt_args(tt_from)],
                     check=True, stdout=subprocess.DEVNULL)

    # Sample, then thin out routes through anything the sampler overloaded, and
    # sample again. routeSampler treats every number it is given as a target to
    # fill, so ceilings can't be passed to it as counts (it would fill them).
    # Instead, candidate routes through an overloaded uncounted road or turn are
    # dropped at random until the load is back under a practical capacity. That
    # only ever pushes traffic away, onto other routes that serve the same counts.
    sys.path.insert(0, str(ROOT / "scripts"))
    from estimate_timings import movement_flows
    out = SIM / "demand.rou.xml"
    counted = {s_["edge"] for s_ in sites}
    cand_txt = cand.read_text(encoding="utf-8")
    head = cand_txt[:cand_txt.index("<vehicle")]
    blocks = re.findall(r"    <vehicle .*?</vehicle>\n", cand_txt, flags=re.S)
    cand_routes = [re.search(r'edges="([^"]+)"', b_).group(1).split() for b_ in blocks]
    rng = random.Random(seed)
    draw = [rng.random() for _ in blocks]      # fixed per candidate, so thinning is stable
    keep_e: dict[str, float] = {}               # edge -> share of its routes to keep
    keep_t: dict[tuple[str, str], float] = {}   # turn -> share to keep
    filtered = SIM / "candidates.kept.rou.xml"

    # Movements at signals and their practical capacity per lane. A side street
    # meeting a bigger road only gets a small slice of the green, so all of its
    # movements are capped low; on the main road, left turns get a short arrow
    # phase and right turns a little more. (A flat 550/lane let the sampler load
    # 71 Ave's turns onto Macleod until Webster gave Macleod only 32% of green.)
    RANK = {"motorway": 6, "trunk": 5, "primary": 4, "secondary": 3, "tertiary": 2}

    def rank(e) -> int:
        t = e.getType().replace("highway.", "").split("|")[0].replace("_link", "")
        return RANK.get(t, 1)

    turn_lanes: dict[tuple[str, str], set] = {}
    turn_cap: dict[tuple[str, str], float] = {}
    for tls in net.getTrafficLights():
        conns_ = tls.getConnections()
        # The main road is the biggest *non-ramp* road at the signal. (A ramp
        # ranked as its freeway made Macleod and Blackfoot the "side street"
        # at every Glenmore ramp terminal and capped their through traffic at
        # 350/lane; found by the independent review, Dec 23.)
        ranks = [rank(lin.getEdge()) for lin, _, _ in conns_ if "_link" not in lin.getEdge().getType()]
        top = max(ranks) if ranks else max(rank(lin.getEdge()) for lin, _, _ in conns_)
        for lin, lout, _ in conns_:
            ein, eout = lin.getEdge(), lout.getEdge()
            conns = ein.getConnections(eout)
            if not conns:
                continue
            d = conns[0].getDirection()
            # Only real side streets (tertiary and smaller). Secondary arterials
            # crossing Macleod (Heritage, Southland, 58 Ave) get a full phase.
            minor = rank(ein) < top and rank(ein) <= RANK["tertiary"] and "_link" not in ein.getType()
            if minor:
                cap = 350
            elif d in ("l", "L", "t"):
                cap = 450
            elif d in ("r", "R"):
                cap = 600
            else:
                continue  # main-road through traffic: limited by the road capacity checks
            mv = (ein.getID(), eout.getID())
            turn_lanes.setdefault(mv, set()).add(lin.getID())
            turn_cap[mv] = cap

    # Interior trip ends per cell (see TRIP_END_RATE).
    cell_km = local_km_per_cell(net)
    keep_o: dict[tuple[int, int], float] = {}   # cell -> share of interior-start routes to keep
    keep_d: dict[tuple[int, int], float] = {}
    r_cells = [(None if r[0] in fringe_src else cell_of(net.getEdge(r[0]).getFromNode()),
                None if r[-1] in fringe_dst else cell_of(net.getEdge(r[-1]).getToNode())) for r in cand_routes]

    def write_filtered() -> int:
        kept = []
        for b_, r, u, rc in zip(blocks, cand_routes, draw, r_cells):
            # A route survives with the chance of its tightest road or turn. (A
            # product over every thinned road wiped out long arterial routes:
            # 20 pieces at 0.8 each leaves about 1%.)
            p_ = min([keep_e.get(e_, 1.0) for e_ in r] + [keep_t.get(mv, 1.0) for mv in zip(r, r[1:])])
            co, cd = rc
            p_ = min(p_, keep_o.get(co, 1.0), keep_d.get(cd, 1.0))
            if u < p_:
                kept.append(b_)
        filtered.write_text(head + "".join(kept) + "</routes>\n", encoding="utf-8")
        return len(kept)

    n_kept = len(blocks)
    for rnd in range(1, 9):
        if rnd > 1:
            n_kept = write_filtered()
        print(f"routeSampler round {rnd}: picking routes to match the counts from {n_kept:,} candidates"
              + (f" ({len(keep_e)} roads and {len(keep_t)} turns thinned)" if rnd > 1 else "") + "...")
        subprocess.run([sys.executable, str(TOOLS / "routeSampler.py"), "-r", str(cand if rnd == 1 else filtered),
                        "--edgedata-files", str(targets), "-o", str(out),
                        "--attributes", 'departLane="best" departSpeed="max" type="car"',
                        "--prefix", "c", "--seed", str(seed),
                        "--write-flows", "number", "--mismatch-output", str(SIM / "sampler_mismatch.xml")],
                       check=True, stdout=subprocess.DEVNULL)
        new = 0
        worst_e: dict[str, float] = {}
        worst_t: dict[tuple[str, str], float] = {}
        for h in range(BEGIN_H, END_H):
            per_edge: dict[str, float] = {}
            moves = movement_flows(h)
            for (a_, _), n in moves.items():
                per_edge[a_] = per_edge.get(a_, 0.0) + n
            for mv, ls in turn_lanes.items():
                ratio = moves.get(mv, 0.0) / (turn_cap[mv] * len(ls))
                worst_t[mv] = max(worst_t.get(mv, 0.0), ratio)
            for e_id, n in per_edge.items():
                if e_id in counted:
                    continue
                e = net.getEdge(e_id)
                worst_e[e_id] = max(worst_e.get(e_id, 0.0), n / (e.getLaneNumber() * lane_cap(e)))
        for e_id, ratio in worst_e.items():
            if ratio > 1.0:
                keep_e[e_id] = keep_e.get(e_id, 1.0) * 0.9 / ratio
                new += 1
        for mv, ratio in worst_t.items():
            if ratio > 1.0:
                keep_t[mv] = keep_t.get(mv, 1.0) * 0.9 / ratio
                new += 1
        n_cells = 0
        if trip_end_cap > 0:
            worst_o: dict[tuple[int, int], float] = {}
            worst_d: dict[tuple[int, int], float] = {}
            for h, (o_, d_) in trip_ends(out, net, fringe_src, fringe_dst).items():
                for cells, worst, kind in ((o_, worst_o, "out"), (d_, worst_d, "in")):
                    for c, n in cells.items():
                        cap = trip_end_cap * TRIP_END_RATE[kind] * max(cell_km.get(c, 0.0), 0.5)
                        worst[c] = max(worst.get(c, 0.0), n / cap)
            for worst, keep in ((worst_o, keep_o), (worst_d, keep_d)):
                for c, ratio in worst.items():
                    if ratio > 1.0:
                        keep[c] = keep.get(c, 1.0) * 0.9 / ratio
                        new += 1
                        n_cells += 1
        print(f"  {sum(r > 1 for r in worst_e.values())} roads and {sum(r > 1 for r in worst_t.values())} turns over capacity"
              + (f"; {n_cells} cell trip-end ceilings exceeded" if trip_end_cap > 0 else ""))
        if not new:
            break
    (SIM / "capacity_guards.json").write_text(json.dumps(
        {"note": "share of candidate routes kept through each overloaded road/turn (a capacity limit, not data)",
         "edges": {k: round(v, 3) for k, v in keep_e.items()},
         "turns": {f"{a_} -> {b_}": round(v, 3) for (a_, b_), v in keep_t.items()},
         "cells_out": {f"{c[0]},{c[1]}": round(v, 3) for c, v in keep_o.items()},
         "cells_in": {f"{c[0]},{c[1]}": round(v, 3) for c, v in keep_d.items()}}, indent=1), encoding="utf-8")
    print(f"  final sample: {len(keep_e)} roads and {len(keep_t)} turns thinned for capacity")
    # A car type with Krauss defaults plus a little driver variety.
    txt = out.read_text(encoding="utf-8")
    vtype = ('    <vType id="car" accel="2.6" decel="4.5" sigma="0.2" length="5" minGap="2.5" '
             'speedFactor="normc(1,0.1,0.8,1.2)" lcStrategic="1" lcCooperative="1" lcSpeedGain="0.5" lcKeepRight="0" lcAssertive="1.5" jmIgnoreFoeProb="0" jmDriveAfterRedTime="-1"/>\n')
    txt = txt.replace("<routes", "<routes", 1)
    txt = re.sub(r"(<routes[^>]*>\n)", r"\1" + vtype, txt, count=1)
    out.write_text(txt, encoding="utf-8")
    if out_name != out.name:
        (SIM / out_name).write_text(txt, encoding="utf-8")
        out = SIM / out_name
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tt-from", help="run tag whose measured travel times route the candidates")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--reuse-candidates", action="store_true",
                    help="skip randomTrips/duarouter and sample from the existing candidates.rou.xml")
    ap.add_argument("--trip-end-cap", type=float, default=0.0,
                    help="scale of the per-cell ceiling on trips starting/ending inside the area (0 = off)")
    ap.add_argument("--out", default="demand.rou.xml", help="also copy the result to this file in sim/macleod")
    ap.add_argument("--no-street-aliases", action="store_true",
                    help="leave out sections matched only through SECTION_STREET (for A/B)")
    ap.add_argument("--sites-only", action="store_true",
                    help="only rewrite count_sites.json and counts.edgedata.xml (no routing)")
    a_ = ap.parse_args()
    if a_.no_street_aliases:
        SECTION_STREET.clear()
    if a_.sites_only:
        sites = count_sites(sumolib.net.readNet(str(NET)))
        (SIM / "count_sites.json").write_text(json.dumps(sites, indent=1), encoding="utf-8")
        print(f"{len(sites)} count sites; wrote {write_targets(sites).relative_to(ROOT)}")
    else:
        main(a_.seed, a_.tt_from, a_.reuse_candidates, a_.trip_end_cap, a_.out)
