"""Elbow Dr & Sifton Blvd SW: a lagging northbound left with the movements it does not block (Dec 27).

The City counted 632 cars/h turning left from Elbow NB onto Sifton (2026-09-04), from one lane. The estimated plan
gives that left about 21 s of protected green in 150 s, so the queue spills back past Lansdowne. It also holds the
Sifton EB right turn (421 of the 455 counted there) at red during that left, though the two never meet.

New plan, same cycle: SB and NB through; then NB left with NB through and the EB right; then Sifton EB.

rebuild.py applies this after estimate_timings.py. By hand:

    .venv/Scripts/python scripts/patch_signals.py IN.add.xml OUT.add.xml
"""
import re
import sys
from pathlib import Path

import sumolib

ROOT = Path(__file__).resolve().parents[1]
TLS = "GS_29546224"
# link index -> movement, checked against the network before anything is written
LINKS = {0: ("46786905#0", "477845101#0"), 1: ("46786905#0", "477845101#0"), 2: ("46786905#0", "-471673168#3"),
         3: ("471673168#1", "-46786905#1"), 4: ("471673168#1", "477845101#0"), 5: ("465120934#0", "-471673168#3"),
         6: ("465120934#0", "-46786905#1"), 7: ("465120934#0", "-46786905#1"), 8: ("465120934#0", "477845101#0")}
SPLIT = (0.42, 0.40, 0.18)     # of the green: Elbow both ways, NB left, Sifton EB
STATES = ("GGgsrGGGg", "yyysryyyg", "GGGGrrrrr", "yyyGrrrrr", "rrrGGGrrr", "rrryyGrrr")


def apply(src: Path, dst: Path) -> None:
    net = sumolib.net.readNet(str(ROOT / "sim/macleod/macleod.net.xml"), withPrograms=True)
    got = {i: (a.getEdge().getID(), b.getEdge().getID()) for a, b, i in net.getTLS(TLS).getConnections()}
    if got != LINKS:
        sys.exit(f"{TLS}: the network's links have changed: {got}")
    txt = src.read_text(encoding="utf-8")
    m = re.search(rf'(<tlLogic id="{TLS}"[^>]*>)(.*?)(\s*</tlLogic>)', txt, re.S)
    old = [float(d) for d in re.findall(r'duration="([\d.]+)"', m.group(2))]
    if len(old) != 6:
        sys.exit("expected six phases")
    yellow, green = old[1::2], sum(old[::2])
    g = [round(green * s) for s in SPLIT]
    g[0] += round(green - sum(g))
    dur = [g[0], yellow[0], g[1], yellow[1], g[2], yellow[2]]
    # yellow only for what loses its green next: NB through and left stay on into the left's own phase
    st = list(STATES)
    st[1] = "GGgsryyyy"
    body = "".join(f'\n    <phase duration="{d:g}" state="{s}"/>' for d, s in zip(dur, st))
    dst.write_text(txt[:m.start(2)] + body + txt[m.end(2):], encoding="utf-8")
    print(f"{TLS}: greens {old[::2]} -> {g}, cycle {sum(old):g} -> {sum(dur):g} s")


if __name__ == "__main__":
    apply(*map(Path, sys.argv[1:3]))
