"""Build the SUMO road network for the first corridor from OpenStreetMap.

1. Download OSM roads in the corridor box (Overpass API).
2. Convert to a SUMO network with netconvert, cropped to the study area.
3. Make the signals match the City's list: add a signal wherever the City
   has one and OSM doesn't, and remove OSM signals the City doesn't have
   (usually pedestrian flashers tagged as signals). Writes a report to
   sim/macleod/signal_check.json.

Run:  .venv/Scripts/python scripts/build_network.py
"""
from __future__ import annotations

import json
import os
import re
import math
import subprocess
import sys
import time
from pathlib import Path

import requests
import sumo
import sumolib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_data import CORRIDOR_BBOX  # noqa: E402

OUT = ROOT / "sim" / "macleod"
OSM = OUT / "macleod.osm.xml"
NET = OUT / "macleod.net.xml"
PAD = 0.004  # degrees of extra map around the box, so edge roads are whole

ROAD_TYPES = "motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified|residential"


def download_osm() -> None:
    w, s, e, n = CORRIDOR_BBOX
    box = f"{s - PAD},{w - PAD},{n + PAD},{e + PAD}"
    query = f"""
[out:xml][timeout:120];
(
  way["highway"~"^({ROAD_TYPES})$"]({box});
  // Mall ring roads and signalized entrances (e.g. Chinook Centre), but not
  // parking aisles or driveways.
  way["highway"="service"]["service"!~"^(parking_aisle|driveway|drive-through|alley|emergency_access)$"]["access"!~"^(private|no)$"]({box});
  node["highway"="traffic_signals"]({box});
);
(._;>;);
out body;
// Turn bans (review 8: the first download had none, so netconvert allowed
// every banned movement). Output as relations only: members are above.
relation["type"="restriction"]({box});
out body;
"""
    print("Downloading OpenStreetMap roads...")
    mirrors = ["https://overpass-api.de/api/interpreter",
               "https://overpass.kumi.systems/api/interpreter",
               "https://overpass.private.coffee/api/interpreter"]
    ua = {"User-Agent": "calgary-traffic-sim (open source research)"}
    OSM.parent.mkdir(parents=True, exist_ok=True)
    for old in OSM.parent.glob("macleod.tile*.osm.xml"):
        old.unlink()
    for attempt, wait in enumerate([0, 20, 60]):
        time.sleep(wait)
        for url in mirrors:
            try:
                r = requests.post(url, data={"data": query}, timeout=180, headers=ua)
                r.raise_for_status()
                if b"<osm" not in r.content[:2000]:
                    raise requests.RequestException("reply was not OSM XML")
                OSM.write_bytes(r.content)
                print(f"  {OSM.relative_to(ROOT)}: {len(r.content) // 1024} KB from {url}")
                return
            except requests.RequestException as err:
                print(f"  {url} failed ({str(err)[:60]})")
    # Fallback: the main OSM map API, in tiles small enough for its node limit.
    # It returns every map feature; netconvert keeps only the roads.
    print("  Overpass unavailable; using the OSM map API in tiles")
    OSM.unlink(missing_ok=True)
    nx, ny = 2, 3
    x0, y0, x1, y1 = w - PAD, s - PAD, e + PAD, n + PAD
    for i in range(nx):
        for j in range(ny):
            bb = (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny,
                  x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny)
            r = requests.get("https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(f"{v:.5f}" for v in bb),
                             timeout=300, headers=ua)
            r.raise_for_status()
            tile = OSM.parent / f"macleod.tile{i}{j}.osm.xml"
            tile.write_bytes(r.content)
            print(f"  {tile.name}: {len(r.content) // 1024} KB")


def ensure_restrictions() -> None:
    """Turn bans live in OSM restriction relations. A copy of macleod.osm.xml
    made before Dec 23 has none (the file is not in git), so fetch them for
    the same box and add them, leaving the roads as they are."""
    if not OSM.exists() or "<relation" in OSM.read_text(encoding="utf-8"):
        return
    w, s, e, n = CORRIDOR_BBOX
    box = f"{s - PAD},{w - PAD},{n + PAD},{e + PAD}"
    q = f'[out:xml][timeout:120];relation["type"="restriction"]({box});out body;'
    ua = {"User-Agent": "calgary-traffic-sim (open source research)"}
    for url in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]:
        try:
            r = requests.post(url, data={"data": q}, timeout=180, headers=ua)
            r.raise_for_status()
            rels = re.findall(r"<relation .*?</relation>", r.text, flags=re.S)
            src = OSM.read_text(encoding="utf-8")
            OSM.write_text(src.replace("</osm>", "\n".join(rels) + "\n</osm>"), encoding="utf-8")
            print(f"  added {len(rels)} turn-ban relations to {OSM.name}")
            return
        except requests.RequestException as err:
            print(f"  {url} failed ({str(err)[:60]})")
    sys.exit("! no turn-ban relations in the OSM file and Overpass is unavailable; not building without them")


def osm_files() -> list[Path]:
    return [OSM] if OSM.exists() else sorted(OSM.parent.glob("macleod.tile*.osm.xml"))


FULL_SIGNAL_TYPES = {"Traffic signal", "Traffic signal T intersection", "1/2 signal", "1/4 signal"}
MATCH_M = 50     # a City signal and a SUMO signal this close are the same one
SNAP_M = 45      # how far from a City signal we look for the junction to signalize


# Divided-road crossings netconvert will not join on its own ("Not joining
# junctions ... (6 incoming edges)"), so only one inner node got the signal
# and the real crossing nodes were give-way: Blackfoot SB yielded to 58 Ave
# and Blackfoot never stopped at 42 Ave (review on branch review-3, F1).
FORCED_JOINS = [
    "12368523551 12368523552 12368523553 12368523555 4499930209 4499930218",          # Blackfoot & 42 Ave
    "2600328343 2600328388 74823699 74823691 4721615160 4721615163 4721615167 4721615173 4721615175",  # Blackfoot & 58 Ave
    # Review 18: the frontage road joined 75 Ave SW at a give-way junction just before the
    # Macleod signal; red queues stood across it and side-street cars drove through them.
    # Review 19: 13151619503 sits 1.8 m from 172682787; leaving it out made 75 Ave loop
    # out and back in through two stop lines, and MACLEOD15 S fell from 2,728 to 1,592.
    # r20/r21: the four-node versions of this join cut Macleod SB at 75 Ave by 7-8 points
    # a seed (MACLEOD15 S 2,728 -> 1,299 cars/h).
    # "172682787 13151619503 13151607091 13151607092",                                 # Macleod & 75 Ave SW
    # Review 20: the real cause was a fifth node, the signalled crosswalk 11800010708 between
    # 13151619503 and 13151607092; without it four 0.2 m pieces left and re-entered the signal.
    # (100 s of green is ~3,600 cars/h against 2,885 counted, so the green cut was not the cause.)
    "172682787 13151619503 11800010708 13151607091 13151607092",                       # Macleod & 75 Ave SW
]


def join_file() -> Path:
    f = OUT / "joins.nod.xml"
    f.write_text("<nodes>\n" + "".join(f'  <join nodes="{j}"/>\n' for j in FORCED_JOINS) + "</nodes>\n",
                 encoding="utf-8")
    return f


def netconvert(src: list[str], extra: list[str] | None = None, out: Path | None = None,
               turn_lanes: bool = True) -> None:
    exe = Path(sumo.SUMO_HOME) / "bin" / "netconvert"
    w, s, e, n = CORRIDOR_BBOX
    args = [
        str(exe), *src,
        "--output-file", str(out or NET),
        "--geometry.remove", "--roundabouts.guess", "--ramps.guess",
        "--junctions.join", "--tls.guess-signals", "--tls.discard-simple", "--tls.join",
        "--tls.default-type", "static",
        "--tls.cycle.time", "120",          # placeholder until timings are estimated
        "--edges.join", "--remove-edges.isolated", "--keep-edges.components", "1",
        "--keep-edges.in-geo-boundary", f"{w - PAD},{s - PAD},{e + PAD},{n + PAD}",
        "--osm.turn-lanes", "true" if turn_lanes else "false",
        "--default.junctions.radius", "8",
        "--no-turnarounds.except-deadend",
        "--output.street-names", "true",
        "--verbose", "false",
        *(extra or []),
    ]
    subprocess.run(args, check=True)


def metres(a, b) -> float:
    dx = (a[0] - b[0]) * 111_320 * math.cos(math.radians(a[1]))
    dy = (a[1] - b[1]) * 110_540
    return math.hypot(dx, dy)


def city_signals(net) -> list[dict]:
    """Every City signal (any type) inside the network's area."""
    (x0, y0, x1, y1) = net.getBoundary()
    lo, hi = net.convertXY2LonLat(x0, y0), net.convertXY2LonLat(x1, y1)
    feats = json.loads((ROOT / "docs" / "data" / "signals.geojson").read_text(encoding="utf-8"))["features"]
    out = []
    for f in feats:
        lon, lat = f["geometry"]["coordinates"]
        if lo[0] <= lon <= hi[0] and lo[1] <= lat <= hi[1]:
            out.append({"name": f["properties"]["name"], "type": f["properties"]["type"],
                        "corridor": f["properties"]["corridor"], "ll": (lon, lat)})
    return out


def sumo_signals(net) -> list[tuple[str, tuple[float, float]]]:
    out = []
    for tls in net.getTrafficLights():
        nodes = {c[0].getEdge().getToNode() for c in tls.getConnections()}
        if nodes:
            xs, ys = zip(*[n.getCoord() for n in nodes])
            out.append((tls.getID(), net.convertXY2LonLat(sum(xs) / len(xs), sum(ys) / len(ys))))
    return out


def fixes(net) -> tuple[list[str], list[str], list[str]]:
    """Junctions to signalize, signals to remove, and City signals we couldn't place."""
    city = city_signals(net)
    sim = sumo_signals(net)
    to_set, unplaced = [], []
    for c in city:
        if c["type"] not in FULL_SIGNAL_TYPES:
            continue
        if any(metres(c["ll"], ll) < MATCH_M for _, ll in sim):
            continue
        x, y = net.convertLonLat2XY(*c["ll"])
        cands = [nd for nd in net.getNodes()
                 if len(nd.getIncoming()) + len(nd.getOutgoing()) >= 3
                 and math.dist(nd.getCoord(), (x, y)) < SNAP_M]
        if cands:
            to_set.append(min(cands, key=lambda nd: math.dist(nd.getCoord(), (x, y))).getID())
        elif c["corridor"]:
            unplaced.append(c["name"])
    # Remove SUMO signals with no City signal of any kind nearby. Flashers and
    # RRFBs become plain priority crossings here; pedestrians come later.
    to_unset = [tid for tid, ll in sim
                if not any(metres(ll, c["ll"]) < MATCH_M and c["type"] in FULL_SIGNAL_TYPES for c in city)]
    return sorted(set(to_set)), to_unset, unplaced


def late_bays() -> None:
    """Pass 4: run the left-bay rule again on the finished network. Pass 2's
    bay rule sees the network from pass 1, and some approaches only qualify
    after the later passes (Heritage & Macleod had no left lane on any of its
    four approaches, so no left arrows either; review 2b). netconvert's
    warnings for this pass go to sim/macleod/netconvert_pass4.log."""
    net = sumolib.net.readNet(str(NET))
    widen = {}
    lf = OUT / "lanes.edg.xml"
    if lf.exists():
        widen = {k: int(v) for k, v in re.findall(r'edge id="([^"]+)" numLanes="(\d+)"', lf.read_text(encoding="utf-8"))}
    bays, con = left_bays(net, widen)
    if not bays:
        return
    ef, cf = OUT / "left_bays_late.edg.xml", OUT / "left_bays_late.con.xml"
    ef.write_text("<edges>\n" + "".join(f'  <edge id="{k}" numLanes="{v}"/>\n' for k, v in bays.items())
                  + "</edges>\n", encoding="utf-8")
    cf.write_text("<connections>\n" + con + "\n</connections>\n", encoding="utf-8")
    tmp = NET.with_suffix(".pass3.xml")
    NET.replace(tmp)
    with open(OUT / "netconvert_pass4.log", "w", encoding="utf-8") as log:
        r = subprocess.run([str(Path(sumo.SUMO_HOME) / "bin" / "netconvert"), "--sumo-net-file", str(tmp),
                            "--edge-files", str(ef), "--connection-files", str(cf), "--output-file", str(NET),
                            *(["--remove-edges.explicit", ",".join(x for x in AERIAL_REMOVE if net.hasEdge(x))]
                              if any(net.hasEdge(x) for x in AERIAL_REMOVE) else []),
                            "--output.street-names", "true", "--no-turnarounds.except-deadend"],
                           stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        tmp.replace(NET)
        print("  (late left bays could not be applied; network left without them)")
        return
    tmp.unlink()
    print(f"  late left-turn bays on {len(bays)} more pieces (warnings in netconvert_pass4.log)")


# Stop-line lane layouts read from the City's 2025 aerial photos (review-5,
# confirmed by a blind second reader on review-5b, 95% agreement). Lanes are
# listed right to left; each lane gets the moves named (r right, s through,
# l left). Applied last, so they override everything the rules above guessed.
AERIAL_LANES = {
    "1425971197#0": "r|s|s|s|l",    # Macleod SB at Southland
    "459807827#0":  "r|s|s|l|l",    # Southland EB at Macleod
    "460544443#0":  "r|s|s|s|l",    # Macleod NB at 71 Ave (left bay, 3 through, right)
    "202727237":    "l|l",          # Glenmore off-ramp at Blackfoot: two lefts
    "198384138#0":  "rs|s|l",       # 42 Ave WB at Macleod: 3 lanes (photo: slip + lefts; through layout assumed)
    "232815437#1":  "rs|s",         # 42 Ave EB leaving Macleod: 2 lanes
    "198384136#7":  "r|s|s",        # 42 Ave EB at Manhattan: slip lane + 2 through
    "198384137#4":  "rs|ls",        # 42 Ave WB at Manhattan
    "460544426#0":  "s|s|s|l",      # review 11: rights leave on slip 251569762 upstream    # Blackfoot NB at 46 Ave: left bay, 3 through, right
    "460544424#0":  "r|s|s|l",      # Manhattan Rd EB at Blackfoot
    "460544417#0":  "r|s|s|l",      # 46 Ave WB at Blackfoot
    "464665350#1":  "rs|s|s|l",     # Macleod NB at 39 Ave (median lane went to a parking lot)
    "464665346#1":  "rs|s|s|l",     # Macleod SB at 39 Ave: 4 lanes, no right-only lane
    "463680489#0":  "r|s|l",        # Chinook exit at 61 Ave: 3 lanes
    "460895719#0":  "rs|s|l",       # 42 Ave EB at Blackfoot: middle lane through only
    "453229248#0":  "s|s|l",        # 42 Ave WB at Blackfoot
    "460544403#0":  "s|s",          # 58 Ave EB at Blackfoot: 2 through; rights use slip 254240237 (review-5c)
    "460544413#0":  "rs|s",         # 58 Ave WB at Blackfoot: lefts use the turning roadway
    # Manhattan Rd EB at Blackfoot (review-5c): stop line l,s,s; rights on the
    # slip 251569760, fed by a 4-lane approach instead of one lane for 91 m.
    "460544424#0":  "s|s|l",
    "251569763-AddedOffRampEdge": "r|s|s|s",
    "251569763":    "s|s",
    # 71 Ave WB at Blackfoot (review-5c; OSM turn:lanes:backward=left|right)
    "-202727239":   "r|l",
    # Blackfoot SB at 71 Ave (review-5c): 4 lanes s,s,s,l; the 5th was the
    # tail of the Glenmore ramp merge lane
    "495775866":    "s|s|s|l",
}

# Review 9 (second aerial pass), high-confidence items.
AERIAL_LANES.update({
    # 42 Ave WB into Macleod: 3 lanes for ~115 m (count site 42AVS2B)
    "127619001#0": "rs|s|ls", "127619001#1": "s|s|ls", "127619001#2": "rs|s|s",
    # Macleod SB at Southland: kerb lane >=215 m, left bay ~150 m
    "1443991191#6_s": "rs|s|s|s|s", "1425971199#1": "rs|s|s|s|s", "1425971199#2": "s|s|s|s|s",
    # Blackfoot SB south of Manhattan: 3 lanes mid-block, kerb lane the last 100 m, no median bay
    "460544407#0_s": "r|s|s|sl",    # review 11: lane 0 right only
    # Blackfoot NB at 42 Ave: no pinch to 3 where the road is 6 wide
    "465134762": "s|s|s|s|s|s", "465134761": "s|s|s|s|s|s", "453229256": "s|s|s|s|s|s",
    # count-site lane counts
    "-201498655#0": "rs|ls", "464855635#1": "rs|s|s|l", "232815437#3": "rs|s",
    # Blackfoot SB left to 42 Ave: one lane
    "453229265#0": "l",
})
# Split a piece of road this many metres from its downstream end; the new
# downstream piece gets the second id (review 9: bays shorter than the piece).
AERIAL_SPLITS = {"1443991191#6": (110, "1443991191#6_s"), "460544407#0": (100, "460544407#0_s"),
                 # review 11
                 "1560907168": (50, "1560907168_n"), "199120402": (54, "199120402_e"),
                 "495775864": (85, "495775864_s"), "253744928#1": (100, "253744928#1_n")}
AERIAL_LANES.update({
    "253744928#1_n": "r|s|s|s",     # Blackfoot NB at 71 Ave: kerb right lane the last 100 m
    "1475145921#0": "rs|s|l",       # ELBOW5 A: 3 lanes, not 4
    # 42 Ave WB at 39 Ave SE (review 12): right and through had shared lane 0
    # (1,122/h) while lane 1 was left-only into a driveway with 0 cars
    "-198384136#2": "r|s",
    # 39 Ave SE SB at 42 Ave (review 14): 2 lanes for 72 m, left arrows in the median lane
    "254096346#11": "rs|l",
})
# Review 14: the "plaza" legs at Macleod & 39 Ave are two driveway mouths at
# car-lot corners with no signal heads; as signal legs they took 18 s a cycle.
AERIAL_REMOVE = ["482385667", "-482385667", "1450412539", "-1450412539",
                 # Review 18: two empty service stubs split 39 Ave SE's approach to Macleod into
                 # 7 m pieces with give-way junctions; collisions came from cars crossing the red queue.
                 "1450412543", "-1450412543", "1450412564", "-1450412564"]
# Lane count only; wiring comes from AERIAL_CONS (both moves are "straight").
AERIAL_NUMLANES = {"200876378#1-AddedOffRampEdge": 4, "460544407#0": 3,
                   # review 11
                   "1560907168": 3, "1560907168_n": 5, "199120402": 3, "199120402_e": 4, "468622631": 5,
                   "495775864": 4, "495775864_s": 4,
                   "127619001#3": 3}   # review 15: 42 Ave WB at Macleod

# Review 17: weave and merge lengths on Glenmore, painted tip to painted tip
# (aerial reviews 9, 11 and 17). Driving length only: shapes, lanes and wiring
# are untouched, and the neighbouring pieces give up the same metres.
AERIAL_LENGTHS = {
    # WB weave, Blackfoot SB ramp on -> Fairmount off: 144 m -> 222 m
    "217651089": 222, "4814000": 666, "4483124": 206, "1525303464": 270,
    # WB weave between the Blackfoot loops: 116 m -> 152 m
    "202727232": 152, "217100822": 382, "45409647": 365,
    "1570327368": 271,   # between the two weaves
    "1570327369": 312,   # WB->SB loop
    # EB merge of the Macleod on-ramp: 84 m -> 143 m
    "45409788#1-AddedOnRampEdge": 143, "314490063": 201, "1269839274": 415,
    # EB weave, Fairmount on -> Blackfoot off (review 11): 196 m -> 245 m
    "198245754": 245, "45409785": 206, "463645026": 87, "1552206536": 232, "4813998": 89,
    # Blackfoot SB on the bridge, loop on -> loop off (review 11): 137 m -> 161 m
    "9608498": 161, "495775863": 400, "4472710": 263, "463617349": 69,
    # WB exit lane to Macleod: 63 m -> 85 m
    "48238002": 85, "45409779": 174, "1389218070": 516, "40253559": 74,
}

# Explicit lane-to-lane wiring that goes with AERIAL_LANES: (from, to,
# [(fromLane, toLane), ...]). Replaces every connection from -> to.
AERIAL_CONS = [
    ("1338653385", "460544403#0", [(1, 0), (2, 1)]),                  # 58 Ave EB; lane 0 keeps the slip
    ("251569763", "251569763-AddedOffRampEdge", [(0, 0), (0, 1), (1, 2), (1, 3)]),
    ("198384141#14", "251569763", [(0, 0), (1, 1)]),                  # Manhattan: lane 1 also goes straight
    ("251569763-AddedOffRampEdge", "460544424#0", [(1, 0), (2, 1), (3, 2)]),
    ("-1558039028#0", "-202727239", [(0, 0), (1, 1)]),                # 71 Ave WB; lane 1 keeps the frontage road
    # Blackfoot SB at 71 Ave (review 11): the ramp merge lane (lane 0) ends 85 m before the bar
    ("202727240", "495775864", [(0, 0), (1, 1), (2, 2), (3, 3)]),
    ("495775864", "495775864_s", [(0, 0), (1, 0), (2, 1), (3, 2), (3, 3)]),
    ("495775864_s", "495775866", [(0, 0), (1, 1), (2, 2), (3, 3)]),
    # Blackfoot NB at Manhattan (review 11): 3 through lanes all the way, slip and left bay at the end
    ("1560907168", "1560907168_n", [(0, 0), (0, 1), (1, 2), (2, 3), (2, 4)]),
    ("1560907168_n", "251569762", [(0, 0)]),
    ("1560907168_n", "460544426#0", [(1, 0), (2, 1), (3, 2), (4, 3)]),
    # 58 Ave EB into Blackfoot (review 11): two through lanes, not one
    ("453658299", "1551626254", [(0, 0), (0, 1), (1, 2)]),
    ("1551626254", "1338653387", [(1, 0), (2, 1), (2, 2)]),
    ("1338653387", "1338653386", [(0, 0), (0, 1), (1, 2), (2, 3), (2, 4)]),
    # Heritage EB into Blackfoot (review 11): right lane, 2 through, lefts of 128 and 85 m
    ("468622641", "199120402", [(0, 0), (0, 1), (1, 2)]),
    ("199120402", "199120402_e", [(0, 0), (1, 1), (2, 2), (2, 3)]),
    ("199120402_e", "468622631", [(0, 0), (1, 1), (2, 2), (3, 3), (3, 4)]),
    ("468622631", "468622630", [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)]),
    # Macleod at Glenmore (review 11): feed the ramp slips from Macleod, SB lanes not shifted
    ("1570329008", "464635535", [(0, 0), (1, 1), (2, 2), (3, 3), (3, 4)]),
    ("460544442#2", "464635537#0", [(0, 0), (0, 1), (1, 2), (2, 3), (3, 4)]),
    # Blackfoot SB at 53 Ave (review 11)
    ("460544407#0", "460544407#0_s", [(0, 0), (0, 1), (1, 2), (2, 3)]),
    ("200876378#1-AddedOffRampEdge", "453229260", [(0, 0), (1, 1), (2, 2)]),  # Blackfoot SB at 42 Ave, s|s|s|L
    ("200876378#1-AddedOffRampEdge", "453229265#0", [(3, 0)]),
]
# Review 15
AERIAL_CONS += [
    # Macleod & 4 St / 56 Ave SW: the unsignalled left across Macleod (count 11/h) and its
    # U-turn back onto Macleod SB carried 253-304/h and shut 2 of 3 NB lanes from 16:15.
    ("460544427", "201498656", []),            # an empty list deletes the connection
    ("460544428", "460544427", []),
    # Macleod & 71 Ave: the NB slip keeps only its right turn
    ("235371190", "464635538#0", []), ("235371190", "-460544437#2", []), ("235371190", "460544438#0", []),
    # 42 Ave WB at Macleod: 3 lanes for the last 90 m (review 5), kerb lane to the slip, two to the bar
    ("127619001#2", "127619001#3", [(0, 0), (1, 1), (2, 2)]),
    # Review 19: Elbow NB at 50 Ave, the median lane fed only the left bay, so all through
    # traffic used one lane (857 cars/h against about 885 capacity, a 350 m queue).
    ("460544449#8", "1475145921#0", [(0, 0), (1, 1), (1, 2)]),
    ("127619001#3", "132985468", [(0, 0)]),
    ("127619001#3", "198384138#0", [(1, 0), (1, 1), (2, 2)]),
]

# Review 23 arms, switched on with REVIEW23_ARMS=sfdrive,circles,tagged while
# they are tested one at a time; adopted ones move out of here.
ARMS = set(filter(None, os.environ.get("REVIEW23_ARMS", "").split(",")))
# Elbow NB past 50 Ave (review 23, adopted r26): the 50 Ave slip takes lane 0 of 1270800555,
# so Elbow's two lanes landed on lanes 1-2 and lane 2 becomes the 49 Ave left bay: the median
# through lane dead-ended 37 m on. Photo: two continuous through lanes. ELBOW5 A 978 -> 1,092
# (0 -> 5 of 5 seeds), ELBOW4 B 1 -> 5 of 5.
AERIAL_CONS += [("460544448#0", "1270800555", [(0, 0), (1, 1), (1, 2)])]
if True:   # wbramp, adopted after r31 (seeds 6-10: neutral on score; ramp waiting ~2,450 s -> 4 s)
    # Review 33: the Glenmore WB off-ramp to Macleod is short of room. Photo: the third
    # (kerb) lane opens at the side road, 95-105 m from the stop line (model 59 m), and
    # two lanes run back 175-200 m (model 159 m). Wiring matches the paint; only length.
    AERIAL_SPLITS["40253559"] = (30, "40253559_e")
    AERIAL_LENGTHS["40253559"] = 44          # keeps review 17's 74 m in total
    AERIAL_LENGTHS["40253559_e"] = 30
    AERIAL_NUMLANES["40253559_e"] = 2
    AERIAL_NUMLANES["464635546#1"] = 3
    AERIAL_CONS += [("40253559", "40253559_e", [(0, 0), (0, 1)]),
                    ("40253559_e", "464635546#0", [(0, 0), (1, 1)]),
                    ("464635546#0", "464635546#1", [(0, 0), (0, 1), (1, 2)]),
                    ("-47472277#0", "464635546#1", [(0, 0)]),
                    ("464635546#1", "464635545", [(0, 0), (1, 1), (2, 2)])]
if True:   # loopA, adopted with loopAB after r38
    # Review 37 arm A: Elbow SB's jug-handle loop to Lansdowne. Its right lane 39596528#1 is a
    # give-way merge onto Elbow SB behind an island (OSM no_left_turn 6865459): it cannot cross
    # Elbow. The crossing lane cannot turn right onto Elbow SB (OSM no_right_turn 6865456).
    AERIAL_CONS += [("39596528#1", "4868585#0", []), ("39596528#1", "39596527#0", []),
                    ("39596528#1", "464891516#0", []), ("464891514#0", "-471673167", [])]
if True:   # loopAB, adopted after r38 (68% vs 65%, better by the review 25 rule)
    # Review 37 arm B: two lanes through the loop (photo), the left one for the crossing only.
    AERIAL_NUMLANES["464891509#1"] = 2
    AERIAL_CONS += [("-1421629491", "464891509#1", [(0, 0), (0, 1)]),
                    ("464891509#1", "464891509#2", [(0, 0), (1, 1)]),
                    ("464891509#2", "39596528#0", [(0, 0), (0, 1)]),
                    ("464891509#2", "464891514#0", [(1, 0)])]
if "no38a" in ARMS:
    # Review 33 finding 5: 38A Ave SE turns left across Macleod with no signal (75 cars/h made it,
    # 3.7 min wait each, 133 planned) 100 m from the 39 Ave signal. Nobody would at 4:30 pm.
    AERIAL_CONS += [("132954589#2", "464665346#0", [])]
if "sfdrive" in ARMS:
    # Southland & Fairmount: two 7-8 m driveway mouths had become signal legs, and WB's
    # median lane led only to one (OSM: left|||right).
    AERIAL_REMOVE += ["486718811", "-486718811", "1466128948", "-1466128948"]
    AERIAL_LANES["1551216249#0"] = "r|s|s|l"
if "uturn53" in ARMS:
    # Review 28, finding 5: Blackfoot & 53 Ave SE. The two carriageway nodes are joined by
    # the 0.2 m piece -4450423#11, so the northbound left bay -> -4450423#11 -> Blackfoot
    # southbound is a U-turn in two left turns, which the U-turn pass cannot see (454
    # cars/h in r26, all from ramp 9608497 to the south exit). Only the northbound left
    # bay reaches that piece; 53 Ave eastbound keeps its own right turn onto southbound.
    AERIAL_CONS += [("-4450423#11", "460544407#1", [])]
    # Review 31, finding 3 (review 16 first): the U-turn at the cut end of 42 Ave SE east of
    # Blackfoot (453229249 -> 453229248#0) carried 375 cars/h in main, every car on the 42 Ave
    # westbound approach. A cut end is an entrance and an exit, not a place to turn round.
    AERIAL_CONS += [("453229249", "453229248#0", [])]


def aerial_lanes() -> None:
    """Pass 5: apply AERIAL_SPLITS, then AERIAL_LANES (lane counts and per-lane moves)."""
    netconvert_bin = str(Path(sumo.SUMO_HOME) / "bin" / "netconvert")
    net = sumolib.net.readNet(str(NET))
    sp = [f'  <edge id="{eid}"><split pos="{net.getEdge(eid).getLength() - m:.1f}" idBefore="{eid}" idAfter="{new}"/></edge>'
          for eid, (m, new) in AERIAL_SPLITS.items() if net.hasEdge(eid) and net.getEdge(eid).getLength() > m + 10]
    if sp:
        sf = OUT / "aerial_split.edg.xml"
        sf.write_text("<edges>\n" + "\n".join(sp) + "\n</edges>\n", encoding="utf-8")
        tmp = NET.with_suffix(".presplit.xml")
        NET.replace(tmp)
        with open(OUT / "netconvert_pass5split.log", "w", encoding="utf-8") as log:
            r = subprocess.run([netconvert_bin, "--sumo-net-file", str(tmp), "--edge-files", str(sf),
                                "--output-file", str(NET), "--output.street-names", "true",
                                "--no-turnarounds.except-deadend"], stdout=log, stderr=subprocess.STDOUT)
        if r.returncode != 0:
            tmp.replace(NET)
            print("  ! aerial splits failed; see netconvert_pass5split.log")
        else:
            tmp.unlink()
        net = sumolib.net.readNet(str(NET))
    edges, cons = [], []
    attrs: dict[str, str] = {}
    for eid, n in AERIAL_NUMLANES.items():
        if net.hasEdge(eid) and net.getEdge(eid).getLaneNumber() != n:
            attrs[eid] = f'numLanes="{n}"'
    for eid, m in AERIAL_LENGTHS.items():
        if net.hasEdge(eid):
            attrs[eid] = (attrs.get(eid, "") + f' length="{m:.1f}"').strip()
        else:
            print(f"  ! aerial length: {eid} not in the network")
    edges += [f'  <edge id="{eid}" {at}/>' for eid, at in attrs.items()]
    for eid, spec in AERIAL_LANES.items():
        if not net.hasEdge(eid):
            print(f"  ! aerial lane fix: {eid} not in the network")
            continue
        e = net.getEdge(eid)
        lanes = [set(x) for x in spec.split("|")]
        n = len(lanes)
        if n != e.getLaneNumber():
            edges.append(f'  <edge id="{eid}" numLanes="{n}"/>')
        targets = {}
        for o, cs in e.getOutgoing().items():
            d = cs[0].getDirection()
            d = {"L": "l", "R": "r"}.get(d, d)
            if d in "lrs":   # the target's lane count after this pass, if it is widened too
                m_new = len(AERIAL_LANES[o.getID()].split("|")) if o.getID() in AERIAL_LANES else \
                    AERIAL_NUMLANES.get(o.getID(), o.getLaneNumber())
                targets[o.getID()] = (d, m_new)
        avail = {d for d, _ in targets.values()}
        for i, ls in enumerate(lanes):       # a lane whose moves don't exist here goes straight
            if not (ls & avail):
                lanes[i] = {"s"} if "s" in avail else set(avail)
        cons += [f'  <delete from="{eid}" to="{o}"/>' for o in targets]
        for o, (d, m) in targets.items():
            use = [i for i, ls in enumerate(lanes) if d in ls]
            k = len(use)
            for j, i in enumerate(use):
                if d == "s":
                    to = 0 if k == 1 else min(m - 1, round(j * (m - 1) / (k - 1)))
                elif d == "l":
                    to = max(0, m - k + j)
                else:
                    to = min(j, m - 1)
                cons.append(f'  <connection from="{eid}" to="{o}" fromLane="{i}" toLane="{to}"/>')
    for a_, b_, pairs in AERIAL_CONS:
        if not (net.hasEdge(a_) and net.hasEdge(b_)):
            print(f"  ! aerial wiring {a_} -> {b_}: edge not in the network")
            continue
        cons.append(f'  <delete from="{a_}" to="{b_}"/>')
        cons += [f'  <connection from="{a_}" to="{b_}" fromLane="{fl}" toLane="{tl}"/>' for fl, tl in pairs]
    ef, cf = OUT / "aerial.edg.xml", OUT / "aerial.con.xml"
    ef.write_text("<edges>\n" + "\n".join(edges) + "\n</edges>\n", encoding="utf-8")
    cf.write_text("<connections>\n" + "\n".join(cons) + "\n</connections>\n", encoding="utf-8")
    tmp = NET.with_suffix(".pass4.xml")
    NET.replace(tmp)
    with open(OUT / "netconvert_pass5.log", "w", encoding="utf-8") as log:
        r = subprocess.run([str(Path(sumo.SUMO_HOME) / "bin" / "netconvert"), "--sumo-net-file", str(tmp),
                            "--edge-files", str(ef), "--connection-files", str(cf), "--output-file", str(NET),
                            "--output.street-names", "true", "--no-turnarounds.except-deadend"],
                           stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        tmp.replace(NET)
        print("  ! aerial lane fixes could not be applied; see netconvert_pass5.log")
        return
    tmp.unlink()
    print(f"  aerial lane layouts on {len(AERIAL_LANES)} approaches ({len(edges)} lane-count changes)")


def lane_continuity(max_rounds: int = 5) -> None:
    """Pass 6 (review 8). Earlier passes widen pieces of road, but on a run of
    two or more widened pieces, or a widened stop-line piece, some lanes end
    up with no exit (a dead lane on a 201 m piece works as no lane at all) or
    with nothing feeding them (a 7 m stop-line piece can't be reached by a
    lane change). At non-signal junctions, wire each such lane straight on to
    the next piece. Repeats until nothing changes, since a run of pieces
    fixes one link per round."""
    total = 0
    for rnd in range(max_rounds):
        net = sumolib.net.readNet(str(NET))
        cons = []
        for e in net.getEdges():
            if e.getFunction() == "internal" or e.getToNode().getType().startswith("traffic_light"):
                continue
            outs = e.getOutgoing()
            straight = [t for t, cs in outs.items() if any(c.getDirection() == "s" for c in cs)]
            if len(straight) != 1:
                continue
            t = straight[0]
            have = {(c.getFromLane().getIndex(), c.getToLane().getIndex()) for c in outs[t]}
            new = set()
            ne, nt = e.getLaneNumber(), t.getLaneNumber()
            # lanes of e with no exit at all
            used = {c.getFromLane().getIndex() for cs in outs.values() for c in cs}
            for i in range(ne):
                if i not in used and e.getLanes()[i].allows("passenger"):
                    new.add((i, round(i * (nt - 1) / (ne - 1)) if ne > 1 else 0))
            # lanes of t that nothing feeds
            fed = {c.getToLane().getIndex() for inc in t.getIncoming() for c in inc.getOutgoing().get(t, [])}
            from_lanes = sorted({fl for fl, _ in have | new})
            for j in range(nt):
                if j not in fed and t.getLanes()[j].allows("passenger") and from_lanes:
                    new.add((min(from_lanes, key=lambda fl: abs(fl - j)), j))
            new -= have
            if not new:
                continue
            cons.append(f'  <delete from="{e.getID()}" to="{t.getID()}"/>')
            cons += [f'  <connection from="{e.getID()}" to="{t.getID()}" fromLane="{fl}" toLane="{tl}"/>'
                     for fl, tl in sorted(have | new)]
            total += len(new)
        if not cons:
            break
        cf = OUT / "continuity.con.xml"
        cf.write_text("<connections>\n" + "\n".join(cons) + "\n</connections>\n", encoding="utf-8")
        tmp = NET.with_suffix(".pass5.xml")
        NET.replace(tmp)
        with open(OUT / "netconvert_pass6.log", "w", encoding="utf-8") as log:
            r = subprocess.run([str(Path(sumo.SUMO_HOME) / "bin" / "netconvert"), "--sumo-net-file", str(tmp),
                                "--connection-files", str(cf), "--output-file", str(NET),
                                "--output.street-names", "true", "--no-turnarounds.except-deadend"],
                               stdout=log, stderr=subprocess.STDOUT)
        if r.returncode != 0:
            tmp.replace(NET)
            print(f"  ! lane continuity round {rnd + 1} failed; see netconvert_pass6.log")
            return
        tmp.unlink()
    print(f"  lane continuity: {total} lane links added")


def right_on_red() -> None:
    """Pass 3. Alberta allows a right turn on red after a full stop; SUMO's
    default signal doesn't, so every right-turner (off-ramps, side streets)
    would wait for a green it doesn't need in real life."""
    net = sumolib.net.readNet(str(NET))
    tls_nodes = [n for n in net.getNodes() if n.getType() == "traffic_light"]
    # Queues on main roads block driveways and side streets in real life.
    # SUMO's keep-clear rule makes a queued car stop short of every junction
    # it can't fully cross, so a queue through ten driveways in 150 m (Macleod
    # north of 42 Ave) is full of gaps and the signal ahead starves.
    MAJOR_T = ("highway.motorway", "highway.trunk", "highway.primary", "highway.secondary", "highway.tertiary")
    clear_off = [n for n in net.getNodes() if n.getType() not in ("traffic_light", "dead_end")
                 and any(e.getType().startswith(MAJOR_T) for e in n.getIncoming())]
    if True:   # keep39, adopted after r37 (collisions 66 -> 35, neutral)
        # 39 Ave SE: Burnsland Rd's right turn merges onto a 12 m piece inside the 39 Ave signal's
        # queue; with keep-clear off, cars overlap there once a cycle (r36: 32 of the collisions).
        clear_off = [n for n in clear_off if n.getID() != "370406686"]
    nod = OUT / "right_on_red.nod.xml"
    nod.write_text("<nodes>\n" + "".join(
        f'  <node id="{n.getID()}" x="{n.getCoord()[0]:.2f}" y="{n.getCoord()[1]:.2f}" type="traffic_light_right_on_red"/>\n'
        for n in tls_nodes) + "".join(
        f'  <node id="{n.getID()}" x="{n.getCoord()[0]:.2f}" y="{n.getCoord()[1]:.2f}" type="{n.getType()}" keepClear="false"/>\n'
        for n in clear_off) + "</nodes>\n", encoding="utf-8")
    print(f"  keep-clear off at {len(clear_off)} unsignalised junctions on main roads (queues may block driveways)")
    tmp = NET.with_suffix(".pass2.xml")
    NET.replace(tmp)
    r = subprocess.run([str(Path(sumo.SUMO_HOME) / "bin" / "netconvert"), "--sumo-net-file", str(tmp),
                        "--node-files", str(nod), "--output-file", str(NET), "--output.street-names", "true",
                        "--no-turnarounds.except-deadend", "--no-warnings"])
    if r.returncode != 0:
        tmp.replace(NET)
        print("  (right turn on red could not be applied; network left without it)")
        return
    tmp.unlink()
    print(f"  right turn on red at {len(tls_nodes)} signals (Alberta rule)")


def lane_patch(net) -> dict[str, int]:
    """Carry lanes through short stubs at junctions.

    OSM often maps the last few metres before a junction as a separate way
    with the old lane count, so a 5-lane approach (turn lanes added) becomes
    3 lanes in a 0-20 m piece at the stop line and the extra lanes lead
    nowhere: every car in them must merge at the line. Where an edge has
    lanes with no way on and the next straight piece is short and narrower,
    widen that piece to match.
    """
    MAJOR = ("motorway", "trunk", "primary", "secondary", "tertiary")
    widen: dict[str, int] = {}
    for e in net.getEdges():
        t = e.getType().replace("highway.", "")
        if not t.startswith(MAJOR) or "Added" in e.getID() or not e.getOutgoing():
            continue
        if not any(not l.getOutgoing() and l.allows("passenger") for l in e.getLanes()):
            continue
        for o, cs in e.getOutgoing().items():
            if (any(c.getDirection() == "s" for c in cs) and o.getLength() <= 30
                    and o.getLaneNumber() < e.getLaneNumber() and o.getType() == e.getType()):
                widen[o.getID()] = max(widen.get(o.getID(), 0), e.getLaneNumber())

    # Pinches: a short stretch (<= 100 m, one or more pieces) narrower than the
    # road on both sides, e.g. 42 Ave SE going 2 -> 1 -> 2 lanes for 27 m at a
    # signal. Widen the stretch to the narrower of its neighbours.
    def straight_next(x):
        nxt = [o for o, cs in x.getOutgoing().items() if any(c.getDirection() == "s" for c in cs)
               and o.getType() == x.getType()]
        return nxt[0] if len(nxt) == 1 else None

    for e in net.getEdges():
        t = e.getType().replace("highway.", "")
        if not t.startswith(MAJOR) or "_link" in t or "Added" in e.getID():
            continue
        ups = [u for u in e.getIncoming() if u.getType() == e.getType()
               and any(c.getDirection() == "s" for c in u.getConnections(e))]
        # Count the lanes that go straight on, not all lanes: past a junction
        # the road is correctly one narrower where a left-turn lane ended, and
        # before a slip-lane merge it is correctly one narrower too (review-3
        # F2, F6: 25 approaches had their left lane rewired as a through lane).
        def through(u):
            return sum(1 for l in u.getLanes() if any(c.getTo() is e for c in l.getOutgoing()) or not l.getOutgoing())
        if not ups or max(through(u) for u in ups) <= e.getLaneNumber():
            continue
        chain, x, total = [], e, 0.0
        while x is not None and x.getLaneNumber() == e.getLaneNumber() and total + x.getLength() <= 100:   # 100 m: Blackfoot NB at 46 Ave is 68 m
            chain.append(x); total += x.getLength(); x = straight_next(x)
        if chain and x is not None and x.getLaneNumber() > e.getLaneNumber():
            n = min(max(through(u) for u in ups), x.getLaneNumber())
            for c in chain:
                widen[c.getID()] = max(widen.get(c.getID(), 0), n)
    # Ways with no lanes tag: netconvert's default is one lane per direction
    # for secondary roads, so Blackfoot's north entrance (201 m) and pieces of
    # 42 Ave were one lane between three-lane neighbours (review-3 F7). Give
    # such a piece the smaller lane count of the same road on either side.
    untagged = untagged_ways()
    for e in net.getEdges():
        t = e.getType().replace("highway.", "")
        if not t.startswith(("trunk", "primary", "secondary")) or "_link" in t or "Added" in e.getID():
            continue
        if e.getID().lstrip("-").split("#")[0] not in untagged:
            continue
        def same(x):
            return x.getType() == e.getType() and (x.getName() or "") == (e.getName() or "")

        def tagged_lanes(step):
            # walk the same road (up to 400 m) to the first piece with a lanes tag
            x, dist = e, 0.0
            while dist < 400:
                nxt = [y for y in step(x) if same(y)]
                if len(nxt) != 1:
                    return None
                x = nxt[0]; dist += x.getLength()
                if "Added" not in x.getID() and x.getID().lstrip("-").split("#")[0] not in untagged:
                    return x.getLaneNumber()
            return None
        found = [k for k in (tagged_lanes(lambda x: x.getIncoming()), tagged_lanes(lambda x: x.getOutgoing())) if k]
        if not found:
            continue
        n = min(found)
        if n > e.getLaneNumber():
            widen[e.getID()] = max(widen.get(e.getID(), 0), n)
            print(f"    untagged {e.getID()} ({e.getName()}): {e.getLaneNumber()} -> {n} lanes")
    return widen


def osm_way_tags() -> dict[str, str]:
    """OSM way id -> the way's XML, for highways only."""
    ways = {}
    for f in osm_files():
        for m in re.finditer(r'<way id="(\d+)".*?</way>', f.read_text(encoding="utf-8"), flags=re.S):
            if 'k="highway"' in m.group(0):
                ways[m.group(1)] = m.group(0)
    return ways


def untagged_ways() -> set[str]:
    return {k for k, w in osm_way_tags().items() if 'k="lanes"' not in w}


# Double-left turning roadways at the two force-joined Blackfoot junctions:
# each carries two left-turn lanes onto the cross street and nothing else
# (aerial check, review-5: they were wired to the U-turn, to the opposite
# cross street, or to every direction). Edge -> the one edge it feeds.
DOUBLE_LEFTS = {
    "453229265#0": "453229250#0",   # Blackfoot SB -> 42 Ave EB
    "453229266#0": "453229247#0",   # Blackfoot NB -> 42 Ave WB
    "496322298#0": "460544412#0",   # 58 Ave EB -> Blackfoot NB
    "478994853#0": "460544400#0",   # 58 Ave WB -> Blackfoot SB
}


# Right turns at the force-joined junctions the aerial check found missing
# (kerb lane to kerb lane).
JOINED_RIGHTS = [
    ("460895719#0", "460895718#0"),   # 42 Ave EB -> Blackfoot SB (slip)
    ("460544406#0", "460544404#0"),   # Blackfoot SB -> 58 Ave WB (slip)
]


def double_lefts(net) -> list[str]:
    out = [f'  <connection from="{a}" to="{b}" fromLane="0" toLane="0"/>'
           for a, b in JOINED_RIGHTS if net.hasEdge(a) and net.hasEdge(b)]
    for e_id, to in DOUBLE_LEFTS.items():
        if not (net.hasEdge(e_id) and net.hasEdge(to)):
            print(f"  ! double-left roadway {e_id} or {to} not in the network")
            continue
        e, t = net.getEdge(e_id), net.getEdge(to)
        out += [f'  <delete from="{e_id}" to="{o.getID()}"/>' for o in e.getOutgoing()]
        m = t.getLaneNumber()
        out += [f'  <connection from="{e_id}" to="{to}" fromLane="{i}" toLane="{min(i, m - 1)}"/>'
                for i in range(e.getLaneNumber())]
    return out


def restored_turns(net) -> str:
    """Turns that OSM turn:lanes tags leave out. Mappers often tag the lane
    arrows without the right turn from the kerb lane, and netconvert then
    builds no right turn at all: 0 of 37 turns the aerial check found
    missing exist with the tags, 36 with them off (review-5). The tags are
    still right about turn-only lanes, so keep them and add back each
    movement the untagged build has and the tagged one lacks: everywhere at
    signals, and from main roads elsewhere. Turn bans (OSM restriction
    relations) apply in both builds, so none comes back. U-turns are skipped."""
    alt = OUT / "pass1_noturnlanes.net.xml"
    netconvert(["--osm-files", ",".join(str(f) for f in osm_files()), "--node-files", str(join_file())],
               ["--no-warnings"], out=alt, turn_lanes=False)
    F = sumolib.net.readNet(str(alt))
    MAIN = ("trunk", "primary", "secondary", "tertiary")
    out, n = [], 0
    for e in F.getEdges():
        if not net.hasEdge(e.getID()) or e.getID() in DOUBLE_LEFTS:
            continue
        et = net.getEdge(e.getID())
        if any(nid in et.getToNode().getID() for j in FORCED_JOINS for nid in j.split()):
            continue    # force-joined clusters: wired explicitly (DOUBLE_LEFTS)
        signal = "traffic_light" in et.getToNode().getType()
        if not signal and not e.getType().replace("highway.", "").startswith(MAIN):
            continue
        for o, cs in e.getOutgoing().items():
            if not net.hasEdge(o.getID()) or cs[0].getDirection() in "tT":
                continue
            ot = net.getEdge(o.getID())
            if et.getConnections(ot):
                continue
            n += 1
            for c in cs:
                fl, tl = c.getFromLane().getIndex(), c.getToLane().getIndex()
                if fl < et.getLaneNumber() and tl < ot.getLaneNumber():
                    out.append(f'  <connection from="{e.getID()}" to="{o.getID()}" fromLane="{fl}" toLane="{tl}"/>')
    alt.unlink()
    print(f"  restoring {n} turns that OSM lane tags left out; rewiring {len(DOUBLE_LEFTS)} double-left roadways")
    return "\n".join(out + double_lefts(net))


def lane_connections(net, widen: dict[str, int]) -> str:
    """Connections for widened stubs (netconvert keeps the old lane-to-lane
    links when a .net.xml is patched, so they are rewritten here): lane i to
    lane i coming in; going out, rightmost lane turns right, leftmost turns
    left, the lanes between go straight, spread over the lanes ahead."""
    out = []
    for d_id, n in widen.items():
        d = net.getEdge(d_id)
        left_only = False
        for u in d.getIncoming():
            # Only the road feeding the piece straight on is rewired; a cross
            # street turning onto it keeps netconvert's links (review-3 F3:
            # Southland at Macleod got a left turn from every lane and a split
            # phase; U-turns came back at 39 Ave).
            if not any(c.getDirection() == "s" for c in u.getConnections(d)):
                continue
            if widen.get(u.getID(), u.getLaneNumber()) != n:
                continue
            out.append(f'  <delete from="{u.getID()}" to="{d_id}"/>')
            for i, l in enumerate(u.getLanes()[:n]):
                outs = l.getOutgoing()
                if outs and not any(c.getTo() is d for c in outs):
                    continue        # a turn-only lane in pass 1 stays turn-only
                out.append(f'  <connection from="{u.getID()}" to="{d_id}" fromLane="{i}" toLane="{i}"/>')
            # The leftmost lane is left-only only on a short stub at the stop
            # line fed by a lane that did not go straight (an OSM turn lane cut
            # off by the stub). On a mid-block pinch it is shared (review-3 F4).
            ln = u.getLanes()[n - 1] if u.getLaneNumber() >= n else None
            if ln is not None and d.getLength() <= 30 and not any(
                    c.getTo() is d and c.getDirection() == "s" for c in ln.getOutgoing()):
                left_only = True
        by_dir: dict[str, list] = {}
        for o, cs in d.getOutgoing().items():
            by_dir.setdefault(cs[0].getDirection().lower(), []).append(o)
            out.append(f'  <delete from="{d_id}" to="{o.getID()}"/>')
        rights, lefts, straights = by_dir.get("r", []), by_dir.get("l", []), by_dir.get("s", [])
        # Rightmost lane turns right and also goes straight (shared right/through,
        # the usual layout); a right-only lane left Blackfoot NB at 46 Ave with
        # one through lane out of three.
        lo = 0
        hi = n - 1 if lefts and left_only and n - lo > 1 else n          # exclusive
        for o in rights:
            out.append(f'  <connection from="{d_id}" to="{o.getID()}" fromLane="0" toLane="0"/>')
        for o in lefts:
            out.append(f'  <connection from="{d_id}" to="{o.getID()}" fromLane="{n - 1}" toLane="{widen.get(o.getID(), o.getLaneNumber()) - 1}"/>')
        for o in straights:
            k, m = hi - lo, widen.get(o.getID(), o.getLaneNumber())
            for j in range(k):
                to = 0 if k == 1 else min(m - 1, round(j * (m - 1) / (k - 1)))
                out.append(f'  <connection from="{d_id}" to="{o.getID()}" fromLane="{lo + j}" toLane="{to}"/>')
    return "\n".join(out)


def left_bays(net, widen: dict[str, int]) -> tuple[dict[str, int], str]:
    """Left-turn bays OSM leaves out. On a main-road approach to a signal
    whose leftmost lane carries both through and left traffic, add one lane
    on the left for left-turners only, stretched upstream (without crossing
    another signal) to about 60 m of storage. Through lanes are unchanged.
    Without it one car waiting for a gap to turn left stops a whole through
    lane: Macleod SB lost 246 of 420 green seconds in its left lane this way."""
    BAY = 60.0
    lanes: dict[str, int] = {}
    out: list[str] = []
    for e in net.getEdges():
        t = e.getType().replace("highway.", "")
        if not t.startswith(("trunk", "primary", "secondary")) or "_link" in t:
            continue
        if "traffic" not in e.getToNode().getType() or e.getID() in widen:
            continue
        n = e.getLaneNumber()
        # lower(): netconvert marks a left at an angle "L" (Macleod SB at 75 Ave
        # had a shared through/left lane and no bay because of it)
        dirs = {c.getDirection().lower() for c in e.getLanes()[n - 1].getOutgoing()}
        if not ({"l", "s"} <= dirs):
            continue
        chain, total, x = [e], e.getLength(), e
        while total < BAY:
            ups = [u for u in x.getIncoming() if u.getType() == x.getType() and u.getLaneNumber() == n
                   and any(c.getDirection() == "s" for c in u.getConnections(x))]
            if len(ups) != 1:
                break
            u = ups[0]
            if u.getID() in widen or u.getID() in lanes or u in chain or "traffic" in u.getToNode().getType():
                break
            chain.insert(0, u); total += u.getLength(); x = u
        if any(c.getID() in lanes for c in chain) or any(i.getID() in widen for i in chain[0].getIncoming()):
            continue
        for c in chain:
            lanes[c.getID()] = n + 1
        # into the first piece: keep its links, and let the leftmost feeding lane also reach the bay
        for u in chain[0].getIncoming():
            cs = u.getConnections(chain[0])
            if not cs:
                continue
            out.append(f'  <delete from="{u.getID()}" to="{chain[0].getID()}"/>')
            for c in cs:
                out.append(f'  <connection from="{u.getID()}" to="{chain[0].getID()}" fromLane="{c.getFromLane().getIndex()}" toLane="{c.getToLane().getIndex()}"/>')
            top = max(cs, key=lambda c: c.getToLane().getIndex())
            out.append(f'  <connection from="{u.getID()}" to="{chain[0].getID()}" fromLane="{top.getFromLane().getIndex()}" toLane="{n}"/>')
        # along the bay and out of it
        for i, c_e in enumerate(chain):
            for o, cs in c_e.getOutgoing().items():
                out.append(f'  <delete from="{c_e.getID()}" to="{o.getID()}"/>')
                for c in cs:
                    d = c.getDirection()
                    if d == "t":
                        continue
                    fl = n if (c_e is e and d in ("l", "L")) else c.getFromLane().getIndex()
                    out.append(f'  <connection from="{c_e.getID()}" to="{o.getID()}" fromLane="{fl}" toLane="{c.getToLane().getIndex()}"/>')
                if i + 1 < len(chain) and o is chain[i + 1]:
                    out.append(f'  <connection from="{c_e.getID()}" to="{o.getID()}" fromLane="{n}" toLane="{n}"/>')
    return lanes, "\n".join(out)


def speed_patch(net) -> Path | None:
    """Posted limits from the City; Calgary's 40 km/h default on residential streets."""
    src = ROOT / "data" / "raw" / "speeds.geojson"
    if not src.exists():
        print("  (no data/raw/speeds.geojson; run fetch_data.py to apply City speed limits)")
        return None
    segs = []
    for f in json.loads(src.read_text(encoding="utf-8"))["features"]:
        kmh = float(f["properties"]["speed"])
        first = f["properties"]["street_name"].split()[0].lower()
        for line in f["geometry"]["coordinates"]:
            segs.append((first, kmh, [net.convertLonLat2XY(x, y) for x, y in line]))

    def dist_to_line(p, pts):
        best = 1e9
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0, min(1, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy or 1)))
            best = min(best, math.dist(p, (x1 + t * dx, y1 + t * dy)))
        return best

    # Speeds netconvert took from an OSM maxspeed tag differ from the type's
    # default; those are real limits and are kept (Blackfoot is tagged 80 but
    # was set to 50 for 3.8 km; review-3 F5).
    type_speed = {t: float(v) for t, v in re.findall(r'<type id="([^"]+)"[^>]*?speed="([\d.]+)"',
                                                    NET.read_text(encoding="utf-8")[:200_000])}
    tagged_speed = {k for k, w in osm_way_tags().items() if 'k="maxspeed"' in w}
    out, posted, default40, kept_tag = [], 0, 0, 0
    for e in net.getEdges():
        if e.getFunction() == "internal":
            continue
        shape = e.getShape()
        mid = shape[len(shape) // 2]
        name = (e.getName() or "").split()
        hits = [(dist_to_line(mid, pts), kmh) for first, kmh, pts in segs
                if name and first == name[0].lower()]
        hits = [h for h in hits if h[0] < 35]  # divided roads sit ~15-30 m off the City centreline
        if "motorway" in e.getType() and not e.getType().endswith("_link"):
            # A freeway only takes a freeway-like City limit; a 50 km/h match is a
            # frontage road or ramp of the same name (Glenmore Trail SW ran at
            # 50 km/h for 1.9 km; reviews 2b and 3).
            hits = [h for h in hits if h[1] >= 70]
        if hits and "tagged" in ARMS and e.getID().lstrip("-").split("#")[0] in tagged_speed \
                and min(hits)[1] < e.getSpeed() * 3.6 - 1:
            # Review 23: a City match never lowers a limit the OSM way is tagged with
            # (Blackfoot NB south of 71 Ave sat at 50 for 489 m beside 80 southbound).
            kept_tag += 1
            continue
        if hits:
            kmh = min(hits)[1]
            posted += 1
        elif e.getType() in ("highway.residential", "highway.unclassified", "highway.service"):
            kmh = 40.0 if e.getType() != "highway.service" else 30.0
            default40 += 1
        elif ("motorway" in e.getType() or e.getSpeed() * 3.6 < 75
              or abs(e.getSpeed() - type_speed.get(e.getType(), e.getSpeed())) > 0.1
              or e.getID().lstrip("-").split("#")[0] in tagged_speed):  # keep tagged limits; replace 80/100 type guesses
            continue
        else:
            # Unposted arterials: Calgary's urban default is 50 km/h; ramps 60.
            kmh = 60.0 if e.getType().endswith("_link") else 50.0
            default40 += 1
        out.append(f'    <edge id="{e.getID()}" speed="{kmh / 3.6:.2f}"/>')
    if "circles" in ARMS:
        # Review 23: the Crescent Blvd mini circles were crossed at 30-44 km/h; real ones ~20.
        ring = {eid for r in net.getRoundabouts() for eid in r.getEdges()}
        appr = set()
        for eid in ring:
            for inc in net.getEdge(eid).getFromNode().getIncoming():
                if inc.getID() not in ring and inc.getFunction() != "internal":
                    appr.add(inc.getID())
        done = {ln.split('"')[1] for ln in out}
        out = [ln for ln in out if ln.split('"')[1] not in ring | appr]
        out += [f'    <edge id="{eid}" speed="{20 / 3.6:.2f}"/>' for eid in sorted(ring | appr)]
        print(f"  circles: 20 km/h on {len(ring)} ring pieces and {len(appr)} approaches")
    if kept_tag:
        print(f"  kept the OSM-tagged limit on {kept_tag} edges where the City match was lower")
    patch = OUT / "speeds.edg.xml"
    patch.write_text("<edges>\n" + "\n".join(out) + "\n</edges>\n", encoding="utf-8")
    print(f"  speed limits: {posted} edges from City data, {default40} City defaults (40 residential, 30 service, 50 other)")
    return patch


def report(net) -> None:
    city = [c for c in city_signals(net) if c["type"] in FULL_SIGNAL_TYPES]
    sim = sumo_signals(net)
    in_box = [c for c in city if c["corridor"]]
    matched = [c for c in in_box if any(metres(c["ll"], ll) < MATCH_M for _, ll in sim)]
    missing = sorted(c["name"] for c in in_box if c not in matched)
    extra = [tid for tid, ll in sim if not any(metres(ll, c["ll"]) < MATCH_M for c in city)]
    rep = {"city_signals_in_corridor": len(in_box), "matched_in_corridor": len(matched),
           "missing_in_corridor": missing, "sumo_signals_total": len(sim),
           "sumo_signals_not_in_city_list": extra}
    # A City signal is not really placed if a node near it still makes one
    # main road give way to another (review-3 F1: Blackfoot at 42 and 58 Ave
    # "matched" by proximity while the crossing nodes were give-way).
    MAIN = ("trunk", "primary", "secondary")
    giveway = []
    for c in in_box:
        x, y = net.convertLonLat2XY(*c["ll"])
        for nd in net.getNodes():
            if "traffic_light" in nd.getType() or math.dist(nd.getCoord(), (x, y)) > SNAP_M:
                continue
            roads = {re.sub(r" (N|S|E|W|NE|NW|SE|SW)$", "", e.getName() or e.getID()) for e in nd.getIncoming()
                     if e.getType().replace("highway.", "").startswith(MAIN) and "_link" not in e.getType()}
            if len(roads) >= 2:
                giveway.append(f'{c["name"]}: node {nd.getID()} ({", ".join(sorted(roads))})')
    rep["main_roads_meeting_without_signal"] = giveway
    (OUT / "signal_check.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    for g in giveway:
        print(f"  ! unsignalised crossing at a City signal: {g}")
    print(f"Corridor signals: City {len(in_box)}, matched {len(matched)}; SUMO total {len(sim)}, extra {len(extra)}")
    for m in missing:
        print(f"  still missing: {m}")


if __name__ == "__main__":
    if not osm_files() or "--refresh" in sys.argv:
        download_osm()
    ensure_restrictions()
    print("Pass 1: OpenStreetMap -> SUMO...")
    netconvert(["--osm-files", ",".join(str(f) for f in osm_files()), "--node-files", str(join_file())],
               ["--log", str(OUT / "netconvert_pass1.log")])
    net = sumolib.net.readNet(str(NET))
    to_set, to_unset, unplaced = fixes(net)
    print(f"Pass 2: add {len(to_set)} signals the City has, remove {len(to_unset)} it doesn't")
    for u in unplaced:
        print(f"  no junction found for: {u}")
    extra = []
    con_files: list[str] = []
    # U-turns. OSM divided roads (Macleod, Blackfoot) are two one-way roads
    # joined at each big intersection, so netconvert builds the U-turn across
    # the median as an ordinary connection that --no-turnarounds doesn't touch.
    # In the simulation a U-turner waits inside the junction for a gap and
    # blocks a through lane (Blackfoot at Glenmore lost half its green to this).
    # Remove every U-turn except where it is the only way on (dead ends).
    uturns = [(e.getID(), o.getID()) for e in net.getEdges() for o, cs in e.getOutgoing().items()
              if any(c.getDirection() == "t" for c in cs) and len(e.getOutgoing()) > 1]
    if uturns:
        con = OUT / "no_uturns.con.xml"
        con.write_text("<connections>\n" + "".join(f'  <delete from="{a_}" to="{b_}"/>\n' for a_, b_ in uturns)
                       + "</connections>\n", encoding="utf-8")
        con_files.append(str(con))
        print(f"  removing {len(uturns)} U-turns (kept only at dead ends)")
    patch = speed_patch(net)
    widen = lane_patch(net)
    edge_files = [str(patch)] if patch else []
    if widen:
        lanes_file = OUT / "lanes.edg.xml"
        lanes_file.write_text("<edges>\n" + "".join(f'  <edge id="{k}" numLanes="{v}"/>\n' for k, v in widen.items())
                              + "</edges>\n", encoding="utf-8")
        edge_files.append(str(lanes_file))
        lc = OUT / "lanes.con.xml"
        lc.write_text("<connections>\n" + lane_connections(net, widen) + "\n</connections>\n", encoding="utf-8")
        con_files.append(str(lc))
        print(f"  widening {len(widen)} short stubs and pinches where OSM dropped lanes")
    rt = OUT / "restored_turns.con.xml"
    rt.write_text("<connections>\n" + restored_turns(net) + "\n</connections>\n", encoding="utf-8")
    bays, bay_con = left_bays(net, widen)
    if bays:
        bf = OUT / "left_bays.edg.xml"
        bf.write_text("<edges>\n" + "".join(f'  <edge id="{k}" numLanes="{v}"/>\n' for k, v in bays.items())
                      + "</edges>\n", encoding="utf-8")
        edge_files.append(str(bf))
        bc = OUT / "left_bays.con.xml"
        bc.write_text("<connections>\n" + bay_con + "\n</connections>\n", encoding="utf-8")
        con_files.append(str(bc))
        print(f"  adding left-turn bays on {len(bays)} pieces of main-road approaches to signals")
    con_files.append(str(rt))      # last, after the lane rewiring
    if edge_files:
        extra += ["--edge-files", ",".join(edge_files)]
    if con_files:
        extra += ["--connection-files", ",".join(con_files)]
    if to_set:
        extra += ["--tls.set", ",".join(to_set)]
    if to_unset:
        extra += ["--tls.unset", ",".join(to_unset)]
    if extra:
        tmp = NET.with_suffix(".pass1.xml")
        NET.replace(tmp)
        subprocess.run([str(Path(sumo.SUMO_HOME) / "bin" / "netconvert"), "--sumo-net-file", str(tmp),
                        "--output-file", str(NET), "--tls.default-type", "static", "--tls.cycle.time", "120",
                        "--output.street-names", "true", "--no-turnarounds.except-deadend",
                        "--no-warnings", *extra], check=True)
        tmp.unlink()
    right_on_red()
    late_bays()
    aerial_lanes()
    lane_continuity()
    report(sumolib.net.readNet(str(NET)))
