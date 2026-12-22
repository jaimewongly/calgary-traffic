"""Build the SUMO road network for the first corridor from OpenStreetMap.

1. Download OSM roads in the corridor box (Overpass API).
2. Convert to a SUMO network with netconvert. Signals come from OSM's
   traffic_signals tags, and netconvert writes a default fixed-time plan.
3. Check the network's signals against the City's signal list, so we know
   which OSM signals are missing or extra.

Run:  .venv/Scripts/python scripts/build_network.py
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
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
  node["highway"="traffic_signals"]({box});
);
(._;>;);
out body;
"""
    print("Downloading OpenStreetMap roads...")
    mirrors = ["https://overpass-api.de/api/interpreter",
               "https://overpass.kumi.systems/api/interpreter",
               "https://overpass.private.coffee/api/interpreter"]
    for url in mirrors:
        try:
            r = requests.post(url, data={"data": query}, timeout=180,
                              headers={"User-Agent": "calgary-traffic-sim (open source research)"})
            r.raise_for_status()
            if b"<osm" not in r.content[:2000]:
                raise requests.RequestException("reply was not OSM XML")
            break
        except requests.RequestException as err:
            print(f"  {url} failed ({err}); trying next mirror")
    else:
        # Fallback: the main OSM API serves small boxes (it returns every map
        # feature, but netconvert keeps only the roads).
        url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w - PAD},{s - PAD},{e + PAD},{n + PAD}"
        print("  Overpass unavailable; using the OSM map API")
        r = requests.get(url, timeout=300, headers={"User-Agent": "calgary-traffic-sim (open source research)"})
        r.raise_for_status()
    OSM.parent.mkdir(parents=True, exist_ok=True)
    OSM.write_bytes(r.content)
    print(f"  {OSM.relative_to(ROOT)}: {len(r.content) // 1024} KB")


def netconvert() -> None:
    exe = Path(sumo.SUMO_HOME) / "bin" / "netconvert"
    args = [
        str(exe),
        "--osm-files", str(OSM),
        "--output-file", str(NET),
        "--geometry.remove", "--roundabouts.guess", "--ramps.guess",
        "--junctions.join", "--tls.guess-signals", "--tls.discard-simple", "--tls.join",
        "--tls.default-type", "static",
        "--tls.cycle.time", "120",          # placeholder until timings are known
        "--edges.join", "--remove-edges.isolated", "--keep-edges.components", "1",
        "--osm.turn-lanes", "true",
        "--default.junctions.radius", "8",
        "--no-turnarounds.except-deadend",
        "--output.street-names", "true",
        "--verbose", "false", "--no-warnings",
    ]
    print("Running netconvert...")
    subprocess.run(args, check=True)


def compare_signals() -> None:
    net = sumolib.net.readNet(str(NET))
    sim_tls = []
    for tls in net.getTrafficLights():
        nodes = {c[0].getEdge().getToNode() for c in tls.getConnections()}
        if not nodes:
            continue
        xs, ys = zip(*[n.getCoord() for n in nodes])
        lon, lat = net.convertXY2LonLat(sum(xs) / len(xs), sum(ys) / len(ys))
        sim_tls.append((tls.getID(), lon, lat))

    city = json.loads((ROOT / "docs" / "data" / "signals.geojson").read_text(encoding="utf-8"))
    city_pts = [(f["properties"]["name"], *f["geometry"]["coordinates"]) for f in city["features"]
                if f["properties"]["corridor"] and "signal" in f["properties"]["type"].lower()
                and "flasher" not in f["properties"]["type"].lower()]

    def metres(a, b):
        dx = (a[0] - b[0]) * 111_320 * math.cos(math.radians(a[1]))
        dy = (a[1] - b[1]) * 110_540
        return math.hypot(dx, dy)

    matched, missing = [], []
    for name, lon, lat in city_pts:
        near = min(sim_tls, key=lambda t: metres((lon, lat), t[1:]), default=None)
        if near and metres((lon, lat), near[1:]) < 60:
            matched.append((name, near[0]))
        else:
            missing.append(name)
    report = {
        "city_signals_in_box": len(city_pts),
        "sumo_signals": len(sim_tls),
        "matched": len(matched),
        "missing_in_sumo": sorted(missing),
    }
    (OUT / "signal_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Signals: City {len(city_pts)}, SUMO {len(sim_tls)}, matched {len(matched)}")
    for m in missing:
        print(f"  missing in SUMO: {m}")


if __name__ == "__main__":
    if not OSM.exists() or "--refresh" in sys.argv:
        download_osm()
    netconvert()
    compare_signals()
