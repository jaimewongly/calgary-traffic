# Independent review 20 of the Macleod calibration: regressions from `03b9c34`, and the scoring and experiment pipeline

Dec 23, branch `review-20`, cut from main `03b9c34`. Review only: no SUMO was run.

## What I had, and what I did

- **Read first:** reviews 18 and 19 in full; the pipeline and seed sections of reviews 12, 13 and 16; the findings lists of all the others; the calibration log to r20.
- **Networks, read with sumolib:** the network main built at 12:03 from `03b9c34` (the r21 "fix" arm), and the adopted one the "old" arm uses (`net_r19`).
- **Runs:** all 10 seeds of r21 (`r21_oldnet`, `r21_fix`), which finished at 12:31 while I was reading, with the `--diag` seed of each. Read-only, from main's ignored `runs/` folder.
- **Demand:** the committed `variants/demand_odtp.rou.xml` and the two repaired copies the r21 arms ran on, compared car by car.
- **One test conversion** (netconvert only, a 600 m box around Macleod & 75 Ave, the same options as pass 1) to check a proposed join before recommending it.
- **Code:** `rebuild.py`, `experiment.py`, the join and connection lists in `build_network.py`, `data/inputs.lock.json` through its last four commits.

While I was writing, main's working copy changed (12:33): the 75 Ave join was commented out and r22 started. Finding 1 speaks to that.

## Summary, ranked

| # | Finding | Kind | What to do |
|---|---|---|---|
| 1 | **The 75 Ave join is still broken, in the same way.** r21: 49.6% (47 to 52) against 57.8% (56 to 59). The loop moved one node east: OSM node `11800010708` (the crosswalk) is inside the joined group and not in it. The note now in main's working copy blames the shorter Macleod green; that is not the cause | Network | Join all five nodes. A test conversion gives a clean junction. Or leave the join out, but for the right reason |
| 2 | **The lock and the committed signal file pin a network that was never tested, twice running.** `--update-lock` ran before the A/B at `2d6d709` and again at `03b9c34`. The demand helper merged `03b9c34` and is fitting and scoring the refit v2 on the broken network | Pipeline | Lock only what was adopted. The helper rebuilds before any refit number is read |
| 3 | **No build check exists that would have caught either loop.** Review 19 asked for one; it was not added. "Stop lines under 1 m apart" is too blunt (19 such approaches exist in the adopted network). An out-and-back test flags exactly the fault and one known stub | Guardrail | Four checks, section 3, with what each finds today |
| 4 | **The 224 dropped routes lost no demand.** 509 cars over four hours (107 in 4 to 5 pm), all mid-route, all reconnected, no start or end changed, no count site's plan changed. But the code would drop any edge without stopping | Pipeline | Stop on a first or last edge, and on any edge not named in advance |
| 5 | **The Elbow connection landed and spread the cars across two lanes, but won no site.** ELBOW5 A 975 → 966, ELBOW4 B 944 → 911. The same 985 cars an hour reach the stretch in both arms | Network | Read it in r22, away from 75 Ave. Do not count the +1 site |
| 6 | **The r21 arms were a fair pair, but nothing in the tool shows that.** Same seeds; demands differ in 1,357 cars by the 0.2 m pieces only; signal files differ at 75 Ave and by one character elsewhere. Three changes shared one arm. The baseline arm was run three times to the same last digit | Experiment design | Print what differs between arms; one change per arm; reuse a baseline by hash |
| 7 | **The seed rule is applied one way for gains and another for losses.** Two changes that the rule called neutral (+3.3, +3.8) were adopted; as a package they pass it (+7.1, every seed up), which the log does not say. Three different "scores" are in use. The "median of 5 builds" rule exists nowhere in code | Scoring | One written rule, section 7 |

---

## 1. Macleod & 75 Ave: the same loop, one node further east

### 1a. What r21 shows

| | `r21_oldnet` | `r21_fix` (main at `03b9c34`) | `r20_fix`, for reference |
|---|---|---|---|
| GEH<5, seeds 1 to 5 | 59, 56, 58, 58, 59 | **52, 49, 51, 47, 49** | 51, 48, 51, 53, 51 |
| Per seed against the old network | – | −7, −7, −7, −11, −10 | −8, −8, −7, −4, −8 |
| Cars moved on by the model | 162 to 190 | 257 to 306 | 306 to 344 |
| MACLEOD15 S, count 2,885 | 2,728 | **1,299**, GEH 34.7 | 1,592 |
| MACLEOD14 S, count 2,594 | 2,379 | 1,588, GEH 22.0 | 1,762 |
| MACLEOD13A S / 13 S / 12 S | GEH 2.7 / 1.1 / 1.2 | GEH 14.8 / 9.3 / 7.1 | – |
| MACLEOD15 N, count 1,606 | 1,595 | 1,228, GEH 10.0 | 1,238 |

It is slightly worse than r20. In the diag seed the lead car in the northbound left lane (`1560907160#1_3`) is moved on 21 times, as in r20.

### 1b. Why

OSM way `172500720` (75 Avenue SW) ends with these nodes, west to east:

| Node | What it is | In the join at `03b9c34`? |
|---|---|---|
| `172682787` | the frontage road meets 75 Ave | yes |
| `13151619503` | signal stop line | yes (added by `03b9c34`) |
| `11800010708` | **the signalled crosswalk**, 2.7 m east | **no** |
| `13151607092`, `13151607091` | the two Macleod carriageways | yes |

With a node on each side of it in the group, `11800010708` cannot be dissolved, so it stays as its own junction with four 0.2 m pieces:

| Piece | Runs |
|---|---|
| `172500720#7`, `-172500720#8` | out of the signal to node `11800010708` |
| `172500720#8`, `-172500720#7` | back into the same signal, **each with a stop line** |

The plan built for it (`cluster_13151607091_13151607092_13151619503_172682787`, greens 100 / 6 / 6 / 22):

| Movement | First stop line is green in | Second, 0.4 m on, is green in |
|---|---|---|
| Macleod southbound right to 75 Ave | the 100 s Macleod phase | the 22 s phase only |
| Macleod northbound left to 75 Ave | the 100 s phase (on yield) and its 6 s arrow | the 22 s phase only |
| 75 Ave eastbound across or left | the 22 s phase | the 6 s frontage phase only |

- The southbound right shares the kerb lane with through traffic (`460544438#3` lane 0). One right-turner held 0.4 m into the junction closes that lane for most of the cycle.
- Edge data, seed 2, 4 to 5 pm: Macleod southbound into the junction 2,577 → 1,418 cars at 4 km/h; northbound 1,620 → 1,182; 75 Ave eastbound 101 → 60 at 0.6 km/h; the frontage road at 2 km/h.

### 1c. The note now in main's working copy has the wrong cause

It says "the frontage road got its own 22 s phase and Macleod's green fell from 118 to 100 s". A 100 s green on a 150 s cycle gives three through lanes room for about 3,600 cars an hour. The count is 2,885 and the old network carried 2,728. Eighteen seconds of green cannot halve the flow. The loop can, and it is there in the file.

That matters for what happens next: "joins at 75 Ave cost 8 points" would be the wrong lesson. No working join has been tested yet.

### 1d. Fix

1. **Join all five:** `"172682787 13151619503 11800010708 13151607091 13151607092"`.
   - I converted a 600 m box around the junction both ways, with pass 1's options.
   - The four-node join reproduces the loop exactly (same piece names), so the test is a fair copy.
   - The five-node join gives one junction with four approaches (Macleod north and south, 75 Ave, the frontage road) and no leftover node. The shortest approach is 50 m.
2. **Give it hand phases.** netconvert gives the frontage road a through movement onto Macleod and both new legs their own phase. Run 75 Ave and the frontage road together (they are 14 m apart and carry 101 and 3 cars an hour), so Macleod keeps about 118 s. Review 19 said the same.
3. **Test it as its own arm**, against the no-join network, 5 seeds. Target: 75 Ave collisions 5 → 0 with MACLEOD15 S and 15 N unchanged.
4. If r22 (no join) goes ahead first, correct the comment so the reason on record is the loop.

---

## 2. What main says is "the scored model" is the broken network

**Evidence.** The network hash in `data/inputs.lock.json`, by commit:

| Commit | Locked network | Was it tested when locked? | Score when tested |
|---|---|---|---|
| `5915ba2` (review 17) | `34751ca5…` | yes, `r17_len` | 51%, then 58% with the new drivers |
| `2d6d709` | `24117f86…` | no; r20 ran afterwards | 51% |
| `03b9c34` | `6de98a35…` | no; r21 finished 27 minutes after the commit | 49.6% |

- `rebuild.py` at `03b9c34` prints "rebuild ok" for the 49.6% network, because step 5 only asks whether the build repeats the lock.
- The committed `timings_estimated.add.xml` matches that lock (`af83202f…`), so it too is the broken junction's plan.
- The adopted 58% model (`net_r19`, `timings_r19`, `demand_r19`) lives only in main's ignored `runs/variants/` folder. Its three hashes are in no commit after `5915ba2`. Since `2d6d709`, no commit on main builds it.
- **The demand helper's branch merged `03b9c34`** (`f8226eb`) and rebuilt at 12:06. Its network has the same four 0.2 m pieces and node `11800010708`. Its arms `r21_main` and `r21_b1` were running on it at 12:20. Any refit number from that network has Macleod southbound capped near 1,300 at 75 Ave, in both the baseline and the refit. An earlier row in its results is already labelled "buggy 2d6d709 net".
- The lock is read by `rebuild.py` only. `experiment.py` never looks at it. `run.json` now holds a network hash, but of the raw file with its date line, so it cannot be matched to the lock (`fe534f6f…` against `6de98a35…` for the same file). The demand and signal files still have no hash anywhere in a run's record (review 16).

**So yes: a broken build can be adopted by mistake, and in the sense that counts it was.** It became main's build script, lock and signal file, and another branch built on it.

**Fix.**
1. **Network changes are candidates until scored.** `rebuild.py --update-lock` writes a `candidate` block. A new `--adopt RUN` moves it to `outputs` and records the run name, its 5-seed score and the commit. `--adopt` refuses if the run's hashes are not the candidate's.
2. **`experiment.py` hashes all three files per arm** with `rebuild.sha()` (not the raw bytes), writes them to `run.json` and `results.csv`, and prints beside each arm "locked model", "candidate" or "neither".
3. **Tell the helper now:** rebuild on the corrected `build_network.py` and rerun both of its arms before reading them. A refit and a baseline on a broken junction do not give a fair difference; the refit moves cars away from Southland and may load 75 Ave more or less than main's plan does.
4. **Commit the adopted three hashes** to the lock today, even before the tool changes, so there is a record of what 58% was.
5. Use arm names that say whose they are. Main and the helper both have runs called `r21_…`, in different folders, for different things.

---

## 3. Build checks that would have stopped this

Review 19 proposed a stop in `rebuild.py` for short signal approaches. `03b9c34` did not add it, and review 19's own "not checked" line (whether the join gives a clean junction) was not checked either. The price was 10 two-hour runs (about half an hour of the PC). Each check below takes about a second. I ran all four on both networks.

| Check | Rule | Adopted network | `03b9c34` network |
|---|---|---|---|
| **A. Out and back** | A node whose every neighbour is one and the same signal, reached by pieces under 5 m | 1 hit: `12202869616` at 58 Ave & 1A Street (carries no cars; name it in an allow list) | 2 hits: that one and **`11800010708`** |
| B. Any signal approach under 1 m | (the rule as first proposed) | 19 hits | 19 hits |
| **C. Join completeness** | For each `FORCED_JOINS` entry, any OSM way node lying between two joined nodes that is not joined | – | 3 hits: `11800010708` (real), and one each at Blackfoot & 42 Ave and Blackfoot & 58 Ave that netconvert dissolved (harmless) |
| **D. Signal file fits the network** | Every signal in the network has an `estimated` plan, with one state letter per link | passes | passes |

- **A is the stop.** It finds exactly the fault, in both r20 and r21 forms, and nothing else new. Put it in `rebuild.py` after step 2.
- **B cannot be a stop** as written: the 19 are ordinary short pieces. Keep it as a printed count, and stop only if the count rises.
- **C is a warning, printed before the build.** It would have named `11800010708` when the join was first typed. It needs only the OSM file.
- **D closes review 19's other point** (a fresh clone ran 75 Ave on netconvert's placeholder plan for one commit). Put it in `experiment.py` too, per arm, before any SUMO starts: it also catches a `-t` file made for a different network.

Two more, for the same step:

- **E. A cheap first-hour test.** After a network change, run seed 1 for the first hour only and compare each count site's 3 to 4 pm flow with the last adopted run's. In r21 that hour already had MACLEOD15 S down 11% and MACLEOD16 S down 10%, with no other site beyond 5%. A stop at 8% would have caught it in about 8 minutes, before the other 9 runs were started. The headline would not have: at 3 to 4 pm the two arms were 52% and 53%. (It is a SUMO run, so it belongs in `experiment.py --smoke`, not in `rebuild.py`.)
- **F. Route drops**, section 4.

---

## 4. The 224 dropped routes: no demand was lost

**What `rebuild.py` lines 115 to 139 did.** The join removed edge `172500720#6`. The script deleted that name from every route in the committed demand, then let `duarouter --repair` reconnect.

| Question | Answer |
|---|---|
| Routes (flows) naming the edge | 224 of 6,174 |
| Cars on them | 509 over the four hours: 119, **107 in 4 to 5 pm**, 140, 143 |
| Where the edge sat in the route | In the middle, in all 224. Never first or last |
| What the movements were | 75 Ave eastbound onto Macleod north (324 cars) and south (155); the frontage road onto Macleod (30) |
| Cars dropped by the repair | 0. Both builds hold 115,471 cars with the same ids |
| Cars whose start or end changed | 0 |
| Cars rerouted another way | 0. 1,357 cars differ between the two builds, and every one differs only in the names of the 0.2 m pieces at 75 Ave |
| Count sites whose planned 4 to 5 pm cars changed | None of the 73 |

So nothing was silently removed. Cars per hour lost: zero. The drop was a rename.

**Why the code still needs a guard.** It was safe this time by luck of geometry:

- It drops any edge the network no longer has, prints the top 8 and carries on. A typo in `AERIAL_REMOVE`, or a re-download of the map, would thin routes the same quiet way.
- If the vanished edge is a route's first or last, the car's start or end moves and nothing says so.
- `--repair` reconnects by the cheapest path. Here that was 0.4 m. Where a real link was removed it could be a long detour past a count site.
- It reports routes, not cars. 224 sounded large; it was 107 cars in the scored hour.

**Fix, in the same block.**
1. Take the expected list from the build: an `EXPECTED_GONE` set next to `FORCED_JOINS` and `AERIAL_REMOVE`. Stop if an edge outside it is missing.
2. Stop if any route loses its first or last edge.
3. Print cars in the scored hour, and after the repair print the largest change in any count site's planned cars. Stop above 20 cars an hour.

---

## 5. The Elbow connection: in the network, working, and not a site

**It landed as written.** `460544449#8` now links lane 0 → 0, lane 1 → 1 and lane 1 → 2 into `1475145921#0`. No other connection in the network changed apart from the 75 Ave and 39 Ave pieces (19 removed, 11 added, all accounted for).

**It does what it was meant to do at the stop line.** Diag seed, 3 to 4 pm:

| Lane | Old | With the fix |
|---|---|---|
| Stop-line piece, kerb lane | 859 cars | 647 |
| Stop-line piece, middle lane | 24 | 280 |
| `460544449#8`, median lane | 102 at 38 km/h | 369 at 23 km/h |

**It did not move the sites.** 4 to 5 pm, seeds 2 to 5:

| Site | Count | Old | With the fix |
|---|---|---|---|
| ELBOW5 A | 1,162 | 975, 966, 971, 989 | 965, 970, 949, 980 |
| ELBOW4 B | 1,105 | 951, 940, 942, 944 | 932, 916, 907, 890 |

- The cars reaching the stretch (`460544449#5`) are 982 and 986 an hour in the two arms. The plan asks for about 1,100 at the site. So the stop line was not what held ELBOW5 A at 970; the cars are not arriving. Review 19's "+1 site" does not hold.
- The kerb lane upstream still crawls (6 km/h, 49% occupied) while the median lane runs at 23 km/h. Drivers stay right for the last 350 m. That is lane choice, not capacity.
- ELBOW4 B is 30 cars lower. It may be the 75 Ave fault reaching it through rerouting, or the next signal now receiving cars in bunches. r21 cannot say, because the same arm carried the join.

**Do.** Keep the connection: it matches the lanes on the ground and takes the model's stuck cars on `460544449#5` from 4 to 0 (seed 2). Read ELBOW5 A, ELBOW4 B and the Elbow collisions in r22, which has it without the join. Then look upstream for the missing 115 cars an hour (the side streets between 58 Ave and 50 Ave, and the 54 Ave crossing review 19 named).

---

## 6. Were the arms compared fairly?

**r21, checked item by item.**

| Item | Old arm | Fix arm | Fair? |
|---|---|---|---|
| Seeds | 1 to 5 | 1 to 5 | Yes |
| Run options | `BASE` | `BASE` | Yes |
| Drivers | `lcStrategic` 0.3, `lcAssertive` 2.5, `impatience` 0.5 | the same line | Yes |
| Demand | `demand_r19` | main's repaired `demand.rou.xml` | Yes: 1,357 of 115,471 cars differ, by the 0.2 m piece names only |
| Signals | `timings_r19` | `timings_estimated` | Nearly: the 75 Ave plan, plus one letter in a yellow at Macleod & 42 Ave |
| Count sites | the audited 73 | the same | Yes |
| Entrance-site list | read from main's default network for both arms (review 16) | | Harmless here |

So the −8 is real and belongs to the network. But I had to open six files to know that. Three things in the design made it harder to read than it needed to be:

1. **Three changes in one arm.** `r21_fix` is the join, the 39 Ave stubs and the Elbow connection together. `r20_fix` was two. When the arm lost 8 points, the Elbow change could not be read at all (section 5), and review 19 had to work out by hand that the stubs were innocent.
2. **The baseline was simulated three times.** `r19_late`, `r20_oldnet` and `r21_oldnet` agree to the last digit in every column (57.8, 56.2 to 58.9, 174 stuck, 1,888 not in). That is good news about repeatability, and 10 two-hour runs that told nothing.
3. **The whole signal file is re-estimated for the new arm.** Today that changed one stray letter. With the refit it will change 46 signals (review 19). An arm meant to test a junction then also tests a new plan everywhere.

**Fix, in `experiment.py`.**
1. Before launching, print a line per arm against the first: "network: same / differs", "routes: N cars differ", "signals: N plans differ (names)". Stop if more than one of the three differs and `--allow-mixed` was not given.
2. Reuse a baseline: if an arm's three hashes, options and seeds match a finished run, copy its results and say so.
3. For a network-only test, keep every other signal's plan: estimate, then copy the old plan back for each signal whose link list did not change. A `--only-tls ID` option on `estimate_timings.py` does it.
4. One change per arm when the changes are at different places. The slots are there: 15 runs fit in the time r20 took.

---

## 7. The seed rule

**What the code does** (`experiment.py` lines 285 to 299): against the first variant, per-seed differences in GEH<5; "better" or "worse" only if all seeds share a sign and the mean is 4 points or more; otherwise "neutral, decide on the target sites".

**How it has been applied.**

| Decision | Per seed | Rule says | Done |
|---|---|---|---|
| r16 northbound lag | −7, −5, +4, −1, +1 | neutral | rejected, on target sites |
| r18 pushier drivers | +0, +5, +0, +5, +5 (mean +3.3) | neutral | adopted: "no seed got worse" |
| r19 late merge | +7, +1, +5, +0, +5 (mean +3.8) | neutral | adopted: "no seed got worse" |
| r19 early red | +4, −5, −1, −4, +0 | neutral | rejected |
| r20 fix | −8, −8, −7, −4, −8 | worse | not adopted as a result, but left on main as code |
| r21 fix | −7, −7, −7, −11, −10 | worse | same |

- **Gains and losses are treated differently.** A neutral result with a positive mean was adopted twice with a reason outside the rule; "no seed got worse" counts two ties as support. A "worse" result stayed in the build script both times.
- **The two driver steps are sound as a package.** `r19_late` against `r17_len`, per seed: +7, +7, +5, +5, +11, mean +7.1. That passes the rule cleanly. The log should say so, because each step alone does not. (Review 19's caution stands: most of it is one junction.)
- **Three scores are in use, and they differ.** For the adopted run: the mean of the five seed percentages is 57.8%; the percentage on the seed-mean flows is 43 of 73, 58.9%; passing in every seed is 38 of 73, 52.1%. The log and the progress page quote the first. Review 19 counted sites on the second.
- **No median is computed anywhere.** The sim-seed headline is a mean with a range. "Median of 5 sampler builds" (review 18) is a plan, not code: nothing says what is ranked, on how many sim seeds, or against which baseline.

**One rule, written once at the top of the calibration log and printed by the tool.**
1. **Headline:** mean of the 5 seed percentages, with the range. Always beside it: sites passing in every seed. Nothing else is called "the score".
2. **A/B verdict:** as coded. Add: a tie counts as neither up nor down, and "neutral" may be adopted only with the target-site evidence written in the log entry (which sites, which way, in how many seeds).
3. **Stacked changes:** when two neutral steps are adopted in a row, run or compute the package against the last adopted baseline and record that verdict. If the package is also neutral, say so on the progress page.
4. **A "worse" verdict reverts the code** in the same commit that logs it. Main never carries a change whose arm lost.
5. **Demand builds (the refit v2):** build 5 sampler seeds. Score each on the same 5 sim seeds, the same network and one signal file (review 19). Rank the builds by their headline. Report the median build's headline and the range across builds, and adopt the median build's file. Compare it with main's demand run in the same batch on the same network and signal file. Add `--builds` to `experiment.py` so the ranking is printed, not done by hand.
6. **Still open from reviews 12 and 16**, and still true in the code: a failed seed leaves the average and the exit code looking normal (lines 214 to 217, 258); a site whose edge is missing from the network scores as zero cars without a word (line 228). With joins renaming edges, the second one matters more now. Stop on either.

---

## Smaller things seen in passing

- `sim/macleod/timings_estimated.csv` was not committed with the signal file at `03b9c34`. The committed copy still has the old 75 Ave row.
- Every netconvert log of the `03b9c34` build carries a warning naming the joined 75 Ave junction ("Intersecting left turns ... from lane `16704511_0`"). `rebuild.py` could print any warning that names a junction in `FORCED_JOINS`.
- `rebuild.py` still re-routes `variants/demand_odtp.rou.xml` (review 19, section 9). When the refit is adopted, the repair share (21.8%) and section 4's guard both change meaning.

## The five most valuable next actions

1. **Correct the record on 75 Ave** (section 1c), then test the five-node join with hand phases as its own arm. Read the Elbow change in r22.
2. **Tell the helper its network is the broken one**; rebuild and rerun before any refit v2 number is used (section 2).
3. **Add checks A, C and D and the route-drop guard** (sections 3 and 4) before the next network edit.
4. **Lock what was adopted, not what was built**, and hash all three files per arm (section 2).
5. **Write the one seed rule**, including the build-median procedure, before the 5 refit builds are scored (section 7).

## Not checked

- Nothing was simulated. The five-node join was converted in a 600 m box with pass 1's options only; the later passes (bays, aerial lanes, right on red) and the signal plan it gets are not checked. It needs one full build and check A.
- Why ELBOW4 B fell by 30 cars. r22 should show whether it was the join.
- Why netconvert dissolved the in-between node at the two Blackfoot joins and not at 75 Ave. Check C treats all three alike, which is why it is a warning.
- The helper's run folders: I read its network and the names and times of its runs, not its results.
- r22, which started as I finished.
- The scripts for this review are in the session scratch folder `r20` (a temp folder; copy them if they should be kept).
