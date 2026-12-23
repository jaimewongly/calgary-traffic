"""Estimate fixed-time signal plans with Webster's method (City timings aren't public).

For each signal in the network:
  1. Turning flows: count, from the demand routes, the cars making each
     movement (in-edge -> out-edge) in the peak hour.
  2. Flow ratio y of a movement = flow / (lanes serving it x saturation flow).
     Saturation flow: 1,800 cars per hour of green per lane for through and
     protected moves; 1,400 for permissive left/right turns (they yield).
  3. Each green phase's critical ratio y_i = the highest y it serves; Y = sum.
  4. Webster's optimum cycle C = (1.5 L + 5) / (1 - Y), with L = lost time
     (4 s per phase), clamped to 120-150 s. Effective green is split in
     proportion to y_i, with a minimum green of 7 s, plus 7 s more on phases
     that cross a wide road (walk + flashing don't walk, roughly).
  5. Amber stays at netconvert's 3-4 s; all-red 2 s.

Results are labelled ESTIMATED everywhere: they replace netconvert's placeholder
(an equal share of a 120 s cycle for every phase) until real plans are obtained.

Writes sim/macleod/timings_estimated.add.xml and a readable summary
sim/macleod/timings_estimated.csv.

Run:  .venv/Scripts/python scripts/estimate_timings.py [--hour 16]
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import warnings
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import sumolib

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
SAT, SAT_PERMISSIVE = 1800.0, 1400.0
LOST_PER_PHASE, MIN_GREEN, PED_EXTRA = 4.0, 7.0, 7.0

# Phase layouts written by hand where netconvert's guess is wrong. Keyed by
# the start of the signal id. Each phase maps an approach edge to the moves
# that are green on it: s through, l left (incl. sharp), r right (incl.
# sharp), * every move; a "~" before a letter makes that move permissive
# (yield, "g"). Moves not listed are red (red rights become right-on-red
# later). Written by movement, not link index, so rebuilds don't break them.
# The LP still sizes every phase; yellows are added automatically.
_INNER_GM = {"217179248": "*", "464635539": "*"}   # short pieces inside Glenmore & Macleod
HAND_PHASES = {
    # Glenmore & Macleod: netconvert ran Macleod's two directions in separate
    # phases (SB got 29% of the cycle; reviews 2b, 3). Macleod through both
    # ways, Macleod lefts, then each off-ramp alone (their lefts cross inside
    # the junction: netconvert "Intersecting left turns").
    "joinedS_2103349249_485359384": [
        {**_INNER_GM, "460544434#0": "sr~l", "200345607#0": "sr~l"},
        {**_INNER_GM, "460544434#0": "lr", "200345607#0": "lr"},
        {**_INNER_GM, "458089290#0": "*"},
        {**_INNER_GM, "464635541#0": "*"},
    ],
    # Blackfoot & 58 Ave (force-joined). netconvert built six phases with
    # Blackfoot SB through green in one (review 4). The 58 Ave double lefts
    # run on their own roadways (496322298#0 EB, 478994853#0 WB).
    "GS_cluster_2600328343": [
        {"460544410#0": "sr", "460544406#0": "sr"},
        {"460544410#0": "lr", "478994859#0": "*", "460544403#0": "r", "460544413#0": "r"},
        {"460544403#0": "sr~l", "460544413#0": "sr~l"},
        {"496322298#0": "*", "478994853#0": "*", "460544410#0": "r", "460544406#0": "r"},
    ],
    # Blackfoot & 71 Ave (T): SB left arrow (review 4: 259/h against ~2,500).
    "cluster_30001761_74823429": [
        {"253744928#1": "sr", "495775866": "s~l"},
        {"495775866": "sl"},
        {"-202727239": "*", "253744928#1": "r"},
    ],
}


def spec_states(tls, net, spec: list[dict]) -> list[str] | None:
    """Turn movement specs into state strings for this signal's links."""
    links = sorted(tls.getConnections(), key=lambda c: c[2])
    n = max(c[2] for c in links) + 1
    info = {}
    for lin, lout, i in links:
        d = next((c.getDirection() for c in lin.getOutgoing() if c.getToLane() is lout), "s")
        info[i] = (lin.getEdge().getID(), {"s": "s", "l": "l", "L": "l", "r": "r", "R": "r"}.get(d, d))
    edges = {e for e, _ in info.values()}
    if any(e not in edges for ph in spec for e in ph):
        missing = sorted({e for ph in spec for e in ph if e not in edges})
        print(f"  ! hand phases for {tls.getID()[:30]} name approaches it doesn't have: {missing}; kept netconvert's")
        return None
    out = []
    for ph in spec:
        st = ["r"] * n
        for i, (e, d) in info.items():
            moves = ph.get(e, "")
            if "*" in moves or (d in moves and "~" + d not in moves):
                st[i] = "G"
            elif "~" + d in moves:
                st[i] = "g"
        out.append("".join(st))
    return out


class _Phase:
    def __init__(self, state: str, duration: float):
        self.state, self.duration = state, duration


def hand_phases(greens: list[str], yellow: float = 4.0) -> list:
    """Green phases plus a yellow after each: links that lose green go yellow."""
    out = []
    for i, g in enumerate(greens):
        nxt = greens[(i + 1) % len(greens)]
        out.append(_Phase(g, 30.0))
        out.append(_Phase("".join("y" if c in "Gg" and n == "r" else c for c, n in zip(g, nxt)), yellow))
    return out
C_MIN, C_MAX = 120.0, 150.0  # big Calgary arterials run long PM-peak cycles


def movement_flows(hour: int) -> dict[tuple[str, str], float]:
    """Cars per hour making each edge-to-edge move during `hour`."""
    root = ET.parse(SIM / "demand.rou.xml").getroot()
    routes = {r.get("id"): r.get("edges").split() for r in root.iter("route") if r.get("id")}
    flows: dict[tuple[str, str], float] = defaultdict(float)
    b, e = hour * 3600, (hour + 1) * 3600
    for f in root.iter("flow"):
        fb, fe = float(f.get("begin")), float(f.get("end"))
        overlap = max(0.0, min(e, fe) - max(b, fb))
        if not overlap:
            continue
        n = float(f.get("number")) * overlap / (fe - fb)
        r = f.find("route")
        edges = r.get("edges").split() if r is not None else routes.get(f.get("route"), [])
        for a, c in zip(edges, edges[1:]):
            flows[(a, c)] += n
    for v in root.iter("vehicle"):
        if b <= float(v.get("depart")) < e:
            r = v.find("route")
            edges = r.get("edges").split() if r is not None else routes.get(v.get("route"), [])
            for a, c in zip(edges, edges[1:]):
                flows[(a, c)] += 1
    return flows


def heading(edge) -> tuple[float, float]:
    (x0, y0), (x1, y1) = edge.getShape()[-2], edge.getShape()[-1]
    d = math.hypot(x1 - x0, y1 - y0) or 1.0
    return (x1 - x0) / d, (y1 - y0) / d


def permissive_rate(mv, state, move_of_link, flows, net) -> float:
    """Cars per hour of green one lane of a permissive (unprotected) turn can
    make through gaps in opposing traffic: q e^(-q tc) / (1 - e^(-q tf)),
    critical gap 4.5 s, follow-up 2.5 s (HCM-style gap acceptance)."""
    hx, hy = heading(net.getEdge(mv[0]))
    q = 0.0
    for idx, ch in enumerate(state):
        if ch in "Gg" and idx in move_of_link:
            m = move_of_link[idx]
            if m[0] == mv[0]:
                continue
            ox, oy = heading(net.getEdge(m[0]))
            if hx * ox + hy * oy < -0.7:      # coming the other way
                q += flows.get(m, 0.0)
    qs = q / 3600.0
    if qs < 1e-3:
        return SAT_PERMISSIVE
    return min(SAT_PERMISSIVE, 3600.0 * qs * math.exp(-qs * 4.5) / (1 - math.exp(-qs * 2.5)))


def lp_split(greens, phases, move_of_link, lanes_per_move, flows, mins, avail, cycle, net=None):
    """Green times (s) that maximise the smallest capacity/demand ratio over
    all movements. A movement earns capacity in every phase it is green in,
    full rate when protected (G), reduced when permissive (g), so a left turn
    with an arrow and a permissive green is counted once, not twice."""
    from scipy.optimize import linprog
    k = len(greens)
    cap = defaultdict(lambda: [0.0] * k)   # movement -> capacity per second of green, per phase
    for j, i in enumerate(greens):
        for idx, ch in enumerate(phases[i].state):
            if ch in "Gg" and idx in move_of_link:
                mv = move_of_link[idx]
                if ch == "G":
                    per_lane = SAT
                elif net is not None:
                    per_lane = permissive_rate(mv, phases[i].state, move_of_link, flows, net)
                else:
                    per_lane = SAT_PERMISSIVE
                rate = len(lanes_per_move[mv]) * per_lane / 3600.0
                cap[mv][j] = max(cap[mv][j], rate)
    mvs = [(mv, c, flows.get(mv, 0.0) / 3600.0 * cycle) for mv, c in cap.items() if flows.get(mv, 0.0) > 0]
    if not mvs:
        return None
    # Lexicographic max-min ("water-filling"): raise the worst movement's
    # capacity/demand ratio as far as it goes, lock it, then do the same for
    # the rest, so no phase is left at its minimum when it could use time.
    level = [None] * len(mvs)
    g = None
    for _ in range(len(mvs)):
        free = [i for i, l in enumerate(level) if l is None]
        if not free:
            break
        A, b = [], []
        for i, (mv, c, d) in enumerate(mvs):
            if level[i] is None:
                A.append([-x for x in c] + [d]); b.append(0.0)            # t*d <= sum g*c
            else:
                A.append([-x for x in c] + [0.0]); b.append(-level[i] * d * 0.999)
        r = linprog(c=[0.0] * k + [-1.0], A_ub=A, b_ub=b, A_eq=[[1.0] * k + [0.0]], b_eq=[avail],
                    bounds=[(m, None) for m in mins] + [(0, None)], method="highs")
        if not r.success:
            break
        g, t = list(r.x[:k]), r.x[k]
        marg = r.ineqlin.marginals
        tight = [i for i in free if abs(marg[i]) > 1e-9]
        for i in (tight or free):
            level[i] = t
    if g is None:
        return None
    out = [int(round(x)) for x in g]
    out[max(range(k), key=lambda j: g[j])] += int(avail - sum(out))   # keep the cycle length exact
    return out


def main() -> None:
    global C_MIN, C_MAX
    ap = argparse.ArgumentParser()
    ap.add_argument("--hour", type=int, default=16,
                    help="design hour (16 = 4-5 pm, the scored hour; was 17 until review 4); 0 = each movement at its own busiest hour (tested: worse)")
    ap.add_argument("--min-cycle", type=float, default=C_MIN)
    ap.add_argument("--max-cycle", type=float, default=C_MAX)
    ap.add_argument("--gap", action="store_true",
                    help="rate permissive turns by gap acceptance against opposing flow (tested: worse, "
                         "27%% vs 38%% GEH<5; it moves green from Macleod through traffic to left arrows)")
    ap.add_argument("--out", default=str(SIM / "timings_estimated.add.xml"))
    ap.add_argument("--split", choices=["webster", "lp"], default="lp",
                    help="webster: share by each phase's critical ratio (counts a movement green in two phases "
                         "twice); lp: choose greens that maximise the worst movement's capacity/demand margin")
    ap.add_argument("--coordinate", default="",
                    help="green wave: 'Macleod:S' gives the Macleod signals one common cycle and offsets so "
                         "the southbound through green starts as a platoon from the signal upstream arrives")
    ap.add_argument("--wave-speed", type=float, default=50.0, help="platoon speed for offsets, km/h")
    a = ap.parse_args()
    C_MIN, C_MAX = a.min_cycle, a.max_cycle

    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"), withPrograms=True)
    if a.hour:
        flows = movement_flows(a.hour)
    else:
        # Each movement at its own busiest hour of the PM peak: Macleod
        # southbound peaks at 4-5 pm, other movements at 5-6 pm, and a plan
        # designed for one hour starves whatever peaks in another.
        flows = defaultdict(float)
        for h in range(15, 19):
            for mv, n in movement_flows(h).items():
                flows[mv] = max(flows[mv], n)
    out = ['<additional>']
    rows = []
    # Corridor coordination: which signals, and which of their links is the
    # peak-direction through movement on the corridor road.
    wave: dict[str, set[int]] = {}
    if a.coordinate:
        road, d = a.coordinate.split(":")
        want = {"S": (0, -1), "N": (0, 1), "E": (1, 0), "W": (-1, 0)}[d]
        for tls in net.getTrafficLights():
            idxs = set()
            for lin, lout, idx in tls.getConnections():
                e = lin.getEdge()
                hx, hy = heading(e)
                c = e.getConnections(lout.getEdge())
                if road in (e.getName() or "") and hx * want[0] + hy * want[1] > 0.7 and c and c[0].getDirection() == "s":
                    idxs.add(idx)
            if idxs:
                wave[tls.getID()] = idxs
    wave_start: dict[str, tuple[float, float, float]] = {}   # tls -> (position along road, green start in cycle, cycle)
    for tls in net.getTrafficLights():
        conns = tls.getConnections()   # (inLane, outLane, linkIndex)
        # Lanes serving each movement, and the movement of each link
        lanes_per_move = defaultdict(set)
        move_of_link = {}
        for lin, lout, idx in conns:
            mv = (lin.getEdge().getID(), lout.getEdge().getID())
            lanes_per_move[mv].add(lin.getID())
            move_of_link[idx] = mv
        prog = next(iter(tls.getPrograms().values()))
        phases = prog.getPhases()
        spec = next((v for k, v in HAND_PHASES.items() if tls.getID().startswith(k)), None)
        if spec:
            hand = spec_states(tls, net, spec)
            if hand and len(hand[0]) == len(phases[0].state):
                phases = hand_phases(hand)
        greens = [i for i, p in enumerate(phases) if re.search("[Gg]", p.state) and "y" not in p.state]
        if not greens:
            continue
        y_phase = []
        for i in greens:
            state = phases[i].state
            y = 0.0
            for idx, ch in enumerate(state):
                if ch not in "Gg" or idx not in move_of_link:
                    continue
                mv = move_of_link[idx]
                sat = SAT if ch == "G" else SAT_PERMISSIVE
                y = max(y, flows.get(mv, 0.0) / (len(lanes_per_move[mv]) * sat))
            y_phase.append(y)
        L = LOST_PER_PHASE * len(greens)
        Y = sum(y_phase)
        oversat = Y >= 0.95
        C = C_MAX if oversat else min(C_MAX, max(C_MIN, (1.5 * L + 5) / (1 - Y)))
        if tls.getID() in wave:
            C = C_MAX          # one common cycle along the coordinated road
        # Minimum greens, then share the rest by critical ratio
        mins = []
        for i in greens:
            n_red_edges = len({move_of_link[k][0] for k, ch in enumerate(phases[i].state) if ch == "r" and k in move_of_link})
            mins.append(MIN_GREEN + (PED_EXTRA if n_red_edges else 0))
        fixed = sum(p.duration for i, p in enumerate(phases) if i not in greens)
        avail = max(sum(mins), C - fixed)
        spare = avail - sum(mins)
        shares = [yp / Y if Y > 0 else 1 / len(greens) for yp in y_phase]
        durs = [round(m + spare * s) for m, s in zip(mins, shares)]
        if a.split == "lp" and spare > 0:
            lp = lp_split(greens, phases, move_of_link, lanes_per_move, flows, mins, avail, avail + fixed, net if a.gap else None)
            if lp is not None:
                durs = lp
        # Right turn on red (Alberta): a right-turn link that is red becomes 's'
        # (stop, then go when clear) at junctions built as right-on-red.
        ror = set()
        for lin, lout, idx in conns:
            c = lin.getEdge().getConnections(lout.getEdge())
            if c and c[0].getDirection() in ("r", "R") and "right_on_red" in lin.getEdge().getToNode().getType():
                ror.add(idx)

        def with_ror(state: str) -> str:
            return "".join("s" if (i in ror and ch == "r") else ch for i, ch in enumerate(state))

        out.append(f'  <tlLogic id="{tls.getID()}" type="static" programID="estimated" offset="@{tls.getID()}@">')
        k = 0
        for i, p in enumerate(phases):
            d = durs[k] if i in greens else p.duration
            if i in greens:
                k += 1
            out.append(f'    <phase duration="{d}" state="{with_ror(p.state)}"/>')
        out.append("  </tlLogic>")
        if tls.getID() in wave:
            t, start = 0.0, None
            k2 = 0
            for i, p in enumerate(phases):
                d_ = durs[k2] if i in greens else p.duration
                if i in greens:
                    k2 += 1
                if start is None and any(p.state[j] == "G" for j in wave[tls.getID()] if j < len(p.state)):
                    start = t
                t += d_
            if start is not None:
                x, y_ = net.getNode(next(iter(tls.getConnections()))[0].getEdge().getToNode().getID()).getCoord()
                along = x * want[0] + y_ * want[1]
                wave_start[tls.getID()] = (along, start, t)
        cycle = sum(durs) + fixed
        rows.append({"tls": tls.getID(), "phases": len(greens), "Y": round(Y, 2), "cycle_s": round(cycle),
                     "greens_s": " / ".join(str(d) for d in durs), "oversaturated": oversat})
    offsets = {}
    if wave_start:
        v = a.wave_speed / 3.6
        first = min(al for al, _, _ in wave_start.values())
        for tid, (al, start, cyc) in wave_start.items():
            offsets[tid] = round(((al - first) / v - start) % cyc)
        print(f"  green wave on {a.coordinate}: {len(offsets)} signals, common cycle {C_MAX:.0f} s, platoon {a.wave_speed:.0f} km/h")
    out = [re.sub(r'offset="@([^@]+)@"', lambda m: f'offset="{offsets.get(m.group(1), 0)}"', l) for l in out]
    out.append("</additional>")
    Path(a.out).write_text("\n".join(out), encoding="utf-8")
    with open(SIM / "timings_estimated.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    over = sum(r["oversaturated"] for r in rows)
    cycles = sorted(r["cycle_s"] for r in rows)
    print(f"Estimated plans for {len(rows)} signals (design: {f'{a.hour}:00' if a.hour else 'each movement at its peak hour'}): "
          f"cycles {cycles[0]}-{cycles[-1]} s, median {cycles[len(cycles) // 2]} s; {over} over capacity (Y >= 0.95)")


if __name__ == "__main__":
    main()
