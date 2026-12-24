# Independent review 36 of the Macleod model: fresh regressions from the two adoptions (longer ramp, mainline route rule), the rebuild script, the page fixes, the new log entries, and why the demand helper's package loses 7 sites

Written against main at `6615598` (pages rebuilt from `r33_mainline_s6`). Main moved three times while I worked: `c8c127b` → `be686f2` (mainline rule adopted) → `bf8897f` and `6615598` (pages). Everything below is checked against the last one unless a commit is named.

## What I had, and what I did

- **Nothing was simulated and nothing was built.** No SUMO, netconvert, duarouter or sampler was started. I read finished run folders, frozen networks and route files, build logs, the committed code and the published files.
- **My own scripts** (Python, reading files only):
  - a scorer that repeats `experiment.py` (the 4–5 pm hour, `entered + departed`, GEH < 5). It matches `results.csv` on `r28_lead`, `r29_base`, `r30_wbramp`, `r30_reroute`, `r31_wbramp`, `r32_mainline`, `r33_mainline` and on the helper's `r28ref`, `r28med_pkg` and `r28med_flows`;
  - `rebuild.py`'s content hash, run on the built files and on the committed ones;
  - `rebuild.py`'s route cleaning, gap fill and mainline rule replayed on the committed fitted demand against the frozen networks `18c0e082f6c6` and `a77fec19351d`, then compared car by car with the built route files;
  - planned cars (route file, 4–5 pm departures) against served cars (run) on any edge;
  - the viewer's figures recomputed from `docs/data`.
- **Browser:** the map page served from a local web server and opened once at 390 × 844. Server and tab were closed afterwards (the server by its process id).
- **The demand helper's branch** (`529cf9e`, not on the remote): its 18 guarded build logs, its three stage 2 arms (5 seeds each) and its two count-site files.
- **Earlier reviews:** 33, 34 and 35 in full; 1 to 32 by heading and by search for each site, edge and rule named here.
- Flows are cars per hour, 4–5 pm, 5-seed means. "Plan" is cars in the route file leaving 4–5 pm whose route uses the edge. "Served" is what crossed the edge in the run.

## Summary, ranked

| # | Finding | Where | Size |
|---|---|---|---|
| 1 | **The lock pins a signal plan that is not in the repository.** `be686f2` wrote signals `84041b0c1f95` into the lock but did not commit `timings_estimated.add.xml` or `.csv`. Main still carries `f18d5ab416eb`, the plan from before the mainline rule. The right files sit uncommitted in the working folder | `data/inputs.lock.json`, `sim/macleod/timings_estimated.*` | A fresh clone holds the wrong greens at 3 signals, Glenmore & Macleod among them. Two files to commit |
| 2 | **The helper's 7 lost sites have three different causes, and four of them are printed in its own build log.** MACLEOD12 S, ELBOW4 B, ELBOW6 B and SOUTHL5 B are short in the plan (58%, 40%, 81% and 68% of their counts) because capacity thinning with no floor removed the routes. GLENMORE8 A lost 290 cars from an on-ramp that main over-feeds. MACLEOD15 N is a new queue; MACLEOD14 S loses about 490 planned cars at one junction with no queue | Helper branch, `build_demand.py`, build logs | The package's 68% hides a plan that fails its own gates. Section 2 |
| 3 | **MACLEOD13A N going 5 → 0 of 5 is the masked site, and only that.** Its plan did not change (1,796). The eastbound ramp left went from 797 to 883 served of 894 planned, and the site went from 1,735 to 1,772 against a line at 1,764. No other site changed | `r33_mainline` | Confirmed. But the page now files it under "too many cars, plan is right"; the plan is the fault. It sits 6 to 12 cars over its line and will flip back whenever Macleod northbound is starved |
| 4 | **The mainline rule is narrowly scoped and does what the log says.** 16 flows, 626 cars, all ending on `276917739`, every step connected, no loop car left. The 37 cars beyond r32's 589 are from the same 16 flows. Nothing stops the rule from catching more or fewer flows on a new fit: it prints a count and carries on | `rebuild.py` | No regression. One guard |
| 5 | **The split-edge gap fill is right today and too wide in its rule.** All 24,722 fills are the five real split edges. No real break is hidden today. But the code fills any gap that one edge bridges, calls it a split, and leaves it out of the repair share. The share is now 9.6% and the stop is still at 25% | `rebuild.py` (`6a4fce8`) | Latent. Section 4 |
| 6 | **The longer ramp (`be3ee1f`) is clean.** Network `a77fec19351d` and routes `2343cf019220` as built are the files the arm ran. Signals did not change. The default build includes it with no switch. Review 35's three build guards were not added | `build_network.py`, lock | No regression |
| 7 | **The map page fixes work, with three flaws.** All 37 sections are lit and the tile reads 74. But 58 Ave S3 shows one direction as "both ways" (729 where about 1,450 is meant), every model road jumps at 3:00 pm and 7:00 pm (median +18% and −25%), and 25 more roads are lit, some of which are not in the model at all (Deerfoot Trail, 14 Street SW) | `docs/index.html`, `docs/data/model.json` | Section 6 |
| 8 | **Every number in the log entries `985b773`, `be3ee1f`, `c8c127b` and `be686f2` matches the runs.** Two wording points | `plan/calibration-log.md` | Section 7 |

**What is right** (so nobody rechecks it):
- **The built model is the locked model.** Network `a77fec19351d`, routes `25248e45ca93`, signals `84041b0c1f95` in the working folder, equal to the lock and to what `r33_mainline` ran.
- **`r31_wbramp` ran the built files.** The built route file and the arm's differ in size only by line endings; their content hash is the same.
- **The rebuilt pages show the adopted model.** "Built Dec 24, 8:34 am from run r33_mainline_s6", network `a77fec19351d`, routes `25248e45ca93`, 65% (64–66), 47 of 73 in every run, "only 1 of 26 is over the count". All equal my recount. For about 35 minutes (`be3ee1f` to `6615598`) the pages said "the adopted model" over `r28_lead`; that is closed.
- **The repair share in the lock is reproducible.** I get 11,058 changed of 115,471: 9.58%, the lock's 0.0958.
- **The map page on a phone.** It opens on the model's area, a tapped cell zooms to roads and signals, no console error, no sideways scroll.

---

## 1. The lock and the committed signal plan disagree

| | Lock on main | Committed file on main | Working folder |
|---|---|---|---|
| `timings_estimated.add.xml` | `84041b0c1f95` | **`f18d5ab416eb`** | `84041b0c1f95` (modified, not committed) |
| `timings_estimated.csv` | – | the old greens | the new greens (modified, not committed) |

- `be686f2` changed three files: the lock, the log and `rebuild.py`. The two signal files that the rebuild rewrote were left out. `bf8897f` and `6615598` did not add them.
- What differs (from the two `.csv` files):

| Signal | Committed | Adopted |
|---|---|---|
| Glenmore & Macleod (`joinedS_2103349249_…`) | 53 / 14 / 30 / 37 | 55 / 14 / 26 / 39 |
| `GS_11938510075` | 36 / 78 | 40 / 74 |
| `GS_cluster_2091587317_29399051` | 78 / 6 / 24 | 77 / 6 / 25 |

- The network and route files are not tracked, so a clone cannot be checked against the lock without a rebuild. The signal file is the one output that is tracked, and it is the wrong one.
- Anyone who runs main's route file with main's committed signals gets a model nobody scored: the mainline routes with greens sized for the loop.
- `be3ee1f` did not have this problem only because the longer ramp left the signals unchanged.

### Fix

1. Commit the two files from the working folder. Check first that the `.add.xml` hashes to `84041b0c1f95`.
2. In `rebuild.py --update-lock`: after writing the lock, list tracked files under `sim/macleod` that differ from the last commit, and print "commit these with the lock".
3. In `rebuild.py --check`: say when a tracked output equals the lock but differs from the commit.

**Verify:** on a clean checkout of main, the content hash of `sim/macleod/timings_estimated.add.xml` is the lock's.

---

## 2. Why the helper's package loses 7 sites

The package is `r28med_pkg`: the median guarded arm build (`r28g_arm_s2`) with its own signals on the `uturn53` network. My scorer gives the log's figures: 68.5% (60.3–71.2), 44 in every seed, mean GEH 6.26, 108 not in, against `r28ref` 66.3%, 48, 6.65 and 1,387. The 7 sites go from 5 of 5 to 0 of 5 exactly as logged.

Count, plan and served for the 7, reference → package:

| Site | Count | Plan | Served | Served by seed, package | Kind |
|---|---|---|---|---|---|
| MACLEOD12 S | 2,786 | 2,786 → **1,610** | 2,729 → 1,558 | 1,547 to 1,565 | plan |
| ELBOW4 B | 1,105 | 974 → **589** | 958 → 584 | 582 to 586 | plan |
| ELBOW6 B | 1,425 | 1,425 → **1,151** | 1,407 → 1,136 | 1,131 to 1,141 | plan |
| SOUTHL5 B | 1,339 | 1,339 → **909** | 1,241 → 892 | 885 to 900 | plan |
| GLENMORE8 A | 5,772 | 5,822 → 5,565 | 5,530 → 5,348 | 5,317 to 5,377 | plan, one ramp |
| MACLEOD14 S | 2,594 | 2,647 → 2,594 | 2,407 → **2,103** | 2,085 to 2,133 | lost on the way, no queue |
| MACLEOD15 N | 1,606 | 1,667 → 1,606 | 1,618 → **1,249** | 1,082 to 1,365 | queue |

The first five barely move between seeds. That is the mark of a plan shortfall: the run delivers what it is asked.

### 2a. Four sites are short in the plan, and the build log says so

The log of `r28g_arm_s2` ends with "Demand gates at 16-17 h (FAIL)" and lists "18 sites planned under 80% of their count". Among them:

- `MACLEOD12 S … plan 1610 count 2786 (58%); lowest route share within 800 m upstream 7.5% on -254096346#3`
- `ELBOW4 B … plan 589 count 1482 (40%)`, `SIFTON1 A … plan 0`, `SIFTON1 B … plan 0`
- `SOUTHL5 B … plan 909 count 1339 (68%)`
- `entrance Macleod Trail S -> MACLEOD12 planned 1357 count 2786 OFF`
- the southbound line at Glenmore: ELBOW6 1,151 of 1,425.

**The mechanism is capacity thinning.** The build runs 16 sampler rounds. After each, every road or turn the plan overloads loses a share of its candidate routes, and the shares compound ("capacity thinning: no floor"). At the end 479 roads and 65 turns are thinned, 242 roads below 30% of their routes.

| Site | What the thinning removed (from the log's list) |
|---|---|
| ELBOW4 B | `turn 1531877323 -> 46786911 keeps 4.1% of 1,226`; `road 464891509#1 keeps 0.3%`; `turn -1421629491 -> 464891509#1 keeps 0.4%`. From an early round on, the sampler warns "no routes pass edge" for both Sifton site edges, in every later round. Sifton Boulevard ends with 0 cars each way (381 in the reference). ELBOW4 B is left with exactly ELBOW3 A's cars: 582, 586, 583, 583, 584 at both sites, seed for seed |
| MACLEOD12 S | `turn 464665346#1 -> 254096346#0 keeps 23.9% of 1,541` and 39 Ave SE itself at 7.5 to 10.8% (`254096346#0` to `#7`). The site's edge is the first piece past the north entrance. Cars that enter there to turn at 39 Ave were thinned away, and the entrance target was not met with through cars |
| SOUTHL5 B | "lowest route share within 800 m upstream 3.5% on `202588221#0`" (99 Avenue SE) |
| ELBOW6 B | named only in the southbound-line total; the build log does not say which road upstream was thinned |

**It is not the review 28 arm, and not the ramp guard, for three of the four.** Across the 18 guarded builds:

| Site under 80% of its count in the plan | Arm builds (of 9) | Baseline builds (of 9) |
|---|---|---|
| SIFTON1 A at 0 | 8 | 4 |
| MACLEOD12 S | 5 | 5 |
| ELBOW6 B under 1,300 | 2 | 2 |
| SOUTHL5 B | 7 | **0** |

- So ELBOW4 B, MACLEOD12 S and ELBOW6 B are a draw of the sampler seed under thinning, in both arms. Only SOUTHL5 B belongs to the arm. The arm adds targets on 90 Ave and Fairmount Drive, and the log shows those streets thinned to 1 to 14% of their routes; I did not trace the link to this site.
- The median build was picked by its simulated score. `s2` has the worst MACLEOD12 S plan of the nine (1,610; the others are 1,818 to 2,170 or over 80%).
- Main's fitted demand has all four at or near their counts in the plan (2,786, 974, 1,425 and 1,339).

**One more thing seen on the way: ELBOW4 has three targets.** The build fits ELBOW4 B to 1,420 ("split 52%, review 14"), its paper screen scores it against 1,482 (the helper's own `count_sites.json`, review 18's split), and the experiment scores it against 1,105 (`count_sites_r28.json`, main's figure). ELBOW4 A is 1,310, 1,248 and 1,625 in the same three places; SIFTON1 is 794 and 512 against 653 and 653. At 589 planned the site fails all three, so this did not cause the loss. It will decide the site once the plan is fixed.

### 2b. GLENMORE8 A: an on-ramp that main over-feeds

- The site is just past the merge of the Macleod on-ramp onto Glenmore eastbound. It runs at 65 km/h with no waiting in both models.

| | Reference | Package | Count |
|---|---|---|---|
| Glenmore mainline before the merge (`1269839274`), served | 4,387 | 4,489 | |
| On-ramp from Macleod (`314490063`), plan | 1,353 | 974 | **577** |
| On-ramp, served | 1,148 | 862 | |
| GLENMORE8 A, served | 5,530 | 5,348 | 5,772 |

- The package moved the ramp toward its count and lost the site. The reference passes the site with a ramp at twice its count.
- This is review 31's point about Glenmore's targets and the ramp counts at Macleod. The site's target of 5,772 needs about 1,280 from the ramp once the west entrance is held at GLENMORE7 A's 4,045. The targets do not agree with each other.
- Part of the served shortfall on the ramp follows from 2a and 2c: Macleod southbound brings fewer cars to the interchange (2,312 on `464635535` against 2,585).

### 2c. MACLEOD14 S: about 490 planned cars leave Macleod at 58 Ave, with no queue

- Plan 2,594, served 2,103. From 3 km upstream to the site, speeds and waits are equal to the reference or better.
- At Macleod & 58 Ave, planned and served cars arriving: Macleod 2,474 and 2,405; 58 Ave 799 and 776 on one side (`1451440581#0`), 223 and 229 on the other. Nearly everything planned arrives.
- Leaving south on Macleod: 2,594 planned, 2,108 served.
- So the cars reach the junction and do not continue on their planned route. Half the cars carry a rerouting device, and that is the likely cause. The package also plans 320 more cars onto Macleod from 58 Ave than the reference (799 against 479 on `1451440581#0`), which fits the review 28 arm's new targets at Blackfoot & 58 Ave.
- The stage 2 runs kept no car records, so I could not see where they went.

### 2d. MACLEOD15 N: a queue the reference does not have

| Northbound Macleod | Reference | Package |
|---|---|---|
| Speed at the site (`51312144#2`) | 35 km/h | 10 km/h |
| Waiting on `493339829`, just upstream | 4.2 veh-h | 22.6 veh-h |
| Waiting on `51312144#7`, downstream | 3.1 veh-h | 12.3 veh-h |
| Waiting on the last piece before Glenmore (`464635537#2`) | 6.1 veh-h | 11.7 veh-h |
| MACLEOD17 N, served | 1,607 | 1,782 |

- The queue stands back from the Glenmore interchange through the site. It is the only one of the 7 that varies by seed (1,082 to 1,365).
- With 108 cars held out in place of 1,387, more cars reach Macleod northbound (MACLEOD17 N passes in all 5 seeds). They then meet a signal plan re-timed from a plan that is short on Macleod southbound. I did not read the package's greens at the interchange against the reference's.

### 2e. Sites the log does not name

Five more sites lose seeds in the package: HERITAGE3 A 5 → 4, HERITAGE4 A 5 → 3, BLACKF7 A 5 → 3, MACLEOD13 N 5 → 4, MACLEOD14 N 5 → 4. The first three are **over** their counts (1,033 of 888, 921 of 775, 1,150 of 975). "All are now under their counts" is true of the 7, not of every loss.

### Fix

1. **Do not pick the stage 2 build by simulated score alone.** Take the median among builds that pass a plan screen: no audited site under 80% of its count in the plan that the reference has over 90%.
2. **Stop the thinning from emptying a counted road.** A floor on every road failed before (the helper's note in `build_demand.py`: 87 roads left over capacity). Protect only the turns into and out of a count-site edge, and the streets with their own site (Sifton, 39 Ave SE at Macleod).
3. **Make a build fail loudly when a site edge has no candidate route.** The "no routes pass edge" warning for the two Sifton site edges appears 36 times in this log and the build goes on.
4. **One target per site.** Fit, paper screen and score read three different ELBOW4 and SIFTON1 figures. Decide the split (review 14's, review 18's or main's) and write it in one file.
5. **GLENMORE8 A:** fit the on-ramp to its count and move the site's target to what the entrance plus the counted ramps can give, or mark the site as inconsistent. Do not count its loss against a build that fixes the ramp.
6. **MACLEOD14 S and 15 N:** rerun one seed of the package with car records, and read where the 490 cars go at 58 Ave and where the northbound queue starts.

**Verify:** a rebuilt package with Sifton above 300 each way, MACLEOD12 S planned over 2,500, and the same 108 not in.

---

## 3. The mainline rule (`be686f2`) and MACLEOD13A N

### 3a. Scope of the rule

I replayed the rule on the committed fitted demand and compared the built route file `25248e45ca93` with `2343cf019220` car by car.

| Check | Result |
|---|---|
| Flows the rule rewrites | 16 (four in each of the four hours) |
| Cars | 626: 142 leave 4–5 pm |
| Cars that differ between the two route files | 626, all from those 16 flows; no other car changed |
| New last edge | `276917739` for all 626 (was `53655597` for all) |
| First edge and departure time | unchanged for all 626 |
| Unconnected steps in the new routes | 0 |
| Cars left with both `458089290#0` and `217179248` (the loop) | 0 |
| Cars still ending on `53655597` by way of `48238002` or `40253559` | 0 |
| Cars still ending on `53655597` | 1,897 over four hours, none by way of the off-ramp |

- **589 and 626.** `r32_mainline` moved the 589 cars that looped in the repaired file. The rule works on the fitted file and catches all 16 flows. The other 37 cars start at the Heritage Drive SE entrance (`-480642837`); repair had sent them off Glenmore altogether. They are back on their fitted path as far as `48238002`. That is 11 more cars an hour than r32 tested, and `r33_mainline` ran the built file, so the adopted model is the tested one.
- The three conditions (ends on `53655597`, passes `48238002`, passes `40253559`) cannot match a trip that joins from Macleod. The rule is as narrow as it can be written.

Two gaps:
1. **It prints and carries on.** `Glenmore WB through trips kept on the mainline: 16` is a line in the output. A new fitted demand that matches 0 or 60 flows builds without comment. The helper's branch now drops these candidates before the fit, so 0 will be the right answer one day; the build should know which it expects.
2. **It changes where trips end.** `53655597` falls from 641 to 499 planned. Review 33 put the count behind that edge at about 1,017. The rule is right about the path; the fit still owes that exit its cars from Macleod.

### 3b. MACLEOD13A N is the masked site

| | `r31_wbramp` | `r33_mainline` |
|---|---|---|
| MACLEOD13A N, plan | 1,796 | 1,796 |
| Its plan by feeder: eastbound ramp left / northbound through / westbound ramp right / other | 589 / 547 / 446 / 214 | the same |
| Eastbound ramp left (`464635541#0`), served of 894 planned | 797 | **883** |
| Waiting on the eastbound ramp approach (`455709532`) | 16.4 veh-h | 7.3 veh-h |
| Cars planned over that approach | 1,279 | 1,148 |
| MACLEOD13A N, served (count 1,561, line 1,764) | 1,735 | **1,772** (1,770 to 1,776) |
| MACLEOD14 N, served (count 1,793) | 1,704 | 1,777 |

- The loop cars used the eastbound ramp approach. With them gone, the ramp left serves its plan, 86 more cars turn north, and the site crosses its line. MACLEOD14 N moves onto its count for the same reason.
- `r32_mainline`, with the old signals, gives 884 served and 1,761 at the site (2 of 5). So the routes do it; the re-timed signals add the last few cars.
- No other site changed between `r31_wbramp` and `r33_mainline` except MACLEOD17 N (2 → 1 of 5, the unstable one). GLENMORE7 B 3,307 → 3,461, as logged.
- **So yes: it is only the masked site.** It is review 34's prediction to the car (883 served, about 1,774).

Three cautions:
1. **The page gives the wrong cause.** The site table files it as "too many": plan right, model delivers more than counted. Its plan is 1,759 by the table's measure, GEH 4.9 against the count, a hair inside the "plan off" line. The model delivers less than its plan. The fault is the plan: the eastbound ramp left is planned at 894 and counted at 523.
2. **It is 6 to 12 cars over its line.** Any later arm that holds back Macleod northbound, or that ramp, will show "+1 site in every seed" again. Review 34 found that in three of four arms.
3. **The headline fell on a correct change:** 66.3% → 64.7%, four seeds of five lower. The log and the page both say why. Keep that sentence on the page while the site is out.

### Fix

1. In `rebuild.py`, keep the expected count beside the rule (16 for this fitted file) and stop when the count differs. Check that the tail's three edges exist and connect before using them.
2. Mark MACLEOD13A N as masked in the site table (review 34's fix 2), and give a miss over its count the cause "plan over" when the plan is over the count by GEH 4 or more.
3. Give the four ramp movements at Glenmore & Macleod their counts as fit targets (review 34's fix 3). That is what brings the site back for the right reason.

---

## 4. The split-edge gap fill (`6a4fce8`)

### 4a. What it does today

Replayed on the committed fitted demand:

| | Network `18c0e082f6c6` | Network `a77fec19351d` |
|---|---|---|
| Edges filled in | `495775864_s` 8,336; `1560907168_n` 5,077; `253744928#1_n` 3,512; `199120402_e` 2,823 | the same four, and `40253559_e` 4,974 |
| Filled edges that are not a named split | 0 | 0 |
| Gaps with two or more bridging edges | 0 | 0 |
| Gaps with no one-edge bridge, left to repair | 24 pairs, 12,078 cars | 23 pairs, 11,452 cars |

- Every fill puts a split piece back between its two neighbours. That is correct, and it is what the longer ramp needed.
- **The loop link is not hidden by it.** `458089290#0 → 314490064#0` (626 cars) has no one-edge bridge on either network, so it went to repair as before. Today the mainline rule removes it first.
- On the older network the four splits alone were 19,748 fills that the old 21.8% counted as repairs. The new measure is the right one.

### 4b. Where the rule is wider than its comment

The comment says "an edge split in the network (AERIAL_SPLITS) leaves a one-edge gap". The code does not look at `AERIAL_SPLITS`. It fills when `a → b` is missing and exactly one edge `m` has `a → m` and `m → b`.

- **A removed turn with a one-edge way round is filled the same way.** A slip lane beside a banned turn, or a short link beside a closed connection, would be inserted, printed under "split edges filled", and left out of the repair share. None exists today. The next turn ban or connection edit could make one.
- **"Exactly one" is counted over every edge in the network.** 2,704 edges in the built network allow no passenger car. If such an edge bridges a gap, it is either inserted (the router then fails or repairs it) or it makes two bridges and a real split is left unfilled. Neither happens today.
- **The stop did not move with the measure.** The share is 9.6% and `--max-repair` is still 0.25. The stop now needs two and a half times today's repairs to fire.
- **A skipped split is still silent** (review 35). `aerial_lanes()` skips a split when the edge is shorter than the split plus 10 m and prints nothing. The gap fill would then find no gap, and the lane patches for the missing piece would be the only sign.

### 4c. What repair still changes, unseen

- 11,058 cars are changed by repair. By extra length: 3,604 shorter or equal, 5,250 up to 200 m longer, 1,918 by 200 to 500 m, 206 by 500 m to 1 km, 80 by more than 1 km.
- At 4–5 pm, 590 cars have a repaired route more than 200 m longer than fitted. The largest group: **311 cars an hour, 470 m longer, at the gap `465134766 → -465134763`** (a link at Highfield Avenue SE). Then four groups at `460544428 → 460544427` on Macleod (124 cars, 310 to 470 m), and 58 cars sent 0.9 to 1.1 km round at `460544426#0 → 460544425#0` (Blackfoot to 46 Ave SE; review 34 saw these).
- Review 34 asked for this list in every rebuild. It is still not printed.

### Fix

1. Fill only with an edge whose id is a split's new piece: build the set from `AERIAL_SPLITS` (written by `build_network.py` to a small file, or imported).
2. Build the bridge table from edges that allow passenger cars.
3. Print any other one-edge bridge as "one-edge detour, left to repair", with cars.
4. Set `--max-repair` to 0.15.
5. Print flows whose repaired route is over 200 m longer, with cars an hour, and stop over a set total unless listed as known.
6. Stop the build when a split in `AERIAL_SPLITS` is skipped.

**Verify:** the lock reproduces with the narrowed fill (it must: all five fills are named splits).

---

## 5. The longer ramp (`be3ee1f`)

| Check | Result |
|---|---|
| Built network | `a77fec19351d`, the hash of the arm's network and of the lock |
| Built routes at that commit | `2343cf019220`, the same content as the arm's file (the two differ by line endings only) |
| Signals | `f18d5ab416eb`, unchanged, as logged |
| Default build | The block is under `if True:`; no switch is needed. `40253559` 44 m and 1 lane, `40253559_e` 30 m and 2 lanes, `464635546#0` 57.4 m, `464635546#1` 3 lanes, wired as review 33 drew |
| `r31_wbramp` against `r28_lead` | 66.3% (65.8–67.1) against 66.6%; seeds 48, 49, 48, 48, 49 against 48, 48, 49, 49, 49; mean GEH 7.00 against 6.97; not in 1,408 against 1,399. Only MACLEOD17 N changed |
| Targets | Waiting on `464635546#0` 1,774 → 4 s and on `40253559` 673 → 0 s; speed 40.7 → 46.0 km/h; right turn 662 → 664. As logged |

Small things:
- `if True:` with the comment "wbramp, adopted after r31" works. The adopted Elbow fix above it is plain code; this one could be too.
- The comment above `ARMS` still describes `REVIEW23_ARMS` as holding three arms, and the lock still does not record which arms were on (review 35).
- `sim/macleod/capacity_guards.json` has an entry for `40253559` and none for `40253559_e`. It is rewritten by the next demand build.
- The helper's branch names `40253559` in its ramp guard and side-exit rule. The edge still exists after the split, so the merge will not break on it.

---

## 6. The map page (`23de230` to `cfa07bc`, rebuilt in `6615598`)

### 6a. What was asked, and what is there

| Review 35 asked | Now |
|---|---|
| All 37 counted sections lit | **Yes.** All 37 section names are in the volume file and each is lit by name |
| The model's signal count | **74**, from the network. 79 signal nodes are listed, since some plans cover two nodes |
| A title that matches | "Calgary › South Calgary" |
| Each road's own figure | 3 to 7 pm reads the model's hourly targets, both directions summed. The footer says so |
| Opens on the lit area; "+" stays on it | Yes at 390 × 844 |
| `model.json` from the adopted run | `r33_mainline_s6`, network `a77fec19351d` |

Spot checks at 4–5 pm: the tile reads 4,712, MACLEOD12's target (2,786 + 1,926). Blackfoot 5 is 5,452 and Heritage 2 to 5 are 1,746 to 2,134, the figures review 35 expected.

### 6b. Three flaws

1. **58 Ave S3 shows one direction as both.** The model has a count site for one direction only there (73 sites are 36 pairs and this one). The page sums what it finds: 729 at 4–5 pm, under a legend that says "both ways". The daily count gives about 1,450. On the slider the road drops 43% at 3:00 pm and rises 62% at 7:00 pm.
2. **Every model road steps at 3:00 pm and at 7:00 pm.** Targets cover four hours; outside them the page falls back to the one Macleod day shape. At 3:00 pm the 36 two-way sections jump by a median of 18% (0 to +31%). At 7:00 pm they fall by a median of 25% (12 to 32%). Blackfoot and Heritage step the most. Inside each hour the figure is flat for four slider stops.
3. **25 lit roads are not counted by the model, and some are not in it.** A road is lit if any one of its points is inside the network's box. That lights Deerfoot Trail (two sections, 110,000 a day), 14 Street SW, 11 Street SE and Mission Road. The model's network has no road of any of those names. Glenmore 5 is lit by 2 of its 50 points. The label over the rest of the city says "coming soon", so lit reads as "in the model".

### Fix

1. For a section with one counted direction, leave the target out (use the daily estimate) or double-check it against the daily count before use.
2. Join the two sources smoothly: scale the day shape for each road so that it meets the target at 3 pm and 7 pm, or show targets only as a marked band on the slider.
3. Light a road without a target only when most of its points are inside the box and the model's network has a road of that name. Write the list into `model.json` at build time.

---

## 7. The log entries against the data

| Entry | Checked | Result |
|---|---|---|
| `985b773`, `r30_reroute` | 65.2% (64.4–67.1); seeds 47, 49, 48, 47, 47 against 48, 49, 48, 48, 49; not in +40; GLENMORE7 B 3,315 → 3,312; BLACKF3 B GEH 2.6 → 3.3; GLENMORE8 B GEH 6.9 → 8.2, plan down 131; directions and the two detours | All match. Review 35's correction is in |
| `be3ee1f`, `r31_wbramp` | Section 5 | All match |
| `c8c127b`, stage 1 | Arm passes 35 to 46 on the 70 shared sites, median 40; baseline 23 to 48; rank sum 68.5 of 81 | All match |
| `c8c127b`, stage 2 | 68.5% (60.3–71.2), 44 every seed, 6.26, not in 108; reference 66.3%, 48, 6.65, 1,387; the 7 sites; 70 shared sites 47, 49, 41, 49, 49 against 47, 48, 47, 47, 48; flows on the unbuilt signals 53.4% | All match |
| `be686f2`, `r32_mainline` | 65.2% (64.4–67.1); mean GEH 6.82; not in −4; GLENMORE7 B 3,450; GLENMORE8 B 4,660; BLACKF3 B 1,864; MACLEOD13A N 2 of 5 | All match |
| `be686f2`, `r33_mainline` | 64.7% (64.4–65.8); seeds 48, 47, 47, 47, 47; mean GEH 6.85 (−0.15); not in −28; GLENMORE7 B 3,307 → 3,461; GLENMORE8 B 4,625 → 4,655; BLACKF3 B 1,856 → 1,862; MACLEOD13A N 0 of 5, GEH 4.3 → 5.2 | All match |

Two wording points:
- **"Per seed" is in percentage points, not sites.** "+0, −3, −1, −1, −3" is 0, −2, −1, −1 and −2 sites. Review 34 gave the same arms in sites, so the two read differently. Say "points" in the entries, or give sites.
- **`r28ref` is not today's main.** It is the model before the 42 Ave arrow (signals `fab734d9eeeb`). The package should be compared again with a reference built on the adopted model once the helper merges.

---

## The brief's questions, in one place

| Question | Answer |
|---|---|
| Longer ramp: network and lock hashes | Right. Built files equal the lock and the arm's files |
| Does the default build include it cleanly? | Yes, with no switch. Review 35's guards are still missing |
| Did the pages still show `r28_lead`, and say so? | They did, honestly stamped, until `6615598`. They now show `r33_mainline_s6` and the adopted hashes |
| Is the gap fill correct? | Today, yes: five real splits and nothing else |
| Could it hide real route breaks? | Not today. By its rule, yes: any gap with exactly one bridging edge, split or not |
| The "exactly one" condition | Counted over all edges, including 2,704 that cars cannot use; not tied to `AERIAL_SPLITS` |
| Is the mainline rule narrow? | Yes: 16 flows, 626 cars (589 loop cars and 37 from the same flows), all ending on `276917739` |
| Page fixes | 37 lit, 74 signals, per-road targets: all there. Three flaws (section 6b) |
| Log entries | All figures match the runs |
| Why the helper's branch loses 7 sites | Four in the plan from thinning, one from a ramp main over-feeds, one queue, one unexplained loss at 58 Ave (section 2) |
| `be686f2`: is MACLEOD13A N only the masked site? | Yes (section 3b) |
| Anything else in `be686f2` | The signal plan it adopted was not committed (section 1) |

## The five most valuable next actions

1. **Commit `timings_estimated.add.xml` and `.csv` from the working folder,** and make `--update-lock` list tracked outputs that differ from the last commit (section 1).
2. **Before the helper's package is judged again, fix its plan:** protect the turns at count-site edges from thinning, fail the build when a site edge has no route, choose the stage 2 build among those that pass a plan screen, and settle ELBOW4 and SIFTON1 on one target each (section 2).
3. **Narrow the gap fill to named splits, lower the repair stop to 15%, and print the repaired routes that grew by over 200 m** (590 cars an hour today, 311 of them at one link) (section 4).
4. **Mark MACLEOD13A N as masked and fit the four ramp movements at Glenmore & Macleod to their counts.** That also settles GLENMORE8 A, which passes on main only with its on-ramp at twice its count (sections 2b and 3b).
5. **Map page:** drop the one-direction target on 58 Ave S3, smooth the steps at 3 pm and 7 pm, and light only roads the model has (section 6b).

## Not checked

- **Nothing was simulated or built.** I did not confirm that a rebuild from the committed code gives the locked files; I hashed the built files and replayed the route cleaning in Python.
- **The package's signals.** I did not compare its greens with the reference's, at the interchange or anywhere else.
- **Where the 490 cars go at Macleod & 58 Ave** in the package. The stage 2 runs have no car records.
- **ELBOW6 B's thinned road** and the link between the arm's Fairmount targets and SOUTHL5 B. The build log names the road for the second and not for the first.
- **Whether any "jammed" label in stage 1 is right.** I recounted passes and the rank sum, not the helper's jam test.
- **The helper's side-exit rule** (`529cf9e`) beyond reading it. No build has used it.
- **The rebuilt progress, drive-it and driver pages** beyond their stamps, the headline, the miss counts and the two new steps. Review 35 checked those pages in depth one build ago.
- **The map page on desktop, and dark mode.** One phone-size load only.
- **The jam map and the entrances map** of the new build.
- **Plan figures** count cars by departure hour. The site table shifts departures; its plan for MACLEOD13A N is 1,759 where mine is 1,796.
- Reviews 1 to 32 were searched, not read end to end. A finding here may repeat a passage my searches missed.
- The scripts for this review are in the session scratch folder `r36` (a temp folder; copy them if they should be kept).
