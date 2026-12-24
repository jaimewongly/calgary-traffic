# Independent review 31 of the Macleod model: demand, route choice and OD sanity, the Macleod/Glenmore jam trigger, and regressions from the 42 Ave arrow and the rebuilt pages

Written against main at `1d533e8` (42 Ave westbound left arrow adopted, 67% GEH<5 on seeds 6–10, pages rebuilt from `r28_lead_s6`).

## What I had, and what I did

- **Nothing was simulated and nothing was built.** Every figure is read from existing run folders, route files, signal files, build logs and the published pages.
- **Main's model:** the frozen network `18c0e082f6c6`, routes `0584414be213` (115,471 cars, 60,799 of them wanting to leave by 5 pm) and the two signal files (`fab734d9eeeb` base, `f18d5ab416eb` with the arrow). Runs: `r28_base` and `r28_lead`, seeds 6–10. Per-car figures are from seed 6, the only seed with trip files.
- **The demand helper's files, read-only:** the ten `arm*` builds at sampler seeds 42 and 43 with their 5-seed runs, and all 18 review 28 builds (`r28base_s1`–`s9`, `r28arm_s1`–`s9`), which had no runs when I read them.
- **Counts:** the 73 site targets and the City turning counts (CalTRACS), mainly the 24-hour count of Nov 23, 2026 at Glenmore & Macleod.
- **Earlier reviews:** I read the summaries and section headings of all 30, the full text of 28, and the demand sections of 10, 14, 16, 17, 19, 22 and 29. For every edge id and street in this review I searched all 30 files. Where a finding here was first seen earlier, the review is named.
- "Plan" means the route file. "Paper score" is the plan's own GEH against the sites, with no simulation. Flows are cars per hour, 4–5 pm, unless a time is given.

## Summary, ranked

| # | Finding | Kind | Size |
|---|---|---|---|
| 1 | **The Macleod/Glenmore jam is set off by one movement: the left from the Glenmore westbound off-ramp onto Macleod southbound.** It passes about 790 cars an hour (two lanes, 30 s of a 150 s cycle). Main's plan asks 709 to 732. The ten helper builds ask 795 to 1,092: the five at 897 or under run clean, and the five at 978 or over lose Glenmore westbound within 30 minutes | Demand against one signal | The whole 15 to 20 point gap between "good" and "jammed" builds |
| 2 | **Glenmore's targets ask the two Macleod ramps for twice the cars counted on them.** Between GLENMORE8 B and GLENMORE7 B the model has one exit and no entrance, so the plan on that ramp is the difference of the two targets. Every one of 29 builds puts it at 1,389 to 1,400, the ramp's cap. The 2026 count is 807. The eastbound on-ramp is planned at 1,353 against 577 | Count targets | 1,358 extra cars an hour through the busiest junction in the model; the cause of finding 1 |
| 3 | **On paper, the review 28 arm moves three of its six targets and leaves two U-turns in.** Fairmount, the 58 Ave entrance and the ramp `9608497` are hit in all nine arm builds. The 71 Ave pocket gets a third of its cars, and BLACKF2A A is no better than the baseline. The 53 Ave U-turn comes back as a loop round the block, and a second turnaround, at the cut end of 42 Ave SE, is in every build | Demand, before the runs are read | Two arm builds (`s7`, `s9`) are over the jam line of finding 1, no baseline build is |
| 4 | **Local trips have no direction.** At 4 to 5 pm the industrial district between Macleod and Blackfoot takes in more cars than it sends out (2,429 out, 2,532 in). Residential streets send out as many as they receive. The southbound screenline at Glenmore is 15% short on paper, and all of it is on Blackfoot | Demand | Four failing Blackfoot southbound sites sit downstream |
| 5 | **The 42 Ave arrow broke nothing, but 40 to 50 cars an hour changed route, and six sites now sit within GEH 0.8 of the line.** GLENMORE8 B lost 47 cars in the mean and BLACKF4 B 35; both already fail. 42 Ave eastbound is left with a 14 s green that fits about 170 cars; the plan asks 369 and only 126 arrive today | Fresh regression check | No site newly fails. 8 points can change sides on a 1 to 2% flow change |
| 6 | **The rebuilt pages match `r28_lead` on every number I checked.** Two typed sentences are wrong: signals are not timed from the City's turning counts, and departures are not spread at random | Pages | Wording; the second hides a 20% dip in the last five minutes of each hour (review 10) |

**What is sound** (so nobody rechecks it):
- **Short trips and odd shapes.** No trip is under 500 m or on one edge, 0.5% are under 1 km, and the median is 2.6 km. No route uses an edge twice. No trip enters and leaves the map within 600 m.
- **The cordon balances:** 20,793 cars an hour come in at the edge and 20,299 leave. 47% of trips cross the map, 19% come in and stop, 17% start inside and leave, 18% stay inside.
- **The two hours:** the plan's 3–4 pm total over the 73 sites is 0.908 of its 4–5 pm total, and the counts' is 0.904.
- **East–west totals.** Across the line between Macleod and Blackfoot (42 Ave, 58 Ave, Glenmore, Heritage, Southland) the plan is within 1% of the counts each way.
- **Cars that never get in are where reviews 22 and 24 left them:** 1,424 at 5 pm in `r28_lead_s6`, of which Elbow north 953, Adams Crescent 318, the 58 Ave westbound double left 115. The arrow changed none of these (1,373 in `r28_base_s6`).
- **Route choice in the run is still the plan:** 2.4% of cars changed route while driving (3.2% before the arrow).

---

## 1. The jam trigger: one left turn at the end of one ramp

Review 29 found that the same recipe built twice scores 66% or 45%, that the gap is one jam on Glenmore westbound, and asked what differs in the two plans. This is the answer.

### 1a. Where the jam starts

`arm0_base_s43` seed 1 (jams) against `arm0_base_s42` seed 1 (does not), quarter-hour by quarter-hour from 3:00 pm. Speeds in km/h.

| Piece, in driving order | 3:00 | 3:15 | 3:30 | 4:00 | 4:45 |
|---|---|---|---|---|---|
| East entrance `217100822` | 74 | 73 | **15** | 15 | 13 |
| Mainline before the Blackfoot on-ramp, `1570327368` | 72 | 28 | 12 | 15 | 13 |
| GLENMORE8 B, `1525303464` | 61 | 25 | 24 | 23 | 26 |
| Last mainline piece before the Macleod exit, `48238002` | 43 | 23 | 18 | 21 | 20 |
| Off-ramp to Macleod, `40253559` (one lane, 74 m) | 19 | 14 | 11 | 11 | 12 |
| Ramp, three-lane piece at the split, `464635545` | 5 | 5 | 4 | 4 | 5 |

- The queue is on the ramp in the first quarter-hour, on the mainline by 3:15 and at the east entrance by 3:30. It never clears. The entrance then lets in 3,648 of its 4,521 cars an hour.
- At its end the ramp splits. One lane (`40253562`) turns right onto Macleod northbound and never stops. Two lanes (`464635539`, then `458089290#0`) turn left onto Macleod southbound at the signal, with 30 s of green in 150 s.
- **The left passes at most about 790 an hour.** In the jammed run it passes 193 to 207 cars in every quarter-hour from 3:15 on, and in the clean run 188 to 200. That is a full movement in both. On paper two lanes at 30/150 give 720.
- Cars for the free right turn queue behind the left-turners on the one-lane part: the jammed run serves 260 an hour of the 340 it plans there.

### 1b. The plans differ in how the ramp's cars split, not in how many there are

All ten helper builds plan 1,400 on the ramp. The split is what moves. Plans are for 3–4 pm, when the jam starts; runs are 5-seed means for 4–5 pm, all with main's signal file.

| Build | Left, planned | Right, planned | East entrance admits (of 4,521) | Speed at GLENMORE8 B | Sites passing |
|---|---|---|---|---|---|
| Main's demand (`r25_main`) | 709 | 686 | 4,521 | 70 | 46 |
| `arm1_elbow_s42` | 795 | 605 | 4,521 | 38 | 29 |
| `arm2_r14_s42` | 857 | 543 | 4,521 | 68 | 34 |
| `arm3_39ave_s42` | 863 | 537 | 4,521 | 62 | 47 |
| `arm4_startcap_s42` | 868 | 532 | 4,521 | 68 | 43 |
| `arm0_base_s42` | 897 | 503 | 4,521 | 42 | 48 |
| `arm2_r14_s43` | 978 | 422 | 3,916 | 25 | 26 |
| `arm4_startcap_s43` | 1,043 | 357 | 3,714 | 25 | 28 |
| `arm0_base_s43` | 1,060 | 340 | 3,648 | 25 | 33 |
| `arm3_39ave_s43` | 1,063 | 337 | 3,675 | 26 | 35 |
| `arm1_elbow_s43` | 1,092 | 308 | 4,526 | 50 | 30 |

- **At 897 or under, no build loses the entrance. At 978 or over, four of five do,** and the fifth runs Glenmore at 50 km/h. (`arm4_startcap_s43` plans 4,092 at the entrance in the scored hour, not 4,521.)
- 897 is already past the edge: in `arm0_base_s42` the last mainline piece runs at 27 to 34 km/h from 3:30 to 4:15 and then recovers.
- Every seed-42 build is low and every seed-43 build is high, so the sampler seed and the split are confounded in this table. The timeline in 1a is what ties the jam to the ramp. Nothing else in the corridor slows before it.
- **Main is 8 to 12% under the line, not clear of it.** In `r28_lead_s6` the left passes 160 to 178 a quarter-hour against a plan of 174 to 185. In the last half-hour the ramp falls from 46 to 27 km/h and the mainline piece before it from 69 to 56. The run ends at 5:00.
- **The helper's "own signals" runs agree.** `arm1_elbow_s42_own` re-times the signals from its own plan and Glenmore runs at 69 km/h. The jam is main's 30 s meeting another build's left turn.

### 1c. What it means for the review 28 test

The 18 review 28 builds run on main's signals (the arm differs at Blackfoot & 53 Ave only). Their planned lefts, 3–4 pm then 4–5 pm:

| | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | 890 / 923 | 808 / 794 | 925 / 883 | 911 / 943 | 828 / 909 | 768 / 729 | 837 / 846 | 896 / 955 | 925 / 941 |
| Arm | 918 / 870 | 773 / 777 | 843 / 867 | 791 / 767 | 691 / 712 | 850 / 926 | **1,096 / 1,031** | 772 / 821 | **966 / 1,031** |

- **Expect `r28arm_s7` and `r28arm_s9` to jam.** No baseline build is over 978.
- Six baseline builds and two more arm builds are between 897 and 978 in one hour or the other. No run has tested that band.
- So the rank-sum will be pulled against the arm by two builds for a reason that has nothing to do with review 28's changes. Review 29's rule (count the jammed builds and report the rest apart) covers it. Write this table into the log before the scores are read.

### Fix

1. **A guard in `build_demand.py`:** refuse, or re-sample, a build whose plan on `464635539` is over 720 an hour in either hour (the green's capacity on paper). This is the capacity guard reviews 25 and 29 asked for, now with a place and a number. Main's own plan (709 and 732) sits on that limit, which is the point: the target in step 2 is what brings it down.
2. **In the same step, target the turn.** The 2026 count has 541 left and 266 right from this ramp. Give the sampler both as turn targets (finding 2 says why it will not find them by itself).
3. **Until then, screen on paper.** One line per build: the plan on `464635539` for each hour. Over 900, do not spend SUMO time on it with main's signals.

**Verify:** rebuild the baseline recipe at seeds 42 and 43 with the guard. Both should admit 4,521 at `217100822` and hold 60 km/h or more at `1525303464` in all quarter-hours. If seed 43 still jams with the left under 720, the trigger is elsewhere and this finding is wrong.

---

## 2. Glenmore's targets against the ramp counts at Macleod

### 2a. The arithmetic

Glenmore westbound, in driving order, main's plan:

| Piece | Plan | Count |
|---|---|---|
| GLENMORE8 B (`1525303464`) | 4,976 | 5,119 (site) |
| Exit to Macleod (`40253559`) | 1,389 | **807** (2026 turning count: 541 left, 266 right) |
| GLENMORE7 B (`1389218070`, under the Macleod bridge) | 3,587 | 3,587 (site) |
| Exit to 5 Street (`1570329825`) | 1,400 | 1,218 (2024 turning count) |
| West edge of the map (`276917739`) | 2,187 | no site |

- There is one exit and no entrance between the two sites. So the ramp's plan is always GLENMORE8 B minus GLENMORE7 B.
- The targets ask for 5,119 − 3,587 = **1,532** on a one-lane ramp counted at 807. The ramp guard stops the sampler at 1,400, so GLENMORE8 B is planned 132 to 143 short.
- **All 29 plans I read have 1,389 to 1,400 on this ramp:** main, the ten `arm*` builds and the 18 review 28 builds. In the 21 where I also read the sites, GLENMORE7 B is planned at exactly 3,587 and GLENMORE8 B at 4,976 to 4,987. The ramp total is not a choice the sampler makes.
- With the total fixed at 1,400, the left and right must share 593 cars the count does not have. How they share them is the lottery of finding 1.

Eastbound is the same shape:

| Piece | Plan | Count |
|---|---|---|
| GLENMORE7 A (`200363292`, the west entrance) | 4,045 | 4,045 (site) |
| On-ramp from 5 Street (`4790331`) | 424 | – |
| On-ramp from Macleod (`314490063`) | **1,353** | **577** (2026: 357 from southbound, 220 from northbound) |
| GLENMORE8 A (`45409785`) | 5,822 | 5,772 (site) |

- The on-ramp's 1,353 is 805 from Macleod northbound (count 220) and 538 from Macleod southbound (count 357).
- The eastbound exit to Macleod has the right total and the wrong split: 945 planned against 986 counted, but 894 turn left and 51 right where the count has 523 and 463.
- Review 19 listed the two ramp lefts and the southbound left as over their counts and left them, because "on main's demand the ramps really are asked for" those figures. The reason they are asked is this step in the targets.

**In all, the plan sends 2,742 cars an hour over these two ramps where the 2026 count has 1,384.**

### 2b. Which number is wrong

I could not settle it from the files, and it needs settling before the fix.

- The turning count is a 24-hour count of the ramps themselves from November 2026. The four Glenmore section targets are "assumed 50/50" splits of daily totals.
- Glenmore between 5 Street and Macleod has a side road for the ramps as well as the through lanes (review 17, item 6). The model cuts it: the eastbound exit to Macleod comes in as its own entrance `1570331000` (945 planned, 986 counted), and the westbound on-ramp from Macleod leaves as `53655597`.
- **The two GLENMORE7 sites are not on matching pieces.** A is on the through lanes at the west edge, before the 5 Street on-ramp joins. B is under the Macleod bridge, before the 5 Street exit leaves. The westbound piece that mirrors A is `276917739` (2,187 planned). The eastbound piece that mirrors B is `1269839274` (4,469 planned).
- If the City's 3,587 belongs on the piece that mirrors A, the bridge piece should carry about 3,587 + 1,218 = 4,800. That leaves 320 for the Macleod exit, which is under its count. If 3,587 belongs under the bridge, the exit must be 1,532. Neither equals 807.
- This is the fault reviews 18 and 28 found at BLACKF6: a site on the wrong side of a ramp. Here it also overloads a signal.

### Fix

1. **Ask the count audit one question:** where on the ground is the City's GLENMORE7 counter, and does its total include the ramp side road? That decides the edge for each direction.
2. **Then build once with the four ramp movements as turn targets** (541, 266, 357, 220) and the GLENMORE7 sites on the pieces the audit names.
3. **Expect, on paper:** GLENMORE8 B falls to about 4,400 if GLENMORE7 B stays where it is (GEH 10; it fails in every seed today anyway, at 4,637), or GLENMORE7 B's target rises to about 4,300 on its present edge. Either way one Glenmore site reads worse on paper before the run reads better.

**Verify:** the plan on `40253559` and on `314490063` within 15% of 807 and 577, and the wait on the two ramp lefts (96 s and 150 s a car in review 19) under one cycle.

---

## 3. The review 28 arm on paper, all 18 builds

Review 29 read five of these files. All 18 now exist. Plans for 4–5 pm; "median" is over the nine builds.

| What review 28 asked for | Count | Main today | Baseline builds | Arm builds |
|---|---|---|---|---|
| Fairmount northbound at Flavelle (`172500735#6`) | 237 | 29 | 10–376, median 33 | **239 in all nine** |
| 58 Ave westbound entrance (three stubs) | 1,079 | 595 | 1,065–1,684, median 1,460 | **1,079 in all nine** |
| Starts on the ramp `9608497` | 300–382 | 1,282 | 652–1,204, median 1,077 | **382 in all nine** |
| Cars out of 71 Ave SE (`-202727239`) | 530 | 0 | 0–298, median 117 | 0–322, median 175 |
| BLACKF2A A (`32098433#0`) | 1,506 | 619 | 481–1,381, median 930 | 686–1,346, median 984 |
| Northbound left at 53 Ave (`-4450423#11`) | 62 | 468 | 62–417, median 245 | **131–358, median 184** |
| Turnaround at the cut end of 42 Ave SE | 0 | 375 | 116–446, median 302 | **274–356, median 327** |
| Starts on the 46 Ave slip `251569759` | 109 | 311 | 228–474, median 397 | 305–432, median 349 |
| Paper score, main's site file | | 55 | 54–57, median 56 | 52–55, median 55 |
| Paper score, the review 28 site file | | 56 | 54–56, median 55 | 54–58, median 56 |

Four things to act on before the runs are read.

**The 71 Ave pocket is one third filled.** One arm build (`s7`) has no car on it and two have 78. The target is in the fit; the pool does not have the routes, or the trip-end ceiling holds them (finding 4).

**BLACKF2A A did not move.** The arm's median is 984 and the baseline's 930, against 1,506. The turn shares at 42 Ave are not being met. The next row but two says why.

**The 53 Ave U-turn came back as a loop.** In the arm's network the link `-4450423#11` leads only west onto 53 Ave, so the U-turn is gone. The cars are not.
- 131 to 358 an hour still turn left there (count 62).
- 99 to 185 of them in each build start on the 58 Ave westbound right-turn slip `254240230`. They go north on Blackfoot, turn left at 53 Ave, and 75 to 164 come back south along 5 Street SE (`-32091792#*`) to leave by Macleod south, Blackfoot south, Southland or Heritage. To the Blackfoot south exit that is 3.9 km for 2.8 km.
- They are southbound cars. The right-turn slip has a target of 208 and nothing says its cars must go north, so the sampler fills it with them. Review 28 warned a repair would do this; the refit does it too.
- The arm's re-timed signal will size the 53 Ave phase for them again.

**A second turnaround is in every build, and in main.** `251569759` → Blackfoot northbound → right onto 42 Ave SE (`198385060`, `453229249`) → U-turn where the map cuts 42 Ave → back to Blackfoot (`453229248#0`) → left onto Blackfoot southbound. Nine routes, 373 cars an hour in main.
- The build keeps U-turns at dead ends on purpose, and the cut end of a street is a dead end to it.
- Review 16 found this (377 an hour, "repaired U-turners"). It was never removed.
- **It is review 28's turn mix.** Review 28 measured 372 right turns from Blackfoot northbound onto 42 Ave against a count of 196, and blamed turn shares. In the plan 375 of the 379 cars on that right turn are this turnaround, and they are every car on the 42 Ave westbound approach. A right-turn share of 17% still lets the sampler use it.
- It passes BLACKF3 B, BLACKF4 B and BLACKF5 B, as the 53 Ave U-turn does, so those three sites are propped by it.

### Fix

1. **Drop from the candidate pool any route that drives one named street in both directions for more than 150 m each way.** In main that is 1,588 cars an hour: 1,052 on Blackfoot (the 53 Ave U-turn, this turnaround, and 200 through the Glenmore interchange), 282 and 231 on Glenmore (review 28's freeway U-turns), 23 elsewhere. It is review 14's "uses both directions of one road" rule, which `--od-sanity` was meant to carry. It catches the loop by 5 Street SE only if the test is on heading, not on street name, so add: drop a route whose start and end are both south of a point it passes more than 300 m north of (and the same for the other three directions).
2. **Ban the turnaround at cut ends of main roads** (`453229249` → `453229248#0`, and the same shape wherever a secondary or tertiary road is cut within 250 m of the map edge). A cut end is an entrance and an exit, not a place to turn round.
3. **Give the 58 Ave slip a destination share,** not only a total: its cars turn right, so they pass BLACKF4 A.

**Verify, per build and on paper:** cars on `-4450423#11` under 100, cars making `453229249` → `453229248#0` zero, starts on `251569759` near 109, and the three northbound shares at Blackfoot & 42 Ave within 5 points of 12 / 72 / 17.

---

## 4. Local trips have no direction, and Blackfoot southbound is short by a district

### 4a. Which way local trips run at 4 to 5 pm

Trip ends on local streets inside the map (residential and unclassified, map-edge stubs left out), by 500 m cell. A cell is "residential" or "industrial" by which kind of street makes up two thirds of it.

| | Cells | Street km | Starts | Ends | Share starting |
|---|---|---|---|---|---|
| Residential cells | 54 | 86 | 4,532 | 4,342 | **51%** |
| Industrial cells (Manchester, the Blackfoot side) | 20 | 20 | 2,095 | 2,342 | **47%** |

- `build_demand.py`'s own comment gives a house 37% out and 63% in for the PM peak hour. A workplace at 4 pm is close to the reverse: most of its trips leave.
- The plan has both near 50/50. In 16 residential cells more cars leave than arrive; in 8 industrial cells more arrive than leave.
- 17 of the 54 residential cells send out more than the comment's house ceiling of 48 cars per km of street. The worst four send 156 to 248 per km.
- Review 28 said this about the 71 Ave pocket. It is the whole map.

### 4b. The district between Macleod and Blackfoot does not empty

- Local streets between Macleod and Blackfoot, north of Glenmore: **2,429 starts and 2,532 ends.** At quitting time the model's industrial district is a net destination.
- The counts say otherwise. Across the north edge and the line just north of Glenmore, summing Elbow, Macleod and Blackfoot:

| | In from the north | Out to the south | In from the south | Out to the north | Net out |
|---|---|---|---|---|---|
| Counts | 5,343 | 8,244 | 3,961 | 4,021 | **+2,961** |
| Plan | 5,041 | 6,982 | 3,917 | 3,134 | **+1,158** |

- These lines run the full width, Elbow to Blackfoot, and leave out the east and west faces, so this is not the whole balance. But the gap of 1,800 is the size of the Blackfoot shortfall.
- **Southbound at Glenmore:** ELBOW6 B, MACLEOD14 S and BLACKF5 B count 8,244; the plan has 6,982 (−15%) and the run 6,506 (−21%). Elbow and Macleod are on their counts on paper. All 1,262 missing cars are on Blackfoot.
- South of Glenmore the same: MACLEOD15 S, BLACKF6 B and FAIRMOUNT2 B count 6,806; the plan has 5,732 (−16%). (BLACKF6 B sits before an on-ramp, review 18, so read this line as rough.)
- **So this is not route choice.** Moving cars between Macleod and Blackfoot cannot fix a line whose total is short. The cars are missing at their origin, and the origin is the district that ought to be emptying.
- BLACKF4 B, 5 B, 6 B and 7 B (four failing sites) and the two U-turns of finding 3 (which exist to feed them) are the consequence.

### Fix

1. **Two trip-end rates instead of one.** Keep the house rate for cells of residential streets. For cells of unclassified streets use a workplace rate with most trips leaving (the ITE industrial rates are about four fifths out in the PM peak; look the figure up before using it), and no arrival ceiling tied to the house rate.
2. **Give the district its exits as targets:** the 58 Ave eastbound right onto Blackfoot southbound (891 counted, 45 simulated in review 28) and the 58 Ave westbound left (611). Review 28 listed both; this is why they matter beyond one junction.
3. **Add the two southbound lines to the build log:** Elbow + Macleod + Blackfoot at Glenmore, plan against count. A sampler that fills Macleod and starves Blackfoot shows there at once.

**Verify:** industrial cells over 65% starting; the southbound line at Glenmore within 5% on paper; BLACKF5 B's plan over 3,800 with no car from either turnaround.

---

## 5. The 42 Ave arrow: what moved, and what to watch

### 5a. No site newly fails

`r28_lead` against `r28_base`, seeds 6–10, 5-seed means.

| Site | Count | Base | Lead | Per-seed change | Reading |
|---|---|---|---|---|---|
| 42AVS2 B | 1,122 | 1,032 | 1,114 | +92, +91, +66, +67, +95 | Target hit |
| 42AVS2A B | 935 | 848 | 931 | +95, +94, +58, +71, +97 | Target hit |
| 42AVS2B B | 940 | 417 | 503 | +98, +78, +66, +93, +95 | Better, still far |
| BLACKF3 A, 4 A, 5 A | | | +54, +53, +49 | every seed up | All pass, closer to count |
| GLENMORE8 B | 5,119 | 4,683 | 4,637 | −21, −2, −70, −42, −98 | **Worse in every seed** (GEH 6.2 → 6.9) |
| BLACKF4 B | 2,820 | 2,303 | 2,267 | −46, −60, −11, −34, −26 | **Worse in every seed** (10.2 → 11.0) |
| MACLEOD13A N | 1,561 | 1,775 | 1,737 | −57, −31, −24, −12, −68 | 1 → 5 of 5, by 0.2 to 0.5 of GEH in four seeds |
| MACLEOD14 S | 2,594 | 2,407 | 2,391 | −42, +8, +1, −8, −36 | Still 5 of 5; seed 6 at GEH 4.8 |

- **The pattern is a route change, not only a signal gain.** About 40 to 50 cars an hour that used to reach Macleod north of 42 Ave by Glenmore westbound and Macleod northbound now come up Blackfoot and along 42 Ave. Blackfoot northbound gains them, and Glenmore westbound and Macleod northbound lose them. Cars re-routed while driving fell from 3.2% to 2.4% in seed 6.
- That is why MACLEOD13A N passes: it was 214 over its count, and it lost 38.
- Delay: the seven pieces of 42 Ave westbound up to Macleod fell from 44 to 20 veh-h. The whole map fell from 1,549 to 1,499.
- 39 Ave SE westbound lost its queue as well (9.8 → 1.1 veh-h on three pieces), a gain nobody aimed for.

### 5b. 42 Ave eastbound: 14 s, and the plan wants more

- The arrow's 26 s came out of the phase 42 Ave eastbound shared. Eastbound (`460895709#0`, one lane) now has 14 s in 150: room for about 170 cars an hour.
- Today 126 arrive and all are served. Their wait rose from 15 to 37 s each.
- **Main's plan asks 369,** and 339 of them start at the Elbow north entrance. The missing 240 are among the 953 cars waiting outside there. Review 27 raised this when the arm was designed; the number is now on main.
- In the review 28 builds the plan there runs from 21 to 397. Nine of the 18 are over 170.
- So the day the Elbow entrance is fixed, or one of those builds is adopted, 42 Ave eastbound becomes a new queue 500 m from three count sites (42AVS2 A, 2A A, 2B A: all short today, by the same 240 cars).

### 5c. Six sites within GEH 0.8 of the line

Per seed, `r28_lead`: ELBOW4 B 4.5–4.8, GLENMORE7 B 4.5–4.8, ELBOW5 B 4.2–4.6, MACLEOD13A N 3.1–4.8, MACLEOD14 S 3.4–4.8, BLACKF7 A 3.1–4.4. Review 27 listed the first three. That is 8 points of the 67 resting on margins of 10 to 50 cars an hour.

### Fix

1. Make `LEAD_SPLITS` depend on the plan: keep 26 s only while the plan on `460895709#0` is under 150; above that, give eastbound its share back. One condition.
2. In every demand test, print served against planned on `460895709#0` beside the score.
3. Quote the headline with the count of sites inside the line by less than GEH 0.8.

**Verify:** on any build that plans over 170 there, the eastbound wait stays under one cycle and 42AVS2 B stays within GEH 2.

---

## 6. The rebuilt pages

### 6a. Numbers checked against `r28_lead`

| On the page | From the runs |
|---|---|
| 67% within GEH 5, 66–67% across the 5 runs | 65.8, 65.8, 67.1, 67.1, 67.1; mean 66.6 |
| 77% within GEH 10 | 76.7 in every seed |
| 48 of 73 pass in every run | 48 |
| This run: 48 match, 8 close, 17 miss | seed 6: 48, 8, 17 |
| "None of the 24" misses is over its count | 24 misses on the mean, none over |
| 953 waiting at Elbow, of 1,424 | 953 and 1,424 in seed 6 |
| 8 of the 80 cars moved on were in the wrong lane | 51 jam + 21 yield + 8 wrong lane = 80 |
| 42 Ave westbound 1,114 from 1,032 (count 1,122); 931 from 848 (count 935) | the same |
| Run by run +0, +0, +3, +1, +3 points | 0, 0, +2, +1, +2 sites |
| Departures 6,800–8,200 per quarter-hour, highest 4:30–4:45 | 6,821 to 8,176, highest 4:30–4:45 |
| Start lane "best" for 77,341 cars, "free" for 38,130 | the same |
| Run, network and route stamps | `r28_lead_s6`, `18c0e082f6c6`, `0584414be213` |

Every one matches. The Dec 24 entry says "within run-to-run noise" and does not carry over "every seed up", as review 30 asked.

### 6b. Two typed sentences that are not true

- **"The City's turning counts at intersections are used to time the signals."** `estimate_timings.py` reads turning flows from the demand's routes and nothing else; the file never opens the turning counts. The counts set the direction split of the site targets. Review 19's second finding is exactly that the signals follow the plan and the plan's turns are not the City's. At Glenmore & Macleod the difference is a factor of two (finding 2).
- **"Within each hour departures are spread at random."** Each route's cars are evenly spaced: on the largest route the gap is 1.08 s with a spread of 0.004 s. Because each route's last car leaves one gap before the hour ends, the last five minutes of each hour are thin: 1,957 cars at 3:55–4:00 against about 2,460 in the five-minute blocks before, and 2,215 at 4:55–5:00 against about 2,700. Review 10 found this dip. It is still in main's demand, and the page describes it away.

### Fix

- Say what is true: "The signals are timed from the model's own trips, not yet from the City's turning counts", and "each route's cars are evenly spaced through the hour".
- Fix the dip in the next demand build (review 10: `--write-flows poisson`, or no flows), and have the build fill the sentence from the route file.

---

## The five most valuable next actions

1. **Guard the Glenmore westbound off-ramp left at 720 an hour in `build_demand.py`, and screen every existing build on it** (section 1). It needs no SUMO time and removes the 15 to 20 point lottery from every later demand test. Log the table in 1c before the review 28 scores are read.
2. **Settle the GLENMORE7 counter's place with the count audit, then build with the four ramp movements at Glenmore & Macleod as targets** (section 2). This removes the reason the ramp is at its cap.
3. **Three additions to the review 28 arm before it is judged:** the both-directions rule in the pool, no turnaround at cut ends of main roads, and a destination share on the 58 Ave slip (section 3). Without them the arm keeps two U-turns that prop three Blackfoot sites.
4. **A workplace trip-end rate for industrial cells, and the southbound screenline in the build log** (section 4). This is where Blackfoot's missing 1,260 cars come from.
5. **Tie the 42 Ave lead to the eastbound plan, and correct the two page sentences** (sections 5b and 6b).

## Not checked

- **Nothing was simulated.** Every "expect" is arithmetic from plans, counts and green times. The jam line (897 clean, 978 jammed) comes from ten builds in which the sampler seed and the split move together; the timeline supports the cause but one targeted build would prove it.
- The review 28 builds had no runs when I read them. Section 3 is paper only.
- Where the City's GLENMORE7 counter is. Section 2b says what turns on it.
- The east and west faces of the district in 4b. The net figures are for the north and south faces only.
- The industrial trip rate. I gave the direction from memory and no number.
- Per-car figures (never in, re-routing, the 80 moved-on cars) are from seed 6 alone.
- Land use is read from street type, since the map extract carries no land-use tags. Chinook Centre and the Macleod strip are "secondary" frontage and fall outside the cell table.
- The jam map's "2.2 km" and "1.1 km", the drive-it trips and the viewer. Review 30 covered how they are made; I checked only that the stamps name `r28_lead_s6`.
- The eastbound ramp left at Glenmore & Macleod (894 planned against a capacity of 888 in review 19). It did not start the jam in the builds I read, but it is as close to its limit as the westbound one.
