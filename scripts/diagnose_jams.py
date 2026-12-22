"""Find where jams start in the simulation, and why.

Steps through the run with TraCI. Every `--every` seconds it looks at each
lane with a long stopped queue and asks why the FRONT car is stopped:

  red          stopped at a red or amber light (normal)
  green-full   light is green but the road ahead is full (spillback)
  green-yield  permissive green ('g'), waiting for a gap in oncoming traffic
  lane-change  wants to change lanes for its route and can't
  junction     stopped at a priority junction / yield (no light)
  other        anything else

Cars whose leader (on the next road) is right in front and stopped are skipped:
they are spillback from a jam further on, not where it starts.

It prints a timeline of new jam heads and a summary of the worst places,
and writes sim/macleod/jam_report.json.

Run:  .venv/Scripts/python scripts/diagnose_jams.py [--until 16.0] [--every 60]
"""
from __future__ import annotations

import argparse
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import sumo
import sumolib
import traci

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
BEGIN = 15 * 3600


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", type=float, default=16.0, help="hour to stop at")
    ap.add_argument("--every", type=int, default=60)
    ap.add_argument("--queue", type=int, default=8, help="halting cars on a lane to count as a queue")
    ap.add_argument("--extra", nargs=argparse.REMAINDER, default=[])
    a = ap.parse_args()

    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    add = [str(SIM / "timings_estimated.add.xml")] if (SIM / "timings_estimated.add.xml").exists() else []
    traci.start([str(Path(sumo.SUMO_HOME) / "bin" / "sumo"), "-n", str(SIM / "macleod.net.xml"),
                 "-r", str(SIM / "demand.rou.xml"), *(["-a", ",".join(add)] if add else []),
                 "-b", str(BEGIN), "-e", str(int(a.until * 3600)), "--no-step-log", "--no-warnings",
                 "--time-to-teleport", "300", "--ignore-route-errors", *a.extra])
    lanes = [l for l in traci.lane.getIDList() if not l.startswith(":")]
    first_seen: dict[str, float] = {}
    causes: dict[str, Counter] = defaultdict(Counter)
    size: dict[str, int] = defaultdict(int)
    timeline = []
    t = BEGIN
    while t < a.until * 3600:
        t += a.every
        traci.simulationStep(t)
        pending = len(traci.simulation.getPendingVehicles())
        heads = []
        for lane in lanes:
            if traci.lane.getLastStepHaltingNumber(lane) < a.queue:
                continue
            vs = traci.lane.getLastStepVehicleIDs(lane)
            if not vs:
                continue
            front = vs[-1]   # furthest along the lane
            if traci.vehicle.getSpeed(front) > 0.5:
                continue
            gap_to_end = traci.lane.getLength(lane) - traci.vehicle.getLanePosition(front)
            lead = traci.vehicle.getLeader(front, 20)
            if lead and lead[1] < 4 and traci.vehicle.getSpeed(lead[0]) < 0.5:
                continue  # just the back of a queue further on (spillback), not a jam head
            cause = "other"
            tls = traci.vehicle.getNextTLS(front)
            lc = traci.vehicle.getLaneChangeStatePretty(front, 1)[1] + traci.vehicle.getLaneChangeStatePretty(front, -1)[1]
            if tls and tls[0][2] < 15:
                state = tls[0][3]
                if state in "rRyYu":
                    cause = "red"
                elif state == "g":
                    cause = "green-yield"
                else:
                    cause = "green-full"
            elif "strategic" in lc and gap_to_end > 10:
                cause = "lane-change"
            elif gap_to_end < 15:
                cause = "junction"
            if cause == "red":
                continue
            heads.append((lane, cause))
            edge = lane.rsplit("_", 1)[0]
            causes[edge][cause] += 1
            size[edge] = max(size[edge], traci.lane.getLastStepHaltingNumber(lane))
            if edge not in first_seen:
                first_seen[edge] = t
                e = net.getEdge(edge)
                ll = net.convertXY2LonLat(*e.getShape()[-1])
                timeline.append({"t": t, "edge": edge, "name": e.getName() or e.getType(),
                                 "at": f"{ll[1]:.4f},{ll[0]:.4f}", "cause": cause,
                                 "to_node": e.getToNode().getType()})
                h, m = divmod(int(t) // 60, 60)
                print(f"{h:02d}:{m:02d}  new jam head  {cause:<12} {e.getName() or e.getType():<24} "
                      f"{ll[1]:.4f},{ll[0]:.4f}  ({e.getToNode().getType()})  waiting to enter: {pending}")
    traci.close()

    worst = sorted(causes, key=lambda e: -sum(causes[e].values()))[:25]
    summary = []
    print("\nWorst places (minutes as a non-red jam head):")
    for edge in worst:
        e = net.getEdge(edge)
        ll = net.convertXY2LonLat(*e.getShape()[-1])
        row = {"edge": edge, "name": e.getName() or e.getType(), "at": f"{ll[1]:.4f},{ll[0]:.4f}",
               "minutes": sum(causes[edge].values()) * a.every / 60, "max_queue": size[edge],
               "causes": dict(causes[edge]), "to_node": e.getToNode().getType()}
        summary.append(row)
        print(f"  {row['minutes']:5.0f} min  queue {row['max_queue']:>3}  {row['name']:<24} {row['at']}  "
              f"{row['to_node']:<14} {dict(causes[edge])}")
    (SIM / "jam_report.json").write_text(json.dumps({"timeline": timeline, "worst": summary}, indent=1),
                                         encoding="utf-8")


if __name__ == "__main__":
    main()
