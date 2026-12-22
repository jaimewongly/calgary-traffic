# Build plan

## First corridor: Macleod Trail, 42 Av S to Southland Dr

About 5.5 km and 52 signals in the box (the City's list). It passes Chinook Centre and Heritage Dr. Why this corridor and not 16 Ave N:

| | Macleod Trail | 16 Ave N |
|---|---|---|
| 15-minute counts | Two stations inside the stretch (53 Av, Heritage Dr), 2015–2020 | One station at Deerfoot, now offline |
| Live travel times | 5 City segments | 2 |
| Daily volume | 50–95k on the stretch | 30–50k |
| Problem type | Dense signals, a mall, LRT alongside, heavy left turns | Trans-Canada through traffic plus a long signal series |

16 Ave N comes next, reusing the same tools.

## Steps

Each step ends with something you can see.

1. **Data and map (done, first draft).** Fetch the City data. The map shows real counted volumes, the time slider, the signals and the "coming soon" cells.
2. **Road network (done).** OpenStreetMap to a SUMO network for the corridor, cropped to the study area. The main service roads are included, so the Chinook Centre entrances and the parkade tunnel exist. Smoke test: 1,500 random cars, no gridlock.
3. **Fix the network (done, first pass).** `scripts/build_network.py` now:
   - **Signals:** matches the City's list. It adds a signal wherever the City has one and OpenStreetMap doesn't (10 added), and removes OpenStreetMap signals the City doesn't have (1, a pedestrian flasher). Result: **51 of 51** corridor signals match, with no extras. Report: `sim/macleod/signal_check.json`.
   - **Speeds:** uses the City's posted limits where published, then Calgary's defaults: 40 km/h residential, 30 service roads, 50 unposted arterials, 60 ramps. Macleod is 60, and 70 south of Southland.
   - **Lanes:** `scripts/check_approaches.py` lists every approach at every corridor signal (lanes, turns, own or shared left lane) in `sim/macleod/approaches.csv`. It flags 6 to verify against aerial photos: 42 Ave SE shows 1 lane each way at five signals, probably missing lane tags in OpenStreetMap, and 58 Ave & 1A St eastbound has no left turn.
   - Still to do: fix those 6, then add LRT crossings and bus stops (later).
4. **Demand (built; not yet calibrated).** `scripts/build_demand.py`, PM peak 3–7 pm:
   - **Targets:** 37 counted sections → 70 road-directions. Daily counts become hourly targets. Macleod uses its measured northbound/southbound 2019 profile. Other roads assume a 50/50 split and the average weekday shape; that's flagged as an assumption.
   - **Candidates:** random trips whose ends are weighted toward the big roads at the network edge, with a smaller share starting inside (Chinook, homes). Routing prefers major roads.
   - **Sampling:** SUMO's `routeSampler` picks routes to match the counts. It favours routes that hit many counts at once, and it has no limit on uncounted roads or turns. So after each round, any uncounted road over 85% of capacity, or any turn over 600 cars/h per lane, gets a **capacity guard**: a ceiling, not data. 29 road and 40 turn guards in the current sample (`sim/macleod/capacity_guards.json`).
   - **Bugs fixed along the way:** a Glenmore frontage road matched as the freeway count, which caused a residential rat run of 3,000+ cars/h; and short random trips gave an unrealistic 51,000 cars/h.
   - **Result:** about 33,000–37,000 cars an hour enter the area (Glenmore dominates), and the sampled routes hit about 95% of counts within GEH 5 on paper.
5. **Signal timings (first estimate).** `scripts/estimate_timings.py` applies Webster's method to every signal: turning flows from the demand, 1,800 cars/h/lane saturation (1,400 permissive), 4 s lost per phase, a 60–150 s cycle, 7 s minimum green plus 7 s for pedestrians. Five signals are still over capacity. Offsets (green waves) are not done yet. Everything is labelled *estimated*.
6. **Calibration (in progress, not passing yet).** `scripts/calibrate.py` runs N seeds in parallel and computes GEH per counted road-direction for 4–5 and 5–6 pm:
   `GEH = sqrt(2 (M − C)² / (M + C))`, where M is modelled flow (seed average) and C is counted flow in cars per hour.
   - **Target:** GEH < 5 on at least 85% of counted roads. Then check simulated travel times against the City's live travel times. Tune the network, demand and turn shares, never the counts.
   - **First runs (1 seed): the network gridlocks.** Only 4% of counts are within GEH 5 at 3–4 pm, and every miss is *too few* cars. Southbound Macleod jams from Heritage Dr to Southport Rd within the first hour. At Macleod & Southland only about 350 cars/h get through southbound, with the road beyond empty, so it isn't a capacity or timing limit. More cooperative lane-changing and junction-blocker relief helped only a little (9% within GEH 10).
   - **Next:**
     - Step through the run with TraCI to find where the first jams start, and why. Suspects: lane-change deadlocks on Macleod's many short pieces where lanes go 3 → 4 → 5, cars blocking junction boxes, and insertion backlog at the edges.
     - Simplify the network: join short edges, check turn-lane connections.
     - Add green-wave offsets.
     - Then iterate demand.
7. **Hotspot map, for real.** Delay per car on each road and an A–F grade at each signal, using the Highway Capacity Manual delay bands: A ≤ 10 s, B ≤ 20, C ≤ 35, D ≤ 55, E ≤ 80, F > 80. These go in the hexes, roads and intersection cards.
8. **"What if" panel.** Change cycle length, splits, offsets (green wave), actuated control and left-turn arrows. Results run on the PC and come back as Today vs Your change: total delay, travel time end to end, stops, queue spillback and grade. Same cars and same seeds on both sides.
9. **Fairness and robustness.** Report side-street and pedestrian waits (max and 95th percentile). Re-run every change off-peak, in snow (lower speeds and saturation flow), and with one lane blocked. A change only "wins" if it holds up in all of these.
10. **"Optimize for me".** Search over cycle, splits and offsets for the corridor, minimising total delay subject to the fairness limits, averaged over seeds. Start with coordinate search, then try CMA-ES. Later: an adaptive controller that retunes as traffic builds, which is a feedback loop in control-systems terms.
11. **Grow.** 16 Ave N next, then more corridors. Cells change from "coming soon" to live as each one calibrates.

Safety (collision hotspots and safety what-ifs) has its own plan: [safety.md](safety.md).

## Later corridors

| Corridor | Type | What matters there | Data we have |
|---|---|---|---|
| **16 Ave N** (Trans-Canada) | Signalized arterial | A long series of signals with through traffic. Classic green-wave territory. | 47 signals, 2 live travel-time segments |
| **Crowchild Trail** | Mixed: freeway sections plus signalized stretches in the NW (e.g. near Northland, Nose Hill) | Both kinds of problem: merges and weaves on the freeway parts, signal timing on the rest | 9 live travel-time segments, 2 operational permanent count stations (south of Memorial Dr, west of 69 St NW) |
| **Deerfoot Trail** | Freeway | No signals on the mainline. Delay comes from **merges, weaves and short interchange spacing**, so the levers are **ramp metering** (a signal on the on-ramp letting cars in one at a time, a classic feedback control problem, e.g. ALINEA) and lane or merge design. It's also the City's busiest road for incidents. | 25 live travel-time segments, a permanent station (offline), lots of incident data |
| **Stoney Trail** | Ring-road freeway (provincial) | Same as Deerfoot: interchanges and ramp metering. Lighter traffic, so it's useful as a "does the model generalise" test. Counts come from Alberta Transportation, not the City. | 22 live travel-time segments, provincial volumes in the flow map |

For the freeways, the What-if panel gains a **ramp metering** mode. SUMO supports ramp meters as traffic lights on the ramp, and calibration uses speeds and travel times as well as counts.

## How it fits together

- `scripts/` holds the Python that fetches data, builds networks and runs SUMO. It runs on the PC.
- `sim/<corridor>/` holds the SUMO files. The big files are rebuilt, not committed.
- `docs/` holds the web map, served by GitHub Pages. It reads small JSON results that the PC writes into `docs/data/`.
- Later, a small local server lets the "What if" panel ask the PC to run a scenario.
