# Independent review 12 of the Macleod calibration: the not-inserted backlog, signals against the current demand, and the scoring pipeline

## What I had, and what I did

- **Run:** `sim/macleod/runs/exp/r11_odtp_s1..3` (3 seeds, 15:00–17:00, scored 16–17). Each folder has `ed.xml` (hourly), `ed15.xml` (15-minute), `stats.xml` and `run.json`. There is no tripinfo and no lane-level output.
- **Demand:** `sim/macleod/demand.rou.xml` (identical to `variants/demand_odtp_r11.rou.xml`), 115,471 vehicles from 15:00 to 19:00, 60,799 of them in the two simulated hours. Every vehicle has `departLane="free" departSpeed="max"`.
- **Network and plan:** main's `macleod.net.xml` and `timings_estimated.add.xml` (74 signals).
- **No SUMO runs.** Everything below is read from those files with Python and sumolib.
- **Method for the backlog:** planned departures per first edge, minus the `departed` count on that edge, summed over the two hours and averaged over the seeds. The total is 2,707, the same as `results.csv`, so the breakdown is complete. Because there is no lane output, it is by edge, not by lane.
- **Method for the signals:** per movement, planned cars in the 16–17 departures (from the routes), against lanes × 1,800 × green share. "Served" is the `left` count of the approach edge in the run. Movement-level served volumes are not in the output.
- **"Plan"** for a count site means cars in the 16–17 departures whose route uses the site's edge. That is how routeSampler counts them.

Earlier reviews read first: 1 to 11, 5b and 5c. Where a finding repeats one of them I say so and give only the current numbers.

## Summary

| # | Finding | Backlog held | Count sites affected (audited set) |
|---|---|---|---|
| 1 | The Elbow Drive / Sifton / Riverdale / Lansdowne junction group in the north-west corner. 86% of Elbow southbound is routed round a one-lane link 3 m, 23 m and 18–33 m long, and 480 cars/h of it is a through trip to Glenmore via Lansdowne Avenue and Crescent Boulevard | **1,555 (57%)** | ELBOW3 B, ELBOW4 A (GEH 31 and 49); ELBOW4 B, ELBOW5 B, ELBOW3 A lose 150–460/h each |
| 2 | Macleod & 39 Ave. Macleod's two directions never run together (SB 61 s, NB 41 s). It meters Macleod southbound at 2,505/h against 2,786 planned, and its one-lane 39 Ave SE approach jams 42 Ave back to Blackfoot | **515 (19%)** | MACLEOD12 S to 15 S (five sites at GEH 5.5–9.8), 42AVS2 B, 42AVS2A B, 42AVS2B B (GEH 29–31), BLACKF2A B |
| 3 | Macleod & Southland. Four left turns of 406–483/h each have 6–10 s arrows. Macleod southbound passes 1,224/h of 2,586 at 4 km/h, with free road beyond the junction | **592 (22%)** | MACLEOD16 S, MACLEOD17 S (GEH 26 and 14), SOUTHL5 A/B, SOUTHL7 A |
| 4 | Scoring. All 47 audited misses are too low, none too high. On paper the demand scores 77%; the run delivers 36%. No committed script scores the audited set. The other open scoring items from review 8 are unchanged in the code | – | 30 sites are "plan right, simulation loses it"; 17 are never asked for |
| 5 | Review 11's item 6 (the 58 Ave and 46 Ave stubs) is not the cause: those five edges hold 15 of the 2,707. The green waves fit to 0.5 s, but 20 signal pairs within 250 m of each other run different cycle lengths | 15 (0.6%) | – |

The 1% gate allows about 600 waiting cars (`health_check.py:73`, waiting over loaded). Fixing finding 1 alone leaves about 1,150. Findings 1 and 3 together leave about 560, at the limit. All three leave about 45. These are upper bounds: a freed entrance sends its cars on to the next queue.

## 1. Where the 2,707 queue

Seed 1: 60,831 loaded, 58,124 inserted, 2,675 waiting (`stats.xml`). The 3-seed mean is 2,707. Eleven edges hold more than 5 cars; 752 edges have departures.

| Edge | Road | Length, lanes | Planned, 2 h | Inserted (seeds) | Not in | Share |
|---|---|---|---|---|---|---|
| `465120934#0` | Elbow Drive SB, north edge | 81 m, 3 | 1,650 | 370 / 365 / 371 | 1,281 | 47% |
| `-16706412` | Adams Crescent SE | 250 m, 1 | 552 | 209 / 200 / 230 | 339 | 13% |
| `200876378#0` | Blackfoot SB, north edge | 147 m, 3 | 2,620 | 2,382 / 2,303 / 2,330 | 282 | 10% |
| `39596528#0` | Unnamed link inside the Elbow group | 2.4 m, 2 | 819 | 537 / 554 / 543 | 274 | 10% |
| `1340646383` | Southland Drive EB, west edge | 148 m, 2 | 1,273 | 1,136 / 937 / 1,227 | 173 | 6% |
| `204201284#0` | Macleod SB, north edge | 62 m, 4 | 4,941 | 4,837 / 4,855 / 4,754 | 126 | 5% |
| `32097096#0` | Burnsland Road SE | 190 m, 1 | 246 | 136 / 139 / 143 | 107 | 4% |
| `16680407#9` | Horton Road SW | 211 m, 1 | 529 | 467 / 480 / 480 | 53 | 2% |
| `-1557527882#2` | 94 Avenue SE | 66 m, 1 | 45 | 14 / 17 / 23 | 27 | 1% |
| `251569759`, `201498657#5` and six more | | | | | 45 | 2% |

The backlog grows from the first minute: 120 at 15:15, 810 at 16:00, 1,633 at 16:30, 2,707 at 17:00. It is not a late peak.

**None of it is an insertion-rule limit.** Every edge in the table is itself in a standing queue (0–9 km/h, 27–65% occupancy) for the periods when it fails to insert. `departLane`, `departSpeed="max"` and `insertionChecks` are not binding on any of them. Free entrances insert everything asked: `9608497` takes 2,400 of 2,400 in all three seeds.

### 1a. The Elbow group: 1,555 cars (57%)

Three signals within 190 m: `GS_29546224` (Elbow & Sifton, 120 s), `cluster_12289005701_12289005702_29546225_474658136` (120 s) and `cluster_12289004583_29488679_31425219_6606277328` (150 s). All have offset 0.

- **The entrance never works.** `465120934#0` inserts 115 of 197 cars in the first 15 minutes, on an empty network, then 29–43 per 15 minutes (about 150/h) against 790–870/h asked. Its edge and the next two (`-46786905#1`, `-1421629491`) sit at 1 km/h, 49–56% occupancy, in both hours. Its signal gives it 95 s of 120, so the green is not the limit.
- **Where the cars are sent.** Of the 1,650 southbound cars, 1,415 leave Elbow Drive at the second signal from lane 0 only, onto `464891509#1` (3 m, 1 lane), then `464891509#2` (23 m). Only 235 use the straight link `-464891516#2` (2 lanes, 39 m), which carries 20 cars/h in the run.
  - 1,008 then take `464891514#0` (18 m, 1 lane, 44 s of 150) onto Lansdowne Avenue SW. 961 of these are one through route: Lansdowne, Crescent Boulevard and on for 71–84 edges, ending on Glenmore Trail (`276917739`, 639 cars) or Blackfoot (188). That is 480 cars/h of through traffic planned across a residential street.
  - 454 take `39596528#0` (2.4 m) and `39596528#1` (33 m, 1 lane, 56 s of 150) back onto Elbow Drive southbound. This is a loop round the junction where a straight 2-lane link exists.
- **819 cars are born on `39596528#0`**, a 2.4 m `secondary_link` inside the group. They share the one lane of `39596528#1` with the 454 above. It passes 308/h at 3 km/h.
- **Why the sampler does this.** ELBOW4 A (`-1421629491`) has a target of 1,625 and ELBOW3 B (the entrance) 867, so 758 cars/h must join Elbow southbound between them. The only road that does is Sifton Boulevard eastbound, and its edge `471673168#1` (SIFTON1 B, target 653) has 0 planned and 0 simulated cars: no route reaches it. The sampler makes up the volume further south by starting trips on the 2.4 m link.
- **The re-route kept the old paths.** The header of `demand.rou.xml` shows `duarouter --repair`, which only mends broken routes. Routes that loop round the link stay as they were fitted on the earlier network.

**Fix, in order.**
1. Make Sifton Boulevard eastbound a real source: feed `471673168#1` from the map edge. Then ELBOW4 A can be met without trips born inside the junction.
2. Do not allow trip starts on edges under about 30 m or on `_link` types. Four such edges hold 2,441 planned starts in two hours: `478994853#0` (46 m, 835), `39596528#0` (2.4 m, 819), `251569759` (17 m, 594) and `460544417#0` (5.5 m, 193).
3. Drop through routes that run along residential streets from the candidate pool (here Elbow to Glenmore via Lansdowne and Crescent Boulevard), and re-route southbound Elbow traffic properly so it uses `-464891516#2`.
4. Give the three signals one cycle and offsets between them, or join them into one controller.

Expected: up to 1,555 cars freed. ELBOW3 B and ELBOW4 A are the direct gains; ELBOW4 B, ELBOW5 B and ELBOW3 A sit in the same queues.

### 1b. Macleod southbound into Southland: 592 cars (22%)

Adams Crescent (339), 94 Avenue SE (27), Southland Drive from the west (173) and Horton Road (53).

- All 552 Adams Crescent cars drive `94 Avenue SE` west and turn left onto Macleod southbound at `GS_cluster_172424085_667719315`. That left is yield-only for 45 s of 150, and Macleod southbound below it stands at 5–7 km/h. From 15:30 the crescent inserts 5–7 cars per 15 minutes.
- 276 cars/h starting on one residential crescent is a point source of the kind review 10 (finding 5) asked to cap. It is still there.
- Macleod southbound at Southland (`1425971197#0`, 5 lanes) passes **1,224/h of 2,586 planned, at 4 km/h**, while all four exits run at 39–59 km/h. The through lanes have 76 s (capacity 2,736 for 1,594 planned). The queue is made at the junction, not downstream. See 2b for the cause (the lefts).
- The Southland entrance varies most by seed (937 to 1,227 inserted). Its approach to Macleod (`459807827#0`) stands at 2 km/h.

### 1c. Macleod & 39 Ave: 515 cars (19%)

- **Direct, 233:** Macleod's north entrance (126) is 175 m from a stop line that gives southbound 61 s of 150. Burnsland Road (107) joins Macleod through `38A Avenue SE` 100 m before that stop line and cannot get into the queue.
- **Through 42 Avenue, 282:** the Blackfoot north entrance loses nothing until 16:30, then 79 and 202 cars in the last two quarter-hours. The chain, from the head of the queue back:
  1. 39 Avenue SE westbound reaches Macleod on one lane (`-254096346#1`). Its left onto Macleod southbound is yield-only for 18 s (126/h planned) and shares the lane with 421/h turning right. It serves 168/h of 555. The whole street back to 42 Avenue stands at 1 km/h.
  2. At 42 Ave & 39 Ave SE (`GS_31364860`) the westbound approach `-198384136#2` has two lanes. Lane 0 carries the right turn onto 39 Avenue (583/h planned) and the through movement (539/h). Lane 1 is left-only into the unnamed driveway `1253924493#0`, with 0 planned cars. So 1,122 cars/h share one lane behind a blocked right turn, and 296/h get through. Beyond the signal 42 Avenue is empty (46 km/h, 174/h).
  3. 42 Avenue westbound stands at 1–2 km/h for 500 m back to Blackfoot. The Blackfoot southbound right-turn slip `32097020` falls to 61/h, the southbound approach fills, and the entrance stops.

### 1d. Review 11's item 6: 15 cars

| Stub | Length | Planned, 2 h | Not in |
|---|---|---|---|
| `460544413#0` (58 Ave through) | 26 m | 146 | 0 |
| `478994853#0` (58 Ave left) | 46 m | 835 | 0 |
| `254240230` (58 Ave right) | 61 m | 252 | 0 |
| `460544417#0` (46 Ave) | 5.5 m | 193 | 0 |
| `251569759` (46 Ave right) | 17 m | 594 | 15 |

The feeder edges are still right for the turn split (a car's turn is fixed by where it is born), and three of these stubs crawl at 0.3–2.6 km/h. But they do not explain the gate failure.

### Fixes ranked by cars freed

| Fix | Frees up to |
|---|---|
| Elbow group: feed Sifton, no starts on short links, drop the Lansdowne through route, one cycle (1a) | 1,555 |
| Macleod & Southland: protected lefts sized to their volume, and planned lefts cut to the counts (2b) | 592 |
| Macleod & 39 Ave: Macleod's two directions in one phase (2a) | 233 |
| 42 Ave & 39 Ave SE: westbound lanes `r` and `s`, not `rs` and a driveway left; a second lane or a protected left for 39 Ave SE at Macleod (1c) | 282 |
| Feeder edges for the 58 Ave and 46 Ave stubs (review 11 item 6) | 15 |

## 2. Signals against the current demand

74 plans: 42 at 120 s, 31 at 150 s and one at 122 s.

**The main pattern.** At most of the 15 busiest signals the plan has room on paper (planned volume 30–70% of capacity), yet 14 approaches crawl at under 10 km/h while serving well under their capacity. The delay comes from a few places: Macleod & 39 Ave, Macleod & Glenmore, Macleod & 71 Ave, and left turns that overflow their lanes. The rest of the corridor is waiting behind those.

### 2a. Starved movements (planned volume at or above capacity)

| Signal | Movement | Green of cycle | Planned / capacity | Note |
|---|---|---|---|---|
| Macleod & 39 Ave (`cluster_10216135056_…`) | SB through, 3 lanes | 61 / 150 | 2,438 / 2,196 (1.11) | Served 2,505 on the approach, 9 km/h |
| | NB through, 3 lanes | 41 / 150 | 1,505 / 1,476 (1.02) | 5 km/h, 45% occupancy |
| | 39 Ave SW EB, 1 lane | 18 / 150 | 247 / 216 (1.14) | |
| Macleod & Glenmore (`joinedS_2103349249_…`) | SB through, 3 lanes | 53 / 150 | 1,894 / 1,908 (0.99) | |
| | Off-ramp left `458089290#0` | 30 / 150 | 732 / 720 (1.02) | |
| | Off-ramp left `464635541#0` | 37 / 150 | 894 / 888 (1.01) | |
| Macleod & 71 Ave | SB through, 3 lanes | 74 / 150 | 2,785 / 2,664 (1.05) | NB through on the same green: 1,249 / 2,664 |
| | Left from `235371190`, 1 lane | 32 / 150 | 396 / 384 (1.03) | |
| Macleod & 42 Ave | 42 Ave WB left to Macleod SB, 1 lane | 40 / 150, yield only | 403 / 373 at best | Approach serves 176/h at 3 km/h |
| Blackfoot & Heritage | SB through 33 s, SB left 39 s, `1339366306#0` 35 s | 22–26% | 0.89–0.91 each | Served 0.94 of capacity: full |
| Blackfoot & 42 Ave | SB through, 3 lanes | 44 / 150 | Served 780 at 9 km/h | Blocked by the 42 Ave queue (1c) |

- **Macleod & 39 Ave is the one to fix first.** The plan runs Macleod northbound (41 s) and southbound (61 s) in separate phases, with no phase where both go. It has no entry in `HAND_PHASES`. With a short southbound left arrow and both directions together, southbound through would have about 90 s (capacity about 3,200). Every Macleod southbound site from here to 75 Avenue is 280–480/h short (MACLEOD12 S, 13 S, 13A S, 14 S, 15 S, GEH 5.5–9.8). Review 2 found the same fault at Glenmore; this one is new. The lane layout should be checked against review 5's item 6 first.
- **Macleod & Glenmore** has three critical movements at 0.99–1.02 and nothing to take from. It needs fewer cars or more lanes, not a re-split.

### 2b. Heavy lefts on short arrows

27 left turns have 200 or more planned cars an hour and a protected green that cannot carry them, so the rest must go on yield. `estimate_timings.py` credits a yielding left with 1,400/h per lane (`SAT_PERMISSIVE`, line 40), which a left across three or four lanes of Macleod does not have. Reviews 1 (item 6), 6 (item 2) and 10 (item 6) raised this; the current worst cases:

| Signal | Left | Lanes | Arrow | Planned | Arrow capacity | Approach speed |
|---|---|---|---|---|---|---|
| Macleod & Southland | Macleod SB to Southland EB | 1 | 10 s | 483 | 120 | 4 km/h |
| | Macleod NB to Southland WB | 1 | 10 s | 406 | 120 | 6 km/h |
| | Southland WB to Macleod SB | 2 | 6 s | 471 | 144 | 4 km/h |
| | Southland EB to Macleod NB | 2 | 6 s | 451 | 144 | 2 km/h |
| Macleod & Glenmore | Macleod SB left | 1 | 14 s | 538 | 168 | 8 km/h |
| Macleod & 58 Ave | Macleod SB left | 1 | 6 s | 465 | 72 | 8 km/h |
| Macleod & 42 Ave | 42 Ave WB left | 1 | none | 403 | 0 | 3 km/h |
| 42 Ave & 39 Ave SE | 39 Ave left to 42 Ave EB | 1 | none | 392 | 0 | 3 km/h |
| Elbow & Sifton | Elbow NB left | 1 | 10 s | 385 | 150 | 7 km/h |
| Elbow & 50 Ave (`31365077`) | 50 Ave left to Elbow | 1 | none | 303 | 0 | 5 km/h |
| Macleod & 94 Ave | 94 Ave WB left | 1 | none | 296 | 0 | 0 km/h |

Two things are wrong at once. The planned lefts are too many: the log puts them at 2–4 times the turning counts, and the Southland southbound left is 19% of the approach. And the arrows are too short for whatever is planned. Dual lefts should be protected only, which is the usual practice (not checked on site). Size each arrow from its own volume at 1,800/h per lane.

### 2c. Over-served movements

Macleod through greens with planned volume under 65% of capacity in both directions:

| Signal | Macleod green | Planned / capacity SB | NB |
|---|---|---|---|
| 46 Ave | 128 s (85%) | 0.55 | 0.38 |
| 75 Ave | 118 s (79%) | 0.64 | 0.38 |
| 45 Ave | 107–125 s | 0.66 | 0.36 |
| 61 Ave | 102 s (68%) | 0.53 | 0.37 |
| 50 Ave | 101 s (67%) | 0.63 | 0.44 |
| 58 Ave | 80 s (53%) | 0.61 | 0.53 |

This is spare green because southbound is metered upstream at 39 Avenue. It is not a fault in itself, and the side streets here are near their minimum greens. At Macleod & 71 Ave a 14 s phase serves 51 cars/h while southbound through is at 1.05.

### 2d. The green waves

- **They fit as designed.** All 24 wave signals are 150 s. Each southbound through green starts within 0.5 s of a 40 km/h platoon on Macleod (17 signals) and a 60 km/h platoon on Blackfoot (7), measured on node positions as `estimate_timings.py:539` does. Review 8 found the same before the re-estimate.
- **The band is narrow.** It can be no wider than the shortest southbound green: 53 s on Macleod (Glenmore) and 33 s on Blackfoot (Heritage).
- **The speeds fit only where the road flows.** Simulated southbound speeds between signals are 34–46 km/h on ten Macleod segments, which matches 40. They are 4–18 km/h on five: into 39 Ave (9), 58 Ave (18), 90 Ave (16), 94 Ave (5) and Southland (4). South of Heritage the platoon arrives a cycle late. Blackfoot runs 43–64 km/h apart from the first segment (9).
- **20 signal pairs within 250 m of road run different cycles** (120 against 150), so the short link between them fills on a 10-minute beat. Several are at the backlog spots:

  | Distance | Pair |
  |---|---|
  | 39 m | The two southern Elbow group signals (1a), 150 and 120 |
  | 76 m | `GS_cluster_12249862113_12249862114` (120) and Macleod & 61 Ave (150) |
  | 132 m | `GS_31364863` (120) and Macleod & 42 Ave (150) |
  | 137 m, 176 m | Southland at Horton and at `GS_cluster_172424174_667719392` (120), each side of Macleod & Southland (150) |
  | 142 m | `172424074` on 94 Ave SE (120) and Macleod & 94 Ave (150): the Adams Crescent route |
  | 175 m, 212 m | `172423734` and `172421088` (120), each side of Macleod & Heritage (150) |

- **One plan is 122 s** (`joinedS_2111078521_31364987`, 183 m from Macleod & 58 Ave). The exact-cycle rounding at `estimate_timings.py:464` applies to wave signals only.

**Fix.** Any signal within about 250 m of a 150 s signal takes 150 s (or 75 s) and an offset from that neighbour.

## 3. The scoring pipeline

### 3a. Hour and warm-up

- `experiment.py:126–127` starts every run at 15:00 on an empty network and scores the last hour that begins before the end: 16–17 for `--hours 2`, against `hourly["16"]` (line 199). The first hour is warm-up with the real 15–16 demand (28,961 cars, against 31,838 for 16–17). That is sound.
- **The network is not steady, so the score depends on the run length.** The same runs score 44% (audited) and 30% (main's) for 15–16, against 36% and 26% for 16–17. The backlog grows the whole time (section 1). A third hour would score lower again.
- A part hour is scored against a full-hour count without a warning (`--hours 1.5` scores 30 minutes of 16–17).
- Late insertions still cross the hour (review 8): there is no `--max-depart-delay`.

### 3b. The two target sets

| | Main (`count_sites.json`) | Audited (`variants/count_sites_audited73.json`) |
|---|---|---|
| Sites | 73 | 73 |
| Sections and directions | the same 73 | the same 73 |
| Hours | 15–18 | 15–18 |
| Edges | | 72 the same; BLACKF4 B is `460544407#0_s` where main has `460544407#0` (2,102 against 2,107 in the run, so no effect) |
| 16–17 targets | | 13 the same, 60 differ |
| Sum of 16–17 targets | 123,022 | 122,303 |

- All count edges of both sets exist in the network.
- The 60 differences are almost all the direction split. The two-way total is the same in 34 of 37 sections; only GLENMORE8, MACLEOD16 and MACLEOD17 differ in level (count-audit fixes 3 and 6).
- So a two-way score is nearly independent of which set is used: **31% GEH<5 and 56% GEH<10 on both.**

**The audited score cannot be reproduced from the repository.** `experiment.py:179`, `validate.py:217`, `compare_runs.py:34`, `calibrate.py:90` and `health_check.py:50` all read `count_sites.json`. Only `jam_map.py` takes `--sites`. I recomputed it by hand from `ed.xml`: 35.6 / 34.2 / 37.0, mean 35.6% GEH<5 and 63.9% GEH<10, which matches the log. Main's set gives 27.4 / 26.0 / 26.0, matching `results.csv`.

`compare_runs.py:17` reads `runs/<name>/seed1/edgedata.xml`, a layout `experiment.py` no longer writes. It cannot be used on the current runs.

### 3c. What the misses are (audited set, 16–17, 3-seed mean)

| | Sites |
|---|---|
| Pass (GEH<5) | 26 |
| Plan within GEH 5, simulation loses it | 30 |
| Plan itself misses, simulation follows the plan | 12 |
| Plan short and simulation loses more | 5 |

- **All 47 misses are too low; none is too high.** Simulated over counted volume is 0.78. The GEH score and the gridlock gate are the same problem.
- **On paper the demand scores 77%** on the audited set (47% on main's). The run gives 36%. Ten of the misses are between GEH 5 and 7.
- **Seventeen sites the demand never asks for.** The largest:

  | Site | Target | Plan | Note |
  |---|---|---|---|
  | BLACKF5 B (`495775863`) | 4,225 | 1,510 | The edge before it plans 2,910 and the one after 2,295. This edge is the 3-lane piece between an exit and an entry, so it carries the least. Check which piece the count was taken on (`453229261` is the one before the exit) |
  | HERITAGE5 A (`-498573669#1`) | 781 | 0 | No route uses the edge; 0 in the run |
  | SIFTON1 B (`471673168#1`) | 653 | 0 | The same (see 1a) |
  | BLACKF2A A | 1,506 | 619 | |
  | SOUTHL8 B (entrance) | 1,697 | 611 | Entrance filled to 36% |
  | BLACKF6 B, BLACKF6 A | 2,921, 1,309 | 1,847, 621 | |
  | ELBOW4 A | 1,625 | 867 | See 1a |
  | BLACKF8 A (entrance) | 727 | 463 | Entrance filled to 64% |

  No audited target is above lane capacity (the highest is GLENMORE8 A at 0.96).

### 3d. Entrance sites

Six sites sit on an edge where `entered + departed` is the insertion count:

| Site | Edge | Target (audited) | Born there | Simulated | Reads |
|---|---|---|---|---|---|
| GLENMORE10 B | `217100822` | 4,521 | 4,521 | 4,521 | GEH 0.0 by construction |
| GLENMORE7 A | `200363292` | 4,045 | 4,045 | 4,045 | GEH 0.0 by construction |
| ELBOW6 A | `200345622#6` | 941 | 941 | 941 | GEH 0.0 by construction |
| ELBOW3 B | `465120934#0` | 867 | 867 | 158 | The blocked entrance (1a) |
| SOUTHL8 B | `1551216239#0` | 1,697 | 611 | 611 | The demand's shortfall |
| BLACKF8 A | `459820282` | 727 | 463 | 463 | The demand's shortfall |

- Three pass because the demand was fitted to them, and three fail for reasons that are worth seeing. Leaving all six out moves the audited score from 35.6% to 34.3%, and main's from 26.5% to 25.9%. The effect is small today, but it will not stay small once entrances are filled: each fitted entrance is then a free pass.
- I count six, not seven or eight: SIFTON1 B has no cars at all, so it is a network fault, not an entrance site.

### 3e. Seeds

- **Seeds do not vary the demand.** `experiment.py:164` passes `--seed k` to SUMO only. Departure times, routes and lanes are the same file. Free entrances insert the identical number in every seed (`9608497`: 2,400, 2,400, 2,400).
- The 34–37% range is driving noise only: speed factors, which half of the cars can re-route, and gap acceptance. It says nothing about the routeSampler draw. `validate.py`'s seed checks pass for the same reason.
- **A failed seed is still dropped.** `experiment.py:188–190` prints `FAILED` to the console and continues. The mean is over the seeds that finished, and `results.csv` records only how many those were (`len(rows)`, line 220). If every seed fails, no row is written.

Reviews 8 (finding 7) and 10 raised the seed, failed-seed and target-set items. None has changed in the code.

### 3f. One target set: recommendation

**Use the audited 73 as the only target set.**
- Its direction splits come from turning counts. Main's 50/50 split is an assumption that reviews 4 and 7 showed to be wrong at about half the sites.
- The two sets agree on the two-way level at 34 of 37 sections, so nothing else is lost.

**How to get there.**
1. Make the generator write it. `build_demand.py --sites-only` now writes 75 sites with splits at 10, which is neither file. Fix it until it reproduces the audited 73 exactly, then write the result to `sim/macleod/count_sites.json` and delete the copy in `variants/`. One file, one generator, and a test that the two agree.
2. Add `--sites FILE` to `experiment.py`, `validate.py` and `health_check.py`, and write the file's hash, the site count and the network and plan hashes to `results.csv` and `run.json` (review 8).
3. Add a `kind` field per site: `interior`, `entrance` (the six above) or `unfed` (HERITAGE5 A, SIFTON1 B until they are fed). Print three numbers every time: all 73, interior only, and the two-way score over 36 sections.
4. Keep main's old file as `count_sites_legacy.json` for one more round so old rows in `results.csv` can be re-read, then drop it.
5. Re-site or re-check BLACKF5 B before it is scored.
6. Report failed seeds in the table (`seeds_ok / seeds_run`) and stop with an error when fewer than all finish.
7. For any A/B between demand methods, build each demand from two routeSampler seeds. odtp8 was fitted to the audited targets and ctrl8 to main's, so the audited score favours odtp8 by construction. `validate.py`'s permanent stations are the only check that neither demand was fitted to.

## Not checked

- Which lane the waiting cars are assigned to: there is no lane or tripinfo output. Adding `--tripinfo-output` with `--tripinfo-output.write-unfinished`, and `--summary-output`, to one seed would give the delay per entrance directly.
- The real layout of the Elbow group and of Macleod & 39 Ave against an aerial photo. I read the network only.
- Whether the straight link `-464891516#2` was connected in the network odtp8 was fitted on.
- The Glenmore weaves and the merge node moves (review 11, items 7 and 8). None of the backlog is on Glenmore in this run: both Glenmore entrances insert every car.
- Served volumes per movement. They need lane-level or turn output.

## Suggested order

1. **Elbow group** (1a): feed Sifton Boulevard, ban starts on short links, drop the Lansdowne through route, re-route, one cycle. 57% of the backlog and two to five sites.
2. **Macleod & 39 Ave** (2a, 1c): one phase for both Macleod directions; fix the westbound lanes at 42 Ave & 39 Ave SE. 19% of the backlog; five Macleod southbound sites and three 42 Avenue sites.
3. **Left arrows** (2b), starting with Macleod & Southland: protected dual lefts, arrows sized at 1,800/h per lane, planned lefts held to the turning counts. 22% of the backlog and MACLEOD16 S and 17 S.
4. **Scoring** (3f): one target file, `--sites`, site kinds, failed seeds reported. No score change, but every later A/B depends on it.
5. **Cycle lengths** (2d): 150 s for signals within 250 m of a wave signal; fix the 122 s plan.
6. **The 17 sites the demand never asks for** (3c): BLACKF5 B, HERITAGE5 A, SIFTON1 B, the Blackfoot northbound sites and the SOUTHL8 B and BLACKF8 A entrances. This is 23 points of the score that no signal or network fix can reach.
7. Feeder edges for the 58 Ave and 46 Ave stubs (review 11 item 6), for the turn split and not for the gate.
