# Independent review 24 of the Macleod model: what r25 changed, and the signals against today's demand

Written against main at `4ec0fc4` (r25, `departLane="best"` except on motorway and trunk starts, 63% GEH<5).

## What I had, and what I did

- **Runs, read-only:** the five `r25_bestlocal` seeds against the five `r23_join5` seeds. Edge flows, delay and teleports are 5-seed means for 4 to 5 pm. Lane data, trip records, driven routes and the log exist for seed 1 only, so lane-level numbers are seed 1.
- **Network and signals:** the r26 base copies in `runs/variants/` (`net_r26base`, `timings_r26base`). The signal file is the one committed at `22615ff`; its hash matches the lock.
- **Counts:** the 73 count sites, and the City turning counts matched with `tmc_turns.match()`.
- **Earlier work:** reviews 1 to 23 and the calibration log. I read 19, 22 and 23 and the signal sections of 2, 6, 8, 10, 12, 13 and 15 in full, and the findings lists of the rest.
- **Nothing was simulated.** No file in main's checkout was written.
- **Delay** below is SUMO's `timeLoss`, in car-hours for the hour. **Lane strings** run kerb to median.

## Summary, ranked

| # | Finding | Size | Kind |
|---|---|---|---|
| 1 | **"best" is switched on at 57 multi-lane starts that do not need it; only 6 starts do.** Where every lane already leads to the car's next road, "best" still stacks the cars into one or two lanes. The 58 Ave westbound double left at Blackfoot lost a fifth of its capacity and now holds a backlog in every seed | 83 to 103 cars never get in there (0 before), and the cars that do get in wait 124 car-hours longer outside (seed 1). Two more entrances are set up to fail when their demand is raised | Fresh regression |
| 2 | **42 Ave westbound lost 56 to 60 cars an hour at three count sites, in every seed.** Its left turn onto Macleod has no arrow. The eastbound cars it yields to rose from 89 to 128 an hour when the Elbow north entrance opened up, and the plan asks for 344 | 42AVS2 B and 42AVS2A B went from GEH 1.1 and 1.0 to 2.9 and 3.0. About 60 more cars lost and both fail. Delay on the approach 30 to 40 car-hours | Fresh regression; signal |
| 3 | **A re-estimate of the signals from r25's own demand changes nothing.** r25's demand has the same routes as r23's, car for car; only the start lane differs. The estimator reads routes. So the plan it would write is the file already in use | – | Method |
| 4 | **Signals, ranked.** At seven of the ten worst the green matches the plan and the plan, or a lane, is the problem. Three can be helped by a signal change today: 42 Ave at Macleod, the south signal of the Elbow group, and Blackfoot & 58 Ave | Table in section 4 | Signals |
| 5 | **The south signal of the Elbow group gives Elbow northbound 36 s and the two loop legs 102 s.** The loop legs are sized for 1,154 planned cars and pass 647. Elbow northbound is full at about 600 an hour against 665 asked | ELBOW4 B misses by about 5 cars an hour and passes 1 seed of 5 | Signal |

**What r25 did not break:** no count site newly fails in every seed, the motorway and trunk entrances are unchanged to the car, and total delay is flat (1,594 to 1,587 car-hours).

---

## 1. Site by site: r25 against r23

Sites passing per seed: 43, 42, 44, 43, 43 before; 46, 46, 45, 47, 46 after.

**Gained (all from the Elbow north entrance letting in 363 cars an hour, not 151):**

| Site | Count | r23 | r25 | Seeds passing |
|---|---|---|---|---|
| ELBOW5 B | 1,568 | 1,135 | 1,397 | 0 → 5 |
| ELBOW6 B | 1,425 | 1,159 | 1,407 | 0 → 5 |
| GLENMORE7 B | 3,587 | 3,266 | 3,315 | 0 → 5 |
| MACLEOD13A N | 1,561 | 1,796 | 1,793 | 0 → 1 (chance; the flow did not move) |

ELBOW3 B and ELBOW4 A rose from about 150 to 362 and still fail (counts 867 and 1,625).

**Lost ground:**

| Site | Count | r23 | r25 | GEH | Seeds passing | Cause |
|---|---|---|---|---|---|---|
| 42AVS2 B | 1,122 | 1,087 | 1,027 | 1.1 → 2.9 | 5 → 5 | Section 3 |
| 42AVS2A B | 935 | 904 | 846 | 1.0 → 3.0 | 5 → 5 | Section 3 |
| 42AVS2B B | 940 | 468 | 412 | 17.8 → 20.3 | 0 → 0 | Section 3 |
| MACLEOD17 N | 1,900 | 1,735 | 1,684 | 3.9 → 5.1 | 3 → 3 | One seed; see below |
| MACLEOD15 N | 1,606 | 1,628 | 1,574 | 0.5 → 0.8 | 5 → 5 | Follows MACLEOD17 N |
| BLACKF4 A, BLACKF5 A | 1,410, 1,227 | 1,381, 1,148 | 1,346, 1,116 | 0.8 → 1.7, 2.3 → 3.3 | 5 → 5 | 35 cars an hour leave Blackfoot northbound one exit earlier; route choice |
| ELBOW4 B | 1,105 | 941 | 940 | 5.1 → 5.2 | 2 → 1 | Section 5; the flow did not move |

- **MACLEOD17 N is a coin flip, not a regression.** By seed: 1,533, 1,642, 1,814, 1,793, 1,892 before; 1,590, 1,735, **1,452**, 1,771, 1,871 after. Four seeds moved by −22 to +93; seed 3 fell by 362. The northbound left queue at Southland either spreads over two through lanes or it does not (review 19, section 3). The mean GEH crossing 5 is one seed.
- **Where delay moved** (5-seed means, car-hours, 4 to 5 pm):

| Place | r23 | r25 |
|---|---|---|
| Elbow north entrance and the two pieces after it | 63 | 30 |
| Southland Drive SE entrance `1551216239#0` | 12.2 | 4.0 |
| Macleod northbound into Southland (`463423027#1` to `1269875223`) | 48 | 59 (mostly seed 3) |
| 42 Ave westbound, 1 Street SE back to 39 Ave SE | 30 | 40 |
| 39 Ave SE westbound into Macleod | 11.7 | 19.1 |
| Macleod northbound into Glenmore | 26 | 35 |
| 58 Ave westbound double left at Blackfoot `478994853#0` | 6.5 | 9.7, plus the wait outside (section 2) |

- **Teleports, per run:** 163 → 109. Wrong-lane 42 → 17, jam 68 → 44, yield 33 → 27. The two places r25 aimed at are clean: Elbow north 15 → 0 and Southland Drive SE 12 → 0, in every seed.
- **What is left is one queue.** In seed 1, about 70 of the 103 teleports are at Macleod & Southland and at 94 Ave behind it, as before (wrong-lane 16 at the Southland stop bar in both runs). 12 of 17 collisions are still on 39 Ave SE (`-254096346#4`).
- **Motorway and trunk entrances, where "best" was not applied.** Glenmore east `217100822`: 8,608 cars started in both runs, none waiting, 1 s mean delay, lanes used 1,493 / 1,509 / 1,519. Glenmore west, the ramp `9608497` and ramp `1570331000` are the same to the car. Motorway delay is 44 car-hours in both. r24's 717 waiting did not come back.

---

## 2. "best" stacks cars in one lane where no lane was wrong

### 2a. How many starts needed it

For each car I checked whether every lane of its first edge connects to its second edge.

| Start edges | Cars (4 hours) | What "best" does |
|---|---|---|
| One lane | 29,905 | Nothing |
| Several lanes, at least one does not lead to the next edge | 7,823 | What review 22 wanted |
| Several lanes, all lead to the next edge | 39,613 | Picks the lane with the longest run ahead, and puts everyone there |

The 7,823 are almost all on five edges: Elbow north `465120934#0`, the Elbow link `39596528#0`, Southland Drive SE `1551216239#0`, 46 Ave SE `460544417#0` and 61 Ave SW `1271955342#1`. These are review 22's list. r25's gains (the Elbow sites and the teleports) come from the first three.

### 2b. What it does at the other 57 starts

Cars started per lane, seed 1, 4 to 5 pm:

| Entrance | Lanes | r23 | r25 | Effect |
|---|---|---|---|---|
| 58 Ave WB double left at Blackfoot `478994853#0`, 46 m | 2, both left | 193 / 189 | 347 / 24 | **Backlog, below** |
| Southland Drive SW (west end) `1340646383` | 2 | 580 / 106 | 0 / 660 | 26 never in, in 2 seeds of 5 |
| Southland Drive SE `1551216239#0` | `rs` / `s` / `l` | 350 / 249 / 12 | 6 / 605 / 0 | Fine at 611; see 2d |
| Macleod north entrance `204201284#0` | 4 | 852 / 693 / 409 / 697 | 995 / 774 / 882 / 0 | A lane unused; no delay yet |
| Macleod south entrance `198487391#0` | 4 | 561 / 438 / 302 / 321 | 904 / 410 / 260 / 48 | 56% in the kerb lane; no delay yet |
| Blackfoot north entrance `200876378#0` | 3 | 500 / 445 / 443 | 804 / 584 / 0 | A lane unused; no delay yet |
| Blackfoot south entrance `459820282` | 3 | 250 / 121 / 92 | 93 / 45 / 325 | No delay |

### 2c. The 58 Ave double left

- Both lanes turn left onto Blackfoot southbound, into two different lanes. One of those runs further along the cars' routes, so "best" starts 94% of the cars in lane 0. Lane 1 only gets cars that change into it while queueing.
- The signal gives this turn 18 s of 150. On two lanes that passed up to 115 cars a quarter hour in r23, which was all that were asked. In r25 it passes 89 to 95: lane 0 about 58, lane 1 about 33.
- The plan asks 453 cars in the first hour and 382 in the second.

| Two hours, by seed | r23 | r25 |
|---|---|---|
| Cars that got in | 835, 835, 835, 835, 835 | 739, 742, 732, 737, 752 |
| Mean wait outside, seed 1 | 8 s | 612 s |

- No count site moves: 382 an hour got in before and about 373 do now. It shows as 96 of the 1,444 cars waiting at 5 pm in seed 1, and as the one entrance where waiting outside rose by more than a few car-hours.
- The City counted **611** on this turn (Sept 2025). The 18 s green is sized for the plan's 382.

### 2d. Two entrances that will fail when their demand is corrected

- **Southland Drive SE.** With "best", 605 of 611 cars use one of the two through lanes. That lane has 50 s of 120, room for about 750 to 850. The count there is 1,230 through, 358 left and 124 right (SOUTHL8 B: 1,697). Review 23 called "best" the fix for this entrance. It is the fix for the left-only lane and a cap on the through lanes.
- **Southland Drive SW.** Every car starts in lane 1. In r23 they started in lane 0 and changed over on the 148 m piece. When the queue ahead reaches the entrance, cars now wait outside. It happened in seeds 1 and 4.

### Fix (one arm)

In `best_lanes()`, write `best` only when some lane of the route's first edge has no connection to its second edge; otherwise leave `free`. Motorway and trunk starts stay `free` as now. About 15 lines, using the network the function already receives.

- **Result:** 7,823 cars on `best`, the rest `free`.
- **Expect:** the same score as r25 to within a site; cars never in at `478994853#0` back to 0; total waiting at 5 pm about 1,340; wrong-lane teleports unchanged at about 17 a run.
- **Judge it on:** cars started at `478994853#0` over two hours (835 is all of them), the lane split at `1551216239#0` (both through lanes used, lane 2 still empty), and Elbow north still admitting about 700 in two hours.
- **If Elbow north falls back:** then some of its gain came from the look-ahead and not from avoiding the U-turn lane. Keep `best` at that one edge and rerun.

---

## 3. 42 Ave westbound: the left onto Macleod is starving

**What the run shows.** 42 Ave westbound at Macleod (`198384138#0`) is `rs | s | l`. The left lane is the queue. Seed 1 lane data and 5-seed flows:

| | r23 | r25 |
|---|---|---|
| Left onto Macleod southbound, served | 356 | 305 |
| 5-seed flow on the approach | 395 (374 to 409) | 342 (332 to 352) |
| The two through lanes together | 40 | 36 |
| Eastbound through from the west leg `460895709#0` (5 seeds) | 89 | 128 |
| Delay, 1 Street SE back to 39 Ave SE | 30 car-hours | 40 car-hours |

- The queue runs 280 m from Macleod: through the signal at 1 Street SE (`GS_31364863`, where 42 Ave has 129 s of 150 and still moves at 3 to 5 km/h), and back to the signal at 39 Ave SE. That is the queue the jam map draws on 42 Ave. Cars on it lose 339 s each.
- The three westbound count sites sit in it: 42AVS2 B, 42AVS2A B and 42AVS2B B, each down 56 to 60 cars an hour in all five seeds.

**Why.**

- The 42 Ave phase is 40 s and the westbound left has no arrow (`rrrrrGGggrrrrrGGg`). It turns only in gaps in the eastbound through traffic.
- That traffic is the Lansdowne detour from the Elbow north entrance (reviews 14 and 16). r25 let more of it in: 89 → 128 an hour. Each extra eastbound car cost more than one left turn.
- The plan has **344** eastbound through here. Each step that opens Elbow north further sends more of them, and the westbound left falls again. At about 60 fewer, 42AVS2 B and 42AVS2A B fail (GEH 5 is at about 960 and 790).
- The counts say the opposite of the plan on both sides: eastbound through 114 (plan 344), westbound left 217 (plan 403), westbound through 260 and right 427 (plan 41 and 0).

Review 19 listed this left among "five that still fail" and proposed an arrow. It has not been done, and it is now costing cars at passing sites.

### Fix (one arm)

In `HAND_PHASES` for `cluster_1412036289_1412036319`, put a westbound lead before the shared 42 Ave phase:

```python
        {"198384138#0": "*"},                                  # WB lead: left arrow with WB through and right
        {"198384138#0": "sr~l", "460895709#0": "sr~l"},
```

- **Do not let the estimator size it on the plan.** The plan has 403 lefts and 344 eastbound through, and the counts have 217 and 114. Sized on the plan, the two 42 Ave phases take about 12 s from Macleod and leave southbound through at about 0.98 of its green.
- **So make the test file by hand.** Build once with the lead to get the state strings, then in a copy set: westbound lead 26 s, shared 42 Ave phase 14 s, Macleod's 84 s down to 80 s (room for about 2,800 against 2,460 served). Run it with `-t`.
- **Expect:** westbound left served 305 → about 380; the three westbound sites back near their r23 flows; delay on `-127619018#5` from 16.5 to under 8 car-hours.
- **The cost:** eastbound through gets 14 s, room for about 145 cars an hour. It carries 128 today, the count is 114, and the plan wants 344. The Lansdowne detour cars will queue there instead. 42AVS2 A, 2A A and 2B A (all failing, all fed by that detour) may lose a little.
- **Judge it on:** the three westbound sites, MACLEOD13 S and 13A S not falling in any seed, and the eastbound queue on `460895709#0`.
- **Order:** if the helper's `--no-cut-through` arm is adopted first, the eastbound stream drops and this arm matters less. Run it against whichever demand is current.

---

## 4. The signals against r25's demand

### 4a. A re-estimate from r25's demand is the same file

- `demand_bestlocal.rou.xml` and the r26 base demand are identical once `departLane` is removed (same hash). r23's demand differs from them only in that attribute: `best_lanes()` changes nothing else.
- `estimate_timings.py` sizes every green from the routes of cars leaving 4 to 5 pm (`movement_flows()`). It never reads the start lane.
- The committed plan's hash is the one in the lock, written from the same routes.

So "the signals are sized for an older demand" is true of the cars that arrive, and not of the plan. What changed between r23 and r25 is how many planned cars get in (1,856 → 1,405 waiting). Re-running the estimator will not move one second. A signal change has to come from a hand phase, from counts, or from a different demand.

### 4b. Does the green fit the plan?

Mostly yes, as it must: the LP balances each signal on the plan.

- 204 signal approaches carry 100 cars an hour or more. 179 cost under 60 s a car. 13 cost over 120 s.
- Of 250 arrow-or-through movements, 124 use under 40% of their green.
- The movements at or over their green on the plan are left turns with 6 to 14 s arrows (Macleod at Glenmore, Southland, 58 Ave and Heritage), the two Glenmore off-ramp lefts (732 and 894 planned on room for 672 and 840), and Blackfoot at 58 Ave and at Heritage (0.95 to 1.0).
- Against the City's turning counts, the run is no closer than the plan: of 510 counted movements of 50 cars an hour or more, 109 are within GEH 5 on the plan, 103 in r23 and 111 in r25.

### 4c. The ranking

Delay is the 5-seed mean on each approach plus the queue behind it (pieces under 15 km/h), in car-hours. A queue that runs back through another signal is counted at both, so the column does not add up to the model's total of 1,587.

| # | Signal | Delay r23 → r25 | Worst approach in r25 | Which phase starves | Would a re-estimate help? |
|---|---|---|---|---|---|
| 1 | Macleod & Southland, with the queue through 94 Ave and 90 Ave | 262 → 282 | Southbound: 1,664 served of 2,586 planned, 342 s a car, queue 675 m through two signals | Northbound left: 10 s arrow, 270 served, plan 406, count 290; its queue is 320 m and takes two through lanes. 94 Ave westbound left: 16 served of 296, only by teleport | No. The plan's turns are 2 to 5 times the counts (review 14). Demand first, then review 19's hand phases |
| 2 | Glenmore & Macleod | 77 → 88 | Northbound: 166 s a car, queue 234 m | Northbound left: 14 s arrow, 241 of 294 | No. Every critical movement is at 0.9 to 1.1 of its green on the plan; the ramp lefts are planned 35% and 71% over the count. Needs the junction's counted turns as demand targets |
| 3 | Macleod & 39 Ave | 47 → 52 | 39 Ave SE westbound: 571 on room for 620, 121 s a car, queue 294 m across Burnsland Road | The one shared lane; its left is 198 against a plan of 126 | No. 555 planned against a count of 204 (review 22, section 4) |
| 4 | Elbow group, south signal | 57 → 50 | Elbow northbound: 592 of 665, 116 s a car | Elbow northbound, 36 s | **Yes, by hand** (section 5) |
| 5 | Southland & Bonaventure | 48 → 49 | Bonaventure northbound: **831 served, 528 planned**, 124 s a car, queue 255 m | Bonaventure's 52 s, sized for 528 | No. The extra 300 are cars going round the Macleod queue; they then turn left at Macleod (762 served, plan 471, count 319). A symptom of signal 1 |
| 6 | Blackfoot & Heritage | 43 → 43 | Southbound 36 s a car; the eastbound slip 62 s | None. Tight on every phase, nothing spills | No. Plan and counts differ widely here (westbound through: count 581, plan 0), but the signal serves the plan |
| 7 | 42 Ave at Macleod (the queue shows at 1 Street SE) | 32 → 41 | 42 Ave westbound: 339 s a car, queue 280 m through one signal to the next | Westbound left, no arrow | **Yes, by hand** (section 3) |
| 8 | Elbow & 50 Ave | 39 → 39 | Elbow northbound: 978 of 1,100, queue 291 m | None: a lane fault (review 23, section 1; r26 is testing it) | No |
| 9 | Elbow group, north signal | 72 → 36 | Elbow southbound: 362 of 867 | The loop, not the signal (review 22, section 1) | No |
| 10 | Blackfoot & 58 Ave | 29 → 33 | 58 Ave westbound double left: 94 s a car, plus the wait outside | The double left: 18 s, at 0.99 of its green on the plan | **Yes**: the count is 611 against a plan of 382. With section 2's fix it clears today's demand; it needs about 27 s for the count |

Below these, no signal holds over 31 car-hours, and none has a queue that reaches the junction behind it.

**Queues that reach an upstream junction in r25:** Macleod southbound from Southland (through 94 Ave and 90 Ave), 42 Ave westbound from Macleod (through 1 Street SE to 39 Ave SE), the Elbow loop legs (back into the north signal), and 39 Ave SE (across Burnsland Road, the collision site). Nothing new against r23 except that the 42 Ave queue is longer.

---

## 5. Elbow group, south signal: green for cars that are not there

Signal `cluster_12289004583_…`, 150 s: Elbow northbound 36 s, loop leg `464891514#0` 45 s, loop leg `39596528#1` 57 s.

| Approach | Green | Planned | Served, r25 | State |
|---|---|---|---|---|
| Elbow northbound `254243189#10` | 36 s | 665 | 592 | Full: 139 to 160 cars every quarter hour while 163 to 202 arrive on the piece behind. 19 car-hours |
| Loop leg `39596528#1` | 57 s | 648 | 480 | 410 of them start on the 2.4 m link |
| Loop leg `464891514#0` | 45 s | 506 | 167 | Fed by one lane of the loop |

- This is review 19's section 2c with r25's numbers. The loop legs still hold 102 s for 1,154 planned cars, and 647 come.
- ELBOW4 B is the next piece north: 940 served, plan 974, count 1,105. It passes at about 945. It passed 2 seeds in r23 and 1 in r25.

### Fix (one arm)

A copy of the signal file with this one signal changed to 48 / 33 / 57 s (12 s from `464891514#0` to Elbow northbound), run with `-t`.

- **Expect:** Elbow northbound 592 → about 660; ELBOW4 B to about 1,000 and passing in most seeds (+1 site); `464891514#0` unchanged at about 170, since 33 s still has room for about 370.
- **Judge it on:** ELBOW4 B by seed, and cars waiting at the Elbow north entrance not rising.
- **It is a stopgap.** When the helper's Elbow arm (`--no-short-starts --no-cut-through`) is adopted, the estimator will size this signal correctly unaided. Drop this arm then.

---

## Checked and found fine

- **Motorway and trunk entrances:** no new waiting, no change in lane use, no new teleports on Glenmore (section 1).
- **No site fails in every seed that passed before.** The only site with fewer passing seeds is ELBOW4 B (2 → 1), on an unchanged flow.
- **Macleod southbound sites** (13 S to 15 S): within 36 cars of r23, all still passing 5 of 5.
- **Collisions:** 16 to 22 a run before, 17 to 24 after. Emergency braking unchanged.
- **Total delay by road class:** Macleod +7 car-hours, the secondary roads −23, everything else within 4.
- **The 39 Ave SE delay rise** (11.7 → 19.1 car-hours) is in all five seeds, on an unchanged flow of about 575. The approach runs at 0.92 of its green, so a few more arrivals early in the hour leave a queue that never clears. No lane or start-lane cause found.

## The five most valuable next actions

Each is one change, 5 seeds, against r25 or whatever has been adopted since.

1. **`best` only where a lane does not lead on** (section 2). Target: `478994853#0` back to 835 cars in two hours, score not below r25.
2. **Westbound lead at Macleod & 42 Ave, hand-timed** (section 3). Target: the three 42 Ave westbound sites back near r23's flows.
3. **Elbow south signal, 48 / 33 / 57** (section 5). Target: ELBOW4 B passing. Skip if the helper's Elbow arm lands first.
4. **Blackfoot & 58 Ave double left:** give the estimator the counted 611 for that one movement (review 19's "larger of plan and count", for one turn). Target: 94 s a car to under 60. Run after action 1.
5. **Do not spend a run on re-estimating the signals from r25's demand** (section 4a). For signals 1, 2, 3 and 5 in the ranking, the next step is the helper's turn targets: Southland (already running), then Glenmore & Macleod and the 39 Ave right turn.

## Not checked

- Nothing was simulated. Every "expect" is from lane data, the plan and capacity arithmetic.
- Lane use, waiting outside by entrance and turn-by-turn flows are seed 1. Edge flows and delay are all five seeds.
- Whether r25's gain at Elbow north needs the look-ahead part of "best" (section 2's fallback).
- SUMO 1.29 also accepts `departLane="best_prob"`. I did not look at what it does; it may be a simpler way to spread cars over equally good lanes.
- The r26 arms and the helper's demand arms were running while I worked. I read none of their results.
- Why 35 cars an hour leave Blackfoot northbound one exit earlier in r25.
- Yellow and all-red times, offsets and the green waves (reviews 13 and 19 cover them; nothing in r25 touches them).
- The scripts for this review are in the session scratch folder `r24` (a temp folder; copy them if they should be kept).
