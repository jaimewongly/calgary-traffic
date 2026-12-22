"""List every approach at the corridor's signals: lanes and allowed turns.

Writes sim/macleod/approaches.csv for spot-checking against aerial photos, and
prints the approaches that look wrong (e.g. a major road with one lane, or a
four-way signal where an approach can't turn left).

Run:  .venv/Scripts/python scripts/check_approaches.py
"""
from __future__ import annotations

import csv
import json
import math
import warnings
from pathlib import Path

import sumolib

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
MAJOR = ("highway.primary", "highway.secondary", "highway.trunk")


def bearing(a, b) -> float:
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360


def turn(e_in, e_out) -> str:
    a = bearing(e_in.getShape()[-2], e_in.getShape()[-1])
    b = bearing(e_out.getShape()[0], e_out.getShape()[1])
    d = (b - a + 540) % 360 - 180
    return "U" if abs(d) > 150 else "L" if d < -30 else "R" if d > 30 else "T"


def compass(e) -> str:
    b = bearing(e.getShape()[-2], e.getShape()[-1])
    return ["NB", "EB", "SB", "WB"][int(((b + 45) % 360) // 90)]


def main() -> None:
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    city = json.loads((ROOT / "docs" / "data" / "signals.geojson").read_text(encoding="utf-8"))["features"]
    corridor = [f for f in city if f["properties"]["corridor"]]
    rows, flags = [], []
    for tls in net.getTrafficLights():
        nodes = {c[0].getEdge().getToNode() for c in tls.getConnections()}
        xs, ys = zip(*[n.getCoord() for n in nodes])
        ll = net.convertXY2LonLat(sum(xs) / len(xs), sum(ys) / len(ys))
        near = min(corridor, key=lambda f: math.dist(ll, f["geometry"]["coordinates"]), default=None)
        if not near or math.dist(ll, near["geometry"]["coordinates"]) > 0.0006:
            continue  # outside the corridor box
        name = near["properties"]["name"]
        approaches: dict[str, dict] = {}
        for lane_in, lane_out, _ in tls.getConnections():
            e_in = lane_in.getEdge()
            a = approaches.setdefault(e_in.getID(), {"edge": e_in, "turns": {}})
            t = turn(e_in, lane_out.getEdge())
            a["turns"].setdefault(t, set()).add(lane_in.getIndex())
        for a in approaches.values():
            e = a["edge"]
            lanes = e.getLaneNumber()
            turns = "".join(sorted(a["turns"], key="LTRU".index))
            excl_left = "L" in a["turns"] and not (a["turns"]["L"] & a["turns"].get("T", set()))
            rows.append({"signal": name, "approach": compass(e), "road": e.getName(), "lanes": lanes,
                         "turns": turns, "left_lane": "own" if excl_left else ("shared" if "L" in a["turns"] else "none"),
                         "speed_kmh": round(e.getSpeed() * 3.6), "edge": e.getID()})
            if e.getType() in MAJOR and lanes == 1:
                flags.append(f"{name} {compass(e)} ({e.getName()}): major road with 1 lane")
            if near["properties"]["type"] == "Traffic signal" and "T" in a["turns"] and "L" not in a["turns"] \
                    and e.getType() in MAJOR:
                flags.append(f"{name} {compass(e)} ({e.getName()}): no left turn (check signs/ban)")
    rows.sort(key=lambda r: (r["signal"], r["approach"]))
    with open(SIM / "approaches.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len({r['signal'] for r in rows})} signals, {len(rows)} approaches -> sim/macleod/approaches.csv")
    print(f"{len(flags)} to check:")
    for f in flags:
        print("  " + f)


if __name__ == "__main__":
    main()
