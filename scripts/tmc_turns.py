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

# Count audit (review 7, plan/count-audit.md appendix): 14 turning counts to drop
# (COVID, long-weekend Fridays, construction, an incident, a closed leg). The
# 2015 Glenmore & Blackfoot count is kept for shares only (no newer one exists).
EXCLUDE = {
    ("39 AV SE & MACLEOD TR S", "2024-08-02"), ("58 AV SW & ELBOW DR SW", "2019-06-28"),
    ("ELBOW DR SW & SIFTON BV SW", "2026-09-04"), ("69 AV SW & ELBOW DR SW", "2018-06-19"),
    ("ELBOW DR SW & MADISON AV SW", "2026-06-25"), ("51 AV SW & ELBOW DR SW", "2021-03-16"),
    ("HERITAGE MEADOWS WY SE", "2018-07-23"), ("58 AV SE & 9 ST SE", "2021-03-16"),
    ("39 AV SE & MANCHESTER RD SE", "2025-08-29"), ("4A ST SW & 50 AV SW", "2021-03-16"),
    ("WILLOW PARK DR SE & WILLOWBURN", "2020-11-04"), ("1A ST SW & 55 AV SW", "2026-06-29"),
    ("46 AV SW & STANLEY RD SW", "2025-10-10"),
}
SHARES_ONLY = {("GLENMORE TR SE & BLACKFOOT TR SE", "2015-08-12")}


def excluded(loc: dict, shares_ok: bool = False) -> bool:
    name, date = loc["name"].upper(), loc["date"][:10]
    keys = EXCLUDE if shares_ok else EXCLUDE | SHARES_ONLY
    return any(name.startswith(n) and date == d for n, d in keys)


def load_locs(shares_ok: bool = False) -> list[dict]:
    locs = json.loads(TMC.read_text(encoding="utf-8")) if TMC.exists() else []
    return [l for l in locs if not excluded(l, shares_ok)]
MATCH_M = 45          # junction cluster: nodes this close to the count point
MAX_GAP = 3           # edges allowed inside the cluster between approach and exit
# Review 38 item 7: a movement whose exit leaves the approach before the cluster
# (Glenmore & Macleod: the NB right to the EB Glenmore ramp diverges at node
# 485359375, upstream of the SPUI) found no pair and was dropped, so the fit had
# no target on it (count 220, model 626-792). With DIVERGE_M > 0 such a movement
# is matched at a diverge up to DIVERGE_M upstream of the approach edge.
# Off by default; TMC_DIVERGE_M=150 switches it on (also inside rebuild.py).
import os as _os
DIVERGE_M = float(_os.environ.get("TMC_DIVERGE_M", "0") or 0)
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


def heading(e) -> float:
    sh = e.getShape()
    (x0, y0), (x1, y1) = sh[0], sh[-1]
    return math.degrees(math.atan2(x1 - x0, y1 - y0)) % 360


def turn_ok(a, b, mv: str) -> bool:
    """Does going from edge a to edge b make the counted movement? (Compass legs
    mislabel skewed or split junctions: review 4 found 47 such pairs.)
    Straight: under 45 degrees of heading change; left/right: 45-150 on that side."""
    d = (heading(b) - heading(a) + 180) % 360 - 180      # + = clockwise = right
    if mv == "straight":
        return abs(d) < 45
    if mv == "right":
        return 45 <= d <= 150
    return -150 <= d <= -45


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
            bad = [pr for pr in pairs if not turn_ok(pr[0], pr[1], mv)]
            if bad:
                notes.append(f"{leg}_{mv}: {len(bad)} pair(s) turn the wrong way, dropped")
            pairs = [pr for pr in pairs if turn_ok(pr[0], pr[1], mv)]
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
    # Right-turn slips that leave the approach before the junction (main 8cb86f6):
    # the right and the straight share the edge upstream of the diverge.
    for (name, leg), (up, right_to) in SLIP_RIGHTS.items():
        if loc["name"].upper().startswith(name):
            st = rel.get((leg, "straight"))
            if st:   # every movement that used the old stop-line edge now starts upstream
                for mv in ("left", "straight"):
                    if rel.get((leg, mv)) and rel[(leg, mv)][0] == st[0]:
                        rel[(leg, mv)] = (up, rel[(leg, mv)][1])
            rel[(leg, "right")] = (up, right_to)
            notes.append(f"{leg}_right: slip from {up}")
    if DIVERGE_M > 0:
        for leg, moves in TURN_TO.items():
            known = [rel[(leg, m)][0] for m in moves if (leg, m) in rel]
            if not known:
                continue
            for mv in ("left", "right"):
                if (leg, mv) in rel:
                    continue
                hit = upstream_diverge(net, net.getEdge(known[0]), mv, inside)
                if hit:
                    rel[(leg, mv)] = hit
                    notes.append(f"{leg}_{mv}: diverges upstream, {hit[0]} -> {hit[1]} (review 38)")
    return rel, notes


def upstream_diverge(net, a, mv: str, inside: set):
    """Walk upstream from approach edge `a` along a single-predecessor chain for up
    to DIVERGE_M; the first edge leaving the chain that makes movement `mv` gives
    (edge before the diverge, diverging edge)."""
    e, dist = a, 0.0
    while dist <= DIVERGE_M:
        ins_ = [x for x in e.getFromNode().getIncoming() if drivable(x)]
        if len(ins_) != 1:
            return None
        up = ins_[0]
        for b in up.getOutgoing():
            if b is e or not drivable(b) or b.getToNode().getID() in inside or "_link" not in b.getType():
                continue
            d = (heading(b) - heading(up) + 180) % 360 - 180
            # a ramp diverge bends off gently: 15-150 degrees on the movement's side
            if (mv == "right" and 15 <= d <= 150) or (mv == "left" and -150 <= d <= -15):
                return up.getID(), b.getID()
        dist += up.getLength()
        e = up
    return None


def diverge_targets(net, diverge_m: float = 150.0, min_total: int = 100) -> list[tuple[str, str, int, str]]:
    """Review 38: (from, to, 4-5 pm count, label) for every counted movement that only
    matches at an upstream diverge (see DIVERGE_M)."""
    global DIVERGE_M
    old, DIVERGE_M = DIVERGE_M, diverge_m
    try:
        out = []
        for loc in load_locs():
            if sum(loc["h16"].values()) < min_total:
                continue
            rel, notes = match(net, loc)
            for n in notes:
                if "review 38" in n:
                    key = n.split(":")[0]
                    leg, mv = key.split("_")
                    c = loc["h16"].get(key)
                    if c:
                        out.append((*rel[(leg, mv)], int(c), f"{loc['name'].title()} {loc['date'][:10]} {key}"))
        return out
    finally:
        DIVERGE_M = old


SLIP_RIGHTS = {
    ("BLACKFOOT TR SE & 58 AV SE", "west"): ("1338653385", "453229261"),
    ("BLACKFOOT TR SE & MANHATTAN RD SE", "west"): ("251569763-AddedOffRampEdge", "460544407#0-AddedOnRampEdge"),
}


# Most CalTRACS studies are 6-hour counts that start at 4 pm, so 3-4 pm is often
# missing. Fill it from 4-5 pm by the median ratio at the 19 junctions with both
# (review 4); same for 5-6 pm.
HOUR_FILL = {15: 0.92, 17: 0.89}


def hour_counts(loc: dict, h: int) -> dict | None:
    if loc.get(f"h{h}"):
        return loc[f"h{h}"]
    if h in HOUR_FILL and loc.get("h16"):
        return {k: round(v * HOUR_FILL[h]) for k, v in loc["h16"].items()}
    return None


def turn_targets(net, hours=(15, 16, 17), min_total: int = 100, verbose: bool = False,
                 moves=("left", "straight", "right")) -> tuple[dict, list]:
    """{hour: {(from, to): count}} and a per-location report."""
    locs = load_locs()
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
                c = (hour_counts(loc, h) or {}).get(f"{leg}_{mv}")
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


def turn_ratios(net, hours=(15, 16, 17)) -> dict:
    """{hour: {(from, to): share of the approach}} for every matched movement whose
    approach has all its counted movements matched (so the shares are honest)."""
    locs = load_locs(shares_ok=True)
    out: dict[int, dict] = {h: {} for h in hours}
    for loc in locs:
        if sum(loc["h16"].values()) < 100:
            continue
        rel, _ = match(net, loc)
        for leg in LEGS:
            mvs = {mv: rel.get((leg, mv)) for mv in TURN_TO[leg]}
            for h in hours:
                hc = hour_counts(loc, h)
                if not hc:
                    continue
                tot = sum(hc[f"{leg}_{mv}"] for mv in mvs)
                if tot < 20:
                    continue
                # every movement with traffic must be matched, else the shares are off
                if any(hc[f"{leg}_{mv}"] > 0.03 * tot and pr is None for mv, pr in mvs.items()):
                    continue
                # a share is of the cars on the from-edge, so share within the
                # movements that leave from the same edge (slips, split approaches)
                for mv, pr in mvs.items():
                    if pr and pr not in out[h]:
                        grp = sum(hc[f"{leg}_{m}"] for m, q in mvs.items() if q and q[0] == pr[0])
                        if grp > 0:
                            out[h][pr] = hc[f"{leg}_{mv}"] / grp
    return out


def write_turn_ratios(net, path: Path = SIM / "turn_ratios.xml") -> Path:
    r = turn_ratios(net)
    lines = ["<data>"]
    for h, rel in r.items():
        lines.append(f'  <interval id="r{h}" begin="{h * 3600}" end="{(h + 1) * 3600}">')
        for (a, b), p in sorted(rel.items()):
            lines.append(f'    <edgeRelation from="{a}" to="{b}" probability="{p:.4f}"/>')
        lines.append("  </interval>")
    lines.append("</data>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def straight_shares(net, demand_flows: list, roads=("MACLEOD", "BLACKFOOT", "HERITAGE", "SOUTHLAND"),
                    hour: int = 16) -> list[dict]:
    """Planned vs counted straight-on share of each approach along the main roads
    (review 4's replacement for the through-share gate). demand_flows: [(cars, edges)]."""
    locs = load_locs(shares_ok=True)
    rows = []
    for loc in locs:
        if not any(r in loc["name"].upper() for r in roads):
            continue
        rel, _ = match(net, loc)
        for leg in LEGS:
            st = rel.get((leg, "straight"))
            if not st:
                continue
            app = net.getEdge(st[0])
            if not any(r.lower() in (app.getName() or "").lower() for r in roads):
                continue                     # only approaches on the main road itself
            hc = loc["h16"]
            tot = sum(hc[f"{leg}_{mv}"] for mv in TURN_TO[leg])
            if tot < 100:
                continue
            on_app = st_n = 0.0
            for n, r in demand_flows:
                if st[0] in r:
                    on_app += n
                    i = r.index(st[0])
                    if st[1] in r[i + 1:i + 2 + MAX_GAP]:
                        st_n += n
            if on_app < 50:
                continue
            rows.append({"name": loc["name"], "leg": leg, "counted": hc[f"{leg}_straight"] / tot,
                         "planned": st_n / on_app, "approach": round(on_app)})
    return rows


def direction_splits(net, sites: list[dict], hour: int = 16, max_m: float = 900,
                     one_site: bool = False) -> dict:
    """{section: {dir: share of the two-way flow}} from the turning counts on either
    side of each section (review 4, finding 1): the counted approach flow at the
    next counted junction downstream and the departing flow at the one upstream.
    With one_site (review 28, finding 3), a section with one site also gets a
    split: the other direction is read off the same junctions (its departing flow
    at the junction downstream of the site, its arriving flow at the one upstream)."""
    locs = [l for l in load_locs(shares_ok=True) if l.get("h16")]
    for l in locs:
        l["_xy"] = net.convertLonLat2XY(l["lon"], l["lat"])
        h = l["h16"]
        l["_in"] = {L: sum(h[f"{L}_{m}"] for m in TURN_TO[L]) for L in LEGS}
        out = {L: 0 for L in LEGS}
        for L in LEGS:
            for m, to in TURN_TO[L].items():
                out[to] += h[f"{L}_{m}"]
        l["_out"] = out
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
    travel = lambda e: LEGS[int(((heading(e) + 45) % 360) // 90)]

    def near(node):
        best = None
        for l in locs:
            d = math.dist(node.getCoord(), l["_xy"])
            if d < 50 and (best is None or d < best[0]):
                best = (d, l)
        return best[1] if best else None

    def walk(e, down: bool):
        name = (e.getName() or "").split()[0]
        cur, dist = e, 0.0
        for _ in range(40):
            l = near(cur.getToNode() if down else cur.getFromNode())
            if l:
                return l
            nxt = [o for o in (cur.getOutgoing() if down else cur.getIncoming())
                   if (o.getName() or "").startswith(name) and abs((heading(o) - heading(cur) + 180) % 360 - 180) < 50]
            if not nxt:
                return None
            cur = max(nxt, key=lambda x: x.getLaneNumber())
            dist += cur.getLength()
            if dist > max_m:
                return None
        return None

    flow: dict[str, dict] = {}
    n_sec: dict[str, int] = {}
    for s in sites:
        n_sec[s["section"]] = n_sec.get(s["section"], 0) + 1
    for s in sites:
        e = net.getEdge(s["edge"])
        tr = travel(e)
        vals, back = [], []
        dn, up = walk(e, True), walk(e, False)
        if dn:
            vals.append(dn["_in"][opp[tr]])
            back.append(dn["_out"][opp[tr]])
        if up:
            vals.append(up["_out"][tr])
            back.append(up["_in"][tr])
        if vals and sum(vals) > 0:
            flow.setdefault(s["section"], {})[s["dir"]] = sum(vals) / len(vals)
            if one_site and n_sec[s["section"]] == 1 and sum(back) > 0:
                flow[s["section"]]["_other"] = sum(back) / len(back)
    return {sec: {d: v / sum(dd.values()) for d, v in dd.items()} for sec, dd in flow.items()
            if len(dd) == 2 and sum(dd.values()) > 0}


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
