"""Can each count target physically fit its road? (independent review, finding 5)

For every count site: the target at 4-5 pm against
  1. the road's practical capacity (lanes x LANE_CAP for its class), and
  2. the next signal downstream: through lanes x 1,800/h x the through
     movement's green share in the current signal plan.
A ratio above ~0.9 means a wrong lane count, a wrong edge match, a wrong
target, or a signal plan that can't serve it. No simulation needed.

Run:  .venv/Scripts/python scripts/feasibility.py [--hour 16] [--timings FILE]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import sumolib

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
sys.path.insert(0, str(ROOT / "scripts"))
from build_demand import LANE_CAP  # noqa: E402

SAT = 1800.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hour", type=int, default=16)
    ap.add_argument("--timings", default=str(SIM / "timings_estimated.add.xml"))
    a = ap.parse_args()
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"), withPrograms=True)
    plans = {}
    for m in re.finditer(r'<tlLogic id="([^"]+)".*?</tlLogic>', Path(a.timings).read_text(encoding="utf-8"), flags=re.S):
        plans[m.group(1)] = [(float(d), st) for d, st in re.findall(r'duration="([\d.]+)" state="([^"]+)"', m.group(0))]
    link_tls = {}
    for t in net.getTrafficLights():
        for lin, lout, idx in t.getConnections():
            link_tls[(lin.getID(), lout.getID())] = (t.getID(), idx)
    sites = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    rows = []
    for s in sites:
        e = net.getEdge(s["edge"])
        t = e.getType().replace("highway.", "").split("|")[0]
        target = s["hourly"][str(a.hour)]
        road_cap = e.getLaneNumber() * LANE_CAP.get(t, 400)
        # walk straight ahead to the next signal (max 1.5 km)
        x, dist, sig = e, 0.0, None
        while x is not None and dist < 1500:
            if "traffic" in x.getToNode().getType():
                sig = x
                break
            dist += x.getLength()
            nxt = [o for o, cs in x.getOutgoing().items() if any(c.getDirection() == "s" for c in cs)]
            x = max(nxt, key=lambda o: o.getLaneNumber()) if nxt else None
        sig_cap, g_share, thru_lanes = None, None, 0
        if sig is not None:
            thru = [c for o, cs in sig.getOutgoing().items() for c in cs if c.getDirection() == "s"]
            thru_lanes = len({c.getFromLane().getID() for c in thru})
            key = next(((c.getFromLane().getID(), c.getToLane().getID()) for c in thru
                        if (c.getFromLane().getID(), c.getToLane().getID()) in link_tls), None)
            if key and link_tls[key][0] in plans:
                tid, idx = link_tls[key]
                ph = plans[tid]
                cyc = sum(d for d, _ in ph)
                g_share = sum(d for d, st in ph if idx < len(st) and st[idx] in "Gg") / cyc
                sig_cap = thru_lanes * SAT * g_share
        rows.append((s["section"], s["dir"], t, e.getLaneNumber(), target, target / road_cap,
                     thru_lanes, g_share, (target / sig_cap) if sig_cap else None))
    rows.sort(key=lambda r: -(r[8] or r[5]))
    print(f"Target feasibility at {a.hour}:00-{a.hour + 1}:00 (ratio > 0.9 = can't fit as modelled)")
    print(f"{'site':<12}{'dir':<4}{'class':<15}{'lanes':>5}{'target':>7}{'/road':>7}   next signal: "
          f"{'thru lanes':>10}{'green':>7}{'/signal':>8}")
    for r in rows:
        g = f"{r[7]:.0%}" if r[7] is not None else "-"
        sr = f"{r[8]:.2f}" if r[8] is not None else "-"
        flag = "  <<" if max(r[5], r[8] or 0) > 0.9 else ""
        print(f"{r[0]:<12}{r[1]:<4}{r[2]:<15}{r[3]:>5}{r[4]:>7}{r[5]:>7.2f}   {'':12}{r[6]:>3}{g:>9}{sr:>8}{flag}")
    bad = sum(1 for r in rows if max(r[5], r[8] or 0) > 0.9)
    print(f"\n{bad} of {len(rows)} targets can't fit as modelled (ratio > 0.9)")


if __name__ == "__main__":
    main()
