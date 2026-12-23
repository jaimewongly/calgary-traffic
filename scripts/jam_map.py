"""Where it jams: phone-sized snapshots of a run, 3-5 pm.

Each panel is one time slice. Main roads are coloured by how fast cars move
compared with the speed limit (or by lane occupancy); side streets are only
coloured where they are jammed. The counted roads are drawn as dots coloured by
the 4-5 pm GEH against the City's counts (green <5, amber 5-10, red >10).

Needs the run's 15-minute edge data (ed15.xml), which experiment.py writes
with --detail. The network is taken from the run's run.json (written by
experiment.py) or --net, else sim/macleod/macleod.net.xml.

Run:
  .venv/Scripts/python scripts/experiment.py "myrun" --hours 2 --detail
  .venv/Scripts/python scripts/jam_map.py sim/macleod/runs/exp/myrun
      -> <run>/jam_map.png (grid, one panel per 30 min) and <run>/jam_map.gif (15-min frames)
  options: --step 15 (8 panels instead of 4), --metric occupancy, --net FILE,
           --begin 54000 --end 61200, --geh-hour 16, --out-prefix PATH
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
import sumolib  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"

# same traffic colours as docs/index.html (--s0..--s3)
GOOD, FAIR, POOR, BAD = "#2f9e5a", "#e9c43b", "#ef7a2e", "#b3261e"
INK, MUTED, BG, STREET = "#1d2330", "#687182", "#ffffff", "#d9dde3"
MAJOR = ("highway.motorway", "highway.primary", "highway.secondary", "highway.tertiary", "link")
METRICS = {  # (attribute, class edges low->high badness, labels)
    "speed": ("speed ÷ limit", [0.7, 0.5, 0.3], ["free (≥70% of limit)", "slow (50–70%)", "crawling (30–50%, road 15%+ full)", "jammed (<30%, road 25%+ full)"]),
    "occupancy": ("lane occupancy", [10, 20, 35], ["<10% occupied", "10–20%", "20–35%", ">35% (queue)"]),
}
LABELS = [  # (match on edge name, label text)
    ("Macleod Trail", "Macleod Tr"), ("Blackfoot Trail", "Blackfoot Tr"), ("Glenmore Trail", "Glenmore Tr"),
    ("Heritage Drive", "Heritage Dr"), ("42 Avenue", "42 Ave"), ("58 Avenue", "58 Ave"),
]


# Side streets: hide below this many cars/h (a few stopped cars on an empty
# street read as "jammed" by speed alone); draw as cut-through traffic when
# busy and almost no trip starts or ends there (Jaime's question, Dec 23).
# "Present" is the mean number of cars on the street (review 8: a standing
# queue has few cars entering, so a cars/h filter hid the worst queues).
SIDE_MIN_PRESENT, CUT_MIN_PER_H, CUT_MAX_ENDS = 1.5, 150.0, 0.2
# Main roads: "crawling" needs this lane occupancy (%), "jammed" this much.
OCC_CRAWL, OCC_JAM = 15.0, 25.0
CUT = "#7b3fbf"


def clock(t: float) -> str:
    h, m = divmod(int(t) // 60, 60)
    return f"{(h - 1) % 12 + 1}:{m:02d}"


def read_intervals(path: Path) -> list[tuple[float, float, dict]]:
    txt = path.read_text(encoding="utf-8")
    out = []
    for blk in re.finditer(r'<interval begin="([\d.]+)" end="([\d.]+)"[^>]*>(.*?)</interval>', txt, flags=re.S):
        d = {m.group(1): {k: float(v) for k, v in re.findall(r'(\w+)="([-\d.eE]+)"', m.group(2))}
             for m in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', blk.group(3))}
        out.append((float(blk.group(1)), float(blk.group(2)), d))
    return out


def merge(blocks: list[dict]) -> dict:
    """Combine 15-minute edge records: counts add up, speed/occupancy weighted by time on the edge."""
    acc: dict[str, dict] = defaultdict(lambda: defaultdict(float))
    for d in blocks:
        for eid, x in d.items():
            a = acc[eid]
            w = x.get("sampledSeconds", 0.0)
            a["w"] += w
            a["speed"] += x.get("speed", 0.0) * w
            a["occupancy"] += x.get("occupancy", 0.0)
            a["n"] += 1
            a["entered"] += x.get("entered", 0.0) + x.get("departed", 0.0)
            a["ends"] += x.get("departed", 0.0) + x.get("arrived", 0.0)
    out = {}
    hours = 0.25 * len(blocks)
    for eid, a in acc.items():
        out[eid] = {"sampledSeconds": a["w"], "speed": a["speed"] / a["w"] if a["w"] else 0.0,
                    "occupancy": a["occupancy"] / len(blocks), "entered": a["entered"],
                    "per_hour": a["entered"] / hours if hours else 0.0,
                    "present": a["w"] / (hours * 3600) if hours else 0.0,
                    "ends_share": a["ends"] / a["entered"] if a["entered"] else 1.0}
    return out


SITES_FILE = SIM / "count_sites.json"


def geh_by_site(run: Path, hour: int, ed15: list) -> list[tuple[dict, float]]:
    sites = json.loads(Path(SITES_FILE).read_text(encoding="utf-8"))
    b, e = hour * 3600, (hour + 1) * 3600
    hourly = None
    if (run / "ed.xml").exists():
        for ib, ie, d in read_intervals(run / "ed.xml"):
            if ib == b and ie == e:
                hourly = d
    if hourly is None:  # fall back to the 15-minute data
        blocks = [d for ib, ie, d in ed15 if b <= ib < e]
        hourly = {k: {"entered": v["entered"], "departed": 0.0} for k, v in merge(blocks).items()} if len(blocks) == 4 else None
    if hourly is None:
        print(f"no edge data for {hour}:00-{hour + 1}:00: count-site dots skipped")
        return []
    res = []
    for s in sites:
        c = s["hourly"][str(hour)]
        x = hourly.get(s["edge"], {})
        m = x.get("entered", 0.0) + x.get("departed", 0.0)
        res.append((s, math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0))
    return res


def colour_for(val: float, metric: str) -> str:
    cuts = METRICS[metric][1]
    if metric == "speed":
        return GOOD if val >= cuts[0] else FAIR if val >= cuts[1] else POOR if val >= cuts[2] else BAD
    return GOOD if val < cuts[0] else FAIR if val < cuts[1] else POOR if val < cuts[2] else BAD


def badness(val: float, metric: str) -> int:
    return [GOOD, FAIR, POOR, BAD].index(colour_for(val, metric))


class Map:
    def __init__(self, net_path: Path):
        print(f"reading {net_path}")
        self.net = sumolib.net.readNet(str(net_path))
        self.edges = {e.getID(): e for e in self.net.getEdges()}
        self.bg = [e.getShape() for e in self.net.getEdges() if e.allows("passenger")]
        (x0, y0), (x1, y1) = self.net.getBBoxXY()
        self.box = (x0, x1, y0, y1)
        self.labels = []
        for key, text in LABELS:
            es = [e for e in self.net.getEdges() if key in e.getName() and self.major(e)]
            if not es:
                continue
            xs = sorted(p[0] for e in es for p in e.getShape()); ys = sorted(p[1] for e in es for p in e.getShape())
            cx, cy = xs[len(xs) // 2], ys[len(ys) // 2]
            span_x, span_y = xs[-1] - xs[0], ys[-1] - ys[0]
            # put the label at the middle of the road (or 1/3 along for long N-S roads, to avoid the others)
            if span_y > span_x:
                cy = ys[0] + 0.62 * span_y if "Macleod" in key else ys[0] + 0.38 * span_y
            best = min(es, key=lambda e: min((p[0] - cx) ** 2 + (p[1] - cy) ** 2 for p in e.getShape()))
            sh = best.getShape()
            (ax, ay), (bx, by) = sh[0], sh[-1]
            ang = math.degrees(math.atan2(by - ay, bx - ax))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            mx, my = sh[len(sh) // 2] if len(sh) > 2 else ((ax + bx) / 2, (ay + by) / 2)
            # nudge to the side of the road so the label doesn't cover the colour
            nx, ny = -math.sin(math.radians(ang)), math.cos(math.radians(ang))
            self.labels.append((text, mx + 110 * nx, my + 110 * ny, ang))

    @staticmethod
    def major(e) -> bool:
        t = e.getType()
        return any(k in t for k in MAJOR)

    def draw(self, ax, data: dict, metric: str, sites: list, title: str, lw_scale: float = 1.0) -> None:
        cut = []
        ax.set_facecolor(BG)
        ax.add_collection(LineCollection(self.bg, colors=STREET, linewidths=0.5 * lw_scale, zorder=1))
        segs = [[], [], [], []]
        widths = [[], [], [], []]
        for eid, x in data.items():
            e = self.edges.get(eid)
            if e is None or x["sampledSeconds"] < 30:
                continue
            val = x["speed"] / e.getSpeed() if metric == "speed" else x["occupancy"]
            k = badness(val, metric)
            if metric == "speed" and self.major(e):
                # Review 13: cars waiting at an ordinary red light make the
                # average speed low on every signal approach, so in the first
                # quarter-hour 39 of 61 approaches read orange or red. A jam
                # also fills the road: require occupancy for the worse colours.
                occ = x["occupancy"]
                if occ < OCC_CRAWL:
                    k = min(k, 1)
                elif occ < OCC_JAM:
                    k = min(k, 2)
            if not self.major(e):
                if x.get("present", 1e9) < SIDE_MIN_PRESENT:
                    continue  # near-empty street: a car or two at a stop sign is not a jam
                queued = k == 3 and x["occupancy"] >= 25 and e.getLength() >= 60
                if not queued and "residential" in e.getType() and x.get("per_hour", 0) >= CUT_MIN_PER_H \
                        and x.get("ends_share", 1) < CUT_MAX_ENDS:
                    cut.append(e.getShape())   # cut-through: busy residential street, almost nobody starts or ends here
                    continue
                if not queued:
                    continue  # side streets only when there is a real queue (not just a stop sign)
            if self.major(e) and k == 3 and e.getLength() < 60 and "traffic_light" in e.getToNode().getType():
                continue  # a short stop-line piece is red whenever its light is (review 8)
            segs[k].append(e.getShape())
            widths[k].append((0.9 + 0.55 * min(e.getLaneNumber(), 4)) * lw_scale if self.major(e) else 1.0 * lw_scale)
        for k, col in enumerate([GOOD, FAIR, POOR, BAD]):  # worst drawn on top
            if segs[k]:
                ax.add_collection(LineCollection(segs[k], colors=col, linewidths=widths[k], zorder=2 + k,
                                                 capstyle="round"))
        if cut:
            ax.add_collection(LineCollection(cut, colors=CUT, linewidths=2.2 * lw_scale, zorder=7, capstyle="round"))
        halo = [pe.withStroke(linewidth=3, foreground="white")]
        for text, x, y, ang in self.labels:
            ax.text(x, y, text, rotation=ang, ha="center", va="center", fontsize=8.5 * lw_scale ** 0.5,
                    color=INK, fontweight="bold", zorder=10, path_effects=halo, rotation_mode="anchor")
        for s, g in sites:
            e = self.edges.get(s["edge"])
            if e is None:
                continue
            sh = e.getShape()
            (ax0, ay0), (bx, by) = sh[0], sh[-1]
            L = math.hypot(bx - ax0, by - ay0) or 1
            # right-hand side of travel, so both directions show
            px, py = (by - ay0) / L * 45, -(bx - ax0) / L * 45
            mx, my = (ax0 + bx) / 2 + px, (ay0 + by) / 2 + py
            col = GOOD if g < 5 else FAIR if g < 10 else BAD
            ax.scatter([mx], [my], s=60 * lw_scale, c=col, edgecolors=INK, linewidths=1.4, zorder=12)
        x0, x1, y0, y1 = self.box
        ax.set_xlim(x0 - 50, x1 + 50); ax.set_ylim(y0 - 50, y1 + 50)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(title, fontsize=15 * lw_scale ** 0.5, color=INK, fontweight="bold", loc="left", pad=4)


def legend(fig, metric: str, sites: list, hour: int, y: float, fs: float = 11, stacked: bool = False) -> None:
    """stacked: road key above the count-site key (narrow GIF frames)."""
    name, _, labels = METRICS[metric]
    h1 = [Line2D([], [], color=c, lw=5, solid_capstyle="round") for c in [GOOD, FAIR, POOR, BAD, CUT]]
    labels = list(labels) + [f"cut-through ({CUT_MIN_PER_H:.0f}+ cars/h, few start here)"]
    y1 = y + (0.72 / fig.get_figheight() if stacked and sites else 0)
    fig.legend(h1, labels, loc="lower left", bbox_to_anchor=(0.02, y1), ncol=2, frameon=False, fontsize=fs,
               title=f"Roads: {name}", title_fontsize=fs, alignment="left", handlelength=1.6)
    if sites:
        n = [sum(1 for _, g in sites if lo <= g < hi) for lo, hi in [(0, 5), (5, 10), (10, 1e9)]]
        h2 = [Line2D([], [], marker="o", ls="", ms=10, mfc=c, mec=INK, mew=1.4) for c in [GOOD, FAIR, BAD]]
        fig.legend(h2, [f"GEH <5 ({n[0]})", f"5–10 ({n[1]})", f">10 ({n[2]})"],
                   loc="lower left" if stacked else "lower right",
                   bbox_to_anchor=(0.02 if stacked else 0.98, y), ncol=3 if stacked else 1, frameon=False, fontsize=fs,
                   title=f"Count sites, {clock(hour * 3600)}–{clock((hour + 1) * 3600)} pm",
                   title_fontsize=fs, alignment="left", handletextpad=0.2)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path, help="run folder, e.g. sim/macleod/runs/exp/base")
    ap.add_argument("--net", type=Path, help="network file (default: from the run's run.json)")
    ap.add_argument("--metric", choices=list(METRICS), default="speed")
    ap.add_argument("--step", type=int, choices=[15, 30, 60], default=30, help="minutes per PNG panel")
    ap.add_argument("--gif-step", type=int, choices=[15, 30, 60], default=15, help="minutes per GIF frame")
    ap.add_argument("--begin", type=float, default=54000)
    ap.add_argument("--end", type=float, default=61200)
    ap.add_argument("--geh-hour", type=int, default=16)
    ap.add_argument("--sites", default=None, help="count-site file for the GEH dots (default sim/macleod/count_sites.json)")
    ap.add_argument("--out-prefix", type=Path, help="default: <run>/jam_map")
    a = ap.parse_args()
    if a.sites:
        global SITES_FILE
        SITES_FILE = Path(a.sites)
    run = a.run
    ed15p = run / "ed15.xml"
    if not ed15p.exists():
        sys.exit(f"{ed15p} not found: this run has no 15-minute edge data. "
                 f"Re-run it with experiment.py --detail (e.g. --hours 2 --detail for 3-5 pm).")
    net = a.net
    if net is None and (run / "run.json").exists():
        net = Path(json.loads((run / "run.json").read_text(encoding="utf-8"))["net"])
    net = net or SIM / "macleod.net.xml"
    ed15 = read_intervals(ed15p)
    have = sorted({ib for ib, _, _ in ed15})
    m = Map(net)
    sites = geh_by_site(run, a.geh_hour, ed15)
    prefix = a.out_prefix or run / "jam_map"
    title_run = f"{run.name} · {Path(net).parent.name}/{Path(net).name}"

    def slices(step: int):
        out = []
        t = a.begin
        while t < a.end:
            blocks = [d for ib, _, d in ed15 if t <= ib < t + step * 60]
            if blocks:
                out.append((t, t + step * 60, merge(blocks)))
            else:
                print(f"no 15-minute data for {clock(t)}: skipped (run covers {clock(have[0])}-{clock(ed15[-1][1])})")
            t += step * 60
        return out

    # ---- PNG grid ----
    sl = slices(a.step)
    if not sl:
        sys.exit("no data in the chosen time window")
    ncol = 2 if len(sl) <= 4 else 4
    nrow = math.ceil(len(sl) / ncol)
    x0, x1, y0, y1 = m.box
    aspect = (y1 - y0) / (x1 - x0)
    pw = 4.2 if ncol == 2 else 3.6
    fig, axs = plt.subplots(nrow, ncol, figsize=(pw * ncol, pw * aspect * nrow + 2.5), squeeze=False)
    fig.patch.set_facecolor(BG)
    for ax, (b, e, d) in zip(axs.flat, sl):
        m.draw(ax, d, a.metric, sites, f"{clock(b)}–{clock(e)} pm")
    for ax in list(axs.flat)[len(sl):]:
        ax.set_visible(False)
    H = fig.get_figheight()
    top = 1 - 1.05 / H
    fig.text(0.02, 1 - 0.12 / H, f"Where it jams, {clock(a.begin)}–{clock(a.end)} pm", ha="left", va="top",
             fontsize=19, fontweight="bold", color=INK)
    fig.text(0.02, 1 - 0.55 / H, title_run, fontsize=10, color=MUTED, va="top")
    legend(fig, a.metric, sites, a.geh_hour, 0.0, fs=11)
    fig.subplots_adjust(left=0.01, right=0.99, top=top, bottom=1.45 / fig.get_figheight(), wspace=0.03, hspace=0.08)
    png = prefix.with_suffix(".png")
    fig.savefig(png, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"wrote {png}")

    # ---- GIF, one bigger frame per slice ----
    from PIL import Image
    frames = []
    for b, e, d in slices(a.gif_step):
        fig = plt.figure(figsize=(5.4, 5.4 * aspect + 2.2))
        fig.patch.set_facecolor(BG)
        ax = fig.add_axes([0.01, 2.0 / fig.get_figheight(), 0.98, 1 - 2.55 / fig.get_figheight()])
        m.draw(ax, d, a.metric, sites, f"{clock(b)}–{clock(e)} pm", lw_scale=1.25)
        fig.text(0.02, 1 - 0.12 / fig.get_figheight(), f"Where it jams · {run.name}", fontsize=10, color=MUTED, va="top")
        legend(fig, a.metric, sites, a.geh_hour, 0.0, fs=9.5, stacked=True)
        fig.canvas.draw()
        frames.append(Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB"))
        plt.close(fig)
    gif = prefix.with_suffix(".gif")
    pal = [f.quantize(colors=64, method=Image.Quantize.MEDIANCUT) for f in frames]
    pal[0].save(gif, save_all=True, append_images=pal[1:], duration=[1400] * (len(pal) - 1) + [2800], loop=0,
                optimize=True)
    print(f"wrote {gif} ({len(frames)} frames)")


if __name__ == "__main__":
    main()
