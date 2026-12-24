"""Where the cars come from: one picture for the progress page.

Circles at the map-edge entrances, sized by planned cars per hour (4-5 pm), with a
red ring and a number where cars had to wait off the map because the first road
was full. Trips that start inside the map (side streets, parking lots) are small
grey dots.

Run:  .venv/Scripts/python scripts/entrances_map.py r17_len_s1
Writes sim/macleod/runs/entrances_<run>.png
"""
import argparse
import collections
import math
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sumolib  # noqa: E402
from jam_map import basemap, BASEMAP_ALPHA, BASEMAP_CREDIT, SIM  # noqa: E402
from run_reader import ReaderError, Run  # noqa: E402

H0, H1 = 57600, 61200          # 4-5 pm, the scored hour
MERGE_M = 350                  # entrances this close together are drawn as one


def summary(run: Run, net) -> dict:
    """Where the cars come from, as numbers (the progress page fills its text from these).
    Planned starts 4-5 pm from the route file, grouped into map-edge entrances within 350 m."""
    starts = collections.Counter()
    per15 = collections.Counter()
    roads = set()
    veh = re.compile(r'<vehicle [^>]*depart="([\d.]+)"')
    edges = re.compile(r'edges="([^"]+)"')
    dep = None
    for line in open(run.routes_path, encoding="utf-8"):  # hash-checked by Run (review 26)
        m = veh.search(line)
        if m:
            dep = float(m.group(1))
            if dep >= run.end:
                break
        m2 = edges.search(line)
        if m2 and dep is not None:
            first = m2.group(1).split()[0]
            if run.begin <= dep < run.end:
                per15[int((dep - run.begin) // 900)] += 1
                roads.add(first)
            if H0 <= dep < H1:
                starts[first] += 1
            dep = None
    waiting = collections.Counter(c.entrance for c in run.never if c.entrance)

    def is_entrance(eid: str) -> bool:
        return not net.getEdge(eid).getFromNode().getIncoming()

    groups: list[dict] = []
    inside = []
    for eid, n in starts.most_common():
        x, y = net.getEdge(eid).getShape()[0]
        if not is_entrance(eid):
            inside.append((x, y, n))
            continue
        for g in groups:
            if math.hypot(g["x"] - x, g["y"] - y) < MERGE_M:
                g["n"] += n; g["wait"] += waiting[eid]; g["edges"].append(eid)
                break
        else:
            groups.append({"x": x, "y": y, "n": n, "wait": waiting[eid], "name": net.getEdge(eid).getName() or "",
                           "edges": [eid]})
    big = [g for g in groups if g["n"] >= 40]
    # review 30: cars wait at starts inside the map too (Adams Cres, 329 at 5:00); ring those as well
    shown = {e for g in big for e in g["edges"]}
    extra: list[dict] = []
    for eid, w in waiting.most_common():
        if eid in shown or not net.hasEdge(eid):
            continue
        x, y = net.getEdge(eid).getShape()[0]
        g = next((g for g in big + extra if math.hypot(g["x"] - x, g["y"] - y) < MERGE_M), None)
        if g is not None:
            if g in extra:
                g["wait"] += w
            else:
                g["wait"] += w; g["edges"].append(eid)
            continue
        extra.append({"x": x, "y": y, "n": 0, "wait": w, "name": net.getEdge(eid).getName() or "", "edges": [eid]})
    wait_spots = [g for g in extra if g["wait"] >= 50]
    total = sum(starts.values()); at_edge = sum(g["n"] for g in groups)
    slots = [per15[k] for k in sorted(per15)]
    peak = max(per15, key=per15.get) if per15 else 0
    elbow = [g for g in big if g["name"].startswith("Elbow Drive")]
    return {"starts": starts, "waiting": waiting, "groups": groups, "big": big, "inside": inside, "wait_spots": wait_spots,
            "total": total, "at_edge": at_edge, "inside_n": total - at_edge, "start_roads": len(roads),
            "per15_min": min(slots) if slots else 0, "per15_max": max(slots) if slots else 0,
            "peak_from": run.begin + peak * 900, "never_in": sum(waiting.values()),
            "elbow_per_h": sum(g["n"] for g in elbow), "elbow_waiting": sum(g["wait"] for g in elbow)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--runs", type=Path, default=SIM / "runs", help="folder holding exp/ (default sim/macleod/runs)")
    ap.add_argument("--out", type=Path, help="default: <runs>/entrances_<run>.png")
    ap.add_argument("--net", type=Path, help="the run's network (default: run.json's frozen copy)")
    ap.add_argument("--routes", type=Path, help="the run's route file (default: run.json's frozen copy)")
    a = ap.parse_args()
    try:
        run = Run(a.runs / "exp" / a.run, net=a.net, routes=a.routes)
    except ReaderError as ex:
        sys.exit(str(ex))
    net = sumolib.net.readNet(str(run.net_path))
    sm = summary(run, net)
    starts, waiting, groups, big, inside = sm["starts"], sm["waiting"], sm["groups"], sm["big"], sm["inside"]

    fig, ax = plt.subplots(figsize=(5.4, 9.4), dpi=150)
    bm = basemap(net, cache_dir=a.runs)
    if bm is not None:
        img, ext = bm
        ax.imshow(img, extent=ext, cmap="gray", alpha=BASEMAP_ALPHA, zorder=0)
    for e in net.getEdges():
        if e.getFunction() == "internal":
            continue
        xs, ys = zip(*e.getShape())
        ax.plot(xs, ys, color="#9aa3ad", lw=0.35 + 0.35 * min(e.getLaneNumber(), 4), zorder=1, solid_capstyle="round")
    if inside:
        ax.scatter([p[0] for p in inside], [p[1] for p in inside], s=[max(2, p[2] * 0.25) for p in inside],
                   color="#6b7280", alpha=0.55, lw=0, zorder=2)
    for g in big:
        r = 30 + g["n"] * 0.55
        ax.scatter([g["x"]], [g["y"]], s=r, color="#2563eb", alpha=0.85, edgecolor="white", lw=1.2, zorder=3)
        if g["wait"] >= 50:
            ax.scatter([g["x"]], [g["y"]], s=r * 1.9, facecolor="none", edgecolor="#d00000", lw=2.2, zorder=4)
        label = f"{g['n']:,}/h"
        if g["wait"] >= 50:
            label += f"\n{g['wait']:,} waiting"
        ax.annotate(label, (g["x"], g["y"]), xytext=(9, 7), textcoords="offset points", fontsize=8.5,
                    fontweight="bold", color="#b00000" if g["wait"] >= 50 else "#1e3a8a", zorder=5,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    for g in sm["wait_spots"]:
        ax.scatter([g["x"]], [g["y"]], s=60, facecolor="none", edgecolor="#d00000", lw=2.2, zorder=4)
        ax.annotate(f"{g['wait']:,} waiting", (g["x"], g["y"]), xytext=(9, -12), textcoords="offset points",
                    fontsize=8.5, fontweight="bold", color="#b00000", zorder=5,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    (x0, y0), (x1, y1) = net.getBBoxXY()
    ax.set_xlim(x0 - 250, x1 + 250); ax.set_ylim(y0 - 250, y1 + 250)
    ax.set_aspect("equal"); ax.axis("off")
    total = sum(starts.values()); at_edge = sum(g["n"] for g in groups)
    ax.set_title(f"Where the cars come from, 4–5 pm\n{at_edge:,}/h at the map's edge (blue)\n"
                 f"{total - at_edge:,}/h from side streets and inside (grey)", fontsize=11, loc="left")
    fig.text(0.02, 0.012, "Circle size = planned cars per hour. Red ring = cars that never\ngot onto the map in the 3–5 pm run: "
             "the first piece of road was full.\n" + BASEMAP_CREDIT, fontsize=7.2, color="#444")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    out = a.out or a.runs / f"entrances_{a.run}.png"
    fig.savefig(out, dpi=150)
    ringed = sum(g["wait"] for g in big if g["wait"] >= 50) + sum(g["wait"] for g in sm["wait_spots"])
    print(f"wrote {out}: {len(big)} entrances, {at_edge} at edge, {total - at_edge} inside, "
          f"{sum(waiting.values())} never in, {ringed} of them ringed")
    for g in sorted(big, key=lambda g: -g["n"])[:14]:
        print(f"  {g['name'][:28]:28} {g['n']:6}/h  waiting {g['wait']}")


if __name__ == "__main__":
    main()
