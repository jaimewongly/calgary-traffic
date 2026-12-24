# Independent review 29 of the Macleod model: the scoring and experiment pipeline, the seed rule, and the review 28 test before it runs

Written against main at `38d0977` (r26 `elbow49` adopted, 65% GEH<5). r27 landed while I worked. The demand helper's review 28 builds were part done (3 of 8 baseline, 2 of 8 arm) and its scoring had not started.

## What I had, and what I did

- **Read first:** reviews 25 and 28 in full; review 27's summary and its sections on the r27 arms and the sites on the line; review 26's findings list. For reviews 1 to 24 and the aerial checks I searched every file for the topics here (signal file per build, sampler seeds, median build, site moves, the scorer) and read the passages found. I did not read those files end to end.
- **Code:** `experiment.py` and `rebuild.py` line by line (main, which is also the helper's copy: the helper's branch does not change `experiment.py`). The helper's `build_demand.py` for how it reads sites and what `--review28` changes. The helper's job list and its scoring script for the review 28 test.
- **Runs, read-only:** every seed of `r26_elbow49` and of the five r27 arms; in the helper's folder, the five `r23` builds, the finished seeds of its single-flag arms at sampler seeds 42 and 43, and the review 28 demand files built so far.
- **My own scorer.** I wrote a separate reader for the hourly edge files and rescored all six of main's arms. Every figure matches `results.csv` to the decimal, and `r27_base` repeats `r26_elbow49` in every seed.
- **Nothing was simulated.** No SUMO, netconvert, duarouter or sampler was run, and no process was started or stopped. Nothing outside this review's own worktree was written. The power figures are a Monte Carlo of the rank-sum test in Python.
- "Points" are percentage points of GEH<5 on 73 sites. One site is 1.37 points.

## Summary, ranked by expected effect on the score and on the decision

| # | Finding | Kind | Size |
|---|---|---|---|
| 1 | **The 8-against-8 test cannot see the effect it is looking for.** The same recipe built at sampler seeds 42 and 43 scores 66.3% and 45.2%. Builds fall into two clumps, jammed or not, about 20 points apart. For a true gain of 3 to 5 points the test says "better" 11 to 31% of the time. It can see a change in how often a build jams, and little else | Statistics | Decides the whole review 28 result. Section 1 |
| 2 | **The new site file moves the score with no model change, and gives the arm one site over the rebuilt baseline by construction.** `r26_elbow49` rescored on it is 66.3%, not 64.9%, and its mean GEH falls by 0.37, which is more than the rule's 0.22 "better" line. The baseline builds are fitted to 729 at 58AVS3 A and scored against 474 | Fairness | +1.4 points to the arm in stage 1; +1.4 and a false "better" in stage 2 if the reference is quoted from the old file. Section 2 |
| 3 | **What stage 2 tests is not what would be adopted.** Adoption goes through `rebuild.py`, which turns flows into cars and re-estimates all 74 signal plans from the new demand. The helper measured that difference once at 10 points. Stage 2 can also overwrite stage 1's run folders | Pipeline | Up to 10 points between the tested and the adopted model. Section 3 |
| 4 | **r27: no arm is "better", and the code's rule says so correctly.** `42lead`'s +1.6 is one site moved 50 cars an hour across the line, plus one site that is a coin toss in every arm. `elbowsouth` and `both` put GLENMORE7 B out by 1 to 6 cars in 3,300 | Reading r27 | No spurious win was adopted. 1.4 to 2.7 points of each arm's score is line noise. Section 4 |
| 5 | **The scorer has no code for the build test and prints misleading lines in it.** With 16 one-seed variants it prints 15 verdicts against the first build. No rank-sum, no median, no jam count. A site whose edge is missing still scores as zero cars. The documented GEH uses the seed-average flow; the headline does not | Code | No wrong number found. Section 5 |

**What is sound** (so nobody rechecks it):
- The scored hour. `--hours 2` scores the interval that begins at 57,600 s and lasts 3,600 s in every run I read. No off-by-one.
- The GEH formula, the strict "< 5", and `entered + departed` on the site's edge. It is an edge figure, so lanes cannot be counted twice, and no two sites share an edge in either site file.
- `count_sites_r28.json` differs from main's file in exactly three entries: BLACKF6 A and B moved, 58AVS3 A at 474. Both new edges exist in both networks.
- The helper's baseline network and signal file are main's locked ones (`18c0e082f6c6`, `fab734d9eeeb`). The arm's signal file differs from main's plan at one signal only, Blackfoot & 53 Ave.
- The review 25 guards do what they say (section 5a).
- Both arms' demand files carry the start-lane rule (the `best_lanes()` fix is in the helper's branch).

---

## 1. Is the test well powered? No

### 1a. The builds come in two clumps

The helper's single-flag batch has the baseline recipe (`--od-pool --entrance-targets --two-pass`, the recipe of the review 28 baseline) at two sampler seeds, five SUMO seeds each. Scored on main's site file:

| Build | GEH<5 per SUMO seed | Mean | Cars not in at 5 pm | Paper score (from the build log) |
|---|---|---|---|---|
| Baseline recipe, sampler seed 42 | 67.1, 65.8, 65.8, 68.5, 64.4 | **66.3** | 1,385 to 1,468 | 55 of 73 |
| Baseline recipe, sampler seed 43 | 43.8, 47.9, 46.6, 45.2, 42.5 | **45.2** | 1,922 to 2,311 | 52 of 73 |
| 39 Ave arm, seed 42 (4 seeds done) | 67.1, 64.4, 64.4, 64.4 | 65.1 | 1,530 to 1,568 | 54 |
| 39 Ave arm, seed 43 (1 seed done) | 47.9 | 47.9 | 2,151 | 54 |
| Elbow clean-up arm, seed 42 | 38.4, 37.0, 43.8, 41.1, 37.0 | 39.5 | 2,638 to 2,767 | 58 |
| Elbow clean-up arm, seed 43 (3 done) | 38.4, 37.0, 43.8 | 39.7 | 2,599 to 2,856 | 51 |

- **On paper the two baseline builds are 3 sites apart. In the run they are 15.** So the gap is not the plan. It is whether the run tips into a jam.
- **It is one jam.** 18 sites change by three seeds or more between the two baseline builds. They are Macleod northbound (MACLEOD12, 13, 13A, 14, 15, 17 N) and Glenmore westbound (GLENMORE10 B, 8 B, 7 B: the east entrance lets in 3,648 of its 4,521). The 39 Ave arm at seed 43 has the same sites down.
- Within a build the SUMO seeds agree: SD 1.6 points in the good build, 2.2 in the jammed one. So one SUMO seed per build is enough, as review 25 said.
- Review 25 estimated 10 points between builds from one pair. This pair gives 15 (21.1 / √2), and the 39 Ave pair 12.

### 1b. What 8 against 8 can see

The planned rule is a rank-sum: the arm's builds take at least 49 of the 64 pairwise wins, and the median is up. I checked 49 by exact count: it is the right threshold (one-sided 4.1%). Then I simulated the test, with scores rounded to whole sites so ties happen as they will.

| What is true | Chance of "better", 8 builds each | 12 each | 16 each | 24 each |
|---|---|---|---|---|
| No difference | 4% | 4% | 5% | 5% |
| Arm +3 points, builds spread SD 10 | 11% | 15% | 19% | 25% |
| Arm +5 points, SD 10 | 19% | 28% | 36% | 48% |
| Arm +10 points, SD 10 | 51% | 71% | 83% | 94% |
| Two clumps, half the builds jam in both arms, arm +3 in each clump | 19% | 27% | 34% | 46% |
| Two clumps, arm +5 in each | 31% | 45% | 55% | 65% |
| Arm +3 **and** its jam rate falls from 1 in 2 to 1 in 4 | 59% | 77% | 88% | 97% |
| Arm +3 and its jam rate falls to 1 in 8 | 82% | 95% | 99% | 100% |
| **If no build jammed** (SD 2.6): arm +3 | 62% | 81% | | |
| If no build jammed: arm +4 | 84% | 96% | | |

- Review 28 expects about +3 sites from its four demand findings and −1 from the U-turn: **+2 to +4 points.** At that size the test returns "not shown" four times in five whatever the truth.
- **"Not shown" will therefore mean nothing.** It must not be logged as "review 28's arm does not help".
- What the test can see is a change in the jam rate. That is worth knowing, but it is a different question from the one review 28 asked.
- The false-alarm rate is fine: 4%.

### 1c. What the paper screen already says

Review 25 asked for the paper screen first. With the five review 28 files that exist, I computed each plan's GEH against both site files:

| Build | Paper score, main's file | Paper score, new file |
|---|---|---|
| Baseline, seeds 1, 2, 3 | 56, 56, 57 | 55, 55, 56 |
| Arm, seeds 1, 2 | 52, 54 | 54, 56 |

- **The arm is not ahead on paper.** On the new file it is level; on main's file it is 2 to 5 sites behind.
- BLACKF2A A, one of the arm's three target sites, is planned at 1,084 and 960 against 1,506 in the arm, and 1,086, 481 and 925 in the baseline. The turn shares at 42 Ave did not move the plan there.
- FAIRMOUNT2 A is planned at 344 (the count) in four of the five files, baseline included. BLACKF6 A on its new edge is planned at 1,273, 1,102 and 1,092 in the baseline and 1,219 and 1,152 in the arm. The arm's target sites are not ahead of the baseline on paper either.
- ELBOW4 B is planned at 589 to 881 in all five files. Main passes it today at 954 to 964, against a line at 945. So **every rebuilt demand, arm or baseline, starts one site below `r26_elbow49`** at a site main holds by 9 to 19 cars.

### 1d. The median of 8 is not defined, and it matters here

- With 8 builds the median falls between the 4th and 5th. If half the builds jam, the 4th is a good build and the 5th a jammed one, about 20 points apart. With a jam rate of 1 in 2, exactly 4 of 8 jam 27% of the time.
- Nothing I found says which one "the median build" is. It must be written down before the scores are read.

### Fix

1. **Say now what will be reported,** before the runs are read: per arm, the number of builds that jammed (not-in above 1,900 at 5 pm separates the clumps cleanly: good builds 1,385 to 1,568, jammed 1,922 to 2,856), the median and range of the builds that did not jam, and the rank-sum.
2. **Fix the median:** build a 9th of each (threshold 60 of 81), or declare the 5th best of 8.
3. **Judge the arm on what it was built to move,** per build, in the plan and in the run: cars on `-202727239` (0 today, 530 counted), BLACKF6 A, the three northbound shares at Blackfoot & 42 Ave, FAIRMOUNT2 A, and the flow into 58 Ave from the south. These have a few percent of noise, not 15 points.
4. **Remove the lottery before the next demand test.** The jam is at known places. Find what differs in the two baseline plans on Macleod northbound and at the Glenmore east entrance (the plan's flow against capacity there), and add the guard review 25 asked for. With no jam, 8 builds see +4 points 84% of the time.
5. If fewer than 8 builds of each finish, these are the exact thresholds (one-sided 5%, no ties): 7 each, 38 of 49; 6 each, 29 of 36; 5 each, 21 of 25; 4 each, 15 of 16; 3 each, 9 of 9.

---

## 2. Can the site file make the comparison unfair? Yes, in two ways

### 2a. The same runs, two files

`r26_elbow49`, five seeds, no change to the model:

| | Main's file | New file |
|---|---|---|
| GEH<5 per seed | 64.4, 65.8, 64.4, 64.4, 65.8 | 65.8, 67.1, 65.8, 65.8, 67.1 |
| Mean | **64.9%** | **66.3%** |
| Sites passing in every seed | 47 | 48 |
| Mean GEH (mean of the per-seed figures) | 7.03 | 6.66 |

| Site | Old edge and target | New | Old GEH | New GEH |
|---|---|---|---|---|
| 58AVS3 A | 377 against 729 | 377 against 474 | 15.0 | **4.7 to 4.9, a pass in every seed** |
| BLACKF6 A | 613 against 1,309 | 855 against 1,309 | 22.5 | 13.8 |
| BLACKF6 B | 1,846 against 2,921 | 2,206 against 2,921 | 22.0 | 14.1 |

- **Mean GEH falls by 0.37 from the file alone.** The review 25 rule calls "better" at 0.22 with GEH<5 not down. So an arm scored on the new file and compared with `r26_elbow49`'s logged 64.9 and 7.03 is "better" before it has changed a car.
- **The stage 2 reference is 66.3% (65.8 to 67.1), 48 sites in every seed, mean GEH 6.66.** Not 64.9.
- 58AVS3 A now passes by 0.1 to 0.3 GEH. It joins ELBOW4 B, ELBOW5 B and GLENMORE7 B as a fifth site on the line (review 27, finding 3).
- `experiment.py` cannot rescore a finished run. The choice today is five more two-hour runs or a scratch script.

### 2b. One site is the arm's by construction

- The baseline recipe fits 58AVS3 A to **729** (the old 50/50 target is still what `build_demand.py` generates without `--review28`). The arm fits it to **474**. Both plans hit their target exactly: 729, 729, 729 and 474, 474.
- The helper's scoring script scores both on the new file. The baseline's plan is GEH 10.4 from 474. In the two baseline-recipe builds already run, the site carries 599 and 712: GEH 5.4 and 9.8 against 474, a fail both times.
- So **the arm is one site (1.4 points) up on the rebuilt baseline because of a target the baseline was never given.** That is a correction to a count, which is good, but it is not a better demand method, and the test is of the method.
- BLACKF6 A and B do not have this problem: the move helps both arms about equally on paper, and both arms fail BLACKF6 B.

### 2c. Three ELBOW4 targets are in play

| Where | ELBOW4 A | ELBOW4 B |
|---|---|---|
| Main's site file and the new file (the score) | 1,625 | 1,105 |
| What the arm is fitted to (`--review14-targets`) | 1,310 | 1,420 |
| The helper branch's own `count_sites.json`, which the build's printed "paper score" reads | 1,248 | 1,482 |

- A demand that hit the arm's fitted 1,420 exactly would fail the score's 1,105 (GEH 8.9). Today the plans are far below both (589 to 881), so it costs nothing yet. It will cost a site the moment the Elbow plan is fixed.
- The helper's file also differs from main's at SIFTON1 A and B and GLENMORE10 B. So the "paper score" line in a build log is not on the scoring file.

### Fix

1. **Stage 1:** give the baseline builds the same score-file targets (the 58AVS3 split and the two BLACKF6 edges), or report the verdict on the **70 sites the two files share** and show the three changed sites beside it. On those 70, `r26_elbow49` passes 47, 48, 47, 47, 48.
2. **Stage 2:** compare with 66.3 / 48 / 6.66, or run `r26_elbow49` as an arm in the same call so the code's rule sees both on one file.
3. **Add `experiment.py --rescore RUN... --sites FILE`:** read finished runs, score, print, and write nothing to `results.csv` unless asked.
4. **Write the site file's hash into `results.csv`** beside the three it has. Today the row holds only the file's name.
5. **One ELBOW4 target.** Decide which count is right, put it in the one site file, and fit and score on that.
6. Log the new file as a change of ruler: "65% on the old file is 66% on the new one, same model".

---

## 3. What stage 2 tests is not what would be adopted

### 3a. Adoption rebuilds the model

- A demand is adopted by pointing `rebuild.py`'s `DEMAND_SRC` at it. The rebuild then runs the flows through duarouter (they become single cars), swaps the driver line, applies the start-lane rule, and **re-estimates every signal plan from the new demand**.
- The helper's stage 1 runs each build on main's signal file, which is sized for main's demand (the arm with the one 53 Ave change). That is review 19's "one signal file for all builds", and it is fair between the two arms.
- But it is not the adopted model. The helper measured this once: the same refit demand scored **35.6% on main's signal file and 45.7% on signals sized for itself** (its two debug rows, three seeds each, old network).
- Review 25 made the same point about the start lanes (finding 2: "what is tested is not what gets adopted"). That part is fixed. The signal half is not.
- The hand-made 53 Ave plan (114 s and 26 s, two phases) exists only in the arm's signal file. A rebuild would replace it with whatever `estimate_timings.py` gives.

### 3b. Stage 2 can overwrite stage 1

- Stage 1 names its variants `r28base_s1` to `r28arm_s8` and runs them with `--seeds 1`, so the run folders are `r28base_s1`, `r28arm_s1` and so on.
- A five-seed run of a variant named `r28arm` writes to `r28arm_s1` to `r28arm_s5`: the same folders. They are reused, not cleared (review 25, section 4).
- After that, stage 1's edge files are stage 2's, and any rescoring of the 16 builds reads the wrong runs without an error.

### Fix

1. **Stage 2 runs the package that would be adopted:** the median build through the rebuild steps in a scratch tree (as the helper already does for its networks), so the arm is cars, its own signal plans and the `uturn53` network. If the hand-made 53 Ave plan is wanted, put it in `estimate_timings.py` first.
2. Run the flows-on-main's-signals version beside it as a second arm. The difference is the signal effect, measured for once on the adopted network.
3. Name stage 2's variants so they cannot collide (`r28med`, `r28ref`).
4. Make `experiment.py` stop when a run folder already holds an `ed.xml` whose `run.json` hashes differ from the new job's.

---

## 4. The r27 signal arms

### 4a. The scores, and the rule

All five arms, five seeds, against `r27_base` (which is `r26_elbow49` to the digit):

| Arm | GEH<5 | Per-seed difference | Mean | Mean GEH difference | Not-in | Old rule | Review 25 rule |
|---|---|---|---|---|---|---|---|
| `bestneed` | 65.8 | +1.4, +1.4, +1.4, 0, 0 | +0.8 | +0.09 | −81 | neutral | neutral |
| `elbowsouth` | 64.9 | 0, −1.4, 0, +1.4, 0 | 0.0 | +0.12 | +57 | neutral | neutral |
| `42lead` | 66.6 | +1.4, +1.4, +2.7, +1.4, +1.4 | **+1.6** | −0.13 | −25 | neutral | neutral |
| `both` | 66.0 | +2.7, −1.4, +1.4, +1.4, +1.4 | +1.1 | +0.01 | +75 | neutral | neutral |

- I applied both rules by hand to my own scores. **No arm reaches "better" under either**, and no guard is tripped. The code's verdicts are right.
- `42lead` is the one that looks like a win: every seed up. It is 0.9 points short of the 2.5 line and its mean GEH gain is 0.13 against 0.22.

### 4b. Where each arm's points come from

Flows at 4 to 5 pm, five seeds:

| Site | Count | Passing band | `r27_base` | `bestneed` | `elbowsouth` | `42lead` | `both` |
|---|---|---|---|---|---|---|---|
| MACLEOD17 N | 1,900 | 1,689 to 2,124 | 1,572, 1,753, 1,531, 1,445, 1,733 | 1,884, 1,848, 1,645, 1,536, 1,784 | 1,645, 1,858, 1,680, 1,715, 1,781 | 1,655, 1,892, 1,694, 1,518, 1,742 | 1,876, 1,617, 1,681, 1,738, 1,689 |
| MACLEOD13A N | 1,561 | 1,370 to 1,764 | 1,794, 1,782, 1,799, 1,775, 1,773 | 1,781, 1,722, 1,745, 1,801, 1,811 | 1,779 to 1,811 | **1,738, 1,753, 1,747, 1,740, 1,698** | 1,724, 1,746, 1,752, 1,719, 1,761 |
| GLENMORE7 B | 3,587 | 3,294 to 3,892 | 3,308 to 3,326 | 3,300 to 3,334 | 3,297, **3,293**, 3,306, 3,294, 3,294 | 3,308 to 3,322 | 3,294, **3,290**, 3,295, **3,288**, 3,294 |

- **MACLEOD17 N is a coin toss.** Its flow swings by 150 cars a seed around the bottom of its band. The base passes it in 2 seeds of 5 and every arm in 3, whatever the arm changes. In `r25_bestlocal` it passed in 3. It is worth about ±0.3 points of noise on any arm's mean and tells nothing.
- **`42lead`'s gain is MACLEOD13A N**, which review 27 listed as just outside the line. The arm takes 50 cars an hour (2.8%) off a site that runs 14% over its count, and the site crosses by 11 to 66 cars. The effect is real and repeats in `both`. It is one site, on the line, moved by making Macleod northbound pass fewer cars.
- **`elbowsouth` and `both` push GLENMORE7 B out** by 1 to 6 cars in 3,300, as review 27 predicted. Had it failed in all five seeds, the "5 of 5 to 0 of 5" guard would have fired on 0.2% of a flow.
- So of `42lead`'s +1.6, about 1.4 is one line site and 0.3 is the coin. Take both out and every r27 arm is level with the base.

### 4c. Are the SUMO seeds pairs?

Correlation of the per-seed count of passing sites between each arm and the base: `bestneed` 0.65, `42lead` 0.67, `elbowsouth` 0.17, `both` −0.22. Review 25 found −0.02 on average across network arms. For these small signal changes two arms pair and two do not. The rule's thresholds do not assume pairing, so nothing changes; "every seed up" is still not five matched tests.

### Fix

1. Log r27 as: no arm better on the score; `42lead` moves MACLEOD13A N by 50 cars an hour; decide it on delay and on the photo, as review 27 said.
2. **Print the margin with every verdict:** for each site that changes its count of passing seeds, the flow in both arms, the band, and the GEH before and after. A gain made only of sites whose mean GEH is between 4 and 6 in both arms is "on the line", not "better".
3. Mark MACLEOD17 N in the output as unstable (it passes in 2 or 3 seeds of 5 in all six arms I read). Fixing why its flow swings by 150 cars a seed is worth more than any r27 arm: it is the Macleod northbound jam of section 1 in small.

---

## 5. The scorer and the rule, line by line

### 5a. The review 25 guards

| Guard | Code | Works? |
|---|---|---|
| At most one seed lower | `sum(x_ < 0 for x_ in dif) > 1` | Yes |
| Not-in up by no more than 150 | mean of the per-seed difference in `vehicles waiting` at the end | Yes. It is the backlog at 5 pm only |
| No site from every seed to none | counts passes over the common seeds in both arms | Yes. 5 of 5 to 1 of 5 passes unseen, by design |
| A failed seed | holds "better" if either arm lost a seed | Partly. The mean is still over the seeds that finished, the exit code is 0, and "worse" is not held |
| Thresholds | `mean >= 2.5 or (dmg <= -0.22 and mean >= 0)`, mirror for "worse" | As review 25 wrote them |

Two holes:
- **The reference can change silently.** It is the first variant that has a result. If every seed of the base fails, the second variant becomes the base and all verdicts are against it.
- **The rule runs on one seed.** See 5b.

### 5b. The build test has no code

Review 25 asked for `--builds FILE...` printing each build, the median, the range and the rank-sum. It was not built. The helper's script calls `experiment.py` with 16 variants and `--seeds 1`. What that prints:

- 15 lines of the form "`r28arm_s3` vs `r28base_s1`: ... → better / worse / neutral", each from **one seed of one build against one seed of the first baseline build**. With one seed, "all seeds the same sign" is always true, and any site that flips fires the "all seeds to none" guard.
- No median, no range, no jam count, no rank-sum. That will be done by hand from 16 rows.

These lines look like verdicts and are noise. Somebody will read one.

### 5c. Things that still score silently

- **A site whose edge is not in the network scores as zero cars** (reviews 16, 20 and 25; line 264). The edge file leaves out empty edges, so a missing edge and an empty one look the same. I checked the two nets and two site files in this test by hand: all 73 edges exist. Two sites carry no car in any interval of any run, and both are known (HERITAGE5 A, SIFTON1 B).
- **A run with no interval for the scored hour scores every site as zero** and is averaged in.
- **`--hours 1.5` scores half an hour against an hourly count.** `--hours 1`, the default, scores 3 to 4 pm with no warm-up. The table has such rows.
- The entrance-site list is still read from the default network, whatever `--net` says.
- Arms are frozen one at a time as they reach the head of the queue, not at launch (review 27, section 5c). With 16 variants and 10 at once, six are frozen about 40 minutes in. The helper's script waits for every build to finish first, so this test is safe.

### 5d. Two definitions of the headline

- `plan/build-plan.md` defines GEH on the **seed-average flow**. The headline in `results.csv` is the **average of the per-seed percentages**. The review 25 rule uses the second.
- They differ by up to a site, and not always the same way. `r26_elbow49`: 64.9% against 64.4% (47 of 73). `elbowsouth`: level with the base per seed, **one site up** on the seed-average flow (48 against 47).
- A coin-toss site counts as 0.4 to 0.6 of a site in one and 0 or 1 in the other.

### 5e. The "trips" column

Seed 1 reports about 3,300 more trips than seeds 2 to 5 in every arm (59,420 against 55,833 to 56,180 in `r26_elbow49`). Seed 1 is the `--diag` seed, which also writes unfinished trips, and I believe SUMO then counts them in its statistics. The column's mean is about 660 too high in every five-seed row. The review 28 scoring runs have no `--diag`, so their trips will read about 3,300 below a diag seed's. No score depends on it.

### Fix

1. **Build `--builds`:** `--builds NAME FILE...` for one arm made of several route files; print each build, jammed or not, the median (with the even-count rule from section 1), the range, and the pairwise wins against the first arm with the exact threshold.
2. **Print the seed rule only with 3 or more common seeds.** Below that, print the scores and nothing else.
3. **Stop, don't score,** when a site's edge is not in the arm's network, when the scored interval is missing or is not 3,600 s long, and when the reference arm has no result. Exit non-zero when any seed failed.
4. Choose one headline definition and state it in `build-plan.md`. I would keep the per-seed average (it is what the rule and the history use) and change the document.
5. Read trips from seeds without `--diag`, or note the column.

---

## 6. The brief's questions, in one place

| Question | Answer |
|---|---|
| Is the test well powered? | **No.** 11 to 31% for a true +3 to +5 points. It sees a change in the jam rate, or a gain of 10 points or more (section 1) |
| Is the seed handling truly paired? | **SUMO seeds:** partly, for small signal changes (0.65, 0.67, 0.17, −0.22 in r27). **Sampler seeds:** seed 43 jammed in both arms that kept the candidate set (baseline and 39 Ave), so small-flag arms do pair. The review 28 arm changes the pool weights, the clean-up and the network (95,322 candidates against 95,341 cut to 82,926 at seed 1), so its seeds share little with the baseline's. The unpaired rank-sum is the right test. Print the 8 same-seed differences beside it as a check, without a verdict |
| Can moving sites between files make it unfair? | **Yes.** +1.4 points and −0.37 mean GEH on unchanged runs; one site is the arm's by construction in stage 1 (section 2) |
| Does GEH<5 match the documented definition? | The formula and the threshold, yes. The averaging, no: seed-average flow in the document, per-seed average in the headline (5d) |
| Off-by-one in the 4 to 5 pm window? | **No.** Interval 57,600 to 61,200 s in every run read. Traps only at `--hours` other than 2 (5c) |
| Double counts across lanes or detectors? | **No.** Edge data, one edge per site, no shared edges in either file |
| Do the review 25 guards work? | **Yes,** with two holes: the reference can change silently, and the rule runs on one seed (5a) |
| Could an r27 "win" be spurious? | None was called. `42lead`'s +1.6 is one line site plus a coin-toss site (section 4) |

## The five most valuable next actions

1. **Before reading the 16 runs, write down the report:** jammed builds per arm (not-in above 1,900), median and range of the rest, the rank-sum, which build is "the median", and the target-site flows. Treat "not shown" as "not tested", not as "no gain" (section 1).
2. **Score both arms on the 70 shared sites as the verdict,** with the three changed sites shown beside it; and use 66.3% / 48 / 6.66 as `r26_elbow49`'s reference on the new file (section 2).
3. **Run stage 2 on the rebuilt package** (cars, own signal plans), with the flows-on-main's-signals version beside it, under names that cannot overwrite stage 1 (section 3).
4. **Find and guard the Macleod northbound and Glenmore east entrance jam** that splits builds into 65% and 45%. Until it is gone, no demand arm of ordinary size can be read, and MACLEOD17 N stays a coin (sections 1 and 4).
5. **Add `--builds`, `--rescore`, the site file's hash, and the three stops** to `experiment.py`, and print the seed rule only with 3 or more seeds (section 5).

## Not checked

- **Nothing was simulated.** Every figure is from finished runs, plans and code.
- The power table rests on a between-build spread taken from two pairs of builds and on a jam rate of 1 in 2 that is a guess from 6 builds (4 jammed; 2 of 4 without the Elbow clean-up arm). The 16 runs will give the real rate; re-cost the table then.
- Whether review 28's `--od-sanity` clean-up jams the way the Elbow clean-up arm does (38 to 40% at both seeds). They are different rules. The arm bundles four changes, so the test cannot say which one did what.
- **Why** seed 43 jams and seed 42 does not. I located the sites, not the cause.
- Whether `--diag` changes the simulation itself. Every arm's seed 1 is a diag seed, so arms stay comparable; I did not find a diag and a non-diag run of one seed to compare.
- The trips explanation in 5e is from the pattern in the numbers, not from SUMO's source.
- The helper's stage 2 plan. I saw the stage 1 script only; section 3 is about what the code would do with the obvious stage 2 call.
- The six arm builds and five baseline builds that had not finished, and all 16 scoring runs.
- `validate.py`, `run_facts.py` and `compare_runs.py` as second scorers, beyond seeing that they use the same `entered + departed`.
- Reviews 1 to 24 were searched, not read in full (see the top). A finding here may repeat a passage my searches missed.
