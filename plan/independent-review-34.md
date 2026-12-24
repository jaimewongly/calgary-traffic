# Independent review 34 of the Macleod model: how the r29 experiments are scored and adopted, the seed rule, and whether the score can reward deleting cars

Written against main at `b1d13ae` (42 Ave westbound left arrow adopted, 67% GEH<5 on seeds 6–10). Main has no commit newer than the one review 33 read. The r29 runs finished, or were still running, while I worked.

## What I had, and what I did

- **Nothing was simulated and nothing was built.** I read finished run folders, route files, signal files and code, and wrote my own scorer in Python. No SUMO, netconvert, duarouter or sampler was started, and no run was stopped or touched.
- **The r29 runs** (in the run folder, not yet in `results.csv` or the log): `r29_base`, `r29_spui` and `r29_noloop` on seeds 1–5, all finished; `r29_42lag` seed 1 finished, seeds 2–5 still running. All figures for the first three are five-seed figures. The 42 Ave lag is one seed and is marked so.
- **My scorer** reads the hourly edge files and repeats `experiment.py`'s arithmetic (the 4–5 pm interval, `entered + departed`, strict GEH < 5, both decision rules). On `r27_base`, `r27_42lead`, `r28_base` and `r28_lead` it matches `results.csv` to the decimal.
- **Files compared:** the three signal files by diff; the two route files car by car (115,471 and 114,882 cars); the committed fitted demand (6,174 flows) against the repaired routes main runs.
- **Earlier reviews:** 29, 31, 32 and 33 in full; 25 to 28 and 30 by summary and by search; 1 to 24 by search for every site, edge and rule named here.
- "Points" are percentage points of GEH<5 on 73 sites; one site is 1.37 points. Flows are cars per hour, 4–5 pm. "Plan" is the route file; "served" is what crossed the edge in the run.

## Summary, ranked

| # | Finding | Kind | Size |
|---|---|---|---|
| 1 | **Seeds are not the problem, and the rule is not what decides.** The same model on 10 seeds passes 48 or 49 sites, and the whole difference is one site, MACLEOD17 N. On the other 72 sites all 10 seeds agree exactly. So five seeds are enough. But the rule's "better" line (2.5 points) needs two sites, no arm since r25 has reached it, and every adoption since has been made outside it as "target hit, neutral on score". All three r29 arms read "neutral" again | Statistics, decision rule | The rule returns no decision for r29. Section 1 |
| 2 | **One site has swung the last four verdicts, and it rewards starving a signal.** MACLEOD13A N is over its count and passes by 24 cars only because the eastbound ramp left at Glenmore & Macleod fails to serve about 95 of its planned cars an hour. `spui` and `noloop` both serve them, and both lose the site (5 of 5 → 1 of 5, and → 2 of 5). The arrow adopted in r28 gained the same site by sending 38 fewer cars past it | Scoring | −1.1 points on any arm that fixes that ramp, for the wrong reason. Section 2 |
| 3 | **`noloop` is a deletion of 589 cars and nothing else, and the score punishes it by the arithmetic of the missing cars: it cannot be adopted "for deleting cars".** GEH<5 −1.9 points, mean GEH +0.16, of which +0.11 is the six sites the deleted cars drove past. It stops just short of "worse" (−2.5, +0.22). The risk runs the other way: every count site that fails is under its count, so the score rewards cars on false routes and resists removing them. BLACKF3 B is left 33 cars above its line | Scoring, demand | Section 3 |
| 4 | **The loop is not a sampler choice. It is made by the repair step.** In the committed fitted demand the 12 flows turn off the ramp and straight onto the on-ramp, over a connection the current network does not have. Repair sends them round the block. So a filter on the candidate pool will not remove the loop, and the next rebuild will put it back. The cars are real Glenmore traffic on a false path; sending them along the mainline is a better arm than deleting them | Demand pipeline | 131 cars an hour, and the next demand test. Section 4 |
| 5 | **What was tested is not yet what would be adopted, for all three arms.** `spui` and the lag are hand-edited signal files; `noloop` is a route file no script in the repo makes; a rebuild re-times every signal from the demand. And r29 cannot show what `spui` and the lag are for, because main's demand does not load either place | Pipeline | Section 5 |
| 6 | Smaller points in the code and the write-up: the "5 of 5 to none" guard misses 5 → 1; "worse" has no check for arithmetic; the headline reads 66% on seeds 1–5 and 67% on 6–10 for one model; the paper screen and the run disagree on which way a deletion moves a site | Code | Section 6 |

**What is sound** (so nobody rechecks it):
- **The comparison is fair on inputs.** All four arms ran the frozen network `18c0e082f6c6`. `r29_base` is `r28_lead`'s exact model (routes `0584414be213`, signals `f18d5ab416eb`) on seeds 1–5, run in the same call as the arms.
- **`spui`'s signal file** (`aaa1d4eea398`) differs from the base in four state strings at Glenmore & Macleod, and they are review 32's step A to the letter. Cycle, offset and every other signal are unchanged.
- **The lag's file** (`b673d03056ee`) differs in two durations at Macleod & 42 Ave: 14 → 6 s and 14 → 22 s. The cycle is still 150 s.
- **`noloop`'s route file** (`7b2ad6553d02`) is main's file with 589 cars removed and nothing else: no car added, none changed, the order kept. Every removed car has both `458089290#0` and `217179248` in its route and ends on `53655597`. No car on the mirror loop exists.
- **Signal arms are true same-seed pairs.** In seed 1, all 59,421 cars common to `r29_base` and `r29_spui` have the same speed factor and the same rerouting device; the same holds for the lag.
- **The freeze worked.** A network arm (`wbramp`) was built in the main checkout at about 4:15 to 4:36 am while r29 was queued, and the default network file was rewritten. Its content hash is `18c0e082f6c6` again, and every r29 run read the frozen copy.
- **`spui` raised no SUMO warning** at the Glenmore signal in the warning-on seed, and no collision is logged at that junction (24 collisions in the run against 21, the extra three at the known 39 Ave spot).
- **The scorer.** My independent scoring of r27 and r28 matches the table; review 29's checks of the hour, the formula and the edges still hold.

---

## 1. The seed rule: five seeds are enough, and the rule decides nothing

### 1a. How much do seeds move the score?

`r29_base` (seeds 1–5) and `r28_lead` (seeds 6–10) are the same model. Ten seeds:

| | Seeds 1–5 | Seeds 6–10 |
|---|---|---|
| Sites passing | 48, 49, 48, 48, 49 | 48, 48, 49, 49, 49 |
| GEH<5 | 66.3% | 66.6% |
| Mean GEH | 6.91 | 6.98 |
| **Sites passing without MACLEOD17 N** | **48, 48, 48, 48, 48** | **48, 48, 48, 48, 48** |

- **All the seed noise in the headline is one site.** MACLEOD17 N carries 1,518 to 1,892 cars by seed (SD 143, count 1,900, line at 1,689) and passes in 5 seeds of 10. No other site changes sides in any of the 10 seeds.
- For the other sites near their lines the seed SD of the flow is 4 to 22 cars.
- Over the 11 small-change pairs in r26 to r29, the per-seed difference in GEH<5 has an SD of 1.09 points and in mean GEH 0.12. So a five-seed mean difference has a standard error of about 0.5 points and 0.05.
- **The rule's lines are 2.5 points and 0.22: five and four standard errors.** Its false-alarm rate is near zero. More seeds would add nothing.

### 1b. A natural experiment on how touchy MACLEOD17 N is

`r29_base` and `r27_42lead` share seeds 1–5 and differ by one letter in the signal file (one link in the 26 s arrow phase at Macleod & 42 Ave, `G` against `g`; I diffed the two files).

- Seeds 1, 2 and 4 are identical in every site flow and in cars not in.
- In seeds 3 and 5 the letter mattered somewhere, and MACLEOD17 N moved by −24 and +102 cars, MACLEOD15 N by −26 and +143, and one site changed sides.
- So a change with no effect at all in three seeds is worth ±1 site in the others, through this one place. It is the Macleod northbound queue review 29 named.

### 1c. What the rule says about r29

Against `r29_base` (66.3%, mean GEH 6.91, 1,362 not in):

| Arm | GEH<5 | Per seed, sites | Mean | Mean GEH | Not in | Old rule | Review 25 rule |
|---|---|---|---|---|---|---|---|
| `spui` | 65.8% (64.4–67.1) | 0, 0, 0, 0, −2 | −0.5 points | −0.01 | +8 | neutral | neutral |
| `noloop` | 64.4% (61.6–67.1) | −1, −2, +1, −3, −2 | −1.9 points | +0.16 | −24 | neutral | neutral |
| 42 Ave lag, **seed 1 only** | 65.8% | 0 | | +0.03 | +34 | – | – |

The same table without MACLEOD17 N:

| Arm | Per seed, sites | Which site |
|---|---|---|
| `r27_42lead` against `r27_base` | +1, +1, +1, +1, +1 | MACLEOD13A N |
| `r28_lead` against `r28_base` | 0, 0, +1, +1, +1 | MACLEOD13A N |
| `spui` | −1, 0, −1, −1, −1 | MACLEOD13A N |
| `noloop` | −1, −1, 0, −3, −1 | MACLEOD13A N, and in seed 4 GLENMORE8 A and ELBOW4 B |

- **Is adoption based on the right statistic? No.** The rule was built to keep noise out, and there is almost no noise to keep out. What it does in practice is ask for two sites at once. No arm since r25 has moved two, so r26 (`elbow49`), r28 (the arrow) and now all of r29 are "neutral", and the decision is made by hand on "target hit".
- That hand decision has no written line: which numbers count as the target, set before the runs, and what loss on the score is acceptable.
- With MACLEOD17 N set aside, **a one-site change that repeats in four or five seeds is a real effect**, not noise. The useful question is then not "is it over 2.5?" but "which cars moved that site, and is that right?". Section 2 is one such case.

### Fix

1. **Keep five seeds.** Do not add seeds to r29.
2. **Report MACLEOD17 N apart.** Print the score on the other 72 sites as the comparison figure, and MACLEOD17 N as "passes in k of n seeds, flow a to b". Then a per-seed difference of one site means one real site.
3. **Write the target rule down, before the runs are read,** for each arm: the edges, the measure (served, wait, speed), the number that counts as hit, and the guard sites. For r29 these exist only in reviews 32 and 33.
4. **Replace the 2.5-point line with a per-site reading:** every site that changes sides in 4 or more seeds of 5 is listed with the cars that moved it (the code already prints most of this). "Better" means the target is hit and no listed site is lost for a reason that is the arm's own fault.
5. **Confirm on seeds 6–10 before adopting, against `r28_lead`.** It is the same model as `r29_base` on fresh seeds, so the reference is already run: five runs per adopted arm, no new base.

**Verify:** rescoring r26 to r29 on 72 sites gives every base arm the same count in all its seeds (it does for the 10 seeds above).

---

## 2. MACLEOD13A N: the score pays for a starved ramp

### 2a. What happened in r29

Glenmore & Macleod, five-seed means, base → arm:

| | Count (Nov 2026) | Plan | `r29_base` | `spui` | `noloop` |
|---|---|---|---|---|---|
| Eastbound ramp left, served (`464635541#0`) | 523 | 894 | 800 | **883** | **883** |
| Wait on the eastbound ramp approach (`455709532`), veh-h | | | 16.7 | **4.0** | 7.8 |
| Westbound ramp left, served (`458089290#0`) | 541 | 732 (601 in `noloop`) | 640 | 658 | 550 |
| Speed on the westbound ramp (`40253559`), km/h | | | 34 to 43 | 46 in every seed | 46 |
| MACLEOD13A N (count 1,561, line 1,764) | | 1,759 | 1,742 | **1,774** | 1,748 |
| MACLEOD14 N (count 1,793) | | | 1,709 | 1,777 | 1,747 |

- **`spui` hits its target.** The eastbound ramp left goes from 800 to 883 of its 894, and 12.7 veh-h of waiting an hour is gone, in every seed alike (883, 884, 884, 881, 884).
- **Those 83 cars turn north on Macleod.** MACLEOD14 N moves onto its count (GEH 2.0 → 0.4). MACLEOD13A N, which is planned at 1,759 against a count of 1,561, goes from 1,732–1,753 to 1,761–1,779 and crosses its line at 1,764 in four seeds.
- `noloop` does the same from the demand side: with the loop cars off the eastbound ramp approach, the ramp left serves 883, and MACLEOD13A N goes out in three seeds.
- Review 33 predicted this for `spui` ("expect this site at the line, and do not read a flip there as a fault in the arm"). It happened, and it happened to `noloop` as well.

### 2b. Why this is a scoring problem and not a model problem

- MACLEOD13A N passes in `r29_base` because a signal fails to serve its plan. Its margin is 24 cars in 1,740.
- The r28 arrow's score gain was this same site, moved the other way: 38 fewer cars went north past it (review 31, section 5a). The arrow was adopted on its own target, rightly, but its "+1 site in every seed" was this.
- So in three of the last four arms, the one site that moved was MACLEOD13A N, and each time the direction was set by whether Macleod northbound was fed or starved north of Glenmore, not by anything at the site.
- **The count that would settle it exists and is not a fitting target:** the eastbound ramp left is counted at 523 and planned at 894. On that count `spui` moves the movement away from the truth (GEH 10.8 → 13.6), while serving the plan it was given. The fault is the plan (review 31, section 2), and MACLEOD13A N is where it shows.

### Fix

1. **Log `spui`'s loss of MACLEOD13A N as "a masked site uncovered", not as a regression.** Say in the log which cars: 83 more eastbound ramp lefts served.
2. **Add a "masked" mark to the site table:** a site over its count whose flow is held down by an upstream movement serving less than 95% of its plan. Today that is this one site.
3. **Fix the cause in the demand:** the four ramp movements at Glenmore & Macleod as turn targets (review 31's fix 2). With the eastbound left near 523, MACLEOD13A N falls to about 1,400 to 1,450 on paper: inside its band from the other side, with room.

**Verify:** after that build, MACLEOD13A N passes with the eastbound ramp left served in full.

---

## 3. `noloop`: can the score reward deleting cars? Not here, and the opposite risk is real

### 3a. What the arm is

- 589 cars removed over the four hours: 141, 131, 124 and 193. They come from 12 flows, three origins in each hour: the Blackfoot north entrance (72 in 4–5 pm), the Glenmore east entrance (34), the 58 Ave stub (25).
- Nothing was put in their place. The plan's total at the 73 sites falls; the sampler did not run.
- **The same seed is not the same drivers.** In seed 1 only 1,868 of 51,477 common cars (3.6%) have the speed factor they had in the base: the random draws go out of step at the first deleted car. So `noloop`'s per-seed differences are five unpaired comparisons. With seed noise this small it changes no conclusion, but "4 seeds lower" should not be read as four matched tests.

### 3b. Where its score change comes from

Mean GEH, `noloop` minus base, split three ways:

| Seed | The 6 sites the deleted cars passed | MACLEOD17 N | The other 66 sites | Total |
|---|---|---|---|---|
| 1 | +0.124 | +0.026 | +0.001 | +0.151 |
| 2 | +0.111 | +0.119 | −0.205 | +0.025 |
| 3 | +0.112 | −0.037 | +0.086 | +0.161 |
| 4 | +0.110 | −0.022 | +0.162 | +0.250 |
| 5 | +0.115 | +0.090 | +0.003 | +0.208 |
| Mean | **+0.114** | +0.035 | +0.009 | +0.159 |

The six sites, five-seed means:

| Site | Count | Cars removed, plan | Base | `noloop` | GEH |
|---|---|---|---|---|---|
| GLENMORE8 B | 5,119 | 131 | 4,636 | 4,534 | 6.9 → 8.4 |
| BLACKF5 B | 4,225 | 97 | 2,709 | 2,639 | 25.8 → 27.1 |
| BLACKF4 B | 2,820 | 72 | 2,262 | 2,194 | 11.1 → 12.5 |
| BLACKF3 B | 1,972 | 72 | 1,858 | 1,789 | **2.6 → 4.2** |
| BLACKF2A B | 1,690 | 72 | 1,388 | 1,316 | 7.7 → 9.7 |
| GLENMORE10 B (an entrance) | 4,521 | 34 | 4,521 | 4,487 | 0.0 → 0.5 |

- Plain arithmetic on the removed cars predicts +0.129. The runs give +0.114. **Three quarters of `noloop`'s mean-GEH loss is the subtraction itself,** and the simulation's answer on the other 66 sites is nil (+0.009).
- Review 33's figure for BLACKF3 B (2.5 → 4.1) is confirmed: 2.6 → 4.2, still 5 of 5. Its line is at 1,756, so **it now has 33 cars in hand.**
- On the site count: MACLEOD13A N 5 → 2 (section 2), MACLEOD17 N 2 → 1 (noise), and one seed each at GLENMORE8 A, ELBOW4 B and MACLEOD15 N. ELBOW4 B went out in seed 4 on 18 cars in 956.
- What the arm was for: the westbound ramp left's plan falls from 732 to 601 and it serves 550 against a count of 541 (GEH 4.1 → 0.4 on that count). The ramp runs at 46 km/h in every seed. Cars not in fall by 24.

### 3c. So: can the score reward removing real-looking demand?

**In the run, no, and by a wide margin.**
- Of the 73 sites, 24 fail and **all 24 are under their counts.** Only 7 sites are over, all passing, and only MACLEOD13A N is near its line. The run carries 87% of the counted total.
- So deleting cars cannot turn a failing site into a passing one anywhere. The most a deletion can gain is that one site (1.4 points), which is under the 2.5 line, and `noloop` lost it.

**The real risk is the mirror image: the score rewards false cars and resists taking them out.**
- The loop cars propped five under-count sites. So do the 42 Ave cut-end turnaround (373 cars an hour past BLACKF3 B, 4 B and 5 B) and the 53 Ave U-turn (review 31).
- With 33 cars in hand at BLACKF3 B, **removing either of those will fail it.** Taking the turnaround's 373 cars off BLACKF3 B, 4 B and 5 B is about +0.3 mean GEH by arithmetic, which the rule as written logs as "worse". `noloop` alone came within 0.6 points and 0.06 of that line.
- `loss` in the rule has no guard and no arithmetic check. A clean-up arm that is right can be logged as "worse".

**On paper the sign can flip.** The plan is over the count at 13 sites, the run at 7 or 8. At BLACKF3 B the plan is 2,034 against 1,972, so deleting 72 cars reads as a gain on paper (GEH 1.4 → 0.2) and a loss in the run (2.6 → 4.2). The paper screen and the sampler's own fit can therefore reward a deletion the run punishes. That is where "overfitting by deleting cars" could enter: in a rebuild that drops routes and is judged on its paper score, not in r29.

### Fix

1. **Judge a clean-up arm in three parts, and print them:** the sites the removed cars passed (arithmetic, expected), MACLEOD17 N, and the rest. Only the third is the simulation's verdict. For `noloop` it is +0.009: no harm.
2. **Give clean-up arms a hold-out, not the fitted sites.** For `noloop` it is the ramp's own turning count (541 left), which main's demand was not fitted to. On it the arm is plainly right.
3. **Never adopt a deletion as the final demand.** The cars are real (GLENMORE8 B is 480 under its count with them). Section 4 gives the arm to run in its place.
4. **Before any later clean-up (the turnaround, the 53 Ave U-turn), say in the log that BLACKF3 B will fail and why,** so the site's loss is read as the removal of a prop.

**Verify:** the three-part table for the next clean-up arm has the third column within ±0.05.

---

## 4. The loop is made by the repair step, not by the sampler

### 4a. What the fitted demand says

The 12 flows in the committed fitted demand (`demand_odtp.rou.xml`) do not loop. They run:

`… 40253559 → 464635539 → 458089290#0 → 314490064#0 → 912994007 → … → 53655597`

That is: off the westbound ramp, through the signal, and straight onto the westbound on-ramp. In the current network `458089290#0` connects only to Macleod southbound (`460544435`); `314490064#0` is reached only from Macleod's southbound left bay. The fitted route is no longer drivable, so `rebuild.py`'s repair step finds another way to the same end:

`… 458089290#0 → 460544435 → 67 Ave SW → 4A Street SW → 455709532 → 217179248 → 200345617 → 912994007 → …`

- All 589 loop cars are "changed by repair"; none loops in the fitted file. Review 32 read the loop as the sampler's doing. It is not.
- **Consequences for the fix review 32 gave:** dropping both-ramp routes from the candidate pool removes nothing, because the pool never held them. And every rebuild from this fitted file makes the loop again.
- The fitted route was false too (nobody leaves and rejoins at one interchange), but it loaded only the ramp left. The repaired one also loads the eastbound ramp approach and the U-turn lane.

### 4b. How much else did repair change?

- 1,451 of the 6,174 flows were re-routed by repair: 6,775 of the 31,838 cars departing 4–5 pm (21%; the lock file records a repair share of 21.8%).
- Most changes are short. Routes more than 200 m longer than fitted carry 855 cars an hour (the 131 loop cars among them); more than 500 m, 201; more than 1 km, 47.
- The 47 are five groups of flows ending on `460544425#0`, each 1.1 to 1.3 km longer than fitted.
- The loop itself adds 390 m (67 Ave SW 129 m, 4A Street SW 55 m, the ramp approach 119 m, and the short pieces between).
- Nobody has screened repaired routes against the fitted ones. The lock file's share is a number with no list behind it.

### 4c. A better arm than deleting

The 131 cars an hour are Glenmore westbound traffic bound for the collector road, which the map cuts (review 17). Review 32 said where they really go: they stay on Glenmore.

- **`noloop_reroute`:** the same 12 flows, with everything after `48238002` replaced by the mainline to the west edge (through GLENMORE7 B).
- On arithmetic: GLENMORE8 B and the four Blackfoot sites keep their cars, so the +0.114 of section 3b does not happen and BLACKF3 B keeps its margin. GLENMORE7 B gains 131: 3,313 → about 3,444, GEH 4.7 → 2.4, which takes a site that has sat 20 cars inside its line since r26 off the line. The ramp left still falls to 601.
- It also separates the two things `noloop` mixes: the loop gone, and the cars gone.

### Fix

1. **Run `noloop_reroute` on seeds 1–5 against `r29_base`.** One route file, 12 flows edited.
2. **Put the change where a rebuild keeps it:** in the fitted demand file itself, or as a named step in `rebuild.py` before repair, so the lock hash covers it.
3. **Print, in every rebuild, the flows whose repaired route is over 200 m longer than fitted,** with cars an hour. Stop the rebuild over a set total (say 300 cars an hour) unless listed as known.
4. Tell the demand helper: the pool filter for this loop is not needed; the repair list is.

**Verify:** after the rebuild, no car has both `458089290#0` and `217179248`; the plan on `458089290#0` is about 600; GLENMORE7 B is 3,400 to 3,480 in the run.

---

## 5. What was tested is not yet what would be adopted

### 5a. The three files

| Arm | What ran | What a rebuild would make |
|---|---|---|
| `spui` | A hand-edited copy of the signal file | `estimate_timings.py` still has the two ramps as separate phases in `HAND_PHASES`. It has no way to say "inner lane green in both" |
| 42 Ave lag | A hand-edited copy | The lag is still sized by the walk minimum (14 s). Nothing fixes it to 6 s |
| `noloop` | A route file made outside the repo | The loop again (section 4), and **every signal re-timed from the changed demand** |

- r27 → r28 already showed the pattern: the built file differed from the tested one by one letter, and it was rerun on fresh seeds. Section 1b shows that letter was worth a site in two seeds of five.
- For `noloop` the gap is larger. `estimate_timings.py` sizes greens from the plan's turning flows. Remove 131 cars an hour from the westbound ramp left, the eastbound ramp approach and four Blackfoot signals, and those greens move. The r29 run kept main's greens, sized for 732.

### 5b. r29 cannot show what two of the arms are for

- **`spui` was aimed at the jam line** (review 31: clean at 897 lefts, jammed at 978). Main's plan is 732, and the westbound ramp left gains 18 cars (640 → 658). Its ramp was not full, so there was nothing to gain. The jam-line claim is untested.
- **The lag was aimed at 42 Ave eastbound,** planned at 369. In seed 1, 124 cars arrive in the base and 136 with the lag, with the same wait (0.9 veh-h); the rest are still outside the Elbow north entrance. One seed, but four more will not bring the cars.
- So "neutral on main's demand" is the expected result for both and tells little. Their test is a build that loads those places.

### Fix

1. **`spui`:** write the overlap into `estimate_timings.py`, rebuild, and check the built signal file hashes to `aaa1d4eea398`. If it does, the five r29 seeds stand; if not, run the built file on seeds 6–10 against `r28_lead`.
2. **`spui`'s second test:** one jammed helper build (`arm0_base_s43`, 1,060 lefts) with `spui`'s signal file, as reviews 32 and 33 asked. Judge it on the east entrance admitting all 4,521 and the speed at GLENMORE8 B. Keep that build frozen as a standing stress reference for ramp and signal arms.
3. **The lag:** keep it as a switch and do not adopt it on r29. Read it again when a demand puts more than 170 cars an hour on `460895709#0`.
4. **`noloop` or its reroute:** adopt only as a rebuilt package (fitted file changed, repair, signals re-timed), run on seeds 6–10 against `r28_lead`.
5. **Order matters.** `spui` and `noloop` both free the eastbound ramp left (800 → 883 in each). Test them together once: their gains will not add.

---

## 6. Smaller points

- **The "5 of 5 to 0 of 5" guard missed MACLEOD13A N in `spui`** (5 → 1). Use "falls by 4 or more seeds of 5".
- **Results arrive only when every run has ended.** The r29 call holds 20 runs; `results.csv` had no r29 row three hours after the first arm finished. `--rescore` can score finished arms meanwhile, and the log should say that is how any early reading was made.
- **One model, two headlines.** It is 66.3% on seeds 1–5 and 66.6% on seeds 6–10, which print as 66% and 67%. Quote the 10-seed figure, 66.4% (48 sites, plus MACLEOD17 N in half the seeds), and stop reading a rounding step as a change.
- **`build-plan.md` still defines GEH on the seed-average flow** while the headline is the average of per-seed percentages (review 29, section 5d).
- **The helper's loop filter** (branch commit `18890c3`) was narrowed from a general rule, which dropped 38% of the pool, to two named places. A filter written for the two loops already found will not catch the next one; section 4's repair list is the general check.
- **`wbramp` was built in the main checkout** while runs were queued. The freeze covered it, but a build that writes the default network file belongs in a scratch tree, as the helper does.
- **`wbramp`'s route file has all 115,471 cars,** so it will pair with the base seed for seed, as the signal arms do.

---

## The brief's questions, in one place

| Question | Answer |
|---|---|
| Are seeds 1–5 enough? | **Yes.** Seed noise is one site, MACLEOD17 N. The other 72 sites agree in all 10 seeds of the same model (section 1a) |
| Is adoption based on the right statistic? | **No.** The 2.5-point line needs two sites and has returned "neutral" for every arm since r25. Adoptions are made by hand on targets that are not written down first (section 1c) |
| Are `spui` and `noloop` compared fairly with `r28_lead`? | **Yes on inputs:** same network, same seeds, frozen files, one change each, and a base rerun on seeds 1–5 in the same call. `spui` is a true same-seed pair; `noloop` is not (3.6% of cars keep their speed factor). **No on what would be adopted** (section 5) |
| Does BLACKF3 B go from 2.5 to 4.1 under `noloop`? | **Yes:** 2.6 → 4.2, 5 of 5 seeds, 33 cars above its line |
| Could the score reward removing real-looking demand? | **Not in the run:** all 24 failing sites are under their counts, and `noloop` is punished by the arithmetic of its missing cars. The score rewards the opposite, cars on false routes. On paper a deletion can read as a gain (section 3c) |
| Anything new on main? | No commit since `b1d13ae`. The r29 runs and an uncommitted `wbramp` arm are in the working folders |

## The five most valuable next actions

1. **Decide r29 by written targets, not by the rule's verdict line.** `spui`: target hit (eastbound ramp wait 16.7 → 4.0 veh-h, ramp at 46 km/h); its one lost site is a masked site uncovered. Adopt it once the built file matches the tested one and the jammed build has been run (sections 2 and 5).
2. **Do not adopt `noloop` as a deletion. Run `noloop_reroute`:** the same 12 flows kept on the Glenmore mainline. Expect the ramp left at 601, GLENMORE7 B off its line, and BLACKF3 B untouched (section 4c).
3. **Fix the loop where it is made:** in the fitted demand or before repair in `rebuild.py`, and print every rebuild's list of routes that repair lengthened by over 200 m (855 cars an hour today) (section 4).
4. **Score on 72 sites with MACLEOD17 N reported apart,** list each repeated site change with the cars behind it, and confirm adopted arms on seeds 6–10 against `r28_lead` (section 1).
5. **Mark MACLEOD13A N as masked and give the four Glenmore & Macleod ramp movements their counts as targets,** so serving the eastbound ramp stops costing a site (section 2).

## Not checked

- **Nothing was simulated.** Every "expect" is arithmetic from plans, counts and finished runs.
- **The 42 Ave lag beyond seed 1.** Seeds 2 to 5 were still running. Its row in section 1c is one seed and carries no verdict.
- **`experiment.py`'s own printed verdicts for r29.** They did not exist yet. The verdicts here are the code's rules applied by my scorer, which matches the table on r27 and r28.
- **What `estimate_timings.py` would give for the `noloop` demand.** Section 5a states the mechanism; I did not run the estimator.
- **Whether the off-ramp-to-on-ramp movement exists on the ground** (`458089290#0` → `314490064#0`). The photo would say. Section 4 holds either way, since the current network has no such link.
- **Which change to the network removed that link,** and when the loop first appeared.
- **The reroute arm's numbers** are arithmetic. I did not check that every one of the 12 flows has a clear mainline path to the west edge.
- **The repair comparison** uses each flow's first car and counts only edges that exist in the current network. Lengths are edge lengths without junction pieces.
- **Why MACLEOD17 N swings.** I measured it; review 29 located it. Nobody has fixed it.
- **Per-car checks (speed factors, collisions) are seed 1 only.**
- **`spui`'s lane split and the kerb-lane paths** (review 33, section 2a). I checked warnings and collisions, not discharge per lane.
- The `wbramp` arm's files beyond the car count, and the count-audit and hold-out branches.
- Reviews 1 to 24 were searched, not read end to end. A finding here may repeat a passage my searches missed.
- The scripts for this review are in the session scratch folder `r34` (a temp folder; copy them if they should be kept).
