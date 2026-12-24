# Independent review 25 of the Macleod model: the scoring and experiment pipeline, and the seed rule

Written against main at `4ec0fc4` (r25, `departLane="best"` except on motorway and trunk starts, 63% GEH<5).

## What I had, and what I did

- **Read first:** reviews 22 to 24 in full; the pipeline, reproducibility and seed sections of reviews 12, 13, 16, 18 and 20 in full; the findings lists of all the others; the calibration log to r25.
- **Code:** `experiment.py` and `rebuild.py` line by line; the demand writer and command line of `build_demand.py`; the arm switches in `build_network.py`; `sweep.py`; `data/inputs.lock.json` through its six commits.
- **Runs, read-only:** `results.csv` (33 rows), the hourly edge files of all 60 seeds of the twelve 5-seed arms from r16 to r25, the `run.json` of r22 to r26, and the files in main's ignored `runs/variants/` folder. I recomputed every 5-seed score from the edge files; all twelve match `results.csv` to the decimal.
- **Nothing was simulated, and nothing in main's checkout was written.** r26 was running while I read; r27 had not started. I did not read the demand helper's folder, so its figures here are the ones in the log and the brief.
- Hashes below are `rebuild.sha()` (the file without its date line) unless I say "raw".

## Summary, ranked

| # | Finding | Kind | Size |
|---|---|---|---|
| 1 | **A demand arm built once cannot be read.** Two builds with the same flags differ by 14 points. Five SUMO seeds do nothing about that. With one build per arm the noise floor on a difference is about ±28 points; with two builds each (seeds 42 and 43) about ±20. The same SUMO time spent on 10 builds at 1 seed each gives ±9 | Statistics | Every demand decision now open |
| 2 | **`best_lanes()` still skips `<flow>` on main, and says nothing.** It changes 0 of 4,878 flows in the committed refit file and 0 of 6,174 in main's source demand. A file from `build_demand.py` runs all "free"; the same file adopted through `rebuild.py` runs "best". What is tested is not what gets adopted | Bug, live | About 4 points (r25's gain) between any helper arm and main's baseline |
| 3 | **The lock only works in one folder on one PC.** The network and demand hashes include the full checkout path from SUMO's header, and Windows line endings. A clone, a worktree or the Mac gets "outputs differ" for an identical build. `experiment.py` never reads the lock, and the one hash it records cannot be matched to it | Pin | The pin cannot do its job outside main's folder |
| 4 | **Arms read live files, and the hash is taken before the wait.** The r26 base arm runs on main's default paths while frozen copies sit unused beside it. Five networks passed through that default path in five minutes at 17:18 to 17:23. `run.json` was written 13 minutes before SUMO started in r25. SUMO reads the route file all through a run | Race | No run was hit. The margin on r26 was 4 seconds, on r25 64 seconds |
| 5 | **The seed rule for simulation arms is safe but nearly blind below 5 points, and seeds are not pairs.** Paired SD 2.5 points, correlation between arms across seeds −0.02. The rule catches a true +3 about one time in six. Mean GEH separates the same arms two to three times more sharply | Statistics | Proposed rule in section 5; it reverses no past adoption |
| 6 | **`r26_circles` changes three things at once.** 894 cars re-routed (234 in the scored hour) and 15 signal plans re-estimated, on top of the network. The other three r26 arms are clean | Experiment design | Read that arm with care |
| 7 | **Main's 63% cannot be rebuilt from a clean clone.** Three ignored input files are needed, and the map cannot be downloaded again. On this PC it can: the lock, the built files and the file r25 tested all agree | Reproducibility | Section 7 |

**What is sound:** the scorer's arithmetic, the site file (73 sites, 73 different edges, the audited set), the scored hour, r25's adoption order (tested, then locked, then committed) and r25's result itself (+4.1 points, every seed up, mean GEH down 0.57 at 18 standard errors).

---

## 1. Demand arms: the build is the unit, not the SUMO seed

### 1a. What the numbers say

- `r17e_fix42` against `r17e_fix43`: same flags, sampler seed 42 against 43. 45% against 59%. Per SUMO seed: +10, +15, +19, +10, +14.
- The brief reports the same 14 points on the helper's single-flag arms.
- Within one build, the five SUMO seeds have an SD of 1.9 points (section 5a). So the SUMO seeds agree with each other and the builds do not.
- Two builds give a rough SD between builds of 14 / √2 = **about 10 points**. From one pair that estimate is loose, but it is above 4 points with 97.5% confidence.

### 1b. What an arm's mean is worth

Variance of an arm's mean = 100 / builds + 3.7 / (builds × SUMO seeds).

| Design per arm | SUMO runs per arm | SD of the arm's mean | 95% noise floor on a difference between two arms |
|---|---|---|---|
| 1 build × 5 seeds (today) | 5 | 10.0 | ±28 |
| 2 builds × 5 seeds (review 22's ask) | 10 | 7.1 | ±20 |
| 5 builds × 3 seeds (review 18) | 15 | 4.5 | ±12.5 |
| **10 builds × 1 seed** | 10 | 3.2 | **±9** |
| 20 builds × 1 seed | 20 | 2.3 | ±6.3 |

- Every gain adopted since r12 adds up to 16 points (47% to 63%). A single-build demand arm cannot see an effect that size.
- **More SUMO seeds per build are wasted.** Going from 5 seeds to 1 raises the arm's variance by 3%. Going from 2 builds to 10 cuts it by five.
- **Picking the better build inflates the score.** The best of 2 builds sits 5.6 points above the method's true mean on average; the best of 5, 11.6; the best of 8, 14. `r17e_fix43` was the better of two, so about 6 of its 59 points are selection. Review 18 said "choosing on the score"; this is the size.

### 1c. Rule for demand arms

1. **Yes, run demand arms over several sampler seeds: at least 8 builds per arm, 1 SUMO seed each** (seed 1, with `--diag`). The same sampler seeds in every arm, and the baseline method rebuilt with them too. Main's one demand file is not a baseline for a method.
2. **Report the median build and the range**, and how many builds jammed (not inserted over 2,000). A jam lottery shows as two clumps, and a median reads through it where a mean does not.
3. **Verdict:** rank all 16 builds. "Better" if the arm's builds take at least 49 of the 64 pairwise wins over the baseline's (a rank-sum test, one-sided 5%) and the median is up. Anything less is "not shown".
4. **Adopt the median build's file**, never the best. Then confirm it on SUMO seeds 1 to 5 for the headline.
5. **First check whether sampler seeds pair up.** The helper already has each flag at seeds 42 and 43. If a flag's effect at 42 and at 43 agree within about 4 points for most flags, the seed is a fair pair and 4 builds per arm are enough. If they differ by 10 or more, they are not, and the table above stands.
6. **Screen on paper before simulating.** The plan's own GEH against the 73 sites, the gates file and cars per one-lane ramp need no SUMO and have no simulation noise. Compare builds 42 and 43 on these first. If they agree on paper and differ only in the run, the 14 points is one entrance jamming or not, and the fix is a capacity guard, not more seeds.

**Add to `experiment.py`:** `--builds FILE...` for one arm made of several route files, printing each build, the median, the range and the rank-sum verdict.

---

## 2. `best_lanes()` skips flows, silently

**Evidence.**
- `rebuild.py` line 61 matches `<vehicle ...departLane="free"...>` only.
- `build_demand.py` writes flows (`routeSampler --write-flows number`, line 1164) and then calls the same function (line 1302). It throws the two counts away (`_nb, _nf`).
- I ran the regular expression on the two committed demand files:

  | File | Flows | Cars | Changed now | Changed if `flow` is matched too |
  |---|---|---|---|---|
  | `variants/demand_r17e_fix43.rou.xml` | 4,878 | 109,107 | 0 | 4,878 |
  | `variants/demand_odtp.rou.xml` | 6,174 | 115,471 | 0 | 6,174 |

- Main's own model is not affected, because `rebuild.py` sends the flows through duarouter first, which writes them out as vehicles. Main's built demand has 77,341 cars on "best" and 38,130 on "free".

**Why it matters beyond the bug.**
- Any file made by `build_demand.py` and run with `-r` is all "free". Main's baseline is "best". r25 measured that difference at +4.1 points, 450 fewer cars left outside.
- The arms inside the helper's batch are fair to each other (all "free"). Against main's 63% they start about 4 points down.
- **Adoption changes the file.** A demand is adopted by pointing `DEMAND_SRC` at it; `rebuild.py` then repairs the routes, swaps the driver line and applies "best". So the adopted model is never the tested one for a demand arm. For r25 the tested and adopted files are the same (hash `19dd25f8…`); for a refit they will not be.

**Fix.**
1. Match `<(?:vehicle|flow) ` in line 61.
2. Count the elements that carry `departLane` and **stop** if changed + left-on-fast is not that count. Print both numbers in `build_demand.py` too.
3. One function, `finalise_demand()`, holding the driver line and the lane rule, called by both scripts. A demand arm is scored on the finalised file.
4. `experiment.py` prints, per arm, the driver line's hash and the count of each `departLane` value, and stops when arms differ in either without `--allow-mixed`.
5. Rerun the helper's baseline and arms after the fix. Until then, quote its differences, not its levels.

---

## 3. The lock is tied to one folder

**Evidence.**
- `sha()` removes the "generated on" line and nothing else. The lines after it hold SUMO's options with full paths: the built demand's header names the checkout folder three times, the network's header three times.
- So the locked hashes for the network and the demand are true only in main's own folder. In a clone, a helper worktree or on the Mac, step 5 prints "DIFFERENT" and stops with "the build is not reproducing the scored model" for a build that is the same below the header. The only way past is `--update-lock`, which defeats the pin. (`build_demand.py` strips these paths from its own output; `rebuild.py` does not.)
- **Line endings too.** `rebuild.py` rewrites the demand with `write_text`, and main's built signal file has Windows line ends as well: it has 548 CRLF line ends and matches the lock, as does a Windows checkout of the committed copy. On a Mac it will be LF and will not match.
- `experiment.py` never opens the lock. `run.json` holds one hash, of the raw network file with its date line, so it changes with every build of the same network: r23 has `b54de20c…`, r24 and r25 `4534b862…`, r26 `1c778c56…`, all for the network the lock calls `c9a7f27f…`. Review 20 said this; it is unchanged.
- The demand and signal files have no hash in any run's record. 12 of 33 rows in `results.csv` have an empty options column, which means "whatever main's three default files were at that minute".
- `requirements.txt` says `eclipse-sumo>=1.29`. A fresh install after the next release is a different simulator.

**What I could still verify, in main's folder:** the built network, demand and signal file hash to the three values in the lock; `runs/variants/demand_bestlocal.rou.xml`, the file r25 tested, hashes to the locked demand; and `r25_base` repeats `r23_join5` and `r24_base` in every column, so the default network and signal file had not changed under r25.

**Fix.**
1. **One canonical hash:** drop everything before the root element (`<net`, `<routes`, `<additional`) and turn CRLF into LF before hashing. Put it in one small module that both scripts import.
2. `experiment.py` writes the three canonical hashes per arm to `run.json` and to three new columns of `results.csv`, and prints beside each arm "locked model" or "not the locked model".
3. `rebuild.py --adopt RUN` (review 20's proposal, still not built): refuse unless the run's three hashes are the ones just built. Record the run name and score in the lock.
4. Pin `eclipse-sumo==1.29.0`.

---

## 4. Arms read live files, and the check comes before the wait

**How an arm is made today.** By hand: set `REVIEW23_ARMS`, run the rebuild in main's checkout, copy the three default files into `runs/variants/`, repeat, then rebuild once more to put main back. No script does it.

**Evidence, from file times on Dec 23.**

| Time | What |
|---|---|
| 17:15:34 | last r25 seed finishes |
| 17:16:38 | adoption rebuild starts writing main's default network |
| 17:17:56 | `net_r26base` and its demand and signal file copied |
| 17:18:51 to 17:22:12 | `elbow49`, `sfdrive`, `circles`, `tagged` built in place and copied: four other networks pass through main's default path |
| 17:22:42 to 17:23:10 | main rebuilt back to the locked model |
| 17:23:14 | r26 starts; **its base arm names the default paths**, not the `r26base` copies |

- The base arm is right (its raw network hash is the restored file's). The margin was 4 seconds, and it holds only because the steps were chained.
- **The hash is taken before the queue.** `experiment.py` writes `run.json` (line 187) and then waits for a slot (lines 191 to 193). `r25_bestlocal_s1`: `run.json` at 16:27:48, SUMO's first file at 16:41:10. `r26_tagged_s1` was written at 18:18, 55 minutes after r26 began. A rebuild in between gives seeds of one arm on different files, with a hash that says otherwise.
- **SUMO reads the route file in steps for the whole run**, about 40 minutes. The network and signal file are read once at the start. A rebuild rewrites `demand.rou.xml` in place, and "free" and "best" are the same length, so a swap in mid-run could be read without an error.
- r27's files (17:43 to 17:44) were made without touching main's three defaults. Good. But r26's base seeds, and anything queued with an empty options column, depend on nobody rebuilding main until they finish.
- **Stale files.** A run folder is reused, never cleared (`mkdir(exist_ok=True)`). A crashed or non-diag rerun leaves the old `tripinfo.xml`, lane data and FCD beside the new `ed.xml`, and the picture scripts read whatever is there.

**No run was scored on the wrong file that I can find.** The three reruns of each baseline agree to the last digit, which is the best evidence available.

**Fix.**
1. **Freeze at launch.** Before any SUMO starts, `experiment.py` copies each arm's network, routes and signal file into `runs/frozen/<canonical hash>.<ext>` (skipped if already there) and passes those paths. Nothing a later rebuild does can reach a queued or running job.
2. Hash again when scoring; stop if a file changed.
3. Clear the run folder at the start, or stop if it is not empty.
4. **Build arms outside main's folder:** `rebuild.py --out-dir DIR` so an arm never passes through the default paths. Until then, a lock file that `rebuild.py` takes and `experiment.py` respects.
5. **Check r26 when it lands:** `r26_base` must repeat `r25_bestlocal` exactly: 63.0 (61.6 to 64.4), 56,637 trips, 109 stuck, 1,405 not in. If any digit differs, a file moved under it and the whole batch is void.
6. **Reuse a baseline by hash** (review 20). `r23_join5`, `r24_base`, `r25_base` and now `r26_base` are 15 two-hour runs that could only repeat known numbers.

---

## 5. The seed rule for simulation arms

### 5a. The noise, from the twelve 5-seed arms

| | GEH<5 | Mean GEH |
|---|---|---|
| SD across seeds within an arm, pooled | 1.9 points (1.4 sites) | 0.17 |
| The same in r22 to r25 | 0.8 to 1.0 | 0.09 to 0.15 |
| SD of the per-seed difference between two arms, pooled over 12 A/Bs | 2.5 points | 0.22 |
| Standard error of a 5-seed mean difference | 1.1 points | 0.10 |

- **Seeds are not pairs.** The comment in the code says "same seeds = common random numbers". Across the 12 A/Bs the correlation between the two arms' seed scores averages −0.02 (range −0.65 to +0.65), and the paired SD (2.5) is the same as the unpaired one (2.7). Once a network or a lane differs, seed 3 of one arm shares nothing with seed 3 of the other. "Every seed up" is five separate draws, not five matched tests.
- **The noise floor an arm should beat is about ±2.5 points** on the mean of 5 seeds (2.2 standard errors), not 4.

### 5b. What the coded rule does

Rule today: every seed the same sign, and a mean of 4 points or more.

| True effect | Chance the rule says "better" |
|---|---|
| 0 | under 0.1% |
| +3 | about 17% |
| +4 | about 40% |
| +5 | about 70% |

- It almost never adopts noise. It also misses most real gains under 5 points.
- A tie is neither up nor down, and one site is 1.37 points, so ties are common. `r25_bestlocal` against `r24_best` is +1.4, 0, 0, +1.4, +1.4: "neutral", though mean GEH fell in every seed.
- In practice the rule has been worked around: r18 (+3.3), r19 late merge (+3.8) and r24 (+3.3) were all "neutral" and all acted on. Review 20 found the same.

### 5c. Mean GEH reads the same runs more sharply

| A/B | GEH<5: mean difference (t) | Mean GEH: difference (t) |
|---|---|---|
| r16 lag − no lag | −1.6 (−0.8) | +0.14 (+1.0) |
| r18 pushy − r17 | +3.3 (+2.4) | −0.40 (−2.9) |
| r19 late − r18 pushy | +3.8 (+2.9) | −0.33 (−2.6) |
| r19 early red − r18 pushy | −1.4 (−0.8) | +0.26 (+2.4) |
| r19 late − r17 (the package) | +7.1 (+7.1) | −0.73 (−13.5) |
| r20 fix − r19 late | −7.1 (−8.9) | +0.93 (+10.2) |
| r21 fix − r19 late | −8.2 (−9.5) | +1.32 (+9.0) |
| r22 fix − r19 late | +1.1 (+2.1) | −0.09 (−2.3) |
| r23 join5 − r22 fix | 0.0 (0.0) | +0.10 (+1.0) |
| r24 best − r23 | +3.3 (+4.7) | −0.25 (−9.4) |
| r25 bestlocal − r23 | +4.1 (+5.5) | −0.57 (−18.4) |
| r25 bestlocal − r24 best | +0.8 (+2.4) | −0.32 (−6.8) |

The percentage counts sites crossing one line; 6 to 10 sites sit between GEH 4 and 6 in every run. Mean GEH uses all 73 sites' movement.

### 5d. Proposed rule (simulation arms: network, signals, drivers, start lanes)

1. **5 seeds, same seeds in both arms.** Compute the mean difference in GEH<5 and in mean GEH.
2. **"Better"** if GEH<5 is up by **2.5 points or more**, or mean GEH is down by **0.22 or more** with GEH<5 not down. **"Worse"** on the mirror image. Otherwise **"no difference on the score"**.
3. **Guards on "better":** at most one seed lower than the baseline; cars not inserted not up by more than 150; no site going from passing in 5 seeds to passing in none.
4. **"No difference"** may still be adopted on other grounds (the photo, collisions, simplicity), with those grounds and the target sites written in the log, as was done for r23.
5. **A failed seed voids the arm.** Today the average is over the seeds that finished and the exit code is 0 (reviews 12, 16 and 20; lines 214 to 217 and 258).
6. **Headline on fresh seeds.** Each adopted model is chosen and reported on seeds 1 to 5. With r26 and r27 testing 7 arms against one baseline, the best arm's score is biased up by about 1 point. Add `--seed-from 6` and quote the adopted model on seeds 6 to 10.
7. Recompute the two thresholds from the last six A/Bs every ten rounds. The noise has halved since r16.

**Applied to the history:** r18, r19 late merge, r24 and r25 are "better"; r19 early red is "worse"; r16, r22 and r23 are "no difference"; r20 and r21 are "worse". No past adoption is reversed. Two verdicts change from "neutral" to "better", and both were adopted anyway.

**False alarms.** One-sided, each test is about 1.2%. Over 30 arms that is about a one-in-three chance of a single false "better". That is acceptable with item 6 as the backstop.

---

## 6. `r26_circles` is three changes

Compared with the r26 base files:

| Arm | Network | Cars with a different route | Signal plans changed |
|---|---|---|---|
| `elbow49` | changed | 0 | 0 |
| `sfdrive` | changed | 0 | 1 (the junction itself) |
| `tagged` | changed (speeds on 2 Blackfoot pieces) | 0 | 0 |
| `circles` | changed | **894** (234 leave 4 to 5 pm) | **15** |

- The circles slow the Crescent short cut, so the repair step chooses other routes for cars it was already repairing, and the signal estimate follows the new routes.
- That is partly the point of the arm. But its score cannot be given to the network change alone, and 14 of the 15 signals are elsewhere.
- **Fix:** review 20's `--only-tls` (keep every plan whose link list did not change), and print "routes: N cars differ; signals: N plans differ" per arm before launch. For circles, also run the new network with the base demand's routes kept wherever they are still valid.
- r27's three arms are clean by the same test: `bestneed` differs only in start lane (69,518 cars), `42wblead` and `elbowsouth` in one signal each.

---

## 7. Can main's 63% be rebuilt?

**On this PC, in main's folder: yes.** The three inputs match the lock, the three outputs match the lock, the tested r25 demand matches the locked demand, and reruns repeat to the last digit.

**From a clean clone: no.**

| Needed | In the repo? | Note |
|---|---|---|
| `sim/macleod/macleod.osm.xml` (1.9 MB) | No, ignored | **Cannot be fetched again.** Overpass returns today's map; the lock would reject it. One copy exists |
| `data/raw/speeds.geojson` (174 KB) | No, ignored | Live City download, no date |
| `data/raw/tmc.json` (176 KB) | No, ignored | Live download |
| `variants/demand_odtp.rou.xml`, `count_sites.json`, the signal file, the lock | Yes | |
| SUMO 1.29.0 | `>=1.29` | Not pinned |
| The steps | `rebuild.py`, then `experiment.py --hours 2 --seeds 5` | The README still stops at `smoke_test.py` (reviews 13 and 16) |
| Step 5 of the rebuild | | Fails in any other folder (section 3) |

- Seven other untracked variant files sit in main's checkout (`demand_odtp_main`, `demand_odtp_r11`, five old signal plans). None is needed for the 63%.
- The frozen files of every adopted model since r19 (`net_r19`, `demand_r22`, `r26base` and so on) are in the ignored `runs/variants/` only. They are the only record of what 58% and 59% were.
- On another machine the same files will not give the same digits. Expect the seed spread, about ±2 points.

**Fix.**
1. Commit the three inputs (2.2 MB together; OSM is ODbL and the City data is under its open licence, both already credited in the README). Then the lock checks files anyone can have.
2. Sections 3 and 4.
3. Four README lines: fetch, `rebuild.py`, `experiment.py`, the expected score.
4. A `--check` mode for `rebuild.py`: build into a scratch folder, compare canonical hashes with the lock, touch nothing. Run it in a fresh worktree once per adoption.

---

## Smaller things seen in passing

- **A site whose edge is missing scores as zero cars, silently** (line 228; reviews 16 and 20). Joins rename edges. Stop instead.
- The entrance-site list is still read from the default network whatever `--net` says (line 201).
- `--seeds 1` writes to `runs/exp/<name>`, five seeds to `<name>_s1`…; the two layouts can hold different runs under one name.
- The scorer checks out: `entered + departed` for the interval starting 16:00 against `hourly["16"]`; GEH on hourly volumes; `--scale` applied to the count; no site shares an edge; the working file is the audited 73 with review 17's BLACKF5 B change.
- `results.csv` has a `diagtest` row scored at 15:00 on one seed (review 16 asked for it to be marked).
- Main and the helper both number rounds `rNN` in separate folders (review 20). Arm names should say whose they are.

## The five most valuable next actions

1. **Fix `best_lanes()` for flows and make it stop on a miscount** (section 2). Then rerun the helper's baseline and arms.
2. **Change the demand design before more demand runs:** 8 or more builds per arm at 1 SUMO seed, median and rank-sum, paper screen first, adopt the median build (section 1c). Check from the helper's existing 42/43 results whether sampler seeds pair.
3. **Freeze each arm's three files at launch, hash them canonically, and write the hashes to `results.csv`** (sections 3 and 4). When r26 lands, check that `r26_base` repeats `r25_bestlocal` to the digit.
4. **Replace the coded verdict with section 5d's rule,** void an arm on a failed seed, and quote the headline on seeds 6 to 10.
5. **Commit the three input files, pin SUMO, and add `rebuild.py --check`** (section 7).

## Not checked

- The helper's folder: its results, its base demand, and whether its copy of `best_lanes()` is already fixed.
- r26's and r27's results. r26 was running and r27 had not started.
- Whether sampler seeds pair across arms (section 1c, item 5), and the split of the 14 points between the candidate pool, the thinning and routeSampler, which share one `--seed` (review 18).
- How long one `build_demand.py` build takes, which sets the real cost of 8 builds per arm.
- Whether a route file swapped in mid-run is in fact read without error on Windows. I reasoned it from how SUMO loads routes; I did not try it.
- `validate.py`, `site_table.py`, `jam_map.py` and `drive_trips.py` as readers of a run folder, beyond noting that folders are reused.
- The between-build SD rests on two builds. The design in section 1 should be re-costed once 8 builds exist.
