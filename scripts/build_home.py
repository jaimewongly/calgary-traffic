"""Data for the homepage (docs/index.html): the map layers, the slowest spots and the score.

    .venv/Scripts/python scripts/build_home.py p40both       # an arm under sim/macleod/runs/exp, all its seeds

Writes docs/data/home.json. Everything is 4-5 pm, averaged over the arm's seeds (ed.xml), so one odd run
can't make a spot look bad. Road colours use jam_map.py's rules. The stories on the page are UPDATES below,
newest first: write them for someone who has never seen the calibration log.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jam_map  # noqa: E402
from jam_map import SIM, Map, along, merge, read_intervals, street  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "data" / "home.json"
HOUR = 16
# Hold-out test (patch_demand.py --hide 0 to 4, Dec 27): counts the trip plan got right when they were hidden from it.
# It belongs to one trip plan: run it again when the plan changes.
HIDDEN = {"arm": "p40both", "right": 41, "of": 73}
SPOT_MIN_VEH_H = 15.0      # car-hours lost in the hour before a queue counts as a slow spot
TRUST_M = 1300.0           # how far to look along the road for a City count to check a spot against

# Plain names and causes for spots, by the edge the queue ends at. Only write a cause that has been traced.
SPOT_CROSS = {"460544434#0": "Glenmore Tr", "-1421629491": "Riverdale Ave", "460895709#0": "Macleod Tr",
              "51312144#4": "71 Ave"}   # queue from the 71 Ave light, about 220 m on
SPOT_WHY = {}   # none traced since the p40 trip plan (the Dec 24 cause at 460544434#0 needs checking again)
# kind: "fix" (the model was corrected), "tried" (tested and not kept), "idea" (a change for the real city)
UPDATES = [
    {"kind": "fix", "date": "2026-12-27", "title": "A left turn on Elbow Drive gets enough green",
     "text": "The City counted 632 cars an hour turning left from Elbow onto Sifton, but the model's light only let "
             "about half of them through, and the queue blocked Elbow. The light now gives that turn more time. The new "
             "timing is an estimate from the counts, not the City's real one.",
     "before": "88%", "after": "96%", "what": "of counted roads match", "at": None},
    {"kind": "fix", "date": "2026-12-27", "title": "Missing trips added, unrealistic U-turns removed",
     "text": "Two roads had no cars at all in the model, and parts of Blackfoot had far too few. Trips were added and "
             "moved until every counted road had about the right number, and hundreds of U-turns an hour at 53 Ave were taken out.",
     "before": "68%", "after": "88%", "what": "of counted roads match", "at": None},
    {"kind": "tried", "date": "2026-12-25", "title": "Taking out extra right-turning cars made things worse",
     "text": "Too many of the model's cars turn right from northbound Macleod onto Glenmore. Removing them fixed the "
             "turn but left Macleod short of cars. So they are mostly real trips heading to the wrong place, and "
             "the next step is to re-plan where they go.",
     "before": "68%", "after": "58%", "what": "of counted roads match", "at": [50.9921, -114.0714]},
    {"kind": "fix", "date": "2026-12-24", "title": "The Elbow Drive loop now has its two real lanes",
     "text": "An aerial photo showed the loop to Lansdowne Ave has two lanes, not one. With both, twice as many cars "
             "get in from the north and the wait there is about half as long.",
     "before": "65%", "after": "68%", "what": "of counted roads match", "at": [51.0172, -114.0780]},
    {"kind": "fix", "date": "2026-12-24", "title": "Fewer pile-ups where Burnsland Rd meets 39 Ave",
     "text": "The model's drivers were pulling into a full queue and overlapping the car ahead. Now they wait for "
             "a gap.",
     "before": "66", "after": "35", "what": "crash glitches over five runs", "at": None},
]
UPDATE_NODE = {0: "29546224", 1: "@460544411", 4: "370406686"}   # update index -> network node to point at (@edge: its end)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arm")
    a = ap.parse_args()
    runs = sorted((SIM / "runs" / "exp").glob(f"{a.arm}_s*"), key=lambda p: int(p.name.rsplit("_s", 1)[1]))
    if len(runs) < 3:
        sys.exit(f"{a.arm}: {len(runs)} runs found, need 3 or more")
    rj = json.loads((runs[0] / "run.json").read_text(encoding="utf-8"))
    m = Map(Path(rj["frozen"]["net"]), [rj["frozen"]["tls"]], SIM / "runs")
    net, E = m.net, m.edges
    b, e = HOUR * 3600, (HOUR + 1) * 3600
    hours = []
    for r in runs:
        h = json.loads((r / "run.json").read_text(encoding="utf-8"))["hashes"]
        if h != rj["hashes"]:
            sys.exit(f"{r.name} ran on different files than {runs[0].name}")
        d = [x for ib, ie, x in read_intervals(r / "ed.xml") if ib == b and ie == e]
        if len(d) != 1:
            sys.exit(f"{r.name}: no full {HOUR}:00 hour in ed.xml")
        hours.append(d[0])
    n = len(hours)
    D = merge(hours)
    for x in D.values():      # merge() assumes quarter-hours; these blocks are whole hours, one per seed
        x["per_hour"] = x["entered"] / n
        x["present"] = x["sampledSeconds"] / n / 3600
    # jam_map stops the build when a piece is a "standing queue" by delay but moves at over half the limit. On a
    # mean of several runs that can happen honestly, so draw those one step lighter instead.
    jam_map.CHECK_MIN_M = math.inf
    cls = m.classify(D, "speed", set())
    for eid, c in cls.items():
        if c == 3 and D[eid]["speed"] > 0.5 * E[eid].getSpeed():
            cls[eid] = 2

    def ll(p):
        lon, lat = net.convertXY2LonLat(*p)
        return [round(lat, 5), round(lon, 5)]

    def heading(ed):
        s = ed.getShape(); dx, dy = s[-1][0] - s[0][0], s[-1][1] - s[0][1]; L = math.hypot(dx, dy) or 1
        return dx / L, dy / L

    roads, cuts = [], []
    for eid, c in cls.items():
        ed, x = E[eid], D[eid]
        if m.major(ed):
            if x["per_hour"] >= 20:
                lim = ed.getSpeed()
                roads.append([[v for p in ed.getShape() for v in ll(p)], c, round(x["per_hour"]),
                              round(min(1, x["speed"] / lim) * 100), street(ed.getName() or "")])
        elif ("residential" in ed.getType() and x["present"] >= jam_map.SIDE_MIN_PRESENT
              and x["per_hour"] >= jam_map.CUT_MIN_PER_H and x["ends_share"] < jam_map.CUT_MAX_ENDS):
            cuts.append([[v for p in ed.getShape() for v in ll(p)], round(x["per_hour"]), street(ed.getName() or "side street")])
    roads.sort(key=lambda r: r[1])      # worst drawn last, on top

    # City counts against the model
    geh = lambda s, c: math.sqrt(2 * (s - c) ** 2 / (s + c)) if s + c else 0.0
    sites, per_seed = [], [0] * n
    for s in json.loads((SIM / "count_sites.json").read_text(encoding="utf-8")):
        c, ed = s["hourly"][str(HOUR)], E[s["edge"]]
        f = [h.get(s["edge"], {}).get("entered", 0) + h.get(s["edge"], {}).get("departed", 0) for h in hours]
        for i, v in enumerate(f):
            per_seed[i] += geh(v, c) < 5
        mean = sum(f) / n; g = geh(mean, c); px, py, ux, uy = along(ed.getShape(), 0.5)
        sites.append({"at": ll((px, py)), "xy": (px, py), "h": (ux, uy), "road": street(ed.getName() or s["road"]),
                      "sim": round(mean), "count": round(c), "k": 0 if g < 5 else 1 if g < 10 else 2, "year": s["year"]})
    score = [100 * v / len(sites) for v in per_seed]

    # Slow spots: queued pieces of one road that touch, ranked by the time drivers lose there
    slow = {q for q, c in cls.items() if c >= 2 and m.major(E[q])}
    seen, spots = set(), []
    for q in slow:
        if q in seen:
            continue
        todo, g = [q], []
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x); g.append(x)
            todo += [o.getID() for o in [*E[x].getOutgoing(), *E[x].getIncoming()]
                     if o.getID() in slow and o.getName() == E[x].getName()]
        lost = sum(D[x]["delay"] * D[x]["per_hour"] for x in g) / 3600
        if lost < SPOT_MIN_VEH_H:
            continue
        ends = [x for x in g if not any(o.getID() in g for o in E[x].getOutgoing())] or g
        end = max(ends, key=lambda x: D[x]["per_hour"]); ed = E[end]
        hx, hy = heading(ed)
        way = ("north" if hy > 0 else "south") if abs(hy) > abs(hx) else ("east" if hx > 0 else "west")
        mine = street(ed.getName())
        cross = SPOT_CROSS.get(end) or next((street(o.getName()) for o in [*ed.getToNode().getIncoming(), *ed.getToNode().getOutgoing()]
                                             if o.getName() and street(o.getName()) != mine), None)
        if not cross:
            sys.exit(f"slow spot ending at {end} ({mine}) has no cross street: add it to SPOT_CROSS")
        tip = ed.getShape()[-1]
        near = sorted((math.hypot(s["xy"][0] - tip[0], s["xy"][1] - tip[1]), i) for i, s in enumerate(sites)
                      if s["road"] == mine and s["h"][0] * hx + s["h"][1] * hy > 0.7)
        chk = None
        if near and near[0][0] <= TRUST_M:
            s = sites[near[0][1]]
            chk = {"m": round(near[0][0], -2), "sim": s["sim"], "count": s["count"], "k": s["k"], "year": s["year"]}
        spots.append({"road": mine, "way": way, "cross": cross, "at": ll(tip), "lost": round(lost),
                      "delay": round(sum(D[x]["delay"] for x in g)), "queue": round(sum(E[x].getLength() for x in g), -1),
                      "cars": round(max(D[x]["per_hour"] for x in g)), "why": SPOT_WHY.get(end), "check": chk, "edge": end})
    spots.sort(key=lambda s: -s["lost"])

    # Reported crashes at signals inside the model's box (City feed; same rules as counts.html: no unspecified incidents)
    inc = json.loads((ROOT / "docs/data/incidents.json").read_text(encoding="utf-8"))
    sig = json.loads((ROOT / "docs/data/signals.geojson").read_text(encoding="utf-8"))["features"]
    W, S, Ea, N = json.loads((ROOT / "docs/data/model.json").read_text(encoding="utf-8"))["bbox"]
    from datetime import date
    yrs = (date.fromisoformat(inc["to"]) - date.fromisoformat(inc["from"])).days / 365.25
    P, at = inc["points"], defaultdict(int)
    for k in range(0, len(P), 6):
        if P[k + 4] in (1, 2) and P[k + 5] >= 0:
            at[P[k + 5]] += 1
    crashes = []
    for i, c in at.items():
        lon, lat = sig[i]["geometry"]["coordinates"]
        if W <= lon <= Ea and S <= lat <= N and c / yrs >= 1:
            crashes.append([round(lat, 5), round(lon, 5), round(c / yrs, 1), sig[i]["properties"]["name"]])
    crashes.sort(key=lambda c: -c[2])

    ups = [dict(u) for u in UPDATES]
    for i, nid in UPDATE_NODE.items():
        ups[i]["at"] = ll((E[nid[1:]].getToNode() if nid[0] == "@" else net.getNode(nid)).getCoord())
    out = {"arm": a.arm, "net": rj["hashes"]["net"], "runs": n, "bbox": [W, S, Ea, N],
           "score": {"pct": round(sum(score) / n), "lo": round(min(score)), "hi": round(max(score)), "sites": len(sites), "goal": 85,
                     "hidden": round(100 * HIDDEN["right"] / HIDDEN["of"]) if a.arm == HIDDEN["arm"] else None},
           "spots": spots, "updates": ups, "roads": roads, "cuts": cuts, "crashes": crashes,
           "crash_from": inc["from"], "crash_to": inc["to"],
           "sites": [{k: v for k, v in s.items() if k not in ("xy", "h")} for s in sites]}
    txt = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
    if re.search(r"[A-Za-z]:[\\/]+Users", txt):
        sys.exit("home.json would contain a local path")
    OUT.write_text(txt, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(txt) // 1024} kB): {out['score']}, {len(roads)} road pieces, {len(cuts)} shortcuts, {len(crashes)} crash signals")
    for s in spots:
        print(" ", {k: v for k, v in s.items()})


if __name__ == "__main__":
    main()
