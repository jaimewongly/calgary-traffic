"""Read one run folder the same way for every picture (review 17, section 4c).

Both jam_map.py and drive_trips.py import this. It answers, per car:
when it wanted to leave, when it got onto the map, how long it waited
outside, which entrance it used, whether it was still driving at the end,
and, for the cars that never got onto the map at all, the same from the
route file.

    from run_reader import Run
    r = Run(Path("sim/macleod/runs/exp/myrun"))
    r.has_trips            # False if the run has no tripinfo.xml (made without --diag)
    r.cars                 # id -> Car, every car that got onto the map
    r.never                # list of Car that never got onto the map
    r.waiting_at(t)        # entrance edge -> cars waiting outside at time t
    r.totals()             # the headline numbers at the end of the run

Rules (section 4c of review 17):
- a car's row is its <tripinfo>; got in at `depart`, wanted to leave at
  `depart - departDelay`, entrance = `departLane` without the lane suffix;
- still driving at the end: `arrival="-1"` (then duration = time so far);
- never got in: in the route file with depart before the run's end, and no
  tripinfo row. Entrance = first edge of the route. Waited so far = end - depart;
- cross-check: the never-in count must equal `waiting` in stats.xml
  (stats.xml's `loaded` also counts cars SUMO read ahead of the end time, so
  `loaded - inserted` can be a few dozen higher; both are reported).
"""
from __future__ import annotations

import gzip
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"

WAIT_LONG = 300        # s: "waited over 5 minutes to get in"
DRIVE_LONG = 1200      # s: "had been driving over 20 minutes"
NO_DIAG = "Waiting cars are not shown: this run was made without --diag."
FOOTER = ("The model covers only this part of the city. When a road at the edge is full, cars that want to "
          "enter wait outside. A long wait at an entrance means the model has a problem there (often too many "
          "cars sent to that entrance), not that the real street has a 90-minute queue.")


class ReaderError(RuntimeError):
    pass


# Review 26 (finding 4): the page builders read the network, route file and signal plan the run used, not
# whatever main's working files hold today, and check each against a recorded hash before drawing anything.
#   run.json "frozen": {"net": path, "routes": path, "tls": path}   the content-hashed copies the run used
#   run.json "hashes": {"net": sha, "routes": sha, "tls": sha}        rebuild.sha() of each (content hash)
# A run older than those fields (r25 and before) must be given the frozen copies on the command line
# (--net, --routes, --signals); they are then checked against the adopted model's lock (data/inputs.lock.json).
LOCK = ROOT / "data" / "inputs.lock.json"
LOCK_KEYS = {"net": "sim/macleod/macleod.net.xml", "routes": "sim/macleod/demand.rou.xml",
             "tls": "sim/macleod/timings_estimated.add.xml"}
FLAGS = {"net": "--net", "routes": "--routes", "tls": "--signals"}


def repo_path(p: str | Path) -> Path:
    """a path from run.json or the command line: relative paths are relative to the repository root
    (where experiment.py runs), whatever folder the command is run from."""
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def short_sha(p: Path) -> str:
    import sys
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    from rebuild import sha   # the same hash the rebuild lock uses: without SUMO's 'generated on' line
    key = str(p.resolve())
    if key not in _SHA:
        _SHA[key] = sha(p)[:12]
    return _SHA[key]


_SHA: dict[str, str] = {}


def checked_inputs(meta: dict, given: dict[str, Path | None], need: tuple[str, ...] = ("net", "routes")) \
        -> dict[str, tuple[Path, str]]:
    """kind -> (path, 12-character hash) for each input in `need`, each checked; stops (ReaderError) if one is
    missing, has no recorded hash, or differs from it."""
    frozen, hashes = meta.get("frozen") or {}, meta.get("hashes") or {}
    lock = None
    out = {}
    for kind in need:
        src = given.get(kind) or frozen.get(kind)
        if not src:
            raise ReaderError(f"no {kind} file: run.json has no frozen copy, so pass {FLAGS[kind]} with the frozen "
                              f"copy the run used (sim/macleod/runs/frozen/). Main's working file is not used.")
        p = repo_path(src)
        if not p.exists():
            raise ReaderError(f"{kind} file {p} not found")
        want = hashes.get(kind)
        whence = "run.json"
        if not want:
            if lock is None:
                lock = json.loads(LOCK.read_text(encoding="utf-8"))["outputs"] if LOCK.exists() else {}
            want, whence = lock.get(LOCK_KEYS[kind]), "the adopted model's lock (run.json has no hashes)"
        if not want:
            raise ReaderError(f"no recorded hash for the {kind} file, in run.json or {LOCK.name}")
        h = short_sha(p)
        n = min(len(want), 12)
        if h[:n] != want[:n]:
            raise ReaderError(f"{kind} file {p.name} hashes to {h}, but {whence} says {want[:12]}: "
                              "it is not the file the run used")
        print(f"  {kind}: {p.name} {h} matches {whence}")
        out[kind] = (p, h)
    return out


@dataclass
class Car:
    id: str
    wanted: float                 # when it wanted to leave
    entrance: str                 # edge id it entered (or would have entered) by
    got_in: float | None = None   # None: never got onto the map
    arrival: float | None = None  # None: still driving at the end (or never got in)
    duration: float = 0.0         # on the road (so far)
    route_length: float = 0.0     # metres driven (so far)
    waiting_time: float = 0.0     # stood still on the road
    time_loss: float = 0.0
    sampled: bool = False         # in the FCD sample
    edges: list[str] = field(default_factory=list)   # planned route (never-in cars only)

    @property
    def in_map(self) -> bool:
        return self.got_in is not None

    @property
    def still_driving(self) -> bool:
        return self.got_in is not None and self.arrival is None

    def wait_outside(self, end: float) -> float:
        return (self.got_in if self.got_in is not None else end) - self.wanted


def _fnum(s: str | None, default: float = 0.0) -> float:
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def _open(path: Path):
    return gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb")


class Run:
    def __init__(self, run: Path, check: bool = True, routes: Path | None = None, net: Path | None = None,
                 signals: Path | None = None, need: tuple[str, ...] = ("net", "routes")):
        self.path = Path(run)
        if not (self.path / "run.json").exists():
            raise ReaderError(f"no run.json in {self.path}: cannot tell which network and routes the run used")
        self.meta = json.loads((self.path / "run.json").read_text(encoding="utf-8"))
        self.begin = float(self.meta.get("begin", 54000))
        self.end = float(self.meta.get("end", 61200))
        self.inputs = checked_inputs(self.meta, {"net": net, "routes": routes, "tls": signals}, need)
        self.net_path = self.inputs["net"][0] if "net" in self.inputs else None
        self.routes_path = self.inputs["routes"][0] if "routes" in self.inputs else None
        self.net_sha = self.inputs["net"][1] if "net" in self.inputs else ""
        self.signals_path = self.inputs["tls"][0] if "tls" in self.inputs else None
        self.stats = self._read_stats()
        self.cars: dict[str, Car] = {}
        self.never: list[Car] = []
        self.planned: int = 0          # cars in the route file wanting to leave before the end
        self.has_trips = (self.path / "tripinfo.xml").exists()
        self.log_path = self.path / "sumo.log" if (self.path / "sumo.log").exists() else None
        if self.has_trips:
            self._read_tripinfo()
            self._read_routes()
            if check:
                self.check()

    # ---- reading ----
    def _read_stats(self) -> dict:
        p = self.path / "stats.xml"
        out = {}
        if not p.exists():
            return out
        r = ET.parse(p).getroot()
        v, tp = r.find("vehicles"), r.find("teleports")
        if v is not None:
            out.update({k: int(_fnum(v.get(k))) for k in ("loaded", "inserted", "running", "waiting")})
        if tp is not None:
            out["teleports"] = int(_fnum(tp.get("total")))
        return out

    def _read_tripinfo(self) -> None:
        with open(self.path / "tripinfo.xml", "rb") as fh:
            for _, el in ET.iterparse(fh, events=("end",)):
                if el.tag != "tripinfo":
                    continue
                g = el.get
                dep, dly = _fnum(g("depart")), _fnum(g("departDelay"))
                arr = _fnum(g("arrival"), -1)
                lane = g("departLane") or ""
                self.cars[g("id")] = Car(
                    id=g("id"), wanted=dep - dly, entrance=lane.rsplit("_", 1)[0] if "_" in lane else lane,
                    got_in=dep, arrival=None if arr < 0 else arr, duration=_fnum(g("duration")),
                    route_length=_fnum(g("routeLength")), waiting_time=_fnum(g("waitingTime")),
                    time_loss=_fnum(g("timeLoss")), sampled="fcd_" in (g("devices") or ""))
                el.clear()

    _VEH = re.compile(r'<(?:vehicle|trip|flow)\s[^>]*?\bid="([^"]+)"[^>]*?\bdepart="([^"]+)"')
    _EDGES = re.compile(r'<route\b[^>]*?\bedges="([^"]+)"')

    def _read_routes(self) -> None:
        """The route file, up to the run's end: who never got in, and their planned route."""
        if self.routes_path is None or not self.routes_path.exists():
            raise ReaderError(f"route file {self.routes_path} (from run.json) not found: cannot count the cars "
                              "that never got onto the map")
        cur = None
        with _open(self.routes_path) as fh:
            for raw in fh:
                line = raw.decode("utf-8", "replace")
                m = self._VEH.search(line)
                if m:
                    dep = _fnum(m.group(2), -1)
                    if dep >= self.end:
                        break                      # route files are sorted by depart
                    cur = None
                    if dep >= 0:
                        self.planned += 1
                        if m.group(1) not in self.cars:
                            cur = Car(id=m.group(1), wanted=dep, entrance="")
                            self.never.append(cur)
                    m2 = self._EDGES.search(line)  # route on the same line (trips with from=)
                    if cur is not None and m2:
                        cur.edges = m2.group(1).split(); cur.entrance = cur.edges[0]; cur = None
                    continue
                if cur is not None:
                    m2 = self._EDGES.search(line)
                    if m2:
                        cur.edges = m2.group(1).split(); cur.entrance = cur.edges[0]; cur = None

    def check(self) -> None:
        if "waiting" not in self.stats:
            return
        n, w = len(self.never), self.stats["waiting"]
        if n != w:
            raise ReaderError(
                f"cross-check failed: {n:,} cars in the route file have no tripinfo row, but stats.xml says "
                f"{w:,} were still waiting to get in (loaded {self.stats.get('loaded', 0):,} - inserted "
                f"{self.stats.get('inserted', 0):,} = {self.stats.get('loaded', 0) - self.stats.get('inserted', 0):,}). "
                f"Has the route file {self.routes_path} changed since the run?")

    # ---- questions ----
    def waiting_at(self, t: float) -> dict[str, int]:
        """entrance -> cars waiting outside at time t (wanted to leave by t, not yet in)."""
        out: dict[str, int] = {}
        for c in list(self.cars.values()) + self.never:
            if c.wanted <= t and (c.got_in is None or c.got_in > t):
                out[c.entrance] = out.get(c.entrance, 0) + 1
        return out

    def totals(self) -> dict:
        got = list(self.cars.values())
        return {
            "wanted": len(got) + len(self.never),
            "got_in": len(got),
            "arrived": sum(1 for c in got if c.arrival is not None),
            "still_driving": sum(1 for c in got if c.still_driving),
            "driving_long": sum(1 for c in got if c.still_driving and c.duration > DRIVE_LONG),
            "waited_long": sum(1 for c in got if c.wanted < c.got_in - WAIT_LONG),
            "never_in": len(self.never),
            "longest_wait": max([c.wait_outside(self.end) for c in got + self.never] or [0]),
            "moved_on": self.stats.get("teleports"),
        }

    def stats_line(self) -> str:
        """The three totals from stats.xml, for runs without tripinfo."""
        s = self.stats
        if not s:
            return "no stats.xml"
        return (f"{s.get('inserted', 0):,} cars got onto the map, {s.get('running', 0):,} were still driving at "
                f"the end, {s.get('waiting', 0):,} were still waiting to get in")

    def moved_on(self, stuck_only: bool = False) -> list[tuple[float, str, str, str]]:
        """(time, lane, vehicle, reason) for each car the model lifted off the road, from sumo.log. Reason is
        "stuck" (waited too long: jam, yield or wrong lane) or "crash" (a collision). Review 30: 29 of seed 1's
        119 lifts were crashes, drawn as cars that stood 5 minutes. stuck_only keeps the "stuck" ones."""
        out = []
        if self.log_path is None:
            return out
        rx = re.compile(r"Teleporting vehicle '([^']+)'; ([^,]*?),.*?lane='([^']*)'.*?time=(\d+(?:\.\d+)?)")
        with open(self.log_path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "Teleporting vehicle" in line and "lane='" in line:
                    m = rx.search(line)
                    if m:
                        why = "crash" if "collision" in m.group(2) else "stuck" if "waited too long" in m.group(2) \
                            else None
                        if why is None:
                            raise ReaderError(f"sumo.log: a lift of an unknown kind: {line.strip()[:160]}")
                        if why == "stuck" or not stuck_only:
                            out.append((float(m.group(4)), m.group(3), m.group(1), why))
        return out

    def last_routes(self, ids: set[str]) -> dict[str, tuple[list[str], list[float]]]:
        """id -> (edges, exit times) of the car's last route in vehroutes.xml.gz (-1 = not yet left)."""
        p = next((q for q in [self.path / "vehroutes.xml.gz", self.path / "vehroutes.xml"] if q.exists()), None)
        out: dict[str, tuple[list[str], list[float]]] = {}
        if p is None or not ids:
            return out
        rx_id = re.compile(r'<vehicle\s[^>]*?\bid="([^"]+)"')
        rx_r = re.compile(r'<route\b(?![^>]*replaced)[^>]*?\bedges="([^"]+)"(?:[^>]*?\bexitTimes="([^"]+)")?')
        cur = None
        with _open(p) as fh:
            for raw in fh:
                line = raw.decode("utf-8", "replace")
                if "<vehicle" in line:
                    m = rx_id.search(line)
                    cur = m.group(1) if m and m.group(1) in ids else None
                elif cur is not None and "<route" in line:
                    m = rx_r.search(line)
                    if m:
                        out[cur] = (m.group(1).split(), [_fnum(x, -1) for x in (m.group(2) or "").split()])
                elif cur is not None and "</vehicle>" in line:
                    cur = None
        return out

    def plan_entries(self, net, begin: float, end: float, step: float) -> dict[float, dict[str, int]]:
        """Planned cars per edge per time slice: each car's route from the route file, driven at the limit.
        slice start -> edge -> cars that would have entered it in that slice."""
        out: dict[float, dict[str, int]] = {}
        if self.routes_path is None or not self.routes_path.exists():
            return out
        ff = {e.getID(): e.getLength() / max(e.getSpeed(), 1.0) for e in net.getEdges()}
        dep = None
        with _open(self.routes_path) as fh:
            for raw in fh:
                line = raw.decode("utf-8", "replace")
                m = self._VEH.search(line)
                if m:
                    dep = _fnum(m.group(2), -1)
                    if dep >= end:
                        break
                m2 = self._EDGES.search(line)
                if m2 and dep is not None and dep >= 0:
                    t = dep
                    for e in m2.group(1).split():
                        if t >= end:
                            break
                        if t >= begin:
                            k = begin + ((t - begin) // step) * step
                            d = out.setdefault(k, {})
                            d[e] = d.get(e, 0) + 1
                        t += ff.get(e, 5.0)
                    dep = None
        return out


def driving_long_at(run: Run, t: float, long: float = DRIVE_LONG) -> int:
    """cars on the map at time t that had been driving for more than `long` seconds."""
    return sum(1 for c in run.cars.values()
               if c.got_in is not None and c.got_in < t - long and (c.arrival is None or c.arrival > t))
