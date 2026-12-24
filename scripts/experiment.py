"""Quick A/B experiments: run variants side by side on the same demand.

Each variant is a name plus extra SUMO options (and optionally a different
route or additional file). Runs 3-4 pm (or --hours) in parallel and reports,
per variant: GEH at the counted roads for the last simulated hour, trips
finished, cars removed as stuck, and cars still waiting to get in.

Run:  .venv/Scripts/python scripts/experiment.py base "jb5=--ignore-junction-blocker 5" ...
      (the base options always apply; a variant's options are added after them)

Shared CPU budget: every SUMO job, from any checkout or worktree on this PC,
takes one of SUMO_SLOTS (default 12) slots in ~/.sumo-slots before it starts,
and waits if none is free, so parallel experiment threads don't swamp the PC.
Results are also appended to sim/macleod/runs/results.csv.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import datetime as dt
import hashlib
import json
import os
import time
import math
import re
import shlex
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import shutil

import sumo
from rebuild import sha as content_sha   # review 25: hash from the root element, LF line ends

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
BIN = Path(sumo.SUMO_HOME) / "bin"
BASE = ["--time-to-teleport", "300", "--ignore-junction-blocker", "20",
        "--device.rerouting.probability", "0.5", "--device.rerouting.period", "120",
        # Review 10: rerouted cars used the plain fastest path from an 18 s
        # speed average, while the planned routes use priority factor 3, so
        # rerouting sent 16.5% of vehicle-km down local streets (plan: 10.8%).
        # Same cost rule as the plan, a 5 min average, and a 20% gain needed
        # (SUMO reroutes only if oldTime / newTime > factor).
        "--weights.priority-factor", "3", "--device.rerouting.adaptation-steps", "300",
        "--device.rerouting.threshold.factor", "1.25", "--no-step-log", "--no-warnings",
        "--duration-log.statistics"]


FROZEN: dict = {}    # source path -> (content hash, frozen copy)
HASHES: dict = {}    # variant -> {"net", "routes", "tls"} content hashes
LANEMIX: dict = {}   # variant -> departLane counts in its routes
NETS: dict = {}      # variant -> the network file it ran on


class _Done:   # a finished run, for --rescore
    returncode = 0

    def wait(self):
        return 0

    def poll(self):
        return 0


SLOTS = int(os.environ.get("SUMO_SLOTS", "12"))
SLOT_DIR = Path.home() / ".sumo-slots"


def _alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return bool(ok) and code.value == 259              # STILL_ACTIVE


def running_sumo() -> int:
    """SUMO processes running on this PC, whoever started them."""
    if os.name != "nt":
        r = subprocess.run(["pgrep", "-c", "-x", "sumo"], capture_output=True, text=True)
        return int(r.stdout.strip() or 0)
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq sumo.exe", "/NH"], capture_output=True, text=True)
    return sum(1 for l in r.stdout.splitlines() if l.lower().startswith("sumo.exe"))


def take_slot() -> Path:
    """Block until one of the shared slots is free (and fewer than SLOTS SUMO
    processes are running in total, counting ones started outside this
    queue); return its lock file."""
    SLOT_DIR.mkdir(exist_ok=True)
    while True:
        if running_sumo() >= SLOTS:
            time.sleep(10)
            continue
        for i in range(SLOTS):
            f = SLOT_DIR / f"slot{i:02d}.lock"
            try:
                fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode()); os.close(fd)
                return f
            except FileExistsError:
                try:
                    pid = int(f.read_text() or 0)
                except (OSError, ValueError):
                    continue
                if pid and not _alive(pid):       # left behind by a crashed run
                    try:
                        f.unlink()
                    except OSError:
                        pass
        time.sleep(5)


def mark_slot(f: Path, pid: int) -> None:
    f.write_text(str(pid))                          # the slot belongs to the SUMO process now


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="+", help='"name=--opt val ..." or just "name"')
    ap.add_argument("--hours", type=float, default=1.0)
    ap.add_argument("--seeds", type=int, default=1, help="run each variant this many times (SUMO --seed 1..N) and average")
    ap.add_argument("--routes", default=str(SIM / "demand.rou.xml"))
    ap.add_argument("--note", default="", help="free text for the results table")
    ap.add_argument("--diag", action="store_true",
                    help="seed 1 also writes tripinfo.xml (unfinished trips too), 15-min lane data (lanes15.xml) "
                         "and every car's route with edge exit times (vehroutes.xml.gz, for turn counts), for reviews")
    ap.add_argument("--sites", default=str(SIM / "count_sites.json"),
                    help="count-site file to score against (default: the audited 73 in count_sites.json)")
    ap.add_argument("--detail", action="store_true",
                    help="also write 15-minute edge data (ed15.xml), used by validate.py and jam_map.py")
    ap.add_argument("--fcd-sample", type=float, default=0.0, metavar="P",
                    help="also record second-by-second positions (fcd.xml.gz, lon/lat) for a random "
                         "share P of the cars (e.g. 0.02), used by drive_trips.py; off by default")
    ap.add_argument("--rescore", action="store_true",
                    help="score finished runs again (e.g. with another --sites file); runs no SUMO, writes no results row")
    ap.add_argument("--seed-from", type=int, default=1,
                    help="first SUMO seed (review 25: quote a headline on fresh seeds, e.g. 6 with --seeds 5)")
    ap.add_argument("--max-parallel", type=int, default=6,
                    help="most SUMO jobs this run holds at once (leaves slots for other threads)")
    a = ap.parse_args()
    b, e = 15 * 3600, int(15 * 3600 + a.hours * 3600)
    last_h = int((e - 1) // 3600)
    procs = []
    jobs = []
    for v in a.variants:
        name, _, opts = v.partition("=")
        for k in range(a.seed_from, a.seed_from + a.seeds):
            jobs.append((name, opts, k))
    scale_of: dict[str, float] = {}
    for name, opts, k in jobs:
        out = SIM / "runs" / "exp" / (name if a.seeds == 1 and a.seed_from == 1 else f"{name}_s{k}")
        if a.rescore:
            if not (out / "ed.xml").exists():
                raise SystemExit(f"--rescore: {out} has no ed.xml")
            rj = json.loads((out / "run.json").read_text(encoding="utf-8")) if (out / "run.json").exists() else {}
            HASHES.setdefault(name, rj.get("hashes") or {"net": "?", "routes": "?", "tls": "?"})
            NETS.setdefault(name, rj.get("frozen", {}).get("net") or rj.get("net") or str(SIM / "macleod.net.xml"))
            LANEMIX.setdefault(name, {"free": "?", "best": "?"})
            procs.append(((name, k), out, _Done(), None))
            continue
        out.mkdir(parents=True, exist_ok=True)
        diag = a.diag and k == a.seed_from   # review 14: lane data and turn counts for one seed of every run
        q = (f'<edgeData id="q" period="900" begin="{b}" file="ed15.xml" excludeEmpty="true"/>'
             if a.detail or diag else "")
        if diag:
            q += f'<laneData id="l15" period="900" begin="{b}" file="lanes15.xml" excludeEmpty="true"/>'
        (out / "o.add.xml").write_text(
            f'<additional><edgeData id="h" period="3600" begin="{b}" file="ed.xml" excludeEmpty="true"/>{q}</additional>\n',
            encoding="utf-8")
        extra = shlex.split(opts)
        # --scale X runs X times the demand; score against X times the counts
        scale_of[name] = float(extra[extra.index("--scale") + 1]) if "--scale" in extra else 1.0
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
                "-b", str(b), "-e", str(e), "--seed", str(k), *base, "--statistic-output", str(out / "stats.xml"), *extra]
        fcd_p = a.fcd_sample or (0.02 if diag else 0.0)   # review 17: the diag seed feeds the drive-it page
        if diag:   # warnings on, so every car the model moved on is on record with its lane and time
            args = [x for x in args if x != "--no-warnings"] + ["--log", str(out / "sumo.log")]
        if fcd_p > 0:  # a small sample of cars, position every second, gzipped
            args += ["--fcd-output", str(out / "fcd.xml.gz"), "--fcd-output.geo",
                     "--fcd-output.attributes", "x,y,speed,lane",
                     "--device.fcd.probability", str(fcd_p), "--device.fcd.deterministic"]
        if diag:   # every trip, including the ones still driving or waiting to get in at the end
            args += ["--tripinfo-output", str(out / "tripinfo.xml"), "--tripinfo-output.write-unfinished",
                     # each car's edges with the time it left each one: turn counts per hour
                     "--vehroute-output", str(out / "vehroutes.xml.gz"), "--vehroute-output.exit-times",
                     "--vehroute-output.write-unfinished"]
        # Review 25: run frozen copies, so a rebuild during the queue wait can't change what an
        # arm reads; hash them by content (same build = same hash in any folder).
        frozen = {}
        for role, path_ in (("net", net), ("routes", routes), ("tls", adds[0])):
            if path_ not in FROZEN:
                h_ = content_sha(Path(path_))[:12]
                dst = SIM / "runs" / "frozen" / f"{h_}{''.join(Path(path_).suffixes)}"
                if not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path_, dst.with_suffix(dst.suffix + ".tmp")); dst.with_suffix(dst.suffix + ".tmp").replace(dst)
                FROZEN[path_] = (h_, str(dst))
            frozen[role] = FROZEN[path_]
        args = [frozen["net"][1] if x == net else frozen["routes"][1] if x == routes else x for x in args]
        args[args.index("-a") + 1] = ",".join([frozen["tls"][1], *adds[1:]])
        HASHES[name] = {r_: h_ for r_, (h_, _) in frozen.items()}
        NETS[name] = frozen["net"][1]
        if name not in LANEMIX:
            t_ = Path(routes).read_text(encoding="utf-8")
            LANEMIX[name] = {v_: t_.count(f'departLane="{v_}"') for v_ in ("free", "best")}
            print(f"  {name}: net {HASHES[name]['net']}, routes {HASHES[name]['routes']}, signals {HASHES[name]['tls']}; "
                  f"departLane free {LANEMIX[name]['free']}, best {LANEMIX[name]['best']}")
        # what was run, so jam_map.py / drive_trips.py can find the right network
        net_sha = hashlib.sha256(Path(net).read_bytes()).hexdigest()[:16]
        (out / "run.json").write_text(json.dumps({"net": net, "net_sha256": net_sha, "hashes": HASHES[name],
                                                  "frozen": {r_: f_ for r_, (_, f_) in frozen.items()}, "routes": routes, "additional": adds,
                                                  "begin": b, "end": e, "seed": k, "args": args}, indent=1),
                                      encoding="utf-8")
        while sum(1 for *_, q, _s in procs if q.poll() is None) >= a.max_parallel:
            time.sleep(5)
        slot = take_slot()
        # Review 27: stderr to a file. A pipe read only after every launch filled at about 4 kB on
        # the --diag seed (warnings on), and SUMO blocked holding its slot.
        with (out / "sumo.err").open("w", encoding="utf-8") as errf:
            p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=errf, text=True)
        mark_slot(slot, p.pid)
        procs.append(((name, k), out, p, slot))
    sites = json.loads(Path(a.sites).read_text(encoding="utf-8"))
    sites_sha = content_sha(Path(a.sites))[:12]
    # Review 29: a site edge missing from an arm's network used to score as 0 cars, silently.
    import sumolib as _sl
    for net_file in sorted(set(NETS.values())):
        _n = _sl.net.readNet(net_file)
        gone = [f"{s_.get('section', '')} {s_.get('dir', '')} ({s_['edge']})" for s_ in sites if not _n.hasEdge(s_['edge'])]
        if gone:
            raise SystemExit(f"count sites missing from {Path(net_file).name}: {', '.join(map(str, gone))}")
    # Entrance sites (review 12): the site edge is where cars enter the map, so
    # its count mostly measures the demand file, not the simulation.
    import sumolib
    _net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    entrance = {s_["edge"] for s_ in sites if _net.hasEdge(s_["edge"]) and not _net.getEdge(s_["edge"]).getIncoming()}
    failed: dict[str, int] = {}
    print(f"{'variant':<14} {'GEH<5':>6} {'GEH<10':>7} {'sim/count':>9} {'trips':>7} {'stuck':>6} {'not in':>7}")
    res: dict[str, list] = {}
    site_flows: dict[str, dict[int, list]] = {}   # variant -> seed -> flow per site (review 16)
    counts = None
    notin_of: dict[str, dict[int, int]] = {}
    for (name, k), out, p, slot in procs:
        p.wait()
        err = (out / "sumo.err").read_text(encoding="utf-8", errors="replace")
        try:
            if slot:
                slot.unlink()
        except OSError:
            pass
        if p.returncode:
            print(f"{name:<14} FAILED: {err.strip().splitlines()[-1] if err.strip() else p.returncode}")
            failed[name] = failed.get(name, 0) + 1
            continue
        txt = (out / "ed.xml").read_text(encoding="utf-8")
        d = None
        for blk in re.finditer(r'<interval begin="([\d.]+)" end="([\d.]+)"(.*?)</interval>', txt, flags=re.S):
            if int(float(blk.group(1)) // 3600) == last_h and float(blk.group(2)) - float(blk.group(1)) >= 3599:
                d = {m.group(1): dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
                     for m in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', blk.group(3))}
        if d is None:   # review 29: a missing or short scored hour used to score as zeros
            print(f"{name:<14} FAILED: seed {k} has no full {last_h}:00 hour in ed.xml")
            failed[name] = failed.get(name, 0) + 1
            continue
        g, g_in, sm, sc = [], [], 0.0, 0.0
        fl, cs = [], []
        for s in sites:
            c = s["hourly"][str(last_h)] * scale_of.get(name, 1.0)
            x = d.get(s["edge"], {})
            m = float(x.get("entered", 0)) + float(x.get("departed", 0))
            fl.append(m); cs.append(c)
            g.append(math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0)
            if s["edge"] not in entrance:
                g_in.append(g[-1])
            sm += m; sc += c
        site_flows.setdefault(name, {})[k] = fl
        notin_of.setdefault(name, {})[k] = int(ET.parse(out / "stats.xml").getroot().find("vehicles").get("waiting"))
        ti = out / "tripinfo.xml"
        if ti.exists():   # review 17: what the score hides
            w5 = d20 = 0; wmax = 0.0
            for _, el in ET.iterparse(ti):
                if el.tag == "tripinfo":
                    dd = float(el.get("departDelay", 0)); wmax = max(wmax, dd); w5 += dd > 300
                    d20 += float(el.get("arrival", 0)) < 0 and float(el.get("duration", 0)) > 1200
                    el.clear()
            rt = ET.parse(out / "stats.xml").getroot()
            print(f"{'':<14} seed {k}: waited over 5 min to get in {w5}; still driving after 20 min {d20}; "
                  f"longest wait to get in {wmax / 60:.0f} min; moved on {rt.find('teleports').get('total')}")
        counts = counts or {}
        counts[name] = cs
        r = ET.parse(out / "stats.xml").getroot()
        res.setdefault(name, []).append((100 * sum(x < 5 for x in g) / len(g), 100 * sum(x < 10 for x in g) / len(g),
                                         sm / sc, int(r.find('vehicleTripStatistics').get('count')),
                                         int(r.find('teleports').get('total')), int(r.find('vehicles').get('waiting')),
                                         100 * sum(x < 5 for x in g_in) / max(1, len(g_in))))
    for name in failed:
        if name not in res:
            print(f"{name:<14} all {failed[name]} seed(s) FAILED")
    for name, rows in res.items():
        m = [sum(c) / len(rows) for c in zip(*rows)]
        spread = f"  (GEH<5 range {min(x[0] for x in rows):.0f}-{max(x[0] for x in rows):.0f}%)" if len(rows) > 1 else ""
        print(f"{name:<14} {m[0]:5.0f}% {m[1]:6.0f}% {m[2]:9.2f} {m[3]:7.0f} {m[4]:6.0f} {m[5]:7.0f}{spread}"
              f"  [without {len(entrance)} entrance sites: {m[6]:.0f}%]"
              + (f"  ** {failed[name]} seed(s) FAILED and are not in the average **" if failed.get(name) else ""))
        # Review 16: seed noise. Sites passing in every seed, GEH<5 on the seed-mean flow, mean GEH.
        sf = site_flows[name]; cs = counts[name]
        geh = lambda m_, c_: math.sqrt(2 * (m_ - c_) ** 2 / (m_ + c_)) if m_ + c_ else 0.0
        every = sum(all(geh(sf[k_][i], c) < 5 for k_ in sf) for i, c in enumerate(cs))
        meanf = [sum(sf[k_][i] for k_ in sf) / len(sf) for i in range(len(cs))]
        on_mean = sum(geh(f_, c) < 5 for f_, c in zip(meanf, cs))
        mean_geh = sum(geh(f_, c) for f_, c in zip(meanf, cs)) / len(cs)
        print(f"{'':<14} sites passing in every seed: {every}/{len(cs)}; on the seed-mean flow: {on_mean}/{len(cs)} "
              f"({100 * on_mean / len(cs):.0f}%); mean GEH {mean_geh:.2f}")
        if a.rescore:
            continue
        table = SIM / "runs" / "results.csv"
        new = not table.exists()
        with table.open("a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["when", "variant", "seeds", "hours", "scored_hour", "geh5", "geh5_min", "geh5_max",
                            "geh10", "sim_over_count", "trips", "stuck", "not_in", "options", "note"])
            opts = next((v.partition("=")[2] for v in a.variants if v.partition("=")[0] == name), "") or "(base)"
            w.writerow([dt.datetime.now().isoformat(timespec="minutes"), name, len(rows), a.hours, f"{last_h}:00",
                        f"{m[0]:.1f}", f"{min(x[0] for x in rows):.1f}", f"{max(x[0] for x in rows):.1f}",
                        f"{m[1]:.1f}", f"{m[2]:.3f}", round(m[3]), round(m[4]), round(m[5]), opts,
                        (a.note + f" | sites={Path(a.sites).name} geh5_no_entrance={m[6]:.1f} failed={failed.get(name, 0)}"
                         f" every_seed={every} on_mean={on_mean} mean_geh={mean_geh:.2f}"
                         f" seeds={a.seed_from}-{a.seed_from + a.seeds - 1} sites_sha={sites_sha} net={HASHES[name]['net']} routes={HASHES[name]['routes']}"
                         f" tls={HASHES[name]['tls']} lanes=free:{LANEMIX[name]['free']}/best:{LANEMIX[name]['best']}").strip(" |")])
    # Review 16 decision rule, against the first variant, seed by seed (same seeds = common random numbers)
    names = list(res)
    first = a.variants[0].partition("=")[0]
    if len(names) > 1 and (first not in res or failed.get(first)):
        print(f"no verdicts: the reference arm {first} has failed seeds")   # review 29: never a silent new reference
        names = []
    if len(names) > 1 and len(res[first]) < 3:
        print("no verdicts: the seed rule needs 3 or more seeds")
        names = []
    if len(names) > 1:
        ref = names[0]
        g5 = lambda name_, k_: 100 * sum(geh(f_, c) < 5 for f_, c in zip(site_flows[name_][k_], counts[name_])) / len(counts[name_])
        for name in names[1:]:
            ks = sorted(set(site_flows[ref]) & set(site_flows[name]))
            dif = [g5(name, k_) - g5(ref, k_) for k_ in ks]
            if not dif:
                continue
            mean = sum(dif) / len(dif)
            same = all(x_ > 0 for x_ in dif) or all(x_ < 0 for x_ in dif)
            verdict = ("better" if mean > 0 else "worse") if same and abs(mean) >= 4 else \
                      "neutral on the score: decide on the target sites' flows"
            print(f"{name} vs {ref}: GEH<5 per seed {', '.join(f'{x_:+.0f}' for x_ in dif)} (mean {mean:+.1f}) -> {verdict}")
            # Review 25 rule (adopted Dec 23, before r26 was read): better if GEH<5 is up >= 2.5, or
            # mean GEH down >= 0.22 with GEH<5 not down; guards: at most one seed lower, not-in up
            # <= 150, no site from 5/5 to 0/5, no failed seed.
            mg = lambda name_, k_: sum(geh(f_, c) for f_, c in zip(site_flows[name_][k_], counts[name_])) / len(counts[name_])
            dmg = sum(mg(name, k_) - mg(ref, k_) for k_ in ks) / len(ks)
            dni = sum(notin_of[name][k_] - notin_of[ref][k_] for k_ in ks) / len(ks)
            passes = lambda name_, i_: sum(geh(site_flows[name_][k_][i_], counts[name_][i_]) < 5 for k_ in ks)
            lost = [i_ for i_ in range(len(counts[ref])) if passes(ref, i_) == len(ks) and passes(name, i_) == 0]
            guards = []
            if sum(x_ < 0 for x_ in dif) > 1: guards.append(f"{sum(x_ < 0 for x_ in dif)} seeds lower")
            if dni > 150: guards.append(f"not-in +{dni:.0f}")
            if lost: guards.append(f"{len(lost)} site(s) from all seeds to none")
            if failed.get(name) or failed.get(ref): guards.append("a seed failed")
            gain = mean >= 2.5 or (dmg <= -0.22 and mean >= 0)
            loss = mean <= -2.5 or (dmg >= 0.22 and mean <= 0)
            v25 = ("better" if gain and not guards else "worse" if loss else
                   f"held by guards ({'; '.join(guards)})" if gain else "neutral")
            print(f"{'':<14} review 25 rule: GEH<5 {mean:+.1f}, mean GEH {dmg:+.2f}, not-in {dni:+.0f} -> {v25}")
            # Review 29: which sites flipped, by how much, and whether the gain is all "on the line"
            sid = [f"{s_.get('section', s_['edge'])} {s_.get('dir', '')}".strip() for s_ in sites]
            mf = lambda name_, i_: sum(site_flows[name_][k_][i_] for k_ in ks) / len(ks)
            flips, edge_only = [], True
            for i_ in range(len(counts[ref])):
                pr, pn = passes(ref, i_), passes(name, i_)
                if pr == pn:
                    continue
                c_ = counts[ref][i_]
                gr, gn = geh(mf(ref, i_), c_), geh(mf(name, i_), c_)
                edge_only &= 4 <= gr <= 6 and 4 <= gn <= 6
                unstable = 0 < pr < len(ks)
                flips.append(f"{sid[i_]} {pr}->{pn}/{len(ks)} ({mf(ref, i_):.0f}->{mf(name, i_):.0f} vs {c_:.0f}, "
                             f"GEH {gr:.1f}->{gn:.1f}{', unstable in the reference' if unstable else ''})")
            if flips:
                print(f"{'':<14} sites that changed: " + "; ".join(flips)
                      + ("  -> all on the line (GEH 4-6)" if edge_only else ""))


if __name__ == "__main__":
    main()
