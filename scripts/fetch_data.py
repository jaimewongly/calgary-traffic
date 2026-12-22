"""Download the City of Calgary open data this project uses.

Writes raw copies to data/raw/ (git-ignored) and small, trimmed files the
web map reads to docs/data/ (committed, served by GitHub Pages).

Run:  .venv/Scripts/python scripts/fetch_data.py
"""
from __future__ import annotations

import csv
import io
import json
import statistics
from collections import defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
WEB = ROOT / "docs" / "data"
API = "https://data.calgary.ca/resource"

# Dataset ids on data.calgary.ca (see plan/data-sources.md)
SIGNALS = "qr97-4jvx"          # Traffic Signals (locations, no timings)
VOLUME_YEARS = {                # Traffic Volumes for <year> (ADWT by road section)
    2019: ("qeqv-tb2c", "secname"),
    2022: ("57me-rcwr", "section_name"),
    2023: ("bjag-w7zi", "section_name"),
    2024: ("cauu-7hnw", "section_name"),
}
STATIONS = "sqwx-tjsy"         # Permanent count station locations
SPEEDS = "2bwu-t32v"           # Speed Limits (posted, by street segment)
COUNTS_15MIN = "vuyp-sbjp"     # Traffic Counts at Permanent stations (15-min)

# First corridor: Macleod Trail, 42 Av S to Southland Dr (see plan/build-plan.md)
CORRIDOR_BBOX = (-114.0790, 50.9630, -114.0520, 51.0160)  # W, S, E, N
PROFILE_STATIONS = {
    "Macleod Tr S North of 53 Av": "2019",
    "Macleod Tr S North of Heritage Dr": "2019",
}


def soql(dataset: str, params: dict, fmt: str = "json"):
    r = requests.get(f"{API}/{dataset}.{fmt}", params=params, timeout=120)
    r.raise_for_status()
    return r.json() if fmt in ("json", "geojson") else r.text


def save(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


def in_corridor(lon: float, lat: float) -> bool:
    w, s, e, n = CORRIDOR_BBOX
    return w <= lon <= e and s <= lat <= n


def fetch_signals() -> None:
    print("Traffic signals...")
    rows = soql(SIGNALS, {"$limit": 50000})
    save(RAW / "signals.json", rows)
    feats = []
    for r in rows:
        if not r.get("longitude"):
            continue
        lon, lat = float(r["longitude"]), float(r["latitude"])
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            "properties": {
                "name": f"{r.get('firstroad', '').title()} & {r.get('secondroad', '').title()}",
                "type": r.get("int_type", ""),
                "installed": r.get("instdate", "")[:4],
                "corridor": in_corridor(lon, lat),
            },
        })
    save(WEB / "signals.geojson", {"type": "FeatureCollection", "features": feats})


def fetch_volumes() -> None:
    """Merge the yearly flow maps, keeping the newest count for each road section.

    The City counts each road every few years, and the 2022-2024 maps leave
    out some sections (for example Macleod Trail 9-18, 25 Av to Glenmore), so
    those fall back to the 2019 count. Each section keeps its count year.
    """
    newest: dict[str, dict] = {}
    for year, (dataset, name_field) in sorted(VOLUME_YEARS.items()):
        print(f"{year} traffic volumes (ADWT)...")
        gj = soql(dataset, {"$limit": 50000}, fmt="geojson")
        save(RAW / f"volumes_{year}.geojson", gj)
        for f in gj["features"]:
            p = f["properties"]
            name = (p.get(name_field) or "").strip()
            if not name or not f.get("geometry"):
                continue
            # 5 decimals is about 1 m: plenty for a city map
            f["geometry"]["coordinates"] = [
                [[round(x, 5), round(y, 5)] for x, y in line] for line in f["geometry"]["coordinates"]
            ]
            f["properties"] = {"name": name, "adwt": float(p.get("volume") or 0), "year": year}
            newest[name] = f  # later years overwrite earlier ones
    # Older years split roads differently, so a name match is not enough: drop
    # an older section when its middle lies within 40 m of a newer section.
    def mid(f):
        pts = [p for line in f["geometry"]["coordinates"] for p in line]
        return pts[len(pts) // 2]

    def near(p, f, metres=40.0):
        kx, ky = 111_320 * 0.629, 110_540  # cos(51°) for Calgary
        return any(((p[0] - x) * kx) ** 2 + ((p[1] - y) * ky) ** 2 < metres ** 2
                   for line in f["geometry"]["coordinates"] for x, y in line)

    latest_year = max(f["properties"]["year"] for f in newest.values())
    recent = [f for f in newest.values() if f["properties"]["year"] >= latest_year - 2]
    for name, f in list(newest.items()):
        if f["properties"]["year"] < latest_year - 2 and any(near(mid(f), g) for g in recent):
            del newest[name]
    years = defaultdict(int)
    for f in newest.values():
        years[f["properties"]["year"]] += 1
    print("  sections by count year: " + ", ".join(f"{y}: {n}" for y, n in sorted(years.items())))
    save(WEB / "volumes.geojson", {"type": "FeatureCollection", "features": list(newest.values())})


def fetch_stations() -> None:
    print("Permanent count stations...")
    rows = soql(STATIONS, {"$limit": 1000})
    save(RAW / "stations.json", rows)


def fetch_speeds() -> None:
    """Posted speed limits around the corridor (used by build_network.py)."""
    print("Speed limits near the corridor...")
    w, s, e, n = CORRIDOR_BBOX
    pad = 0.01
    gj = soql(SPEEDS, {"$where": f"within_box(multiline, {n + pad}, {w - pad}, {s - pad}, {e + pad})",
                       "$limit": 50000}, fmt="geojson")
    save(RAW / "speeds.geojson", gj)
    print(f"  {len(gj['features'])} segments")


def fetch_profiles() -> None:
    """Average-weekday 15-minute profile, per station and direction.

    The City's permanent stations on Macleod were last live in 2019-2020, so
    we take the shape of the day from 2019 and later scale it to 2024 ADWT.
    """
    print("15-minute counts for the corridor stations...")
    out = {}
    for address, year in PROFILE_STATIONS.items():
        text = soql(COUNTS_15MIN, {
            "$select": "direction,study_date,volume",
            "$where": f"address='{address}' AND study_date between '{year}-01-01' and '{year}-12-31T23:59:59'",
            "$limit": 200000,
        }, fmt="csv")
        (RAW / f"counts_{address.replace(' ', '_')}_{year}.csv").write_text(text, encoding="utf-8")
        bins: dict[tuple[str, int], list[float]] = defaultdict(list)
        days: dict[tuple[str, str], float] = defaultdict(float)
        import datetime as dt
        for row in csv.DictReader(io.StringIO(text)):
            t = dt.datetime.fromisoformat(row["study_date"].replace("T", " ")[:19])
            if t.weekday() >= 5:  # weekdays only, to match ADWT
                continue
            v = float(row["volume"] or 0)
            bins[(row["direction"], t.hour * 4 + t.minute // 15)].append(v)
            days[(row["direction"], t.date().isoformat())] += v
        station = {}
        for d in sorted({k[0] for k in bins}):
            prof = [round(statistics.median(bins.get((d, i), [0])), 1) for i in range(96)]
            daily = statistics.median(v for (dd, _), v in days.items() if dd == d)
            station[d] = {"per_15min": prof, "weekday_total": round(daily)}
        out[address] = {"year": year, "directions": station}
        print(f"  {address}: " + ", ".join(f"{d} {s['weekday_total']}/day" for d, s in station.items()))
    save(WEB / "profiles.json", out)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    fetch_signals()
    fetch_volumes()
    fetch_stations()
    fetch_speeds()
    fetch_profiles()
    print("Done.")
