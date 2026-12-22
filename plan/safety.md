# Safety: collision hotspots and safety what-ifs

## What's public (checked 2026-12-22)

| Source | What it has | Good for | Catch |
|---|---|---|---|
| [City of Calgary · Traffic Incidents](https://data.calgary.ca/d/35ra-9556) (`35ra-9556`) | 66,905 incidents, Dec 2016 to today, with **location (lat/lon), date/time and a short description**. About 28,000 are described as two-vehicle or multi-vehicle incidents, and about 2,750 mention pedestrians. Updated live. | A hotspot map. It shows where incidents cluster, by time of day and season. | It's the City's **unofficial traffic-report feed**, not police collision reports. It logs only what the traffic cameras and operators see and report, so it's biased toward major roads with cameras. It has no severity, and stalled cars are mixed in. Text descriptions need filtering. |
| [Traffic Incidents Archive 2016](https://data.calgary.ca/d/mmhp-hpsq), [2017](https://data.calgary.ca/d/himp-urp7) | Older copies of the same feed | Longer history | Same caveats |
| [Intersection Safety Cameras](https://data.calgary.ca/d/dv2f-necx) (`dv2f-necx`) | Red-light and speed camera locations | The City picks these sites partly on collision history, so they're a hint | Locations only |
| [Alberta Open Data · collision statistics](https://open.alberta.ca/opendata/traffic-collision-casualties-alberta) and the [annual collision reports](https://open.alberta.ca/dataset/25020446-adfb-4b57-9aaa-751d13dab72d/resource/30344114-e6b3-459d-a74d-850b6b0d7c07/download/trans-alberta-traffic-collision-statistics-2019.pdf) | Province-wide totals: collisions, injuries and deaths by year, road user, driver error and time of day | Context and benchmarks | **Not geolocated.** No per-intersection data. |
| Alberta Collision Information System (the police report database behind the provincial stats) | Every reported collision since 1978, with location and severity | The "real" collision data | Not published. It needs a data request to Alberta Transportation's Traffic Safety branch, or a FOIP request to the City for its own collision records. |

So, honestly: **we can build a useful incident-hotspot layer from open data today**, as long as it's labelled "reported traffic incidents", not "all collisions". For proper crash rates with severity, request the police-report data later, once the tool has something to show.

## How it fits the app

1. **Hotspot layer (open data, can build now).** A toggle on the map, "Incidents" next to "Delay". Hexes and intersections get coloured by incidents per year, and better, by **incidents per million vehicles through**. A busy road has more crashes simply because it carries more cars, so dividing by our counted volumes is what makes a hotspot a real hotspot. Filters: time of day, season (snow), and pedestrian-involved only.
2. **Intersection card.** Next to the delay grade: incidents in the last 5 years, the most common type, and peak hours.
3. **Safety what-ifs.** These are the changes that usually make intersections safer:
   - **Protected left turn**: a green arrow and no turning across oncoming traffic.
   - **Longer all-red**: everyone has red for a moment before the cross street gets green.
   - **Leading pedestrian interval (LPI)**: the walk sign comes on 3–7 s before the cars' green, so pedestrians are already in the crosswalk and visible.
   - **No right turn on red** at busy crosswalks.
   - **Lower speed or a shorter cycle**, so fewer people chase an amber.

   Each costs some delay. The app shows both sides: the safety gain and the delay cost.

## What the simulator can and can't say

**It can't predict crashes.** SUMO's drivers are programmed not to collide, and real crashes come from human error that a model doesn't have.

What engineers do instead is measure **surrogate safety measures**, the near-misses:
- **Time-to-collision (TTC)**: if both cars kept going, how many seconds until they hit. Under about 1.5 s counts as a conflict.
- **Post-encroachment time (PET)**: how long after one car leaves a spot the next one arrives there. Small means close.
- **Hard braking (DRAC)**: how hard a driver must brake to avoid a crash.

SUMO has an **SSM device** that records exactly these for every pair of vehicles, sorted into rear-end, crossing and merging conflicts. That's the same idea as the FHWA's SSAM tool used in practice. Conflict counts track real crash risk reasonably well when compared at the same site, before and after a change, which is exactly our use. So the safety what-ifs report **"conflicts per hour, before vs after"**, never "crashes prevented".

Pedestrians: SUMO can simulate them in crosswalks, so an LPI's effect on car–pedestrian conflicts for turning cars can be measured too.

## Plan

- **S1 (done):** The map has a **Crashes** mode, covering the whole city.
  - **Data:** the last 5 years of the City feed, filtered to explicit crashes (single, two and multi-vehicle, pedestrian, cyclist): about 2,200 a year. "Unspecified traffic incidents" are an optional add-on.
  - **Map:** hexes show crashes a year per cell. Zoomed in, signals are sized and coloured by crashes a year, with an approximate rate per million cars entering. A crash snaps to a signal if it is within 40 m, except Deerfoot and Stoney mainline crashes, which stay on the freeway.
  - **Filters and list:** time of day (±1 h), pedestrians and cyclists only, and a top-signals list.
  - About a third of explicit crashes are at signals.
- **S2:** Turn on SUMO's SSM device in the Macleod runs and show conflicts per intersection alongside delay.
- **S3:** Add protected-left, all-red, LPI and no-right-on-red to the What-if panel, with conflicts in the Today vs Your change table.
- **S4 (later):** Request the police collision data (Alberta Transportation or City FOIP) for real crash rates and severity.
