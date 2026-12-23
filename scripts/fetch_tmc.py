"""Download the City's turning-movement counts (TMC) for the study area from CalTRACS.

CalTRACS (https://trafficcounts.calgary.ca/, the Calgary Traffic Count System)
publishes intersection counts under the City's Open Government Licence. They are
not on data.calgary.ca. The site's public map and API need no sign-in:
  - map layer 1 (intersections) and 2 (interchanges) of
    ext_TrafficCounts/TCDynamicMap/MapServer, read through the site's proxy
    (the proxy wants a Referer header, as a browser sends);
  - POST /api/TCStudy/SearchStudiesByIntersectionIds  {"ValidOnly": true, "ids": [id]}
  - POST /api/TCStudy/SearchStudyResultsByStudyKeys    {"studyKeys": [{"Id": .., "DataTableName": ..}]}
A study's rows are 15-minute counts per approach leg ("north" = cars arriving
from the north leg) and movement (left / straight / right).

For each count location inside the network box this keeps the newest weekday
study from MIN_YEAR on that covers 4-5 pm, and stores its 4-5 pm and 3-4 pm and
5-6 pm hourly totals (cars, trucks included).

Writes data/raw/tmc.json (git-ignored).
Run:  .venv/Scripts/python scripts/fetch_tmc.py
"""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import requests
from urllib.parse import urlencode
import sumolib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "tmc.json"
NET = ROOT / "sim" / "macleod" / "macleod.net.xml"
SITE = "https://trafficcounts.calgary.ca"
MAP = (SITE + "/proxy/proxy.ashx?https://GISSERVERNAME/arcgis/rest/services/"
       "ext_TrafficCounts/TCDynamicMap/MapServer")
HDR = {"Referer": SITE + "/", "User-Agent": "calgary-traffic-sim (open-data research)"}
MIN_YEAR = 2015
TMC_TABLES = {"TC_BLUEBOX_DATA": "blueboxData", "TC_MIOVISION_TMC": "miovisionTMCData"}
LEGS = ("north", "south", "east", "west")
MOVES = ("left", "straight", "right")


def locations(bbox) -> list[dict]:
    x0, y0, x1, y1 = bbox
    out = []
    for layer in (1, 2):
        q = urlencode({
            "geometry": f"{x0},{y0},{x1},{y1}", "geometryType": "esriGeometryEnvelope", "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects", "outFields": "ID,PRI_STREET_NAME,SEC_STREET_NAME,LATEST_STUDY_DATE",
            "returnGeometry": "true", "outSR": 4326, "f": "json"})
        # the proxy forwards everything after its own "?", so the inner query goes in the URL as is
        r = requests.get(f"{MAP}/{layer}/query?{q}", headers=HDR, timeout=60)
        r.raise_for_status()
        for f in r.json()["features"]:
            a = f["attributes"]
            out.append({"id": a["ID"], "layer": "interchange" if layer == 2 else "intersection",
                        "name": f"{a['PRI_STREET_NAME']} & {a['SEC_STREET_NAME']}",
                        "lon": f["geometry"]["x"], "lat": f["geometry"]["y"]})
    return out


def post(path: str, body: dict) -> dict:
    for attempt in range(3):
        try:
            r = requests.post(SITE + path, json=body, headers=HDR, timeout=120)
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"CalTRACS request failed: {path}")


def hourly(rows: list[dict], hour: int) -> dict | None:
    sel = [r for r in rows if dt.datetime.fromisoformat(r["study_Date"]).hour == hour]
    if len(sel) < 4:
        return None
    return {f"{leg}_{mv}": sum(r.get(f"{leg}_{mv}") or 0 for r in sel) for leg in LEGS for mv in MOVES}


def main() -> None:
    net = sumolib.net.readNet(str(NET))
    xmin, ymin, xmax, ymax = net.getBoundary()
    lo0, la0 = net.convertXY2LonLat(xmin, ymin)
    lo1, la1 = net.convertXY2LonLat(xmax, ymax)
    locs = locations((lo0, la0, lo1, la1))
    print(f"{len(locs)} CalTRACS count locations in the network box")
    keep = []
    for i, loc in enumerate(locs):
        studies = post("/api/TCStudy/SearchStudiesByIntersectionIds", {"ValidOnly": True, "ids": [loc["id"]]})
        cands = [s for s in studies["result"]["rows"] if s["dataTableName"] in TMC_TABLES
                 and s["studyDate"] and int(s["studyDate"][:4]) >= MIN_YEAR
                 and dt.date.fromisoformat(s["studyDate"][:10]).weekday() < 5]
        cands.sort(key=lambda s: s["studyDate"], reverse=True)
        for s in cands:
            res = post("/api/TCStudy/SearchStudyResultsByStudyKeys",
                       {"studyKeys": [{"Id": s["id"], "DataTableName": s["dataTableName"]}]})
            rows = (res["result"]["rows"] or [{}])[0].get(TMC_TABLES[s["dataTableName"]]) or []
            h16 = hourly(rows, 16)
            time.sleep(0.3)
            if h16:
                keep.append({**loc, "study_id": s["id"], "study_type": s["studyType"], "date": s["studyDate"][:10],
                             "comment": s.get("comment"), "h15": hourly(rows, 15), "h16": h16, "h17": hourly(rows, 17)})
                break
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(locs)} locations, {len(keep)} with a 4-5 pm count")
        time.sleep(0.3)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(keep, indent=1), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(keep)} locations with a weekday 4-5 pm turning count since {MIN_YEAR}")


if __name__ == "__main__":
    main()
