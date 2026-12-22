"""Compare two runs' flows at the counted sites for one hour (GEH, sim vs count).

Run:  .venv/Scripts/python scripts/compare_runs.py RUN_A RUN_B [--hour 16]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

SIM = Path(__file__).resolve().parents[1] / "sim" / "macleod"


def flows(run: str, hour: int) -> dict[str, dict]:
    txt = (SIM / "runs" / run / "seed1" / "edgedata.xml").read_text(encoding="utf-8")
    for b in re.finditer(r'<interval begin="([\d.]+)"(.*?)</interval>', txt, flags=re.S):
        if int(float(b.group(1)) // 3600) == hour:
            return {m.group(1): dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
                    for m in re.finditer(r'<edge id="([^"]+)"([^>]*)/>', b.group(2))}
    return {}


def geh(m: float, c: float) -> float:
    return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--hour", type=int, default=16)
    a = ap.parse_args()
    sites = json.loads((SIM / "count_sites.json").read_text(encoding="utf-8"))
    fa, fb = flows(a.a, a.hour), flows(a.b, a.hour)
    rows = []
    for s in sites:
        c = s["hourly"][str(a.hour)]
        va = float(fa.get(s["edge"], {}).get("entered", 0)) + float(fa.get(s["edge"], {}).get("departed", 0))
        vb = float(fb.get(s["edge"], {}).get("entered", 0)) + float(fb.get(s["edge"], {}).get("departed", 0))
        rows.append((geh(vb, c) - geh(va, c), s["section"], s["dir"], c, va, vb, geh(va, c), geh(vb, c)))
    for name, f in ((a.a, 6), (a.b, 7)):
        g = [r[f] for r in rows]
        print(f"{name:<10} GEH<5 {100 * sum(x < 5 for x in g) / len(g):3.0f}%  GEH<10 {100 * sum(x < 10 for x in g) / len(g):3.0f}%  "
              f"total sim/count {sum(r[4 if f == 6 else 5] for r in rows) / sum(r[3] for r in rows):.2f}")
    print("Biggest changes (GEH b - a):")
    for r in sorted(rows, key=lambda r: r[0])[:6] + sorted(rows, key=lambda r: r[0])[-6:]:
        print(f"  {r[0]:+6.1f}  {r[1]:<11}{r[2]} count {r[3]:5.0f}  {a.a} {r[4]:5.0f}  {a.b} {r[5]:5.0f}")


if __name__ == "__main__":
    main()
