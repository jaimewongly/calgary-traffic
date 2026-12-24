"""Every number the progress page and the driver sheet print, read from the runs (review 21, finding 4).

    from run_facts import Facts
    f = Facts(runs_dir, "r23_join5_s1")
    f.arm, f.seeds              # "r23_join5", 5
    f.score("r23_join5")        # GEH<5 / GEH<10 per seed and mean, passing in every seed
    f.stats("r23_join5")        # stats.xml of each seed: stuck, collisions, emergency braking
    f.events                    # the diag seed's sumo.log: where cars were moved on, braked, collided
    f.vtype, f.arg(...)         # the drivers and the run's options, as the run used them
    f.result("r18_pushy")       # that variant's row in results.csv (when, stuck, not inserted)

Scores are recomputed from each seed's ed.xml (4-5 pm, entered + departed against
count_sites.json), the same rule experiment.py uses, so a milestone scored before the
count audit is scored here on today's 73 sites. The headline is checked against
results.csv and the run stops if they disagree.
"""
from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_reader import ReaderError, checked_inputs  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
HOUR = 16


class FactsError(RuntimeError):
    pass


def geh(m: float, c: float) -> float:
    return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0


def clock_of(iso: str) -> str:
    """'2026-12-23T13:30' -> 'Dec 23, 1:30 pm'."""
    t = datetime.fromisoformat(iso)
    return f"{t:%b} {t.day}, {(t.hour - 1) % 12 + 1}:{t.minute:02d} {'am' if t.hour < 12 else 'pm'}"


def commit_time(rev: str) -> str:
    """the commit's time, for a log entry that has no run (a page change)."""
    out = subprocess.run(["git", "show", "-s", "--format=%cI", rev], cwd=ROOT, capture_output=True, text=True)
    if out.returncode:
        raise FactsError(f"git show {rev}: {out.stderr.strip()}")
    return clock_of(out.stdout.strip()[:16])


def street(name: str) -> str:
    """'Elbow Drive SW' -> 'Elbow Dr'."""
    short = {"Trail": "Tr", "Drive": "Dr", "Avenue": "Ave", "Street": "St", "Road": "Rd", "Boulevard": "Blvd",
             "Crescent": "Cres"}
    p = name.split()
    if p and p[-1] in ("S", "SW", "SE", "N", "NW", "NE"):
        p = p[:-1]
    return " ".join(short.get(w, w) for w in p)


class Facts:
    def __init__(self, runs: Path, run: str, sites: Path | None = None, net: Path | None = None,
                 routes: Path | None = None):
        self.runs = Path(runs)
        self.exp = self.runs / "exp"
        self.run_name = run
        self.run = self.exp / run
        if not self.run.exists():
            raise FactsError(f"no run folder {self.run}")
        self.arm = re.sub(r"_s\d+$", "", run)
        self.diag_seed = int(run.rsplit("_s", 1)[1])   # review 30: never assume seed 1
        from run_reader import short_sha
        self.sites_path = Path(sites or SIM / "count_sites.json")
        self.sites_sha = short_sha(self.sites_path)
        self.seed_dirs = self.seed_folders(self.arm)
        self.seeds = len(self.seed_dirs)
        self.sites = json.loads(self.sites_path.read_text(encoding="utf-8"))
        self.meta = json.loads((self.run / "run.json").read_text(encoding="utf-8"))
        # review 26 (finding 4): the run's own network and route file, hash-checked; relative paths are
        # resolved against the repository root, the same as run_reader
        try:
            ins = checked_inputs(self.meta, {"net": net, "routes": routes})
        except ReaderError as ex:
            raise FactsError(str(ex))
        (self.net_path, self.net_sha), (self.routes_path, self.routes_sha) = ins["net"], ins["routes"]
        self.results = self._read_results()
        self._scores: dict[str, dict] = {}
        self._net = None
        self._events = None

    # ---- results.csv ----
    def _read_results(self) -> dict[str, dict]:
        p = self.runs / "results.csv"
        if not p.exists():
            raise FactsError(f"no {p}")
        out = {}
        with p.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                out[row["variant"]] = row          # the last row of a variant wins
        return out

    def result(self, variant: str) -> dict:
        if variant not in self.results:
            raise FactsError(f"{variant} is not in results.csv")
        return self.results[variant]

    def when(self, variant: str) -> str:
        return clock_of(self.result(variant)["when"])

    # ---- scores ----
    @staticmethod
    def _flows(ed: Path) -> dict[str, float]:
        # review 30: a seed still running has a half-written ed.xml; say so instead of an XML traceback, and never
        # score a seed that has no 4-5 pm interval as zero cars
        try:
            root = ET.parse(ed).getroot()
        except ET.ParseError as ex:
            raise FactsError(f"{ed.parent.name}: ed.xml is not complete ({ex}); is that seed still running?")
        for iv in root.iter("interval"):
            if int(float(iv.get("begin")) // 3600) == HOUR and float(iv.get("end")) - float(iv.get("begin")) >= 3600:
                return {e.get("id"): float(e.get("entered", 0)) + float(e.get("departed", 0)) for e in iv.iter("edge")}
        raise FactsError(f"{ed.parent.name}: ed.xml has no full {HOUR}:00-{HOUR + 1}:00 interval; is that seed finished?")

    def score(self, arm: str) -> dict:
        """GEH<5 and <10 share per seed, their means, and the sites passing in every seed, on today's sites."""
        if arm in self._scores:
            return self._scores[arm]
        dirs = self.seed_folders(arm)
        dirs = [d for d in dirs if (d / "ed.xml").exists()]
        if not dirs:
            row = self.results.get(arm)
            # without the run folders, results.csv will do if it was scored on today's sites
            if row and "sites=count_sites.json" in row.get("note", ""):
                r = {"seeds": int(row["seeds"]), "g5": float(row["geh5"]), "g10": float(row["geh10"]),
                     "g5_min": float(row["geh5_min"]), "g5_max": float(row["geh5_max"]), "every": None,
                     "from": "results.csv"}
                self._scores[arm] = r
                return r
            raise FactsError(f"no run folders for {arm} under {self.exp}, and results.csv did not score it on "
                             "today's count sites")
        gs = []
        flows = []
        for d in dirs:
            f = self._flows(d / "ed.xml")
            flows.append(f)
            gs.append([geh(f.get(s["edge"], 0.0), s["hourly"][str(HOUR)]) for s in self.sites])
        n = len(self.sites)
        p5 = [100 * sum(g < 5 for g in row) / n for row in gs]
        p10 = [100 * sum(g < 10 for g in row) / n for row in gs]
        every = sum(all(gs[k][i] < 5 for k in range(len(gs))) for i in range(n))
        mean_flow = {s["edge"]: sum(f.get(s["edge"], 0.0) for f in flows) / len(flows) for s in self.sites}
        r = {"seeds": len(dirs), "g5": sum(p5) / len(p5), "g10": sum(p10) / len(p10), "g5_min": min(p5),
             "g5_max": max(p5), "every": every, "per_seed": p5, "gs": gs,
             "seed_ids": [int(d.name.rsplit("_s", 1)[1]) for d in dirs], "mean_flow": mean_flow, "from": "ed.xml"}
        self._scores[arm] = r
        return r

    def check_headline(self) -> None:
        """the adopted arm's score must equal its results.csv row (the agreed headline rule)."""
        s, row = self.score(self.arm), self.result(self.arm)
        if abs(s["g5"] - float(row["geh5"])) > 0.06 or abs(s["g10"] - float(row["geh10"])) > 0.06:
            raise FactsError(f"{self.arm}: recomputed {s['g5']:.1f}/{s['g10']:.1f} but results.csv says "
                             f"{row['geh5']}/{row['geh10']}")
        m = re.search(r"every_seed=(\d+)", row.get("note", ""))
        if m and int(m.group(1)) != s["every"]:
            raise FactsError(f"{self.arm}: {s['every']} sites pass every seed, results.csv says {m.group(1)}")
        if s["seeds"] != int(row["seeds"]):
            raise FactsError(f"{self.arm}: {s['seeds']} seed folders, results.csv says {row['seeds']}")

    # ---- stats.xml ----
    def stats(self, arm: str) -> list[dict]:
        out = []
        for d in self.seed_folders(arm):
            p = d / "stats.xml"
            if not p.exists():
                continue
            r = ET.parse(p).getroot()
            tp, sf, v = r.find("teleports"), r.find("safety"), r.find("vehicles")
            row = {"seed": d.name, **{k: int(float(tp.get(k, 0))) for k in ("total", "jam", "yield", "wrongLane")},
                   "collisions": int(float(sf.get("collisions", 0))), "braking": int(float(sf.get("emergencyBraking", 0))),
                   "inserted": int(float(v.get("inserted", 0))), "waiting": int(float(v.get("waiting", 0)))}
            row["stuck"] = row["jam"] + row["yield"] + row["wrongLane"]
            out.append(row)
        if not out:
            raise FactsError(f"no stats.xml for {arm}")
        return out

    def _edge_attr(self, arm: str, edges: list[str], attr: str) -> float:
        """sum over the edges of one edgeData attribute in the scored hour, mean over the arm's seeds"""
        vals = []
        for d in self.seed_folders(arm):
            if not (d / "ed.xml").exists():
                continue
            try:
                root = ET.parse(d / "ed.xml").getroot()
            except ET.ParseError as ex:
                raise FactsError(f"{d.name}: ed.xml is not complete ({ex}); is that seed still running?")
            iv = next((iv for iv in root.iter("interval") if int(float(iv.get("begin")) // 3600) == HOUR), None)
            if iv is None:
                raise FactsError(f"{d.name}: ed.xml has no {HOUR}:00 interval")
            tot = 0.0
            for e in iv.iter("edge"):
                if e.get("id") in edges:
                    if attr == "flow":
                        tot += float(e.get("entered", 0)) + float(e.get("departed", 0))
                    else:
                        tot += float(e.get(attr, 0))
            vals.append(tot)
        if not vals:
            raise FactsError(f"no ed.xml for {arm}")
        return sum(vals) / len(vals)

    def waiting(self, arm: str, edges: list[str]) -> float:
        return self._edge_attr(arm, edges, "waitingTime")

    def piece_flow(self, arm: str, edges: list[str]) -> float:
        return self._edge_attr(arm, edges, "flow")

    def entrance(self, arm: str, edge: str) -> tuple[int, float]:
        """(cars that got onto the map at an entrance edge in the scored hour, their mean wait outside in s), in the
        arm's first seed, from tripinfo.xml (r38: the Elbow north entrance)"""
        d = self.exp / f"{arm}_s{self.first_seed(arm)}"
        n, waits = 0, []
        for _, el in ET.iterparse(d / "tripinfo.xml"):
            if el.tag == "tripinfo":
                if el.get("departLane", "").rsplit("_", 1)[0] == edge and int(float(el.get("depart")) // 3600) == HOUR:
                    n += 1
                    waits.append(float(el.get("departDelay", 0)))
                el.clear()
        if not n:
            raise FactsError(f"{d.name}: no car got in at {edge} in the scored hour")
        return n, sum(waits) / n

    def seed_folders(self, arm: str) -> list[Path]:
        """<arm>_s<N> folders, by seed. Not a bare glob: 'r34_jam43_s*' also matched r34_jam43_spui_s1..5."""
        pat = re.compile(re.escape(arm) + r"_s(\d+)$")
        return sorted((d for d in self.exp.glob(f"{arm}_s*") if pat.match(d.name)),
                      key=lambda d: int(d.name.rsplit("_s", 1)[1]))

    def first_seed(self, arm: str) -> int:
        """the lowest seed number among the arm's run folders: its diag seed (1 for r1-r27, 6 for r28's fresh seeds)"""
        ids = [int(d.name.rsplit("_s", 1)[1]) for d in self.seed_folders(arm) if (d / "stats.xml").exists()]
        if not ids:
            raise FactsError(f"no stats.xml for {arm}")
        return min(ids)

    def stats_seed(self, arm: str, seed: int) -> dict:
        for r in self.stats(arm):
            if r["seed"] == f"{arm}_s{seed}":
                return r
        raise FactsError(f"no stats.xml for {arm}_s{seed}")

    def span(self, arm: str, key: str) -> tuple[int, int]:
        v = [r[key] for r in self.stats(arm)]
        return min(v), max(v)

    # ---- the network and the diag seed's log ----
    @property
    def net(self):
        if self._net is None:
            import sumolib
            self._net = sumolib.net.readNet(str(self.net_path))
        return self._net

    def lane_street(self, lane: str) -> str:
        """lane id -> short street name ('' if unnamed). Junction-internal lanes take a road at the junction."""
        net = self.net
        if lane.startswith(":"):
            node = lane[1:].rsplit("_", 2)[0]
            if not net.hasNode(node):
                return ""
            names = [e.getName() for e in net.getNode(node).getIncoming() if e.getName()]
            return street(Counter(names).most_common(1)[0][0]) if names else ""
        eid = lane.rsplit("_", 1)[0]
        return street(net.getEdge(eid).getName()) if net.hasEdge(eid) and net.getEdge(eid).getName() else ""

    @property
    def events(self) -> dict:
        """from the diag seed's sumo.log: cars moved on by reason, emergency braking, collisions, with places."""
        if self._events is not None:
            return self._events
        log = self.run / "sumo.log"
        if not log.exists():
            raise FactsError(f"no sumo.log in {self.run}: run it with experiment.py --diag")
        tp = re.compile(r"Teleporting vehicle '[^']+'; (?:waited too long \(([^)]+)\)|(?:junction )?(collision)).*?lane='([^']*)'")
        br = re.compile(r"performs emergency braking on lane '([^']+)' with decel=([\d.]+)")
        moved: dict[str, Counter] = {"jam": Counter(), "wrong lane": Counter(), "yield": Counter()}
        crash, brake, decel, lanes = Counter(), Counter(), [], Counter()
        with log.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = tp.search(line)
                if m:
                    place = self.lane_street(m.group(3)) or "unnamed links"
                    if m.group(2):
                        crash[place] += 1
                        lanes[m.group(3).rsplit("_", 1)[0]] += 1
                    else:
                        moved.setdefault(m.group(1), Counter())[place] += 1
                    continue
                m = br.search(line)
                if m:
                    brake[self.lane_street(m.group(1)) or "unnamed links"] += 1
                    decel.append(float(m.group(2)))
        self._events = {"moved": moved, "crash": crash, "crash_lanes": lanes, "brake": brake,
                        "max_decel": max(decel) if decel else 0.0}
        st = self.stats_seed(self.arm, self.diag_seed)
        for key, reason in (("jam", "jam"), ("wrongLane", "wrong lane"), ("yield", "yield")):
            if sum(moved[reason].values()) != st[key]:
                raise FactsError(f"sumo.log has {sum(moved[reason].values())} '{reason}' moves, stats.xml {st[key]}")
        if sum(crash.values()) != st["collisions"] or sum(brake.values()) != st["braking"]:
            raise FactsError("sumo.log and stats.xml disagree on collisions or emergency braking")
        return self._events

    def site_label(self, site: dict) -> str:
        """'Elbow Dr northbound at 50 Ave': the count site in words, from its piece's own heading and the road it
        meets at its far end (review 30: site codes meant nothing to a reader, and ELBOW4 and SIFTON1 use A and B
        the other way round from the other 71)."""
        import math
        e = self.net.getEdge(site["edge"])
        (x0, y0), (x1, y1) = e.getShape()[0], e.getShape()[-1]
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 360
        way = ["eastbound", "northbound", "westbound", "southbound"][int(((ang + 45) % 360) // 90)]
        own = street(e.getName()) if e.getName() else ""
        cross = ""
        # the nearest junction with another named road: ahead along the road first, then behind
        for step in ("ahead", "behind"):
            cur, seen = e, set()
            for _ in range(6):
                node = cur.getToNode() if step == "ahead" else cur.getFromNode()
                names = [street(q.getName()) for q in node.getIncoming() + node.getOutgoing()
                         if q.getName() and street(q.getName()) != own and q.getFunction() != "internal"]
                if names:
                    cross = Counter(names).most_common(1)[0][0]
                    break
                nxt = [q for q in (node.getOutgoing() if step == "ahead" else node.getIncoming())
                       if q.getFunction() != "internal" and street(q.getName() or "") == own and q.getID() not in seen]
                if not nxt:
                    break
                cur = nxt[0]; seen.add(cur.getID())
            if cross:
                break
        return f"{own or 'an unnamed road'} {way}" + (f" at {cross}" if cross else "")

    # ---- drivers and options, as the run used them ----
    @property
    def vtype(self) -> dict[str, str]:
        rp = self.routes_path
        with rp.open(encoding="utf-8") as fh:
            for line in fh:
                m = re.search(r'<vType\b[^>]*\bid="car"[^>]*>', line)
                if m:
                    return dict(re.findall(r'(\w+)="([^"]*)"', m.group(0)))
        raise FactsError(f"no <vType id=\"car\"> in {rp}")

    def depart_lanes(self) -> Counter:
        """departLane value -> cars, over the whole route file the run used (r25: "best", or "free" where the
        route starts on a motorway or trunk edge)."""
        out: Counter = Counter()
        rx = re.compile(r'<(vehicle|flow)\b[^>]*>')
        with self.routes_path.open(encoding="utf-8") as fh:
            for line in fh:
                m = rx.search(line)
                if m:
                    tag = m.group(0)
                    lane = re.search(r'\bdepartLane="([^"]*)"', tag)
                    n = re.search(r'\bnumber="([^"]*)"', tag) if m.group(1) == "flow" else None
                    out[lane.group(1) if lane else "first"] += int(float(n.group(1))) if n else 1
        return out

    def arg(self, name: str, default: str | None = None) -> str:
        a = self.meta.get("args", [])
        if name in a and a.index(name) + 1 < len(a):
            return a[a.index(name) + 1]
        if default is None:
            raise FactsError(f"the run has no {name}")
        return default

    # ---- the Glenmore weaves and merges (AERIAL_LENGTHS in build_network.py) ----
    def weaves(self) -> dict:
        src = (ROOT / "scripts" / "build_network.py").read_text(encoding="utf-8")
        body = re.search(r"AERIAL_LENGTHS = \{(.*?)\n\}", src, re.S).group(1)
        ids = re.findall(r'"([^"]+)":\s*\d+', body)
        f = None
        for iv in ET.parse(self.run / "ed.xml").getroot().iter("interval"):
            if int(float(iv.get("begin")) // 3600) == HOUR:
                f = {e.get("id"): e for e in iv.iter("edge")}
        sp = [float(f[i].get("speed")) * 3.6 for i in ids if f and i in f and float(f[i].get("entered", 0)) > 0]
        ev = self.events
        stuck = 0
        log = (self.run / "sumo.log").read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"Teleporting vehicle '[^']+'; waited too long[^,]*, lane='([^']*)'", log):
            if m.group(1).rsplit("_", 1)[0] in ids:
                stuck += 1
        return {"pieces": len(sp), "kmh_min": min(sp) if sp else 0.0, "kmh_max": max(sp) if sp else 0.0,
                "stuck": stuck, "crash": sum(n for e, n in ev["crash_lanes"].items() if e in ids)}

    # ---- the site table (site_table.py) ----
    def site_table(self) -> list[dict]:
        p = getattr(self, "tables", self.runs) / f"site_table_{self.arm}.csv"
        if not p.exists():
            raise FactsError(f"no {p.name}: run  python scripts/site_table.py {self.arm}")
        rows = list(csv.DictReader(p.open(encoding="utf-8")))
        s = self.score(self.arm)
        for site, r in zip(self.sites, rows):
            if abs(float(r["sim"]) - s["mean_flow"][site["edge"]]) > 1.0:
                raise FactsError(f"{p.name} is not from these runs: {r['site']} sim {r['sim']}, "
                                 f"runs give {s['mean_flow'][site['edge']]:.0f}")
        if sum(int(r["seeds_passed"]) == s["seeds"] for r in rows) != s["every"]:
            raise FactsError(f"{p.name}: passing-every-seed count differs from the runs")
        return rows
