# Independent review 32 of the Macleod model: the signals against the current demand, the Glenmore off-ramp left that sets off the jam, and the 42 Ave arrow

Written against main at `b1d13ae` (42 Ave westbound left arrow adopted, 67% GEH<5 on seeds 6–10, page wording corrected after review 31).

## What I had, and what I did

- **Nothing was simulated and nothing was built.** Every figure is read from the frozen network `18c0e082f6c6`, the routes `0584414be213`, the signal file `f18d5ab416eb`, and the runs `r28_lead` and `r28_base`.
- **Car-level figures are from seed 6 only** (`r28_lead_s6`, `r28_base_s6`), the one seed with per-car exit times and lane data. For each car I took the time it left each road piece, which gives cars served per movement, the wait on the approach, and where in the signal cycle each car crossed the stop line.
- **Counts:** the City turning counts (CalTRACS) at Glenmore & Macleod (Nov 23, 2026) and Macleod & 42 Ave (Aug 23, 2022).
- **Earlier reviews:** I read 19, 24 and 31 in full, the summaries of the rest, and searched all of them for every edge id and idea below. Where something was seen before, the review is named.
- "Plan" means cars in the route file. "Served" means cars that crossed the stop line. Flows are cars per hour, 4–5 pm, unless a time is given. Paper capacity is 1,800 cars per lane per hour of green.

## Summary, ranked

| # | Finding | Kind | Size |
|---|---|---|---|
| 1 | **Glenmore & Macleod is a single-point interchange, and the model runs its two off-ramp lefts one after the other. In the model's own conflict table only one lane pair of the four conflicts.** The two ramps hold 71 s of the 150 s cycle. Letting each ramp's inner lane run in both ramp phases lifts the westbound ramp left from 720 to about 1,210 on paper, and the eastbound one from 888 to about 1,300, with no second taken from Macleod | Signal layout | Moves the jam line of review 31 (about 900) above every helper build read so far (highest 1,096). Removes the 15 to 20 point lottery from the signal side |
| 2 | **131 to 141 cars an hour use both ramp lefts in one trip.** They leave Glenmore westbound, turn left at the signal, loop round 67 Ave SW and 4A Street SW, come back through the same junction and leave by the westbound on-ramp. They are 19% of the plan on the jam-trigger left. Without them the plan is 568 to 601, against a count of 541 | Demand, at one signal | The cheapest way to bring main's own plan off the line. No earlier review has it |
| 3 | **Three movements at Glenmore & Macleod are starved in the last 45 minutes today.** Macleod northbound left: 219 served of 294, wait rising from 59 s to 284 s. Eastbound ramp left: 199 to 209 a quarter-hour against 223 planned, wait 128 to 135 s. Westbound ramp left: wait 107 s | Signal splits | No count site fails on these today. This is the queue that tips over in the helper builds |
| 4 | **The westbound ramp's cars sit in one lane of two.** On the two-lane pieces before the split, the kerb lane carries 285 cars a quarter-hour and the other 55 to 84. Each red stores about 91 m of left-turners per lane where 65 m is free of the right-turners, so the "free" right turn is blocked each cycle: its time on the ramp doubles from 22 s to 44 s by 4:45 | Lanes feeding a signal | Why the jam starts at about 900 and not at the 1,400 the ramp could carry |
| 5 | **The 42 Ave arrow is fully used and broke nothing in the signal file.** The left passes 393 an hour (plan 403) and the arrow is busy to its last 4 s. Macleod's greens and the offset did not move. But 18 s of that cycle serve one planned car an hour (the northbound lag arrow), while 42 Ave eastbound has 14 s | Signal splits | 8 s can go to 42 Ave eastbound without touching the arrow or Macleod southbound |
| 6 | **There are no detectors and no actuated signals to misconfigure.** All 74 plans are fixed-time. SUMO's two signal warnings in the run name netconvert's unused program, not the one in use | Check | Nothing to fix |

**What is sound** (so nobody rechecks it):
- **The committed signal file is the tested one.** `timings_estimated.add.xml` on main, the frozen `f18d5ab416eb` and the file `r28_lead` ran are byte-identical, and the lock names the same hash.
- **The plan in use is the one in the file.** At both junctions below, cars cross the stop line inside the green windows of the `estimated` program with its offset, to the second.
- **The newest commit (`b1d13ae`) touches page text only.** Both sentences review 31 flagged now say what the code does.
- **Cycle lengths** are as reviews 13, 15 and 19 left them: 40 plans at 150 s, 33 at 120 s, one at 122 s.
- **Macleod southbound into Glenmore arrives on green.** The through lanes discharge at full rate for the first 24 s and then pass arrivals; the platoon from 61 Ave shows 12 to 24 s into the green.
- **Cars leaving the westbound ramp left meet the next signal south (71 Ave) on green:** 12 s mean delay over 303 m, against 22 s for Macleod's own through cars.

---

## 1. Glenmore & Macleod: the two ramp lefts do not need separate phases

### 1a. What the plan does now

Signal `joinedS_2103349249_…`, 150 s, offset 97. Second of cycle, green, and what runs:

| Start | Green | What runs |
|---|---|---|
| 0 | 53 s | Macleod through both ways, lefts on yield |
| 57 | 14 s | Macleod left arrows |
| 75 | 30 s | Westbound off-ramp left, two lanes (`458089290#0`) |
| 109 | 37 s | Eastbound off-ramp left, two lanes (`464635541#0`) |

`HAND_PHASES` in `estimate_timings.py` (lines 57 to 66) says why the ramps are apart: "their lefts cross inside the junction: netconvert 'Intersecting left turns'".

### 1b. What the junction is

- The real junction is a single-point urban interchange. Wikipedia's Glenmore Trail and Macleod Trail articles both list it as one, and the map extract in the repo has the shape: both ramp stop lines, both Macleod left bays and four signalled crossings on islands, all within 55 m.
- At a single-point interchange the two off-ramp lefts are opposing left turns. They pass each other and run in one phase. The usual plan has three phases (arterial through, arterial lefts, ramp lefts), not four.
- **The model's own conflict table agrees for three lane pairs of four.** In the frozen network, junction `cluster_2818419609_…`, links in junction order: 0 and 1 are the westbound ramp's two lanes, 6 and 7 the eastbound ramp's.

| | Eastbound ramp, kerb lane (link 6, signal index 12) | Eastbound ramp, inner lane (link 7, signal index 13) |
|---|---|---|
| Westbound ramp, kerb lane (link 0, signal index 6) | **conflict** | clear |
| Westbound ramp, inner lane (link 1, signal index 7) | clear | clear |

- Request rows: link 0 foes `111101111100`, link 1 `111100111100`, link 6 `111100111101`, link 7 `111100111100` (read right to left). The one conflict is the two kerb-lane paths touching where the joined junction draws them; it comes from the join, not from the road.

### 1c. What it costs today

- 71 s of each cycle (30 + 4 + 37) go to two movements that could share about 41 s.
- Every critical movement at this junction is at 0.9 to 1.1 of its green on the plan (review 24, section 4c). That is why reviews 19 and 24 found nothing to give the ramps.
- On the counts a three-phase plan is not tight at all: southbound through 1,761 (0.33 of three lanes), ramps 541 and 523 (0.15 together), Macleod lefts 357 and 294 (0.20). With 12 s lost that fits in 120 s with a quarter to spare.

### Fix, in two steps

**Step A: overlap the inner lanes. One hand edit, no rebuild, no SUMO warning expected.** In a copy of the signal file, change four state strings of this signal and run it with `-t`:

| Start | Seconds | Now | Test |
|---|---|---|---|
| 75 | 30 | `GGGGGGGGrrrrrrrrrr` | `GGGGGGGGrrrrrGrrrr` |
| 105 | 4 | `GGGGGGyyrrrrrrrrrr` | `GGGGGGyGrrrrrGrrrr` |
| 109 | 37 | `GGGGGGrrrrrrGGrrrr` | `GGGGGGrGrrrrGGrrrr` |
| 146 | 4 | `GGGGGGrrrrrryyrrrr` | `GGGGGGryrrrryyrrrr` |

- Each ramp's inner lane is green for 71 s; each kerb lane keeps what it has.
- **Paper capacity:** westbound left 720 → 1,212; eastbound left 888 → 1,296. Nothing else at the junction changes by a second.
- **Against the jam line.** Review 31: clean at 897 or under, jammed at 978 or over, highest build 1,096. The ramp left discharges faster than paper in the run (about 1.2 cars a second over the two lanes, so 30 s passes about 800 an hour, as review 31 measured). On that rate the test plan passes about 1,400.
- **The risk is lane choice.** Today the two lanes discharge 79 and 97 cars a quarter-hour. For the full gain, about 70% must use the inner lane. Drivers here change lane for speed lazily (`lcSpeedGain` 0.5), and the cars arrive mostly in the kerb lane (finding 4). If the split stays near 45/55 the gain is about half.

**Judge it on:** cars served on `458089290#0` by quarter-hour, the lane split on `464635539`, the right-turners' time from `40253559` to `40253562` (22 s when free), and speed on `40253559` staying over 40 km/h to 5:00. Then rerun one jammed helper build (`arm0_base_s43`, 1,060 on the left) with it: the east entrance should admit all 4,521.

**Step B: give the freed green to the starved movements (finding 3).** With step A in, try 53 / 22 / 26 / 33 in place of 53 / 14 / 30 / 37: the Macleod left arrows gain 8 s, and the ramps still have 1,068 and 1,152 on paper.

**Later, if step A works:** one ramp phase. That needs the two kerb-lane paths drawn so they do not touch (a connection shape in `build_network.py`), then three entries in `HAND_PHASES`. It frees about 30 s for Macleod.

---

## 2. A loop through both ramp lefts, 131 to 141 cars an hour

**The route.** Glenmore westbound → off-ramp `40253559` → left at the signal onto Macleod southbound (`458089290#0`) → 49 m later, right onto 67 Ave SW (`1560907165#0`, `#1`) → 4A Street SW (`-1560907166#1`, `#0`) → the last 119 m of the eastbound off-ramp (`455709532`) → back into the junction (`217179248`) → the U-turn lane `200345617` → the westbound on-ramp → out of the map on `53655597`.

| | 3–4 pm | 4–5 pm |
|---|---|---|
| Cars on this loop, plan | 141 | 131 |
| Plan on the westbound ramp left | 709 | 732 |
| The same without the loop | 568 | 601 |
| Count (Nov 2026) | – | 541 |

- In `r28_lead_s6` 258 of them drove it in the two hours. They start at the Blackfoot north entrance (130), the Glenmore east entrance (80) and the 58 Ave westbound double left (48).
- **No driver makes this trip.** A car on Glenmore westbound that wants the collector road toward 5 Street stays on Glenmore and takes the 5 Street exit. The loop exists because `53655597` is a cut end of the collector (review 17, item 6) and this is the only way to reach it from the east.
- It is how the sampler spends part of the 593 cars that review 31, section 2, found the Glenmore targets push onto this ramp beyond its count.
- The loop cars are also 131 of the 641 planned on the westbound on-ramp exit. The count there is about 1,017 (723 from Macleod southbound, 294 from northbound); the plan has 325 and 185 from those two.
- The loop feeds the eastbound ramp approach as well: 4A Street SW puts 301 cars an hour onto `455709532` (the loop, and about 170 that start on 67 Ave SW; review 14 listed that street as a source).
- Review 31's "both directions of one named street" rule does not catch it: the ramps have no names.

### Fix

1. **Drop from the candidate pool every route that contains both `458089290#0` and `217179248`** (and the mirror, `464635541#0` followed by `464635539`). As a general rule: no route enters the same signal group twice with other roads in between.
2. **Give the sampler the ramp's two turns as targets** (541 left, 266 right), as review 31 asked. With the loop gone it has 131 fewer cars to place.
3. **Screen every existing build on paper** for this loop beside review 31's one-line check. A build's left may be over the line only because of it.

**Verify:** plan on `458089290#0` under 620 in both hours with no other change, and no car on `1560907165#1` that came from `460544435`.

---

## 3. Glenmore & Macleod today: three movements starved in the last 45 minutes

`r28_lead_s6`. Cars served, then mean wait on the approach, by quarter-hour of crossing.

| Movement | Green | 4:00 | 4:15 | 4:30 | 4:45 | Plan a quarter |
|---|---|---|---|---|---|---|
| Macleod northbound left | 14 s arrow | 69, 134 s | 54, 157 s | 49, **236 s** | 47, **284 s** | 74 |
| Eastbound ramp left | 37 s | 202, 76 s | 199, **128 s** | 209, 102 s | 201, **135 s** | 223 |
| Westbound ramp left | 30 s | 162, 91 s | 171, 92 s | 178, 107 s | 176, 103 s | 183 |
| Macleod southbound left | 14 s arrow, then yield | 98, 52 s | 81, 100 s | 100, 94 s | 106, 38 s | 135 |
| Macleod southbound through | 53 s | 399, 23 s | 447, 44 s | 459, 58 s | 506, 56 s | 474 |

- **The northbound left passes on its arrow and nowhere else.** Of 219 cars in the hour, about 10 crossed during the 53 s of yield (it faces 1,811 southbound cars in three lanes). The arrow passes 9 a cycle. Its plan and its count are both 294, so the queue grows all afternoon. Review 19 measured 7.8 minutes; it is still the worst wait at the junction.
- **The eastbound ramp left is the one over its green on main's plan,** not the westbound: 894 planned, 811 served, falling behind by 14 to 24 cars each quarter-hour from 4:15. Its queue stands on the ramp's own entrance, so it does not block Glenmore. Review 31 listed it under "not checked".
- **The westbound ramp left has some green to spare, but not in the right lane.** Crossings by second of cycle: 96 in the first 5 s of green, then 144, 144, 142, then 111 and 46 in the last 10 s. The queue runs out in one lane before the other (finding 4).

### Fix

Step B of finding 1. If step A is not taken, there is no second to move here: on the plan the four phases need 0.35 + 0.09 + 0.20 + 0.25 of the cycle and have 0.89.

---

## 4. The westbound ramp fills one lane and blocks its own free right turn

In driving order, `r28_lead_s6`, cars per quarter-hour at 4:30:

| Piece | Lanes | Kerb lane | Next lane | Third |
|---|---|---|---|---|
| `40253559` (one lane, 74 m) | 1 | 347 | | |
| `464635546#0` (49 m) | 2 | 287 | 55 | |
| `464635546#1` (22 m) | 2 | 262 | 79 | |
| `464635545` (59 m): right, left, left | 3 | 163 | 81 | 97 |
| Stop line `464635539` | 2 | | 83 | 95 |

- The kerb lane of `464635546#1` leads to both the right-turn lane and the first left lane. The other lane leads only to the second left lane and runs under 5% occupancy until 4:15.
- **Storage.** The left has 65 m to itself per lane (`464635539` and `464635545`). A 120 s red at 732 an hour stores 24 cars, 12 a lane, about 91 m. So in every cycle the first left lane's queue reaches back into the lane the right-turners need.
- **What it does.** Right-turners' time from the ramp start to the split: 22, 22, 23, 21, 23, 28, 39, 44 s by quarter-hour. Ramp speed falls from 46 to 27 km/h and the mainline's kerb lane from 60 to 36 km/h in the last half-hour. That is main's own demand, 8 to 12% under the jam line.
- At 978 lefts an hour the red stores 122 m a lane, and the two-lane part of the ramp is 137 m long. So the jam line sits where the stored queue reaches the one-lane piece, not where the green runs out.

### Fix

1. Step A of finding 1 helps most: the second left lane gets 71 s of green and its queue empties, so cars have a reason to use it.
2. **Check the photo for how the third lane is added on `464635545`.** If the right-turn lane opens on the kerb side as a new lane, the feed should be kerb lane → right and first left, next lane → both lefts. One connection line.
3. A shorter red also works: serving the ramps twice in the 150 s cycle halves the stored queue to about 48 m. It costs Macleod southbound its single 53 s band, so try it only if step A does not clear the right turn.

**Verify:** the right-turners' time stays near 22 s through 5:00, and the two lanes of `464635546#0` carry within a factor of two of each other.

---

## 5. Macleod & 42 Ave after the arrow

### 5a. The signal file

- The lead went in where the shared phase was. Macleod's three phases, their 88 s and the offset (27) are the same in `fab734d9eeeb` and `f18d5ab416eb`, so the southbound wave is untouched.
- SUMO's log for `r28_lead_s6` has no warning about the `estimated` program at this signal. The one it prints there names program `0`, netconvert's, which is not in use.

### 5b. What the arrow does (seed 6, base → lead)

| | Base | Lead |
|---|---|---|
| Westbound left, served | 299 | 393 (plan 403, count 217) |
| Time on the last 38 m | 89 s | 58 s |
| Eastbound through, served | 108 | 106 (plan 344, count 114) |
| Time on the last 30 m, eastbound through | 10 s | 32 s |
| Eastbound left (yield), served | 24 | 24, 67 s each |

- **The arrow is full.** Crossings in 4 s steps through the 26 s arrow, after a first 24: 48, 48, 52, 60, 54, 38, then 44, 19, 4 and 2 on the 14 s of yield. Per cycle 8 to 19 cars. So 26 s is not too long for today's plan, and a build that plans more than about 410 lefts will queue again.
- **Eastbound is at its limit cycle by cycle:** 3 to 8 cars a cycle on a green that fits 7. Review 31 gave the hour figure (126 against room for 170).

### 5c. 18 s for one car an hour

| Phase | Seconds | Serves, plan | Count |
|---|---|---|---|
| Southbound lead (left arrow with southbound through) | 14 | 52 lefts | 296 |
| Macleod both ways | 70 | | |
| Northbound lag (left arrow with northbound through) | 14 + 4 yellow | **1 left** | 53 |
| Westbound lead | 26 | 403 lefts | 217 |
| 42 Ave shared | 14 | 344 eastbound through | 114 |

- The lag is 14 s because it carries through cars and so gets the walk minimum. Its only job is the arrow, and an arrow's minimum is 6 s (`MIN_ARROW`), which passes 72 an hour: enough for the plan's 1 and the count's 53.
- Northbound through does not need those seconds: 1,444 served on room for 3,168.

### Fix

Hand-time the northbound lag to 6 s, the way `LEAD_SPLITS` fixes the lead, and give the 8 s to the shared 42 Ave phase (14 → 22 s). Eastbound room goes from about 170 to about 265 an hour. This is on top of review 31's rule (give eastbound its share back when its plan passes 150), and takes nothing from the arrow or from Macleod southbound.

**Judge it on:** eastbound time on `460895709#0` back under 20 s, 42AVS2 B within GEH 2, and MACLEOD13A N (GEH 3.1 to 4.8 by seed) not crossing the line.

---

## 6. Detectors, actuated logic, and the estimator's numbers

- **None exist.** All 74 `tlLogic` entries are `type="static"`. The run's extra file holds three edge and lane outputs and nothing else. Nothing in `scripts/` writes a detector.
- **Is fixed time a problem here?** At one place, yes in spirit: the real Glenmore & Macleod signal would stretch a ramp phase when its queue is long. Finding 1 gets most of that with a fixed plan.
- **The estimator's 1,800 is low for this turn.** The ramp left discharges at about 2,160 cars a lane an hour of green in the run. So a movement "at 1.0 on paper" has about a fifth in hand, and review 31's guard at 720 is a safe line, not the true one (about 800). Keep 720 as the guard; do not read 0.95 on paper as a queue.
- **Not done from earlier reviews, still worth doing:** `LEAD_SPLITS` is still a fixed 26 s whatever the plan (review 31, section 5); the northbound offsets (review 19, section 6); the cycle mix (reviews 12 and 13).

---

## The five most valuable next actions

1. **Overlap the inner ramp lanes at Glenmore & Macleod** (finding 1, step A). Four state strings in a copy of the signal file, 5 seeds against `r28_lead`, then one jammed helper build. If the east entrance admits all 4,521 on `arm0_base_s43`, the lottery is gone.
2. **Drop the double-ramp loop from the route pool and screen every build for it** (finding 2). Main's left falls to about 570 to 600 with no other change.
3. **Then 53 / 22 / 26 / 33 at the same signal** (finding 1, step B) for the Macleod northbound left and the eastbound ramp.
4. **Northbound lag at Macleod & 42 Ave to 6 s, 8 s to 42 Ave** (finding 5c).
5. **Look at the photo of the westbound ramp's last 130 m** for the lane feed (finding 4), and add the ramp's lane split to what each run prints.

## Not checked

- **Nothing was simulated.** Every "expect" is arithmetic from the plan, green times, the conflict table and one seed's car records.
- **Whether SUMO accepts the four test strings without a warning.** The conflict table says it should. Run SUMO for one second with the file before spending five seeds.
- **How drivers split between the two ramp lanes once one has 71 s.** This decides how much of step A's paper gain arrives.
- **The real signal's phases and times.** That the ramp lefts run together follows from the junction type; I have no City timing sheet.
- **The lane layout on the ramp against the photo** (finding 4, fix 2).
- **Whether 4A Street SW really joins the eastbound off-ramp** where the model has it (301 cars an hour enter there).
- Seeds 7 to 10 at car level. Site flows in reviews 29 and 31 cover them; the waits and lane splits here are seed 6.
- Corridor offsets beyond the two checks under "what is sound". Nothing in the newest commits touches them.

## Sources

- [Glenmore Trail, Wikipedia](https://en.wikipedia.org/wiki/Glenmore_Trail)
- [Macleod Trail, Wikipedia](https://en.wikipedia.org/wiki/Macleod_Trail)
