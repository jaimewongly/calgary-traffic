"""One row per count site: what kind of road it is, how the model does there, and why it misses.

    python scripts/site_table.py r17_len            # 5-seed run name under sim/macleod/runs/exp
    python scripts/site_table.py r17_len --seeds 5 --diag-seed 1

Writes sim/macleod/runs/site_table_<run>.csv and prints the grouped summary.

For each site (scored hour 4-5 pm):
  count      the target (audited count)
  plan       cars the fitted demand sends over the edge (route file, departures shifted
             10 min earlier to allow for driving time; rough)
  sim        mean over seeds of cars entering the edge
  never_in   cars whose route crosses the edge and that never got onto the map (diag seed)
  cause      first rule that fits, for sites with GEH >= 5:
               plan off  - the demand itself asks for the wrong number (GEH(plan, count) >= 5)
               held out  - plan is right, but cars bound here are still waiting at an entrance
                           (never_in covers at least half the shortfall)
               lost on way - plan is right, cars got in, but fewer reach the site (a queue upstream)
               plan over - the model delivers more than counted and the demand already asks for more
                           (plan over the count by GEH 4 or more; review 36: MACLEOD13A N, whose
                           eastbound ramp left is planned at 894 against a turning count of 523)
               too many  - plan is right, the model delivers more than counted
"""
from __future__ import annotations

PLAN_OVER_GEH = 4.0   # review 36: a miss over its count whose plan is this far over is the plan's fault

import argparse
import csv
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import sumolib

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
HOUR = 16
CLASS = {"highway.motorway": "freeway", "highway.motorway_link": "freeway ramp", "highway.trunk": "freeway",
         "highway.primary": "major road", "highway.secondary": "main road", "highway.tertiary": "collector",
         "highway.residential": "local street"}
CORRIDOR = {"MACLEOD": "Macleod Tr", "BLACKF": "Blackfoot Tr", "GLENMORE": "Glenmore Tr", "ELBOW": "Elbow Dr",
            "SIFTON": "Elbow Dr", "42AVS": "42 Ave", "58AVS": "58 Ave", "HERITAGE": "Heritage Dr",
            "SOUTHL": "Southland Dr", "FAIRMOUNT": "Fairmount Dr"}


def geh(m: float, c: float) -> float:
    return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0


def edge_flows(ed: Path, hour: int) -> dict[str, float]:
    for iv in ET.parse(ed).getroot().iter("interval"):
        if int(float(iv.get("begin")) // 3600) == hour:
            return {e.get("id"): float(e.get("entered", 0)) + float(e.get("departed", 0)) for e in iv.iter("edge")}
    return {}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--seed-from", type=int, default=0, help="first seed (default: 1, or 6 if <run>_s6 exists and _s1 doesn't)")
    ap.add_argument("--diag-seed", type=int, default=0, help="default: the first seed")
    ap.add_argument("--runs", type=Path, default=SIM / "runs", help="folder holding exp/ (default sim/macleod/runs)")
    ap.add_argument("--net", type=Path, help="the run's network (default: run.json's frozen copy)")
    ap.add_argument("--routes", type=Path, help="the run's route file (default: run.json's frozen copy)")
    ap.add_argument("--out", type=Path, help="default: <runs>/site_table_<run>.csv")
    a = ap.parse_args()
    exp = a.runs / "exp"
    k0 = a.seed_from or (6 if not (exp / f"{a.run}_s1").exists() and (exp / f"{a.run}_s6").exists() else 1)
    runs = [exp / f"{a.run}_s{k}" for k in range(k0, k0 + a.seeds)]
    diag = exp / f"{a.run}_s{a.diag_seed or k0}"
    info = json.loads((diag / "run.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from run_reader import ReaderError, checked_inputs
    try:   # review 26 (finding 4): the run's own network and routes, hash-checked
        ins = checked_inputs(info, {"net": a.net, "routes": a.routes})
    except ReaderError as ex:
        sys.exit(str(ex))
    net = sumolib.net.readNet(str(ins["net"][0]))
    sites = json.load(open(SIM / "count_sites.json", encoding="utf-8"))
    want = {s["edge"] for s in sites}
    flows = [edge_flows(r / "ed.xml", HOUR) for r in runs]

    # plan and never-in from the route file and the diag seed's trip records
    seen = set()
    ti = diag / "tripinfo.xml"
    if ti.exists():
        for _, el in ET.iterparse(ti):
            if el.tag == "tripinfo":
                seen.add(el.get("id")); el.clear()
    plan, never = defaultdict(float), defaultdict(float)
    end = float(info["end"])
    lo, hi = HOUR * 3600 - 600, (HOUR + 1) * 3600 - 600
    for _, el in ET.iterparse(ins["routes"][0]):
        if el.tag == "vehicle":
            r = el.find("route")
            if r is not None:
                d = float(el.get("depart"))
                edges = set(r.get("edges").split()) & want
                if edges:
                    if lo <= d < hi:
                        for e in edges:
                            plan[e] += 1
                    if ti.exists() and d < end and el.get("id") not in seen:
                        for e in edges:
                            never[e] += 1
            el.clear()

    tls = [n.getCoord() for n in net.getNodes() if "traffic_light" in n.getType()]
    rows = []
    for s in sites:
        e = net.getEdge(s["edge"])
        c = s["hourly"][str(HOUR)]
        sims = [f.get(s["edge"], 0.0) for f in flows]
        m = sum(sims) / len(sims)
        x, y = e.getShape()[len(e.getShape()) // 2]
        d_sig = min(math.hypot(x - tx, y - ty) for tx, ty in tls)
        g = geh(m, c)
        p = plan[s["edge"]]
        cause = ""
        if g >= 5:
            if geh(p, c) >= 5:
                cause = "plan off"
            elif m > c and p > c and geh(p, c) >= PLAN_OVER_GEH:
                cause = "plan over"
            elif m > c:
                cause = "too many"
            elif never[s["edge"]] >= 0.5 * (c - m):
                cause = "held out"
            else:
                cause = "lost on way"
        rows.append({
            "site": f'{s["section"]} {s["dir"]}', "corridor": CORRIDOR.get(s["section"].rstrip("0123456789AB"), "?"),
            "road": s.get("road", ""), "class": CLASS.get(e.getType(), e.getType()), "lanes": e.getLaneNumber(),
            "entrance": not e.getIncoming(), "count": round(c), "plan": round(p), "sim": round(m),
            "geh": round(g, 1), "seeds_passed": sum(geh(v, c) < 5 for v in sims), "never_in": round(never[s["edge"]]),
            "signal_m": round(d_sig), "over_under": "over" if m > c else "under", "cause": cause,
        })
    out = a.out or a.runs / f"site_table_{a.run}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"wrote {out}")

    def group(key):
        g = defaultdict(list)
        for r in rows:
            g[r[key]].append(r)
        print(f"\nby {key}:")
        for k, rs in sorted(g.items(), key=lambda kv: -len(kv[1])):
            fails = [r for r in rs if r["cause"]]
            causes = defaultdict(int)
            for r in fails:
                causes[r["cause"]] += 1
            print(f"  {k:<14} {len(rs):>3} sites, pass {len(rs) - len(fails):>2} ({100 * (len(rs) - len(fails)) / len(rs):.0f}%)"
                  f"  fails: {dict(causes)}")
    group("class"); group("corridor")
    fails = [r for r in rows if r["cause"]]
    under = sum(r["over_under"] == "under" for r in fails)
    print(f"\n{len(fails)} failing: {under} under the count, {len(fails) - under} over")
    causes = defaultdict(int)
    for r in fails:
        causes[r["cause"]] += 1
    print("causes:", dict(causes))
    near = [r for r in rows if r["signal_m"] < 150]
    print(f"within 150 m of a signal: {len(near)} sites, pass {sum(r['geh'] < 5 for r in near)}; "
          f"farther: {len(rows) - len(near)} sites, pass {sum(r['geh'] < 5 for r in rows if r['signal_m'] >= 150)}")


if __name__ == "__main__":
    sys.exit(main())
