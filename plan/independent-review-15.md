# Independent review 15 of the Macleod calibration: turns, lanes, signals and unfinished trips from the first `--diag` run

Dec 23, branch `review-15`, cut from main `1e88a50`.

## What I had, and what I did

- **Read first:** the calibration log; reviews 12, 13 and 14 in full; reviews 1 to 11, 5b and 5c by their summaries and the sections on the junctions below. Where a finding repeats one of them I say so.
- **Run measured:** `sim/macleod/runs/exp/r14_net_s1`, the only run with `--diag` outputs. One seed, 15:00–17:00, the 48% model (plaza legs removed, 39 Ave SE `rs|l`).
  - `tripinfo.xml`: 58,517 trips, 4,737 of them unfinished.
  - `lanes15.xml`: 4,756 lanes, eight 15-minute blocks.
  - `vehroutes.xml.gz`: the driven route of every inserted car with the time it left each edge.
  - The network and plan are main's files of 05:46, which the run used.
- **Counts:** `data/raw/tmc.json` from the demand helper's worktree (190 junctions).
- **No SUMO runs.** Python and sumolib only. Scripts are in `C:\Users\USER\AppData\Local\Temp\claude\s\455091824081\scratchpad\r15` (a temp folder).
- **One seed.** Every number below is seed 1. It scores 33 of 73 sites (45%), the low end of the log's 45–51.

Words used:
- **Sim** is cars that made the movement between 16:00 and 17:00, by the time they left the approach edge.
- **Plan** is cars in the 16–17 departures whose planned route makes it.
- **Count** is the City's 4–5 pm turning count.
- **Occupancy** is the share of a lane's length covered by cars, averaged over the hour. A standing queue is about 60–65%.
- Lane 0 is the kerb lane.

## Summary, ranked

| # | Finding | Kind | Sites or cars |
|---|---|---|---|
| 1 | An unsignalled left and U-turn across Macleod at 4 Street / 56 Ave SW carries 253–304 cars/h against a count of 11. From 16:15 it blocks two of three northbound lanes, and northbound flow at 58 Ave falls from 1,690 to 780/h | Demand, and one network link | MACLEOD12 N, 13 N, 13A N, 14 N (GEH 5.6–9.0); 134 cars stuck at 17:00 |
| 2 | Macleod & 39 Ave: the northbound left has no arrow and yields to 2,320 southbound cars/h. It passes 26 cars/h, its bay stands full all hour, and the queue takes the median through lane. Northbound through runs at exactly two lanes' capacity (1,274 against 1,248) | Signal | MACLEOD12 N |
| 3 | Macleod southbound into Southland is not short of green. Its through lanes pass 706 cars/h on a green that could carry 2,736. Left-turners take a median 11.7 minutes for the last 310 m, and the median lane stands still for 430 m from 15:15 onward | Demand (with the helper); the lane picture is new | MACLEOD16 S, 17 S; 395 cars on that stretch at 17:00 |
| 4 | Macleod & 71 Ave: a 32 s phase exists only for the one-lane slip link `235371190`, and 323 of its 335 cars are northbound through traffic using it as a fourth through lane. Southbound through is at 94% of capacity on 74 s | Network, signal | MACLEOD15 S (about 20 cars short); headroom for the Elbow fix |
| 5 | Left arrows are sized from the plan, so they sit where the plan is wrong. Macleod & Heritage gives the southbound left 6 s for 324 cars (count 357) and the east–west lefts 38 s (counts 160 and 204). At Macleod & 58 Ave both Macleod left bays overflow from 16:15 | Signal method | Blocks southbound through at Heritage in bursts |
| 6 | Turns overall: 85% of 893 counted movements are simulated as planned, so turning error is demand. 40% of movements are within GEH 5 of the count. Where the simulation leaves the plan it is a queue (56 movements), or rerouting round the Southland queue (about 250 cars/h) | Demand | Table in section 1 |
| 7 | Unfinished trips: 4,737 cars are on the road at 17:00, but about 3,700 would be there in a model with no jams. The excess is about 1,000, and 712 have been driving over 20 minutes. 2,282 never got in, after a median wait of 31 minutes. Neither visual shows any of this yet | Visuals | – |
| 8 | Review 13's unfed lanes: two matter (42 Ave westbound at Macleod and at 39 Ave SE). The other four carry their traffic by lane change with no queue | Network | 42AVS2B B |
| 9 | Cycle pairs: nothing has changed since review 13 (40 plans at 150 s, 33 at 120 s, one at 122 s). Measured delay into the wave signals is 59–94 s a car, which is what arrivals at random would give | Signals | – |

---

## 1. Turn counts from the driven routes

**Method.** `tmc_turns.match()` gives an approach edge and an exit edge for each counted movement. I counted cars in `vehroutes` that pass from one to the other within four edges. That matched 961 movements at 129 junctions; 893 of them are on counts the audit kept. Slip-lane rights mostly don't match, so the right-turn totals are low for both plan and sim.

| | Movements | Count | Plan | Sim | Sim within GEH 5 of count |
|---|---|---|---|---|---|
| Left | 299 | 20,989 | 18,440 | 18,344 | 130 |
| Through | 315 | 157,861 | 146,003 | 128,385 | 105 |
| Right | 279 | 15,545 | 10,409 | 10,493 | 123 |
| All | 893 | | | | 358 (40%) |

- Plan against count is the same: 349 within GEH 5 (39%).
- **Sim against plan: 760 of 893 within GEH 5.** The simulation makes the turns it is given. A turning mismatch is a demand fault unless it is one of the 56 movements below.
- Across the whole area the plan has **fewer** lefts than the counts (88%). The "lefts at 2–4 times the count" of reviews 12 and 14 is true at a dozen Macleod and Blackfoot junctions and is balanced by missing turns elsewhere.

### 1a. Worst mismatches that are demand

Checked by hand against the edges; mapping artefacts (service roads, interchange through lanes) left out.

| Junction (count date) | Movement | Count | Plan | Sim |
|---|---|---|---|---|
| Blackfoot & 58 Ave SE (2025) | 58 Ave EB, all three turns | 1,341 | 44 | 50 |
| | Blackfoot NB through | 765 | 1,709 | 1,737 |
| | Blackfoot NB left | 232 | 478 | 468 |
| | 58 Ave WB left | 611 | 382 | 385 |
| Macleod & 4 St SW (2017) | Macleod NB left | 11 | 99 on this pair, 363 on the link | 65 and 253 |
| Blackfoot & Heritage (2026) | Heritage EB through | 581 | 0 | 0 |
| | Blackfoot NB through | 478 | 138 | 138 |
| Blackfoot & 42 Ave SE (2022) | Blackfoot NB left | 136 | 575 | 600 |
| | Blackfoot NB through | 842 | 432 | 416 |
| | 42 Ave EB, all three turns | 595 | 191 | 97 |
| Macleod & 42 Ave (2022) | 42 Ave WB right, on the slip | 427 | 63 | 64 |
| | Macleod SB left | 296 | 52 | 52 |
| | Macleod SB right | 45 | 266 | 239 |
| | 42 Ave WB through | 260 | 44 | 37 |
| 39 Ave SE & 42 Ave SE (2022) | 42 Ave WB right into 39 Ave | 152 | 583 | 636 |
| Acadia & Southland (2024) | Southland WB through | 1,230 | 606 | 586 |
| | Southland WB left | 358 | 0 | 0 |
| Southland & Bonaventure (2018) | Bonaventure SB right | 77 | 312 | 567 |
| | Bonaventure SB through | 650 | 216 | 267 |
| Macleod & Heritage (2022) | Heritage EB left | 160 | 429 | 426 |
| | Heritage WB left | 204 | 508 | 299 |
| Macleod & 61 Ave (2019) | 61 Ave WB right | 122 | 0 | 0 |
| | 61 Ave WB left | 395 | 252 | 269 |
| 5 St SW & Chinook south entrance (2024) | All | 1,032 | 0 | 0 |
| Manilla Rd & Manhattan Rd, both (2024) | All | 2,457 | 564 | 563 |
| Macleod & 45 Ave (2024) | Macleod SB right | 24 | 283 | 278 |
| Macleod & 99 Ave (2018) | 99 Ave WB right | 41 | 290 | 282 |

- Blackfoot & 58 Ave is the largest single hole: 1,341 counted cars an hour arrive from 58 Ave eastbound and the plan has 44. Review 13 lists 58AVS3 A as "never asked"; this is its size and where it should go (891 right onto Blackfoot southbound, 266 left, 184 through).
- The Elbow and Sifton rows are left out; they are with the helper.

### 1b. Movements where the simulation leaves the plan (network or queue)

| Junction | Movement | Count | Plan | Sim | Why |
|---|---|---|---|---|---|
| Macleod & Southland | SB through | 1,716 | 1,594 | 706 | Lanes blocked by the left queue (section 2c) |
| Macleod & 90 Ave | SB through | 1,877 | 2,290 | 1,293 | The same queue, reaching 90 Ave after 16:30 |
| Macleod & 90 Ave | SB left | 176 | 245 | 502 | Rerouting round that queue |
| Southland & Bonaventure | SB right | 77 | 312 | 567 | The same detour |
| Macleod & Southland | WB left | 319 | 471 | 783 | The same detour arriving |
| Macleod & Heritage | SB through | 2,156 | 1,949 | 1,499 | SB left bay overflow (section 3) |
| Macleod & Heritage | SB left | 357 | 209 | 324 | Rerouting; the result is near the count |
| Macleod & 4 St | NB through | 1,541 | 1,569 | 1,098 | The unsignalled left (section 2a) |
| Macleod & 58 Ave | NB through | 998 | 1,526 | 1,090 | The same, spilled back |
| 39 Ave SE & 42 Ave SE | 42 Ave EB through | 585 | 586 | 295 | Starved from Macleod |
| 42 Ave east of Macleod | EB | 799 | 644 | 358 | The same |
| Macleod & 50 Ave | 50 Ave EB right | 83 | 242 | 52 | Cars held in the Elbow backlog |
| Elbow at 47, 49, 52–56 Ave | SB through | 1,269–1,544 | 1,213–1,508 | 719–1,076 | Elbow backlog (helper) |

- **The detour.** About 250 cars an hour leave Macleod southbound at 90 Ave, go down Bonaventure and come back by the Southland westbound left. That left then runs at 783/h on a 6 s arrow plus yield, with both lanes standing (53–55% occupancy). It disappears when the southbound queue does. Until then, turning counts at 90 Ave, Bonaventure and Southland east are not a fair test of the demand.

## 2. Lane-level problems

### 2a. Macleod & 4 Street / 56 Ave SW: an unsignalled left that shuts northbound Macleod (new)

**Where:** priority junction `cluster_2114930205_2114930209`, 200 m north of the 58 Ave signal. The median lane of `460544428` (57 m, 3 lanes) goes straight on and also left onto `460544427`, a 0.2 m `primary_link`. That link leads to 4 Street SW, to 56 Ave SW, and by `201498656` back onto Macleod southbound.

| | Count (2017) | Plan | Sim 15–16 | Sim 16–17 |
|---|---|---|---|---|
| Cars on the link `460544427` | 11 left, 0 U-turn | 363 | 304 | 253 |
| – of them back onto Macleod SB | | | | 56 |

The turn has no signal and crosses 2,040 southbound cars an hour.

| Quarter-hour from | Median time a left-turner spends on the 57 m | Lane occupancy, kerb / middle / median | Northbound flow at 58 Ave (`464649287#1`) |
|---|---|---|---|
| 16:00 | 7 s | 5 / 11 / 25% | 1,644/h |
| 16:15 | 74 s | 11 / 28 / 49% | 1,688/h |
| 16:30 | 293 s | 16 / 47 / 62% | 1,028/h |
| 16:45 | 178 s | 14 / 49 / 60% | 784/h |

- From 16:30 all four lanes of the 58 Ave approach stand at 57–64%, and the queue reaches 61 Ave (`464649288`, 4 km/h).
- The road beyond the junction is free the whole time (`200876376#6`: 47–56 km/h).
- 134 cars are on these edges at 17:00.
- MACLEOD14 N (`464649291`) reads 1,720 and 1,740/h in the first two quarters and 1,404 and 1,212 in the last two. Its target is 1,793. The three sites downstream lose the same cars: MACLEOD13A N 1,225 of 1,561, MACLEOD13 N 1,469 of 1,760, MACLEOD12 N 1,686 of 1,926.
- 54 of the 253 start on one edge, 57 Ave SW (`-4860555#0`): a point source of the kind review 14 section 5 lists.

**Fix.**
1. Remove the U-turn in the aerial pass: `AERIAL_CONS += [("460544427", "201498656", [])]` (an empty list deletes the connection).
2. Hold the left to its count. Either give routeSampler `460544428` → `460544427` as a turn target of 11, or, as a first A/B, delete it too (`("460544428", "460544427", [])`) and let `duarouter --repair` move the routes.
3. Check the photo for a left bay here. If there is one, add it, so the few real left-turners wait out of the through lane.

**Kind:** demand, with one wrong network link. Not on the helper's list.

### 2b. Macleod & 39 Ave: the northbound left blocks the median lane (new)

Review 13's fix made the southbound left protected and left the northbound left on yield only (`"464665350#1": "sr~l"` in the second hand phase). It faces three southbound lanes that are green for the whole of that phase.

| Lane of the northbound approach | Cars/h | Occupancy | Speed |
|---|---|---|---|
| `464665350#1` lane 3, the left bay (20 m) | 26 | 73% | 0 km/h |
| `464665350#0` lane 3, the bay behind it (74 m) | 26 | 67% | 0 km/h |
| `198384140#2` lane 2, median through lane, 17 m further back | 135 | 51% | 1 km/h |
| The same edge, lanes 0 and 1 | 398 and 825 | 6 and 12% | 33–35 km/h |

- Plan 45 lefts/h, count 41, served 26. The bay holds about 13 cars, so it is full within the first hour and stays full.
- Northbound through passes 1,274/h against 1,505 planned. Two lanes at 52 s of 150 carry 1,248. The approach is running on two lanes.

**Fix.** A northbound lag, as at Macleod & 42 Ave:

```python
"cluster_10216135056_13302702747_27337902_4752133606_#1more": [
    {"464665346#1": "*"},                          # SB lead with its left
    {"464665346#1": "sr", "464665350#1": "sr"},    # both through, both lefts held
    {"464665350#1": "*"},                          # NB lag with its left (45/h: minimum green)
    {"-254096346#1": "sr~l", "4450427#1": "sr~l"},
],
```

Southbound through then has about 77 s (2,770/h against 2,438 planned) and northbound keeps 52 s on three clear lanes (1,870/h).

**Also at this signal.** The 39 Ave pair has 53 s. It serves 593 cars/h from the east (count 204) and 245 from the west (count 31), each on one lane. Review 14's caps would let it fall to about 30 s; that is the helper's.

### 2c. Macleod southbound into Southland: what the lanes show (for the helper)

Review 14 has the cause (483 planned lefts against a count of 102). The lane data adds how it fails:

- **The stop bar.** `1425971197#0`, 16–17:

  | Lane | Movement | Cars/h | Occupancy | Speed |
  |---|---|---|---|---|
  | 0 | right | 276 | 26% | 4 km/h |
  | 1 | through | 502 | 14% | 18 km/h |
  | 2 | through | 205 | 24% | 4 km/h |
  | 3 | through | **11** | **97%** | 0 km/h |
  | 4 | left | 217 | 8% | 13 km/h |

  Through has 76 s of 150 on three lanes (2,736/h) and passes 706. Lane 3 is occupied all hour and moves 11 cars. The cars in it are left-turners who could not reach the bay; they wait there until SUMO teleports them.
- **Time for the last 310 m** (from `1443991191#4` to the stop bar): right 23 s, through 97 s, **left 701 s** (median; 144 cars got through, 85 were still there at 17:00).
- **How far back.** The median lane stands at 63–67% occupancy with 12–22 cars/h on every edge from the bar back to `32218141#20`, north of 94 Ave: about 430 m, all hour. After 16:30 every lane stands back to 90 Ave (680 m). Before that the kerb lane beside the queue runs at 27–36 km/h.
- **When.** The median lane is already at 54–65% in the 15:15 block. It is not a peak effect.
- **Three edges 0.2 m long** sit in the last 85 m: `1425971199#2`, `201502692#1` and the stop-bar edge `1425971197#0`. No lane change can happen on them, so a car must be in its lane 42 m before the bar. Merge them into their neighbours when the junction is next rebuilt.
- **Upstream feed.** The bay lane, lane 3 and lane 2 are all fed from the single median lane of `1443991191#6`. Review 14's `AERIAL_NUMLANES` entry (4 lanes on `1443991191#6` and `#4`) is the fix and is not yet applied.

### 2d. 42 Ave westbound at Macleod: one file of cars in three lanes

| Edge | Lanes, kerb to median: cars/h (occupancy) |
|---|---|
| `127619001#2` (40 m, count site 42AVS2B B) | 0 (0%) / 64 (1%) / **379 (51%, 4 km/h)** |
| `127619001#3` (0.2 m, 2 lanes) | 64 to the slip / 379 to the stop bar |
| `198384138#0` (38 m, `rs\|s\|l`) | 36 (11%) / **1 (39%)** / 341 (57%) |

- Only the median lane of `127619001#2` leads to the stop bar. Its other two lanes both lead to the slip.
- The left lane at the bar has no feed (review 8 and 13). All 341 left-turners enter in lane 1 and change lanes in 38 m: 340 lane changes. Lane 1 stands at 39% with one car an hour passing, so the through movement is shut.
- The left has no arrow (40 s on yield). It serves 341 against a count of 217, while the slip serves 64 against 427 (review 14 section 4b).
- Delay from 39 Ave SE to this stop bar is 375 s a car over 336 m.

**Fix.** Review 5 read three lanes for 90 m, the kerb one to the slip and two to the bar:

```python
AERIAL_NUMLANES.update({"127619001#3": 3})
AERIAL_CONS += [
    ("127619001#2", "127619001#3", [(0, 0), (1, 1), (2, 2)]),
    ("127619001#3", "132985468",   [(0, 0)]),                    # kerb lane to the slip
    ("127619001#3", "198384138#0", [(1, 0), (1, 1), (2, 2)]),    # middle lane through, median lane left
]
```

Check that the lane-count patch takes on a 0.2 m edge. The site will still read low until the slip is fed (plan 510, target 940).

### 2e. Review 13's unfed lanes, with their lane data

| Lane | Road | Cars/h in the lane / on the edge | Worst occupancy | Verdict |
|---|---|---|---|---|
| `198384138#0` lane 2 | 42 Ave WB at Macleod | 341 / 378 | 57% | **Matters:** section 2d |
| `-127619018#9` lane 1 | 42 Ave WB leaving 39 Ave SE | 216 / 481 | 24%, 4 km/h | **Matters a little:** 220 lane changes in 36 m. Review 14's `("-198384136#2", "-127619018#9", [(0, 0), (1, 1)])`, with its right-turn cap |
| `127619018#0` lane 1 (no exit), `127619018#3` lane 1 (no feed) | 42 Ave EB through 1 Street | 0 / 357 and 0 / 298 | 5% | Harmless now: one lane carries it at 37–47 km/h. It will bind when eastbound reaches its 644–1,078 targets. Connect lane 1 to lane 1 across the signal |
| `464855635#4` lane 1 | Macleod NB, 109 m | 174 / 1,458 | 5%, 55 km/h | Harmless |
| `453229249` lanes 0–2 | 42 Ave WB at Blackfoot | 2 / 371 | 23% | Not a wiring loss: 369 of 371 cars turn left. The through and right movements have no demand (counts 210 and 90) |
| `202727237` lane 1 | Glenmore off-ramp at Blackfoot | 361 / 942 | 27% | Works by 378 lane changes in 89 m. Connect `4813998-AddedOffRampEdge` lane 1 to both lanes |

Others the scan found at signals: `232815437#1` lane 1 (42 Ave EB leaving Macleod, takes all 359 cars by lane change), `468618133#0` lane 0, `912995524` lane 1. None queues.

### 2f. Other lanes that stand while the next one moves

| Lane | Cars/h | Occupancy | Cause |
|---|---|---|---|
| `1551216239#0` lane 2, Southland WB left at Acadia | 12 | 55% | Yield-only left |
| `460544434#0` lane 3, Macleod NB left at Glenmore | 240 | 63–69%, queue 170 m | 14 s arrow and yield against 1,761; count 294 |
| `201498658#1` lane 4, Macleod SB left at 58 Ave | 349 | 35–56% | Section 3 |
| `464649287#1` lane 3, Macleod NB left at 58 Ave | 173 | 8 → 64% | Section 3 |
| `32219831#0` lane 3, Macleod SB left at Heritage | 324 | 28 → 58% | Section 3 |
| `459807829#0` lane 0, Macleod NB at Southland | 0 | 0% | A through lane with no feed: review 14's "one lane too many" |
| `-4860579#1`, 46 Ave SW (priority) | 38 | 65% | Side street that cannot get out; 37 cars there at 17:00 |

The Elbow group lanes (`39596528#0` lane 0 at 100%, `465120934#0`, `-46786905#1`, `254243189#10`) show the same pattern and are the helper's.

## 3. Signals: the 15 busiest

Green is seconds of protected green in the 150 s cycle. Flow is sim, 16–17, from the routes. Capacity is 1,800 per lane per hour of green.

| Signal (cars/h in) | Persistent overflow | Green with no traffic | Note |
|---|---|---|---|
| Macleod & Glenmore (5,725) | SB through 1,761 on 53 s (0.92), lanes 45–50% all hour. NB left 240 of 294, bay at 63–69% | None | Full, as review 12 found. Sim equals the count on SB through and SB left |
| Blackfoot & 58 Ave (5,032) | NB dual left 468 on 22 s (0.89); WB dual left 385 on 18 s (0.89) | 58 Ave EB: 0 cars on both its phases (count 1,341) | Sized for a demand with no eastbound approach. It cannot carry the count as it stands |
| Macleod & 39 Ave (4,856) | NB left (section 2b). SB left 349 on 33 s (0.88) | None since the plaza phase went | 39 Ave pair 53 s |
| Macleod & 42 Ave (4,695) | 42 Ave WB left, 341 on yield, lane at 57% | NB lag 14 s serves 3 lefts/h (count 53) | Section 2d |
| Blackfoot & 53 Ave (4,627) | None | None | SB 0.80 |
| Macleod & Southland (4,560) | WB dual left 783 on 6 s plus yield; EB dual left 394, lanes at 63%; NB left 412 on 10 s plus yield | SB through green is 74% unused (section 2c) | With the helper |
| Macleod & 61 Ave (4,402) | None | A 14 s phase for 61 Ave through and the mall approach serves **0 cars** | Demand hole: count 122 for the WB right alone. Macleod is at 0.46, so no cost yet |
| Macleod & 58 Ave (4,396) | SB left 349 of 465 on 6 s plus yield; NB left 173 of 273 | None | Both bays overflow from 16:15 |
| Macleod & 45 Ave (4,340) | None | None | |
| Macleod & 75 Ave (4,302) | None | 6 s SB arrow for 0 cars | |
| Macleod & Heritage (4,299) | SB left 324 on 6 s plus yield (1.22), lane 53–58% after 16:30 | None | E–W lefts have 38 s; see below |
| Blackfoot & Heritage (4,239) | SB through 1,029 on 33 s (0.87); `1339366306#0` 793 on 35 s (0.94) | Heritage EB through, 2 lanes, 35 s: 0 cars (count 581). WB dual left: 0 cars (count 119) | HERITAGE5 A is "never asked" |
| Macleod & 50 Ave (4,211) | None | None | |
| Macleod & 71 Ave (4,169) | SB through 2,502 on 74 s (0.94) | 14 s for 51 cars from 71 Ave WB (review 12). 32 s for the slip link | Below |
| Macleod & 46 Ave (3,922) | None | 14 s side phase for 18 cars | Macleod at 0.53 |

### Macleod & 71 Ave: the slip link is a through lane

- `51312144#7` lane 0 is right-only onto the 12 m link `235371190`. That link has four connections at the signal and its own phase of 32 s plus 4 s yellow.
- 335 cars/h use it. **323 turn "left" from it back onto Macleod northbound** (`464635538#0`), 12 go to 71 Ave westbound, none turn right onto 71 Ave eastbound.
- So the phase serves northbound through traffic that is avoiding the three through lanes. Those lanes pass 1,224/h on a green that carries 2,664.
- Southbound through meanwhile passes 2,502 of 2,785 planned, with single quarters at 2,640 against a capacity of 2,664. MACLEOD15 S, just downstream, reads 2,602 and needs about 2,623.
- The Elbow fix will release about 280 more southbound cars an hour onto this approach (they join at 50 Ave and 58 Ave; MACLEOD13A S and 14 S are 266 and 341 short of plan).

**Fix.** Review 5 and 5b read the link as a right-turn slip behind an island. Keep only its right turn and drop its phase:

```python
# Review 15: Macleod & 71 Ave. 235371190 is the NB right-turn slip; 323 cars/h used it
# as a fourth through lane on its own 32 s phase.
AERIAL_CONS += [("235371190", "464635538#0", []), ("235371190", "-460544437#2", []),
                ("235371190", "460544438#0", [])]      # an empty list deletes the connection
```

Then give the plan three phases: Macleod both ways with the slip's right, the 71 Ave pair, and the short 71 Ave WB lead only if its left (46/h) needs it. Southbound through gets about 105 s.

### Arrows sized from the plan

`estimate_timings.py` sizes each arrow from the planned volume. Where a count exists and the plan disagrees, the arrow is wrong the day the demand is fixed, and wrong now where rerouting restores the real turn.

| Signal | Left | Count | Plan | Sim | Arrow now |
|---|---|---|---|---|---|
| Macleod & Heritage | Macleod SB | 357 | 209 | 324 | 6 s |
| | Macleod NB | 195 | 99 | 95 | 6 s |
| | Heritage EB | 160 | 429 | 426 | 38 s |
| | Heritage WB | 204 | 508 | 299 | 38 s |
| Macleod & 58 Ave | Macleod SB | 203 | 465 | 349 | 6 s |
| | Macleod NB | 141 | 273 | 173 | 6 s |
| Macleod & 42 Ave | Macleod SB | 296 | 52 | 52 | 14 s lead |

- At Heritage the southbound bay (45 m) fills after 16:30 and the queue takes lane 4 of `32218417` behind it (46–61%). Southbound through passes 1,690–1,740/h in the first two quarters and 1,240–1,320 in the last two.
- At 58 Ave the southbound bay runs 35–56% and lane 3 beside it 40–49% from 16:15.

**Fix.** Size each left arrow from the larger of plan and count, at 1,800/h per lane, where `tmc.json` has the junction. Give Macleod & 58 Ave the lead–lag layout that 42 Ave has.

### Cycle pairs and offsets

Nothing in the plan has changed since review 13: all eight of its pairs still run mixed cycles, and `joinedS_2111078521_31364987` is still 122 s. Offsets are unchanged. Measured delay at the downstream signal, 16–17 (time between the two stop lines, less the time at the speed limit):

| From → to | Cycles | Cars/h | Delay per car |
|---|---|---|---|
| 42 Ave & 39 Ave SE → 1 Street & 42 Ave (WB) | 120 → 150 | 462 | 181 s |
| Southland at Haddon → Southland at Horton (EB) | 120 → 150 | 507 | 255 s |
| `GS_11938510077` → Macleod & Glenmore | 120 → 150 | 569 | 94 s |
| 58 Ave (122 s plan) → Macleod & 58 Ave (WB) | 122 → 150 | 377 | 92 s |
| `172423734` → Macleod & Heritage (WB) | 120 → 150 | 681 | 61 s |
| `172421088` → Macleod & Heritage (EB) | 120 → 150 | 616 | 59 s |
| Bonaventure → Macleod & Southland (WB) | 150 → 150 | 802 and 563 | 72 and 94 s |
| Horton → Macleod & Southland (EB) | 150 → 150 | 631 | 257 s |
| 1 Street → Macleod & 42 Ave (WB) | 150 → 150 | 377 | 194 s |

- The first two and the last two are standing queues from the junctions in sections 2c and 2d, so the cycle mismatch is not their cause.
- The Heritage, Glenmore and 58 Ave rows are 59–94 s. A side-street green of 21–38 s in 150 gives about 45–60 s to cars arriving at random, so the offsets are giving no benefit, as review 13 worked out on paper.
- Value: low next to sections 2 and 3. Do it when the plan is next re-estimated.

## 4. Unfinished trips

`stats.xml`: 60,831 loaded, 58,517 inserted, 2,282 never inserted, 4,737 still driving at 17:00.

### 4a. Cars still driving at 17:00

| Time on the road so far | Cars |
|---|---|
| Under 5 minutes | 1,822 |
| 5–10 minutes | 1,139 |
| 10–20 minutes | 1,064 |
| 20–30 minutes | 398 |
| Over 30 minutes | 314 (83 over an hour) |

- A finished trip takes 422 s on average in the second hour, and 8.84 cars set off each second. So about 3,700 cars would be on the road at any moment with no jam at all. **The excess is about 1,000 cars, not 4,737.**
- Of cars that wanted to leave between 16:00 and 17:00: 80% finished, 14% were driving, 6% never got in. Of those that wanted to leave between 15:00 and 16:00: 98% finished, 212 were still driving and 492 never got in.

Where the 4,737 are:

| Area | Cars | On the road over 20 min | Median minutes so far |
|---|---|---|---|
| Macleod, 90 Ave to Southland | 395 | 182 | 17.9 |
| Southland Drive and the streets round it | 772 | 182 | 9.7 |
| Elbow Drive and the streets west of it | 358 | 84 | 10.2 |
| Macleod, 61 Ave to 4 Street | 297 | 25 | 8.0 |
| Macleod elsewhere | 575 | 101 | 8.2 |
| Blackfoot | 341 | 5 | 3.7 |
| Glenmore, ramps and unnamed links | 655 | 21 | 2.3 |
| Other streets | 1,344 | 110 | 6.8 |

The single worst edges: `464649287#1` (Macleod NB at 58 Ave, 72 cars), `1443991191#6_s` (Macleod SB before Southland, 71), `460544411` (Blackfoot NB at 53 Ave, 70, moving), `199122217#0` (Southland, 51), `254243189#10` (Elbow, 50, median 28 minutes on the road).

### 4b. The wait to get in

| | Cars | Median wait | Longest |
|---|---|---|---|
| Got in after more than a minute | 1,286 | | 92 minutes |
| – more than 5 minutes | 1,088 | | |
| – more than 30 minutes | 337 | | |
| Never got in by 17:00 | 2,282 | 31 minutes | 93 minutes |
| – waiting over an hour | 492 | | |

By entrance, never in / got in late (median wait of the late ones):

| Entrance | Never in | In after over a minute |
|---|---|---|
| Elbow Drive SB, `465120934#0` | 1,291 | 272 (50 min) |
| Adams Crescent, `-16706412` | 344 | 35 (35 min) |
| The 2.4 m link, `39596528#0` | 277 | 526 (19 min) |
| Southland EB, `1340646383` | 149 | 173 (7 min) |
| Burnsland Road, `32097096#0` | 96 | 91 (16 min) |
| Horton Road, `16680407#9` | 64 | 94 (9 min) |
| 94 Ave SE, `-1557527882#2` | 32 | 5 |
| 54 Ave SW, 4 Street SW, 57 Ave SW | 28 | 77 (4–9 min) |

- Time spent waiting outside is 1,875 vehicle-hours over the two hours. Time lost on the road is 3,779 vehicle-hours (7,134 driven in all). A third of the model's delay is off the map.
- The entrances match review 14's table; nothing has moved since the 39 Ave changes.

### 4c. Do the visuals show it?

**No, not yet.**

- `drive_trips.py` and `jam_map.py` do not read `tripinfo.xml`. Neither has changed since review 13's fixes (commit `544436d`).
- The drive-it page is built from FCD, and `--diag` does not write FCD. So no drive-it page can be made from the diag run at all, and the latest one (from `r13_sbprot_s2`) still shows finished trips only, with "Left" as the time the car got onto the map.
- The jam map colours the entrance edges red when they are full, which is honest as far as it goes. The 2,282 cars outside the map and the 1,000 extra on it are nowhere on the picture.
- `docs/index.html` is the data explorer and shows neither.

**What to add** (all from files `--diag` already writes):
1. Make `--diag` also pass `--fcd-sample`, so one seed gives the jam map, the drive-it page and the tripinfo together.
2. Drive-it: join each sampled car to its tripinfo row. Show "wanted to leave 4:02, got on the road 4:21". Keep unfinished cars as candidates, marked "still driving at 5:00, 14 minutes in".
3. Jam map: a count beside each entrance that has more than 20 cars waiting ("1,291 waiting" at Elbow north), and one line under the title: "At 5:00: 2,282 cars had not got onto the map; 712 had been driving over 20 minutes."
4. Print the same three numbers from `experiment.py` for every run, next to "not inserted".

## 5. The next five actions

These leave out the helper's work (Elbow and Sifton, the Southland turns, the OD pool rules).

| # | Action | Expected effect |
|---|---|---|
| 1 | **Macleod & 4 Street** (2a): remove the U-turn link, hold the left to its count of 11 (as a first test, delete the connection and repair the routes) | Northbound Macleod stops collapsing at 16:15. MACLEOD14 N, 13A N and 13 N pass (their first two quarters are at target now); 12 N with action 2. +3 to +4 sites, about +5 points. One build and one 3-seed run |
| 2 | **Macleod & 39 Ave northbound lag** (2b): one line in `HAND_PHASES` | Northbound through from two lanes to three: about 1,270 → 1,500/h. MACLEOD12 N passes with action 1. +1 site |
| 3 | **Macleod & 71 Ave** (section 3): slip link right-turn only, drop its 32 s phase | Southbound through from 74 s to about 105 s. MACLEOD15 S passes (it is about 20 cars short). Room for the 280 cars/h the Elbow fix will add. +1 site now, and it protects the Elbow gain |
| 4 | **Left arrows from counts, and 58 Ave lead–lag** (section 3): size each left from the larger of plan and count; hand phases at Macleod & 58 Ave. With it, the 42 Ave westbound wiring (2d) | Clears the bay overflows at Heritage and 58 Ave. The one at Heritage cuts southbound through by a quarter after 16:30. 0 to +2 sites (MACLEOD14 S, 16 S); 42AVS2B B needs the slip target as well |
| 5 | **Honest visuals** (4c): FCD in `--diag`, tripinfo in the drive-it page, waiting counts on the jam map and in `experiment.py` | No points. Jaime's pictures then show the 2,282 outside the map and the waits of up to 93 minutes |

- **Together:** about +5 to +7 sites on seed 1, from 33 to 38–40 of 73 (52–55%), before anything the helper lands. The low end is the fair expectation, because the northbound cars freed in action 1 arrive at 42 Ave and 39 Ave together.
- **The gate:** none of these moves "not inserted". That is the Elbow and Southland work.
- **Order:** 1 and 2 as one A/B, since they share the northbound sites. 3 before the Elbow re-fit lands.
- **For the helper, from this run:**
  - 58 Ave eastbound into Blackfoot is 1,341 counted and 44 planned.
  - The 4 Street left is 363 planned against 11.
  - At Southland the left queue blocks through from 15:15, so the count targets matter in the first hour too.
  - The detour by 90 Ave and Bonaventure (about 250/h) inflates the Southland westbound left to 783.

## Not checked

- Other seeds. One seed has the diag outputs.
- The photo at Macleod & 4 Street (whether a left bay exists) and at Macleod & 71 Ave beyond what reviews 5 and 5b read.
- Lanes per car. The route file has no lanes, so "left-turners in the through lane" at Southland is read from lane counts and travel times by movement, not seen directly. Teleports are not logged per car.
- The 67 movements on counts the audit excluded, and the roughly 1,000 counted movements the matcher could not place (slips, split approaches).
- Whether `AERIAL_NUMLANES` and connection removal behave on 0.2 m and 12 m edges; the patch entries above use the existing `AERIAL_NUMLANES` and `AERIAL_CONS` lists and have not been built.
