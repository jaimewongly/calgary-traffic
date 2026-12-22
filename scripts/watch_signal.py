"""Watch one signal approach second by second and explain lost green time.

For each lane of the approach edge: seconds of green, cars discharged, and for
each green second where the front car sits stopped at the line, why
(conflicting traffic with priority, a car ahead, waiting to change lane...).

Run:  .venv/Scripts/python scripts/watch_signal.py EDGE_ID [--at 16.0] [--secs 600]
"""
from __future__ import annotations

import argparse
import collections
import warnings
from pathlib import Path

import sumo
import traci

warnings.filterwarnings("ignore")
SIM = Path(__file__).resolve().parents[1] / "sim" / "macleod"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("edge")
    ap.add_argument("--at", type=float, default=15.5, help="hour to start watching")
    ap.add_argument("--secs", type=int, default=600)
    ap.add_argument("--demand", default=str(SIM / "demand.rou.xml"))
    a = ap.parse_args()
    t0 = int(a.at * 3600)
    traci.start([str(Path(sumo.SUMO_HOME) / "bin" / "sumo"), "-n", str(SIM / "macleod.net.xml"),
                 "-r", a.demand, "-a", str(SIM / "timings_estimated.add.xml"),
                 "-b", "54000", "-e", str(t0 + a.secs + 10), "--no-step-log", "--no-warnings",
                 "--time-to-teleport", "300", "--ignore-route-errors", "--ignore-junction-blocker", "20",
                 "--device.rerouting.probability", "0.5", "--device.rerouting.period", "120"])
    traci.simulationStep(t0)
    nlanes = traci.edge.getLaneNumber(a.edge)
    green = collections.Counter(); out = collections.Counter(); why = collections.Counter()
    prev: dict[int, set] = {}
    for s in range(a.secs):
        traci.simulationStep(t0 + s + 1)
        for li in range(nlanes):
            lane = f"{a.edge}_{li}"
            ids = traci.lane.getLastStepVehicleIDs(lane)
            vs = set(ids)
            out[li] += len(prev.get(li, set()) - vs)
            prev[li] = vs
            if not ids:
                continue
            f = ids[-1]
            links = traci.vehicle.getNextLinks(f)
            if not links:
                continue
            state = links[0][5]
            if state not in "Gg":
                continue
            green[li] += 1
            if traci.vehicle.getSpeed(f) > 0.3 or traci.lane.getLength(lane) - traci.vehicle.getLanePosition(f) > 10:
                continue
            lead = traci.vehicle.getLeader(f, 50)
            lc = [x for x in traci.vehicle.getLaneChangeStatePretty(f, 1)[1] + traci.vehicle.getLaneChangeStatePretty(f, -1)[1]]
            foes = traci.vehicle.getJunctionFoes(f, 50) if hasattr(traci.vehicle, "getJunctionFoes") else []
            if lead and lead[1] < 5:
                r = f"car ahead past the line ({traci.vehicle.getLaneID(lead[0])[-14:]})"
            elif "strategic" in lc and any("blocked" in x for x in lc):
                r = "waiting to change lane for its route"
            elif state == "g":
                r = "permissive green, yielding" + (f" to {len(foes)} foes" if foes else "")
            elif foes:
                r = f"yielding at G to {len(foes)} foes"
            else:
                r = "stopped, no obvious reason"
            why[(li, r)] += 1
    traci.close()
    print(f"Edge {a.edge}, {a.secs} s from {a.at:.2f} h:")
    for li in range(nlanes):
        print(f"  lane {li}: front car had green {green[li]:4d} s, cars out {out[li]:4d} "
              f"({3600 * out[li] / a.secs:5.0f}/h)")
    print("  green seconds lost with the front car stopped at the line:")
    for (li, r), n in sorted(why.items(), key=lambda kv: -kv[1]):
        print(f"    lane {li}: {n:4d} s  {r}")


if __name__ == "__main__":
    main()
