"""Unattended one-knob-at-a-time sweep over global driver and simulation settings.

Each variant changes one thing from the current setup (driver vType attributes
in the demand file, or a SUMO option) and runs through experiment.py, which
queues every SUMO job through the shared slots. Results land in
sim/macleod/runs/results.csv with note=<--tag>.

Why not SPSA or another gradient search: one evaluation is a 2-hour simulation
(~40 min of CPU), and one seed's score is noisy by about +-3 points of GEH<5,
so a gradient estimate needs many seeds per step and wouldn't converge in a
night. A one-at-a-time sweep with 3 seeds per point gives readable answers.

Run:  .venv/Scripts/python scripts/sweep.py --tag sweep1
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"

# (name, vType attribute changes, extra SUMO options)
VARIANTS = [
    ("base", {}, ""),
    ("tau0.8", {"tau": "0.8"}, ""),
    ("tau1.2", {"tau": "1.2"}, ""),
    ("minGap2", {"minGap": "2.0"}, ""),
    ("accel2", {"accel": "2.0"}, ""),
    ("accel3", {"accel": "3.0"}, ""),
    ("sigma0.1", {"sigma": "0.1"}, ""),
    ("sigma0.4", {"sigma": "0.4"}, ""),
    ("assert1", {"lcAssertive": "1"}, ""),
    ("assert3", {"lcAssertive": "3"}, ""),
    ("coop0.5", {"lcCooperative": "0.5"}, ""),
    ("lcLook", {"lcLookaheadLeft": "4", "lcSpeedGainRight": "0.5"}, ""),
    ("impat", {"impatience": "0.5"}, ""),
    ("tele120", {}, "--time-to-teleport 120"),
    ("tele600", {}, "--time-to-teleport 600"),
    ("rr60", {}, "--device.rerouting.period 60"),
    ("rr300", {}, "--device.rerouting.period 300"),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="sweep")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--hours", type=float, default=2.0)
    ap.add_argument("--only", nargs="*", help="run just these variant names")
    ap.add_argument("--max-parallel", type=int, default=4)
    a = ap.parse_args()
    src = (SIM / "demand.rou.xml").read_text(encoding="utf-8")
    vt = re.search(r"<vType [^>]*>", src).group(0)
    out = SIM / "runs" / "sweep"
    out.mkdir(parents=True, exist_ok=True)
    args = []
    for name, attrs, opts in VARIANTS:
        if a.only and name not in a.only:
            continue
        routes = SIM / "demand.rou.xml"
        if attrs:
            new = vt
            for k, v in attrs.items():
                if f' {k}="' in new:
                    new = re.sub(rf' {k}="[^"]*"', f' {k}="{v}"', new)
                else:
                    new = new.replace("<vType ", f'<vType {k}="{v}" ', 1)
            routes = out / f"demand_{name}.rou.xml"
            routes.write_text(src.replace(vt, new, 1), encoding="utf-8")
        args.append(f"{a.tag}-{name}=-r {routes.as_posix()} {opts}".strip())
    cmd = [sys.executable, str(ROOT / "scripts" / "experiment.py"), "--hours", str(a.hours),
           "--seeds", str(a.seeds), "--note", a.tag, "--max-parallel", str(a.max_parallel), *args]
    subprocess.run(cmd, check=False)


if __name__ == "__main__":
    main()
