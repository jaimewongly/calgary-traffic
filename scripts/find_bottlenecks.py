"""Rank the bottlenecks in a finished run.

A bottleneck is an edge that is badly congested while the edges its traffic
goes to next are not: the jam starts there. For each, report how many cars
are queued on it (and how much demand wanted to use it), its junction type and
what it feeds. Uses the run's hourly edgeData and the demand routes.

Run:  .venv/Scripts/python scripts/find_bottlenecks.py [--run probe3] [--hour 15]
"""
from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path

import sumolib

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="probe3")
    ap.add_argument("--hour", type=int, default=15)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--ed", help="edgedata file to read instead of runs/<run>/seed1 (e.g. an experiment's ed.xml)")
    a = ap.parse_args()
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    txt = (Path(a.ed) if a.ed else SIM / "runs" / a.run / "seed1" / "edgedata.xml").read_text(encoding="utf-8")
    blk = [b for b in re.finditer(r'<interval begin="([\d.]+)"(.*?)</interval>', txt, flags=re.S)
           if int(float(b.group(1)) // 3600) == a.hour][0]
    d = {m.group(1): dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
         for m in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', blk.group(2))}
    # demand: planned cars per edge and edge -> next edge splits, for this hour
    dem = collections.Counter()
    nxt: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    rt = (SIM / "demand.rou.xml").read_text(encoding="utf-8")
    for m in re.finditer(r'<flow id="[^"]+" begin="([\d.]+)"[^>]*number="(\d+)"[^>]*>\s*<route edges="([^"]+)"', rt):
        if int(float(m.group(1)) // 3600) != a.hour:
            continue
        k, ed = int(m.group(2)), m.group(3).split()
        for x, y in zip(ed, ed[1:] + [None]):
            if y:  # only cars that want to carry on past the edge (not trips ending on it)
                dem[x] += k
                nxt[x][y] += k

    def occ(e):
        return float(d.get(e, {}).get("occupancy", 0))

    rows = []
    for eid, att in d.items():
        if eid.startswith(":") or occ(eid) < 15:
            continue
        downs = nxt.get(eid)
        if not downs:
            continue
        tot = sum(downs.values())
        down_occ = sum(occ(x) * n for x, n in downs.items()) / tot
        if down_occ > 20:
            continue  # spillback from further on
        e = net.getEdge(eid)
        queued = occ(eid) / 100 * e.getLength() * e.getLaneNumber() / 7.5
        through = float(att.get("left", 0))
        ll = net.convertXY2LonLat(*e.getShape()[-1])
        main = net.getEdge(downs.most_common(1)[0][0])
        rows.append((max(0.0, dem[eid] - through), e, ll, through, dem[eid], down_occ, main))
    rows.sort(key=lambda r: -r[0])  # rank by cars lost (demand that didn't get through)
    print(f"Bottlenecks {a.hour}:00-{a.hour + 1}:00 in run '{a.run}', ranked by cars lost "
          f"(planned demand minus cars that got through):")
    for q, e, ll, thr, dm, docc, main in rows[:a.top]:
        print(f"  {q:5.0f} lost  {(e.getName() or e.getType()[8:])[:22]:<22} {e.getType()[8:]:<13} "
              f"{ll[1]:.4f},{ll[0]:.4f}  lanes {e.getLaneNumber()}  -> {e.getToNode().getType():<14} "
              f"demand {dm:5.0f}/h  through {thr:5.0f}  next {(main.getName() or main.getType()[8:])[:18]} "
              f"(occ {docc:.0f}%)  {e.getID()}")


if __name__ == "__main__":
    main()
