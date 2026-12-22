"""Run the Macleod PM peak with several seeds and check it against the counts.

GEH = sqrt(2 (M - C)^2 / (M + C)), with M the simulated hourly flow (averaged
over seeds) and C the counted hourly flow. Target: GEH < 5 on at least 85%
of counted road-directions, for each peak hour (4-5 pm and 5-6 pm).

Writes sim/macleod/calibration.json (every site, every hour) and
docs/data/calibration.json (summary + per-site results for the map).

Run:  .venv/Scripts/python scripts/calibrate.py [--seeds 5]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import sumo

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
BIN = Path(sumo.SUMO_HOME) / "bin"
BEGIN_H, END_H = 15, 19
CHECK_HOURS = (16, 17)
TIMINGS = SIM / "timings_estimated.add.xml"   # Webster estimates (scripts/estimate_timings.py)          # 4-5 pm and 5-6 pm; 3-4 pm is warm-up


def geh(m: float, c: float) -> float:
    return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c > 0 else 0.0


def run(seed: int, tag: str, extra: list[str], end_h: int = END_H) -> subprocess.Popen:
    out = SIM / "runs" / tag / f"seed{seed}"
    out.mkdir(parents=True, exist_ok=True)
    add = out / "outputs.add.xml"
    add.write_text(f'<additional>\n  <edgeData id="hourly" period="3600" begin="{BEGIN_H * 3600}" '
                   f'file="edgedata.xml" excludeEmpty="true"/>\n</additional>\n', encoding="utf-8")
    args = [str(BIN / "sumo"), "-n", str(SIM / "macleod.net.xml"), "-r", str(SIM / "demand.rou.xml"),
            "-a", ",".join(str(x) for x in [add, *([TIMINGS] if TIMINGS.exists() and "--no-timings" not in extra else [])]), "-b", str(BEGIN_H * 3600), "-e", str(end_h * 3600),
            "--seed", str(seed), "--time-to-teleport", "300", "--ignore-route-errors",
            # A car stuck in a junction box for 20 s stops blocking crossing traffic,
            # and half the drivers re-check their route every 2 minutes using recent
            # travel times, the way real drivers avoid a jam they can see.
            "--ignore-junction-blocker", "20",
            "--device.rerouting.probability", "0.5", "--device.rerouting.period", "120",
            "--device.rerouting.adaptation-steps", "18",
            "--no-step-log", "--no-warnings", "--duration-log.statistics",
            "--statistic-output", str(out / "stats.xml"),
            "--tripinfo-output", str(out / "tripinfo.xml"), *[x for x in extra if x != "--no-timings"]]
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)


def read_flows(path: Path) -> dict[tuple[int, str], float]:
    flows = {}
    for iv in ET.parse(path).getroot().iter("interval"):
        h = int(float(iv.get("begin")) // 3600)
        for e in iv.iter("edge"):
            # cars that start their trip on the edge count too (routeSampler counts them)
            flows[(h, e.get("id"))] = float(e.get("entered") or 0) + float(e.get("departed") or 0)
    return flows


def main() -> None:  # noqa: C901
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--tag", default="today")
    ap.add_argument("--end-h", type=int, default=END_H, help="stop early for quick tests")
    ap.add_argument("--extra", nargs=argparse.REMAINDER, default=[])
    a = ap.parse_args()

    seeds = list(range(1, a.seeds + 1))
    par = max(1, min(len(seeds), (os.cpu_count() or 2) - 1))
    print(f"Running {len(seeds)} seeds, {par} at a time ({BEGIN_H}:00-{END_H}:00)...")
    pending, procs = list(seeds), []
    while pending or procs:
        while pending and len(procs) < par:
            s = pending.pop(0)
            procs.append((s, run(s, a.tag, a.extra, a.end_h)))
        s, p = procs.pop(0)
        _, err = p.communicate()
        if p.returncode:
            raise SystemExit(f"seed {s} failed:\n{err[-2000:]}")
        print(f"  seed {s} done")

    sites = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    runs = [read_flows(SIM / "runs" / a.tag / f"seed{s}" / "edgedata.xml") for s in seeds]
    hours = [h for h in CHECK_HOURS if h < a.end_h] or [BEGIN_H]
    results, per_hour = [], {h: [] for h in hours}
    for site in sites:
        for h in hours:
            c = site["hourly"][str(h)] if isinstance(next(iter(site["hourly"])), str) else site["hourly"][h]
            sims = [r.get((h, site["edge"]), 0.0) for r in runs]
            m = statistics.mean(sims)
            g = geh(m, c)
            per_hour[h].append(g)
            results.append({"section": site["section"], "road": site["road"], "dir": site["dir"],
                            "edge": site["edge"], "hour": h, "count": c, "sim": round(m),
                            "sim_sd": round(statistics.pstdev(sims)), "geh": round(g, 2),
                            "count_year": site["year"], "split": site["source"]})

    # Network-wide stats, averaged over seeds
    def stat(path, tag, attr):
        el = ET.parse(path).getroot().find(tag)
        return float(el.get(attr)) if el is not None else float("nan")
    st = [SIM / "runs" / a.tag / f"seed{s}" / "stats.xml" for s in seeds]
    summary = {
        "seeds": len(seeds),
        "hours": [f"{h}:00-{h + 1}:00" for h in hours],
        "geh_pass_pct": {f"{h}:00": round(100 * sum(g < 5 for g in gs) / len(gs), 1) for h, gs in per_hour.items()},
        "sites": len(sites),
        "teleports_mean": round(statistics.mean(stat(p, "teleports", "total") for p in st)),
        "trips_mean": round(statistics.mean(stat(p, "vehicleTripStatistics", "count") for p in st)),
        "mean_trip_s": round(statistics.mean(stat(p, "vehicleTripStatistics", "duration") for p in st)),
        "mean_wait_s": round(statistics.mean(stat(p, "vehicleTripStatistics", "waitingTime") for p in st)),
        "vehicles_not_inserted": round(statistics.mean(stat(p, "vehicles", "waiting") for p in st)),
    }
    out = {"summary": summary, "results": results}
    (SIM / f"calibration_{a.tag}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    worst = sorted(results, key=lambda r: -r["geh"])[:12]
    print("Worst sites:")
    for r in worst:
        print(f"  {r['hour']}:00 {r['section']:<11} {r['dir']} count {r['count']:>5} sim {r['sim']:>5} GEH {r['geh']}")


if __name__ == "__main__":
    main()
