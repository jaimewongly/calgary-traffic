# Independent review 18 of the Macleod calibration: the demand refit before it is switched on, the Blackfoot shortfall, the Elbow entrance, collisions

Dec 23, branch `review-18`, cut from main `713fbdc`. Review only: no SUMO was run.

## What I had, and what I did

- **Read first:** reviews 12 to 17, the plan notes, the calibration log to r18, the driver sheet, `build_viewer.py`, and all of `scripts/build_demand.py` (the refit code from `2e74d80`).
- **The refit, as committed:** `sim/macleod/variants/demand_r17e_fix43.rou.xml` and `timings_r17e_fix43.add.xml`.
- **The refit's candidate pools:** from the demand helper's own build folder, read-only. They are from its last build (same flag family as `fix43`, about an hour later), so pool numbers are "the helper's last build". Where I could, I checked them against the committed plan.
- **Runs:** `r17_len` seed 1 `--diag` (the latest complete one: `vehroutes`, `sumo.log`), and the `r19_pushy` seed 1 log while it was still running (to 16:35).
- **Counts:** `count_sites.json` (the audited 73), `docs/data/volumes.geojson`, and the City turning counts in `tmc.json`.
- **Line numbers** are `scripts/build_demand.py` at `713fbdc` unless another file is named.

## Summary, ranked

| # | Finding | Kind | Expected effect of the fix |
|---|---|---|---|
| 1 | **The Blackfoot diagnosis is backwards.** The pool is not missing Glenmore-to-Blackfoot routes: it holds 2,700 to 9,000 on each of the four ramps, and the plan already sends about 1,900 cars/h that way. What is missing is the opposite turn. The City counted 1,676 cars/h leaving Blackfoot southbound for Glenmore; the plan sends 482. The capacity thinning cut the ramp's candidates from 5,641 to 49 | Demand code | BLACKF4 B, 5 B, 6 B and GLENMORE8 B can pass on paper (4 of the 16 paper misses), with 58 Ave and Fairmount likely to follow |
| 2 | **The 59% was picked from two builds 14 points apart.** Same flags, sampler seed 42 gives 45%, seed 43 gives 59%. The thinning in finding 1 is why one seed can swing it: 193 well-used roads keep under 1% of their routes, so a few random draws decide the plan | Method | An honest number for the refit. Expect it nearer 50% than 59% until finding 1 is fixed |
| 3 | **Elbow: the 657/h is a leftover of three targets that do not add up, not a measured volume.** The City's Sep 2026 turning count has 770 southbound there (daily count: 867). The refit took the missing cars and gave them to Sifton eastbound: 653 planned against 455 counted. The backlog on main is mostly a model artefact, but the fix over-corrects by 110 to 210 cars/h | Demand targets | ELBOW3 B, ELBOW4 A and SIFTON1 A pass on paper; the entrance carries a real 770 to 870 |
| 4 | **The refit cannot be switched on main as committed.** Its signal file does not fit main's network at the two junctions it was made for. It carries the old driver settings. It double-counts 382 cars/h at the Glenmore east entrance. On paper it tops out at 78% | Pipeline | A valid test on main |
| 5 | **12 of the 18 collisions have one cause, and it is the suspected option.** At both places a give-way junction sits 0.2 m to 60 m before a signal, the red queue stands across it, and `--ignore-junction-blocker 20` lets side-street cars drive through the standing cars. The two signal conflict warnings are about a signal program the run never uses | Network, run options | 12 fewer collisions a run; warnings can be ignored |
| 6 | **BLACKF6 B sits on the wrong side of an on-ramp** (the same fault review 17 found at BLACKF5 B). **Route choice in the run is sound:** 4.6% of cars change route, the median detour is 4% | Count site; routing | BLACKF6 B from GEH 15.8 to about 8 before any demand change |

---

## 1. Blackfoot: the routes exist, and the thinning removes them

### 1a. What the counts say, in driving order

Southbound, with the City's turning counts beside the site counts (4 to 5 pm):

| Point | Count | Plan (`fix43`) |
|---|---|---|
| BLACKF4 B, north of 53 Ave | 2,820 (turning count 2025: 2,764) | 1,693 |
| Joins at 58 Ave: westbound left + eastbound right | 611 + 891 = 1,502 (2025) | 693 + 197 = 890 |
| BLACKF5 B, 58 Ave to Glenmore | 4,225 (turning counts: 3,707 in 2025, 4,198 in 2015) | 2,056 |
| **Leaves to Glenmore westbound, ramp `4814000`** | **798** (2015) | **44** |
| Joins from Glenmore westbound, loop `1570327369` | 154 | 551 |
| **Leaves to Glenmore eastbound, ramp `4472710`** | **878** | **438** |
| BLACKF6 B (site edge `217651136`) | 2,921 | 2,125 |
| Joins from Glenmore eastbound, ramp `45409574` | 480 | 378 |
| Leaves at 71 Ave SE (left) | 259 (2019) | 0 |
| BLACKF7 B | 2,503 (turning count 2019: 2,530) | 2,503 |

- The log says the counts "need about 800/h joining from Glenmore between BLACKF7 B and BLACKF6 B". Driving south, 6 B comes first. The count **falls** by 418 from 6 B to 7 B. Cars have to leave, not join.
- The plan matches 7 B and 8 B exactly, then is short everywhere upstream. It is short because too few cars join Blackfoot at 58 Ave and almost none leave it for Glenmore.
- Northbound is fine: 975, 1,309, 1,227 counted against 975, 1,273, 1,227 planned.

### 1b. The pool has the routes

Routes through each ramp, in the helper's last build:

| Ramp | All candidates | After clean-up | After thinning | Kept |
|---|---|---|---|---|
| `4814000` Blackfoot SB to Glenmore WB | 6,963 | 5,641 | **49** | 0.9% |
| `4472710` Blackfoot SB to Glenmore EB | 1,554 | 838 | 323 | 39% |
| `1570327369` Glenmore WB to Blackfoot SB | 2,724 | 1,948 | 578 | 30% |
| `45409574` Glenmore EB to Blackfoot SB | 8,083 | 4,521 | 47 | 1.0% |
| `202727237` Glenmore to Blackfoot NB | 9,057 | 4,952 | 54 | 1.1% |
| `9608497` Glenmore WB to Blackfoot NB | 3,786 | 2,532 | 440 | 17% |
| Whole pool | 95,366 | 77,885 | 25,126 | 32% |

The committed plan agrees: 44 cars/h on `4814000`.

### 1c. Why the thinning does this

- Lines 1239 to 1246: each round, a road over its capacity guess keeps `0.9 / ratio` of its routes, **multiplied onto last round's share**, for up to 16 rounds. Nothing ever gives routes back.
- routeSampler does not load a road in proportion to how many candidates cross it. It keeps picking until the counts are full, and it reuses a route as often as it likes (the plan has 3,455 cars on one route). So dropping 10% of the routes changes nothing, the road is "over" again next round, and the share compounds down until the road has almost no routes. Then its flow collapses.
- Of 3,516 roads with 20 or more candidates, **402 keep under 5%, 193 under 1%, and 82 keep none.**
- `--ramp-upper-limits` (lines 1217 to 1222) made this worse for `4814000`. Before, the ramp became a 1,400 target, which happened to be about right. Now it is thinned three more times first.
- The capacity guesses are below the counts on the same street. Fairmount Drive is capped at 600 a lane where FAIRMOUNT2 B counts 1,000 (plan 233). 58 Ave SW is capped the same way where the count is about 1,000 (58AVS2B A plan 458, 58AVS2A B plan 594). Their pieces keep 0.4% to 2.8% of their routes.
- `--expressway-caps` could not help: the caps were not what held the ramp down.

### 1d. Fix

1. **Ramp targets from the interchange count**, the way line 565 already does for `9608497`. Turn `RAMP_9608497` and lines 590 to 593 into a table, using the 2015 Glenmore & Blackfoot shares (kept for shares only, review 7) times today's approach count:

   | Ramp | Share | Of | About |
   |---|---|---|---|
   | `4814000` | north right, 19.0% | BLACKF5 B | 800 |
   | `4472710` | north left, 20.9% | BLACKF5 B | 880 |
   | `1570327369` | east left, 4.3% | GLENMORE10 B | 195 |
   | `45409574` | west right, 11.9% | Glenmore EB approach (GLENMORE8 A) | 480 to 690 |
   | `9608497` | east right, 8.5% | GLENMORE10 B | 382 (as now) |

   One check first: review 17's flow balance wanted about 1,680 on `4814000` for GLENMORE8 B, and the 2015 count gives 800. Run it at 800 and see what GLENMORE8 B does before choosing.
2. **Stop the compounding.** Line 1241 and 1245: put a floor under the share, for example `max(0.15, ...)`, and print every road under 0.3 with its count of candidates. A capacity limit should trim, not ban.
3. **No cap below the street's own count.** Lines 1228 to 1238 already lift a cap to 1.1 times the count, but only with `--counted-side-streets` and only within 300 m upstream (`counted_upstream`, line 732). Make it the default and use the whole street, both ways.
4. **Add the 71 Ave SE left** (259, 2019) as a turn target beside the Southland ones (line 599).
5. Print, after every build, each audited site whose plan is under 80% of its count, with the lowest route share on its approach. The 16 paper misses would have been on screen.

---

## 2. One build seed is not a result

- `--seed` drives the pool (lines 490 and 544), the thinning draws (line 1026) and routeSampler (line 1155) at once.
- The log has `r17e_fix42` at 45% and `r17e_fix43` at 59%, with 2,487 and 661 cars not inserted. The better one was committed.
- That is choosing on the score. The adoption rule from review 16 covers simulation seeds, not build seeds.

**Fix.** Build 5 demand seeds with one command, score each on 3 simulation seeds, and report the median build with its range. Adopt the median build's file, not the best. After finding 1's fixes, the spread should shrink; if it does not, the fit is still under-determined.

Also in routeSampler's call (lines 1150 to 1157): there is no `--optimize`. With it, routeSampler swaps routes to close under-filled counts after the random pass. Try `--optimize full` on one build and compare the paper score; it costs minutes.

---

## 3. Elbow north: artefact or real queue?

### 3a. The numbers

| Movement, 4 to 5 pm | Turning count, Sep 4 2026 | Daily-count target | `fix43` plan |
|---|---|---|---|
| Elbow SB arriving at Sifton (ELBOW3 B) | 770 | 867 | **657** |
| Sifton EB into Elbow (SIFTON1 B) | 455 | 653 | **653** |
| Sifton WB (SIFTON1 A) | 706 | 653 | 479 |
| Elbow SB south of Sifton (ELBOW4 A) | 1,117 | 1,625 scored; 1,310 fitted | 1,310 |

- The refit fits ELBOW4 A to 1,310 (the 48% split, line 577) and Sifton EB to 653. All of Sifton EB turns right, so Elbow north gets what is left: 1,310 − 653 = **657**. It is arithmetic, not a count.
- Sifton is still split 50/50. The turning count says 39% eastbound, 61% westbound.
- The plan is three OD pairs: every car from Elbow north goes to Elbow south, every car from Sifton goes to Elbow south.

### 3b. Verdict

- **On main, the backlog is a model artefact.** The entrance stop bar can pass about 2,850 cars/h (95 s green of 120, two lanes) against 867 planned. The cars wait because 86% are routed round the one-lane loop and 371/h are sent to Glenmore by way of Blackfoot (reviews 12 and 14). The refit fixes both, and that part is right.
- **The cut to 657 is not right.** It is 15% under the turning count and 24% under the daily count, and ELBOW3 B fails on paper (GEH 7.6).
- **With the real 770 to 870, expect a real short queue.** The refit's signal gives Elbow southbound 39 s of 150 s: about 936 cars/h, so 82% to 93% full. Each red stores 24 to 27 cars and the entrance stub holds about 22 (82 m, two lanes). Jaime's answer to the "does it back up from Sifton" question decides how much green it should have.

### 3c. Fix

1. Line 577: add `"SIFTON1": {"A": 0.61, "B": 0.39}`. Sifton EB becomes about 510 and Elbow north about 840.
2. Change the scored counts to match what is fitted. `count_sites.json` still has ELBOW4 A at 1,625 and B at 1,105, so A fails by construction (GEH 8.2). Use the 48/52 split there too, and log the change to the target set.
3. Re-estimate the three Elbow signals from the new plan.
4. **Lengthen the short entrance stubs** with the `AERIAL_LENGTHS` method (`build_network.py` line 337): give each map-edge entrance about 300 m of driving length. Today a queue longer than the stub is counted as "never got in" and cannot be seen. The stubs: Elbow north 81 m, Macleod north 62 m, Heritage east 4 m (326 not inserted in `fix43`), Heritage west 20 m, 58 Ave SE 26 m, ramp `1570331000` 99 m (290 not inserted). Expected: most of the refit's 661 not-inserted become visible queues, or vanish.

---

## 4. Before the refit is switched on main

| Check | Result |
|---|---|
| Routes valid on main's network, scored hour | All 30,381. No repair needed |
| Signal file on main's network | **Does not fit at 2 of 74 signals:** Elbow & Sifton (8 links in the file, 9 in the net) and Macleod & Southland (17 against 19). These are the two junctions whose lane changes were held back in `e62f1de` |
| Driver settings | Line 1291 still writes `lcAssertive="1.5"` and no `impatience`. The adopted 2.5 and 0.5 exist only in an untracked file under `runs/`. Any rebuild loses them |
| Paper score, audited 73 | **57 of 73 (78%).** The sim's 59% is the plan's ceiling less queues |
| Daily to hourly factor | Sound: 7.9% to 9.7% of the day in 4 to 5 pm by road, Macleod measured |
| Fit by departure hour, scored by passing hour | No effect: the paper score is the same 57 with travel time allowed for; the largest shift is 24 cars |
| Two-pass residuals (lines 859 to 898) | Sound: no double counting between the passes |
| `--wayout-own-edges` on main's net | Safe: it adds one way out (`480642837`, Heritage) and changes nothing else |
| Detours | 0.4% of trips over twice the straight line (was 5.2%) |
| Starts on a piece under 50 m or a link | 19%, nearly all real map-edge stubs |

**The 16 paper misses:** BLACKF5 B, FAIRMOUNT2 B, BLACKF4 B, 58AVS2B A, BLACKF6 B, 42AVS2B B, 42AVS2 A, BLACKF2A A, 58AVS2A B, SOUTHL5 B, ELBOW4 A, ELBOW3 B, SIFTON1 A, GLENMORE8 B, GLENMORE8 A, MACLEOD17 N.

**Double counting at the Glenmore east entrance.**
- The GLENMORE10 B count (4,521) is a section count between interchanges, so it includes the cars about to leave for Blackfoot. The 2015 count agrees: its east approach is left + straight + right.
- The model starts 4,521 on the mainline **after** the ramp has split off, and another 382 on the ramp `9608497`. That is 4,903, 8.5% too many.
- Fix: in `review14_targets`, take the ramp's target off the mainline entrance target (4,521 − 382 = 4,139), and score GLENMORE10 B against the same number.
- The same shape, smaller, at the east exit: ramp `9608503` joins Glenmore eastbound outside the map, so the mainline exit should be about 230 under GLENMORE10 A's 5,099.

**A second free source.** Ramp `1570331000` at the west edge starts 1,079 cars/h with no target, on 10 surviving routes. It is the pattern review 14 found at `9608497`. Give it a target or a cap from the Glenmore & Elbow counts.

**Order to switch on.**
1. Fix line 1291 so the build writes the adopted driver settings.
2. Bring the held-back lane changes and the refit in together, and estimate the timings on main's network. Do not use `timings_r17e_fix43.add.xml` on main.
3. Apply findings 1 and 3, then build 5 seeds (finding 2).

---

## 5. Collisions and signal warnings

### 5a. Collisions: one mechanism at both places

| Place | What the log shows |
|---|---|
| 39 Ave SE, edge `-254096346#4` (7.1 m) | All 8 collisions fall on the same second of the 150 s cycle. Each pair is one car along 39 Ave and one from Burnsland Road. Overlap 7.3 to 7.5 m: one car is inside the other |
| 75 Ave SW at Macleod (`cluster_13151607091_13151607092`) | 4 of 5 fall within 3 s of the side street's green starting. Each pair is one car from 75 Ave and one from the frontage road `16704511`, which join at a give-way junction **0.2 m** before the stop line |

- At 39 Ave SE the approach to the Macleod signal is five pieces: 18.9, 7.1, 6.7, 26.2 and 0.2 m, with give-way junctions between them. Two of those junctions exist only for service stubs that carry no cars.
- The queue for the red stands across the give-way junction. After 20 s, `--ignore-junction-blocker 20` (`experiment.py` line 38) tells the side-street car to ignore the standing car. When the queue moves, the two cars are in the same place.
- So the suspicion is right, and the option is doing it at a geometry fault.

**Fix, in `build_network.py`.**
1. Line 326, `AERIAL_REMOVE`: add the two service stubs `1450412543` and `1450412564` (and their reverse sides if present). netconvert then merges the short 39 Ave pieces.
2. Line 133, `FORCED_JOINS`: add `"172682787 13151607091 13151607092"`, so the frontage road enters at the signal and not 0.2 m before it.
3. Check one seed for collisions on those two lanes. Expected: 12 of 18 gone.
4. Separately, and only as a test: one seed with `--ignore-junction-blocker -1`. If stuck cars do not rise, drop the option. The network has 181 drivable pieces under 1 m, so there will be more places like these.

### 5b. Signal conflict warnings: not a fault in the run

- Both warnings name **program '0'**, the plan netconvert wrote into the network file. The run uses program `estimated` from the timings file, and SUMO raises no warning for it.
- In `estimated`, Macleod & 71 Ave has the slip on full green and the kerb-lane right on yielding green into the same lane, which is correct. Macleod & 42 Ave is also clean.
- Nothing to fix. If `rebuild.py` stops on these lines, make it ignore warnings that name program '0'.

---

## 6. BLACKF6 B, and route choice

**BLACKF6 B.** The site edge `217651136` is before the on-ramp `45409574` joins. The counts put it after:
- 71 Ave & Blackfoot (2019) has 2,711 arriving southbound, against the section's 2,921.
- Glenmore & Blackfoot (2015) has 2,522 straight on plus 154 from the loop, 2,676, before the ramp adds 480.
- Move the site to `495775864_s` (93 m, after the merge). The plan there is 2,503: GEH 8.0, down from 15.8, with no demand change. With the 71 Ave left added (finding 1), both 6 B and 7 B can pass.

**Route choice, `r17_len` seed 1.**
- 2,665 of 58,500 cars (4.6%) changed route; 217 changed more than once.
- Among 4 to 5 pm departures that changed: driven over planned length is 1.04 at the median, 1.18 at the 90th percentile, 1.65 at the 99th. 30 cars went more than 1.5 times as far and 1 km extra.
- Vehicle-km rise 0.4%. Local-street share goes from 7.3% to 7.5%.
- The one clear pattern: about 1,000 cars leave Macleod southbound above Southland for Bonaventure Drive (518), Fairmount Drive (364), 90 Ave SE (262) and Acadia Drive (178). That is the Southland queue, which the refit's turn targets remove. Recheck after the refit.
- 269 cars reroute onto Lansdowne Avenue and 220 onto Crescent Boulevard. That is the Elbow backlog; same answer.
- Nothing here needs a routing change.

---

## The five most valuable next actions

1. **Ramp targets at Glenmore & Blackfoot, a floor under the thinning, no cap under a street's count** (finding 1d). Largest gain on paper, and it should steady the build seeds.
2. **Sifton split, ELBOW4 scored count, entrance stubs to 300 m** (finding 3c).
3. **Line 1291, then the held-back lane changes and the refit together, timings estimated on main** (finding 4).
4. **Five build seeds, median adopted** (finding 2).
5. **Two network edits for the collisions; move BLACKF6 B** (findings 5a and 6).

## Not checked

- Nothing was simulated. Every "expected effect" is from the plan, the counts and the logs.
- The pool numbers are from the helper's last build, not the exact build that made `fix43`. The committed plan agrees with them where I compared (ramp `4814000`, the Blackfoot sites).
- The capacity guards file in the repo is from Dec 22 and belongs to no current demand; I did not use it.
- Whether 800 or 1,400+ is right for ramp `4814000`. The 2015 count and review 17's balance disagree.
- The other 6 collisions (Glenmore on-ramp, Southland, Elbow at 54 Ave, 58 Ave SW): one or two each, not traced.
- r19's late-merge and red-running runs were still going.
