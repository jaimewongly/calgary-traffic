"""Pass/fail sheet for a calibration run: the basic rules that should always hold.

GEH only checks counted roads. These checks catch the bugs GEH can't see:
traffic starting in the wrong places, roads loaded past what they can carry,
cars that never get in, gridlock the simulator has to clear by removing cars.

Run:  .venv/Scripts/python scripts/health_check.py [--run today]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import sumolib

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
sys.path.insert(0, str(ROOT / "scripts"))
from build_demand import LANE_CAP  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="today")
    a = ap.parse_args()
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))

    # Demand: where trips start, and planned load vs practical capacity
    starts = collections.Counter()
    load: dict[tuple[int, str], float] = collections.Counter()
    txt = (SIM / "demand.rou.xml").read_text(encoding="utf-8")
    for m in re.finditer(r'<flow id="[^"]+" begin="([\d.]+)"[^>]*number="(\d+)"[^>]*>\s*<route edges="([^"]+)"', txt):
        h, k, ed = int(float(m.group(1)) // 3600), int(m.group(2)), m.group(3).split()
        starts[net.getEdge(ed[0]).getType().replace("highway.", "")] += k
        for e in ed:
            load[(h, e)] += k
    total = sum(starts.values())
    local = starts["residential"] + starts["unclassified"] + starts["service"]
    check("Trips mostly enter on real entrances", local / total < 0.25,
          f"{100 * local / total:.0f}% of trips start on local streets (limit 25%)")
    counted = {s["edge"] for s in json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))}
    over = []
    for (h, e), n in load.items():
        if e in counted:
            continue
        E = net.getEdge(e)
        cap = E.getLaneNumber() * LANE_CAP.get(E.getType().replace("highway.", "").split("|")[0], 400)
        if n > 1.1 * cap:
            over.append((n / cap, E.getName() or E.getID()))
    check("No uncounted road planned over capacity", len(over) <= 10,
          f"{len(over)} road-hours over 110% of practical capacity"
          + (f" (worst: {max(over)[1]} at {max(over)[0]:.0%})" if over else ""))

    # Simulation outcome (seed averages)
    runs = sorted((SIM / "runs" / a.run).glob("seed*/stats.xml"))
    if runs:
        loaded = inserted = waiting = tele = trips = 0
        for f in runs:
            r = ET.parse(f).getroot()
            v, t, s = r.find("vehicles"), r.find("teleports"), r.find("vehicleTripStatistics")
            loaded += int(v.get("loaded")); inserted += int(v.get("inserted")); waiting += int(v.get("waiting"))
            tele += int(t.get("total")); trips += int(s.get("count"))
        check("Cars can get in", waiting / loaded < 0.01,
              f"{100 * waiting / loaded:.1f}% still waiting to enter at the end (limit 1%)")
        check("No gridlock clean-up", tele / max(trips, 1) < 0.005,
              f"{tele / len(runs):.0f} cars removed as stuck per run ({100 * tele / max(trips, 1):.1f}% of trips, limit 0.5%)")
    cal = SIM / f"calibration_{a.run}.json"
    if cal.exists():
        c = json.loads(cal.read_text(encoding="utf-8"))
        for hour, pct in c.get("summary", c).get("geh_pass_pct", {}).items():
            check(f"Counts matched at {hour} (GEH < 5)", pct >= 85, f"{pct:.0f}% of counted roads (target 85%)")

    width = max(len(n) for n, _, _ in checks)
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name:<{width}}  {detail}")
    print(f"\n{sum(ok for _, ok, _ in checks)}/{len(checks)} checks pass")


if __name__ == "__main__":
    main()
