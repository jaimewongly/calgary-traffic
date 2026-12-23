# Independent review 16 of the Macleod calibration: regressions after tonight's fixes, the pipeline from raw data to score, seed noise, privacy

Dec 23, branch `review-16`, cut from main `eddc88c`.

## What I had, and what I did

- **Read first:** the calibration log; reviews 13 and 15 in full; reviews 12 and 14 by their summaries, backlog tables and action lists; reviews 1 to 11, 5b and 5c by their headings and summary tables. Where a finding repeats one of them I say so.
- **Rebuilt in the review worktree:** `build_network.py` three times (39 s each: current code twice, and once with the pre-tonight script of `08fb308` for a before/after diff), one `duarouter --repair` (14 s), `estimate_timings.py` once (5 s; it includes its own 1-second empty load check), `build_demand.py --sites-only` twice.
- **Inputs copied from the main checkout, read-only:** `macleod.osm.xml`, `data/raw/*`. `tmc.json` came from the demand helper's worktree.
- **Runs read:** `runs/results.csv`, and `ed.xml` and `stats.xml` of `r12_base`, `r13_sbprot`, `r14_net`, `r15_net` and `r15_nolag`, seeds 1 to 3.
- **No SUMO simulation.** Python and sumolib on those files. Scripts are in the session scratchpad folder `r16`.
- **Not done:** the demand helper's items (Elbow and Sifton, Southland, the OD pool). Where I touch them it is to pass on a number.

"Plan" for a road means cars in the 4–5 pm departures whose route uses it. Simulated numbers are for 4–5 pm.

## Summary, ranked

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | The scored demand is a repair of a fit made five network builds ago. `duarouter --repair` changes 23,817 of 115,471 vehicles (20.6%). In the scored hour 3,469 of 31,838 cars (10.9%) drive a route nobody fitted to a count. The step prints none of this, because it runs with warnings off | Pipeline | Section 2 |
| 2 | One site regressed tonight and the log does not say so. MACLEOD13A N went from passing in all 3 seeds (1,511/h) to failing in all 3 (1,794/h, count 1,561). The 363 cars/h that turned left at 4 Street now turn left one signal later, at 53 Ave | Regression (demand) | Section 1c |
| 3 | GEH<5 as a percentage cannot settle a 3-point question with 3 seeds, or with 5. Seed spread grew from 0.8 to 3.4 points tonight. The rejection of the 39 Ave northbound lag rests on seed 1 alone | Scoring | Section 4 |
| 4 | A clean clone still cannot reach the score. Given three files that are not in the repo, every step reproduces byte for byte. Without them, two steps fall back silently to a different model | Pipeline | Section 3 |
| 5 | The three 42 Ave eastbound sites are not starved by Macleod. 339 of the 644 cars planned at 42AVS2B A start at the Elbow Drive north entrance, which lets in 22% of its cars. They are review 14's Lansdowne detour, so removing the detour will make these three sites fail on paper | For the helper | Section 5 |
| 6 | Every network and signal fix from tonight is in the built network and plan. None undid another. No new dead ends, no orphaned edges, no vehicle dropped | Regression check | Section 1a, 1b |
| 7 | `results.csv`, the log and the commit messages agree on every number from tonight. Three readings in the log are stronger than the runs support | Record | Section 4d |
| 8 | Privacy: the current tree is clean. Four pushed review branches and three old commits on main still carry a local user-folder path | Privacy | Section 6 |

---

## 1. Regressions

### 1a. Tonight's fixes in the built network and plan

Rebuilt from main's OSM file and speed file, the network is identical to main's below the header, and nine patch files are byte-identical. Checked with sumolib:

| Fix | Commit | In the build? |
|---|---|---|
| Plaza legs at Macleod & 39 Ave removed | `1e88a50` | Yes. `482385667`, `1450412539` and their reverses are gone. The signal has 16 links (was 38) |
| 39 Ave phases: southbound left lead, both ways, 39 Ave pair | `d0eab2d`, `9446a71` | Yes. 33 / 52 / 53 s, cycle 150, offset 0. Southbound left (link 4) is green only in the lead. Northbound left (link 12) yields in phase 2 |
| 39 Ave SE southbound at 42 Ave `rs\|l` | `1e88a50` | Yes. `254096346#11` has 2 lanes, left from lane 1 |
| 42 Ave westbound `r\|s` at 39 Ave SE | `d0eab2d` | Yes. `-198384136#2` lane 0 right, lane 1 through. The driveway connection is gone |
| Macleod & 4 Street left and U-turn deleted | `eddc88c` | Yes. `460544428` has only its three straight connections. `460544427` → `201498656` is gone |
| 71 Ave slip right turn only, its phase dropped | `eddc88c` | Yes. `235371190` connects only to `460544440` (right). The plan has two green phases, 128 s and 14 s |
| 42 Ave westbound 3 lanes at Macleod | `eddc88c` | Yes. `127619001#3` has 3 lanes: lane 0 to the slip, lane 1 to bar lanes 0 and 1, lane 2 to the left lane. The unfed left lane `198384138#0` lane 2 is now fed |
| Turn bans | `e7cc7f4`, `45400ab` | Mostly. The same 8 banned connections that review 13 listed are still in the network (section 1d) |

### 1b. Did one fix undo another?

No. Compared with the network built by the script of `08fb308` (before any of tonight's edits):

- **Edges:** 4 removed (the plaza legs), none added.
- **Connections:** 26 edge pairs removed, none added. All 26 are the plaza legs, the 4 Street pair, the three 71 Ave slip links and the 42 Ave driveway link.
- **Reachability:** the same 246 passenger edges sit outside the main connected block before and after (map-edge entrances and exits), and the same 4 interior edges have no way in or out. None of the four carries any planned car.
- **Orphans:** `460544427` is still reachable from Macleod southbound (`206148231#0`) and still leads to 4 Street and 56 Ave. The repair dropped no vehicle and moved no trip end.
- **Signal ids:** all 74 unchanged, so every `HAND_PHASES` key still resolves.
- **Plan against network:** all 74 plans have state strings of the right length, every link has a green, and no green goes to red without a yellow.
- **Offsets after the phase changes:** both waves still fit. At all 17 Macleod signals and all 7 Blackfoot signals, offset plus green start equals travel time from the first signal within 0.5 s. That includes 39 Ave (offset 0) and 71 Ave (offset 143). 11 neighbours still share the 150 s cycle.
- **Lanes with no feed or no exit:** 12 and 8, from 13 and 8. The one that went is the 42 Ave westbound left lane.

Review 13's cycle findings are unchanged: 40 plans at 150 s, 33 at 120 s, one at 122 s.

### 1c. MACLEOD13A N now fails in every seed

Site edge `464855635#1`, Macleod northbound between 4 Street and 53 Ave. Count 1,561.

| Run | Seeds, cars/h | GEH | Passes |
|---|---|---|---|
| `r13_sbprot` | 1,444 / 1,574 / 1,516 | 1.5 | 3 of 3 |
| `r15_nolag` | 1,775 / 1,832 / 1,774 | 5.2 / 6.6 / 5.2 | 0 of 3 |

- The 363 cars/h planned through the deleted left were re-routed by the repair. 140 of them now carry on through this site and turn left at the Macleod & 53 Ave signal (`464855635#1` → `4860560#8`). 79 leave Macleod at 55 Ave.
- The 53 Ave left went from 127–142 cars/h to 300–314.
- On paper the site went from 1,561 to 1,796, so the simulation is doing what the plan says.
- No new queue: the approach runs at 27–28 km/h and 8% occupancy.
- 161 of the 363 start on ramp `9608497` and most end on 6 Street SE or the avenues west of Macleod. They are the kind of trip the helper's OD pool rules remove.

The log's review 15 entry lists the northbound sites that pass and leaves this one out.

**Fix (helper):** take these trips out in the re-fit, or give routeSampler the 4 Street left as a target of 11. Check the 53 Ave northbound left against its turning count.

**Independent support for the deletion.** The OSM file has relation `6803211` on this exact turn: `no_left_turn @ (Mo-Fr 15:30-18:00)`. So the left is signed out in the PM peak. netconvert ignores conditional restrictions. The deletion is right for this model and wrong for any future morning or midday model; say so in the comment.

### 1d. Turn bans

- 169 restriction relations in the OSM file. My matcher resolved 107 of the `no_*` ones to a network junction; 35 use a via-way or lie outside the network.
- **8 banned connections are still present**, the same as review 13's table. Two carry planned cars: 99 Ave SE → Macleod (`-463423024#1` → `463423026`, 60/h) and 42 Ave EB → Macleod SB (1/h).
- 42 Ave WB → Macleod NB (`198384138#0` → `234839792#0`) is still wired from lane 0 (review 13: the aerial pass puts it back).
- No check at the end of the build compares the network with the relations. Review 13 asked for one.

### 1e. Route validity

`duarouter --repair` of the committed `variants/demand_odtp.rou.xml` onto the rebuilt network:

- 115,471 vehicles in, 115,471 out. None dropped.
- The output is identical to main's `demand.rou.xml` below the header, so main's file is current.
- 23,817 routes repaired. 1,405 warnings of "no connection found" on three pairs; those cars were routed afresh from start to end.
- Main's `demand.rou.xml` itself has no invalid route on this network.

## 2. The demand is a repair, and nobody sees how much

`variants/demand_odtp.rou.xml` was fitted on the helper's network of Dec 23, 02:19. Since then the network gained turn bans, four edge splits, slip wiring and tonight's deletions. Each rebuild is followed by a repair.

| | Vehicles | Share |
|---|---|---|
| All vehicles, 15:00–19:00 | 115,471 | |
| Route changed by the repair | 23,817 | 20.6% |
| Departing 16:00–17:00 | 31,838 | |
| – repaired | 6,436 | 20.2% |
| – only a split piece inserted (harmless) | 2,967 | |
| – **really re-routed** | **3,469** | **10.9%** |

The connections the fit used that no longer exist, by cars in the scored hour:

| Cars/h | Connection | Why it went |
|---|---|---|
| 529 | Blackfoot SB → Heritage EB (`459807806#0` → `459807808#0`) | Wiring; cars now use ramp `1339366306#0`, which review 15 found at 0.94 of capacity |
| 412 | 71 Ave slip → Macleod NB | Tonight (intended) |
| 363 | Macleod NB → 4 Street | Tonight; see 1c |
| 311 | `465134766` → `-465134763` | Turn ban. They now make a U-turn through Blackfoot & 42 Ave: 377 cars/h use the turnaround `198385060` → `453229249` |
| 254 | Elbow → Lansdowne (`-464891516#2` → `4868585#0`) | Helper's area |
| 174 | Macleod SB → Heritage WB | Now on the slip |
| 144, 137 | Macleod NB → Southland EB; Southland WB → Macleod NB | Helper's area |
| 142 | Glenmore off-ramp `458089290#0` → `314490064#0` | 390 m longer |
| 120 | 4 Street U-turn | Tonight |

- **On paper** the score moves little: 56 of 73 sites within GEH 5 with the fitted routes, 55 with the repaired ones. So the 77% ceiling still holds.
- **Turns are another matter.** Review 15's "Blackfoot NB left at 42 Ave, count 136, plan 575" and its "369 of 371 cars turn left" on `453229249` are the 311 repaired U-turners. The 529 on the Heritage ramp are repaired too. Part of what the last three reviews measured as "demand" is repair.
- **The command hides it.** The demand header shows it ran with `--no-warnings` and `--ignore-errors`. A route that cannot be repaired is dropped without a line.

**Fix.**
1. Put the step in a script. Print vehicles in and out, routes repaired, and the broken pairs with their cars per hour. Stop if any vehicle is dropped.
2. Write that table to the log with each network change.
3. Rule: when a commit deletes a connection that more than 100 planned cars/h use, the next demand is a re-fit, not a repair. Tonight that applies to the 4 Street left.
4. Add `sim/**/*.alt.xml` to `.gitignore`. The repair writes a large `demand.rou.alt.xml` next to the demand, and it shows as untracked.

## 3. From raw data to score: what is scripted

**What works.** With main's `macleod.osm.xml`, `data/raw/speeds.geojson` and the committed flows:

| Step | Result in a fresh worktree |
|---|---|
| `build_network.py` | Network identical to main's below the header |
| `duarouter --repair` (typed by hand) | `demand.rou.xml` identical to main's below the header |
| `estimate_timings.py` | Plan byte-identical to the committed one; `timings_estimated.csv` unchanged |
| Scoring inputs | All 73 site edges exist; `count_sites.json` equals `variants/count_sites_audited73.json` |

The seeds are deterministic too: `r13_base` repeated `r12_base` to the last digit.

**The chain, and what a clean clone hits.**

| # | Step | Script | Gap |
|---|---|---|---|
| 1 | City data | `fetch_data.py` | Live download, no date or hash. Not changed since review 13 |
| 2 | Turning counts | `fetch_tmc.py` | Not in the README. **If `tmc.json` is missing, `build_demand.py` says nothing and falls back to 50/50 splits:** 75 sites, 10 with a split, 50 counts different from the audited set (BLACKF5 B 2,726 against 4,225). I ran it both ways. With the file it reproduces the audited 73 exactly, plus FAIRMOUNT1 A and B, which are fitted but not scored |
| 3 | Map | `build_network.py` | Live Overpass download with no date. Main's file says `osm_base="2026-12-22T18:30:21Z"`; its SHA-256 starts `093b40e1`. Neither is recorded |
| 4 | Speed limits | `build_network.py` | No `speeds.geojson` still prints one bracketed line and builds with no City speed limits (line 851). The committed `speeds.edg.xml` is still not used as a fallback |
| 5 | Demand fit | `build_demand.py` | The flags behind `demand_odtp.rou.xml` are named in the log, but the command line is not recorded. The committed `counts.edgedata.xml` is the old 50/50 file (59 of 73 values differ from `count_sites.json`); the script rewrites it, so it only misleads a reader |
| 6 | Re-route onto the network | none | Hand step. The command exists only in the header of a gitignored file and in review 13 |
| 7 | Plan | `estimate_timings.py` | Reads the gitignored `demand.rou.xml`, so it needs step 6. It writes `timings_estimated.csv` to the same path whatever `--out` says, so making a variant plan overwrites the committed csv |
| 8 | Run and score | `experiment.py` | See below |
| – | README | | Still stops at `smoke_test.py` |

Nothing from review 13's list (one rebuild script, the speed fallback, the pinned map, hashes) has been done yet. The log lists them as to do.

**`experiment.py`, smaller items.**
- A failed seed is reported, but the exit code is still 0 and the average is still written to `results.csv`.
- `run.json` and `results.csv` hold no hash of the network, demand or plan. The `r13_base` row names `timings_estimated.add.xml`, which has been overwritten since. The `r14_net` and `r15_net` rows have an empty options column for the same reason.
- The plans of rejected variants (`r12_base`, `r13_old39`, `r15_lag`) are untracked files in the main checkout. Four committed variant plans (`timings_ctrl`, `timings_odtp`, `timings_odtp_main`, `timings_r13_sbprot`) no longer fit the network: their state strings are longer than the junctions' link lists, at 2 signals in the newest of them and more than 15 in the oldest. No earlier A/B can be re-run as it was.
- The entrance-site test reads the default network even when a variant passes `--net`.
- A site edge that is missing from the network or from `ed.xml` scores as zero cars with no warning. All 73 exist today.
- `--diag` writes no FCD, so a diag seed cannot make the drive-it page (review 15).
- **The adopted run has no diag output.** `r15_nolag` was run without `--diag`. The lane data is for `r15_net`, the rejected plan.

## 4. Seed noise and an adoption rule

### 4a. What the seeds show

| Run | Seeds, sites of 73 | Mean | SD (points) | Pass in all 3 | Flip | GEH<5 on the 3-seed mean flow | Mean GEH (SD) | Not inserted, by seed |
|---|---|---|---|---|---|---|---|---|
| `r12_base` | 34 / 35 / 34 | 47.0% | 0.8 | 33 | 2 | 33 | 9.84 (0.26) | 2,742 / 2,762 / 2,888 |
| `r13_sbprot` | 36 / 37 / 37 | 50.2% | 0.8 | 35 | 3 | 37 | 9.08 (0.16) | 2,342 / 2,262 / 2,294 |
| `r14_net` | 33 / 37 / 35 | 47.9% | 2.7 | 29 | 12 | 34 | 9.20 (0.05) | 2,282 / 2,394 / 2,172 |
| `r15_net` (lag) | 32 / 35 / 37 | 47.5% | 3.4 | 31 | 7 | 34 | 9.11 (0.20) | 2,384 / 2,333 / 2,296 |
| `r15_nolag` | 37 / 39 / 34 | 50.2% | 3.4 | 34 | 5 | 36 | 8.92 (0.19) | 2,273 / 2,297 / 2,233 |

- **The percentage is a threshold count.** 9 to 12 sites sit between GEH 4 and 6 in every run, and each flip is 1.4 points.
- **The flows themselves are steady.** Across seeds a site's flow varies by 7 cars/h at the median and 41 at the 90th percentile.
- **The noise comes from single events.** In `r15_nolag` seed 3, Macleod southbound loses 150–230 cars/h between 58 Ave and 71 Ave (MACLEOD14 S 2,187 against 2,337 and 2,313). MACLEOD15 S loses the same cars. That takes at least two sites, 2.7 points.
- **Pooled SD is about 2.5 points.** The difference between two 3-seed means then has a 95% range of about ±5.7 points. With 5 seeds it is ±3.6; with 10, ±2.4.

So no: 5 seeds are not enough to settle a ±3 point question on this measure either. The answer is a steadier measure, with more seeds only where a decision is still open.

### 4b. Tonight's decisions, read again

- **`r13_sbprot` over `r12_base` (+3.2):** sound. Every seed gains 2 or 3 sites, mean GEH falls by 0.76 (three to five SDs), and the target sites moved.
- **`r14_net` kept at −2.3:** sound as written ("neutral, kept for the photos"). Seed differences are −3, 0 and −2 sites.
- **`r15_nolag` over `r15_net` (+2.7):** not established. By seed the difference is +5, +4 and −3 sites. The log says the lag "took 18 s from SB through, and all five SB Macleod sites lost about 100/h". By seed:

  | Site | Count | Lag, seeds 1 / 2 / 3 | No lag, seeds 1 / 2 / 3 |
  |---|---|---|---|
  | MACLEOD12 S | 2,786 | 2,344 / 2,664 / 2,672 | 2,676 / 2,676 / 2,677 |
  | MACLEOD13 S | 2,546 | 2,198 / 2,423 / 2,464 | 2,461 / 2,445 / 2,440 |
  | MACLEOD13A S | 2,258 | 1,834 / 2,035 / 2,060 | 2,086 / 2,054 / 2,068 |
  | MACLEOD12 N | 1,926 | 1,853 / 1,847 / 1,860 | 1,843 / 1,847 / 1,834 |

  The loss is in seed 1 only. In seeds 2 and 3 the lag costs southbound about 10 cars/h and gains northbound about 10. Keeping the simpler plan is reasonable. "The lag costs 100/h" is not shown.
- **Review 15's three network fixes against `r13_sbprot` (50.2% → 50.2%):** the percentage hides a real gain. On the 3-seed mean Macleod southbound rose at 12 S (+67), 13 S (+106), 13A S (+135) and 14 S (+70), in every seed at the first three. Northbound rose at 12 N, 13 N and 14 N by 65 to 80 in every seed. MACLEOD13A S went from 0 of 3 to 3 of 3. Against that, MACLEOD13A N went from 3 of 3 to 0 of 3 (section 1c), and seed 3's event took two sites.
- **"2,268 not inserted (lowest yet)":** the three latest runs are 2,299, 2,283 and 2,268. Seeds within one run differ by up to 220. They are the same number.

### 4c. Recommended rule

1. **Keep 3 seeds for every A/B.** For each variant print four things: GEH<5 mean and range, sites passing in every seed, GEH<5 on the seed-mean flows, and mean GEH. Print the per-seed difference against the baseline.
2. **Adopt on the score alone** only when every seed moves the same way and the mean gain is 4 points (3 sites) or more, or sites passing in every seed rise by 3 or more. Not inserted must not rise by more than 150.
3. **Inside ±4 points, the score says "no difference".** Then decide on the sites the change was aimed at: keep it if their flow moves the predicted way in every seed by more than three times that site's seed spread, and no other site goes from 3 of 3 to 0 of 3. If neither holds, say "neutral" in the log and decide on other grounds (the photo, the simpler plan), as was done for `r14_net`.
4. **Use 5 seeds in two cases only:** the headline number that goes into the log and a commit message, and a decision where the seeds disagree in sign and the target sites do not settle it. Tonight that is the northbound lag.
5. **The adopted variant gets the `--diag` seed.** If the winner was run without it, run seed 1 again.

### 4d. Do the records agree?

Yes. Every figure from tonight in the log and in the commit subjects matches `results.csv` after rounding:

| Run | `results.csv` | Log and commit |
|---|---|---|
| `r12_base` | 47.0 (46.6–47.9), 65.3, 2,797 | 47% (47–48), 65%, 2,797 |
| `r13_sbprot` | 50.2 (49.3–50.7), 72.1, 2,299 | 50% (49–51), 72%, 2,299 |
| `r13_old39` | 36.1, 67.6, 2,423 | 36%, 68%, 2,423 |
| `r14_net` | 47.9 (45.2–50.7), 71.7, 2,283 | 48% (45–51), 72%, 2,283 |
| `r15_net` | 47.5 (43.8–50.7), 71.7, 2,338 | 47% (44–51), 72%, 2,338 |
| `r15_nolag` | 50.2 (46.6–53.4), 72.6, 2,268 | 50% (47–53), 73%, 2,268 |

My own count from the `ed.xml` files gives the same site totals for all 15 seeds.

Three readings in the log go further than the runs: the lag's cost (4b), "lowest yet" (4b), and the list of northbound sites that pass, which omits MACLEOD13A N (1c). The `diagtest` row (1 hour, scored at 15:00) should be marked or removed so it is not read as a result.

## 5. For the helper: what feeds 42 Ave eastbound

Three sites fail with a correct plan: 42AVS2B A (362 of 644), 42AVS2A A (552 of 825) and 42AVS2 A (710 of 1,078). Reviews 13 and 15 put this down to Macleod.

The plan's 644 cars at 42AVS2B A (`232815437#3`) arrive this way:

| From | Plan | Simulated |
|---|---|---|
| 42 Ave SW eastbound through (`460895709#0`) | 341 | 80–86 |
| Macleod northbound right | 248 | about 280 together |
| Macleod southbound left | 52 | |

- 339 of the 644 start at the Elbow Drive north entrance `465120934#0`, which inserted 22% of its cars in review 14's table. They are that review's detour from Elbow to Glenmore by Lansdowne, 42 Ave and Blackfoot.
- 42 Ave SW itself is free (48 km/h). The cars are missing because they never got onto the map.
- The City's count gives the Macleod southbound left 296 cars/h (review 15). The plan has 52.

**So:** when the helper removes the detour, the plan at these three sites drops by about 340 and they fail on paper. The real feed is the Macleod southbound left. Give routeSampler that turn as a target (296) in the same re-fit, and size the 42 Ave southbound lead for it.

## 6. Privacy

Values are not printed here.

**Current tree on main (`eddc88c`): clean.**
- No local absolute path in any tracked file.
- No token, key or password.
- One e-mail address, a City department address in the draft letter `plan/data-requests.md`. It is public.
- A first name appears in `plan/build-plan.md` (2), `plan/calibration-log.md` (5), `plan/data-requests.md` (1, as the letter's signature) and `scripts/jam_map.py` (1). No surname, no username.

**Still exposed.**

| Where | What |
|---|---|
| Branch `review-14`, `plan/independent-review-14.md` | One line with a local temp-folder path that includes the PC's user folder name |
| Branch `review-15`, `plan/independent-review-15.md` | The same, one line |
| Branches `review-12` and `review-13`, `sim/macleod/variants/demand_ctrl.rou.xml` and `demand_odtp.rou.xml` | The route-file headers from before the scrub (4 lines each). These branches were cut before `ddbd89b` |
| Main's history, commits `522f483`, `e58bd7f` (and `ddbd89b` as the removal) | The same headers. Already in the log as waiting on a history-rewrite decision |
| Commit metadata, all 123 commits | One personal e-mail address as author. Usual for git; GitHub's no-reply address avoids it for future commits |

- Deleting the four review branches from the remote, or pushing a one-line fix to `review-14` and `review-15`, removes the path from the branch tips. It stays in their history until those branches are deleted.
- `run.json` files hold absolute paths, but `runs/` is gitignored.
- This review names no local path.

## 7. The five most valuable next actions

These leave out the helper's work (Elbow and Sifton, Southland, the OD pool).

| # | Action | Expected effect |
|---|---|---|
| 1 | **One `scripts/rebuild.py`** running network, re-route and plan in order, with hard stops: no `speeds.geojson` (or use the committed `speeds.edg.xml`), no `tmc.json`, any "!" line, any dropped vehicle, any banned connection left in the network. Pin the map with `[date:"2026-12-22T18:30:21Z"]` and the file's SHA-256. Print the repair table of section 2. Write network, demand, plan and target hashes to `run.json` and `results.csv`. Update the README | No points. A clean clone then reaches the 50% model, and the silent 50/50 and no-speed-limit builds cannot happen. It is also the only way the helper's re-fit can be checked against the same network |
| 2 | **Scoring report and the rule of 4c in `experiment.py`:** sites passing in every seed, GEH on the seed-mean flow, mean GEH, per-seed difference from a named baseline, non-zero exit on a failed seed, FCD in `--diag`. Then one 5-seed run of lag against no lag, with `--diag` on both | No points by itself. It stops adopt and reject decisions on differences inside the noise (tonight: the shared cycles at +1 point, the lag at −2.7). It settles the northbound lag and gives the adopted model its lane data |
| 3 | **Macleod southbound between 58 Ave and 71 Ave:** left arrows from the larger of plan and count at 58 Ave and Heritage, and lead–lag at 58 Ave (review 15 item 4, not yet done) | MACLEOD14 S is 67 cars/h short of passing and MACLEOD15 S 52 short. Both pass in some seeds already. +1 to +2 sites (1.4 to 2.7 points), and it removes the seed-3 event that makes the score noisy |
| 4 | **Glenmore westbound weaves and merges** (review 11 items 7 and 8, never done): the net's weaves are 116–196 m against 153–245 m in the photo, and two merges are about half length | GLENMORE7 B (3,247 of 3,587, GEH 5.8) and GLENMORE8 B (4,517 of 5,119, GEH 8.7) have a correct plan and lose cars in the simulation. +1 site likely, +2 possible. Needs nodes moved, so it is the largest job here. I did not re-measure the weaves |
| 5 | **Lanes on 42 Ave before its demand arrives:** connect lane 1 to lane 1 through the 1 Street signal (`127619018#0` → `#3`), feed `-127619018#9` lane 1 and `232815437#1` lane 1, and delete the banned right `198384138#0` → `234839792#0` | Nothing today: 362 cars/h fit in one lane. When section 5's feed is fixed, 644 to 1,078 cars/h must pass a signal on one working lane, and three sites (4 points) depend on it |

- **Order:** 1 first, because the helper's re-fit will land on top of it. 2 is an afternoon's edit and one run. 3 and 5 are one build and one 3-seed run together.
- **Together:** +2 to +4 sites now (about 53–55%), before the helper's work. The gate does not move: not inserted is the Elbow and Southland work.
- **Still open from earlier reviews and not ranked here:** the tripinfo readers for the two visuals (review 15), all-red times (review 13), the mixed-cycle pairs and the 122 s plan (review 13), the 39 Ave SE level crossing (review 14), the dead phases at Macleod & 61 Ave and Blackfoot & 58 Ave (review 15).

## Not checked

- Anything that needs a run. Every expected effect is an estimate.
- The turning count for the Macleod & 53 Ave northbound left.
- The 35 restriction relations my matcher could not place.
- Lane-level behaviour of the adopted plan: `r15_nolag` has no lane, trip or route output.
- Whether a live Overpass or City download today differs from main's files. I used main's copies.
- Reviews 1 to 11 beyond their summaries.
