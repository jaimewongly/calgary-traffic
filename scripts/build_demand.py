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

# City section-name prefix -> start of the street name in OpenStreetMap
PREFIX = {"MACLEOD": "Macleod", "ELBOW": "Elbow", "HERITAGE": "Heritage", "SOUTHL": "Southland",
          "GLENMORE": "Glenmore", "BLACKF": "Blackfoot", "SIFTON": "Sifton", "FAIRMOUNT": "Fairmount"}


def street_for(section: str) -> str | None:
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
        xy = inside[len(inside) // 2]
        sec_bearing = bearing(inside[max(0, len(inside) // 2 - 1)], inside[min(len(inside) - 1, len(inside) // 2 + 1)])
        cands = []
        for e in edges:
            if not e.getName().lower().startswith(road.lower()) or "link" in e.getType():
                continue
            d, b = point_on_edge(net, e, xy)
            if d < MATCH_M and e.getLength() > 20:
                diff = abs((b - sec_bearing + 180) % 360 - 180)
                cands.append((d, "A" if diff < 45 else "B" if diff > 135 else None, e))
        # A count is on the main carriageway: when a freeway and its frontage
        # road share a name, keep only the highest road class.
        rank = lambda e: next((i for i, t in enumerate(("motorway", "trunk", "primary", "secondary", "tertiary"))
                               if e.getType().startswith("highway." + t)), 9)
        if cands:
            top = min(rank(e) for _, _, e in cands)
            cands = [c for c in cands if rank(c[2]) == top]
        per_dir = {}
        for d, side, e in sorted(cands, key=lambda c: c[0]):
            if side and side not in per_dir:
                per_dir[side] = e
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
                          "hourly": {h: round(adwt * shares[key][h]) for h in range(BEGIN_H, END_H)}})
    return sites


def write_targets(sites: list[dict], guards: dict[str, float] | None = None) -> Path:
    """Count targets, plus capacity guards (ceilings on uncounted edges, not data)."""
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
        for e, v in (guards or {}).items():
            if e not in seen:
                lines.append(f'    <edge id="{e}" entered="{round(v)}"/>')
        lines.append("  </interval>")
    lines.append("</data>")
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# Where trips start and end. Most traffic enters and leaves on the big roads at
# the edge of the study area; a smaller share starts or ends inside (homes,
# Chinook Centre, offices). Weights per edge, by road type.
FRINGE_W = {"motorway": 60, "trunk": 40, "primary": 25, "secondary": 12, "tertiary": 2.5,
            "unclassified": 0.8, "residential": 0.4, "service": 0.1}
INTERIOR_W = {"primary": 0.05, "secondary": 0.05, "tertiary": 0.05, "unclassified": 0.04,
              "residential": 0.03, "service": 0.06}


def write_weights(net) -> str:
    def kind(e):
        t = e.getType().replace("highway.", "").split("|")[0]
        return t.replace("_link", "") if "_link" in t else t

    src, dst = [], []
    for e in net.getEdges():
        if e.getFunction() == "internal" or not e.allows("passenger"):
            continue
        k = kind(e)
        if "_link" in e.getType():
            continue  # ramps are not trip ends
        rev = {x.getID() for x in e.getFromNode().getIncoming() if x.getFromNode() == e.getToNode()}
        is_source = all(x.getID() in rev for x in e.getFromNode().getIncoming())
        rev2 = {x.getID() for x in e.getToNode().getOutgoing() if x.getToNode() == e.getFromNode()}
        is_sink = all(x.getID() in rev2 for x in e.getToNode().getOutgoing())
        w_in = INTERIOR_W.get(k, 0.02)
        src.append((e.getID(), FRINGE_W.get(k, 0.5) if is_source else w_in))
        dst.append((e.getID(), FRINGE_W.get(k, 0.5) if is_sink else w_in))
    prefix = SIM / "weights"
    for suffix, rows in (("src", src), ("dst", dst)):
        body = "\n".join(f'    <edge id="{i}" value="{w}"/>' for i, w in rows)
        Path(f"{prefix}.{suffix}.xml").write_text(
            f'<edgedata>\n  <interval begin="0" end="86400">\n{body}\n  </interval>\n</edgedata>\n', encoding="utf-8")
    return str(prefix)


def main(seed: int = 42) -> None:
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
    print("Candidate routes (random trips, routed)...")
    subprocess.run([sys.executable, str(TOOLS / "randomTrips.py"), "-n", str(NET),
                    "-r", str(cand), "-o", str(SIM / "candidates.trips.xml"),
                    "-b", str(BEGIN_H * 3600), "-e", str(END_H * 3600), "-p", "0.15",
                    "--weights-prefix", write_weights(net), "--min-distance", "1200", "--seed", str(seed),
                    "--validate", "--remove-loops", "--duarouter-weights.priority-factor", "3"],
                   check=True, stdout=subprocess.DEVNULL)

    # Sample, then cap uncounted edges the sampler overloaded, and sample again.
    # The sampler likes routes that hit many counts at once (e.g. Glenmore ->
    # ramp -> Blackfoot), and nothing limits edges without counts.
    sys.path.insert(0, str(ROOT / "scripts"))
    from estimate_timings import movement_flows
    out = SIM / "demand.rou.xml"
    counted = {s_["edge"] for s_ in sites}
    guards: dict[str, float] = {}
    turn_guards: dict[tuple[str, str], float] = {}
    turns_file = SIM / "turn_guards.xml"
    # Turning movements at signals: (in, out) -> lanes serving it, for left/right/U turns
    turn_lanes: dict[tuple[str, str], set] = {}
    for tls in net.getTrafficLights():
        for lin, lout, _ in tls.getConnections():
            ein, eout = lin.getEdge(), lout.getEdge()
            conns = ein.getConnections(eout)
            if conns and conns[0].getDirection() in ("l", "L", "r", "R", "t"):
                turn_lanes.setdefault((ein.getID(), eout.getID()), set()).add(lin.getID())

    def write_turns() -> None:
        lines = ["<data>"]
        for h in range(BEGIN_H, END_H):
            lines.append(f'  <interval begin="{h * 3600}" end="{(h + 1) * 3600}">')
            lines += [f'    <edgeRelation from="{a_}" to="{b_}" count="{round(v)}"/>' for (a_, b_), v in turn_guards.items()]
            lines.append("  </interval>")
        lines.append("</data>")
        turns_file.write_text("\n".join(lines), encoding="utf-8")

    for rnd in range(1, 6):
        print(f"routeSampler round {rnd}: picking routes to match the counts"
              + (f" ({len(guards)} road + {len(turn_guards)} turn guards)" if guards or turn_guards else "") + "...")
        subprocess.run([sys.executable, str(TOOLS / "routeSampler.py"), "-r", str(cand),
                        "--edgedata-files", str(targets), "-o", str(out),
                        *(["--turn-files", str(turns_file)] if turn_guards else []),
                        "--attributes", 'departLane="best" departSpeed="max" type="car"',
                        "--prefix", "c", "--seed", str(seed),
                        "--write-flows", "number", "--mismatch-output", str(SIM / "sampler_mismatch.xml")],
                       check=True, stdout=subprocess.DEVNULL)
        new = 0
        for h in range(BEGIN_H + 1, END_H):
            per_edge: dict[str, float] = {}
            moves = movement_flows(h)
            for (a_, _), n in moves.items():
                per_edge[a_] = per_edge.get(a_, 0.0) + n
            for mv, ls in turn_lanes.items():
                n = moves.get(mv, 0.0)
                if n > 600 * len(ls) and (mv not in turn_guards or n > turn_guards[mv] * 1.2):
                    turn_guards[mv] = 450 * len(ls)
                    new += 1
            for e_id, n in per_edge.items():
                if e_id in counted:
                    continue
                e = net.getEdge(e_id)
                cap = e.getLaneNumber() * (2000 if "motorway" in e.getType() else 1800)
                if n > 0.85 * cap and (e_id not in guards or n > guards[e_id] * 1.2):
                    guards[e_id] = min(guards.get(e_id, 1e9), 0.6 * cap)
                    new += 1
        if not new:
            break
        targets = write_targets(sites, guards)
        write_turns()
    (SIM / "capacity_guards.json").write_text(json.dumps(
        {"edges": guards, "turns": {f"{a_} -> {b_}": v for (a_, b_), v in turn_guards.items()}}, indent=1), encoding="utf-8")
    print(f"  final sample: {len(guards)} road and {len(turn_guards)} turn capacity guards")
    # A car type with Krauss defaults plus a little driver variety.
    txt = out.read_text(encoding="utf-8")
    vtype = ('    <vType id="car" accel="2.6" decel="4.5" sigma="0.5" length="5" minGap="2.5" '
             'speedFactor="normc(1,0.1,0.8,1.2)" lcStrategic="1" lcCooperative="1" lcSpeedGain="0.5" lcKeepRight="0" lcAssertive="1.5" jmIgnoreFoeProb="0" jmDriveAfterRedTime="-1"/>\n')
    txt = txt.replace("<routes", "<routes", 1)
    txt = re.sub(r"(<routes[^>]*>\n)", r"\1" + vtype, txt, count=1)
    out.write_text(txt, encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
