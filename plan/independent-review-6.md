# Independent review 6 of the Macleod calibration: signal control

Reviewer: a fresh session on the PC, Dec 23. Read-only audit of the signal plans.

## What I had, and what I did

- **Read:** `plan/calibration-log.md` up to `d67a643`; reviews 1, 2, 2b, 3, the network review and review 4. Review 5 (aerial lane check) had not landed.
- **Code:** `scripts/estimate_timings.py` and `build_network.py` at `11d3394`, which includes the new hand phases at Blackfoot & 58 Ave and Blackfoot & 71 Ave and the 4–5 pm design hour.
- **Data:** the network in the main checkout (`macleod.net.xml`, written 23:19), `timings_estimated.add.xml` (23:26, 74 plans), and the demand helper's `data/raw/tmc.json` (City turning counts, 4–5 pm).
- **No SUMO run.** Everything is Python and sumolib over those files. Scripts are in the scratchpad under `r6/`.
- **Method for the counts.** For each signal within 60 m of a counted junction I put the 4–5 pm turning counts on the signal's links. Unlike `estimate_timings.py` and review 4, I grouped movements that share a lane (a lane with through, left and right carries all three), rated yielding lefts by the gap formula, and used 1,800 cars per hour of green per lane. 53 signals matched.
- **Not checked:** real lane counts (review 5's job); anything that needs a run; the 21 signals with no turning count.

I do not repeat earlier findings unless they are still open. Those are listed in section 7.

## Summary

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | At both force-joined Blackfoot junctions the left-turn bays are wired as U-turns. The new hand plan at 58 Ave spends a whole phase on U-turns, and 42 Ave still runs netconvert's four split phases | Connections + phases | Measured, link tables |
| 2 | Three faults in how `estimate_timings.py` sizes greens: shared lanes counted once per movement, a 14 s minimum on every arrow, and (still) invented turn volumes. 25 of 39 lag-left arrows are not needed by the counts | Timing method | Measured, 53 signals |
| 3 | Three side streets send 450–890 right-turners an hour onto Blackfoot southbound from one shared lane. No timing serves them | Lanes + phases | Counts vs link tables |
| 4 | Phase layout: netconvert's single-ring plans cost 10–20% of the cycle at the big junctions, and 19 arrows are blocked by a through car in the same lane | Phase sequence | Measured |
| 5 | Coordination: Blackfoot has none; the Macleod wave is an opt-in flag that a plain rerun drops; northbound Macleod lands in red at 5 of 15 links | Offsets | Measured |
| 6 | Three signals stop one stream for 8–10 s every cycle with nothing crossing | Programs | Measured |

**What is fine** (section 8): no conflicting greens in any of the 74 plans, including the two new hand plans; every controlled link gets a green; right turn on red is modelled sensibly; the wave offsets are right to the second for 40 km/h.

---

## 1. Blackfoot at 58 Ave and at 42 Ave: left bays wired as U-turns

Both junctions were force-joined in `82dce05`. OSM draws their left-turn bays as separate ways in the median. After the join, netconvert connected each bay to the wrong exit.

**Blackfoot & 58 Ave** (`GS_cluster_2600328343_…`, 21 links):

| Bay edge | What it is | Links | Connected to | Should go to |
|---|---|---|---|---|
| `478994853#0` (2 lanes, heading west) | 58 Ave westbound dual left | 0–1 | `460544408#0`, 58 Ave **eastbound** exit | `460544400#0`, Blackfoot southbound |
| `496322298#0` (2 lanes, heading east) | 58 Ave eastbound dual left | 11–12 | `460544404#0`, 58 Ave **westbound** exit | `460544412#0`, Blackfoot northbound |

- The City counted **611 cars/h** on the westbound left and 266 on the eastbound left. In the model they can only turn from lane 1 of the main edges (links 20 and 10), yielding, and link 20 shares its lane with through traffic on a 26 m stub.
- The hand plan in `HAND_PHASES` calls these bays "link roads". Phase 4 (`GGGGG rr Grrr GG rrr r rrrr`) exists only to serve links 11–12, a U-turn nobody makes. Phase 1 gives links 0–1 green for the same reason.
- No conflicts: the plan is safe. It is just serving the wrong movements.

**Blackfoot & 42 Ave** (`GS_cluster_12368523551_…`, 21 links). No hand plan yet; it runs netconvert's four phases of 24 s with **6 s yellows**.

| Bay edge | What it is | Links | Connected to | Should go to |
|---|---|---|---|---|
| `453229265#0` (2 lanes, 140 m, southbound) | Blackfoot southbound dual left | 19–20 | `460895716#0`, Blackfoot **northbound** exit | `453229250#0`, 42 Ave eastbound |
| `453229266#0` (2 lanes, 51 m, northbound) | Blackfoot northbound dual left (OSM `slight_left` off `453229257`) | 7–11 | a right, two throughs, a left and a U-turn | `453229247#0`, 42 Ave westbound, both lanes |

- Southbound Blackfoot has **no left onto 42 Ave at all** (main edge links 16–18 are all straight).
- The northbound bay gets its own phase (phase 4, links 7–11), so Blackfoot's two directions and its bay use three of four phases between them.

**Fix.**
1. Add the four connections above to a `.con.xml` and delete the U-turn ones. Decide with review 5 whether lane 2 of `460544403#0` (the eastbound main edge's own left lane) stays a left.
2. Add a check to `report()`: any link at a signal whose exit edge is the opposite carriageway of its own road, on an edge with no other exit, is a mis-wired bay.
3. Then rewrite the 58 Ave hand plan and add one for 42 Ave. Proposed plans are in section 9.

**Why this ranks first.** Blackfoot, 58 Ave and 42 Ave count sites are the largest block of misses in every run so far, and review 4 showed southbound Blackfoot is really 2,200–2,500 cars/h. Neither junction can be timed properly until its lefts exist.

## 2. How `estimate_timings.py` sizes greens

The log still has "sizing the signal plans from the City turning counts" open. Three faults sit behind it. All three would survive the switch to counts unless fixed.

**a. A shared lane is counted once for each movement that uses it.** `lanes_per_move[mv]` (line 262 on) holds the lanes of one edge-to-edge movement. A single lane carrying left, through and right gives each of the three its own full lane of capacity.

| Approach | Counted flow on the lane(s) | Flow ratio the script sees | Real flow ratio |
|---|---|---|---|
| Manhattan Rd eastbound at Blackfoot, 1 lane | 44 left + 122 through + 732 right | 0.41 | **0.50** |
| 42 Ave eastbound at 39 Ave SE, 1 lane | 898 through + 152 right | 0.50 | **0.58** |
| Flint Rd southbound at Heritage & Bonaventure, 1 lane | 77 + 381 + 268 | 0.21 | **0.40** |
| 42 Ave westbound at Macleod, 1 lane | 260 through + 427 right | 0.24 | **0.38** |

Side streets get too little green, queue back, and the log reads that as a capacity problem on the cross street. **Fix:** in `lp_split` and in the Y calculation, group movements whose lane sets overlap and size the group on its summed flow.

**b. Every phase gets a 14 s minimum, arrows included.** Line 287: `MIN_GREEN + (PED_EXTRA if n_red_edges else 0)`. Some edge is always red, so the pedestrian extra applies to every phase. No pedestrian crosses on a left arrow. The plans have about 50 arrow phases, most at exactly 14 s, plus 3–5 s of yellow each: 17–19 s of a 120–150 s cycle.

Against the turning counts, **25 of the 39 that also have a yielding green are not needed**: the yielding green plus two cars per cycle already covers the left. Examples: Macleod & 46 Ave (32 and 31 lefts/h), Macleod & 50 Ave (90 and 65), Macleod & 99 Ave (59 and 93), Heritage & 79 Ave (11 and 29).

Effect on the best achievable capacity ÷ demand at the tight signals:

| Signal | 14 s minimum everywhere | 6 s on arrows |
|---|---|---|
| Macleod & 42 Ave | 0.89 | 0.99 |
| Blackfoot & 46 Ave / Manhattan | 0.91 | 1.03 |
| Heritage & Bonaventure | 1.01 | 1.28 |
| 42 Ave & 39 Ave SE | 1.00 | 1.12 |

**Fix:** pedestrian extra only on phases where a through movement is green; arrows get 6 s. Drop an arrow phase when its left is under about 60/h and the yielding capacity covers it twice over. Real controllers skip such phases.

**c. Yielding lefts are still rated at a flat 1,400 cars per hour of green** (review 1, finding 6). Across 2,200/h of oncoming Macleod traffic the gap formula gives about 180. The log filed `--gap` as "worse" in round 14b, but that test used invented left-turn volumes. Re-test it with the counts and with fix b. The two changes pull in opposite directions and belong together.

**d. Use the counts directly.** `--flows tmc` (review 4's fix) does not need the helper's matcher to be perfect. Matching by the approach edge's heading and the turn's change of heading, not by compass sector, mapped 84–100% of the volume at 47 of 53 signals. Where a count exists, use it; where none exists, keep the demand's flows.

## 3. Heavy right turns onto Blackfoot southbound from one shared lane

| Junction | Movement | Counted, 4–5 pm | Lanes in the model |
|---|---|---|---|
| Blackfoot & 58 Ave | 58 Ave eastbound, right | **891** | 1, shared with through (link 7, lane 0 of `460544403#0`) |
| Blackfoot & 46 Ave | Manhattan Rd eastbound, right | **732** | 1, shared with through and left (`460544424#0`) |
| Blackfoot & 71 Ave | 71 Ave westbound, right | 452 | 1, shared with the left (`-202727239`) |

- A lane needs about half the cycle as green to pass 891/h. Blackfoot's southbound through (2,205/h on three lanes) needs 41% of it. With yellows, the two do not fit in one cycle: at 58 Ave the best plan leaves the right lane at 1.14 of capacity, and at 46 Ave at 1.07.
- Right on red does not rescue it: the lane they turn into is the one carrying 2,200/h.
- Volumes like these normally have a right-turn lane or a channelised slip with its own lane to merge into.

**Fix.**
1. **Ask review 5 to look at these three corners first.** If the real road has a right-turn lane or slip, add it; this is the largest single capacity item on Blackfoot.
2. Whatever the lanes, give the right turn a green overlap with the phases it does not conflict with. The 58 Ave hand plan already does this in phase 2 (link 7 is `G` with the Blackfoot lefts). Do the same at 46 Ave during a northbound advance phase (section 4).

## 4. Phase layout

netconvert builds one pattern everywhere: main road through with yielding lefts, then both main-road arrows together, then the same for the cross street. Two costs.

**a. Both arrows are timed for the larger left, and the heavy through waits for both.** With a lead phase for the busy direction (its left and its through together, the other direction held), the through keeps running under the arrow.

| Signal | Critical sum, netconvert layout | With a lead phase | Saved |
|---|---|---|---|
| Macleod & 42 Ave | 0.41 + 0.16 + 0.38 + 0.12 = 1.07 | 0.41 + 0.38 = 0.79 | 0.28 |
| Blackfoot & Heritage | 0.22 + 0.21 + 0.16 + 0.19 = 0.78 | 0.33 + 0.16 + 0.19 = 0.68 | 0.10 |

Macleod & 42 Ave is the tightest signal on Macleod in every review. Its southbound left is 296/h; on the current layout southbound through gets 52 s (1,872 cars/h against a count of 2,206). With the lead phase it gets 76 s (2,736).

**b. 19 arrows are blocked by a through car in the same lane.** The left link is `G` while a through link from the same lane is `r`. On the main roads:

| Signal | Approach | Left link |
|---|---|---|
| Macleod & Southland | southbound, `1425971197#0` (a 0 m piece, 5 lanes, all through) | 21 |
| Macleod & 75 Ave | southbound | 13 |
| Macleod & 71 Ave | northbound | 10 |
| Blackfoot & 46 Ave | northbound, `460544426#0` | 7 |

The other 15 are on cross streets (42 Ave at Macleod, at 39 Ave and at Manhattan Rd; 61 Ave at Macleod; 50 Ave at Elbow; Horton and Southport at Southland; and others).

The log calls the shared lanes "as intended" on widened pieces. The arrow on them is not: it serves a car only when a left-turner happens to be first in line. **Fix:** where a left shares its lane, replace the two-arrow phase by a lead phase for that approach (all its links `G`, the opposing approach red). A dozen lines in `estimate_timings.py`: for each arrow phase, if a left's lane has a through link, turn that approach's through links to `G` and the opposing left to `r`.

**c. Blackfoot & 71 Ave hand plan: correct, with one caveat.** Phase 2 (`rrr rrrr GGGGG G`) is a southbound lead of exactly this kind, so the shared lane 4 does not block. The caveat is the lanes: the stop-line edge `495775866` is 2 m long with **five** southbound through lanes, where OSM has four lanes tagged `left|none|none|none`. With three real through lanes, southbound through is 2,452/h at a flow ratio of 0.45 and the plan still fits (0.45 + 0.29 for 71 Ave = 0.74).

## 5. Coordination

**a. Blackfoot has none.** Seven signals from 42 Ave to Heritage, all on a 120 s cycle with offset 0, so every southbound green starts at the same instant. The junctions are 460–1,000 m apart (24–52 s at 70 km/h). Southbound Blackfoot carries more than southbound Macleod at 4–5 pm.

**b. The wave is opt-in and single-road.** `--coordinate` takes one `Road:direction`. No script or document passes it; the `Run:` line in the docstring does not mention it. A plain `estimate_timings.py` rerun writes offset 0 everywhere and puts the Macleod signals back on mixed cycles. The current file has the wave, so the last run used the flag by hand.

**Fix:** make `--coordinate "Macleod:S,Blackfoot:S"` the default, accept a list, and take a speed per road (40 km/h on Macleod as tested; start at 60 on Blackfoot). Put Blackfoot on the same 150 s cycle, since 58 Ave needs it.

**c. What the Macleod wave costs northbound.** The offsets are right for southbound (each green starts within 1 s of a 40 km/h platoon). Northbound, a platoon leaving at the start of green arrives in red at 5 of 15 links and waits 35–93 s: at 42 Ave, 58 Ave, Glenmore, 71 Ave and 75 Ave. That is about six extra minutes end to end (at 50 km/h between signals). It is the normal price of a one-way wave, but northbound Macleod sites and the hold-out travel time will show it, and it should not be mistaken for a network fault.

**d. Off-corridor cycles.** `C_MIN` is 120 s. 45 of the 53 counted signals would serve their counts on a **90 s** cycle with 20% or more to spare. A 120 s cycle on a one-lane side street doubles the queue that builds in each red (42 Ave eastbound at 39 Ave SE: 1,050/h, about 29 cars per red, on a street with short blocks). Round 14a tested shorter cycle ranges on the old demand for all signals together. Re-test with the wave signals held at 150 s and the rest free to drop to Webster's value with a 60 s floor.

## 6. Signals that stop one stream for nothing

| Signal | What it controls | Red per cycle |
|---|---|---|
| `4588754037` | Macleod northbound at the Chinook tunnel, 4 lanes, no crossing stream. 120 s cycle inside the 150 s wave | 4 s yellow + 5 s red |
| `485359333` | One Glenmore ramp edge at Elbow Drive (Elbow itself is not at this node) | 3 s + 5 s |
| `GS_767282626` | Fairmount Drive, both directions, nothing crossing | 5 s + 5 s |

Review 3 raised the first one; it is still there. Each costs its road 7–8% of capacity and breaks platoons. **Fix:** when a plan has one green phase and no link is red in it, write a single permanent green phase.

## 7. Earlier findings that are still open

- **No all-red** (review 1). All 74 plans go from yellow straight to the next green. The docstring still says 2 s.
- **Yellows.** netconvert's are 3–6 s by speed. `hand_phases()` uses a flat 4 s, on Blackfoot at 70–80 km/h where netconvert gave 5. Take the yellow from the netconvert program being replaced.
- **Fixed time against actuated** (review 1). My view after reading the plans:
  - Keep the coordinated corridors fixed-time. At saturation a coordinated actuated signal runs its maximums, which is a fixed plan.
  - The cheap realism gain is on the arrows and side streets: fix 2b gets most of it without changing controller type.
  - If SUMO's `actuated` is tested, do it on the off-corridor signals only (`type="actuated"`, `minDur` 5 on arrows, `maxDur` at the designed green, `max-gap` 3 s). It lets the cycle float, so on a corridor it destroys the offsets unless `coordinated` with `earliestEnd`/`latestEnd` is set per phase.
- **Glenmore & Macleod.** The hand phases match the 18 links and the two ramp lefts are correctly separate. The counts fit: a flow ratio sum of about 0.82 on four phases. The current greens (51 / 14 / 55 / 14) come from the old demand and give the eastbound ramp 14 s for 523 cars/h. See section 9.
- **Stale plans.** The whole timing file was sized from the old demand, which barely uses the rebuilt junctions (Blackfoot & 42 Ave got four equal 24 s phases because no flow was found). Regenerate before any run.

## 8. Checked and found fine

- **No conflicting greens.** For every pair of links that netconvert marks as foes and that come from different edges, I checked every phase of all 74 plans. No pair is `G` together. This covers the three hand plans.
- **Every controlled link gets a green** in all 74 plans, and every plan's state length matches its link count.
- **Right turn on red.** 343 link pairs have an `s` right facing a `G` movement; SUMO treats `s` as stop-then-yield, which is the Alberta rule. Only right-turn links get `s`.
- **Wave arithmetic.** SUMO delays a program by a positive offset, and the script's `offset = travel time − green start` matches that. 17 Macleod signals share a 150 s cycle.
- **Design hour.** Now 4–5 pm. For scale: at the Blackfoot junctions the 5–6 pm counts are 0.80–0.84 of 4–5 pm, so the old default under-timed Blackfoot most.

## 9. Proposed timings for the five worst signals

Built from the 4–5 pm turning counts. 150 s cycle, 1,800 cars per hour of green per lane, yellows as the model has them, no all-red. "Use" is counted flow ÷ capacity for the tightest movement in the phase.

**1. Blackfoot & 58 Ave** (count 2025). After the bays are rewired (finding 1):

| Phase | Movements | Green | Use |
|---|---|---|---|
| A | Blackfoot through, both ways | 71 s | southbound 2,205 / 2,556 = 0.86 |
| B | Blackfoot lefts (232 on 2 lanes, 117 on 1) + eastbound right | 11 s | 0.89 |
| C | 58 Ave dual lefts (611 westbound, 266 eastbound) | 29 s | 0.88 |
| D | 58 Ave through, both ways + eastbound right | 23 s | 0.85 |

Four 4 s yellows. The eastbound right (891/h) has 34 s here and cannot be served; see finding 3. On the network as it is today, drop phase 4 and run 73 / 12 / 53.

**2. Macleod & 42 Ave** (count 2022; `cluster_1412036289_…`, 14 links; keep its wave offset):

| Phase | State | Green | Use |
|---|---|---|---|
| A, southbound lead | `GGGGsrrrrrrsrr` | 22 s | southbound left 296 / 453 with its yielding share = 0.65 |
| B, Macleod both ways | `GGGgsrrGGGgsrr` | 50 s | southbound through 2,206 / 2,736 = 0.81 (green in A and B, 76 s) |
| C, 42 Ave both ways | `rrrrGGgrrrrGGg` | 66 s | westbound through + right 687 / 792 = 0.87 |

Three 4 s yellows; between A and B only link 3 goes yellow. The westbound left arrow (phase 4 today, 27 s) is dropped: 217 lefts/h face 137 oncoming.

**3. Blackfoot & 46 Ave / Manhattan Rd** (count 2025; 16 links):

| Phase | State | Green | Use |
|---|---|---|---|
| A, northbound lead | `srrGGGGGsrrsrrrr` | 10 s | northbound left 226 |
| B, Blackfoot both ways | `srrGGGGgsrrGGGGg` | 55 s | southbound 1,818 / 1,980 = 0.92 |
| C, 46 Ave and Manhattan Rd | `GGgsrrrrGGgsrrrr` | 70 s | Manhattan eastbound 898 / 840 = **1.07** |

Three 5 s yellows. Over capacity until the eastbound right has its own lane (finding 3); with one, 10 / 75 / 50.

**4. Blackfoot & 42 Ave** (count 2022). After rewiring:

| Phase | Movements | Green | Use |
|---|---|---|---|
| A | Blackfoot through, both ways | 70 s | southbound 1,019 / 2,520 = 0.40 |
| B | Blackfoot dual lefts (136, 62) | 8 s | 0.71 |
| C | 42 Ave westbound, all (411 left, 210 through) | 30 s | 0.58 |
| D | 42 Ave eastbound, all (304 left, 157 through) | 22 s | 0.58 |

Four 5 s yellows, not 6. This junction has room to spare; the long A phase is there for the Blackfoot wave. As wired today: 64 / 26 / 22 / 14 with netconvert's phases.

**5. Blackfoot & Heritage** (count 2026; `joinedS_4315021820_…`, 20 links):

| Phase | State | Green | Use |
|---|---|---|---|
| A, Blackfoot lefts | `rrGGrrrrrrrGrrrrrrrG` (today's phase 2) | 21 s | northbound left 203 / 252 = 0.81 |
| B, southbound lead + right slip | `GGrrrrrrrrrrrrrrGGGG` (new) | 17 s | southbound left 375 / 456 = 0.82 (A and B) |
| C, Blackfoot through | `rrGGrrrrGGGrrrrrGGGr` (today's phase 1) | 20 s | southbound 1,167 / 1,512 = 0.77 (B and C) |
| D, Heritage eastbound + right slip | `GGrrrrrrrrrrGGGGrrrr` (today's phase 3) | 30 s | eastbound through 581 / 720 = 0.81 |
| E, Heritage westbound | `rrGGGGGGrrrrrrrrrrrr` (today's phase 4) | 37 s | westbound through 678 / 888 = 0.76 |

Five 5 s yellows. Only B is a new state; it has no conflict in the junction's foe table. Heritage stays split: its two dual lefts (links 6–7 and 14–15) are foes, so they cannot share a phase. Today's layout tops out at 0.90.

**Also, Glenmore & Macleod** (count 2026, hand phases as they are): 58 / 16 / 30 / 30. Southbound through 1,761 / 2,088 = 0.84; each ramp left about 530 / 720 = 0.75; northbound left 294 / 315 with its yielding share.

## Suggested order

1. **Rewire the four bays** at Blackfoot & 58 Ave and & 42 Ave, then redo both hand plans (finding 1). No Blackfoot result means much before this.
2. **Fix the three sizing faults** and switch to the turning counts (finding 2). An afternoon in `estimate_timings.py`, no simulation.
3. **Get review 5's answer on the three right-turn corners** (finding 3).
4. **Lead phases** where a left shares its lane, and at Macleod & 42 Ave (finding 4).
5. **Coordinate Blackfoot and make the wave the default** (finding 5); remove the three pointless reds (finding 6).
6. Then regenerate the plans and run.
