# Independent review 28 of the Macleod model: the east side of Blackfoot Trail, Fairmount Drive, and the count sites nobody had looked at closely

Written against main at `38d0977` (r26 `elbow49` adopted, 65% GEH<5), while r27 was re-running.

## What I had, and what I did

- **Network:** the adopted network (the `elbow49` variant that r26 ran, which is main's), read with sumolib, and the committed OSM extract.
- **Runs, read-only:** the five `r26_elbow49` seeds. Review 27 showed `r27_base` repeats them to the digit. Edge flows, speeds and delay are 5-seed means for 4 to 5 pm. Turn flows and origin-to-destination figures are from seed 1's driven routes, because they need the per-car route file.
- **Counts:** the 73 site targets, the City's section lines for 2019, and the City turning counts (CalTRACS) at about 30 junctions on Blackfoot, 58 Ave SE, Heritage and Fairmount. A turning count's "from the east" is the leg, so it means westbound cars.
- **Earlier work:** review 23 in full, and review 27's summary and sections 1 to 3. For reviews 1 to 22, 24 to 26 and the aerial checks 5, 5b, 5c, 9 and 11, I searched every file for each failing site, each edge id and each street in this review, and read the passages found. I did not read those 26 files end to end.
- **Nothing was simulated,** and nothing was built. No photo was fetched: every "real" figure below is a turning count, a City section line or an OSM tag.
- Lane strings run kerb to median. "veh-h" is delay in vehicle-hours for 4 to 5 pm.

## Which failing sites had not been looked at closely

26 of the 73 sites fail in at least one seed. I counted how often each appears in the earlier reviews and what was said.

| Looked at closely before | Only ever listed as "the plan is short" |
|---|---|
| The Elbow group (ELBOW3, ELBOW4, SIFTON1), 42 Ave (42AVS2, 2A, 2B), Macleod at Southland (MACLEOD16, 17), MACLEOD13A N, GLENMORE8 B, SOUTHL8 B, HERITAGE5 A, Blackfoot southbound (BLACKF4 B to 7 B, review 18) | **BLACKF6 A, BLACKF2A A, 58AVS3 A, FAIRMOUNT2 A**, and the two entrances BLACKF8 A and HERITAGE5 B |

- Reviews 9 and 11 checked the lane count of every site edge, these six included. Nobody had checked the junctions that feed them.
- This review covers the four in bold, and the junction at Blackfoot & 53 Ave, which sits between them and turned out to matter most.
- The east edge of the map runs 50 to 400 m east of Blackfoot. Every one of these sites depends on a street that the edge cuts.

## Summary, ranked by expected effect on the score

| # | Finding | Where | Network or demand | Expected |
|---|---|---|---|---|
| 1 | **BLACKF6 A is short because the 71 Ave SE industrial pocket is empty, and the site sits after the Glenmore off-ramp.** 175 edges east of Blackfoot carry no car at all. The turning count has 452 cars an hour turning right from 71 Ave onto Blackfoot northbound | Blackfoot northbound, 71 Ave to Glenmore | Demand, plus the site's place | +1 site (1.4 points) with four turn targets |
| 2 | **BLACKF2A A is short because of the turn mix at 42 Ave.** The right number of cars arrive (1,325 against a count of 1,318). 39% turn left where the count has 12%, and 32% go straight on where the count has 72% | Blackfoot northbound at 42 Ave | Demand | +1 site with turn shares at one junction |
| 3 | **58AVS3 A's target is a 50/50 guess, and the turning count at the same spot says 33/67.** The code skips the turning-count split when only one direction of a section is a site | 58 Ave SE east of Blackfoot | Count target | 0 to +1 site, no demand change needed for the first step |
| 4 | **Fairmount Drive northbound carries a seventh of its count for 3 km.** 32 cars an hour at Flavelle Road against 237 counted. The network matches OSM | FAIRMOUNT2 A | Demand | +1 site with three turning counts as targets |
| 5 | **A U-turn the build means to ban carries 454 cars an hour at Blackfoot & 53 Ave.** Every one starts on the Glenmore ramp `9608497` and leaves by the Blackfoot south exit. The signal gives the turn 44 s of each 150 s, taken from Blackfoot southbound | Blackfoot & 53 Ave | Network (the turn) and demand (the cars) | **−1 site if fixed alone.** It is the largest error in this review, and it is last only because the table is ranked by score |

**Read finding 5 before acting on 1 to 4.** Those 454 cars are counted at four southbound sites. BLACKF8 B passes 5 of 5 because of them.

---

## 1. BLACKF6 A, and the empty pocket at 71 Ave SE

### What the run shows

Blackfoot northbound from Heritage to 58 Ave, 4 to 5 pm:

| Point | Count | Simulated |
|---|---|---|
| BLACKF7 A, south of 71 Ave | 975 | 855 |
| Joins from 71 Ave SE (westbound right turn) | 452 (2019 turning count) | **0** |
| Leaves to 71 Ave SE (northbound right turn) | 67 | 0 |
| Between 71 Ave and the off-ramp to Glenmore eastbound, `202727230#0-AddedOffRampEdge` | 1,423 by the 2019 turning count (971 through + 452 turning in); 1,205 in the 2015 interchange count | 854 |
| Leaves by the off-ramp `9608503` | 200 (2015) | 238 |
| **BLACKF6 A, on `202727230#1`, after the off-ramp** | **1,309** | **616** |
| Joins from the Glenmore eastbound off-ramp `202727237` | 226 (2015) | **967** |
| Leaves by the loop `45409647` | 451 (2015) | 451 |
| BLACKF5 A | 1,227 | 1,119 |

### Two causes

**The pocket is empty.**
- East of Blackfoot, between Heritage and Glenmore, lie 5 Street SE, 6 Street SE and 70, 71 and 77 Avenue SE: 175 edges, 8.6 km, service roads included. It is an industrial and commercial area.
- In all five seeds no car starts there, ends there or drives through it from 4 to 5 pm.
- The City counted its one signal in 2019: 530 cars an hour come out of 71 Ave (452 right, 78 left) and 326 go in (259 left from Blackfoot southbound, 67 right from northbound).
- The trip-end rule gives this area the same weight as a residential street, and its hourly ceiling is a house rate with more cars arriving than leaving. A workplace at 4 pm is the reverse.
- Review 18 asked for the 259 left as a turn target. The 452 right is the bigger half, and it is the whole of BLACKF6 A's gap: 854 + 452 = 1,306 against 1,309.

**The site sits after the off-ramp.**
- The City's section runs 621 m from 71 Ave to the middle of the Glenmore bridge. Its midpoint falls 190 m past the off-ramp gore, so the midpoint rule put the site on `202727230#1`.
- The direction split behind the 1,309 was read from the turning counts at the section's ends. Both end counts describe the flow **before** the off-ramp: 1,423 leaving 71 Ave in 2019 and 1,205 arriving at the interchange in 2015. After the ramp the same counts give about 1,000 to 1,200.
- This is the fault review 18 found on the southbound side (BLACKF6 B before the on-ramp joins). Its move to `495775864_s` has not been made either: `count_sites.json` still has `217651136`.

### What the sampler did instead

With no cars from 71 Ave, the plan fills Blackfoot north of Glenmore from the two Glenmore ramps:
- `202727237` (Glenmore eastbound to Blackfoot northbound): 967 against 226 counted.
- `9608497` (Glenmore westbound to Blackfoot northbound, a map-edge entrance): 1,282 against 300 counted. Reviews 8, 14 and 18 flagged this one. The 382 target is in the code behind `--review14-targets`, and main's adopted demand was built without it.
- Of the 967, 230 an hour then take the loop straight back onto Glenmore westbound: a U-turn on the freeway through the interchange. They come from the west side of the map (Heritage west 59, Elbow north 45).
- Another 230 an hour start on the Glenmore **east** entrance, drive west past Blackfoot, turn round and come back to use the eastbound off-ramp. The real ramp for that trip is `9608497`, which the crop turned into a separate entrance.
- **Result at 58 Ave:** 2,405 cars an hour arrive from the south where the 2025 turning count has 1,216. No site sees it, because BLACKF5 A sits on the 492 m piece before `9608497` merges. That approach loses 32 veh-h (`460544410#0`, `460544411`, `495775868`).

### Verdict: demand, with one site to move

### Fix

1. Move BLACKF6 A to `202727230#0-AddedOffRampEdge` (4 lanes, 84 m, before the gore), and make review 18's move of BLACKF6 B at the same time. By itself this takes BLACKF6 A from GEH 22.3 to 13.8.
2. Add the four 71 Ave movements as turn targets: westbound right 452, westbound left 78, southbound left 259, northbound right 67.
3. Give the pocket a workplace trip-end rate, or exempt it from the house ceiling. The same applies to the industrial blocks along 58 Ave SE and Manhattan Road.
4. Build with `--review14-targets` and `--od-sanity`, so the two Glenmore ramps stop standing in for the missing cars.

**Expect:** BLACKF6 A at about 1,300 (a pass, +1 site). BLACKF6 B and 7 B move toward each other by the 259 that leave. BLACKF4 A (1,350 against 1,410, passing) gets some of the 452 and should stay inside its band; check it.

**Judge it on:** cars on `-202727239` (0 today, 530 counted), then BLACKF6 A per seed, then the flow into 58 Ave from the south (2,405 today, 1,216 counted).

---

## 2. BLACKF2A A, and the turns at Blackfoot & 42 Ave

### What the run shows

Northbound at 42 Ave, 4 to 5 pm, against the 2022 turning count:

| Movement | Count | Share | Simulated | Share |
|---|---|---|---|---|
| Arrives from the south (BLACKF3 A: 1,318 counted) | 1,174 | | 1,325 | |
| Left, onto 42 Ave westbound (the two-lane bay `453229266#0`) | 136 | 12% | 521 | 39% |
| Straight on | 842 | 72% | 428 | 32% |
| Right, onto 42 Ave eastbound | 196 | 17% | 372 | 28% |
| Joins northbound from 42 Ave (eastbound left + westbound right) | 394 | | 114 | |
| **BLACKF2A A** | **1,506** | | **540** | |

- The network is not the cause. BLACKF3 A, 400 m upstream, passes at 1,325 against 1,318. The through lanes are `s|s|s` and run free at 64 km/h past the site to the north exit, 430 m on. Review 9 checked the junction's lanes.
- The same pattern is at 46 Ave / Manhattan Road. The westbound right slip `251569759` starts 311 cars an hour where the count has 109, and the left and through beside it carry 97 where the count has 414.
- **A note on levels.** The 2022 turning count is about 18% under the site targets on both sides of the junction (northbound out 1,236 against 1,506; southbound in 1,387 against 1,690). BLACKF2A B simulates 1,388, which is the turning count to the car, and fails against 1,690. Review 2 pointed at a City station on this section; if it supports the higher figure, keep the targets and use the turning count for shares only.

### Verdict: demand (turn shares)

### Fix

Use the 2022 shares at this one junction as turn-ratio targets (`--tmc-ratios` exists): northbound 12 / 72 / 17, and the two movements that join northbound.

**Expect:** about 950 straight on plus about 480 joining, so BLACKF2A A at about 1,430 (GEH 2.0, +1 site). 521 fewer cars on the two-lane left bay, which the signal plan sizes its arrow from.

**Judge it on:** the three northbound shares at `453229254`, then BLACKF2A A, then 42AVS2B B (417 against 940), which loses the extra left-turners and will read worse until 42 Ave westbound is fed from the east.

---

## 3. 58AVS3 A: a 50/50 target where the count says 33/67

### What the files show

- The City's 58AVS3 section runs 805 m east from Blackfoot. The map keeps its first 95 m. That piece, `460544390`, is the site and is also the way out of the map.
- Only the eastbound side is a site, because the westbound side is three stub entrances at one dead-end node (review 8).
- `apply_tmc_splits()` replaces the assumed 50/50 only when a section has **two** sites (`len(ss) != 2`). 58AVS3 is the one section with a single site, so it keeps 729 each way.
- The 2025 turning count at Blackfoot & 58 Ave measures this exact leg:

| | Count (2025) | Simulated |
|---|---|---|
| **Leaving eastbound** (the site) | **520** (northbound right 219, eastbound through 184, southbound left 117) | **376** (273, 0, 103) |
| Arriving westbound | 1,079 | 583 |
| of which left, to Blackfoot southbound (`478994853#0`, 46 m) | 611 | 370 |
| through (`460544413#0`, 26 m) | 260 | 81 |
| right, slip to Blackfoot northbound (`254240230`, 61 m) | 208 | 132 |

- The count at Burbank Road, 250 m east, agrees: 600 eastbound arriving, 1,014 westbound leaving.
- So the eastbound share at the site is 33%, not 50%. Applied to the section's own two-way total, the target is about 475. Taken straight from the turning count it is 520.

### Verdict: count target first, then demand

- Against 475 the site reads 376, GEH 4.8, a pass by a hair. Against 520 it is GEH 6.8.
- The missing cars are the eastbound through movement: 184 counted, 0 simulated. Review 15 found the west leg of this junction almost unfed (1,341 counted, 44 planned), and that is still so: the eastbound right slip `254240237` carries 45 against 891.
- The westbound entrance delivers 583 of 1,079. Its 241 missing left-turners are part of BLACKF5 B's gap. The three entrance pieces are 26 to 61 m long and end at the stop line (review 11 item 6, review 23 section 2).

### Fix

1. In `apply_tmc_splits()`, apply the split when a section has one site as well as two. One condition changes.
2. In the next fit, give the three westbound movements their counts as entrance targets. 58 Ave SE is a tertiary road, and `entrance_sites()` only looks at secondary roads and bigger, so this entrance has never had a target.
3. If the entrance is filled to 1,079, lengthen it first: one 250 m feeder edge to Burbank Road, as review 23 proposed for Southland.

**Expect:** step 1 alone puts 58AVS3 A on the line (0 to +1 site). With the 184 through cars it reads about 560 against 475 to 520 and passes either way.

**Judge it on:** the printed split for 58AVS3, then the site per seed, then cars starting on the three stubs.

---

## 4. FAIRMOUNT2 A: Fairmount Drive northbound is nearly empty

### What the run shows

Northbound along Fairmount, south to north, against the City's turning counts:

| Point | Count (year) | Simulated |
|---|---|---|
| South of Heritage, at 90 Ave | 187 (2024) | 82 arriving at Heritage |
| Frobisher Boulevard | 257 (2023) | 29 |
| Flavelle Road | 237 (2023) | 32 |
| Franklin Drive | 340 (2015) | 86 |
| **FAIRMOUNT2 A** | **344** | **190** |

- Southbound is fine: FAIRMOUNT2 B is 993 against 1,000 and passes.
- The 190 at the site is 86 from Fairmount plus 102 that turn in from Franklin Drive just before it.

### The network is not the cause

- One lane each way from Heritage to Flint Road, two each way north of it. OSM tags the same (`172500735`: 1 + 1; `1272463977` and `1337665022`: 2 + 2).
- Signals at Heritage, Flint and Farrell. Review 23 found no OSM signal missing, and no turn is missing at any of the three.
- Northbound runs free: under 1 veh-h of delay on every piece, and no car is held out at an entrance for it.
- The two-lane part has over a dozen service-road mouths in 300 m (review 23's finding 3, in general). They carry nothing and cost nothing here.

### Verdict: demand

The plan asks for 189 and the run delivers 190. Nothing constrains Fairmount northbound south of the site, so the sampler leaves it empty and makes up half the site's flow from one side street.

### Fix

Add the northbound through movements at Flavelle (237), Frobisher (257) and 90 Ave (187) as edge targets on Fairmount. They are 2023 and 2024 counts on a street with one site.

**Expect:** FAIRMOUNT2 A at about 340 (+1 site). About 200 more cars an hour reach the Farrell signal and the Glenmore ramps; small against what is there.

**Judge it on:** `172500735#6` northbound (32 today), then the site.

---

## 5. Blackfoot & 53 Ave: a U-turn in two steps

### What the run shows

- `build_network.py` removes every U-turn except at dead ends. The comment says why: a U-turner waits inside the junction and blocks it.
- Blackfoot & 53 Ave is a T: 53 Ave meets Blackfoot from the west, and a median opening lets northbound cars turn left. In the network its two carriageway nodes are not joined. A 0.2 m piece, `-4450423#11`, links them.
- So the U-turn is two left turns: `460544411` → `-4450423#11` → `460544407#1`. The U-turn pass looks for one edge turning onto its own reverse and cannot see it.
- I scanned the whole network for this shape (a short link between two carriageways of one street, entered and left in opposite directions) and counted the cars. **This is the only one with volume.** The next two carry 13 and 12 an hour.

| | Count (2025) | Simulated |
|---|---|---|
| Northbound left at 53 Ave | 62 | 455 |
| of which carry on west along 53 Ave | | 1 |
| of which turn left again, back onto Blackfoot southbound | not counted separately | **454** |

- **All 454 have the same trip:** they start on ramp `9608497` and end at the Blackfoot south exit `479294068#0`. The real way from Glenmore westbound to Blackfoot southbound is the loop `1570327369`, which starts outside the map.
- Review 14 (section 5) described this trip from the route file, counted 468 an hour, and asked for a target on the ramp. That target was never part of main's demand. Nobody had tied the trip to the junction's geometry or to the signal.

### What it costs

**Four sites count cars that are not there.** The 454 pass BLACKF5 B, BLACKF6 B, BLACKF7 B and BLACKF8 B.

| Site | Count | Simulated | Without the 454 |
|---|---|---|---|
| BLACKF5 B | 4,225 | 2,699 | 2,245 |
| BLACKF6 B | 2,921 | 1,843 | 1,389 |
| BLACKF7 B | 2,503 | 2,201 | 1,747 |
| BLACKF8 B | 1,529 | 1,498, **passes 5 of 5** | 1,044, GEH 13.5 |

**The signal is sized for it.** The plan at `joinedS_2444968761_27338068` (150 s cycle):

| Phase | Green | Serves |
|---|---|---|
| 1 | 77 s | Blackfoot both ways |
| 2 | 14 s | 53 Ave eastbound |
| 3 | 44 s | Blackfoot northbound, and the median link emptying onto southbound. **Southbound through is red** |

- Southbound gets 77 s of 150: about 2,770 cars an hour on three lanes. The 2025 count has 2,764 arriving. So the approach is at its limit on paper only because a third of the cycle serves a turn that is really 62 cars an hour.
- The southbound approach is BLACKF4 B's own edge: 2,306 cars at 25 km/h and 6.5 veh-h, and 306 of the site's planned cars never get into the map.
- With phase 3 at the 14 s minimum, southbound has about 107 s, room for about 3,850.

**Is the turn legal?** As far as I know, Alberta's rules of the road do not allow a U-turn at a signalled junction unless a sign permits it, and OSM has no such tag here. I did not look at a photo. Either way, 454 an hour is seven times every left turn counted.

### Verdict: network (the turn should not exist) and demand (the cars should not either)

### Fix (one arm, three parts together)

1. Delete the connection `-4450423#11` → `460544407#1`. The only cars that reach that 0.2 m piece come from the northbound left bay, so nothing else is cut. 53 Ave eastbound reaches Blackfoot southbound by its own right turn.
2. Take the 454 an hour out of the demand. A `--repair` alone would send them round the next junction north. Either refit with `--review14-targets`, or drop the cars whose route is `9608497` to `479294068#0`.
3. Re-estimate the signal so phase 3 is sized for the turn that remains.

**Expect, and this is the honest part:**
- Alone, the score falls by one site. BLACKF8 B goes from 5 of 5 to 0 of 5, which also trips review 25's guard.
- BLACKF4 B gains the green, which should let more of its 306 missing cars through. Its plan is 2,408 against 2,820 (GEH 8.1), so it still fails.
- The gain comes when real cars replace the 454: the 58 Ave eastbound right (891 counted, 45 simulated) and the 58 Ave westbound left (611 against 370) both feed the same four sites.

**Judge it on:** cars on `-4450423#11` (457 today, about 60 expected), delay on `460544407#0_s`, and the southbound sites read with and without the cars from `9608497`.

**Until it is fixed,** quote Blackfoot southbound with those cars taken out. The 65% includes one site, 1.4 points, that passes on them.

---

## Checked and found fine

So nobody rechecks them.

- **Heritage Drive, Blackfoot to Macleod, westbound.** Lanes, the Fairmount and Bonaventure signals, and the bays match OSM. HERITAGE4 B and HERITAGE3 B pass. Delay is ordinary (5 to 8 veh-h at the three signals).
- **HERITAGE5 A and B.** Review 17's reading stands: the eastbound exit is not seen as a way out, so the plan is 0. The westbound entrance starts 770 against 1,061 with nobody held out, so it is the plan and not the 4 m entry piece. The 2024 turning count at 79 Ave (1,070 arriving) agrees with the target.
- **BLACKF8 A.** A plain under-filled entrance: 463 started, 727 counted, 634 at the 85 Ave count. No delay that is not the Heritage signal's (38 s a car).
- **Blackfoot northbound lane continuity,** Heritage to the north exit. I found no through lane that ends: every drop is a ramp or a bay.
- **The 71 Ave SE approach itself.** Two lanes, `r|l`, as review 5c asked. It has simply never had a car on it.
- **Two-step U-turns elsewhere.** Macleod at 73 Ave (13 an hour) and one unnamed link on Macleod (12 an hour). Not worth an arm.
- **Fairmount Drive signals and lanes,** Heritage to Glenmore (section 4).

## The five most valuable next actions

1. **One demand fit with the turning counts this review lists:** the four 71 Ave movements, the northbound shares at 42 Ave, three Fairmount northbound counts, the three 58 Ave westbound entrance movements, and `--review14-targets` and `--od-sanity` switched on. Sections 1 to 4 are one build, and three sites are within its reach.
2. **In the same arm, the 53 Ave connection and the signal re-estimate** (section 5). Do not run it apart from the fit: alone it costs a site.
3. **Move BLACKF6 A and BLACKF6 B** to the pieces between 71 Ave and the first ramp (section 1, and review 18).
4. **The one-site case in `apply_tmc_splits()`** (section 3). It needs no run.
5. **Add a check on the flow into 58 Ave from the south** (2,405 against 1,216) to the run facts, so a free source on the Glenmore ramps shows up without a site.

## Not checked

- Nothing was simulated. Every "expect" is arithmetic from the plan, the counts and green times.
- **No photo.** The lane and control statements rest on OSM tags, the network and the turning counts. Whether a U-turn sign stands at 53 Ave is unread.
- Turn flows and trip origins are seed 1 only. The edge flows they sum to agree with the 5-seed means to within 2%.
- The turning counts span 2015 to 2026. The two interchange counts are from 2015, and review 7 kept them for shares only.
- Whether the 2019 section total or the 2022 turning count is the right level at BLACKF2A.
- Why the sampler prefers the left at 42 Ave. I read the result, not the sampler's reasons.
- The r27 arms. None of them touches these sites.
- I did not read all 28 earlier files in full (see the top). A finding here may repeat a passage my searches missed.
