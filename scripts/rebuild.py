"""Rebuild the scored model from scratch, with hard stops (review 16).

    python scripts/rebuild.py                 # check inputs, build, re-route, plan, check outputs
    python scripts/rebuild.py --update-lock   # accept new inputs/outputs and rewrite the lock

Steps:
  1. The three inputs that are not in the repo (git-ignored, fetched once) must
     be present and match the hashes in data/inputs.lock.json. Without them the
     build used to carry on quietly: 50/50 targets with no tmc.json, no City
     speed limits with no speeds.geojson, no turn bans with no OSM relations.
     The OSM download is not repeatable (Overpass returns today's map), so the
     lock is what pins it: keep a copy of the file whose hash is in the lock.
  2. build_network.py. Any "  !" line it prints stops the rebuild.
  3. Re-route the committed demand onto the new network (duarouter --repair,
     with warnings on) and report how many vehicles' routes it had to change.
     A large share means the demand needs refitting on this network, not repair.
     Then the adopted trip patch (patch_demand.py, p40).
  4. estimate_timings.py, the Elbow & Sifton plan (patch_signals.py), then SUMO's own check for signal conflicts.
  5. Hash the network, demand and signal plan and compare with the lock.
"""
from __future__ import annotations
import collections

import argparse
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import sumo

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
PY = sys.executable
BIN = Path(sumo.SUMO_HOME) / "bin"
LOCK = ROOT / "data" / "inputs.lock.json"
INPUTS = {   # path -> what it is for and how to get it
    "sim/macleod/macleod.osm.xml": "OSM map with turn restrictions (build_network.py --download; pinned by hash)",
    "data/raw/speeds.geojson": "City speed limits (fetch_data.py)",
    "data/raw/tmc.json": "CalTRACS turning counts for direction splits (fetch_tmc.py)",
}
DEMAND_SRC = SIM / "variants" / "demand_odtp.rou.xml"   # committed fitted demand
MAINLINE_FLOWS = 16   # flows in demand_odtp.rou.xml the rule rewrites (review 35)
GLENMORE_WB_TAIL = ["1389218070", "1389218070-AddedOffRampEdge", "276917739"]   # Glenmore WB past Macleod to the west edge
OUTPUTS = ["sim/macleod/macleod.net.xml", "sim/macleod/demand.rou.xml", "sim/macleod/timings_estimated.add.xml"]


def best_lanes(txt: str, net) -> tuple[str, int, int]:
    """r25 (review 22): cars start in the lane that suits their route (departLane="best"),
    except where the route starts on a motorway or trunk edge, where "best" stacks every car
    in one lane (Glenmore east entrance: 717 waiting). Wrong-lane teleports 43 -> 21."""
    import re as _r
    fast = {e.getID() for e in net.getEdges() if any(t in (e.getType() or "") for t in ("motorway", "trunk"))}
    n = [0, 0]

    def f(m):
        if m.group(3) in fast:
            n[1] += 1
            return m.group(0)
        n[0] += 1
        return m.group(1) + 'departLane="best"' + m.group(2) + m.group(3)
    # vehicles (the repaired demand) and flows (what build_demand.py writes)
    txt = _r.sub(r'(<(?:vehicle|flow) [^>]*?)departLane="free"([^>]*>\s*<route edges=")(\S+)', f, txt)
    left = len(_r.findall(r'<(?:vehicle|flow) [^>]*departLane="free"', txt)) - n[1]
    if left:   # review 25: every free element must have gone through the rule
        raise SystemExit(f"best_lanes: {left} vehicles or flows with departLane=free were not matched")
    return txt, n[0], n[1]


def sha(p: Path) -> str:
    """Content hash (review 25): from the root element on, with CRLF turned to LF, so the
    header comment (date, and this checkout's paths) and line endings don't count. The same
    build hashes the same in any clone, worktree or machine."""
    data = p.read_bytes().replace(b"\r\n", b"\n")
    if p.suffix in (".xml", ".json") or p.name.endswith(".rou.xml"):
        k = 0
        while True:   # skip the <?xml?> line and any comments before the root element
            k = data.find(b"<", k)
            if k < 0 or data[k + 1:k + 2] not in (b"?", b"!"):
                break
            k = data.find(b"?>" if data[k + 1:k + 2] == b"?" else b"-->", k) + 2
        data = data[max(k, 0):] if p.suffix == ".xml" else data
    return hashlib.sha256(data).hexdigest()


def stop(msg: str) -> None:
    print(f"STOP: {msg}")
    sys.exit(1)


def routes_of(path: Path) -> dict[str, tuple[str, int]]:
    """id -> (route edges, vehicles). duarouter writes each flow out as vehicles 'flowid.N'."""
    out = {}
    for _, el in ET.iterparse(path):
        if el.tag in ("vehicle", "flow"):
            r = el.find("route")
            if r is not None:
                out[el.get("id")] = (r.get("edges"), int(float(el.get("number", 1))))
            el.clear()
    return out


def run(args: list[str], what: str) -> str:
    r = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        stop(f"{what} failed:\n{(r.stdout + r.stderr)[-2000:]}")
    return r.stdout + r.stderr


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update-lock", action="store_true", help="write the current hashes to the lock")
    ap.add_argument("--allow-loops", action="store_true", help="report signal-loop nodes but do not stop (known stubs)")
    ap.add_argument("--max-repair", type=float, default=0.15,
                    help="stop if duarouter --repair changes more than this share of routes (default 0.15; review 36: 9.6%% since split fills stopped counting)")
    ap.add_argument("--check", action="store_true",
                    help="build nothing: hash the inputs and the built files and compare them with the lock")
    ap.add_argument("--no-patch", action="store_true",
                    help="stop after step 3 with the unpatched trip plan, the starting point for patch_demand.py")
    a = ap.parse_args()
    lock = json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {"inputs": {}, "outputs": {}}
    if a.check:   # review 25: does this checkout hold exactly the locked model?
        bad = 0
        for kind, rels in (("inputs", list(INPUTS)), ("outputs", OUTPUTS)):
            for rel in rels:
                p = ROOT / rel
                h = sha(p) if p.exists() else None
                want = lock[kind].get(rel)
                ok = h is not None and h == want
                bad += not ok
                print(f"   {'ok ' if ok else 'BAD'} {kind[:-1]:6} {rel}  {(h or 'missing')[:12]}"
                      + ("" if ok else f"  (lock {str(want)[:12]})"))
        if bad:
            stop(f"{bad} file(s) differ from the lock: run rebuild.py to build the locked model")
        print("check ok: this checkout holds the locked model")
        return

    print("1. inputs")
    for rel, why in INPUTS.items():
        p = ROOT / rel
        if not p.exists():
            stop(f"{rel} is missing: {why}")
        h = sha(p)
        want = lock["inputs"].get(rel)
        if want and want != h and not a.update_lock:
            stop(f"{rel} differs from the locked copy ({h[:12]} vs {want[:12]}). "
                 "Restore the locked file, or pass --update-lock to accept it")
        print(f"   ok  {rel}  {h[:12]}")
        lock["inputs"][rel] = h

    print("2. network")
    log = run([PY, "scripts/build_network.py"], "build_network.py")
    bad = [ln for ln in log.splitlines() if ln.lstrip().startswith("!")]
    if bad:
        stop("build_network.py reported problems:\n" + "\n".join(bad))

    # Review 20: a node whose only neighbour is one signal, reached by pieces under 5 m,
    # is part of the signal that a join missed (75 Ave: 11800010708). Cars leave the
    # signal and re-enter it through extra stop lines.
    import sumolib as _sl
    _net = _sl.net.readNet(str(SIM / "macleod.net.xml"))
    KNOWN_LOOPS = {"12202869616"}   # 58 Ave & 1A St stub (review 20): known, carries no cars
    loops = []
    for nd in _net.getNodes():
        if nd.getID() in KNOWN_LOOPS:
            continue
        if nd.getType() in ("traffic_light", "traffic_light_right_on_red", "dead_end"):
            continue
        eds = nd.getIncoming() + nd.getOutgoing()
        if not eds or any(e.getLength() >= 5.0 for e in eds):
            continue
        nbrs = {(e.getFromNode() if e.getToNode() is nd else e.getToNode()).getID() for e in eds}
        if len(nbrs) == 1 and _net.getNode(next(iter(nbrs))).getType().startswith("traffic_light"):
            loops.append(f"{nd.getID()} (next to signal {next(iter(nbrs))})")
    if loops and not a.allow_loops:
        stop("nodes reached only by stubs under 5 m from one signal; add them to that signal's join:\n   "
             + "\n   ".join(loops))
    print("3. demand: re-route onto this network")
    out = SIM / "demand.rou.xml"
    # Edges the new network no longer has (absorbed by a junction join) are dropped from the
    # routes first, so --repair can reconnect around them instead of stopping.
    import re as _re
    known = set(_re.findall(r'<edge id="([^":][^"]*)"', (SIM / "macleod.net.xml").read_text(encoding="utf-8")))
    src_txt = DEMAND_SRC.read_text(encoding="utf-8")
    gone = collections.Counter()

    ends_gone = collections.Counter()
    filled = collections.Counter()
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_network import AERIAL_SPLITS   # only the pieces a split made may fill a gap
    _split_ids = {new for _, new in AERIAL_SPLITS.values()}
    _succ: dict[str, set[str]] = collections.defaultdict(set)
    for a_, b_ in _re.findall(r'<connection from="([^":][^"]*)" to="([^":][^"]*)"', (SIM / "macleod.net.xml").read_text(encoding="utf-8")):
        _succ[a_].add(b_)

    def _keep(m):
        edges = m.group(1).split()
        kept = [e for e in edges if e in known]
        for e in (edges[0], edges[-1]):
            if e not in known:
                ends_gone[e] += 1
        for e in edges:
            if e not in known:
                gone[e] += 1
        # An edge split in the network (AERIAL_SPLITS) leaves a one-edge gap: fill it
        # here rather than count it as a repair. Only when exactly one edge bridges it.
        out = kept[:1]
        for b in kept[1:]:
            a = out[-1]
            if b not in _succ.get(a, ()) and a in _succ:
                mid = [m for m in _succ[a] if m in _split_ids and b in _succ.get(m, ())]
                if len(mid) == 1:
                    out.append(mid[0])
                    filled[mid[0]] += 1
            out.append(b)
        return f'edges="{" ".join(out)}"'
    # Review 35 (adopted after r32/r33): the fitted demand ends some Glenmore WB through trips on
    # the one-lane side exit 53655597, reachable only by leaving at Macleod and coming straight
    # back on (the repair loop through both ramp lefts). Keep them on the mainline exit instead.
    _ml = 0

    def _mainline(m):
        nonlocal _ml
        e = m.group(1).split()
        if e[-1] == "53655597" and "48238002" in e and "40253559" in e:
            _ml += 1
            return 'edges="' + " ".join(e[:e.index("48238002") + 1] + GLENMORE_WB_TAIL) + '"'
        return m.group(0)
    src_txt = _re.sub(r'edges="([^"]*)"', _mainline, src_txt)
    print(f"   Glenmore WB through trips kept on the mainline: {_ml}")
    if _ml != MAINLINE_FLOWS:   # review 36: a silent 0 or 60 would change the demand unseen
        stop(f"mainline rule rewrote {_ml} routes, expected {MAINLINE_FLOWS}: check the fitted demand")
    src_txt = _re.sub(r'edges="([^"]*)"', _keep, src_txt)
    if ends_gone:
        stop("a route's first or last edge is gone from the network (trips would change where they start or end): "
             + ", ".join(f"{e} ({n})" for e, n in ends_gone.most_common(8)))
    src = SIM / "demand_src_clean.rou.xml"
    src.write_text(src_txt, encoding="utf-8")
    if filled:
        print("   split edges filled into routes before repair:",
              ", ".join(f"{e} ({n})" for e, n in filled.most_common(8)))
    if gone:
        print("   edges gone from the network, dropped from routes before repair:",
              ", ".join(f"{e} ({n})" for e, n in gone.most_common(8)))
    rlog = run([str(BIN / "duarouter"), "-n", str(SIM / "macleod.net.xml"), "--route-files", str(src),
                "--repair", "--weights.priority-factor", "3", "-o", str(out), "--no-step-log"], "duarouter")
    (SIM / "macleod.rou.alt.xml").unlink(missing_ok=True)
    (SIM / "demand.rou.alt.xml").unlink(missing_ok=True)
    # The driver settings come from build_demand.DRIVER_VTYPE, not from the committed demand file
    import re as _re
    vt = _re.search(r"DRIVER_VTYPE = \((.*?)\)\n", (ROOT / "scripts" / "build_demand.py").read_text(encoding="utf-8"), _re.S)
    vtype = "".join(_re.findall(r"'([^']*)'", vt.group(1))).replace("\\n", "")
    txt = out.read_text(encoding="utf-8")
    txt, n = _re.subn(r"[ \t]*<vType id=\"car\"[^>]*/>", vtype.rstrip(), txt, count=1)
    if n != 1:
        stop("no car vType in the demand to replace")
    txt, nb, nf = best_lanes(txt, _net)
    out.write_text(txt, encoding="utf-8")
    print(f"   departLane best for {nb} cars, free for {nf} starting on a motorway or trunk")
    print("   drivers:", _re.search(r'lcStrategic="[^"]*".*?impatience="[^"]*"', vtype).group(0))
    # against the cleaned source: dropped edges and filled split edges are not repairs
    before, after = routes_of(src), routes_of(out)
    src.unlink(missing_ok=True)
    n_before = sum(n for _, n in before.values())
    lost = n_before - len(after)
    changed = sum(1 for k, (edges, _) in after.items()
                  if before.get(k.rsplit(".", 1)[0], before.get(k, ("", 0)))[0] != edges)
    share = changed / max(1, n_before)
    warns = sum(1 for ln in rlog.splitlines() if ln.startswith("Warning"))
    print(f"   {n_before} vehicles; repair changed {changed} routes ({100 * share:.1f}%), dropped {lost}; "
          f"{warns} warnings")
    if lost:
        stop(f"duarouter dropped {lost} flows")
    if share > a.max_repair:
        stop(f"repair changed {100 * share:.0f}% of routes: refit the demand on this network")

    if a.no_patch:
        print("stopped before the trip patch: demand.rou.xml is the unpatched plan, not the scored model")
        return
    from patch_demand import patched
    out.write_text(patched(out.read_text(encoding="utf-8")), encoding="utf-8")
    print("   trip patch applied (variants/demand_patch.json.gz)")

    print("4. signal plans")
    tlog = run([PY, "scripts/estimate_timings.py"], "estimate_timings.py")
    if any(ln.lstrip().startswith("!") for ln in tlog.splitlines()):
        stop("estimate_timings.py reported problems:\n" + tlog[-2000:])
    from patch_signals import apply
    apply(SIM / "timings_estimated.add.xml", SIM / "timings_estimated.add.xml")
    chk = run([str(BIN / "sumo"), "-n", str(SIM / "macleod.net.xml"), "-a", str(SIM / "timings_estimated.add.xml"),
               "-e", "1", "--no-step-log"], "sumo check")
    if "'estimated'" in chk:
        stop("SUMO reports conflicts in the estimated plans:\n" + chk[-2000:])

    print("5. outputs")
    same = True
    for rel in OUTPUTS:
        h = sha(ROOT / rel)
        want = lock["outputs"].get(rel)
        tag = "same" if want == h else ("new" if not want else "DIFFERENT")
        same &= tag != "DIFFERENT"
        print(f"   {tag:<9} {rel}  {h[:12]}")
        if a.update_lock or not want:
            lock["outputs"][rel] = h
    lock["repair_changed_share"] = round(share, 4)
    if a.update_lock or not LOCK.exists():
        LOCK.write_text(json.dumps(lock, indent=1) + "\n", encoding="utf-8")
        print(f"   lock written: {LOCK.relative_to(ROOT)}")
    if not same and not a.update_lock:
        stop("outputs differ from the lock: the build is not reproducing the scored model")
    print("rebuild ok")


if __name__ == "__main__":
    main()
