"""Known-answer test: saturation flow at one isolated signal.

A straight 3-lane road, 60 km/h, a signal with a 60 s green / 60 s red cycle,
and far more demand than it can serve, so a queue is always waiting. During
green a lane should discharge about 1,800 cars per hour of green (textbook
saturation flow; HCM base 1,900). We count cars crossing the stop line per
lane during green, using the same car type as the Macleod model.

Run:  .venv/Scripts/python tests/saturation/run_test.py [--sigma 0.2] [--tau 1.0]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import warnings
from pathlib import Path

import sumo
import traci

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
BIN = Path(sumo.SUMO_HOME) / "bin"
ROOT = HERE.parents[1]


def build() -> Path:
    (HERE / "t.nod.xml").write_text("""<nodes>
  <node id="a" x="0" y="0"/><node id="s" x="600" y="0" type="traffic_light"/><node id="b" x="1200" y="0"/>
</nodes>""", encoding="utf-8")
    (HERE / "t.edg.xml").write_text("""<edges>
  <edge id="in" from="a" to="s" numLanes="3" speed="16.67"/>
  <edge id="out" from="s" to="b" numLanes="3" speed="16.67"/>
</edges>""", encoding="utf-8")
    net = HERE / "t.net.xml"
    subprocess.run([str(BIN / "netconvert"), "-n", str(HERE / "t.nod.xml"), "-e", str(HERE / "t.edg.xml"),
                    "-o", str(net), "--no-turnarounds", "--tls.cycle.time", "120", "--no-warnings"], check=True)
    return net


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sigma", type=float, default=None)
    ap.add_argument("--tau", type=float, default=None)
    ap.add_argument("--extra", default="", help="extra vType attributes")
    a = ap.parse_args()
    net = build()
    # The model's own car type, with optional overrides
    with open(ROOT / "sim" / "macleod" / "demand.rou.xml", encoding="utf-8") as fh:
        txt = fh.read(20000)
    vt = re.search(r"(<vType id=\"car\"[^>]*/>)", txt).group(1)
    if a.sigma is not None:
        vt = re.sub(r'sigma="[^"]*"', f'sigma="{a.sigma}"', vt)
    if a.tau is not None:
        vt = vt.replace("/>", f' tau="{a.tau}"/>')
    if a.extra:
        vt = vt.replace("/>", f" {a.extra}/>")
    (HERE / "t.rou.xml").write_text(f"""<routes>
  {vt}
  <flow id="f" type="car" begin="0" end="3600" vehsPerHour="9000" from="in" to="out" departLane="random" departSpeed="max"/>
</routes>""", encoding="utf-8")
    traci.start([str(BIN / "sumo"), "-n", str(net), "-r", str(HERE / "t.rou.xml"), "--no-step-log",
                 "--no-warnings", "-e", "3600"])
    tl = traci.trafficlight.getIDList()[0]
    green_s, crossed, prev = 0, 0, {i: set() for i in range(3)}
    for t in range(3600):
        traci.simulationStep()
        green = traci.trafficlight.getRedYellowGreenState(tl)[0] in "Gg"
        for i in range(3):
            vs = set(traci.lane.getLastStepVehicleIDs(f"in_{i}"))
            if t > 600 and green:          # skip warm-up
                crossed += len(prev[i] - vs)
            prev[i] = vs
        if t > 600 and green:
            green_s += 1
    traci.close()
    sat = crossed / 3 / green_s * 3600
    print(f"car type: {vt}")
    print(f"saturation flow: {sat:.0f} cars per hour of green per lane (textbook about 1,800; HCM base 1,900)")


if __name__ == "__main__":
    main()
