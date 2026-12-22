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
   - **First runs (1 seed): the network gridlocked.** Only 4% of counts were within GEH 5, and every miss was *too few* cars.
   - **Gridlock diagnosis (Dec 22).** Tools: `diagnose_jams.py` (why the front car of each queue is stopped), `find_bottlenecks.py` (jammed roads whose next road is free), and short bisection runs. Bugs found and fixed:
     1. **Every lane treated like a free-flowing lane (1,800 cars/h).** Capacity ceilings now depend on road type, from 2,000/h on the freeway down to 350/h on residential streets.
     2. **Cul-de-sacs counted as entrances to the area.** 38% of trips started inside neighbourhoods. Now only dead-ends on major roads, or small streets within 250 m of the boundary, count; the share is down to about 21%.
     3. **Ceilings became targets.** routeSampler treats every number it gets as a count to *fill*, so it filled side streets up to the ceiling. Replaced by route thinning: candidate routes through an overloaded road or turn are dropped at random until the load fits. This can only push traffic away.
     4. **Simulation settings.**
        - Webster cycles of about 60 s lose too much time to phase changes; the minimum is now 120 s.
        - Driver randomness sigma 0.5 → 0.2.
        - A car stuck in a junction box stops blocking crossing traffic after 20 s.
        - Half the drivers reroute around jams every 2 min.
        - Bisection on 3:00–3:30 pm: cars waiting to enter fell from 1,768 to 835, and cars removed as stuck from 167 to 22.
   - **Score after the fixes (1 seed, 3–7 pm):**
     - GEH < 5 on **29%** of counts at 4–5 pm and **26%** at 5–6 pm, up from 1%. About half are within GEH 10.
     - Still mostly too few cars: about 4,970 cars removed as stuck (4.7% of trips), and 9% still waiting to enter at the end.
     - Health sheet: 1/6 pass.
   - **Health checks.** `health_check.py` prints pass/fail for the rules GEH can't see:
     - Where trips start.
     - Planned load vs capacity.
     - Cars unable to enter.
     - Gridlock clean-up.
     - GEH.
   - **How we'll know it's right (validation ladder):**
     1. Health checks pass.
     2. Known-answer tests, e.g. one isolated signal vs Webster's delay formula.
     3. Hold-out checks against data the model wasn't fitted to: City travel times on Macleod, 15-minute station profiles, and held-back count sites.
     4. Stable across seeds.
     5. Jaime's local eye on an animation.
   - **Still open:**
     - The Glenmore → Blackfoot ramp merge.
     - Insertion backlog at a few entrances.
     - Green-wave offsets.
     - Lane and turn connections from OSM.
7. **Hotspot map, for real.** Delay per car on each road and an A–F grade at each signal, using the Highway Capacity Manual delay bands: A ≤ 10 s, B ≤ 20, C ≤ 35, D ≤ 55, E ≤ 80, F > 80. These go in the hexes, roads and intersection cards.
8. **"What if" panel.** Change cycle length, splits, offsets (green wave), actuated control and left-turn arrows. Results run on the PC and come back as Today vs Your change: total delay, travel time end to end, stops, queue spillback and grade. Same cars and same seeds on both sides.
9. **Fairness and robustness.** Report side-street and pedestrian waits (max and 95th percentile). Re-run every change off-peak, in snow (lower speeds and saturation flow), and with one lane blocked. A change only "wins" if it holds up in all of these.
10. **"Optimize for me".** Search over cycle, splits and offsets for the corridor, minimising total delay subject to the fairness limits, averaged over seeds. Start with coordinate search, then try CMA-ES. Later: an adaptive controller that retunes as traffic builds, which is a feedback loop in control-systems terms.
11. **Grow.** 16 Ave N next, then more corridors. Cells change from "coming soon" to live as each one calibrates.

Safety (collision hotspots and safety what-ifs) has its own plan: [safety.md](safety.md).

## Later: designing plans and grading them (Jaime's idea, Dec 22)

Go beyond tweaking one signal: design whole **plans** (sets of changes across the corridor), iterate on them, and grade each plan as a whole. The grading system is still open. Some starting thoughts:

- **What a plan can change:** signal timings and coordination, turn arrows and bans, lane use, a new or removed signal, road diets, bus priority, pedestrian crossings.
- **What to grade it on:** an overall score made of named parts, so nobody has to trust a single number:
  - **Mobility:** delay per car, travel-time reliability (95th percentile, not just the mean), stops.
  - **Safety:** surrogate conflicts from SUMO's SSM device and crash-history exposure (see `safety.md`), plus pedestrian crossing waits.
  - **Fairness:** side streets, pedestrians and transit don't pay for the main road's gain. Use worst-case, not average, waits.
  - **Robustness:** still good in snow, off-peak, and with a lane blocked; good on average over many seeds.
  - **Cost and practicality:** retiming is cheap, concrete is not.
- **Open questions:**
  - How to weight the parts. One option is to show the trade-off as a Pareto front instead of one blended grade.
  - Whether to grade on letter bands (like the A–F level of service) or percent improvement over today.
  - How to stop a plan from gaming the score.
- **Iteration loop:** propose a plan → simulate many seeds → grade → the optimizer or a person edits it → repeat. Keep a history of every plan and its grade so they can be compared side by side.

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
