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
  5. Amber stays at netconvert's 3-6 s; no all-red yet (open item).

Results are labelled ESTIMATED everywhere: they replace netconvert's placeholder
(an equal share of a 120 s cycle for every phase) until real plans are obtained.

Writes sim/macleod/timings_estimated.add.xml and a readable summary
sim/macleod/timings_estimated.csv.

Run:  .venv/Scripts/python scripts/estimate_timings.py   (green waves on Macleod SB and Blackfoot SB by default)
"""
from __future__ import annotations

import os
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
MIN_ARROW = 6.0          # turn-only phases: no pedestrians cross on an arrow (review 6)
SKIP_ARROW_BELOW = 60.0  # drop an arrow whose lefts are all this light and also yield elsewhere
SPARSE_FLOW = 100.0      # --sparse: a phase whose busiest movement is under this (cars/h) gets MIN_GREEN, no walk time
DEFAULT_WAVE = "Macleod:S@40,Blackfoot:S@60"   # review 6: make coordination the default, both corridors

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
    # Macleod & 42 Ave: the tightest Macleod signal. Southbound lead (its
    # through runs under its own left arrow), both through, northbound lag,
    # then 42 Ave (review 6: SB through 52 s -> about 76 s).
    "cluster_1412036289_1412036319": [
        {"464665349#9": "*"},
        {"464665349#9": "sr~l", "464665343#2": "sr~l"},
        {"464665343#2": "*"},
        {"198384138#0": "sr~l", "460895709#0": "sr~l"},
    ],
    "cluster_30001761_74823429": [
        {"253744928#1_n": "sr", "495775866": "s~l"},
        {"495775866": "sl"},
        {"-202727239": "*", "253744928#1_n": "r"},
    ],
    # Macleod & 39 Ave (review 12): netconvert ran Macleod NB (41 s) and SB
    # (61 s) in separate phases, metering SB to 2,505/h of 2,786 and leaving
    # five Macleod SB sites 280-480/h short. SB left lead, then Macleod both
    # ways, then 39 Ave SE/SW together.
    # The plaza driveways were removed (review 14).
    "cluster_10216135056_13302702747_27337902_4752133606_#1more": [
        {"464665346#1": "*"},
        {"464665346#1": "sr", "464665350#1": "sr~l"},   # SB left protected only (review 13). Review 15's NB lag
                                                         # cost SB through 18 s and 5 SB sites ~100/h (47% vs 50%);
                                                         # with the 4 St fix NB passes on yield
        {"-254096346#1": "sr~l", "4450427#1": "sr~l"},
    ],
    # Macleod & 71 Ave (review 15): the NB slip 235371190 is right turn only now;
    # its own 32 s phase served NB through traffic using it as a 4th lane.
    # Macleod both ways (lefts permissive, slip right), then the 71 Ave pair.
    "cluster_11800010674_12588680133_172682934_2434370559_#1more": [
        {"460544443#0": "sr~l", "460544439#0": "sr~l", "235371190": "r"},
        {"-460544440": "sr~l", "460544437#0": "sr~l", "235371190": "r"},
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


def rebuild_yellows(phases: list) -> list:
    """Recompute each yellow phase from the greens on either side."""
    greens = [i for i, p in enumerate(phases) if "y" not in p.state]
    out = []
    for i, p in enumerate(phases):
        if "y" not in p.state:
            out.append(p)
            continue
        prev = max((g for g in greens if g < i), default=greens[-1])
        nxt = min((g for g in greens if g > i), default=greens[0])
        a_, b_ = phases[prev].state, phases[nxt].state
        st = "".join("y" if ca in "Gg" and cb in "rs" else (ca if ca in "Gg" else "r") for ca, cb in zip(a_, b_))
        out.append(_Phase(st, p.duration))
    return out


def lead_for_shared_arrows(phases, move_of_link, link_dir, link_lane, net) -> list:
    """An arrow on a lane shared with through traffic only serves a car when a
    left-turner is first in line (19 such arrows; review 6). Make that phase a
    lead for the approach: its through goes too, and the opposing left waits."""
    out = [_Phase(p.state, p.duration) for p in phases]
    changed = False
    for p in out:
        if "y" in p.state:
            continue
        st = list(p.state)
        for idx, ch in enumerate(p.state):
            if ch != "G" or link_dir.get(idx) != "l":
                continue
            lane = link_lane[idx]
            if not any(link_lane.get(k) == lane and link_dir.get(k) == "s" and p.state[k] == "r" for k in link_lane):
                continue
            edge = move_of_link[idx][0]
            hx, hy = heading(net.getEdge(edge))
            for k, mv in move_of_link.items():
                if mv[0] == edge:
                    st[k] = "G"
                else:
                    ox, oy = heading(net.getEdge(mv[0]))
                    if hx * ox + hy * oy < -0.7 and link_dir.get(k) == "l":
                        st[k] = "r"
            changed = True
        p.state = "".join(st)
    return rebuild_yellows(out) if changed else phases


def drop_light_arrows(phases, move_of_link, link_dir, flows) -> list:
    """Drop an arrow-only phase whose lefts are all light and also yield in
    another phase: the yielding green plus a couple of cars per cycle covers
    them (25 of 39 such arrows weren't needed by the counts; review 6)."""
    greens = [i for i, p in enumerate(phases) if "y" not in p.state]
    if len(greens) <= 2:
        return phases
    drop = set()
    for i in greens:
        st = phases[i].state
        gl = [k for k, ch in enumerate(st) if ch == "G"]
        if not gl or any(link_dir.get(k) not in ("l", "r") for k in gl):
            continue
        lefts = [k for k in gl if link_dir.get(k) == "l"]
        if not lefts:
            continue
        light = all(flows.get(move_of_link[k], 0.0) < SKIP_ARROW_BELOW for k in lefts)
        yields = all(any(phases[j].state[k] == "g" for j in greens if j != i) for k in lefts)
        if light and yields:
            drop.add(i)
            j = i + 1
            while j < len(phases) and "y" in phases[j].state:
                drop.add(j); j += 1
    if not drop:
        return phases
    return rebuild_yellows([p for i, p in enumerate(phases) if i not in drop])


class _Phase:
    def __init__(self, state: str, duration: float):
        self.state, self.duration = state, duration


def hand_phases(greens: list[str], yellow: float = 4.0) -> list:
    """yellow: pass the netconvert program's own yellow (3-6 s by speed)."""
    """Green phases plus a yellow after each: links that lose green go yellow."""
    out = []
    for i, g in enumerate(greens):
        nxt = greens[(i + 1) % len(greens)]
        out.append(_Phase(g, 30.0))
        ystate = "".join("y" if c in "Gg" and n == "r" else c for c, n in zip(g, nxt))
        if "y" in ystate:      # no yellow when nothing loses its green (a lead into both-through)
            out.append(_Phase(ystate, yellow))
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


def lp_split(greens, phases, move_of_link, lanes_per_move, flows, mins, avail, cycle, net=None,
             link_lane=None, lane_flow=None):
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
    if link_lane and lane_flow:
        # Each lane must also carry everything that uses it (shared lanes).
        lcap = defaultdict(lambda: [0.0] * k)
        for j, i in enumerate(greens):
            for idx, ch in enumerate(phases[i].state):
                if ch in "Gg" and idx in link_lane:
                    lcap[link_lane[idx]][j] = max(lcap[link_lane[idx]][j], (SAT if ch == "G" else SAT_PERMISSIVE) / 3600.0)
        shared = {l for l in lcap if sum(1 for x in link_lane.values() if x == l) > 1}
        mvs += [(("lane", l), lcap[l], lane_flow[l] / 3600.0 * cycle) for l in shared if lane_flow.get(l, 0) > 0]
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
    ap.add_argument("--phase-flow", action="store_true",
                    help="critical ratios from the moves each phase serves on a lane, not the lane's whole flow (review 21)")
    ap.add_argument("--hour", type=int, default=16,
                    help="design hour (16 = 4-5 pm, the scored hour; was 17 until review 4); 0 = each movement at its own busiest hour (tested: worse)")
    ap.add_argument("--min-cycle", type=float, default=C_MIN)
    ap.add_argument("--max-cycle", type=float, default=C_MAX)
    ap.add_argument("--sparse", action="store_true",
                    help="phases whose busiest movement is under 100 cars/h get a 7 s minimum with no walk time "
                         "(actuated signals give them a short green; untested pending the new demand)")
    ap.add_argument("--gap", action="store_true",
                    help="rate permissive turns by gap acceptance against opposing flow (tested: worse, "
                         "27%% vs 38%% GEH<5; it moves green from Macleod through traffic to left arrows)")
    ap.add_argument("--no-harmonise", action="store_true",
                    help="let signals within 250 m of a wave signal pick their own cycle (before review 12)")
    ap.add_argument("--out", default=str(SIM / "timings_estimated.add.xml"))
    ap.add_argument("--split", choices=["webster", "lp"], default="lp",
                    help="webster: share by each phase's critical ratio (counts a movement green in two phases "
                         "twice); lp: choose greens that maximise the worst movement's capacity/demand margin")
    ap.add_argument("--coordinate", default=DEFAULT_WAVE,
                    help="green wave: 'Macleod:S' gives the Macleod signals one common cycle and offsets so "
                         "the southbound through green starts as a platoon from the signal upstream arrives. "
                         "Comma-separated list, each Road:DIR[@kmh]; '' for none")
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
    wave_road: dict[str, tuple[str, tuple[int, int], float]] = {}
    for spec_ in filter(None, (x.strip() for x in a.coordinate.split(","))):
        rd, _, sp = spec_.partition("@")
        road, d = rd.split(":")
        speed = float(sp) if sp else a.wave_speed
        want = {"S": (0, -1), "N": (0, 1), "E": (1, 0), "W": (-1, 0)}[d]
        for tls in net.getTrafficLights():
            if tls.getID() in wave:
                continue
            idxs = set()
            for lin, lout, idx in tls.getConnections():
                e = lin.getEdge()
                hx, hy = heading(e)
                c = e.getConnections(lout.getEdge())
                if road in (e.getName() or "") and hx * want[0] + hy * want[1] > 0.7 and c and c[0].getDirection() == "s":
                    idxs.add(idx)
            if idxs:
                wave[tls.getID()] = idxs
                wave_road[tls.getID()] = (rd, want, speed)
    wave_start: dict[str, tuple[float, float, float]] = {}   # tls -> (position along road, green start in cycle, cycle)

    # Review 12: 20 signal pairs within 250 m ran different cycles (120 vs
    # 150 s), so the short road between them filled on a 10-minute beat. A
    # signal that close to a wave signal takes its cycle and an offset from it.
    def tls_xy(t):
        pts = [lin.getEdge().getToNode().getCoord() for lin, _, _ in t.getConnections()]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    near_wave: dict[str, tuple[str, float]] = {}
    if not a.no_harmonise:
        wxy = {t.getID(): tls_xy(t) for t in net.getTrafficLights() if t.getID() in wave}
        for t in net.getTrafficLights():
            if t.getID() in wave or not t.getConnections():
                continue
            x, y = tls_xy(t)
            best = min(((math.hypot(x - wx, y - wy), w) for w, (wx, wy) in wxy.items()), default=None)
            if best and best[0] <= 250:
                near_wave[t.getID()] = (best[1], best[0])
    for tls in net.getTrafficLights():
        conns = tls.getConnections()   # (inLane, outLane, linkIndex)
        # Lanes serving each movement, and the movement of each link
        lanes_per_move = defaultdict(set)
        move_of_link, link_dir, link_lane = {}, {}, {}
        for lin, lout, idx in conns:
            mv = (lin.getEdge().getID(), lout.getEdge().getID())
            lanes_per_move[mv].add(lin.getID())
            move_of_link[idx] = mv
            link_lane[idx] = lin.getID()
            d = next((c.getDirection() for c in lin.getOutgoing() if c.getToLane() is lout), "s")
            link_dir[idx] = {"L": "l", "R": "r"}.get(d, d)
        # Demand per lane: a shared lane carries every movement that uses it,
        # split evenly over each movement's lanes (review 6: a shared lane was
        # counted once per movement, so side streets got too little green).
        lane_flow = defaultdict(float)
        for mv, ls in lanes_per_move.items():
            for l in ls:
                lane_flow[l] += flows.get(mv, 0.0) / len(ls)
        prog = next(iter(tls.getPrograms().values()))
        phases = prog.getPhases()
        spec = next((v for k, v in HAND_PHASES.items() if tls.getID().startswith(k)), None)
        if spec:
            hand = spec_states(tls, net, spec)
            if hand and len(hand[0]) == len(phases[0].state):
                ylw = max([p.duration for p in phases if "y" in p.state] or [4.0])
                phases = hand_phases(hand, ylw)
        else:
            phases = lead_for_shared_arrows(phases, move_of_link, link_dir, link_lane, net)
            phases = drop_light_arrows(phases, move_of_link, link_dir, flows)
        greens = [i for i, p in enumerate(phases) if re.search("[Gg]", p.state) and "y" not in p.state]
        if not greens:
            continue
        y_phase = []
        for i in greens:
            state = phases[i].state
            y = 0.0
            if a.phase_flow:
                # Review 21: count, on each lane, only the moves this phase serves. Counting the
                # lane's whole flow put Macleod's kerb-lane through traffic into the frontage-road
                # phases at 75 Ave too (Y = 2.19).
                per_lane = defaultdict(dict)
                for idx, ch in enumerate(state):
                    if ch not in "Gg" or idx not in move_of_link:
                        continue
                    mv = move_of_link[idx]; lane = link_lane[idx]
                    sat = SAT if ch == "G" else (SAT_PERMISSIVE if not a.gap else permissive_rate(
                        mv, state, move_of_link, flows, net))
                    share = flows.get(mv, 0.0) / max(1, len(lanes_per_move.get(mv, [lane])))
                    old = per_lane[lane].get(mv)
                    per_lane[lane][mv] = (share, max(sat, 150.0) if old is None else max(old[1], sat, 150.0))
                for lane, mvs in per_lane.items():
                    y = max(y, sum(f / s_ for f, s_ in mvs.values()))
                y_phase.append(y)
                continue
            for idx, ch in enumerate(state):
                if ch not in "Gg" or idx not in move_of_link:
                    continue
                sat = SAT if ch == "G" else (SAT_PERMISSIVE if not a.gap else permissive_rate(
                    move_of_link[idx], state, move_of_link, flows, net))
                y = max(y, lane_flow[link_lane[idx]] / max(sat, 150.0))
                if os.environ.get("DEBUG_TLS") and os.environ["DEBUG_TLS"] in tls.getID():
                    print(f"   dbg phase {i} link {idx} {ch} move {move_of_link[idx]} lane {link_lane[idx]} "
                          f"lane_flow {lane_flow[link_lane[idx]]:.0f} sat {sat:.0f}")
            y_phase.append(y)
        L = LOST_PER_PHASE * len(greens)
        Y = sum(y_phase)
        oversat = Y >= 0.95
        C = C_MAX if oversat else min(C_MAX, max(C_MIN, (1.5 * L + 5) / (1 - Y)))
        if tls.getID() in wave or tls.getID() in near_wave:
            C = C_MAX          # one common cycle along the coordinated road, and next to it
        # Minimum greens, then share the rest by critical ratio
        mins = []
        for i in greens:
            st = phases[i].state
            n_red_edges = len({move_of_link[k][0] for k, ch in enumerate(st) if ch == "r" and k in move_of_link})
            through = any(ch in "Gg" and link_dir.get(k) == "s" for k, ch in enumerate(st))
            busiest = max([flows.get(move_of_link[k], 0.0) for k, ch in enumerate(st)
                           if ch in "Gg" and k in move_of_link] or [0.0])
            if not through:
                mins.append(MIN_ARROW)
            elif a.sparse and busiest < SPARSE_FLOW:
                # Actuated in real life: a side street with under ~4 cars a
                # cycle gets a short green, and walk time only on a push-button
                # call (71 Ave's slip-road leg, 33/h, held 14 s + yellow).
                mins.append(MIN_GREEN)
            else:
                mins.append(MIN_GREEN + (PED_EXTRA if n_red_edges else 0))
        fixed = sum(p.duration for i, p in enumerate(phases) if i not in greens)
        avail = max(sum(mins), C - fixed)
        spare = avail - sum(mins)
        shares = [yp / Y if Y > 0 else 1 / len(greens) for yp in y_phase]
        durs = [round(m + spare * s) for m, s in zip(mins, shares)]
        if a.split == "lp" and spare > 0:
            lp = lp_split(greens, phases, move_of_link, lanes_per_move, flows, mins, avail, avail + fixed,
                          net if a.gap else None, link_lane=link_lane, lane_flow=lane_flow)
            if lp is not None:
                durs = lp
        if durs and spare > 0:     # keep the cycle exact after rounding (wave signals must all be 150 s)
            durs[max(range(len(durs)), key=lambda j: durs[j])] += int(round(avail - sum(durs)))
        # Right turn on red (Alberta): a right-turn link that is red becomes 's'
        # (stop, then go when clear) at junctions built as right-on-red.
        ror = set()
        for lin, lout, idx in conns:
            c = lin.getEdge().getConnections(lout.getEdge())
            if c and c[0].getDirection() in ("r", "R") and "right_on_red" in lin.getEdge().getToNode().getType():
                ror.add(idx)

        out_lane = {idx: lout.getID() for lin, lout, idx in conns}

        def with_ror(state: str) -> str:
            st = list(state)
            # Two full-priority links into one lane: the turn yields ('g').
            seen = {}
            for i in sorted(range(len(st)), key=lambda i: link_dir.get(i) != "s"):
                if st[i] == "G" and i in out_lane:
                    if out_lane[i] in seen:
                        st[i] = "g"
                    else:
                        seen[out_lane[i]] = i
            # Right on red only where nothing green enters the same road, and
            # one right-on-red per road (SUMO flags both as having priority).
            busy = {move_of_link[i][1] for i, ch in enumerate(st) if ch in "Gg" and i in move_of_link}
            for i, ch in enumerate(st):
                if i in ror and ch == "r" and move_of_link[i][1] not in busy:
                    st[i] = "s"
                    busy.add(move_of_link[i][1])
            return "".join(st)

        if len(greens) == 1 and "r" not in phases[greens[0]].state:
            # One phase and nothing ever crosses: a permanent green (review 6:
            # Macleod NB at the Chinook tunnel lost 9 s a cycle to this).
            out.append(f'  <tlLogic id="{tls.getID()}" type="static" programID="estimated" offset="0">')
            out.append(f'    <phase duration="{C_MAX:.0f}" state="{phases[greens[0]].state}"/>')
            out.append("  </tlLogic>")
            rows.append({"tls": tls.getID(), "phases": 1, "Y": round(Y, 2), "cycle_s": int(C_MAX),
                         "greens_s": "always green", "oversaturated": False})
            continue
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
                wv = wave_road[tls.getID()][1]
                along = x * wv[0] + y_ * wv[1]
                wave_start[tls.getID()] = (along, start, t)
        cycle = sum(durs) + fixed
        rows.append({"tls": tls.getID(), "phases": len(greens), "Y": round(Y, 2), "cycle_s": round(cycle),
                     "greens_s": " / ".join(str(d) for d in durs), "oversaturated": oversat})
    offsets = {}
    for rd in sorted({r for r, _, _ in wave_road.values()}):
        ids = [t for t in wave_start if wave_road[t][0] == rd]
        if not ids:
            continue
        v = wave_road[ids[0]][2] / 3.6
        first = min(wave_start[t][0] for t in ids)
        for tid in ids:
            al, start, cyc = wave_start[tid]
            offsets[tid] = round(((al - first) / v - start) % cyc)
        print(f"  green wave on {rd}: {len(ids)} signals, common cycle {C_MAX:.0f} s, platoon {wave_road[ids[0]][2]:.0f} km/h")
    for tid, (w, dist) in near_wave.items():   # a car leaving the wave signal arrives at the 40 km/h pace
        offsets[tid] = round((offsets.get(w, 0) + dist / (40 / 3.6)) % C_MAX)
    if near_wave:
        print(f"  {len(near_wave)} signals within 250 m of a wave signal share its {C_MAX:.0f} s cycle")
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


def clear_ror_conflicts(add_file: Path) -> None:
    """Ask SUMO which links conflict and drop right-on-red ('s') from the
    offending phase; repeat until SUMO reports none caused by an 's'."""
    import subprocess
    import sumo
    exe = Path(sumo.SUMO_HOME) / "bin" / "sumo"
    fixed = 0
    for _ in range(20):
        r = subprocess.run([str(exe), "-n", str(SIM / "macleod.net.xml"), "-a", str(add_file), "-e", "1",
                            "--no-step-log"], capture_output=True, text=True)
        hits = re.findall(r"tlLogic '([^']+)' is incompatible .*?mutual conflict between link indices "
                          r"\d+,\d+ tl indices (\d+),(\d+) phase (\d+)", r.stdout + r.stderr)
        txt = add_file.read_text(encoding="utf-8")
        changed = False
        for tid, a_, b_, ph in hits:
            if "'estimated'" not in (r.stdout + r.stderr):
                break
            m = re.search(rf'(<tlLogic id="{re.escape(tid)}"[^>]*programID="estimated"[^>]*>)(.*?)(</tlLogic>)', txt, re.S)
            if not m:
                continue
            phases = re.findall(r'<phase [^>]*/>', m.group(2))
            k = int(ph)
            if k >= len(phases):
                continue
            st = re.search(r'state="([^"]+)"', phases[k]).group(1)
            idx = next((int(x) for x in (a_, b_) if st[int(x)] == "s"), None)
            if idx is None:
                continue
            new = phases[k].replace(f'state="{st}"', f'state="{st[:idx]}r{st[idx + 1:]}"')
            body = m.group(2).replace(phases[k], new, 1)
            txt = txt[:m.start(2)] + body + txt[m.end(2):]
            changed = True
            fixed += 1
        if not changed:
            break
        add_file.write_text(txt, encoding="utf-8")
    if fixed:
        print(f"  right-on-red removed from {fixed} phase links where SUMO found a conflict")


# Fixed lead phases, timed by hand and not sized by the LP (review 24: the plan's
# turns are inflated here). tls prefix -> (lead approach, the approach it no longer
# yields to, lead seconds taken from the shared phase).
LEAD_SPLITS = {
    # Macleod & 42 Ave: WB left had no arrow (40 s permissive behind EB). r27: GEH<5 +1.6,
    # every seed up; WB served 336 -> 434/h; 42AVS2 B 1,030 -> 1,113 (count 1,087).
    "cluster_1412036289_1412036319": ("198384138#0", "460895709#0", 26),
}


def lead_splits(add_file: Path) -> None:
    """Split the shared phase into a protected lead for one approach, then the shared rest."""
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    txt = add_file.read_text(encoding="utf-8")
    for pre, (lead, opp, secs) in LEAD_SPLITS.items():
        m = re.search(rf'<tlLogic id="({re.escape(pre)}[^"]*)"[^>]*>(.*?)</tlLogic>', txt, re.S)
        if not m:
            raise SystemExit(f"lead_splits: no signal {pre}")
        idx = {"lead": set(), "opp": set(), "left": set()}
        for c in net.getTLS(m.group(1)).getConnections():
            e = c[0].getEdge().getID()
            if e in (lead, opp):
                idx["lead" if e == lead else "opp"].add(c[2])
            if e == lead and c[0].getConnection(c[1]).getDirection() in ("l", "L"):
                idx["left"].add(c[2])
        phases = re.findall(r'<phase duration="(\d+)" state="([^"]+)"/>', m.group(2))
        hit = [k for k, (d, st) in enumerate(phases)
               if any(st[i] == "g" for i in idx["lead"]) and all(st[i] in "Gg" for i in idx["opp"])]
        if len(hit) != 1:
            raise SystemExit(f"lead_splits: {pre}: expected one shared phase, found {len(hit)}")
        d, st = phases[hit[0]]
        # only the left becomes protected; the lead's other links keep their letter (a 'g' merge
        # stays a 'g': SUMO flags two 'G' links into one lane as unsafe)
        lead_st = "".join(("G" if i in idx["left"] else c_) if i in idx["lead"] else ("r" if c_ in "Gg" else c_)
                          for i, c_ in enumerate(st))
        old = f'<phase duration="{d}" state="{st}"/>'
        ind = re.search(r'\n(\s*)' + re.escape(old), m.group(2)).group(1)
        # The shared rest keeps at least an arrow's minimum, so a demand that shrinks the shared
        # phase cannot leave a zero-length phase (a sampler-seed-7 build had 26 s -> 26 + 0).
        rest = max(int(d) - secs, int(MIN_ARROW))
        if int(d) - rest < MIN_ARROW:
            raise SystemExit(f"lead_splits: {pre}: shared phase {d} s is too short to split")
        new = f'<phase duration="{int(d) - rest}" state="{lead_st}"/>\n{ind}<phase duration="{rest}" state="{st}"/>'
        body = m.group(2).replace(old, new, 1)
        txt = txt[:m.start(2)] + body + txt[m.end(2):]
        print(f"  lead phase: {m.group(1)[:30]} {lead} {int(d) - rest} s of the {d} s shared phase")
    add_file.write_text(txt, encoding="utf-8")


# Review 32/33 (adopted after r34 and r35): Glenmore & Macleod is a single-point interchange. The two
# off-ramp lefts run as near-parallel arcs about 12 m apart (aerial photo), so the inner lane of
# each ramp may turn while the other ramp has its green. Each entry: an inner lane, and the other
# ramp's edge whose green it shares. Under the jammed demand build this took the WB ramp left from
# 722 to 1,038 cars/h and let the Glenmore east entrance admit all 4,521.
SPUI_OVERLAPS = {"joinedS_2103349249_485359384": [("458089290#0_1", "464635541#0"), ("464635541#0_1", "458089290#0")]}


def spui_overlaps(add_file: Path) -> None:
    """Give each listed lane's links a green wherever the partner edge's links are green, and
    drop the yellow between two greens; a yellow stays only where the green really ends."""
    net = sumolib.net.readNet(str(SIM / "macleod.net.xml"))
    txt = add_file.read_text(encoding="utf-8")
    for pre, pairs in SPUI_OVERLAPS.items():
        m = re.search(rf'<tlLogic id="({re.escape(pre)}[^"]*)"[^>]*>(.*?)</tlLogic>', txt, re.S)
        if not m:
            raise SystemExit(f"spui_overlaps: no signal {pre}")
        conns = net.getTLS(m.group(1)).getConnections()
        phases = re.findall(r'<phase duration="(\d+)" state="([^"]+)"/>', m.group(2))
        states = [list(st) for _, st in phases]
        n = len(states)
        for lane, partner in pairs:
            own = sorted({c[2] for c in conns if c[0].getID() == lane})
            oth = sorted({c[2] for c in conns if c[0].getEdge().getID() == partner})
            if not own or not oth:
                raise SystemExit(f"spui_overlaps: {pre}: no links for {lane} or {partner}")
            green = [any(states[k][i] == "G" for i in own) or any(states[k][j] == "G" for j in oth)
                     for k in range(n)]
            for k in range(n):
                yellow = "y" in states[k]
                for i in own:
                    if green[k] and not yellow:
                        states[k][i] = "G"
                    elif yellow:
                        before, after = green[k - 1], green[(k + 1) % n]
                        states[k][i] = "G" if (before and after) else ("y" if before else "r")
        body = m.group(2)
        for (d, st), new in zip(phases, states):
            body = body.replace(f'<phase duration="{d}" state="{st}"/>', f'<phase duration="{d}" state="{"".join(new)}"/>', 1)
        txt = txt[:m.start(2)] + body + txt[m.end(2):]
        print(f"  ramp lefts together: {m.group(1)[:30]} ({len(pairs)} inner lanes)")
    add_file.write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
    import sys as _sys
    _o = next((_sys.argv[i + 1] for i, x in enumerate(_sys.argv) if x == "--out"), str(SIM / "timings_estimated.add.xml"))
    clear_ror_conflicts(Path(_o))
    lead_splits(Path(_o))
    spui_overlaps(Path(_o))
