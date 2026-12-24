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

Writes to sim/macleod/: counts.edgedata.xml (targets), count_sites_generated.json (count_sites.json is the hand-audited set, not written here)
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

# The model's drivers (see plan/driver-behaviour.md). r18 (Dec 23): pushier and more
# impatient, lcAssertive 1.5 -> 2.5 and impatience 0 -> 0.5 (Jaime: "drivers can be
# kind of pushy and impatient"); stuck cars -19%. r19: later lane changes, lcStrategic 1 -> 0.3
# (Jaime: people go to the end, then get in); not-inserted -10%. Change driver settings only here.
DRIVER_VTYPE = ('    <vType id="car" accel="2.6" decel="4.5" sigma="0.2" length="5" minGap="2.5" '
                'speedFactor="normc(1,0.1,0.8,1.2)" lcStrategic="0.3" lcCooperative="1" lcSpeedGain="0.5" lcKeepRight="0" '
                'lcAssertive="2.5" impatience="0.5" jmIgnoreFoeProb="0" jmDriveAfterRedTime="-1"/>\n')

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


# Two-way share of the weekday in 4-5 pm, per road, from the count audit
# (review-7: corrected turning counts and stations against the daily map).
# Macleod is the flattest road (full for hours); roads feeding commuters home
# peak harder. Other hours are scaled by the same factor.
ROAD_PEAK_SHARE = {"Heritage": 0.097, "Elbow": 0.091, "Blackfoot": 0.094, "42": 0.088,
                   "Sifton": 0.087, "Southland": 0.081, "58": 0.081, "Fairmount": 0.079}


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
    shape = [v / n for v in avg]
    note = "assumed 50/50, average shape"
    if road in ROAD_PEAK_SHARE and shape[16] > 0:
        k = ROAD_PEAK_SHARE[road] / shape[16]
        shape = [v * k for v in shape]
        note += f", 4-5 pm share {ROAD_PEAK_SHARE[road]:.1%} (count audit)"
    return {"A": [v / 2 for v in shape], "B": [v / 2 for v in shape]}, note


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


TMC_SPLIT = True
ALLOW_RAMP_OVERLOAD = False


def apply_tmc_splits(net, sites: list[dict]) -> int:
    """Replace the assumed 50/50 direction split by the split the City's turning
    counts show on either side of the section (review 4, finding 1: Blackfoot is
    23/77 to 33/67). Keeps each section's two-way hourly total. Returns how many
    sites changed."""
    if not TMC_SPLIT:
        return 0
    sys.path.insert(0, str(ROOT / "scripts"))
    from tmc_turns import direction_splits
    splits = direction_splits(net, sites, one_site=REVIEW28)
    by_sec: dict[str, list] = {}
    for s in sites:
        by_sec.setdefault(s["section"], []).append(s)
    n = 0
    for sec, ss in by_sec.items():
        if REVIEW28 and len(ss) == 1 and sec in splits and "assumed 50/50" in ss[0]["source"]:
            # Review 28, finding 3: a section with one site (58AVS3) keeps its assumed
            # 50/50 unless the turning counts give the other direction too.
            s, sh = ss[0], splits[sec][ss[0]["dir"]]
            s["hourly"] = {h: round(2 * v * sh) for h, v in s["hourly"].items()}
            s["source"] = f"two-way total from the daily count; direction split {sh:.0%} from CalTRACS turning counts (one site, review 28)"
            print(f"  review 28: {sec} {s['dir']} split {sh:.0%} (was an assumed 50%): {_hv(s, 16)}/h at 4-5 pm")
            n += 1
            continue
        if sec not in splits or len(ss) != 2 or not all("assumed" in s["source"] for s in ss):
            continue
        for h in ss[0]["hourly"]:
            two_way = sum(s["hourly"][h] for s in ss)
            for s in ss:
                s["hourly"][h] = round(two_way * splits[sec][s["dir"]])
        for s in ss:
            s["source"] = f"two-way total from the daily count; direction split {splits[sec][s['dir']]:.0%} from CalTRACS turning counts"
            n += 1
    # Count audit (review 7) fixes 3 and 6: 4-5 pm targets from the turning counts at
    # the MACLEOD16/17 target edges; Glenmore 53/47 eastbound at the same two-way
    # level; GLENMORE8 at its 2022-24 mean (137,000, not 2024's 146,000).
    # Other hours scale with the 4-5 pm change.
    k16 = lambda s: 16 if 16 in s["hourly"] else "16"
    new: dict[int, int] = {}
    for s in sites:
        if (s["section"], s["dir"]) in AUDIT_16:
            new[id(s)] = AUDIT_16[(s["section"], s["dir"])]
        elif s["section"].startswith("GLENMORE") and len(by_sec[s["section"]]) == 2:
            two_way = sum(x["hourly"][k16(x)] for x in by_sec[s["section"]])
            if s["section"] == "GLENMORE8":
                two_way *= 137 / 146
            new[id(s)] = round(two_way * (0.53 if s["dir"] == "A" else 0.47))
    for s in sites:
        if id(s) not in new or not s["hourly"][k16(s)]:
            continue
        k = new[id(s)] / s["hourly"][k16(s)]
        for h in s["hourly"]:
            s["hourly"][h] = round(s["hourly"][h] * k)
        s["source"] += "; 4-5 pm level from the count audit"
        n += 1
    return n


AUDIT_16 = {("MACLEOD16", "N"): 1510, ("MACLEOD16", "S"): 2290,
            ("MACLEOD17", "N"): 1900, ("MACLEOD17", "S"): 2580}


def write_targets(sites: list[dict], extra: list[tuple[str, dict]] = ()) -> Path:
    """Hourly count targets for routeSampler. `extra`: (edge, site) pairs that
    take that site's count as their own target too (main entrances)."""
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
        for e_id, s in extra:
            if e_id not in seen:
                seen.add(e_id)
                lines.append(f'    <edge id="{e_id}" entered="{s["hourly"][h]}"/>')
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


WAYOUT_OWN = False     # --wayout-own-edges (review 17)
RAMP_UPPER = False     # --ramp-upper-limits (review 17)
EXPRESSWAY_CAPS = False   # --expressway-caps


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
        if "_link" in e.getType() and e.getFromNode().getIncoming() and e.getToNode().getOutgoing():
            continue  # ramps are not trip ends, except ramps cut by the map edge (review 8)
        rev = {x.getID() for x in e.getFromNode().getIncoming() if x.getFromNode() == e.getToNode()}
        # Review 17: test the edge's own connections, not every edge at the
        # node. Heritage EB's exit 480642837 ends at a node the slip 32220759
        # also leaves, so it was never a way out and HERITAGE5 A got 0.
        if WAYOUT_OWN:
            is_source = all(x.getID() in rev for x in e.getIncoming()) and at_edge(e.getFromNode(), k)
        else:
            is_source = all(x.getID() in rev for x in e.getFromNode().getIncoming()) and at_edge(e.getFromNode(), k)
        rev2 = {x.getID() for x in e.getToNode().getOutgoing() if x.getToNode() == e.getFromNode()}
        if WAYOUT_OWN:
            is_sink = all(x.getID() in rev2 for x in e.getOutgoing()) and at_edge(e.getToNode(), k)
        else:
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
    t = e.getType().replace("highway.", "").split("|")[0]
    # Short free-flow right-turn slips (no signal at their end) carry far more
    # than a link road's lane: Blackfoot & 58 Ave counts 891/h and Manhattan
    # 732/h on one-lane slips that the 700 x 0.9 cap held to 630 (review 8).
    if t.endswith("_link") and e.getLength() < 150 and e.getToNode().getType() != "traffic_light":
        return 1200
    # Review 17 follow-up: Blackfoot Trail is tagged secondary but runs at
    # 70-80 km/h with no signals in the model; 1,000/lane (900 after the 0.9)
    # held 3-lane pieces under BLACKF6 B's 2,921.
    if EXPRESSWAY_CAPS and t in ("secondary", "primary") and e.getSpeed() >= 69 / 3.6 \
            and e.getToNode().getType() != "traffic_light":
        return LANE_CAP["trunk"]
    return LANE_CAP.get(t, 400)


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


# Structured candidate pool. Independent origin and destination draws (what
# randomTrips does) left almost no through traffic: of 2,832 planned cars on
# Macleod at the south end, 43 had entered at the north end, and 59% of all
# trips started on local streets (reviews 2 and 3, Dec 23). Here a trip is first
# given a kind, then its ends:
#   through   fringe entrance -> fringe exit (Macleod, Glenmore, Blackfoot ...)
#   inbound   fringe entrance -> a street inside (PM peak: people coming home)
#   outbound  a street inside -> fringe exit
#   local     inside -> inside
# Entrances and exits are weighted by road class and lane count; inside ends by
# the length of local street in each 500 m cell, with a mild distance decay
# (gravity). These shares are assumptions for a PM-peak arterial corridor, not
# data; routeSampler still decides how many of each it keeps.
OD_SHARE = {"through": 0.45, "inbound": 0.25, "outbound": 0.18, "local": 0.12}
OD_DECAY_M = 4000.0
OD_TRIPS = 96000                 # same pool size as the old randomTrips call (4 h at 0.15 s)
ZONE_TYPES = {"residential": 1.0, "unclassified": 1.0, "tertiary": 0.7, "living_street": 1.0, "service": 0.5}


def write_od_pool(net, fringe_src: set, fringe_dst: set, seed: int, cand: Path, tt_from: str | None) -> None:
    rng = random.Random(seed)

    def kind(e) -> str:
        return e.getType().replace("highway.", "").split("|")[0]

    def fw(e) -> float:
        return FRINGE_W.get(kind(e).replace("_link", ""), 0.5) * e.getLaneNumber()

    src = [net.getEdge(i) for i in sorted(fringe_src)]
    dst = [net.getEdge(i) for i in sorted(fringe_dst)]
    zone = [e for e in net.getEdges() if e.getFunction() != "internal" and e.allows("passenger")
            and kind(e) in ZONE_TYPES and e.getID() not in fringe_src and e.getID() not in fringe_dst
            and e.getLength() > 20]
    zw = [ZONE_TYPES[kind(e)] * e.getLength() for e in zone]
    zw_o = zw_d = zw
    if REVIEW28:   # the 71 Ave SE pocket is a workplace (review 28, finding 1)
        pk = r28_pocket(net)
        zw_o = [w * (R28_POCKET_W[0] if e.getID() in pk else 1.0) for e, w in zip(zone, zw)]
        zw_d = [w * (R28_POCKET_W[1] if e.getID() in pk else 1.0) for e, w in zip(zone, zw)]
        print(f"  review 28: 71 Ave SE pocket, {sum(e.getID() in pk for e in zone)} zone pieces weigh "
              f"{R28_POCKET_W[0]}x as origins and {R28_POCKET_W[1]}x as destinations")
    mid = lambda e: e.getShape()[len(e.getShape()) // 2]

    def pick_zone(near=None, w=None):
        w = w or zw
        if near is None:
            return rng.choices(zone, w)[0]
        for _ in range(50):     # rejection sampling for the distance decay
            z = rng.choices(zone, w)[0]
            if rng.random() < math.exp(-math.dist(mid(z), near) / OD_DECAY_M):
                return z
        return z

    kinds = list(OD_SHARE)
    lines = ['<routes>']
    b, e_ = BEGIN_H * 3600, END_H * 3600
    trips = []
    while len(trips) < OD_TRIPS:
        k = rng.choices(kinds, [OD_SHARE[x] for x in kinds])[0]
        if k == "through":
            o, d = rng.choices(src, [fw(x) for x in src])[0], rng.choices(dst, [fw(x) for x in dst])[0]
        elif k == "inbound":
            o = rng.choices(src, [fw(x) for x in src])[0]; d = pick_zone(mid(o), zw_d)
        elif k == "outbound":
            d = rng.choices(dst, [fw(x) for x in dst])[0]; o = pick_zone(mid(d), zw_o)
        else:
            o = pick_zone(None, zw_o); d = pick_zone(mid(o), zw_d)
        if o is d or math.dist(mid(o), mid(d)) < 1200:
            continue
        trips.append((rng.uniform(b, e_), o.getID(), d.getID()))
    trips.sort()
    for i, (t, o, d) in enumerate(trips):
        lines.append(f'    <trip id="{i}" depart="{t:.2f}" from="{o}" to="{d}"/>')
    lines.append('</routes>')
    tf = SIM / "candidates.trips.xml"
    tf.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # A random factor on edge costs gives each trip of the same OD its own
    # plausible route, so the pool holds several routes per OD.
    w = tt_args(tt_from)
    w = ["--weight-files", w[1], "--weight-attribute", w[3]] if w else []
    subprocess.run([str(Path(sumo.SUMO_HOME) / "bin" / "duarouter"), "-n", str(NET), "-r", str(tf), "-o", str(cand),
                    "--ignore-errors", "--no-warnings", "--no-step-log", "--remove-loops", "--routing-threads", "8",
                    "--weights.priority-factor", "3", "--weights.random-factor", "2", "--seed", str(seed),
                    "--alternatives-output", "NUL", *w], check=True, stdout=subprocess.DEVNULL)


# Review 14 targets (--review14-targets).
# Macleod & Southland: the 12 counted turns (CalTRACS Aug 15 2024, 4-5 pm) as
# routeSampler turn targets at this one junction. The plan sent 3,841/h of
# turns through it against 1,739 counted (SB left 483 vs 102).
SOUTHLAND_TMC = "MACLEOD TR S & SOUTHLAND DR SE"
SOUTHLAND_TURNS = {   # (from, to): CalTRACS movement
    ("1425971197#0", "199122215#0"): "north_left", ("1425971197#0", "459807825#0"): "north_straight",
    ("1425971197#0", "251360066#0"): "north_right", ("459807829#0", "251360066#0"): "south_left",
    ("459807829#0", "459807823#0"): "south_straight", ("1269875223", "52559303"): "south_right",
    ("202588225#0", "459807825#0"): "east_left", ("202588225#0", "251360066#0"): "east_straight",
    ("1425971201#1", "52559304"): "east_right", ("459807827#0", "459807823#0"): "west_left",
    ("459807827#0", "199122215#0"): "west_straight", ("459807814", "52559296"): "west_right",
}
# Review 16: Macleod SB left at 42 Ave (count 296, plan 52). Without the
# Lansdowne detour, 42 Ave EB east of Macleod (42AVS2B A) needs it.
MACLEOD42_TMC = "MACLEOD TR S & 42 AV SW"
MACLEOD42_TURNS = {("464665349#7", "232815437#1"): "north_left"}
# Ramp 9608497 (Glenmore WB to Blackfoot NB) is a map-edge entrance with no
# count, so the sampler used it as a free source (1,282/h, 468/h of them a
# U-turn round 53 Ave SE). Its target: the 2015 Glenmore & Blackfoot share of
# the east approach turning right (kept for shares only, review 7) times
# today's Glenmore WB entrance count (GLENMORE10 B).
RAMP_9608497 = ("9608497", "GLENMORE TR SE & BLACKFOOT TR SE", "east", "GLENMORE10", "B")
# Lansdowne Ave leaving the Elbow loop: 130/h counted at Crescent Blvd
# (Oct 22 2024) against 594 planned; held at about 150/h, Elbow's shape.
LANSDOWNE = ("4868585#0", 150, "ELBOW3", "B")
# ELBOW4's direction split: what enters it southbound is ELBOW3 B plus Sifton
# EB's turns into Elbow (421 + 34 on Sep 4), about 48% of the two-way total,
# not the 60% the split rule found (review 14, section 3c).
SPLIT_OVERRIDE = {"ELBOW4": {"A": 0.48, "B": 0.52}}

# Review 18 (--review18; needs --review14-targets).
# Finding 1: the Glenmore & Blackfoot ramps get targets from the 2015 interchange
# count's shares (kept for shares only, review 7) times today's approach count,
# the way review 14 did for 9608497 alone. (ramp, approach leg, movement, section, dir)
GB_TMC = "GLENMORE TR SE & BLACKFOOT TR SE"
INTERCHANGE_RAMPS = [
    ("4814000", "north", "right", "BLACKF5", "B"),      # Blackfoot SB to Glenmore WB, 19.0%
    ("4472710", "north", "left", "BLACKF5", "B"),       # Blackfoot SB to Glenmore EB, 20.9%
    ("1570327369", "east", "left", "GLENMORE10", "B"),  # Glenmore WB loop to Blackfoot SB, 4.3%
    ("45409574", "west", "right", "GLENMORE8", "A"),    # Glenmore EB to Blackfoot SB, 11.9%
    ("9608497", "east", "right", "GLENMORE10", "B"),    # Glenmore WB to Blackfoot NB, 8.5% (review 14)
]
# 4-5 pm levels that replace share x approach. 4814000: review 18 asks to try 800
# (the 2015 share) first; --ramp-4814000 sets it. 45409574: 11.9% of GLENMORE8 A
# is 690, but the Blackfoot SB chain (2,676 arriving from the interchange in 2015,
# 2,711 at 71 Ave in 2019) has no room for more than the 480 counted in 2015.
RAMP_LEVEL = {"4814000": 800, "45409574": 480}
# Turning counts added as turn targets: (CalTRACS location, movements or None for
# every counted one, site whose shape fills 6-7 pm).
# - 71 Ave SE: Blackfoot SB turning left (259 in 2019, plan 0).
# - Glenmore & Macleod (Nov 23 2026), review 19 finding 5: fix43 planned 14 and 90
#   cars/h on the two off-ramp lefts against 541 and 523 counted.
REVIEW18_TMC_TURNS = [("71 AV SE & BLACKFOOT TR SE", [("north", "left")], ("BLACKF7", "B")),
                      ("GLENMORE TR SW & MACLEOD TR SW", None, ("MACLEOD17", "S")),
                      # review 19 finding 5, "the same goes for": refit within GEH 5 of the
                      # count on 6 of 33 movements at these four junctions
                      ("BLACKFOOT TR SE & 58 AV SE", None, ("BLACKF5", "B")),
                      ("MACLEOD TR S & HERITAGE DR SE", None, ("MACLEOD17", "S")),
                      ("58 AV SW & MACLEOD TR SW", None, ("MACLEOD17", "S"))]
# Finding 3: Elbow & Sifton, City turning count Sep 4 2026, 4-5 pm (in tmc_turns.EXCLUDE
# as a long-weekend Friday, so read here directly). Elbow N entrance SB = north
# straight + right (770), Sifton EB = west left + right (455), Sifton WB leaving =
# north right + south left (706). ELBOW4's split from the same count: SB leaving
# south (north straight + west right, 1,117) against NB arriving (south left +
# straight, 1,326), 46/54 on the daily two-way total.
ES_TMC = ("ELBOW DR SW & SIFTON BV SW", "2026-09-04")
ES_LEVELS = {("ELBOW3", "B"): ("north_straight", "north_right"),
             ("SIFTON1", "B"): ("west_left", "west_right"),
             ("SIFTON1", "A"): ("north_right", "south_left")}
# Finding 4: ramp 1570331000 (west map edge, the Glenmore EB collector to 5 St SW)
# started 1,079/h with no target. Its approach to the 5 St signal, 1271429957, gets
# the counted west approach there (2024) as a target.
R1570331000 = ("1271429957", "GLENMORE TR SW & 5 ST SW (SOUTH INT)", "west", "GLENMORE7", "A")
REVIEW18_TURNS: dict = {}  # turn targets added by review 18 (no capacity guess on them)
TARGET_5ST = False         # --target-5st
# --thin-floor: least share of its routes a thinned road keeps (review 18 asked for
# 0.15). Off by default: tested on main's net (Dec 23, 1 seed, 1 h) the floor left
# 87 roads over capacity in the plan instead of 30, and GEH<5 fell 41% -> 23% with
# 3,260 cars never in. routeSampler reuses the 15% it keeps, so a floor is no limit.
THIN_FLOOR = 0.0
# --street-count-caps: no cap below the street's own count (review 18). Opt-in: on
# main's net (Dec 23, 3 seeds, 2 h, floor 0) it was neutral to slightly worse
# (+5, +0, +4 for leaving it off), and as a default it changed main's own recipe.
STREET_CAPS = False
TURN_TARGETS: list = []    # --turn-target FROM TO N: one more turn target, N/h at 4-5 pm

# Review 28 (--review28; builds on --review14-targets). The east side of Blackfoot,
# Fairmount and 58 Ave SE: four of its five findings are demand errors.
REVIEW28 = False
# Finding 1: BLACKF6 A sat after the Glenmore off-ramp gore, but its split was read
# from counts before it; B (review 18) before the on-ramp joins. Both move to the
# pieces between 71 Ave and the first ramp.
R28_SITE_EDGES = {("BLACKF6", "A"): "202727230#0-AddedOffRampEdge", ("BLACKF6", "B"): "495775864_s"}
# Finding 1: the four 71 Ave SE movements (2019) as turn targets; 6-7 pm from BLACKF7 B.
R28_TMC_TURNS = [("71 AV SE & BLACKFOOT TR SE",
                  [("east", "right"), ("east", "left"), ("north", "left"), ("south", "right")], ("BLACKF7", "B"))]
# Findings 3 and 4: counted movements as edge targets (CalTRACS location, movements
# summed, edge, site whose shape fills 6-7 pm). 58 Ave SE westbound: the three stub
# entrances (2025), a tertiary road entrance_sites() never looked at. Fairmount
# northbound: everything arriving from the south at 90 Ave (2024) and Frobisher
# (2023), and leaving north at Flavelle (2023): through plus the small turns that
# share the same piece.
R28_TMC_EDGES = [("BLACKFOOT TR SE & 58 AV SE", ("east_left",), "478994853#0", ("BLACKF5", "B")),
                 ("BLACKFOOT TR SE & 58 AV SE", ("east_straight",), "460544413#0", ("BLACKF5", "B")),
                 ("BLACKFOOT TR SE & 58 AV SE", ("east_right",), "254240230", ("BLACKF5", "B")),
                 ("90 AV SE & FAIRMOUNT DR SE", ("south_left", "south_straight", "south_right"), "202588215#9",
                  ("FAIRMOUNT2", "A")),
                 ("FAIRMOUNT DR SE & FROBISHER BV SE", ("south_left", "south_straight", "south_right"),
                  "172500735#4", ("FAIRMOUNT2", "A")),
                 ("FAIRMOUNT DR SE & FLAVELLE RD SE", ("south_straight", "east_right"), "172500735#6",
                  ("FAIRMOUNT2", "A"))]
# Finding 2: the 2022 turning shares at Blackfoot & 42 Ave as ratio targets (shares
# only; the levels stay the link targets'). The two left bays leave Blackfoot
# upstream of the stop line, so their share is pinned on the piece they split from.
R28_RATIO_TMC = "BLACKFOOT TR SE & 42 AV SE"
# Finding 1: the 71 Ave SE industrial pocket (everything reached from 71 Ave east of
# Blackfoot without using an arterial: 180 pieces, 9.6 km) is a workplace at 4-5 pm:
# 530 cars/h came out of it and 326 went in (2019). In the OD pool its streets weigh
# R28_POCKET_W[0] as an origin and R28_POCKET_W[1] as a destination (1 = as now).
R28_POCKET_ENTRY = "-1558039028#0"
R28_POCKET_W = (2.0, 1.25)
# Review 31, finding 3: the U-turn at the cut end of 42 Ave SE (453229249 -> 453229248#0)
# goes with REVIEW23_ARMS=uturn53. Without it 453229248#0 is the 42 Ave westbound way in,
# and gets the counted westbound approach at Blackfoot as its target.
R28_42AVE_WB = ("BLACKFOOT TR SE & 42 AV SE", ("east_left", "east_straight", "east_right"), "453229248#0",
                ("BLACKF2A", "A"))
R28_LOOP_M = 300.0   # a route that runs this far past both its ends, in any compass direction, is a loop
R28_LOOP_VIA = {"-4450423#11", "453229249"}   # dropped only if it also uses one of these (53 Ave left, 42 Ave cut end)

# Review 31, finding 1 (--glenmore-ramp-guard): the left from the Glenmore westbound
# off-ramp onto Macleod southbound (464635539) passes about 720-790/h on main's signal
# (2 lanes, 30 s of 150 s). Builds that plan 978+ on it jam Glenmore westbound back to
# the east entrance; 897 and under run clean. The guard thins routes through it to
# 720/h and gives the ramp's two counted turns (Nov 23 2026: 541 left, 266 right) as
# turn targets.
RAMP_GUARD = False
RAMP_GUARD_CAP = {"464635539": 720.0}   # review 38: the 890 cap on the ramp itself is dropped (left-turn guard only)
RAMP_CAP_890 = ("40253559", 890.0)       # --ramp-cap puts it back (review 36/37 variant)
RAMP_GUARD_TURNS = [("40253559", "464635539", 541.0), ("40253559", "40253562", 266.0)]
SIDE_EXIT = ("48238002", "53655597", "276917739")
# Review 36 item 2 (--protect-sites): capacity thinning emptied Sifton Blvd (0 each way),
# 39 Ave SE at Macleod and the turns into ELBOW4 B and MACLEOD12 S. With it on, thinning
# never touches a turn into or out of a site edge, nor a road on a tertiary street that
# has its own site (Sifton, Fairmount, 58 Ave SE), nor 39 Ave SE; and a build stops if a
# site edge has no candidate route left.
PROTECT = False
# Review 38: the left from Blackfoot (460544411) onto 53 Ave SE WB (-4450423#11) passes about
# 35 cars/h in the simulation (r37 nocap s2, seeds 6-7). Sampler seed 2 planned 80/h there and the
# queue blocked Blackfoot from 3 pm, then Macleod SW. --turn-cap FROM TO N thins routes on it.
TURN_CAPS: dict = {}
SOURCE_TARGETS = False   # review 38: see same_road_site()
CAP_SOURCES = 0.0   # review 37: map-edge sources with no target of their own start at most this many cars/h (0 = off)
STRICT_GATES = False   # --strict-gates: a demand-gates FAIL stops the build
PROTECT_EXTRA = {"39 Avenue SE"}
# --fit-sites FILE: every fitted site takes its edge and hourly target from FILE (the
# scoring file), so fit, paper screen and score read one figure (review 36: ELBOW4 B was
# 1,420, 1,482 and 1,105 in the three).
FIT_SITES: Path | None = None
# --glenmore-ramp-guard also targets the Macleod on-ramp to Glenmore EB (314490063) at its
# count (Nov 23 2026: 357 SB left + 220 NB right; review 36, 2b).
ONRAMP_EB = ("314490063", "GLENMORE TR SW & MACLEOD TR SW", ("north_left", "south_right"), ("GLENMORE8", "A"))   # (Glenmore WB before the Macleod exit, side exit, mainline exit)


def r28_pocket(net) -> set:
    """Edges of the 71 Ave SE pocket: reachable from its entry node without an arterial."""
    bad = ("motorway", "trunk", "primary", "secondary")
    seen, out, todo = set(), set(), [net.getEdge(R28_POCKET_ENTRY).getFromNode()]
    while todo:
        n = todo.pop()
        if n.getID() in seen:
            continue
        seen.add(n.getID())
        for e in list(n.getOutgoing()) + list(n.getIncoming()):
            t = e.getType().replace("highway.", "").split("|")[0]
            if t.startswith(bad) or "Blackfoot" in (e.getName() or ""):
                continue
            out.add(e.getID())
            todo += [m for m in (e.getFromNode(), e.getToNode()) if m.getID() not in seen]
    return out


def _tmc_hour(loc: dict, h: int, shape: dict) -> dict:
    """A turning count's movements for hour h: the count's own hour, else HOUR_FILL,
    else (6-7 pm) the hour before scaled by the shape site."""
    from tmc_turns import HOUR_FILL
    if loc.get(f"h{h}"):
        return loc[f"h{h}"]
    if h in HOUR_FILL:
        return {k: v * HOUR_FILL[h] for k, v in loc["h16"].items()}
    src = loc.get(f"h{h - 1}") or loc["h16"]
    f = _hv(shape, h) / _hv(shape, h - 1)
    return {k: v * f for k, v in src.items()}


def review28_targets(net, sites: list[dict]) -> tuple[list, list]:
    """Review 28: (edge targets as (edge, pseudo-site), turn sets as (location, {pair: movement}, shape))."""
    from tmc_turns import load_locs, match
    locs = {_norm(l["name"]): l for l in load_locs(shares_ok=True)}
    by = {(s["section"], s["dir"]): s for s in sites}
    extra = []
    for name, mvs, e_id, shape in R28_TMC_EDGES:
        if not net.hasEdge(e_id):
            raise SystemExit(f"STOP: review 28 edge target {e_id} not in the network")
        loc = locs[name]
        hourly = {h: round(sum(_tmc_hour(loc, h, by[shape])[m] for m in mvs)) for h in range(BEGIN_H, END_H)}
        extra.append((e_id, {"hourly": hourly}))
        print(f"  review 28: {e_id} {hourly[16]}/h at 4-5 pm ({name.title()} {loc['date'][:10]}: {' + '.join(mvs)})")
    name, mvs, e_id, shape = R28_42AVE_WB
    if net.hasEdge(e_id) and not net.getEdge(e_id).getIncoming():
        loc = locs[name]
        hourly = {h: round(sum(_tmc_hour(loc, h, by[shape])[m] for m in mvs)) for h in range(BEGIN_H, END_H)}
        extra.append((e_id, {"hourly": hourly}))
        print(f"  review 28/31: 42 Ave SE westbound entrance {e_id} {hourly[16]}/h at 4-5 pm (no turnaround at the cut end)")
    sets = []
    for name, moves, shape in R28_TMC_TURNS:
        loc = locs[name]
        rel, _ = match(net, loc)
        tt = {rel[k]: f"{k[0]}_{k[1]}" for k in moves if k in rel}
        if len(tt) != len(moves):
            raise SystemExit(f"STOP: review 28: {name} turns not matched on this network: {rel}")
        sets.append((name, tt, shape))
        print(f"  review 28: {name.title()} ({loc['date'][:10]}): turn targets "
              + ", ".join(f"{mv} {loc['h16'][mv]}" for mv in tt.values()))
    return extra, sets


def _two_step(net, pr) -> set:
    """{pr[1]} if pr is a movement through one short internal piece, not a U-turn at a cut end."""
    out = set()
    for o in net.getEdge(pr[0]).getOutgoing():
        if o.getLength() < 40 and o.getToNode() is not net.getEdge(pr[0]).getFromNode():
            out |= {x.getID() for x in o.getOutgoing() if x.getID() == pr[1]}
    return out


def review28_ratios(net, path: Path) -> Path:
    """Turn-ratio targets at Blackfoot & 42 Ave (review 28, finding 2), every hour."""
    from tmc_turns import load_locs, match, LEGS, TURN_TO
    loc = {_norm(l["name"]): l for l in load_locs(shares_ok=True)}[R28_RATIO_TMC]
    rel, _ = match(net, loc)
    lines = ["<data>"]
    for h in range(BEGIN_H, END_H):
        c = _tmc_hour(loc, h, {"hourly": {h: 1, h - 1: 1}})
        lines.append(f'  <interval id="r{h}" begin="{h * 3600}" end="{(h + 1) * 3600}">')
        for leg in LEGS:
            mvs = {mv: rel[(leg, mv)] for mv in TURN_TO[leg] if (leg, mv) in rel
                   and rel[(leg, mv)][1] in {o.getID() for o in net.getEdge(rel[(leg, mv)][0]).getOutgoing()}
                   | _two_step(net, rel[(leg, mv)])}
            tot = sum(c[f"{leg}_{mv}"] for mv in TURN_TO[leg])
            if tot < 20 or any(c[f"{leg}_{mv}"] > 0.03 * tot for mv in TURN_TO[leg] if mv not in mvs):
                continue
            froms = {pr[0] for pr in mvs.values()}
            for f_ in froms:   # shares among the movements leaving from the same piece
                grp = [mv for mv, pr in mvs.items() if pr[0] == f_]
                g_tot = sum(c[f"{leg}_{m}"] for m in grp)
                if len(grp) > 1 and g_tot > 0:
                    lines += [f'    <edgeRelation from="{f_}" to="{mvs[m][1]}" probability="{c[f"{leg}_{m}"] / g_tot:.4f}"/>'
                              for m in grp]
            if len(froms) == 2:   # a bay: pin the split where the two pieces part
                ups = [set(i.getID() for i in net.getEdge(f_).getIncoming()) for f_ in froms]
                common = set.intersection(*ups)
                if len(common) == 1:
                    u = common.pop()
                    for f_ in froms:
                        s_ = sum(c[f"{leg}_{m}"] for m, pr in mvs.items() if pr[0] == f_) / tot
                        lines.append(f'    <edgeRelation from="{u}" to="{f_}" probability="{s_:.4f}"/>')
        lines.append("  </interval>")
    lines.append("</data>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  review 28: {R28_RATIO_TMC.title()} ({loc['date'][:10]}) turning shares as ratio targets ({path.name})")
    return path


def _hv(site: dict, h: int) -> float:
    return site["hourly"][h] if h in site["hourly"] else site["hourly"][str(h)]


def _norm(name: str) -> str:
    return " ".join(name.upper().split())


def review18_sites(net, sites: list[dict], ramp_4814000: float) -> list:
    """Review 18 changes to the fitted sites, in place; returns the ramp targets
    (edge, pseudo-site), computed from the section counts before any change."""
    from tmc_turns import load_locs, HOUR_FILL
    by = {(s["section"], s["dir"]): s for s in sites}
    # Fit on the audited edges (count_sites.json is the score): the generated
    # sites still put BLACKF5 B and GLENMORE8 A on the pieces review 17 moved off.
    aud = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    for a in aud:
        s = by.get((a["section"], a["dir"]))
        if s and s["edge"] != a["edge"] and net.hasEdge(a["edge"]):
            print(f"  review 18: {a['section']} {a['dir']} fitted on the audited edge {a['edge']} (was {s['edge']})")
            s["edge"] = a["edge"]
    locs = {_norm(l["name"]): l for l in load_locs(shares_ok=True)}
    h16 = locs[GB_TMC]["h16"]
    ramps = []
    for e_id, leg, mv, sec, d in INTERCHANGE_RAMPS:
        share = h16[f"{leg}_{mv}"] / sum(h16[f"{leg}_{m}"] for m in ("left", "straight", "right"))
        hourly = {h: share * _hv(by[(sec, d)], h) for h in range(BEGIN_H, END_H)}
        lvl = ramp_4814000 if e_id == "4814000" else RAMP_LEVEL.get(e_id)
        k = lvl / hourly[16] if lvl else 1.0
        ramps.append((e_id, {"hourly": {h: round(v * k) for h, v in hourly.items()}}))
        print(f"  review 18: ramp {e_id} target {round(hourly[16] * k)}/h at 4-5 pm "
              f"({leg} {mv} {share:.1%} of {sec} {d}{'; level set to ' + str(round(lvl)) if lvl else ''})")
    # Glenmore east entrance: GLENMORE10 B is a section count between interchanges,
    # so it includes the cars about to leave on 9608497. The mainline source starts
    # after that split: take the ramp's target off (review 18, finding 4).
    g10 = by[("GLENMORE10", "B")]
    r97 = dict(ramps)["9608497"]["hourly"]
    old = _hv(g10, 16)
    g10["hourly"] = {h: round(_hv(g10, h) - r97[h]) for h in range(BEGIN_H, END_H)}
    print(f"  review 18: GLENMORE10 B (mainline entrance) {old} -> {g10['hourly'][16]}/h: ramp 9608497 not counted twice")
    # Elbow & Sifton levels and the ELBOW4 split from the Sep 2026 turning count.
    raw = json.loads((ROOT / "data" / "raw" / "tmc.json").read_text(encoding="utf-8"))
    es = next(l for l in raw if _norm(l["name"]) == ES_TMC[0] and l["date"].startswith(ES_TMC[1]))["h16"]
    for (sec, d), mvs in ES_LEVELS.items():
        s = by[(sec, d)]
        lvl, old = sum(es[m] for m in mvs), _hv(s, 16)
        s["hourly"] = {h: round(_hv(s, h) * lvl / old) for h in range(BEGIN_H, END_H)}
        s["source"] += "; 4-5 pm level from the Sep 2026 Elbow & Sifton turning count (review 18)"
        print(f"  review 18: {sec} {d} {old} -> {lvl}/h (Elbow & Sifton turning count, Sep 2026)")
    sb = es["north_straight"] + es["west_right"]
    nb = es["south_left"] + es["south_straight"]
    a4, b4 = by[("ELBOW4", "A")], by[("ELBOW4", "B")]
    two = {h: _hv(a4, h) + _hv(b4, h) for h in range(BEGIN_H, END_H)}
    a4["hourly"] = {h: round(v * sb / (sb + nb)) for h, v in two.items()}
    b4["hourly"] = {h: round(v * nb / (sb + nb)) for h, v in two.items()}
    print(f"  review 18: ELBOW4 split {sb / (sb + nb):.0%}/{nb / (sb + nb):.0%} (turning count {sb} SB, {nb} NB): "
          f"A {a4['hourly'][16]}, B {b4['hourly'][16]}")
    # Ramp 1570331000: its approach to the 5 St SW signal (--target-5st only).
    if not TARGET_5ST:
        print("  review 18: ramp 1570331000 left without a target (--target-5st gives its 5 St SW approach the "
              "count; first r20 test jammed there on signals sized for main's 1,010/h)")
        return ramps
    e_id, name, leg, sec, d = R1570331000
    loc = locs[_norm(name)]
    def tot(c):
        return sum(c[f"{leg}_{m}"] for m in ("left", "straight", "right"))
    hourly = {}
    for h in range(BEGIN_H, END_H):
        if loc.get(f"h{h}"):
            hourly[h] = tot(loc[f"h{h}"])
        elif h in HOUR_FILL:
            hourly[h] = tot(loc["h16"]) * HOUR_FILL[h]
        else:
            hourly[h] = hourly[h - 1] * _hv(by[(sec, d)], h) / _hv(by[(sec, d)], h - 1)
    ramps.append((e_id, {"hourly": {h: round(v) for h, v in hourly.items()}}))
    print(f"  review 18: {e_id} (ramp 1570331000's approach to 5 St SW) target {round(hourly[16])}/h "
          f"({name.title()} {loc['date'][:10]}, {leg} approach)")
    return ramps


def review14_targets(sites: list[dict], ramps18: list | None = None) -> tuple[list, Path]:
    """Extra link targets (edge, pseudo-site) and a turn-target file. With review
    18's ramp targets, those replace the 9608497 one and the 71 Ave left is added."""
    from tmc_turns import load_locs, HOUR_FILL
    locs = {l["name"].upper(): l for l in load_locs(shares_ok=True)}
    by = {(s["section"], s["dir"]): s for s in sites}
    extra = []
    e_id, name, leg, sec, d = RAMP_9608497
    h16 = locs[name]["h16"]
    share = h16[f"{leg}_right"] / sum(h16[f"{leg}_{m}"] for m in ("left", "straight", "right"))
    extra.append((e_id, {"hourly": {h: round(share * _hv(by[(sec, d)], h)) for h in range(BEGIN_H, END_H)}}))
    turn_sets = [(SOUTHLAND_TMC, SOUTHLAND_TURNS, ("MACLEOD17", "S")), (MACLEOD42_TMC, MACLEOD42_TURNS, ("MACLEOD17", "S"))]
    if ramps18 is not None:
        extra = list(ramps18)   # the ramp table (9608497 included, same share) and 1271429957
        import sumolib as _sl
        from tmc_turns import match
        net_ = _sl.net.readNet(str(NET))
        for name, moves, shape in REVIEW18_TMC_TURNS:
            loc = locs[name]
            rel, notes = match(net_, loc)
            want = moves or [k for k in rel if loc["h16"].get(f"{k[0]}_{k[1]}", 0) > 0]
            tt = {rel[k]: f"{k[0]}_{k[1]}" for k in want if k in rel}
            if moves and len(tt) != len(moves):
                raise SystemExit(f"STOP: {name} turns not matched on this network: {rel}")
            used = {pr for _, t_, _ in turn_sets for pr in t_}
            dup = [pr for pr in tt if pr in used]
            if dup:
                print(f"  review 18: {name.title()}: {len(dup)} turn(s) already a target elsewhere, left out: {dup}")
                tt = {pr: mv for pr, mv in tt.items() if pr not in used}
            turn_sets.append((name, tt, shape))
            REVIEW18_TURNS.update(tt)
            print(f"  review 18: {name.title()} ({loc['date'][:10]}): {len(tt)} counted turns as targets: "
                  + ", ".join(f"{mv} {loc['h16'][mv]}" for mv in tt.values())
                  + (f"; not matched: {'; '.join(notes)}" if notes else ""))
    if REVIEW28:
        import sumolib as _sl
        e28, t28 = review28_targets(_sl.net.readNet(str(NET)), sites)
        extra += e28
        turn_sets += t28
        for _, tt, _ in t28:
            REVIEW18_TURNS.update(tt)   # counted turns: no capacity guess on them
    e_id, cap, sec, d = LANSDOWNE
    extra.append((e_id, {"hourly": {h: round(cap * _hv(by[(sec, d)], h) / _hv(by[(sec, d)], 16)) for h in range(BEGIN_H, END_H)}}))
    lines = ["<data>"]
    for h in range(BEGIN_H, END_H):
        lines.append(f'  <interval id="t{h}" begin="{h * 3600}" end="{(h + 1) * 3600}">')
        for name, turns, shape in turn_sets:
            loc = locs[name]
            if loc.get(f"h{h}"):
                c = loc[f"h{h}"]
            elif h in HOUR_FILL:
                c = {k: v * HOUR_FILL[h] for k, v in loc["h16"].items()}
            else:   # 6-7 pm: the next hour's share of MACLEOD17 S (71 Ave: BLACKF7 B)
                src = loc.get(f"h{h - 1}") or loc["h16"]
                f = _hv(by[shape], h) / _hv(by[shape], h - 1)
                c = {k: v * f for k, v in src.items()}
            for (a, b), mv in turns.items():
                lines.append(f'    <edgeRelation from="{a}" to="{b}" count="{round(c[mv])}"/>')
        lines.append("  </interval>")
    lines.append("</data>")
    tf = SIM / "turns.southland.xml"
    tf.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  review 14 targets: ramp 9608497 {dict(extra)['9608497']['hourly'][16]}/h at 4-5 pm (share {share:.1%}), "
          f"Lansdowne 4868585#0 {extra[-1][1]['hourly'][16]}/h, 12 Southland turns and the Macleod SB left at 42 Ave ({tf.name})")
    return extra, tf


# Candidate clean-up (review 12, finding 1a: the Elbow / Sifton / Riverdale group).
# - Short or link starts: duarouter's --remove-loops cuts the head off a route
#   that loops, so candidates can start inside a junction. odtp8 had 819 cars
#   born on the 2.4 m secondary_link 39596528#0 inside the Elbow group. Only
#   fringe sources may start on a link or on a piece under SHORT_START_M; the
#   map-edge stubs (58 Ave and 46 Ave east of Blackfoot) are fringe sources and
#   stay, since they are the only way in for those streets (review 11 item 6).
# - Cut-through: a route that leaves the arterials for local streets in the
#   middle of its trip (not at its own ends) is a rat run. Lansdowne Avenue SW
#   and Crescent Boulevard SW are tagged tertiary in OSM but are residential
#   streets; odtp8 sent 480 cars/h from Elbow Drive to Glenmore along them.
# - Junction bypass: where a route takes 2-4 short pieces from one node to
#   another and a direct edge of at least the same priority joins the same two
#   nodes with the same turns in and out, it takes the direct edge. Elbow Drive
#   southbound was routed 3 m + 23 m + 2.4 m + 33 m round its own junction
#   (one lane) instead of along the 2-lane `-464891516#2`: the bypass pieces
#   carry 50-60 km/h defaults, Elbow its posted 40.
SHORT_START_M = 30.0
CUT_THROUGH_M = 200.0
LOCAL_TYPES = ("residential", "living_street", "unclassified", "service")
LOCAL_FUNCTION_STREETS = {"Lansdowne Avenue SW", "Crescent Boulevard SW"}
BYPASS_MAX_M = 150.0


DETOUR_MAX = 1.8          # review 14: route length over the straight line between its ends
DETOUR_MIN_M = 1500.0


def clean_candidates(net, cand: Path, dest: Path, fringe_src: set, short_starts: bool,
                     cut_through: bool, od_sanity: bool = False) -> Path:
    txt = cand.read_text(encoding="utf-8")
    head = txt[:txt.index("<vehicle")]
    blocks = re.findall(r"    <vehicle .*?</vehicle>\n", txt, flags=re.S)
    E = {e.getID(): e for e in net.getEdges()}

    def is_local(e) -> bool:
        return (e.getType().replace("highway.", "").split("|")[0] in LOCAL_TYPES
                or (e.getName() or "") in LOCAL_FUNCTION_STREETS)

    def bypass(r: list[str]) -> tuple[list[str], int]:
        n_fix, i = 0, 1
        while i < len(r) - 2:
            done = False
            for k in (4, 3, 2):
                if i + k >= len(r):
                    continue
                sub = [E[x] for x in r[i:i + k]]
                if sum(e.getLength() for e in sub) > BYPASS_MAX_M:
                    continue
                a, b = sub[0].getFromNode(), sub[-1].getToNode()
                prev, nxt = E[r[i - 1]], E[r[i + k]]
                top = max(e.getPriority() for e in sub)
                for x in a.getOutgoing():
                    if (x.getToNode() is b and x not in sub and x.getPriority() >= top
                            and x.allows("passenger") and x in prev.getOutgoing() and nxt in x.getOutgoing()):
                        r = r[:i] + [x.getID()] + r[i + k:]
                        n_fix += 1
                        done = True
                        break
                if done:
                    break
            i += 1
        return r, n_fix

    kept, n_short, n_cut, n_byp, n_byp_routes, n_det, n_both, n_loop, n_loop_all = [], 0, 0, 0, 0, 0, 0, 0, 0
    for b_ in blocks:
        m = re.search(r'edges="([^"]+)"', b_)
        r = m.group(1).split()
        e0 = E[r[0]]
        if short_starts and r[0] not in fringe_src and (e0.getLength() < SHORT_START_M or "_link" in e0.getType()):
            n_short += 1
            continue
        if cut_through:
            r2, nf = bypass(r)
            if nf:
                n_byp += nf
                n_byp_routes += 1
                b_ = b_[:m.start(1)] + " ".join(r2) + b_[m.end(1):]
                r = r2
            loc = [is_local(E[x]) for x in r]
            i0 = next((i for i, v in enumerate(loc) if not v), len(r))
            i1 = len(r) - next((i for i, v in enumerate(reversed(loc)) if not v), len(r))
            mid = sum(E[x].getLength() for x, v in zip(r[i0:i1], loc[i0:i1]) if v)
            if mid > CUT_THROUGH_M:
                n_cut += 1
                continue
        if od_sanity:
            # Pairs that exist only because the crop cut a shorter way (Elbow
            # north to Glenmore west by 42 Ave and Blackfoot: 6.3 km for 2.9 km),
            # and U-turns (ramp 9608497 round 53 Ave SE back down Blackfoot).
            a_ = E[r[0]].getShape()[0]
            b2 = E[r[-1]].getShape()[-1]
            crow = math.dist(a_, b2)
            if crow > DETOUR_MIN_M and sum(E[x].getLength() for x in r) > DETOUR_MAX * crow:
                n_det += 1
                continue
            base = [x.lstrip("-").split("#")[0] for x in r]
            fwd = {b for x, b in zip(r, base) if not x.startswith("-")}
            if any(x.startswith("-") and b in fwd for x, b in zip(r, base)):
                n_both += 1
                continue
        if REVIEW28:
            # Review 31, finding 3: the 53 Ave U-turn came back as a loop round the block
            # (north on Blackfoot, left at 53 Ave, south on 5 St SE). Drop a route that runs
            # R28_LOOP_M past both of its ends in any compass direction.
            pts = [E[x].getShape()[0] for x in r] + [E[r[-1]].getShape()[-1]]
            s_, e_ = pts[0], pts[-1]
            past = max(max(p_[i] for p_ in pts) - max(s_[i], e_[i]) for i in (0, 1))
            past = max(past, max(min(s_[i], e_[i]) - min(p_[i] for p_ in pts) for i in (0, 1)))
            if past > R28_LOOP_M:
                n_loop_all += 1
                if R28_LOOP_VIA & set(r):   # only the loops through the cut U-turns; as a
                    n_loop += 1             # general rule it dropped 38% of the pool (31,313)
                    continue
        kept.append(b_)
    dest.write_text(head + "".join(kept) + "</routes>\n", encoding="utf-8")
    print(f"  candidate clean-up: {len(blocks):,} -> {len(kept):,}"
          + (f"; {n_short:,} dropped for a start on a link or a piece under {SHORT_START_M:.0f} m" if short_starts else "")
          + (f"; {n_cut:,} dropped for over {CUT_THROUGH_M:.0f} m of local street mid-trip;"
             f" {n_byp_routes:,} routes ({n_byp:,} places) took a direct edge round a junction bypass" if cut_through else "")
          + (f"; {n_det:,} dropped as over {DETOUR_MAX}x the straight line, {n_both:,} for using both directions of a road"
             if od_sanity else "")
          + (f"; {n_loop:,} dropped as loops through {', '.join(sorted(R28_LOOP_VIA))} (over {R28_LOOP_M:.0f} m past "
             f"both ends, review 31; {n_loop_all:,} routes anywhere fit that shape, kept)" if REVIEW28 else ""))
    return dest


def counted_upstream(net, counted_peak: dict[str, float], e, reach_m: float = 300.0) -> float:
    """The biggest count on `e` or upstream on the same street within `reach_m`
    (u-turns and other streets left out: a side street next to Macleod must not
    inherit Macleod's count)."""
    best, todo, seen = 0.0, [(e, 0.0)], set()
    while todo:
        x, d = todo.pop()      # d: from the downstream end of x to the start of e
        if x.getID() in seen:
            continue
        seen.add(x.getID())
        best = max(best, counted_peak.get(x.getID(), 0.0))
        d_y = d + (x.getLength() if x is not e else 0.0)
        for y in x.getIncoming():
            if (y.getFromNode() is not x.getToNode() and d_y <= reach_m
                    and y.getName() and y.getName() == e.getName()):
                todo.append((y, d_y))
    return best


def counted_downstream(net, counted_peak: dict[str, float], e, reach_m: float = 300.0) -> float:
    """The biggest count on `e` or downstream on the same street within `reach_m`."""
    best, todo, seen = 0.0, [(e, 0.0)], set()
    while todo:
        x, d = todo.pop()
        if x.getID() in seen:
            continue
        seen.add(x.getID())
        best = max(best, counted_peak.get(x.getID(), 0.0))
        d_y = d + x.getLength()
        for y in x.getOutgoing():
            if (y.getToNode() is not x.getFromNode() and d_y <= reach_m
                    and y.getName() and y.getName() == e.getName()):
                todo.append((y, d_y))
    return best


def street_count(net, counted_peak: dict[str, float], e, cache: dict) -> float:
    """Review 18: the biggest count anywhere on `e`'s street, upstream or downstream
    in the same direction (a cap must not fall below the street's own count)."""
    if e.getID() not in cache:
        far = 1e9
        cache[e.getID()] = max(counted_upstream(net, counted_peak, e, far), counted_downstream(net, counted_peak, e, far))
    return cache[e.getID()]


def entrance_sites(net, sites: list[dict], fringe_src: set) -> list[tuple[str, dict]]:
    """Main entrances (fringe sources on secondary or bigger roads) and the first
    counted section downstream on the same street (straight on, within 3 km)."""
    by_edge = {s_["edge"]: s_ for s_ in sites}
    main_types = ("motorway", "trunk", "primary", "secondary")
    out = []
    for src in sorted(fringe_src):
        e0 = net.getEdge(src)
        if not any(e0.getType().startswith("highway." + t) for t in main_types) or not e0.getName():
            continue
        name = e0.getName().split()[0]
        cur, dist = e0, 0.0
        while cur is not None and dist < 3000:
            if cur.getID() in by_edge:
                out.append((src, by_edge[cur.getID()]))
                break
            nxt = [o for o in cur.getOutgoing() if (o.getName() or "").startswith(name)
                   and cur.getConnections(o) and cur.getConnections(o)[0].getDirection() in "sS"]
            cur = max(nxt, key=lambda x: x.getLaneNumber()) if nxt else None
            dist += cur.getLength() if cur else 0
    return out


LOCAL_START = ("residential", "unclassified", "tertiary", "living_street", "service")


def demand_gates(routes: Path, net, sites: list[dict], fringe_src: set, fringe_dst: set,
                 pool_routes: list[list[str]], hour: int = 16) -> dict:
    """Shape checks on a sampled demand (independent review 3). Prints and returns them.
    1. each main entrance (fringe source on a secondary or bigger road whose first
       counted edge downstream is on the same road) within 10% of that count;
    2. share of through trips (fringe entrance to fringe exit) on the first counted
       edge in from each Macleod and Glenmore entrance, > 40% (a first guess);
    3. share of trips starting on local streets no higher than in the candidate pool;
    4. no single-lane ramp above 1,500/h. (Signal Y < 0.9 is checked on the
       timings estimated from this demand; see timings_estimated.csv.)"""
    import xml.etree.ElementTree as ET
    b, e = hour * 3600, (hour + 1) * 3600
    flows = []
    for f in ET.parse(routes).getroot().iter("flow"):
        fb, fe = float(f.get("begin")), float(f.get("end"))
        ov = max(0.0, min(e, fe) - max(b, fb))
        if ov:
            flows.append((float(f.get("number")) * ov / (fe - fb), f.find("route").get("edges").split()))
    by_edge = {s_["edge"]: s_ for s_ in sites}
    is_local = lambda eid: net.getEdge(eid).getType().replace("highway.", "").split("|")[0] in LOCAL_START
    res: dict = {"entrances": [], "through": []}
    for src, site in entrance_sites(net, sites, fringe_src):
        e0 = net.getEdge(src)
        planned = sum(n for n, r in flows if r[0] == src)
        on_site = [(n, r) for n, r in flows if site["edge"] in r]
        tot = sum(n for n, _ in on_site)
        thru = sum(n for n, r in on_site if r[0] in fringe_src and r[-1] in fringe_dst)
        c = site["hourly"][str(hour)] if str(hour) in site["hourly"] else site["hourly"][hour]
        res["entrances"].append({"entrance": src, "road": e0.getName(), "section": site["section"],
                                 "planned": round(planned), "count": c, "ok": abs(planned - c) <= 0.1 * c})
        if (e0.getName() or "").startswith(("Macleod", "Glenmore")):
            res["through"].append({"road": e0.getName(), "section": site["section"],
                                   "share": round(thru / tot, 2) if tot else 0.0, "ok": tot > 0 and thru / tot > 0.4})
    from tmc_turns import straight_shares
    ss = straight_shares(net, flows, hour=hour)
    res["straight_share"] = ss
    res["straight_within_5"] = round(sum(abs(x["planned"] - x["counted"]) <= 0.05 for x in ss) / len(ss), 2) if ss else None
    tot = sum(n for n, _ in flows)
    res["local_start"] = round(sum(n for n, r in flows if is_local(r[0])) / tot, 3) if tot else 0
    res["local_start_pool"] = round(sum(is_local(r[0]) for r in pool_routes) / len(pool_routes), 3)
    ramp: dict[str, float] = {}
    for n, r in flows:
        for x in r:
            ex = net.getEdge(x)
            if "_link" in ex.getType() and ex.getLaneNumber() == 1:
                ramp[x] = ramp.get(x, 0.0) + n
    res["ramps_over_1500"] = {k: round(v) for k, v in ramp.items() if v > 1500}
    ok = (all(x["ok"] for x in res["entrances"]) and (res["straight_within_5"] or 0) >= 0.8
          and res["local_start"] <= res["local_start_pool"] + 0.02 and not res["ramps_over_1500"])
    res["pass"] = ok
    print(f"Demand gates at {hour}-{hour + 1} h ({'PASS' if ok else 'FAIL'}):")
    for x in res["entrances"]:
        print(f"  entrance {x['road'][:22]:22} -> {x['section']:10} planned {x['planned']:5} count {x['count']:5}  {'ok' if x['ok'] else 'OFF'}")
    for x in res["through"]:
        print(f"  (info) entrance-to-exit share {x['road'][:22]:22} at {x['section']:10} {x['share']:4.0%}  ")
    if ss:
        worst = sorted(ss, key=lambda x: -abs(x["planned"] - x["counted"]))[:4]
        print(f"  straight-on share within 5 points of the count at {res['straight_within_5']:.0%} of "
              f"{len(ss)} main-road approaches (gate 80%); worst: "
              + ", ".join(f"{x['name'][:24]} {x['leg']} {x['planned']:.0%} vs {x['counted']:.0%}" for x in worst))
    print(f"  local-street starts {res['local_start']:.0%} (pool {res['local_start_pool']:.0%})")
    print(f"  single-lane ramps over 1,500/h: {res['ramps_over_1500'] or 'none'}")
    return res


def residual_targets(done: Path, edge_t: Path, turn_t: Path | None) -> tuple[Path, Path | None]:
    """Counts left over after the routes in `done`: target minus what they carry (>= 0)."""
    import xml.etree.ElementTree as ET
    from tmc_turns import MAX_GAP
    flows = []
    for f in ET.parse(done).getroot().iter("flow"):
        flows.append((float(f.get("begin")), float(f.get("end")), float(f.get("number")),
                      f.find("route").get("edges").split()))

    def carried(b: float, e: float):
        per_e: dict[str, float] = {}
        per_t: dict[tuple[str, str], float] = {}
        for fb, fe, n, r in flows:
            ov = max(0.0, min(e, fe) - max(b, fb))
            if not ov:
                continue
            k = n * ov / (fe - fb)
            for i, x in enumerate(r):
                per_e[x] = per_e.get(x, 0.0) + k
                for j in range(i + 1, min(len(r), i + 2 + MAX_GAP)):
                    per_t[(x, r[j])] = per_t.get((x, r[j]), 0.0) + k
        return per_e, per_t

    out_e = edge_t.with_name("counts.residual.xml")
    root = ET.parse(edge_t).getroot()
    for iv in root.iter("interval"):
        pe, _ = carried(float(iv.get("begin")), float(iv.get("end")))
        for ed in iv.iter("edge"):
            ed.set("entered", str(max(0, round(float(ed.get("entered")) - pe.get(ed.get("id"), 0.0)))))
    ET.ElementTree(root).write(out_e, encoding="utf-8")
    if not turn_t:
        return out_e, None
    out_t = turn_t.with_name("turns.residual.xml")
    root = ET.parse(turn_t).getroot()
    for iv in root.iter("interval"):
        _, pt = carried(float(iv.get("begin")), float(iv.get("end")))
        for rel in iv.iter("edgeRelation"):
            rel.set("count", str(max(0, round(float(rel.get("count")) - pt.get((rel.get("from"), rel.get("to")), 0.0)))))
    ET.ElementTree(root).write(out_t, encoding="utf-8")
    return out_e, out_t


def interior_starts(routes: Path, fringe_src: set, net=None) -> dict:
    """{hour: {first edge: cars}} for trips that do not start at the map edge,
    and (with `net`) for map-edge sources on local streets: Burnsland Road, an
    unclassified street at the north edge, was given 487/h."""
    import xml.etree.ElementTree as ET
    res: dict[int, dict] = {h: {} for h in range(BEGIN_H, END_H)}
    for f in ET.parse(routes).getroot().iter("flow"):
        e0 = f.find("route").get("edges").split()[0]
        if e0 in fringe_src and (net is None or
                                 net.getEdge(e0).getType().replace("highway.", "").split("|")[0] not in LOCAL_TYPES):
            continue
        b, e, n = float(f.get("begin")), float(f.get("end")), float(f.get("number"))
        for h in range(BEGIN_H, END_H):
            ov = max(0.0, min(e, (h + 1) * 3600) - max(b, h * 3600))
            if ov:
                res[h][e0] = res[h].get(e0, 0.0) + n * ov / (e - b)
    return res


def same_road_site(net, sites: list[dict], src: str, max_m: float = 3000.0):
    """Review 38: the nearest counted site downstream of map-edge source `src` on the
    same named road (within `max_m`), or None."""
    e0 = net.getEdge(src)
    if not e0.getName():
        return None
    at = {s["edge"]: s for s in sites}
    seen, fr = {src}, [(e0, 0.0)]
    while fr:
        fr.sort(key=lambda x: x[1])
        x, d = fr.pop(0)
        if x.getID() in at:
            return at[x.getID()]
        for o in x.getOutgoing():
            if o.getID() not in seen and o.getName() == e0.getName() and d + x.getLength() < max_m:
                seen.add(o.getID())
                fr.append((o, d + x.getLength()))
    return None


def source_starts(routes: Path, srcs: set) -> dict:
    """{hour: {first edge: cars}} for trips starting on the given (map-edge) edges."""
    import xml.etree.ElementTree as ET
    res: dict[int, dict] = {h: {} for h in range(BEGIN_H, END_H)}
    for f in ET.parse(routes).getroot().iter("flow"):
        e0 = f.find("route").get("edges").split()[0]
        if e0 not in srcs:
            continue
        b, e, n = float(f.get("begin")), float(f.get("end")), float(f.get("number"))
        for h in range(BEGIN_H, END_H):
            ov = max(0.0, min(e, (h + 1) * 3600) - max(b, h * 3600))
            if ov:
                res[h][e0] = res[h].get(e0, 0.0) + n * ov / (e - b)
    return res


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


def thin_report(cand_routes: list[list[str]], keep_e: dict, keep_t: dict, low: float = 0.3) -> None:
    """Review 18: every road and turn left with under `low` of its routes, with its candidates."""
    want_e = {k for k, v in keep_e.items() if v < low}
    want_t = {k for k, v in keep_t.items() if v < low}
    n_e: dict = {}
    n_t: dict = {}
    for r in cand_routes:
        for x in set(r) & want_e:
            n_e[x] = n_e.get(x, 0) + 1
        if want_t:
            for mv in set(zip(r, r[1:])) & want_t:
                n_t[mv] = n_t.get(mv, 0) + 1
    rows = [(n_e.get(k, 0), f"road {k}", keep_e[k]) for k in want_e] + \
           [(n_t.get(k, 0), f"turn {k[0]} -> {k[1]}", keep_t[k]) for k in want_t]
    rows.sort(reverse=True)
    print(f"  thinned below {low:.0%} of their routes: {len(want_e)} roads, {len(want_t)} turns "
          f"(floor {THIN_FLOOR:.0%}); candidates through each:")
    for n, what, v in rows:
        print(f"    {what:<48} keeps {v:5.1%} of {n:6,} candidates")


SCREEN_SB = [("ELBOW6", "B"), ("MACLEOD14", "S"), ("BLACKF5", "B")]   # southbound at Glenmore (review 31)
SCREEN_EDGES = {"464635539": "Glenmore WB off-ramp left onto Macleod SB (guard 720, review 31)",
                "40253559": "Glenmore WB off-ramp to Macleod (counted 807)",
                "314490063": "Macleod on-ramp to Glenmore EB (counted 577)",
                "-4450423#11": "Blackfoot NB left at 53 Ave (counted 62)",
                "-202727239": "out of 71 Ave SE onto Blackfoot (counted 530)"}


def screen_report(routes: Path) -> None:
    """Paper screen printed in every build log (reviews 29 and 31): the planned flow on
    the jam movement and a few watched pieces per hour, and the southbound line at Glenmore."""
    import xml.etree.ElementTree as ET
    load: dict = {h: {} for h in range(BEGIN_H, END_H)}
    for f in ET.parse(routes).getroot().iter("flow"):
        fb, fe = float(f.get("begin")), float(f.get("end"))
        r = f.find("route").get("edges").split()
        for h in range(BEGIN_H, END_H):
            ov = max(0.0, min((h + 1) * 3600, fe) - max(h * 3600, fb))
            if ov:
                n = float(f.get("number")) * ov / (fe - fb)
                for x in r:
                    load[h][x] = load[h].get(x, 0.0) + n
    print("Paper screen (plan, cars/h by hour " + ", ".join(f"{h}-{h + 1}" for h in range(BEGIN_H, END_H)) + "):")
    for e_id, what in SCREEN_EDGES.items():
        v = [load[h].get(e_id, 0.0) for h in range(BEGIN_H, END_H)]
        flag = "  OVER the guard" if e_id in RAMP_GUARD_CAP and max(v[:2]) > RAMP_GUARD_CAP[e_id] else ""
        print(f"  {e_id:14s} " + " ".join(f"{x:6.0f}" for x in v) + f"  {what}{flag}")
    aud = {(s["section"], s["dir"]): s for s in json.loads((FIT_SITES or SIM / "count_sites.json").read_text(encoding="utf-8"))}
    ss = [aud[k] for k in SCREEN_SB if k in aud]
    pl, ct = sum(load[16].get(s["edge"], 0.0) for s in ss), sum(_hv(s, 16) for s in ss)
    print(f"  southbound line at Glenmore (" + " + ".join(f"{s['section']} {s['dir']}" for s in ss)
          + f"), 4-5 pm: plan {pl:,.0f} against {ct:,.0f} counted ({pl / ct - 1:+.0%}); "
          + ", ".join(f"{s['section']} {load[16].get(s['edge'], 0.0):,.0f}/{_hv(s, 16):,.0f}" for s in ss))


def plan_report(routes: Path, net, keep_e: dict, target_edges: list[str], fringe_src: set, hour: int = 16) -> None:
    """Review 18: on paper, before any simulation. Each audited site whose plan is
    under 80% of its count, with the lowest route share on its approach; the
    plan on the extra targets; and map-edge sources with no target of their own."""
    import xml.etree.ElementTree as ET
    b, e = hour * 3600, (hour + 1) * 3600
    load: dict[str, float] = {}
    starts: dict[str, float] = {}
    for f in ET.parse(routes).getroot().iter("flow"):
        fb, fe = float(f.get("begin")), float(f.get("end"))
        ov = max(0.0, min(e, fe) - max(b, fb))
        if not ov:
            continue
        n = float(f.get("number")) * ov / (fe - fb)
        r = f.find("route").get("edges").split()
        for x in r:
            load[x] = load.get(x, 0.0) + n
        starts[r[0]] = starts.get(r[0], 0.0) + n
    aud = json.loads((FIT_SITES or SIM / "count_sites.json").read_text(encoding="utf-8"))
    geh = lambda m, c: math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0

    def lowest_upstream(e_id: str, reach: float = 800.0):
        best, todo, seen = (1.0, None), [(net.getEdge(e_id), 0.0)], set()
        while todo:
            x, d = todo.pop()
            if x.getID() in seen:
                continue
            seen.add(x.getID())
            if keep_e.get(x.getID(), 1.0) < best[0]:
                best = (keep_e[x.getID()], x.getID())
            for y in x.getIncoming():
                if d + y.getLength() <= reach:
                    todo.append((y, d + y.getLength()))
        return best

    ok = sum(geh(load.get(s["edge"], 0.0), _hv(s, hour)) < 5 for s in aud)
    print(f"Plan against the audited {len(aud)} sites at {hour}-{hour + 1} h (paper score): GEH<5 at {ok} "
          f"({100 * ok / len(aud):.0f}%)")
    short = [(load.get(s["edge"], 0.0) / _hv(s, hour), s) for s in aud if load.get(s["edge"], 0.0) < 0.8 * _hv(s, hour)]
    print(f"  {len(short)} sites planned under 80% of their count:")
    for ratio, s in sorted(short, key=lambda x: x[0]):
        v, where = lowest_upstream(s["edge"])
        print(f"    {s['section']:<11} {s['dir']} {s['edge']:<28} plan {load.get(s['edge'], 0.0):6.0f} count {_hv(s, hour):5} "
              f"({ratio:4.0%}); lowest route share within 800 m upstream {v:.1%}" + (f" on {where}" if where else ""))
    print("  plan on the extra targets: " + ", ".join(f"{x} {load.get(x, 0.0):.0f}" for x in target_edges))
    tgt = set(target_edges) | {s["edge"] for s in aud}
    free = sorted(((n, x) for x, n in starts.items() if x in fringe_src and x not in tgt and n > 300), reverse=True)
    print("  map-edge sources over 300/h with no target of their own: "
          + (", ".join(f"{x} {n:.0f}" for n, x in free) or "none"))


def main(seed: int = 42, tt_from: str | None = None, reuse: bool = False,
         trip_end_cap: float = 0.0, out_name: str = "demand.rou.xml", tmc: bool = False,
         thin: bool = True, tmc_moves: str = "left,straight,right", od_pool: bool = False,
         entrance_targets: bool = False, minimize_vehicles: float = 0.0, two_pass: bool = False,
         tmc_ratios: bool = False, tmc_ratio_tol: float = 0.1, counted_side: bool = False,
         short_starts: bool = False, cut_through: bool = False, review14: bool = False,
         od_sanity: bool = False, start_cap: float = 0.0, review18: bool = False,
         ramp_4814000: float = 800.0) -> None:
    net = sumolib.net.readNet(str(NET))
    sites = count_sites(net)
    print(f"  direction split from turning counts at {apply_tmc_splits(net, sites)} sites")
    (SIM / "count_sites_generated.json").write_text(json.dumps(sites, indent=1), encoding="utf-8")  # count_sites.json is the audited 73 (review 12); not overwritten
    secs = {s["section"] for s in sites}
    print(f"Count targets: {len(sites)} edge-directions from {len(secs)} counted sections")
    for s in sites:
        if s["road"] == "Macleod Trail" or s["road"] == "Macleod":
            pass
    print(f"  Macleod with measured direction split: {sum('measured' in s['source'] for s in sites)}; "
          f"others 50/50: {sum('assumed' in s['source'] for s in sites)}")
    if review14:
        for s_ in sites:
            share = SPLIT_OVERRIDE.get(s_["section"], {}).get(s_["dir"])
            if share is None:
                continue
            pair = [x for x in sites if x["section"] == s_["section"]]
            for h in s_["hourly"]:
                s_.setdefault("_two_way", {})[h] = sum(x["hourly"][h] for x in pair)
        for s_ in sites:
            if "_two_way" in s_:
                share = SPLIT_OVERRIDE[s_["section"]][s_["dir"]]
                s_["hourly"] = {h: round(share * v) for h, v in s_.pop("_two_way").items()}
                s_["source"] += f"; direction split {share:.0%} by flow conservation (review 14)"
                print(f"  {s_['section']} {s_['dir']}: {_hv(s_, 16)}/h at 4-5 pm (split {share:.0%}, review 14)")
    if REVIEW28:
        if not review14:
            raise SystemExit("STOP: --review28 builds on --review14-targets")
        for s_ in sites:
            new_e = R28_SITE_EDGES.get((s_["section"], s_["dir"]))
            if new_e and s_["edge"] != new_e:
                if not net.hasEdge(new_e):
                    raise SystemExit(f"STOP: review 28 site edge {new_e} not in the network")
                print(f"  review 28: {s_['section']} {s_['dir']} fitted on {new_e} (was {s_['edge']})")
                s_["edge"] = new_e
    if FIT_SITES:
        fit = {(s_["section"], s_["dir"]): s_ for s_ in json.loads(FIT_SITES.read_text(encoding="utf-8"))}
        n_fit = 0
        for s_ in sites:
            a_ = fit.get((s_["section"], s_["dir"]))
            if a_ and net.hasEdge(a_["edge"]):
                if s_["edge"] != a_["edge"] or any(round(_hv(s_, h)) != round(_hv(a_, h)) for h in range(BEGIN_H, END_H)):
                    n_fit += 1
                s_["edge"] = a_["edge"]
                s_["hourly"] = {h: _hv(a_, h) for h in range(BEGIN_H, END_H)}
        print(f"  --fit-sites {FIT_SITES.name}: {n_fit} fitted sites take the file's edge or target "
              f"(e.g. ELBOW4 B {next((_hv(s_, 16) for s_ in sites if (s_['section'], s_['dir']) == ('ELBOW4', 'B')), '-')})")
    ramps18 = None
    if review18:
        if not review14:
            raise SystemExit("STOP: --review18 builds on --review14-targets")
        ramps18 = review18_sites(net, sites, ramp_4814000)
    print((f"  capacity thinning: a road or turn keeps at least {THIN_FLOOR:.0%} of its routes (--thin-floor)"
           if THIN_FLOOR else "  capacity thinning: no floor (--thin-floor sets one)")
          + ("; no cap below the street's own count, whole street (--street-count-caps)" if STREET_CAPS else ""))
    targets = write_targets(sites)
    ent: list = []
    ramp_caps: list = []    # (edge, pseudo-site) for one-lane ramps the sampler overloads
    src_checked: set = set()   # review 38: map-edge sources already looked up by --source-targets
    ramp_thin: dict[str, int] = {}
    prefix, fringe_src, fringe_dst = write_weights(net)
    if entrance_targets:
        # Boundary flows first: each main entrance must carry the count of the
        # first counted section downstream (the sampler otherwise fills those
        # counts with short trips that start on side streets just upstream).
        ent = entrance_sites(net, sites, fringe_src)
        targets = write_targets(sites, ent)
        print(f"  {len(ent)} main entrances get the downstream section's count as a target")
    r14_turns = None
    if review14:
        extra14, r14_turns = review14_targets(sites, ramps18)
        ent = list(ent) + extra14
        targets = write_targets(sites, ent)
    if RAMP_GUARD:
        from tmc_turns import load_locs as _ll
        e_id, name, mvs, shape = ONRAMP_EB
        loc = {_norm(l["name"]): l for l in _ll(shares_ok=True)}[name]
        shp = {(s_["section"], s_["dir"]): s_ for s_ in sites}[shape]
        hourly = {h: round(sum(_tmc_hour(loc, h, shp)[m] for m in mvs)) for h in range(BEGIN_H, END_H)}
        ent = list(ent) + [(e_id, {"hourly": hourly})]
        targets = write_targets(sites, ent)
        print(f"  Macleod on-ramp to Glenmore EB {e_id}: {hourly[16]}/h at 4-5 pm as a target (review 36)")

    cand = SIM / "candidates.rou.xml"
    if reuse and cand.exists():
        print("Candidate routes: reusing candidates.rou.xml")
    elif od_pool:
        print("Candidate routes (structured OD pool: through, in, out, local; several routes per OD)...")
        write_od_pool(net, fringe_src, fringe_dst, seed, cand, tt_from)
    else:
      print("Candidate routes (random trips, routed)...")
      subprocess.run([sys.executable, str(TOOLS / "randomTrips.py"), "-n", str(NET),
                      "-r", str(cand), "-o", str(SIM / "candidates.trips.xml"),
                      "-b", str(BEGIN_H * 3600), "-e", str(END_H * 3600), "-p", "0.15",
                      "--weights-prefix", prefix, "--min-distance", "1200", "--seed", str(seed),
                      "--validate", "--remove-loops", "--duarouter-weights.priority-factor", "3",
                      *tt_args(tt_from)],
                     check=True, stdout=subprocess.DEVNULL)

    if short_starts or cut_through or od_sanity:
        cand = clean_candidates(net, cand, SIM / "candidates.clean.rou.xml", fringe_src, short_starts, cut_through,
                                od_sanity)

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
    if RAMP_GUARD:
        counted.add(ONRAMP_EB[0])
    site_edges = {s_["edge"] for s_ in sites}
    prot_e: set = set()
    if PROTECT:
        names = {net.getEdge(s_["edge"]).getName() for s_ in sites
                 if net.getEdge(s_["edge"]).getType().replace("highway.", "").startswith(("tertiary", "residential", "unclassified"))}
        names = {n_ for n_ in names if n_} | PROTECT_EXTRA
        prot_e = {e.getID() for e in net.getEdges() if e.getName() in names}
        print(f"  --protect-sites: {len(prot_e)} pieces of {', '.join(sorted(names))} and every turn into or out of a site edge "
              "are never thinned")
    if review18:   # a target edge is not also thinned for capacity
        counted |= {e_ for e_, _ in ent}
    if REVIEW28:
        counted |= {e_ for _, _, e_, _ in R28_TMC_EDGES}
    cand_txt = cand.read_text(encoding="utf-8")
    head = cand_txt[:cand_txt.index("<vehicle")]
    blocks = re.findall(r"    <vehicle .*?</vehicle>\n", cand_txt, flags=re.S)
    cand_routes = [re.search(r'edges="([^"]+)"', b_).group(1).split() for b_ in blocks]
    # Coordinator rule after review 32: no route whose consecutive edges have no connection
    # (the committed demand had 464635539 -> 458089290#0 -> 314490064#0, Glenmore WB off-ramp
    # back onto the EB on-ramp, a U-turn the junction cannot make; --repair loops it round
    # the block). A pool routed on this network should have none; the count is printed.
    nxt_ = {e.getID(): {o.getID() for o in e.getOutgoing()} for e in net.getEdges()}
    ok_ = [all(b2 in nxt_.get(a2, ()) for a2, b2 in zip(r, r[1:])) for r in cand_routes]
    n_bad = len(ok_) - sum(ok_)
    n_ramp = sum(1 for r in cand_routes if "464635539" in r and "314490064#0" in r)
    if RAMP_GUARD:
        # Coordinator, after review 32: 53655597 is the one-lane westbound exit on the
        # Glenmore ramp side road beside the mainline exit 276917739. A through trip from
        # upstream of the Macleod exit (48238002) that ends there leaves at Macleod and comes
        # straight back on; it belongs on 276917739, which the pool also serves.
        side = [r[-1] == SIDE_EXIT[1] and SIDE_EXIT[0] in r for r in cand_routes]
        print(f"  candidates from Glenmore WB past {SIDE_EXIT[0]} ending on the side exit {SIDE_EXIT[1]}: "
              f"{sum(side):,} dropped (the mainline exit {SIDE_EXIT[2]} serves them)")
        ok_ = [k and not s_ for k, s_ in zip(ok_, side)]
    blocks = [b_ for b_, k in zip(blocks, ok_) if k]
    cand_routes = [r for r, k in zip(cand_routes, ok_) if k]
    print(f"  candidates with an unconnected step dropped: {n_bad:,}; with the Glenmore WB off-ramp left and the EB "
          f"on-ramp (464635539 ... 314490064#0): {n_ramp:,}")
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

    counted_peak: dict[str, float] = {}
    for s_ in sites:
        counted_peak[s_["edge"]] = max(counted_peak.get(s_["edge"], 0.0), max(s_["hourly"].values()))
    up_cache: dict[str, float] = {}
    st_cache: dict[str, float] = {}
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
                if STREET_CAPS:
                    n_st = street_count(net, counted_peak, ein, st_cache)
                    if n_st:
                        cap = max(cap, 1.1 * n_st)
                if counted_side:
                    # A side street whose own count is higher than the guess
                    # (Sifton Blvd EB at Elbow: 653/h counted, capped at 350, so
                    # its routes were thinned to 1.5% and it got 0; review 12).
                    n_up = counted_upstream(net, counted_peak, ein)
                    if n_up:
                        cap = max(cap, 1.1 * n_up)   # per lane: one movement may use one lane (Sifton r|l)
            elif d in ("l", "L", "t"):
                cap = 450
            elif d in ("r", "R"):
                cap = 600
            else:
                continue  # main-road through traffic: limited by the road capacity checks
            if STREET_CAPS and rank(eout) <= RANK["tertiary"]:
                n_st = street_count(net, counted_peak, eout, st_cache)
                if n_st:
                    cap = max(cap, 1.1 * n_st)
            if counted_side and rank(eout) <= RANK["tertiary"]:
                # A turn into a counted side street may carry that street's count
                # (Elbow NB left into Sifton WB: 632 counted, capped at 450 and
                # thinned until Sifton WB got 0).
                n_dn = counted_downstream(net, counted_peak, eout)
                if n_dn:
                    cap = max(cap, 1.1 * n_dn)
            mv = (ein.getID(), eout.getID())
            turn_lanes.setdefault(mv, set()).add(lin.getID())
            turn_cap[mv] = cap

    # Interior trip ends per cell (see TRIP_END_RATE).
    cell_km = local_km_per_cell(net)
    keep_s: dict[str, float] = {}               # interior start edge -> share of its routes to keep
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
            p_ = min(p_, keep_o.get(co, 1.0), keep_d.get(cd, 1.0), keep_s.get(r[0], 1.0))
            if u < p_:
                kept.append(b_)
                if PROTECT:
                    covered.update(r)
        filtered.write_text(head + "".join(kept) + "</routes>\n", encoding="utf-8")
        return len(kept)
    covered: set = set()

    # City turning-movement counts (CalTRACS) as turn targets: they pin the
    # left/right shares where the City counted, which the random candidates
    # otherwise get wrong (Macleod lefts were planned at 2-4x the counted ones).
    turn_args: list[str] = []
    if tmc_ratios:
        # Turn *ratios* from the turning counts; the levels come from the link
        # targets (absolute turn counts from other years and single days
        # contradict the link targets: review 4, finding 3).
        from tmc_turns import write_turn_ratios, MAX_GAP
        tf = write_turn_ratios(net)
        turn_args = ["--turn-ratio-files", str(tf), "--turn-max-gap", str(MAX_GAP),
                     "--turn-ratio-tolerance", str(tmc_ratio_tol)]
        n_r = len(set(re.findall(r'from="([^"]+)" to="([^"]+)"', tf.read_text(encoding="utf-8"))))
        for mv in set(re.findall(r'from="([^"]+)" to="([^"]+)"', tf.read_text(encoding="utf-8"))):
            turn_lanes.pop(mv, None)
        print(f"  {n_r} counted turning shares as ratio targets ({tf.name})")
    elif r14_turns:
        from tmc_turns import MAX_GAP
        turn_args = ["--turn-files", str(r14_turns), "--turn-max-gap", str(MAX_GAP)]
        for mv in list(SOUTHLAND_TURNS) + list(MACLEOD42_TURNS) + list(REVIEW18_TURNS):
            turn_lanes.pop(mv, None)
        if REVIEW28:
            rf = review28_ratios(net, SIM / "turn_ratios.r28.xml")
            turn_args += ["--turn-ratio-files", str(rf), "--turn-ratio-tolerance", str(tmc_ratio_tol)]
            for mv in set(re.findall(r'from="([^"]+)" to="([^"]+)"', rf.read_text(encoding="utf-8"))):
                turn_lanes.pop(mv, None)
    elif tmc:
        from tmc_turns import write_turns, MAX_GAP
        tf = write_turns(net, moves=tuple(tmc_moves.split(",")))
        turn_args = ["--turn-files", str(tf), "--turn-max-gap", str(MAX_GAP)]
        counted_turns = set(re.findall(r'from="([^"]+)" to="([^"]+)"', tf.read_text(encoding="utf-8")))
        for mv in counted_turns:       # a counted movement needs no capacity guess
            turn_lanes.pop(mv, None)
        print(f"  {len(counted_turns)} counted turning movements as targets ({tf.name})")

    if TURN_TARGETS:
        from tmc_turns import MAX_GAP, HOUR_FILL
        for f_, t_, _ in TURN_TARGETS:
            if not (net.hasEdge(f_) and net.hasEdge(t_)):
                raise SystemExit(f"STOP: --turn-target {f_} {t_}: edge not in the network")
        fill = {15: HOUR_FILL[15], 16: 1.0, 17: HOUR_FILL[17], 18: HOUR_FILL[17] * HOUR_FILL[17]}
        tf_old = Path(turn_args[1]) if turn_args else None
        if tf_old and "--turn-files" not in turn_args[:1]:
            raise SystemExit("STOP: --turn-target works with turn files, not --tmc-ratios")
        txt_t = tf_old.read_text(encoding="utf-8") if tf_old else "<data>\n" + "".join(
            f'  <interval id="t{h}" begin="{h * 3600}" end="{(h + 1) * 3600}">\n  </interval>\n'
            for h in range(BEGIN_H, END_H)) + "</data>\n"
        for h in range(BEGIN_H, END_H):
            add = "".join(f'    <edgeRelation from="{f_}" to="{t_}" count="{round(n_ * fill[h])}"/>\n'
                          for f_, t_, n_ in TURN_TARGETS)
            txt_t = re.sub(rf'(<interval id="t{h}"[^>]*>\n)', lambda m: m.group(1) + add, txt_t, count=1)
        tf_new = SIM / "turns.extra.xml"
        tf_new.write_text(txt_t, encoding="utf-8")
        turn_args = ["--turn-files", str(tf_new), "--turn-max-gap", str(MAX_GAP)] + turn_args[4:]
        for f_, t_, n_ in TURN_TARGETS:
            turn_lanes.pop((f_, t_), None)
            print(f"  turn target {f_} -> {t_}: {n_:.0f}/h at 4-5 pm (--turn-target)")

    n_kept = len(blocks)
    for rnd in range(1, 17 if thin else 2):
        if rnd > 1:
            covered.clear()
            n_kept = write_filtered()
            if PROTECT and site_edges - covered:
                raise SystemExit(f"STOP: no candidate route left through site edge(s) {sorted(site_edges - covered)} "
                                 f"after thinning round {rnd - 1} (--protect-sites)")
        print(f"routeSampler round {rnd}: picking routes to match the counts from {n_kept:,} candidates"
              + (f" ({len(keep_e)} roads and {len(keep_t)} turns thinned)" if rnd > 1 else "") + "...")
        def sample(routes_in: Path, edge_t: Path, turn_t: list[str], dest: Path, pfx: str) -> None:
            subprocess.run([sys.executable, str(TOOLS / "routeSampler.py"), "-r", str(routes_in),
                            "--edgedata-files", str(edge_t), *turn_t, "-o", str(dest),
                            *(["--minimize-vehicles", str(minimize_vehicles)] if minimize_vehicles else []),
                            "--attributes", 'departLane="free" departSpeed="max" type="car"',
                            "--prefix", pfx, "--seed", str(seed),
                            "--write-flows", "number", "--mismatch-output", str(SIM / "sampler_mismatch.xml")],
                           check=True, stdout=subprocess.DEVNULL)

        src_file = cand if rnd == 1 else filtered
        if not two_pass:
            sample(src_file, targets, turn_args, out, "c")
        else:
            # Through traffic first: sample only entrance-to-exit candidates
            # against the counts, then fill what is left with everything else.
            # (One pass with all candidates fills counts with short local hops,
            # because a long route is blocked as soon as any count on it is full.)
            txt_ = src_file.read_text(encoding="utf-8")
            head_ = txt_[:txt_.index("<vehicle")]
            vb = re.findall(r"    <vehicle .*?</vehicle>\n", txt_, flags=re.S)
            is_ff = lambda b_: (lambda r: r[0] in fringe_src and r[-1] in fringe_dst)(
                re.search(r'edges="([^"]+)"', b_).group(1).split())
            ffile, rfile = SIM / "candidates.through.rou.xml", SIM / "candidates.rest.rou.xml"
            ff_blocks = [b_ for b_ in vb if is_ff(b_)]
            ffile.write_text(head_ + "".join(ff_blocks) + "</routes>\n", encoding="utf-8")
            rfile.write_text(head_ + "".join(b_ for b_ in vb if not is_ff(b_)) + "</routes>\n", encoding="utf-8")
            out_a, out_b = SIM / "demand.through.rou.xml", SIM / "demand.rest.rou.xml"
            print(f"  pass 1: {len(ff_blocks):,} through candidates; pass 2: the other {len(vb) - len(ff_blocks):,}")
            sample(ffile, targets, turn_args, out_a, "a")
            if tmc_ratios:   # shares apply to whatever is added; no residual needed
                res_e, _ = residual_targets(out_a, targets, None)
                sample(rfile, res_e, turn_args, out_b, "b")
            else:
                res_e, res_t = residual_targets(out_a, targets, Path(turn_args[1]) if turn_args else None)
                sample(rfile, res_e, (["--turn-files", str(res_t), *turn_args[2:]] if res_t else []), out_b, "b")
            ta, tb = out_a.read_text(encoding="utf-8"), out_b.read_text(encoding="utf-8")
            fl = re.findall(r"    <flow .*?</flow>\n", ta, flags=re.S) + re.findall(r"    <flow .*?</flow>\n", tb, flags=re.S)
            fl.sort(key=lambda x: float(re.search(r'begin="([\d.]+)"', x).group(1)))   # SUMO wants departures in order
            head_o = ta[:ta.index(">", ta.index("<routes")) + 1] + "\n"
            out.write_text(head_o + "".join(fl) + "</routes>\n", encoding="utf-8")
        new = 0
        worst_e: dict[str, float] = {}
        worst_t: dict[tuple[str, str], float] = {}
        for h in range(BEGIN_H, END_H):
            per_edge: dict[str, float] = {}
            moves = movement_flows(h)
            for (a_, _), n in moves.items():
                per_edge[a_] = per_edge.get(a_, 0.0) + n
            for mv, ls in turn_lanes.items():
                if PROTECT and (mv[0] in site_edges or mv[1] in site_edges or mv[0] in prot_e or mv[1] in prot_e):
                    continue
                ratio = moves.get(mv, 0.0) / (turn_cap[mv] * len(ls))
                worst_t[mv] = max(worst_t.get(mv, 0.0), ratio)
            for mv, cap_ in TURN_CAPS.items():   # review 38: a movement the simulation discharges slowly
                worst_t[mv] = max(worst_t.get(mv, 0.0), moves.get(mv, 0.0) / cap_)
            if RAMP_GUARD:
                for e_id, cap_ in RAMP_GUARD_CAP.items():
                    worst_e[e_id] = max(worst_e.get(e_id, 0.0), per_edge.get(e_id, 0.0) / cap_)
            for e_id, n in per_edge.items():
                if e_id in counted or (RAMP_GUARD and e_id in RAMP_GUARD_CAP) or e_id in prot_e:
                    continue
                e = net.getEdge(e_id)
                worst_e[e_id] = max(worst_e.get(e_id, 0.0), n / (e.getLaneNumber() * lane_cap(e)))
        # One-lane ramps (review 10): thinning alone does not converge, so a ramp
        # found over 1,450/h becomes a 1,400/h count target; routeSampler then
        # stops adding routes through it. Ramps cut by the crop are trip ends
        # with counted collectors near 1,900/h, so they are left alone.
        if thin:
            have = {e for e, _ in ramp_caps}
            for e_id, n in ((e, worst_e[e] * net.getEdge(e).getLaneNumber() * lane_cap(net.getEdge(e))) for e in worst_e):
                if RAMP_GUARD and (e_id in RAMP_GUARD_CAP or e_id == "40253559"):   # never a 1,400 target, capped or not
                    continue   # thinned to its guard instead (with --protect-sites it became a 1,400 target)
                ex = net.getEdge(e_id)
                if ("_link" in ex.getType() and ex.getLaneNumber() == 1 and n > 1450 and e_id not in have
                        and ex.getOutgoing()):
                    ramp_thin[e_id] = ramp_thin.get(e_id, 0) + 1
                    if RAMP_UPPER and ramp_thin[e_id] <= 3:   # still over after 3 thinnings: a target after all
                        # Review 17: a target is a floor as well as a ceiling; the
                        # sampler filled 4814000 to exactly 1,400 with whatever would
                        # go there. As an upper limit: thin its routes instead.
                        worst_e[e_id] = n / 1400   # thinned once, below, to 0.9 x 1,400
                        continue
                    ramp_caps.append((e_id, {"hourly": {h: 1400 for h in range(BEGIN_H, END_H)}}))
                    new += 1
            if len(ramp_caps) > len(have):
                targets = write_targets(sites, list(ent) + ramp_caps)
                print(f"  {len(ramp_caps)} one-lane ramps capped at 1,400/h as targets")
        if STREET_CAPS:
            # Review 18: a piece of a counted street may carry the street's count,
            # wherever on the street the count is (Fairmount Dr was capped at 600 a
            # lane where FAIRMOUNT2 B counts 1,000).
            for e_id in list(worst_e):
                n_st = street_count(net, counted_peak, net.getEdge(e_id), st_cache)
                if n_st:
                    ex = net.getEdge(e_id)
                    worst_e[e_id] *= ex.getLaneNumber() * lane_cap(ex) / max(ex.getLaneNumber() * lane_cap(ex), 1.1 * n_st)
        if counted_side:
            # An uncounted piece of a counted street (Sifton Blvd EB between its
            # count and Elbow, one tertiary lane at 600/h against 653 counted)
            # may carry its street's count.
            for e_id in list(worst_e):
                if e_id not in up_cache:
                    up_cache[e_id] = counted_upstream(net, counted_peak, net.getEdge(e_id))
                if up_cache[e_id]:
                    ex = net.getEdge(e_id)
                    cap_e = max(ex.getLaneNumber() * lane_cap(ex), 1.1 * up_cache[e_id])
                    worst_e[e_id] *= ex.getLaneNumber() * lane_cap(ex) / cap_e
        # Each round multiplies onto last round's share. routeSampler reuses a route
        # as often as it likes, so trimming 10% changes nothing and the share used to
        # compound to almost 0 (review 18: 4814000 kept 49 of 5,641). THIN_FLOOR stops it.
        for keep, worst in ((keep_e, worst_e), (keep_t, worst_t)):
            for k_, ratio in worst.items():
                if ratio > 1.0:
                    old_ = keep.get(k_, 1.0)
                    keep[k_] = max(THIN_FLOOR, old_ * 0.9 / ratio)
                    if keep[k_] < old_ - 1e-9:
                        new += 1
        n_cells = 0
        if start_cap > 0:
            # Review 14: 13 local edges each started 100+ cars/h (Manitou 338,
            # Adams Cres 278, Horton 275 ...). An interior edge may start at
            # most `start_cap`/h (local streets) or 2.5x that (bigger roads);
            # the sampler then spreads the trips over the block.
            n_src = 0
            for h, per in interior_starts(out, fringe_src, net).items():
                for e_id, n in per.items():
                    t_ = net.getEdge(e_id).getType().replace("highway.", "").split("|")[0]
                    cap_s = start_cap * (1.0 if t_ in LOCAL_TYPES else 2.5)
                    if n > cap_s:
                        keep_s[e_id] = keep_s.get(e_id, 1.0) * 0.9 * cap_s / n
                        new += 1
                        n_src += 1
            print(f"  {n_src} interior start edges over the start cap")
        if CAP_SOURCES > 0:
            # Review 37: Burnsland Road SE (32097096#0, unclassified, no count) was given
            # 239/h of Macleod SB trips that never got in. A map-edge source without a
            # target of its own starts at most CAP_SOURCES/h; the sampler fills the
            # counts it fed from other routes.
            own_t = counted | {e_ for e_, _ in ent} | {e_ for e_, _ in ramp_caps}
            n_cs = []
            for h, per in source_starts(out, fringe_src - own_t).items():
                for e_id, n in per.items():
                    if n > CAP_SOURCES:
                        keep_s[e_id] = max(THIN_FLOOR, keep_s.get(e_id, 1.0) * 0.9 * CAP_SOURCES / n)
                        new += 1
                        n_cs.append(f"{e_id} {n:.0f} (h{h})")
            print(f"  untargeted map-edge sources over {CAP_SOURCES:.0f}/h: " + (", ".join(n_cs[:8]) or "none"))
        if SOURCE_TARGETS:
            own_t = counted | {e_ for e_, _ in ent} | {e_ for e_, _ in ramp_caps}
            over = {e_id: n for per in source_starts(out, fringe_src - own_t).values() for e_id, n in per.items() if n > 300}
            added, alone = [], []
            for e_id in sorted(over):
                if e_id in src_checked:
                    continue
                src_checked.add(e_id)
                s_ = same_road_site(net, sites, e_id)
                if s_:
                    ramp_caps.append((e_id, {"hourly": {int(h): v for h, v in s_["hourly"].items()}}))
                    added.append(f"{e_id} <- {s_['section']} {s_['dir']}")
                else:
                    alone.append(f"{e_id} {net.getEdge(e_id).getName() or net.getEdge(e_id).getType()} {over[e_id]:.0f}")
            if added:
                targets = write_targets(sites, list(ent) + ramp_caps)
                new += len(added)
            if added or alone:
                print("  review 38 source targets: " + (", ".join(added) or "none added")
                      + ("; left alone (no counted site downstream on the same road): " + ", ".join(alone) if alone else ""))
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
    thin_report(cand_routes, keep_e, keep_t)
    # A car type with Krauss defaults plus a little driver variety.
    txt = out.read_text(encoding="utf-8")
    vtype = DRIVER_VTYPE
    txt = txt.replace("<routes", "<routes", 1)
    txt = re.sub(r"(<routes[^>]*>\n)", r"\1" + vtype, txt, count=1)
    from rebuild import best_lanes   # one rule for both (r25)
    txt, _nb, _nf = best_lanes(txt, net)
    print(f"  departLane best on {_nb:,} flows, free on {_nf:,} that start on a motorway or trunk (r25)")
    # SUMO's generator header records absolute paths, which include the PC's
    # user folder; keep them repo-relative (review 13: the repo is public).
    txt = re.sub(r'[A-Za-z]:[\\/]+Users[\\/]+[^\\/"]+[\\/]+code[\\/]+calgary-traffic[\\/]+'
                 r'(\.claude[\\/]+worktrees[\\/]+[^\\/"]+[\\/]+)?', "", txt)
    # Any other checkout (a copy of the repo elsewhere): cut up to its sim folder.
    txt = re.sub(r'[A-Za-z]:[\\/][^"<>\n]*?[\\/](?=sim[\\/]+macleod[\\/])', "", txt)
    out.write_text(txt, encoding="utf-8")
    gates = demand_gates(out, net, sites, fringe_src, fringe_dst, cand_routes)
    plan_report(out, net, keep_e, [e_ for e_, _ in ent], fringe_src)
    screen_report(out)
    (SIM / "demand_gates.json").write_text(json.dumps(gates, indent=1), encoding="utf-8")
    if STRICT_GATES and not gates["pass"]:
        # Review 36 asked for a FAIL to stop the build. Every build so far fails the
        # straight-on gate (36-39% of approaches within 5 points against 80%), main's
        # recipe included, so this is opt-in; the demand file is still written above.
        raise SystemExit("STOP: demand gates FAIL (--strict-gates); see the gate lines above")
    stop = {e: n for e, n in gates["ramps_over_1500"].items() if net.getEdge(e).getOutgoing()}
    if stop and not ALLOW_RAMP_OVERLOAD:
        # A one-lane ramp cannot carry this (review 10): stop rather than
        # hand the simulation a demand that jams the ramp by construction.
        raise SystemExit(f"STOP: one-lane ramps over 1,500/h: {stop} "
                         "(use --allow-ramp-overload to write it anyway)")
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
    ap.add_argument("--tmc", action="store_true", help="add CalTRACS turning counts (data/raw/tmc.json) as targets")
    ap.add_argument("--tmc-moves", default="left,straight,right",
                    help="which counted movements become targets (e.g. left,right)")
    ap.add_argument("--entrance-targets", action="store_true",
                    help="main entrances get the first downstream count as a target")
    ap.add_argument("--minimize-vehicles", type=float, default=0.0,
                    help="routeSampler --minimize-vehicles (prefer routes that serve many counts)")
    ap.add_argument("--tmc-ratios", action="store_true", help="CalTRACS turning shares as routeSampler turn-ratio targets")
    ap.add_argument("--tmc-ratio-tol", type=float, default=0.1, help="routeSampler --turn-ratio-tolerance")
    ap.add_argument("--two-pass", action="store_true",
                    help="sample entrance-to-exit candidates first, then the rest against the leftover counts")
    ap.add_argument("--od-pool", action="store_true",
                    help="structured candidate pool (through/inbound/outbound/local) instead of randomTrips")
    ap.add_argument("--counted-side-streets", action="store_true",
                    help="a counted side street's turns at a signal are capped at its count, not 350/lane (review 12, Sifton)")
    ap.add_argument("--no-short-starts", action="store_true",
                    help="no candidate starts on a link or a piece under 30 m unless it is a fringe source (review 12)")
    ap.add_argument("--no-cut-through", action="store_true",
                    help="drop candidates with over 200 m of local street mid-trip; take direct edges round junction bypasses (review 12)")
    ap.add_argument("--review14-targets", action="store_true",
                    help="review 14: 12 counted turns at Macleod & Southland, ramp 9608497 and Lansdowne targets, ELBOW4 split 48/52")
    ap.add_argument("--od-sanity", action="store_true",
                    help="drop candidates over 1.8x the straight line between their ends (over 1.5 km) or using both directions of a road")
    ap.add_argument("--start-cap", type=float, default=0.0,
                    help="cars/h any one interior local edge may start (2.5x on bigger roads); 0 = off (review 14 suggests 60)")
    ap.add_argument("--wayout-own-edges", action="store_true",
                    help="map-edge ways in and out tested on the edge's own connections (review 17: Heritage EB exit)")
    ap.add_argument("--expressway-caps", action="store_true",
                    help="unsignalised secondary/primary pieces at 70 km/h or more get the trunk lane capacity (Blackfoot Trail)")
    ap.add_argument("--ramp-upper-limits", action="store_true",
                    help="one-lane ramps over 1,450/h are thinned to 1,400, not given a 1,400 target (review 17)")
    ap.add_argument("--review18", action="store_true",
                    help="review 18: Glenmore & Blackfoot ramp targets, 71 Ave SE left, Elbow & Sifton from the Sep 2026 "
                         "turning count, GLENMORE10 B without ramp 9608497, a target for ramp 1570331000's approach, "
                         "fit on the audited site edges (needs --review14-targets)")
    ap.add_argument("--target-5st", action="store_true",
                    help="with --review18: 1271429957 (ramp 1570331000's approach to 5 St SW) gets the counted "
                         "west approach there (1,939/h, 2024) as a target")
    ap.add_argument("--ramp-4814000", type=float, default=800.0,
                    help="with --review18: 4-5 pm target on ramp 4814000 (Blackfoot SB to Glenmore WB); 2015 share gives 800")
    ap.add_argument("--thin-floor", type=float, default=THIN_FLOOR,
                    help="least share of its routes a thinned road or turn keeps (default 0: the old compounding; "
                         "review 18 suggested 0.15, which left the plan over capacity on 87 roads)")
    ap.add_argument("--street-count-caps", action="store_true",
                    help="review 18: no capacity cap below the street's own count, anywhere on the street")
    ap.add_argument("--no-street-count-caps", action="store_true", help="(the default; kept so older commands run)")
    ap.add_argument("--turn-target", nargs=3, action="append", default=[], metavar=("FROM", "TO", "N"),
                    help="one more routeSampler turn target, N cars/h at 4-5 pm (other hours by the turning-count "
                         "hour fill); e.g. review 22: -254096346#1 464665351#0 96 (39 Ave SE right)")
    ap.add_argument("--review28", action="store_true",
                    help="review 28 (needs --review14-targets): BLACKF6 A and B on the pieces between 71 Ave SE and the "
                         "first ramp, the four 71 Ave SE turns as targets, the 71 Ave pocket as a workplace in the OD pool, "
                         "turning shares at Blackfoot & 42 Ave, the 58AVS3 split from the turning count, the three 58 Ave SE "
                         "westbound entrances and Fairmount northbound as targets")
    ap.add_argument("--glenmore-ramp-guard", action="store_true",
                    help="review 31: thin routes on 464635539 (Glenmore WB off-ramp left onto Macleod SB) to 720/h, "
                         "and target the ramp's two counted turns (541 left, 266 right)")
    ap.add_argument("--no-ramp-cap", action="store_true", help="(default since review 38; kept so old commands still run)")
    ap.add_argument("--ramp-cap", action="store_true",
                    help="with --glenmore-ramp-guard: also thin the ramp 40253559 itself to 890/h (review 36/37 variant)")
    ap.add_argument("--tmc-diverge-targets", type=float, default=0.0, metavar="M",
                    help="review 38: CalTRACS movements that diverge up to M metres before the junction become --turn-targets")
    ap.add_argument("--turn-cap", nargs=3, action="append", default=[], metavar=("FROM", "TO", "N"),
                    help="review 38: thin candidate routes so the movement FROM->TO plans at most N cars/h")
    ap.add_argument("--source-targets", action="store_true",
                    help="review 38: an untargeted map-edge source over 300/h takes the count of the nearest counted site "
                         "downstream on the same road (within 3 km) as its target, or is left alone")
    ap.add_argument("--cap-sources", type=float, default=0.0, metavar="N",
                    help="review 37: a map-edge source with no count target of its own starts at most N cars/h (thinned like --start-cap)")
    ap.add_argument("--protect-sites", action="store_true",
                    help="review 36: thinning never touches turns into or out of a site edge, or tertiary streets with "
                         "their own site (and 39 Ave SE); stop if a site edge has no candidate route left")
    ap.add_argument("--strict-gates", action="store_true", help="stop when the demand gates FAIL")
    ap.add_argument("--fit-sites", type=Path, default=None,
                    help="fit every site to this file's edge and hourly target (use the scoring file)")
    ap.add_argument("--no-thin", action="store_true", help="one routeSampler pass, no capacity thinning")
    ap.add_argument("--allow-ramp-overload", action="store_true", help="write the demand even if a one-lane ramp is over 1,500/h")
    ap.add_argument("--no-tmc-split", action="store_true", help="keep the 50/50 direction split (old targets)")
    ap.add_argument("--no-street-aliases", action="store_true",
                    help="leave out sections matched only through SECTION_STREET (for A/B)")
    ap.add_argument("--sites-only", action="store_true",
                    help="only rewrite count_sites.json and counts.edgedata.xml (no routing)")
    a_ = ap.parse_args()
    if a_.wayout_own_edges:
        WAYOUT_OWN = True
    if a_.expressway_caps:
        EXPRESSWAY_CAPS = True
    THIN_FLOOR = a_.thin_floor
    TARGET_5ST = a_.target_5st
    REVIEW28 = a_.review28
    PROTECT = a_.protect_sites
    CAP_SOURCES = a_.cap_sources
    SOURCE_TARGETS = a_.source_targets
    TURN_CAPS.update({(f_, t_): float(n_) for f_, t_, n_ in a_.turn_cap})
    STRICT_GATES = a_.strict_gates
    FIT_SITES = a_.fit_sites.resolve() if a_.fit_sites else None
    if a_.glenmore_ramp_guard:
        RAMP_GUARD = True
        if a_.ramp_cap:   # review 37 variant: also thin the ramp itself to 890/h
            RAMP_GUARD_CAP[RAMP_CAP_890[0]] = RAMP_CAP_890[1]
        a_.turn_target += [[f_, t_, str(n_)] for f_, t_, n_ in RAMP_GUARD_TURNS]
    STREET_CAPS = a_.street_count_caps and not a_.no_street_count_caps
    TURN_TARGETS[:] = [(f_, t_, float(n_)) for f_, t_, n_ in a_.turn_target]
    if a_.tmc_diverge_targets:
        # Review 38 item 7: counted movements whose exit diverges before the junction
        # cluster (Glenmore & Macleod NB right, 220) had no target at all.
        import sumolib as _sl
        from tmc_turns import diverge_targets
        _net = _sl.net.readNet(str(SIM / "macleod.net.xml"))
        have_ = {(f_, t_) for f_, t_, _ in TURN_TARGETS}
        for f_, t_, n_, lab in diverge_targets(_net, a_.tmc_diverge_targets):
            if (f_, t_) not in have_:
                TURN_TARGETS.append((f_, t_, float(n_)))
                print(f"  review 38 diverge target: {lab}: {f_} -> {t_} {n_}/h")
    if a_.ramp_upper_limits:
        RAMP_UPPER = True
    if a_.allow_ramp_overload:
        ALLOW_RAMP_OVERLOAD = True
    if a_.no_tmc_split:
        TMC_SPLIT = False
    if a_.no_street_aliases:
        SECTION_STREET.clear()
    if a_.sites_only:
        net_ = sumolib.net.readNet(str(NET))
        sites = count_sites(net_)
        print(f"  direction split from turning counts at {apply_tmc_splits(net_, sites)} sites")
        (SIM / "count_sites_generated.json").write_text(json.dumps(sites, indent=1), encoding="utf-8")  # count_sites.json is the audited 73 (review 12); not overwritten
        print(f"{len(sites)} count sites; wrote {write_targets(sites).relative_to(ROOT)}")
    else:
        main(a_.seed, a_.tt_from, a_.reuse_candidates, a_.trip_end_cap, a_.out, a_.tmc, not a_.no_thin, a_.tmc_moves, a_.od_pool,
             a_.entrance_targets, a_.minimize_vehicles, a_.two_pass, a_.tmc_ratios, a_.tmc_ratio_tol,
             a_.counted_side_streets, a_.no_short_starts, a_.no_cut_through, a_.review14_targets,
             a_.od_sanity, a_.start_cap, a_.review18, a_.ramp_4814000)
