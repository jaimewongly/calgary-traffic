"""Download the City of Calgary open data this project uses.

Writes raw copies to data/raw/ (git-ignored) and small, trimmed files the
web map reads to docs/data/ (committed, served by GitHub Pages).

Run:  .venv/Scripts/python scripts/fetch_data.py
"""
from __future__ import annotations

import csv
import io
import json
import re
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
INCIDENTS = "35ra-9556"        # Traffic Incidents (City traffic-report feed, 2016-now)
SPEEDS = "2bwu-t32v"           # Speed Limits (posted, by street segment)
COUNTS_15MIN = "vuyp-sbjp"     # Traffic Counts at Permanent stations (15-min)

# First corridor: Macleod Trail, 42 Av S to Southland Dr (see plan/build-plan.md)
CORRIDOR_BBOX = (-114.0790, 50.9630, -114.0520, 51.0160)  # W, S, E, N
# Alberta statutory/general holidays for the profile years (weekdays only matter).
HOLIDAYS = {"2019-01-01", "2019-02-18", "2019-04-19", "2019-05-20", "2019-07-01", "2019-08-05",
            "2019-09-02", "2019-10-14", "2019-11-11", "2019-12-25", "2019-12-26"}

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
    import datetime as dt
    # review 26: the viewer prints when the counts were fetched
    save(WEB / "volumes.geojson", {"type": "FeatureCollection", "fetched": dt.date.today().isoformat(),
                                   "features": list(newest.values())})


def fetch_stations() -> None:
    print("Permanent count stations...")
    rows = soql(STATIONS, {"$limit": 1000})
    save(RAW / "stations.json", rows)


CRASH_RE = re.compile(r"vehicle incident|vehicle collision|collision|pedestrian|cyclist|motorcycl|rollover|roll-over", re.I)
NOT_CRASH_RE = re.compile(r"stall|signal|flashing|debris|water main|closure|closed|construction|animal|power|stuck|disabled|fire", re.I)
# Freeway mainlines: a crash "on Deerfoot at 16 Av" is on the freeway, not at the ramp signal.
FREEWAY_RE = re.compile(r"^\s*(?:(?:north|south|east|west)bound\s+)?(deerfoot|stoney|crowchild|glenmore|sarcee|trans.?canada|bow bottom)", re.I)
FREEWAY_AT_SIGNAL_OK = re.compile(r"^\s*(?:(?:north|south|east|west)bound\s+)?(crowchild|glenmore|sarcee)", re.I)
VULNERABLE_RE = re.compile(r"pedestrian|cyclist|bicycl|scooter", re.I)
FULL_SIGNAL_TYPES = {"Traffic signal", "Traffic signal T intersection", "1/2 signal", "1/4 signal"}


def fetch_incidents(years: int = 5) -> None:
    """Crash-like incidents from the City's traffic-report feed, last `years` years.

    Output docs/data/incidents.json, compact for the web map:
      points: flat list, 6 ints per incident:
        lon*1e4 - LON0, lat*1e4 - LAT0, local hour, month, kind, signal index
      kind: 1 = crash, 2 = crash with a pedestrian/cyclist, 0 = unspecified
            "traffic incident" (often a crash, not always)
      signal: index into signals.geojson of the full signal within 40 m, or -1
    """
    import datetime as dt
    from zoneinfo import ZoneInfo

    print(f"Traffic incidents (last {years} years)...")
    tz = ZoneInfo("America/Edmonton")
    end = dt.datetime.now(dt.timezone.utc)
    start = end.replace(year=end.year - years)
    rows = soql(INCIDENTS, {
        "$select": "description,incident_info,start_dt_utc,longitude,latitude",
        "$where": f"start_dt_utc >= '{start:%Y-%m-%dT%H:%M:%S}'",
        "$limit": 500000,
    })
    save(RAW / "incidents.json", rows)

    signals = json.loads((WEB / "signals.geojson").read_text(encoding="utf-8"))["features"]
    sig_pts = [(i, *f["geometry"]["coordinates"]) for i, f in enumerate(signals)
               if f["properties"]["type"] in FULL_SIGNAL_TYPES]
    # Grid index for the nearest-signal lookup
    grid: dict[tuple[int, int], list] = defaultdict(list)
    for i, lon, lat in sig_pts:
        grid[(int(lon * 500), int(lat * 500))].append((i, lon, lat))

    def nearest_signal(lon: float, lat: float) -> int:
        best, best_d = -1, 40.0
        gx, gy = int(lon * 500), int(lat * 500)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i, x, y in grid.get((gx + dx, gy + dy), []):
                    d = ((x - lon) * 111_320 * 0.629) ** 2 + ((y - lat) * 110_540) ** 2
                    if d < best_d ** 2:
                        best, best_d = i, d ** 0.5
        return best

    LON0, LAT0 = -1145000, 507000
    pts, counts = [], defaultdict(int)
    for r in rows:
        desc = r.get("description") or ""
        if not r.get("longitude") or NOT_CRASH_RE.search(desc) and not CRASH_RE.search(desc):
            counts["skipped"] += 1
            continue
        if CRASH_RE.search(desc):
            kind = 2 if VULNERABLE_RE.search(desc) else 1
        elif re.match(r"\s*traffic incident", desc, re.I):
            kind = 0
        else:
            counts["skipped"] += 1
            continue
        lon, lat = float(r["longitude"]), float(r["latitude"])
        t = dt.datetime.fromisoformat(r["start_dt_utc"][:19]).replace(tzinfo=dt.timezone.utc).astimezone(tz)
        info = r.get("incident_info") or ""
        # Deerfoot and Stoney are freeways end to end; Crowchild, Glenmore and
        # Sarcee have signalized stretches, so those still snap.
        on_freeway = FREEWAY_RE.match(info) and not FREEWAY_AT_SIGNAL_OK.match(info)
        sig = -1 if on_freeway else nearest_signal(lon, lat)
        counts["freeway_mainline"] += bool(on_freeway)
        pts += [round(lon * 1e4) - LON0, round(lat * 1e4) - LAT0, t.hour, t.month, kind, sig]
        counts[["unspecified", "crash", "crash_ped_cyclist"][kind]] += 1
    out = {"from": start.date().isoformat(), "to": end.date().isoformat(), "lon0": LON0, "lat0": LAT0,
           "fields": ["lon", "lat", "hour", "month", "kind", "signal"], "points": pts}
    save(WEB / "incidents.json", out)
    print("  " + ", ".join(f"{k}: {v}" for k, v in counts.items()))


def fetch_speeds() -> None:
    """Posted speed limits around the corridor (used by build_network.py)."""
    print("Speed limits near the corridor...")
    w, s, e, n = CORRIDOR_BBOX
    pad = 0.01
    gj = soql(SPEEDS, {"$where": f"within_box(multiline, {n + pad}, {w - pad}, {s - pad}, {e + pad})",
                       "$limit": 50000}, fmt="geojson")
    save(RAW / "speeds.geojson", gj)
    print(f"  {len(gj['features'])} segments")


def profile_from_csv(text: str) -> dict:
    """Median weekday 15-minute profile and daily total per direction, from a
    station's 15-minute counts. Dead days (a station down all day, or most of
    it) are dropped first: Macleod N of Heritage was down 161 days of 2019 and
    the zeros pulled the profile and targets 5-6% off (count audit, review-7)."""
    import datetime as dt
    rows = []
    days: dict[tuple[str, str], float] = defaultdict(float)
    for row in csv.DictReader(io.StringIO(text)):
        t = dt.datetime.fromisoformat(row["study_date"].replace("T", " ")[:19])
        if t.weekday() >= 5:  # weekdays only, to match ADWT
            continue
        v = float(row["volume"] or 0)
        rows.append((row["direction"], t, v))
        days[(row["direction"], t.date().isoformat())] += v
    # A day is dead if any 15-minute bin from 7 am to 9 pm is zero (the rule
    # validate.py uses), or it is a statutory holiday.
    zero = {(d, t.date().isoformat()) for d, t, v in rows if v == 0 and 7 <= t.hour < 21}
    hol = HOLIDAYS
    good = {k for k in days if k not in zero and k[1] not in hol}
    bins: dict[tuple[str, int], list[float]] = defaultdict(list)
    for d, t, v in rows:
        if (d, t.date().isoformat()) in good:
            bins[(d, t.hour * 4 + t.minute // 15)].append(v)
    station = {}
    for d in sorted({k[0] for k in bins}):
        prof = [round(statistics.median(bins.get((d, i), [0])), 1) for i in range(96)]
        daily = statistics.median(v for k, v in days.items() if k[0] == d and k in good)
        n_good = sum(1 for k in good if k[0] == d)
        n_all = sum(1 for k in days if k[0] == d)
        station[d] = {"per_15min": prof, "weekday_total": round(daily), "days_used": n_good, "days_dropped": n_all - n_good}
    return station


def fetch_profiles(offline: bool = False) -> None:
    """Average-weekday 15-minute profile, per station and direction.

    The City's permanent stations on Macleod were last live in 2019-2020, so
    we take the shape of the day from 2019 and later scale it to 2024 ADWT.
    """
    print("15-minute counts for the corridor stations...")
    out = {}
    for address, year in PROFILE_STATIONS.items():
        raw = RAW / f"counts_{address.replace(' ', '_')}_{year}.csv"
        if offline and raw.exists():
            text = raw.read_text(encoding="utf-8")
            station = profile_from_csv(text)
            out[address] = {"year": year, "directions": station}
            print(f"  {address}: " + ", ".join(f"{d} {s['weekday_total']}/day ({s['days_dropped']} dead days dropped)" for d, s in station.items()))
            continue
        text = soql(COUNTS_15MIN, {
            "$select": "direction,study_date,volume",
            "$where": f"address='{address}' AND study_date between '{year}-01-01' and '{year}-12-31T23:59:59'",
            "$limit": 200000,
        }, fmt="csv")
        (RAW / f"counts_{address.replace(' ', '_')}_{year}.csv").write_text(text, encoding="utf-8")
        station = profile_from_csv(text)
        out[address] = {"year": year, "directions": station}
        print(f"  {address}: " + ", ".join(f"{d} {s['weekday_total']}/day" for d, s in station.items()))
    save(WEB / "profiles.json", out)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    fetch_signals()
    fetch_volumes()
    fetch_stations()
    fetch_speeds()
    fetch_incidents()
    fetch_profiles()
    print("Done.")
