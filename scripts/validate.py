"""Hold-out validation: check a run against data we do NOT calibrate on.

Calibration fits hourly flows to the City's flow-map counts (GEH). This script
checks other things, so a good GEH score can't hide a wrong model:

  1. Permanent count stations inside the network (City 15-minute counts, recent
     weekdays): hourly volume per direction, the direction split, and the
     15-minute shape inside the scored hour.
  2. Macleod Trail corridor travel time, NB and SB, against free flow at the
     posted limit (HCM level of service bands). No measured PM travel time is
     public for this stretch, so this is a plausibility check only.
  3. Stability across seeds: GEH<5 spread, flow and travel-time scatter.

See plan/validation.md for what each check means and where the numbers come from.

Run:
  .venv/Scripts/python scripts/validate.py --fetch                 # (re)download the references
  .venv/Scripts/python scripts/validate.py sim/macleod/runs/exp/wave40      # all seeds wave40_s*
  .venv/Scripts/python scripts/validate.py sim/macleod/runs/exp/wave40_s1   # one run

15-minute checks need ed15.xml: run experiment.py with --detail.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
REFS = SIM / "validation_refs.json"
API = "https://data.calgary.ca/resource"
COUNTS_15MIN = "vuyp-sbjp"   # Traffic Counts at Permanent stations (15-min)
STATIONS = "sqwx-tjsy"       # Permanent count station locations
HOURS = range(14, 19)        # fetched window, local time
MONTHS = {1, 2, 3, 4, 5, 6, 9, 10, 11}  # skip summer holidays and December
COVID = {2020, 2021}

# Pass/fail thresholds (our choices, explained in plan/validation.md)
GEH_OK = 5.0           # hourly station volume
SPLIT_OK = 0.05        # direction share, absolute
GEH15_OK = 5.0         # 15-min bins, compared as hourly rates
SEED_GEH5_RANGE = 10   # percentage points, max-min of GEH<5 across seeds
SEED_FLOW_CV = 0.05    # median coefficient of variation of counted-road flows
SEED_TT_CV = 0.10      # corridor travel time
HCM_BANDS = [(0.80, "A"), (0.67, "B"), (0.50, "C"), (0.40, "D"), (0.30, "E"), (0.0, "F")]


def geh(m: float, c: float) -> float:
    return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0


# ---------------------------------------------------------------- references
def fetch() -> None:
    import requests
    import sumolib

    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    xmin, ymin, xmax, ymax = net.getBoundary()
    w, s = net.convertXY2LonLat(xmin, ymin)
    e, n = net.convertXY2LonLat(xmax, ymax)
    st = requests.get(f"{API}/{STATIONS}.json", params={"$limit": 1000}, timeout=120).json()
    inside = [r for r in st if r.get("longitude")
              and w <= float(r["longitude"]) <= e and s <= float(r["latitude"]) <= n]
    out = {"fetched": dt.date.today().isoformat(),
           "source": f"https://data.calgary.ca/d/{COUNTS_15MIN} (15-min counts), "
                     f"https://data.calgary.ca/d/{STATIONS} (station locations)",
           "rule": "weekdays, months " + ",".join(map(str, sorted(MONTHS))) + ", 2020-21 skipped, "
                   "last 3 years with data, days with a zero 15-min count in 14-19h dropped, median per bin",
           "stations": []}
    for r in inside:
        name = f"{r['first_road']} {r['address_mod']} {r['second_road']}".title()
        seg = {"N": r.get("segment_id_nb"), "S": r.get("segment_id_sb")}
        dirs = {}
        for d, sid in seg.items():
            if not sid or sid == "0":
                continue
            rows = requests.get(f"{API}/{COUNTS_15MIN}.csv", timeout=300, params={
                "$select": "id,study_date,volume",
                "$where": f"segment_id='{sid}' AND date_extract_hh(study_date) between {HOURS[0]} and {HOURS[-1]}",
                "$limit": 500000}).text
            seen, bydate = set(), defaultdict(dict)
            for row in csv.DictReader(io.StringIO(rows)):
                if row["id"] in seen:  # the dataset repeats rows
                    continue
                seen.add(row["id"])
                t = dt.datetime.fromisoformat(row["study_date"][:19])
                if t.weekday() >= 5 or t.month not in MONTHS or t.year in COVID:
                    continue
                bydate[t.date()][(t.hour - HOURS[0]) * 4 + t.minute // 15] = float(row["volume"] or 0)
            if not bydate:
                continue
            last = max(bydate).year
            nb = len(HOURS) * 4
            days = {k: v for k, v in bydate.items() if k.year > last - 3
                    and len(v) == nb and min(v.values()) > 0}
            if len(days) < 20:
                print(f"  {name} {d}: only {len(days)} good days, skipped")
                continue
            bins = [[days[k][i] for k in days] for i in range(nb)]
            dirs[d] = {"segment_id": sid, "days": len(days),
                       "from": min(days).isoformat(), "to": max(days).isoformat(),
                       "start_hour": HOURS[0],
                       "per_15min": [round(statistics.median(b), 1) for b in bins],
                       "q25": [round(statistics.quantiles(b, n=4)[0], 1) for b in bins],
                       "q75": [round(statistics.quantiles(b, n=4)[2], 1) for b in bins]}
            print(f"  {name} {d}: {len(days)} days {min(days)}..{max(days)}, "
                  f"16-17h median {sum(dirs[d]['per_15min'][8:12]):.0f}/h")
        if dirs:
            out["stations"].append({"name": name, "road": r["first_road"],
                                    "lon": float(r["longitude"]), "lat": float(r["latitude"]),
                                    "condition": r.get("condition"), "directions": dirs})
    REFS.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"wrote {REFS.relative_to(ROOT)}: {len(out['stations'])} stations")


# ---------------------------------------------------------------- run data
def read_meandata(path: Path) -> tuple[dict[float, dict[str, dict]], str]:
    txt = path.read_text(encoding="utf-8")
    m = re.search(r'<net-file value="([^"]+)"', txt)
    out = {}
    for blk in re.finditer(r'<interval begin="([\d.]+)"(.*?)</interval>', txt, flags=re.S):
        out[float(blk.group(1))] = {e.group(1): dict(re.findall(r'(\w+)="([^"]*)"', e.group(2)))
                                    for e in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', blk.group(2))}
    return out, (m.group(1) if m else str(SIM / "macleod.net.xml"))


def flow(d: dict, edge: str) -> float:
    x = d.get(edge, {})
    return float(x.get("entered", 0)) + float(x.get("departed", 0))


class Net:
    """The bits of the network the checks need, cached per file."""
    _cache: dict[str, "Net"] = {}

    def __init__(self, path: str):
        import sumolib
        self.net = sumolib.net.readNet(path)

    @classmethod
    def get(cls, path: str) -> "Net":
        if path not in cls._cache:
            print(f"(reading {Path(path).name})", file=sys.stderr)
            cls._cache[path] = Net(path)
        return cls._cache[path]

    @staticmethod
    def heading(edge) -> str:
        sh = edge.getShape()
        return "N" if sh[-1][1] > sh[0][1] else "S"

    def station_edge(self, lon: float, lat: float, road: str, d: str):
        x, y = self.net.convertLonLat2XY(lon, lat)
        word = road.split()[0].lower()
        cands = [(dist, e) for e, dist in self.net.getNeighboringEdges(x, y, r=80)
                 if word in (e.getName() or "").lower() and self.heading(e) == d
                 and e.allows("passenger")]
        return min(cands, key=lambda t: t[0])[1] if cands else None

    def near_same_road(self, edge, r: float = 60.0) -> set[str]:
        """Ids of same-name, same-direction edges within r m of the edge's middle."""
        sh = edge.getShape()
        x, y = sh[len(sh) // 2]
        return {e.getID() for e, _ in self.net.getNeighboringEdges(x, y, r=r)
                if e.getName() == edge.getName() and self.heading(e) == self.heading(edge)}

    def corridor(self, d: str):
        """Macleod Trail through the network in direction d: (edges, free-flow s, length m)."""
        edges = [e for e in self.net.getEdges() if "macleod" in (e.getName() or "").lower()
                 and self.heading(e) == d and e.allows("passenger") and e.getFunction() != "internal"]
        ys = lambda e: (e.getFromNode().getCoord()[1] + e.getToNode().getCoord()[1]) / 2
        a, b = (min(edges, key=ys), max(edges, key=ys))
        if d == "S":
            a, b = b, a
        path, _ = self.net.getShortestPath(a, b, vClass="passenger")
        path = path or []
        on = sum(e.getLength() for e in path if "macleod" in (e.getName() or "").lower())
        L = sum(e.getLength() for e in path)
        ff = sum(e.getLength() / e.getSpeed() for e in path)
        return path, ff, L, on / L if L else 0


def hcm(ratio: float) -> str:
    return next(g for t, g in HCM_BANDS if ratio > t or t == 0.0)


# ---------------------------------------------------------------- checks
class Report:
    def __init__(self):
        self.rows = []

    def add(self, check: str, result: str, ok: bool | None, note: str = ""):
        self.rows.append((check, result, ok, note))
        tag = {True: "PASS", False: "FAIL", None: "INFO"}[ok]
        print(f"  [{tag}] {check:<40} {result}{('   ' + note) if note else ''}")


def check_run(run: Path, refs: dict, rep: Report) -> dict:
    hourly, netfile = read_meandata(run / "ed.xml")
    begins = sorted(hourly)
    hb = begins[-1]
    hour = int(hb // 3600)
    d = hourly[hb]
    q = None
    if (run / "ed15.xml").exists():
        q, _ = read_meandata(run / "ed15.xml")
    net = Net.get(netfile)
    sites = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    target = {s["edge"]: s["hourly"][str(int(sorted(hourly)[-1] // 3600))] for s in sites}
    out = {"hour": hour, "flows": {s["edge"]: flow(d, s["edge"]) for s in sites}}
    g = [geh(flow(d, s["edge"]), s["hourly"][str(hour)]) for s in sites]
    out["geh5"] = 100 * sum(x < 5 for x in g) / len(g)
    print(f"\n{run.name}: scored hour {hour}:00-{hour + 1}:00 (calibration GEH<5 {out['geh5']:.0f}%, "
          f"for reference only)")

    # 1. permanent stations
    for st in refs["stations"]:
        split_sim, split_ref = {}, {}
        # Did calibration use this station's own profile (hourly shape and N/S split)?
        word = st["road"].split()[0].lower()
        profile_used = any("measured" in s["source"] and word in s["source"].lower() for s in sites)
        for dname, ref in st["directions"].items():
            e = net.station_edge(st["lon"], st["lat"], st["road"], dname)
            label = f"{st['name']} {dname}B"
            if e is None:
                rep.add(label, "no matching edge in network", None)
                continue
            i0 = (hour - ref["start_hour"]) * 4
            if i0 < 0 or i0 + 4 > len(ref["per_15min"]):
                rep.add(label, f"hour {hour} outside reference window", None)
                continue
            c = sum(ref["per_15min"][i0:i0 + 4])
            m = flow(d, e.getID())
            cal = sorted(net.near_same_road(e) & set(target))
            tag = (f"calibrated edge, flow-map target {target[cal[0]]:.0f}/h" if cal else "hold-out edge")
            rep.add(f"{label} volume", f"sim {m:.0f}/h vs station {c:.0f}/h  GEH {geh(m, c):.1f}",
                    geh(m, c) < GEH_OK,
                    f"[{e.getID()}, {tag}; station median of {ref['days']} weekdays {ref['from'][:4]}-{ref['to'][:4]}]")
            split_sim[dname], split_ref[dname] = m, c
            if q is not None:
                sim15 = [flow(q.get(hb + 900 * k, {}), e.getID()) for k in range(4)]
                ref15 = ref["per_15min"][i0:i0 + 4]
                g15 = [geh(4 * a, 4 * b) for a, b in zip(sim15, ref15)]
                phf = lambda v: sum(v) / (4 * max(v)) if max(v) else 0
                rep.add(f"{label} 15-min", "sim " + "/".join(f"{x:.0f}" for x in sim15)
                        + "  ref " + "/".join(f"{x:.0f}" for x in ref15)
                        + f"  PHF {phf(sim15):.2f} vs {phf(ref15):.2f}  max GEH {max(g15):.1f}",
                        max(g15) < GEH15_OK)
            else:
                rep.add(f"{label} 15-min", "skipped (no ed15.xml; rerun experiment.py with --detail)", None)
        if len(split_ref) == 2 and sum(split_sim.values()) > 0:
            ss = split_sim["N"] / sum(split_sim.values())
            sr = split_ref["N"] / sum(split_ref.values())
            rep.add(f"{st['name']} NB share", f"sim {ss:.0%} vs station {sr:.0%}", abs(ss - sr) <= SPLIT_OK,
                    "[not hold-out: calibration used this station's split]" if profile_used
                    else "[hold-out: calibration assumed 50/50]")

    # 2. corridor travel time
    out["tt"] = {}
    for dname in ("N", "S"):
        path, ff, L, frac = net.corridor(dname)
        t, missing = 0.0, 0
        for e in path:
            x = d.get(e.getID())
            if x and "traveltime" in x:
                t += float(x["traveltime"])
            else:
                t += e.getLength() / e.getSpeed()
                missing += 1
        out["tt"][dname] = t
        ratio = ff / t if t else 0
        rep.add(f"Macleod {dname}B travel time ({L / 1000:.1f} km)",
                f"{t / 60:.1f} min, {3.6 * L / t:.0f} km/h, {ratio:.0%} of free flow -> HCM LOS {hcm(ratio)}",
                None, f"(free flow {ff / 60:.1f} min; {frac:.0%} of path on Macleod"
                      + (f"; {missing} edges without data" if missing else "") + ")")
    return out


def stability(results: list[dict], rep: Report) -> None:
    print(f"\nAcross {len(results)} seeds:")
    g5 = [r["geh5"] for r in results]
    rep.add("GEH<5 range across seeds", f"{min(g5):.0f}-{max(g5):.0f}% (spread {max(g5) - min(g5):.0f} pts)",
            max(g5) - min(g5) <= SEED_GEH5_RANGE)
    cvs = []
    for edge in results[0]["flows"]:
        v = [r["flows"][edge] for r in results]
        mu = statistics.mean(v)
        if mu > 50:
            cvs.append(statistics.stdev(v) / mu)
    cvs.sort()
    rep.add("Counted-road flow scatter", f"median CV {statistics.median(cvs):.1%}, worst {cvs[-1]:.1%}",
            statistics.median(cvs) <= SEED_FLOW_CV)
    for dname in ("N", "S"):
        v = [r["tt"][dname] for r in results]
        cv = statistics.stdev(v) / statistics.mean(v)
        rep.add(f"Macleod {dname}B travel-time scatter",
                f"{min(v) / 60:.1f}-{max(v) / 60:.1f} min, CV {cv:.1%}", cv <= SEED_TT_CV)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="*", help="run folders, or a prefix NAME that expands to NAME_s*")
    ap.add_argument("--fetch", action="store_true", help="download the reference data first")
    a = ap.parse_args()
    if a.fetch:
        fetch()
    if not a.runs:
        return
    refs = json.loads(REFS.read_text(encoding="utf-8"))
    runs: list[Path] = []
    for r in a.runs:
        p = Path(r)
        if (p / "ed.xml").exists():
            runs.append(p)
        else:
            runs += sorted(x for x in p.parent.glob(p.name + "_s*") if (x / "ed.xml").exists())
    if not runs:
        sys.exit("no run folders with ed.xml found")
    rep = Report()
    results = [check_run(r, refs, rep) for r in runs]
    if len(results) > 1:
        stability(results, rep)
    n_pass = sum(ok is True for *_, ok, _ in rep.rows)
    n_fail = sum(ok is False for *_, ok, _ in rep.rows)
    print(f"\n{n_pass} pass, {n_fail} fail, {sum(ok is None for *_, ok, _ in rep.rows)} info")


if __name__ == "__main__":
    main()
