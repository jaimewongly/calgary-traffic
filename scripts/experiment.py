"""Quick A/B experiments: run variants side by side on the same demand.

Each variant is a name plus extra SUMO options (and optionally a different
route or additional file). Runs 3-4 pm (or --hours) in parallel and reports,
per variant: GEH at the counted roads for the last simulated hour, trips
finished, cars removed as stuck, and cars still waiting to get in.

Run:  .venv/Scripts/python scripts/experiment.py base "jb5=--ignore-junction-blocker 5" ...
      (the base options always apply; a variant's options are added after them)
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shlex
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import sumo

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
BIN = Path(sumo.SUMO_HOME) / "bin"
BASE = ["--time-to-teleport", "300", "--ignore-route-errors", "--ignore-junction-blocker", "20",
        "--device.rerouting.probability", "0.5", "--device.rerouting.period", "120",
        "--device.rerouting.adaptation-steps", "18", "--no-step-log", "--no-warnings",
        "--duration-log.statistics"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="+", help='"name=--opt val ..." or just "name"')
    ap.add_argument("--hours", type=float, default=1.0)
    ap.add_argument("--routes", default=str(SIM / "demand.rou.xml"))
    a = ap.parse_args()
    b, e = 15 * 3600, int(15 * 3600 + a.hours * 3600)
    last_h = int((e - 1) // 3600)
    procs = []
    for v in a.variants:
        name, _, opts = v.partition("=")
        out = SIM / "runs" / "exp" / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "o.add.xml").write_text(
            f'<additional><edgeData id="h" period="3600" begin="{b}" file="ed.xml" excludeEmpty="true"/></additional>\n',
            encoding="utf-8")
        extra = shlex.split(opts)
        routes = a.routes
        adds = [str(SIM / "timings_estimated.add.xml"), str(out / "o.add.xml")]
        # allow per-variant route / additional overrides
        if "-r" in extra:
            i = extra.index("-r"); routes = extra[i + 1]; del extra[i:i + 2]
        net = str(SIM / "macleod.net.xml")
        if "--net" in extra:  # a different network file
            i = extra.index("--net"); net = extra[i + 1]; del extra[i:i + 2]
        if "-t" in extra:  # a different signal-plan file
            i = extra.index("-t"); adds[0] = extra[i + 1]; del extra[i:i + 2]
        if "--add" in extra:
            i = extra.index("--add"); adds.append(extra[i + 1]); del extra[i:i + 2]
        base = list(BASE)
        for opt in [x for x in extra if x.startswith("--")]:
            if opt in base:  # the variant's value replaces the base one
                i = base.index(opt)
                del base[i:i + (2 if i + 1 < len(base) and not base[i + 1].startswith("--") else 1)]
        args = [str(BIN / "sumo"), "-n", net, "-r", routes, "-a", ",".join(adds),
                "-b", str(b), "-e", str(e), *base, "--statistic-output", str(out / "stats.xml"), *extra]
        procs.append((name, out, subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)))
    sites = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    print(f"{'variant':<14} {'GEH<5':>6} {'GEH<10':>7} {'sim/count':>9} {'trips':>7} {'stuck':>6} {'not in':>7}")
    for name, out, p in procs:
        _, err = p.communicate()
        if p.returncode:
            print(f"{name:<14} FAILED: {err.strip().splitlines()[-1] if err.strip() else p.returncode}")
            continue
        txt = (out / "ed.xml").read_text(encoding="utf-8")
        d = {}
        for blk in re.finditer(r'<interval begin="([\d.]+)"(.*?)</interval>', txt, flags=re.S):
            if int(float(blk.group(1)) // 3600) == last_h:
                d = {m.group(1): dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
                     for m in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', blk.group(2))}
        g, sm, sc = [], 0.0, 0.0
        for s in sites:
            c = s["hourly"][str(last_h)]
            x = d.get(s["edge"], {})
            m = float(x.get("entered", 0)) + float(x.get("departed", 0))
            g.append(math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0)
            sm += m; sc += c
        r = ET.parse(out / "stats.xml").getroot()
        print(f"{name:<14} {100 * sum(x < 5 for x in g) / len(g):5.0f}% {100 * sum(x < 10 for x in g) / len(g):6.0f}% "
              f"{sm / sc:9.2f} {r.find('vehicleTripStatistics').get('count'):>7} "
              f"{r.find('teleports').get('total'):>6} {r.find('vehicles').get('waiting'):>7}")


if __name__ == "__main__":
    main()
