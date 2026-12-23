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

Run:  .venv/Scripts/python scripts/estimate_timings.py [--hour 17]
"""
from __future__ import annotations

import argparse
import csv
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


def lp_split(greens, phases, move_of_link, lanes_per_move, flows, mins, avail, cycle):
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
                rate = len(lanes_per_move[mv]) * (SAT if ch == "G" else SAT_PERMISSIVE) / 3600.0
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
    global C_MIN
    ap = argparse.ArgumentParser()
    ap.add_argument("--hour", type=int, default=17,
                    help="design hour (17 = 5-6 pm); 0 = each movement at its own busiest hour (tested: worse)")
    ap.add_argument("--min-cycle", type=float, default=C_MIN)
    ap.add_argument("--out", default=str(SIM / "timings_estimated.add.xml"))
    ap.add_argument("--split", choices=["webster", "lp"], default="lp",
                    help="webster: share by each phase's critical ratio (counts a movement green in two phases "
                         "twice); lp: choose greens that maximise the worst movement's capacity/demand margin")
    a = ap.parse_args()
    C_MIN = a.min_cycle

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
            lp = lp_split(greens, phases, move_of_link, lanes_per_move, flows, mins, avail, avail + fixed)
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

        out.append(f'  <tlLogic id="{tls.getID()}" type="static" programID="estimated" offset="0">')
        k = 0
        for i, p in enumerate(phases):
            d = durs[k] if i in greens else p.duration
            if i in greens:
                k += 1
            out.append(f'    <phase duration="{d}" state="{with_ror(p.state)}"/>')
        out.append("  </tlLogic>")
        cycle = sum(durs) + fixed
        rows.append({"tls": tls.getID(), "phases": len(greens), "Y": round(Y, 2), "cycle_s": round(cycle),
                     "greens_s": " / ".join(str(d) for d in durs), "oversaturated": oversat})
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
