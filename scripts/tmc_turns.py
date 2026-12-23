"""Turn the City's CalTRACS turning-movement counts into routeSampler turn targets.

Each count location (data/raw/tmc.json, from scripts/fetch_tmc.py) is matched to
the SUMO junction(s) within MATCH_M of its point. Roads into and out of that
junction cluster are given a compass leg by where they meet it (north, east,
south, west). A counted movement, e.g. "north_left" (cars arriving from the
north leg and turning left, so leaving on the east leg), becomes an
edgeRelation from the approach edge to the exit edge, if SUMO's connections
link them within the cluster.

Skipped, and reported: locations with no junction nearby, legs that don't
exist in the network, legs with two roads (e.g. a slip lane next to the main
approach: the count can't be split between them), and movements SUMO has no
path for.

Run:  .venv/Scripts/python scripts/tmc_turns.py      (writes sim/macleod/turns.xml, prints a report)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
TMC = ROOT / "data" / "raw" / "tmc.json"
MATCH_M = 45          # junction cluster: nodes this close to the count point
MAX_GAP = 3           # edges allowed inside the cluster between approach and exit
LEGS = ("north", "east", "south", "west")
# from leg -> {movement: exit leg}
TURN_TO = {"north": {"left": "east", "straight": "south", "right": "west"},
           "south": {"left": "west", "straight": "north", "right": "east"},
           "east": {"left": "south", "straight": "west", "right": "north"},
           "west": {"left": "north", "straight": "east", "right": "south"}}


def leg_of(cx: float, cy: float, x: float, y: float) -> str:
    ang = math.degrees(math.atan2(x - cx, y - cy)) % 360   # compass bearing from the centre
    return LEGS[int(((ang + 45) % 360) // 90)]


def drivable(e) -> bool:
    return e.getFunction() != "internal" and e.allows("passenger")


def path_within(net, a, b, inside: set) -> bool:
    """b reachable from a through at most MAX_GAP edges that stay in the cluster."""
    frontier = [(a, 0)]
    seen = {a.getID()}
    while frontier:
        e, k = frontier.pop()
        for nxt in e.getOutgoing():
            if nxt is b:
                return True
            if k < MAX_GAP and nxt.getID() not in seen and nxt.getFromNode().getID() in inside \
                    and nxt.getToNode().getID() in inside:
                seen.add(nxt.getID())
                frontier.append((nxt, k + 1))
    return False


def match(net, loc: dict) -> tuple[dict, list[str]]:
    """{(leg, movement): (from_edge, to_edge)} and notes on what didn't match."""
    x, y = net.convertLonLat2XY(loc["lon"], loc["lat"])
    nodes = [n for n in net.getNodes() if math.dist(n.getCoord(), (x, y)) < MATCH_M]
    if not nodes:
        return {}, ["no junction within %d m" % MATCH_M]
    inside = {n.getID() for n in nodes}
    cx = sum(n.getCoord()[0] for n in nodes) / len(nodes)
    cy = sum(n.getCoord()[1] for n in nodes) / len(nodes)
    ins: dict[str, list] = {}
    outs: dict[str, list] = {}
    for n in nodes:
        for e in n.getIncoming():
            if drivable(e) and e.getFromNode().getID() not in inside:
                ins.setdefault(leg_of(cx, cy, *e.getShape()[-min(2, len(e.getShape()))]), []).append(e)
        for e in n.getOutgoing():
            if drivable(e) and e.getToNode().getID() not in inside:
                outs.setdefault(leg_of(cx, cy, *e.getShape()[min(1, len(e.getShape()) - 1)]), []).append(e)
    rel, notes = {}, []
    for leg, moves in TURN_TO.items():
        for mv, to_leg in moves.items():
            a_list, b_list = ins.get(leg, []), outs.get(to_leg, [])
            pairs = [(a, b) for a in a_list for b in b_list if path_within(net, a, b, inside)]
            if len(pairs) == 1:
                rel[(leg, mv)] = (pairs[0][0].getID(), pairs[0][1].getID())
            elif len(pairs) > 1:
                # Usually the main carriageway beside a slip lane, frontage road or
                # driveway: take the pair with the most lanes (the road the count
                # stands on), if that is unambiguous.
                size = lambda pr: (pr[0].getPriority() + pr[1].getPriority(), pr[0].getLaneNumber() + pr[1].getLaneNumber())
                pairs.sort(key=size, reverse=True)
                if size(pairs[0]) > size(pairs[1]):
                    rel[(leg, mv)] = (pairs[0][0].getID(), pairs[0][1].getID())
                else:
                    notes.append(f"{leg}_{mv}: {len(pairs)} equal edge pairs, skipped")
    return rel, notes


def turn_targets(net, hours=(15, 16, 17), min_total: int = 100, verbose: bool = False,
                 moves=("left", "straight", "right")) -> tuple[dict, list]:
    """{hour: {(from, to): count}} and a per-location report."""
    locs = json.loads(TMC.read_text(encoding="utf-8")) if TMC.exists() else []
    out: dict[int, dict] = {h: {} for h in hours}
    report = []
    for loc in locs:
        if sum(loc["h16"].values()) < min_total:
            continue
        rel, notes = match(net, loc)
        used = 0
        for (leg, mv), pair in rel.items():
            if mv not in moves:
                continue
            for h in hours:
                c = (loc.get(f"h{h}") or {}).get(f"{leg}_{mv}")
                if c is None:
                    continue
                if pair in out[h]:
                    notes.append(f"{leg}_{mv}: edge pair already used by another count")
                    continue
                out[h][pair] = c
            used += 1
        report.append({"name": loc["name"], "date": loc["date"], "movements": used, "notes": notes})
        if verbose:
            print(f"{loc['name'][:40]:40} {loc['date']}  {used:2d} movements  {'; '.join(notes)[:120]}")
    return out, report


def write_turns(net, path: Path = SIM / "turns.xml", moves=("left", "straight", "right")) -> Path:
    targets, _ = turn_targets(net, moves=moves)
    lines = ["<data>"]
    for h, rel in targets.items():
        lines.append(f'  <interval id="t{h}" begin="{h * 3600}" end="{(h + 1) * 3600}">')
        for (a, b), c in sorted(rel.items()):
            lines.append(f'    <edgeRelation from="{a}" to="{b}" count="{c}"/>')
        lines.append("  </interval>")
    lines.append("</data>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    import sumolib
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    t, rep = turn_targets(net, verbose=True)
    print(f"{sum(r['movements'] > 0 for r in rep)} of {len(rep)} locations matched; "
          f"{len(t[16])} movement targets at 4-5 pm, {sum(t[16].values()):,} cars")
    print("wrote", write_turns(net).relative_to(ROOT))
