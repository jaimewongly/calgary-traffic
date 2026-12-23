# Independent review 4 of the Macleod calibration: demand

Reviewer: a fresh session on the PC, Dec 22–23. Read-only audit of how the trips are made.

## What I had, and what I did

- **Read:** reviews 1, 2, 2b, 3 and the network review; `plan/calibration-log.md` up to `9bf0932`; main's scripts at `82dce05`; the demand helper's branch `demand-uncounted` at `877da16` (`fetch_tmc.py`, `tmc_turns.py`, its `build_demand.py`).
- **Data:** the rebuilt network in the main checkout (`sim/macleod/macleod.net.xml`, written 23:19, after `82dce05`), `count_sites.json`, and the helper's `data/raw/tmc.json` (the CalTRACS turning counts: 190 locations with a weekday 4–5 pm count).
- **No SUMO run and no routeSampler run.** Everything is Python over those files. The scripts are in my scratchpad, not the repo.
- **Not checked:** the helper's newest demand. Its worktree was in the middle of a rebuild on the new network while I read, so I reviewed its method and its last finished output (23:16, old network), not a final result.

I do not repeat the earlier findings (local hops, independent origins and destinations, one route per pair, thinning collapse, feedback loops). Review 1's finding 4 said the 50/50 targets were a risk; finding 1 below measures it and gives the fix.

## Summary

The turning counts are the best data the project has, and so far they are used for one thing only: turn targets in the sampler. They can settle three questions that the earlier reviews left open.

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | 25 of the 52 assumed 50/50 targets are wrong by more than GEH 5; Blackfoot is 25/75 to 33/67, not 50/50. The turning counts give the real split | Targets | Measured, turning counts vs `count_sites.json` |
| 2 | The real turning volumes fit the new network's signals with room to spare, so the 0.6–0.7 jam point is the demand's turning pattern, not capacity | Feasibility | Measured, 30 signals |
| 3 | The turn targets and the link targets contradict each other (different years, single days, 50/50), and the sampler is given both as absolute numbers | Demand method | Measured |
| 4 | The turn matcher mislabels 47 movements (4,755 cars/h) and misses 39% of the counted volume; the 3–4 pm hour has 117 turn targets against 643 | Turn counts | Measured on the new network |
| 5 | The "through share over 40%" gate has no data behind it; the turning counts give a floor of 10–16% end to end and a per-junction test that is better | Gates | Measured |
| 6 | Smaller items | Various | — |
| 7 | Checked and found fine | — | — |

## 1. Half of the 50/50 targets point the wrong way, and the turning counts show the real split

**Where:** `build_demand.py` line 98 (`"assumed 50/50, average shape"`), used for 59 of 73 targets.

**What I did.** For each count site I walked along the road from its edge to the nearest counted junction upstream and downstream (within 900 m), and read the 4–5 pm flow on that leg from the turning count: the approach total downstream, the departing total upstream. 70 of 73 sites have at least one such neighbour.

**The two-way totals agree.** Target (both directions) divided by turning count (both directions): median 1.00 over 33 sections, most between 0.86 and 1.21. So the daily count times the hourly share is a sound two-way number. That part of the method is right.

**The split is not 50/50.** B is southbound on Blackfoot and Fairmount.

| Section | Target each way | Turning counts A / B | Real split |
|---|---|---|---|
| BLACKF5 | 2,367 | 1,148 / 3,952 | 23 / 77 |
| BLACKF7 | 1,510 | 916 / 2,351 | 28 / 72 |
| BLACKF6 | 1,836 | 1,314 / 2,934 | 31 / 69 |
| BLACKF8 | 979 | 768 / 1,614 | 32 / 68 |
| BLACKF4 | 1,836 | 1,398 / 2,795 | 33 / 67 |
| BLACKF3 | 1,428 | 1,175 / 1,757 | 40 / 60 |
| FAIRMOUNT2 | 694 | 352 / 1,024 | 26 / 74 |
| SOUTHL8 | 1,265 | 822 / 1,712 | 32 / 68 |
| HERITAGE4 | 898 | 742 / 1,301 | 36 / 64 |
| 58AVS2A | 775 | 512 / 830 | 38 / 62 |

The City's permanent stations agree where they exist: Fairmount 353 / 715, Blackfoot north of 42 Ave 1,399 / 1,659 (`plan/validation.md`).

**What it costs.**
- Keep each section's two-way target and apply the measured split: **25 of 52 targets move by more than GEH 5** (BLACKF5 by GEH 31 and 24). A perfect model would fail those 25, so the score cannot pass about 66% as the targets stand. Review 1 said this could happen; this is the count.
- It is not only a scoring problem. The sampler is told to put 2,367 cars/h northbound on Blackfoot where about 1,100 drive, and 2,367 southbound where about 3,700 to 4,000 drive. The extra northbound cars have to turn on and off somewhere, and the missing southbound ones are 1,300 to 1,600 through cars that the model never asks for. The hold-out check already shows the symptom ("Blackfoot north of 42 Ave carries a third to a half of the measured flow").

**Fix.**
1. In `hourly_shares()`, for every non-Macleod site with a turning count on each side, keep the two-way hourly total and split it by the turning counts' approach and departing flows (the mean of the two neighbours). Record the source per site, as now.
2. Use the turning counts for the **split only**, not the level. They are single days from 2015 to 2026 and some are poor days (see finding 3).
3. Where a permanent station sits on the section (BLACKF2A, Fairmount), use the station.
4. Sites with no neighbour (the three Glenmore eastbound sites) stay 50/50. The 2015 interchange count at Glenmore and Blackfoot gives 4,023 eastbound against 3,549 westbound (53 / 47), so 50/50 is roughly right there.
5. Then re-read review 1's "report the two-way sum" idea: it becomes a cross-check and no longer the main score.

## 2. The real turning volumes fit the new network; the jam is the demand's turning pattern

The open question after the scale ladder (jams between 0.6 and 0.7) is whether the network can carry the counts at all. The turning counts answer it without a simulation.

**What I did.** For each signal within 60 m of a counted junction, I put the City's 4–5 pm turning counts on the signal's links (following the path through joined junctions) and solved for the green split that gives the best worst-movement ratio of capacity to demand, on a 150 s cycle. Rules as in `estimate_timings.py`: 1,800 cars per hour of green per lane, yielding lefts by the gap formula, 7 s minimum green, netconvert's yellows, and the hand phases at Glenmore and Macleod. 30 signals had 60% or more of their counted volume mapped.

**Result: 26 of 30 can serve the counted flows**, most with 40% or more to spare.

| Junction | Count year | Best capacity ÷ demand | Tightest movement |
|---|---|---|---|
| Macleod & 42 Ave | 2022 | 1.06 | Macleod southbound through, 2,206 on 3 lanes |
| Glenmore & Macleod | 2026 | 1.11 | Eastbound ramp left, 523 |
| Macleod & Heritage | 2022 | 1.14 | Southbound left, 357 on 1 lane |
| Macleod & 50 Ave, Southland, 58 Ave, 61 Ave | 2019–24 | 1.43–1.51 | — |
| Macleod & 99, 90, 45, 46, 39 Ave | 2018–24 | 1.6–1.96 | — |

The four that cannot:

| Junction | Ratio | Why |
|---|---|---|
| Blackfoot & 71 Ave | 0.27 | Two phases only. The Blackfoot left onto 71 Ave (259/h) has no arrow and yields to about 2,500/h |
| Blackfoot & 58 Ave | 0.64 | The new force-joined signal has six green phases; Blackfoot southbound through (2,205 on 3 lanes) is green in too few of them |
| Blackfoot & Manhattan Rd / 46 Ave | 0.94 | 46 Ave onto Blackfoot, 316/h |
| Centre St & 61 Ave | 0.99 | A left of 334/h |

**What this means.**
- At these 26 signals, including every Macleod signal I could map, the modelled lanes and phases can carry what the City counted. A demand that jams them at 60–70% is asking for turns that do not exist. For example, the old plan had 1,702/h on the westbound ramp left at Glenmore and Macleod; the City counted 541.
- Macleod & 42 Ave is the one tight Macleod signal (6% spare before start-up loss), which matches reviews 2 and 2b. 42 Ave's lanes still need the aerial check.
- The Blackfoot signals at 58 and 71 Ave need phase work whatever the demand does. This is new: the planned-flow tables never showed it, because the planned Blackfoot flows are far too low (finding 1).
- Limits: this covers signals only (not the Glenmore weave or ramp merges), assumes no spillback between signals, and uses single-day counts.

**Fix.**
1. Keep this as a standing test: `estimate_timings.py --flows tmc`, printing the ratio per signal. It checks the network against data, independent of any demand.
2. Fix the phase layout at Blackfoot & 58 Ave and add a Blackfoot left arrow at 71 Ave (`HAND_PHASES`).
3. Design the signal plans from the turning counts where they exist, not from the sampled demand. That breaks the loop in which the plan is tuned to whatever turns the sampler invented (review 2, finding 3).

## 3. The turn targets and the link targets contradict each other

**Where:** helper `build_demand.py` line 727 (`--turn-files` with absolute counts) alongside `counts.edgedata.xml`.

The sampler gets both sets as numbers to hit. They disagree, so it cannot hit both, and which one loses is decided by the order it picks routes in.

- **Direction.** Finding 1: at BLACKF5 the link target is 2,367 each way, and the turn targets at the junctions on either side add up to about 1,150 and 3,950.
- **Year and day.** The link targets are 2019 (Glenmore 2024). The turning counts span 2015 to 2026:

| Site | Link target | Turning counts beside it |
|---|---|---|
| MACLEOD12 S | 2,789 | 2,547 at 42 Ave (2022); 1,806 at 39 Ave (Fri Aug 2, 2024, before a long weekend) |
| MACLEOD16 S | 2,780 | 1,964–2,019 (2024) |
| MACLEOD17 S | 2,832 | 2,365–2,371 (2018, 2024) |
| MACLEOD14 N | 1,808 | 1,249–1,588 |

  Macleod southbound south of Glenmore is 10–30% lower in the recent turning counts than in the 2019-based targets.
- 45 of the 190 counts were taken in June, 27 in July and 43 in August. Summer weekday volumes run below the annual average weekday that the link targets describe.
- The 2015 Glenmore and Blackfoot count notes construction with 50 km/h limits.

**Fix.** Give the sampler turn **ratios**, not turn counts: `routeSampler.py --turn-ratio-files` (in the installed 1.29, with `--turn-ratio-tolerance`). A ratio survives a change of year or a quiet day; an absolute count does not. The level then comes from one consistent source: the link targets after finding 1. If absolute turn counts are kept anywhere, scale each junction's count so its legs match the link targets beside it.

## 4. The turn matcher: wrong labels, missing volume, and an empty warm-up hour

**Where:** helper `scripts/tmc_turns.py`.

- **47 of 1,018 matched movements are mislabelled, carrying 4,755 cars/h.** `leg_of()` (line 37) names a leg by compass sector around the junction centre, and the movement's exit leg by a fixed table. Where a junction is skewed or split, the pair it picks does not make the turn the count describes. I compared each matched pair's change of heading with the movement's name:

| Junction | Count says | Matched pair actually | Cars/h |
|---|---|---|---|
| Glenmore & 5 St (south) | west, straight | a left turn (−104°) | 1,482 |
| Southland & Southport | north, right / north, left | straight / U-turn | 330 / 258 |
| 6 St & Acadia Dr | north, straight | a left (−73°) | 316 |
| Glenmore & Macleod | east, right | straight (24°) | 266 |
| Macleod & 75 Ave | west, right / south, left | straight / straight | 159 / 127 |

  A wrong label does double harm: it forces cars onto a turn nobody makes and uses up the count for the turn they do make.
  **Fix:** after matching, drop any pair whose heading change disagrees with the movement name (straight under 45°, left or right 45–150° on the correct side), and print what was dropped.
- **39% of the counted volume is unmatched** on the new network (61% matched, the same as before the rebuild). 56 locations match nothing, among them all of Elbow Drive's (58, 61, 68–70, 75, 94 Ave, Heritage). Some are outside the box. For the rest the 45 m radius or the "two equal pairs" rule (line 93) is the cause. Elbow is where the helper's own gate shows the worst entrance (7 planned against 653). **Fix:** print the unmatched list by volume and work down it; widen `MATCH_M` for junctions on divided roads.
- **The 3–4 pm hour has 117 turn targets; 4–5 pm has 643** (`turns.xml`). Most counts are six-hour studies that start at 4 pm, so `h15` is empty for 157 of the 190 locations. The warm-up hour is therefore built almost without turn constraints and loads the network with the old turning pattern just before the scored hour. **Fix:** where 3–4 pm is missing, use the 4–5 pm movement scaled by 0.92 (the median 3–4 to 4–5 ratio at the 19 junctions that have both; the link targets use 0.90–0.91).
- **48 targets are zero.** A zero target bans every route through that movement. That is right for a banned turn and wrong when the pair is mislabelled. Check the zeros against the first bullet's list before trusting them.

## 5. The through-share gate needs a number from data

**Where:** helper `build_demand.py` line 509 (`thru / tot > 0.4`), from review 3's "a first guess: over 40%".

The turning counts give the share of each approach that goes straight on. Multiplying them along a road gives the end-to-end through share if every junction were independent. It is a floor, since real through drivers are more likely to keep going straight:

| Road, direction | Junctions | Straight share at each | Product |
|---|---|---|---|
| Macleod southbound, 36 Ave to 99 Ave | 18 | 80–100%, but 62% at Glenmore | 15% |
| Macleod northbound | 18 | 73–99%, 63% at Glenmore | 10% |
| Blackfoot southbound, 42 Ave to 85 Ave | 8 | 54–98% | 16% |
| Blackfoot northbound | 7 | 46–95% | 8% |

- So on Macleod southbound at least about 300 of the 2,000 to 2,500 cars at the north end are still on it past 99 Ave. The old demand had 43. The 40% guess may be too high for the full length: with a real 38% turning off at Glenmore alone, an honest demand can fail it.
- The helper's last output had 15% and 20% on Macleod by its own definition (entrance to any exit) and marked both LOW. That definition is not the same thing as end to end on one road, and neither has a measured reference.

**Fix.** Replace the gate with two tests that have data behind them:
1. At every counted junction on Macleod, Blackfoot, Heritage and Southland, the planned straight share within 5 points of the counted one.
2. The end-to-end share on each road at or above the product in the table.

Calgary's regional travel model would give real origin–destination shares; it is worth one line in the data request.

**A better candidate pool follows from the same numbers.** Draw each candidate as a walk through the network that turns at each counted junction with the counted probability (SUMO's `jtrrouter` does this from entrance flows and turn ratios). The pool then has the right turning mix and trip lengths before the sampler touches it, and the fixed 45 / 25 / 18 / 12 shares in `OD_SHARE` (line 386, stated in the code as assumptions) are no longer needed.

## 6. Smaller items

- **Stale demand can run silently.** `experiment.py` line 37 and `calibrate.py` line 45 pass `--ignore-route-errors`. Against the 23:19 network, 1,268 of the 18,120 flows in the main checkout's `demand.rou.xml` name edges that no longer exist. SUMO would drop them without stopping. Remove the flag, or count the dropped routes and refuse to score.
- **Rerouting is still on by default** (`experiment.py` line 38, probability 0.5). Once turn ratios shape the routes, rerouting undoes exactly that. Make off the default and treat on as the variant (review 1, finding 7, still open in the code).
- **Signals are designed for 5–6 pm and scored at 4–5 pm.** `estimate_timings.py` line 192 defaults to `--hour 17`. The turning counts put 5–6 pm at 0.89 of 4–5 pm (91 junctions). Round 4 tested "each movement's busiest hour" and reverted; plain `--hour 16` was not tested. With finding 2's fix this goes away.
- **Random routing factor of 2** (helper line 447) lets a candidate's edge costs double at random. That is wide enough to send through traffic along residential streets. Check the share of candidate distance on residential streets against the old pool; 1.3 to 1.5 is the usual range.
- **Entrance targets copy the first count downstream** (helper `entrance_sites()`, line 451, up to 3 km in). Any junction in between makes the copy wrong. Where a turning count sits at the first junction, use its approach flow scaled to the link target.
- **One car type.** The counts include trucks and buses, and Glenmore and Blackfoot are goods routes. All are modelled as 5 m cars (`build_demand.py` line 461). This flatters capacity by a few percent; it is not a cause of the jams. Add a truck type with the City's classification share when the model is otherwise clean.
- **Glenmore at 5,958/h on three lanes** (GLENMORE8, both ways) is 1,986 per lane, the top of what SUMO's freeway lanes pass. Any merge friction puts it over. The 2015 interchange count has 3,549 and 4,023 entering at Blackfoot against a target of 4,938 one section east. Check GLENMORE8's lane count against an aerial photo, and its target against the City's newest count there.

## 7. Checked and found fine

- **The hourly share.** Two-way targets match the turning counts' two-way totals (median ratio 1.00). The daily-count-times-share method is sound for totals; only the split is wrong (finding 1).
- **The leg convention.** In the turning counts "north" means arriving from the north. Macleod's north approach is the larger one at every junction, as the stations say southbound is.
- **The hour-to-hour shape.** 3–4 pm is 0.92 of 4–5 pm in the turning counts and 0.90–0.91 in the targets. 5–6 pm is 0.89 against 0.93–0.94: slightly high in the targets, outside the scored hour.
- **Departures within the hour** are spread evenly, which is right for a real hour with a peak-hour factor of 0.95 or more. The pulsing seen in the hold-out check comes from the simulation, not the demand.
- **All 73 count edges exist** in the rebuilt network.

## Suggested order

1. **Fix the targets** (finding 1): split by the turning counts. Minutes of work, no simulation, and it changes what "matching" means for 25 sites.
2. **Fix the matcher** (finding 4): heading check, unmatched list, the 3–4 pm hour.
3. **Switch the sampler to turn ratios** (finding 3) and replace the 40% gate (finding 5).
4. **Signal plans from the turning counts**, with the Blackfoot 58 and 71 Ave phases fixed (finding 2).
5. Then the first run on the new network, with rerouting off and without `--ignore-route-errors`.
