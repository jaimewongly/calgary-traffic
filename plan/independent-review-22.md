# Independent review 22 of the Macleod model: demand, route choice and the cars that never get in

Written against main at `b4765ee` (the five-node 75 Ave join, 59% GEH<5).

## What I had, and what I did

- Read reviews 1 to 21 and the calibration log.
- Used only existing outputs: the five `r23_join5` runs (trip records, lane data and the log of seed 1; totals of seeds 2 to 5), the demand file those runs used, the committed refit demand `variants/demand_r17e_fix43.rou.xml`, the count sites and the CalTRACS turning counts.
- No SUMO runs. Small Python checks only.
- Seed 1 detail stands for all seeds where I say "the run". Its 1,909 waiting cars at 5 pm are the 1,560 + 349 in the brief; the other seeds have 1,759 to 1,902.

## Summary, ranked

| # | Finding | Size |
|---|---|---|
| 1 | The Elbow north backlog is not too much demand at the boundary. The entrance asks for 867 cars/h, the count there. 138/h get in, because the plan still sends them round a one-lane loop that a made-up source of 413 cars/h is also using. | 1,560 of 1,909 waiting cars; 6 to 9 failing sites sit behind it |
| 2 | The Adams Crescent backlog is the Southland left-turn queue. Cars leave 94 Ave at the teleport rate only (one per 5 minutes) once that queue reaches 94 Ave. The 278 cars/h asked of a residential crescent are also not real. | 349 waiting cars; MACLEOD16 S and 17 S |
| 3 | `departLane="free"` puts 1,179 cars on a lane that does not lead where they are going. One entrance lane (Southland Drive SE) is blocked for the whole run by this, in every run since r17. | 23 of 43 wrong-lane teleports |
| 4 | The 39 Ave SE crashes are caused by demand, on a geometry that cannot hold a queue. The plan sends 555 cars/h up that approach; the City counted 204. The refit demand keeps this. | 11 of 16 collisions |
| 5 | Route choice in the simulation is the plan: 2.9% of cars change route. The late-merge setting does not skew it. The plan itself is thin: 1,366 of 1,403 origin-destination pairs have one route, and a few pairs are implausible. | Ceiling: the plan passes 56 of 73 sites on paper |

Findings 1 and 2 were diagnosed in reviews 12, 14 and 15, and the fixes are in `build_demand.py` behind flags. **Main's scored model still runs the old trip plan.** That is the main point of this review: the 59% is carried by a demand whose two worst faults are known, coded and switched off.

---

## 1. Elbow north: 867 asked, 138 served

### 1a. The demand at the boundary is right

| Source | Southbound into the model, 4 to 5 pm |
|---|---|
| Count site ELBOW3 B (2019 daily count, 60% split) | 867 |
| Turning count, Elbow & Sifton, Sept 2026 (through 696 + right 74) | 770 |
| Plan, entrance `465120934#0` | 867 |
| Simulated | 151 |

GEH between 867 and 770 is 3.4. The entrance is not over-asked.

### 1b. The entrance is not the limit either

- The entry piece has 3 lanes over 81 m at 40 km/h. Its signal (`GS_29546224`) gives Elbow southbound 95 s of 120 on two lanes, room for about 2,800 cars/h.
- From 3:15 pm on it admits 19 to 37 cars per quarter hour, against 197 to 219 asked. A car due at 3:15 waits a median of 67 minutes; nobody due after 3:30 gets in at all.
- Lanes 0 and 1 stand at 0 km/h, 56 to 61% occupied. The queue starts downstream.

### 1c. Where the queue starts

All 1,650 Elbow north cars (two hours) take the same first three pieces. Then:

| Piece | Lanes | Plan, 4 to 5 pm | Passed, 4 to 5 pm | State |
|---|---|---|---|---|
| Elbow straight on, `-464891516#2` | 2 | 140 | 16 | empty; 36 s green of 150 |
| The loop, `464891509#2` | 1 used | 741 | 144 | 59% occupied, 1 km/h |
| Loop exit to Lansdowne, `464891514#0` | 1 | | 100 | 45 s green |
| Loop exit to Elbow, `39596528#1` | 1 | | 320 | 57 s green; 277 of the 320 are cars born on the link |
| Elbow south of the group, `-471673167` | 2 | | 341 | free, 47 to 51 km/h |

Three things stack up:

1. **84% of the plan is routed round the loop** (741 of 881), not along the two-lane road beside it. The loop pieces carry 50 to 60 km/h defaults and Elbow its posted 40, so the router thinks the loop is quicker. Review 12 found this.
2. **413 cars/h are born on the 2.4 m link `39596528#0`**, inside the junction, all bound for the Elbow south exit. They are inserted on lane 0, which leads only to Lansdowne, and must move over within 2.4 m. They take 277 of the 320 places the loop exit serves in the hour. Real Elbow north cars get the other 43.
3. **The signal is sized from this plan**, so the straight-on lanes have 36 s and the loop 102 s.

So Elbow north cars leave by 43 + 100 + 16, about 150 an hour. That is the 138 to 151 the entrance admits.

### 1d. Counts do not say 413 cars start there

Elbow southbound grows from 770 to 867 north of Sifton to 1,568 at 50 Ave (ELBOW5 B). The cars that join are counted: Sifton eastbound turning right, 421. The plan gives Sifton eastbound nothing and the link 413. The refit demand has it the right way round (link 0, Sifton 653).

### 1e. What the refit file already does

Same edge ids, 4 to 5 pm:

| | Main's plan | `demand_r17e_fix43` |
|---|---|---|
| Born on the link | 413 | 0 |
| Round the loop | 741 | 37 |
| Elbow straight on | 140 | 1,347 |
| Lansdowne `4868585#0` | 594 | 127 |
| Elbow north entrance | 867 | 657 |

The log gives the refit 1 car waiting at Elbow. One thing to carry over from review 18: 657 is arithmetic, and the counts say 770 to 867.

### 1f. What clears when the backlog clears, and what will not

The site table marks 9 failing sites as "held out" (their plan crosses an entrance that is jammed), and ELBOW4 A is behind the same entrance:

- Likely to recover: ELBOW3 B, ELBOW5 B, ELBOW6 B, GLENMORE7 B, GLENMORE8 B.
- Will not: ELBOW4 A. Its target is 1,625 and the plan is 855; the turning count gives about 1,120 there (696 through + 421 from Sifton).
- Will get worse first: 42AVS2 A, 42AVS2A A and 42AVS2B A. Their plans are propped up by 458 Elbow north cars (two hours) on a 6.2 km route along Lansdowne, Crescent Boulevard and 42 Ave to Glenmore westbound. That route should go; 42 Ave eastbound then needs real feeders.

### Fix (one arm)

Rebuild main's demand on the current network with `--no-short-starts --no-cut-through` and nothing else new, and re-estimate timings from it. Compare with `r23_join5`, 5 seeds.

- Expect: waiting at Elbow under 100; ELBOW3 B, 5 B, 6 B to pass; total waiting near 400.
- If the helper is already rescoring the whole refit bundle, ask it for this arm too. The bundle has 11 flags, and the log shows sampler seed 42 against 43 moving the score by 14 points. Without single-flag arms and two sampler seeds each, nobody can say which flag earned what.

---

## 2. Adams Crescent: a side street held by the Southland left turn

### 2a. What happens

- The plan starts 278 cars/h on Adams Crescent SE (`-16706412`), a residential crescent. All take one route: 94 Ave SE, left onto Macleod southbound, out of the model 1.4 km later.
- Until 3:30 pm every one gets out (67 to 69 per quarter hour). After 3:45 it is 5 per quarter hour.
- 5 per quarter hour is the teleport rate. The log shows a car removed from the 94 Ave stop line (`-16680421#3`) every 304 s, "waited too long (yield)". Nothing leaves that street by driving.

### 2b. Why

The left from 94 Ave may only enter Macleod's lane 2 (`1443991191#4`). That lane is the tail of the queue for the Southland left bay, 400 m on:

| Macleod southbound, 4 to 5 pm | Cars | Occupied | Speed |
|---|---|---|---|
| At 94 Ave, lanes 0 and 1 | 1,458 | 6% | 55 km/h |
| At 94 Ave, lane 2 | 25 | 66% | 0 |
| Southland stop bar, lane 3 (a through lane) | 8 | 96% | 0 |
| Southland stop bar, left lane | 273 | 11% | 11 km/h |

Lane 3 at the stop bar has been dead since 3:15 pm: left-turners who could not reach the bay sit in it (review 15). The queue behind it fills lane 2 back past 94 Ave.

The cause is the plan's turns at Southland:

| Macleod southbound at Southland | Count (Aug 2024) | Main's plan | Refit file |
|---|---|---|---|
| Left | 102 | 483 | 102 |
| Through | 1,716 | 1,594 | 1,716 |
| Right | 146 | 509 | 146 |
| Approach | 1,964 | 2,586 | 1,964 |

### 2c. The Adams demand is not real either

Three side streets feed the Macleod south exit with short trips: Bonaventure Drive 300/h, Adams Crescent 278/h, Horton Road 275/h. Each is a single route of 1.3 to 1.4 km. The sampler uses them to lift Macleod southbound from 2,290 (MACLEOD16 S) to 2,580 (MACLEOD17 S). In the refit they are 23, 5 and 1.

### Fix (one arm)

Add `--review14-targets` (the 12 counted Southland turns) to the arm in section 1, as its own step. Expect: lane 3 at the Southland stop bar to carry over 400 cars/h, wrong-lane teleports there to go from 16 to under 5, MACLEOD16 S (1,566 against 2,290) to move toward its count, and Adams to stop being a backlog because it is no longer a source.

---

## 3. `departLane="free"` puts cars in lanes that do not go their way

Every car has `departLane="free" departSpeed="max"`. "Free" picks the emptiest lane without looking at the route. In the run, 1,179 cars were inserted on a lane with no connection to their next edge:

| Entry piece | Length | Wrong lane / inserted |
|---|---|---|
| Elbow link `39596528#0` | 2.4 m | 568 / 568 |
| Elbow north `465120934#0` | 81 m | 256 / 341 (lane 2 is U-turn only) |
| 46 Ave SE `460544417#0` | 5 m | 185 / 193 |
| 61 Ave SW `1271955342#1` | 43 m | 85 / 185 |
| Southland Drive SE `1551216239#0` | 76 m | 34 / 1,175 |

- **Southland Drive SE is the one that costs.** The plan has no left turns there at all, yet from 3:15 pm lane 2 (left only) is 52 to 59% occupied and passes 3 cars per quarter hour: through cars dropped into it that cannot get back. It gives **23 wrong-lane teleports in seed 1 of r17, r19 (both arms), r22 and r23**, the same number each time, which is one per 300 s: the lane is never clear. That is over half of all wrong-lane teleports (43).
- It will get worse. This entrance is under-asked today (606 against a count of 1,697, SOUTHL8 B). The refit asks the full 1,697, so nearly three times as many cars will be offered that lane.
- Review 12 said depart settings were "not binding". That was true of the volume getting in. It is not true of these lanes.

### Fix (one arm)

Keep `free` on motorway entrances, where review 10 wanted it. Use `departLane="best"` on every other entry edge. One line where `build_demand.py` writes the attributes, plus the same in `rebuild.py`. Expect: wrong-lane teleports 43 to about 20, the 23 at Southland Drive SE gone, no change in cars waiting.

---

## 4. 39 Ave SE: the crashes come from demand

### 4a. The pattern

- 11 of seed 1's 16 collisions are on `-254096346#4`, a 12 m piece of 39 Ave westbound where Burnsland Road joins.
- All 11 fall on the same second of the 150 s signal cycle, and each has a gap of about −7.4 m: one car placed wholly inside another. That is a side-street car driving into a standing queue after the 20 s junction-blocker allowance (review 18's mechanism).
- All are after 4:14 pm. Occupancy on the piece goes 10%, 14%, 23%, 29% in the first hour and 23%, 37%, 48%, 50% in the second, as the flow passes 140 cars per quarter hour.

### 4b. The geometry

One lane, shared by right, through and left, cut into pieces of 19, 12, 11, 31 and 4 m with give-way junctions between. It cannot hold a queue without standing across Burnsland Road. Review 14 also noted the rail crossing here is missing.

### 4c. The demand

| 39 Ave westbound at Macleod, 4 to 5 pm | Count (Aug 2024) | Main's plan | Refit file |
|---|---|---|---|
| Right, to Macleod northbound | 96 | 421 | 419 |
| Through | 12 | 8 | |
| Left | 96 | 126 | 15 |
| Approach | 204 | 555 | 443 |

- The plan is 2.7 times the count; the right turn 4.4 times.
- **Why:** count site MACLEOD12 N sits on the first piece north of this junction, with a 2019 target of 1,926. The turning count gives 1,678 arriving there (1,578 through + 96 + 4). The plan has 1,505 through, and the sampler makes up exactly the difference, 421, from 39 Ave.
- Who they are: 143/h from the Glenmore west entrance, driving 5.4 km to leave by Macleod north via 39 Ave; 108/h from ramp `9608497`; 88/h from a link; 70/h from Manchester Road.
- The refit keeps all of this. Clearing the Elbow and Southland faults will not touch the crash cluster.

So: geometry is the mechanism, demand is the trigger. At the counted 204/h the queue would be a third as long and would rarely reach Burnsland Road.

### Fix (one arm)

Add one counted turn target, `-254096346#1` to `464665351#0` = 96, in the same turn file as the Southland ones. Expect: 39 Ave collisions from 11 to 3 or fewer.

Be ready for the cost: MACLEOD12 N will read about 1,600 against 1,926 (GEH 7.7) unless Macleod northbound through rises from 1,505 toward the counted 1,578. The two counts disagree by 250 cars; that is a target question, not a model one, and should be written down as such rather than hidden by the side street.

---

## 5. OD shape and route choice

### 5a. What is fine

| Check (4 to 5 pm plan, 31,838 cars) | Result |
|---|---|
| Trips under 1 km | 0.5%; none under 500 m; median 2.6 km |
| Edge-to-edge through trips | 66%; in 11%, out 12%, internal 11% |
| Local streets' share of vehicle-km | 7.1% |
| Route length over straight line (trips over 1.5 km) | median 1.06; 7.5% over 1.8 |
| Routes using an edge twice | 0 |
| Routes through a node twice | 1,093, of which 1,041 pass twice through a joined Blackfoot interchange node (review 14's ramp pair is 468 of them) |

### 5b. Route choice is the plan

- Only 2.9% of finished cars were re-routed while driving; their trips were a median 1.29 times the planned length. Rerouting is overflow, as review 18 found.
- **The late-merge setting does not skew routes or lanes.** Wrong-lane teleports, seed 1: 44 with the default (`r19_pushy`), 40 with `lcStrategic` 0.3 (`r19_late`), on the same three lanes with the same counts (23, 15 to 16, 2 to 4). Those lanes are sections 2 and 3: demand and depart lane, not drivers.
- So what the roads carry is decided by the route set, and that is thin: 1,403 origin-destination pairs, 1,366 with exactly one route; 655 start edges, and the top 10 start 60% of all cars. A sampler with one route per pair cannot trade a side street for a main road; it can only add or drop the pair.

### 5c. The ceiling

On paper the plan passes 56 of 73 sites (77%); the run passes 43 (59%). Plan volume over the 73 sites is 9.5% under the counts and the run 14.6% under. The run passes 13 fewer sites than the plan, and 9 failing sites are marked as held out behind the two entrances.

### 5d. Pairs that should not be there

| Pair | Cars/h | Why doubtful |
|---|---|---|
| Glenmore east entrance to Alderwood Place SE | 212 | a residential cul-de-sac |
| Glenmore east entrance to 79 Ave SE | 184 | a 60 m local piece |
| Manitou Road SE to 3 Street SW | 338 | local to local, one route, from a 27 m piece |
| Elbow north to Glenmore west | 371 | 6.5 km for under 3 km (review 14) |
| Parkhill Street SW, 67 Ave SW, 3 Street SE as sources | 245, 158, 160 | each a one-lane local street |

Also, 14% of trips use over 300 m of local street in mid-trip. Horton Road, 5 Street SE and Haddon Road carry most of it.

### Fix (two arms, after sections 1 and 2)

1. `--start-cap 60` alone. Expect the local sources above to fall under 150/h with no loss on paper.
2. A matching cap on trip ends at local streets (new, about ten lines beside the start cap). The start cap has no mirror today, which is why the Alderwood and 79 Ave ends survive in a plan that already limits starts.

---

## The five most valuable next actions

Each is one change, 5 seeds, against `r23_join5`, in this order:

1. **Elbow clean-up only:** `--no-short-starts --no-cut-through`, timings re-estimated. Target: Elbow waiting under 100.
2. **Southland turns only:** add `--review14-targets`. Target: stop-bar lane 3 moving; Adams no longer a backlog.
3. **Depart lane:** `best` on non-motorway entry edges. Target: wrong-lane teleports 43 to about 20.
4. **39 Ave turn target:** right turn = 96. Target: 39 Ave collisions 11 to 3 or fewer; record what MACLEOD12 N does.
5. **Start cap, then an end cap.** Target: no local street starting or ending over 150 cars/h.

For every arm built with the sampler, build with two sampler seeds (42 and 43) and report both.

## Not checked

- Seeds 2 to 5 lane by lane (their logs and lane files are not kept; only totals).
- Whether the refit demand's own backlog (Heritage west entrance, ramp `1570331000`) is still there on the current network.
- Elbow north at 770 against 867: which count to trust.
- Whether the Southland left bay still blocks lane 3 at the counted 102/h; review 15's three 0.2 m pieces are still in the network.
- Travel times against the hold-out references.
