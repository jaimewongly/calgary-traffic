"""Patch the trip plan instead of refitting it (Dec 27).

A refit (build_demand.py) draws a new plan, and two draws of the same recipe can score 15 points apart. This keeps
main's plan and solves for the smallest set of trips to add and remove, hour by hour, so the counted roads get their
counts. It is a linear programme (scipy HiGHS):

  minimise   misses at the counted roads (in units of sqrt(count), free within GEH about FREE)
           + TURN_W x misses at the City's counted turns (--turns)
           + CHANGE for every trip added or removed
  subject to no road or signal turn going over its practical capacity because of the patch (whatever main's plan
             already puts there is allowed to stay), and no more than START_CAP new trips an hour from one
             street inside the map.

    .venv/Scripts/python scripts/patch_demand.py --pool          # once: a pool of candidate routes
    .venv/Scripts/python scripts/patch_demand.py --out FILE [--turns] [--no-uturns]
    .venv/Scripts/python scripts/patch_demand.py --save FILE     # commit FILE's difference from the unpatched plan

rebuild.py applies the saved difference (variants/demand_patch.json.gz) to the fitted plan, so solve and save against
the unpatched one: rebuild.py --no-patch builds it.

Capacities are build_demand.lane_cap, and for turns its 350 / 450 / 600 per lane, raised to a street's own count.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import sumolib
from scipy.optimize import linprog

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_demand as bd  # noqa: E402
import tmc_turns  # noqa: E402
from rebuild import best_lanes  # noqa: E402

SIM = bd.SIM
BASE = SIM / "demand.rou.xml"
CLEAN = SIM / "candidates.clean.rou.xml"
PATCH = SIM / "variants" / "demand_patch.json.gz"     # the adopted patch (p40)
HOURS = (15, 16, 17, 18)
FREE, TURN_W, CHANGE, START_CAP, FILL = 2.0, 0.1, 0.004, 40.0, 0.9
MAX_POOL = 14000
# U-turns no driver makes, found by reviews 28 and 31 (the network still allows them): Blackfoot NB's left bay at
# 53 Ave SE straight back to Blackfoot SB, and the cut end of 42 Ave SE. --no-uturns takes every such trip out.
UTURNS = [("460544411", "-4450423#11", "460544407#1"), ("453229249", "453229248#0")]
VEH = re.compile(r'[ \t]*<vehicle id="([^"]+)"[^>]*?depart="([\d.]+)"[^>]*>\s*<route edges="([^"]*)"[^>]*/>\s*?</vehicle>\r?\n')


def uturn(r: str) -> bool:
    return any(f" {' '.join(u)} " in f" {r} " for u in UTURNS)


def geh(m, c):
    return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0


def text_sha(txt: str) -> str:
    return hashlib.sha256(txt[txt.index("<routes"):].encode()).hexdigest()


def save_patch(new: Path) -> None:
    """PATCH = what turns BASE into `new`: ids to drop, and trips to add."""
    old_t, new_t = BASE.read_text(encoding="utf-8"), new.read_text(encoding="utf-8")
    old = {m.group(1): m.group(0) for m in VEH.finditer(old_t)}
    now = {m.group(1): m for m in VEH.finditer(new_t)}
    if any(i in old and old[i] != m.group(0) for i, m in now.items()):
        sys.exit("a kept trip differs between the two plans")
    routes, add = {}, []
    for i, m in now.items():
        if i not in old:
            lane = re.search(r'departLane="(\w+)"', m.group(0)).group(1)
            add.append([i, m.group(2), lane, routes.setdefault(m.group(3), len(routes))])
    d = {"base": text_sha(old_t), "result": text_sha(new_t), "drop": [i for i in old if i not in now], "routes": list(routes), "add": add}
    PATCH.write_bytes(gzip.compress(json.dumps(d, separators=(",", ":")).encode(), 9, mtime=0))
    if text_sha(patched(old_t)) != d["result"]:
        sys.exit("the saved patch does not reproduce the plan")
    print(f"wrote {PATCH}: drop {len(d['drop']):,}, add {len(add):,}, {PATCH.stat().st_size / 1e6:.1f} MB")


def patched(txt: str) -> str:
    """The plan with PATCH applied. Stops unless it starts from, and arrives at, exactly the plans it was saved for."""
    d = json.loads(gzip.decompress(PATCH.read_bytes()))
    if text_sha(txt) != d["base"]:
        raise SystemExit("demand patch: the unpatched plan has changed, so the patch must be solved again (patch_demand.py)")
    drop = set(d["drop"])
    veh = [(float(m.group(2)), m.group(0)) for m in VEH.finditer(txt) if m.group(1) not in drop]
    veh += [(float(t), f'    <vehicle id="{i}" type="car" depart="{t}" departLane="{lane}" departSpeed="max">\n'
                       f'        <route edges="{d["routes"][r]}"/>\n    </vehicle>\n') for i, t, lane, r in d["add"]]
    veh.sort(key=lambda v: v[0])
    out = txt[:txt.index("<vehicle ")].rstrip(" \t") + "".join(v for _, v in veh) + "</routes>\n"
    if text_sha(out) != d["result"]:
        raise SystemExit("demand patch: the result is not the plan that was tested")
    return out


def make_pool(seed: int) -> None:
    bd.WAYOUT_OWN = True       # review 17: without it Heritage EB's exit is not a way out, and HERITAGE5 A gets 0
    bd.OD_TRIPS = 60000
    net = sumolib.net.readNet(str(bd.NET))
    _, src, dst = bd.write_weights(net)
    raw = SIM / "candidates.rou.xml"
    bd.write_od_pool(net, src, dst, seed, raw, None)
    bd.clean_candidates(net, raw, CLEAN, src, True, True, True)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pool", action="store_true"); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path); ap.add_argument("--turns", action="store_true", help="also pull the City's counted turns towards their counts")
    ap.add_argument("--no-uturns", action="store_true", help="remove trips that make the U-turns in UTURNS")
    ap.add_argument("--save", type=Path, metavar="FILE", help="save FILE's difference from the unpatched plan")
    ap.add_argument("--hide", type=int, metavar="K", help="hold-out test: solve without every fifth count (K = 0-4) and report on those")
    ap.add_argument("--hours", type=int, nargs="+", default=list(HOURS))
    a = ap.parse_args()
    if a.save:
        save_patch(a.save)
        return
    if a.pool:
        make_pool(a.seed)
        return
    t0 = time.time()
    net = sumolib.net.readNet(str(bd.NET), withPrograms=True)
    E = {e.getID(): e for e in net.getEdges()}
    bd.WAYOUT_OWN = True
    _, fringe, _ = bd.write_weights(net)
    sites = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    hidden = []
    if a.hide is not None:
        if a.out:
            sys.exit("--hide is a test; it does not write a plan")
        order = np.random.default_rng(1).permutation(len(sites))
        hidden = [sites[i] for i in sorted(order[a.hide::5])]
        sites = [s for s in sites if s not in hidden]
    site_edges = [s["edge"] for s in sites]
    txt = BASE.read_text(encoding="utf-8")
    vehs = [(m.group(1), float(m.group(2)), m.group(3)) for m in VEH.finditer(txt)]
    if len(vehs) != txt.count("<vehicle "):
        sys.exit("could not read every vehicle in the plan")
    base = {h: collections.Counter() for h in HOURS}
    for _, t, r in vehs:
        base[int(t // 3600)][r] += 1
    pool = re.findall(r'<route edges="([^"]+)"', CLEAN.read_text(encoding="utf-8"))
    nxt = {i: {o.getID() for o in e.getOutgoing()} for i, e in E.items()}
    se = set(site_edges)
    if a.no_uturns:
        pool = [r for r in pool if not uturn(r)]
    rng = np.random.default_rng(a.seed)
    pool = [r for r in dict.fromkeys(pool)
            if (L := r.split()) and se & set(L) and all(y in nxt[x] for x, y in zip(L, L[1:]))]
    # every route through a road the plan starves, then a random draw of the rest
    now16 = collections.Counter()
    for r, k in base[16].items():
        for x in se & set(r.split()):
            now16[x] += k
    poor = {s["edge"] for s in sites if now16[s["edge"]] < s["hourly"]["16"] and geh(now16[s["edge"]], s["hourly"]["16"]) >= 3}
    first = [r for r in pool if poor & set(r.split())]
    rest = [r for r in pool if not poor & set(r.split())]
    rng.shuffle(first); rng.shuffle(rest)
    pool = first[:MAX_POOL * 3 // 4]; pool += rest[:MAX_POOL - len(pool)]
    print(f"{len(vehs):,} trips in main's plan; {len(pool):,} candidate routes ({min(len(first), MAX_POOL * 3 // 4):,} through short-changed roads)")

    routes = list(dict.fromkeys([r for h in HOURS for r in base[h]] + pool))
    cur = np.array([[base[h][r] for r in routes] for h in HOURS], float)
    split = [r.split() for r in routes]
    R = len(routes)
    eid = {i: k for k, i in enumerate(E)}
    A = sp.csc_matrix(([1.0] * sum(len(set(L)) for L in split),
                       ([eid[x] for L in split for x in set(L)], [j for j, L in enumerate(split) for _ in set(L)])), (len(E), R))
    # signal turns and their caps, as build_demand.main
    rank = lambda e: {"motorway": 6, "trunk": 5, "primary": 4, "secondary": 3, "tertiary": 2}.get(
        e.getType().replace("highway.", "").split("|")[0].replace("_link", ""), 1)
    peak = {s["edge"]: max(s["hourly"].values()) for s in sites}
    lanes, cap1 = collections.defaultdict(set), {}
    for tls in net.getTrafficLights():
        cs = tls.getConnections()
        rk = [rank(i.getEdge()) for i, _, _ in cs if "_link" not in i.getEdge().getType()] or [rank(i.getEdge()) for i, _, _ in cs]
        top = max(rk)
        for li, lo, _ in cs:
            p, q = li.getEdge(), lo.getEdge()
            con = p.getConnections(q)
            if not con:
                continue
            d = con[0].getDirection()
            if rank(p) < top and rank(p) <= 2 and "_link" not in p.getType():
                c = max(350, 1.1 * (bd.counted_upstream(net, peak, p) or 0))
            elif d in "lLt":
                c = 450
            elif d in "rR":
                c = 600
            else:
                continue
            if rank(q) <= 2:
                c = max(c, 1.1 * (bd.counted_downstream(net, peak, q) or 0))
            lanes[p.getID(), q.getID()].add(li.getID()); cap1[p.getID(), q.getID()] = c
    turns = sorted(lanes)
    tk = {t: k for k, t in enumerate(turns)}
    ij = {(tk[m], j) for j, L in enumerate(split) for m in zip(L, L[1:]) if m in tk}
    T = sp.csc_matrix(([1.0] * len(ij), ([i for i, _ in ij], [j for _, j in ij])), (len(turns), R))
    inner = sorted({L[0] for L in split if L[0] not in fringe}); ik = {x: k for k, x in enumerate(inner)}
    S = sp.csc_matrix((np.ones(sum(L[0] in ik for L in split)), ([ik[L[0]] for L in split if L[0] in ik],
                                                                [j for j, L in enumerate(split) if L[0] in ik])), (len(inner), R))
    ecap = np.array([bd.lane_cap(e) * e.getLaneNumber() * (FILL if i not in peak else 1.0) for i, e in E.items()])
    for i, c in peak.items():
        ecap[eid[i]] = max(ecap[eid[i]], 1.05 * c)
    tcap = np.array([cap1[t] * len(lanes[t]) for t in turns])

    tt, G, gname = {}, None, []
    if True:     # always reported; in the objective only with --turns
        tt, _ = tmc_turns.turn_targets(net)
        for f, t, c, name in tmc_turns.diverge_targets(net):
            for h, k in ((15, tmc_turns.HOUR_FILL[15]), (16, 1.0), (17, tmc_turns.HOUR_FILL[17])):
                tt[h].setdefault((f, t), c * k)
        tt[18] = {k: 0.8 * v for k, v in tt[17].items()}
        gname = sorted({k for h in tt for k in tt[h]}); gk = collections.defaultdict(dict)
        for k, (f, t) in enumerate(gname):
            gk[f][t] = k
        hit = {(gk[x][y], j) for j, L in enumerate(split) for i, x in enumerate(L) if x in gk
               for y in L[i + 1:i + 2 + tmc_turns.MAX_GAP] if y in gk[x]}
        G = sp.csc_matrix(([1.0] * len(hit), ([i for i, _ in hit], [j for _, j in hit])), (len(gname), R))
        print(f"  {len(gname)} counted turns " + ("as soft targets" if a.turns else "reported, not fitted (an independent check)"))

    drop, add = {}, []
    for hi, h in enumerate(HOURS):
        if h not in a.hours:
            continue
        x0 = cur[hi]
        old = np.flatnonzero(x0)
        c = np.array([s["hourly"][str(h)] for s in sites], float)
        sidx = [eid[i] for i in site_edges]
        rows, tgt, w, tol = [A.tocsr()[sidx]], [c], [1 / np.sqrt(np.maximum(c, 1))], [FREE * np.sqrt(c)]
        if G is not None:
            have = [k for k, p in enumerate(gname) if p in tt[h]]
            g = np.array([tt[h][gname[k]] for k in have], float)
            Mg, gx = G.tocsr()[have], g
        if a.turns:
            rows.append(Mg); tgt.append(g); w.append(TURN_W / np.sqrt(np.maximum(g, 25))); tol.append(3 * np.sqrt(np.maximum(g, 25)))
        M, c_all, w, tol = sp.vstack(rows).tocsc(), np.concatenate(tgt), np.concatenate(w), np.concatenate(tol)
        n = len(c_all); m0 = M @ x0
        # columns: up (every route), down (routes in the plan), over, under
        change = np.full(R, CHANGE); change[x0 == 0] *= 1.25
        cost = np.concatenate([change, np.full(len(old), CHANGE), w, w])
        I = sp.identity(n, format="csc")
        soft = sp.vstack([sp.hstack([M, -M[:, old], -I, sp.csc_matrix((n, n))]), sp.hstack([-M, M[:, old], sp.csc_matrix((n, n)), -I])])
        rhs = np.concatenate([c_all + tol - m0, m0 - c_all + tol])
        guards = []
        for K, cap in ((A, ecap), (T, tcap), (S, None)):
            l0 = K @ x0
            lim = np.maximum(l0, START_CAP if cap is None else cap) - l0
            guards.append((K.tocsr(), lim))
        K = sp.vstack([g for g, _ in guards]).tocsr(); lim = np.concatenate([l for _, l in guards])
        active = np.zeros(K.shape[0], bool)
        ban = np.array([a.no_uturns and uturn(r) for r in routes])
        bounds = [(0, 0 if b else None) for b in ban] + [(v if ban[j] else 0, v) for j, v in zip(old, x0[old])] + [(0, None)] * (2 * n)
        for it in range(80):       # add capacity rows only once they are broken: most never are
            rowsK = np.flatnonzero(active)
            Kc = K[rowsK].tocsc()
            Aub = sp.vstack([soft, sp.hstack([Kc, -Kc[:, old], sp.csc_matrix((len(rowsK), 2 * n))])]) if len(rowsK) else soft
            res = linprog(cost, A_ub=Aub.tocsc(), b_ub=np.concatenate([rhs, lim[rowsK]]), bounds=bounds, method="highs")
            if res.status:
                sys.exit(f"{h}:00 solver: {res.message}")
            dx = res.x[:R].copy(); dx[old] -= res.x[R:R + len(old)]
            broken = (K @ dx > (0.9 if it < 25 else 1.0) * lim + 0.5) & ~active
            if not broken.any():
                break
            active |= broken
        else:
            sys.exit(f"{h}:00: capacity rows did not settle")
        dn = np.rint(dx).astype(int)
        x1 = x0 + dn
        s0, s1 = (A @ x0)[sidx], (A @ x1)[sidx]
        ok = lambda v: sum(geh(p, q) < 5 for p, q in zip(v, c))
        print(f"  {h}:00  counts met by the plan {ok(s0)} -> {ok(s1)} of {len(sites)}; trips {x0.sum():.0f} -> {x1.sum():.0f} "
              f"(+{dn[dn > 0].sum()} / {dn[dn < 0].sum()}); {active.sum()} capacity limits; {time.time() - t0:.0f} s")
        if G is not None:
            g0, g1 = Mg @ x0, Mg @ x1
            print(f"         counted turns within GEH 5: {sum(geh(p, q) < 5 for p, q in zip(g0, g))} -> {sum(geh(p, q) < 5 for p, q in zip(g1, g))} of {len(g)}")
        if h == 16:
            for s, p, q in zip(sites, s0, s1):
                if geh(p, s["hourly"]["16"]) >= 5 or geh(q, s["hourly"]["16"]) >= 5:
                    print(f"         {s['section']} {s['dir']}: count {s['hourly']['16']}, plan {p:.0f} -> {q:.0f} (GEH {geh(q, s['hourly']['16']):.1f})")
        for s in hidden:
            p, q, k = (A @ x0)[eid[s["edge"]]], (A @ x1)[eid[s["edge"]]], s["hourly"][str(h)]
            print(f"         HIDDEN {s['section']} {s['dir']}: count {k}, plan {p:.0f} -> {q:.0f} (GEH {geh(p, k):.1f} -> {geh(q, k):.1f})")
        for j in np.flatnonzero(dn < 0):
            drop[h, routes[j]] = -dn[j]
        for j in np.flatnonzero(dn > 0):
            add += [(h * 3600 + (i + rng.random()) * 3600 / dn[j], routes[j], f"p{h}_{j}.{i}") for i in range(dn[j])]
    if not a.out:
        return
    # drop at even spacing within each route and hour
    by = collections.defaultdict(list)
    for v, t, r in vehs:
        if (int(t // 3600), r) in drop:
            by[int(t // 3600), r].append(v)
    gone = {v[int((i + 0.5) * len(v) / drop[k])] for k, v in by.items() for i in range(drop[k])}
    add = [(min(t, (int(t // 3600) + 1) * 3600 - 0.01), r, i) for t, r, i in add]
    new = [(float(m.group(2)), m.group(0)) for m in VEH.finditer(txt) if m.group(1) not in gone]
    fresh = "".join(f'    <vehicle id="{i}" type="car" depart="{t:.2f}" departLane="free" departSpeed="max">\n        <route edges="{r}"/>\n    </vehicle>\n'
                    for t, r, i in add)
    if fresh:
        fresh, _, _ = best_lanes(fresh, net)
    new += [(float(m.group(2)), m.group(0)) for m in VEH.finditer(fresh)]
    new.sort(key=lambda v: v[0])
    head = txt[:txt.index("<vehicle ")].rstrip(" \t")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(head + "".join(v for _, v in new) + "</routes>\n", encoding="utf-8")
    if len(new) != len(vehs) - sum(drop.values()) + len(add):
        sys.exit("trip count does not add up")
    print(f"wrote {a.out}: {len(vehs):,} - {sum(drop.values()):,} + {len(add):,} = {len(new):,} trips")


if __name__ == "__main__":
    main()
