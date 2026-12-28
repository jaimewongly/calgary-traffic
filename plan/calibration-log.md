# Calibration log

One fix at a time, in order of how many cars each trouble spot loses. After each fix:
- rebuild what it touches;
- run a quick score: 1 seed, 3–5 pm, GEH at 4–5 pm;
- run the health check.

GEH < 5 is the share of the 70 counted road-directions within GEH 5. The target is 85%.

| # | Fix | Trouble spot | GEH < 5 (4–5 pm) | GEH < 10 | Stuck & removed | Notes |
|---|-----|--------------|------------------|----------|-----------------|-------|
| 0 | First demand + Webster timings | everywhere | 1% | 4% | 25.6% of trips | Gridlock |
| 1 | Realistic capacities, real entrances, route thinning, 120 s cycles, calmer drivers, rerouting | everywhere | 29% | 47% | 4.7% | Full 3–7 pm run |
| 2 | No U-turns at signals (258 removed); pass-2 build kept U-turns across divided-road medians | Blackfoot S of Glenmore: a U-turner waiting inside the junction cost lane 2 about half its green | 21% | 33% | 4.7% | The spot itself improved (BLACKF6 B 315 → 812, count 1,836), but the demand had to be re-sampled for the new network and that moved jams elsewhere (Glenmore WB 5,582 → 3,005). Lesson: re-sampling adds noise, so the next step feeds measured travel times back into routing. |
| 3 | Lanes carried to the stop line at 7 short stubs (OSM dropped turn lanes in the last 0–20 m) + candidates routed on travel times measured in run 2 (feedback) | Macleod SB at Southland (5 lanes → 3 in a 0 m piece) and 6 others | **39%** | **64%** | 345 per 2 h (~0.5%) | Big jump. Glenmore WB 3,005 → 6,178 (count 5,958); 42 Ave, Sifton, Macleod NB and Blackfoot all recovered. Still short: Macleod SB at MACLEOD15 (422 vs 3,042), MACLEOD14 S, Blackfoot NB (BLACKF4 B). |
| 4 | *(reverted)* Signal plans designed for each movement's own busiest hour instead of 5–6 pm | Macleod & 50 Ave | 36% | 54% | 349 | Clean A/B (same demand): **worse** than fix 3 (39% / 64%). Every phase gets longer at once, so cycles hit the 150 s cap. Back to 5–6 pm design. Also found: my bottleneck ranker counted trips that *end* on a road as "lost"; fixed. |
| 5 | *(superseded)* No trips starting or ending mid-block on arterials (about 15% did) | Trips "vanishing" just before busy stretches | 27% | 47% | 107 | Worse. It exposed two thinning flaws: arterial lane capacity (1,000/h) was below what Macleod's counts show it carries, and route survival was a product over every thinned road, which wiped out long Macleod trips (MACLEOD16 S planned 0 vs count 2,780). |
| 6 | Arterial lane capacity 1,300/h (secondary 1,000); a route survives thinning with the chance of its tightest road, not the product | Demand side | 16% | 30% | 2,874 | The **planned demand now matches 84% of counts on paper** (was 69%), so the demand is finally honest. But the simulated network can't carry it and gridlocks: about 10,000 cars never got in. Earlier, better scores partly came from demand that went easy on the busy roads. From here the problem is **network capacity**: a chain of southbound Macleod signals passes only 930–1,590 of 2,500–2,800 cars/h. |
| 7 | *(reverted)* Signal plans designed for 4–5 pm (southbound Macleod's peak) | Southbound Macleod signals | 14% | — | 2,585 | Clean A/B on round 6 demand: no better (16% → 14%). Timing splits aren't the lever. |

**Where this stands (Dec 22):**
- **Best simulated result so far is round 3:** 39% within GEH 5, 64% within GEH 10, about 0.5% of cars stuck.
- **Demand:** since round 6 it matches 84% of counts on paper.
- **The gap is network capacity.** The simulated roads carry less than the real ones on southbound Macleod and Glenmore westbound.
- **Next:**
  - Measure saturation flow at a Macleod signal in SUMO against the 1,800 cars/h/lane textbook value (the "known-answer" test).
  - Check lane counts against reality (aerial imagery or City data).
  - Look at the Glenmore ↔ Blackfoot merges.
| — | **Known-answer test** (`tests/saturation/run_test.py`): one isolated signal, endless queue | — | — | — | — | A SUMO lane discharges about **2,140 cars per hour of green** (textbook 1,800–1,900). So lanes aren't too weak in general; Macleod's losses come from specific junctions. Watching Macleod & 71 Ave: moving lanes discharge about 2,100/h, but a shared through/left lane loses 123 of 192 green seconds behind left-turners, and Macleod gets only 32% of the cycle. |
| 8 | Movement ceilings by priority: side street into a bigger road 350/lane, main-road lefts 450, rights 600 (was a flat 550) | Macleod & 71 Ave, side streets | 17% | 30% | 3,185 | No real change vs round 6 (16% / 30%). Side-street turns weren't the main limit. |
| 9 | **Right turn on red** at all 74 signals (Alberta rule; SUMO's default doesn't allow it) | All signals | 17% | — | 2,680 | Clean A/B on round 8 demand: GEH unchanged, slightly fewer stuck cars (3,185 → 2,680) and cars not getting in (8,717 → 8,105). Realistic, so it stays. |

**Next suspect:** junction blocking. At the Glenmore → Centre St ramp signal, left-turners with a protected green lose most of it waiting for cross-street cars stuck *inside* the junction. The same pattern showed up at Blackfoot and Macleod, so it's worth testing network-wide (e.g. faster junction-blocker relief, keep-clear markings).

### Rounds 10–13 (Dec 22, evening): faster A/B testing

New tool, `scripts/experiment.py`: runs variants side by side on the *same* demand (3–4 pm), now with `--seeds N`. Lesson from the first multi-seed test: **one seed wanders about ±3 points of GEH<5**, so any change smaller than that needs 3+ seeds before it counts.

| Round | Change | GEH<5 | GEH<10 | Stuck | Not in | Verdict |
|---|---|---|---|---|---|---|
| 10a | Junction-blocker relief 20 s → 5 s / 2 s, impatience | 30–31% | 51–54% | — | — | Within noise. Not the main limit. |
| 10b | Insert cars on any free lane / random lane | 26–27% | 50–53% | worse | — | Worse. Kept `best`. |
| 10c | Rerouting share 0 / 10 / 25 / 50 / 75 / 100% | 16 / 21 / 19 / **29** / 27 / 21% | | 932 → 127 | | 50% stays: fewer reroute and jams lock up, more and everyone piles onto the same detour. |
| 10d | One more travel-time feedback pass in demand (tt from round 9) | 29 → 30% | 51 → 56% | | | Kept. |
| 11 | **Lane pinches**: short stretches narrower than the road on both sides (e.g. 42 Ave SE goes 2 → 1 → 2 lanes for 27 m at a signal; first jam of the afternoon formed there at 3:04 pm). 61 stubs and pinches widened. | 28% (3-seed) | 55% | | | Kept (1-seed read 33%; 3-seed baseline for the next test). |
| 12 | **Left-turn bays** OSM leaves out: on main-road approaches to signals where the leftmost lane is shared through/left, add a left-only lane with ~60 m storage. 53 pieces. Watching Macleod SB at 50.9724 showed the left lane losing 246 of 420 green s behind one car waiting to turn left. | **34%** (3-seed, 30–36) | **60%** | | | Kept. |
| 13 | **Green splits by linear program** instead of Webster's ratio share. Webster charged a left turn with both an arrow and a permissive green to *both* phases, starving Macleod's through phase (71 Ave: Macleod SB through got 32% of the cycle). The LP picks greens that maximise the worst movement's capacity/demand margin (lexicographic max-min, "water-filling"), counting each movement once. | **38%** (3-seed, 37–39) | **62%** | 333 | 1,812 | Kept as default (`--split lp`). Delivered/count 0.73 → 0.78. |
| 14a | Cycle range 90–120 / 100–130 / 150–180 s (vs 120–150) | 37 / 35 / 38% | 61 / 61 / 58% | | | No better; 120–150 kept (delivers the most cars). |
| 14b | Gap-acceptance rate for permissive lefts in the LP (q e^(−q·4.5) / (1 − e^(−q·2.5))) | 27% | 58% | | | Worse: moves green from Macleod through traffic to left arrows. Opt-in only (`--gap`). Left-turn demand is uncounted, so may be too high. |

**Scoring change: from here on the score is 4–5 pm after a 3–5 pm run.** Queues build all afternoon, so the 3–4 pm hour flatters every variant. The full run for round 12 (Webster timing) scored 16% at 4–5 pm against 34% at 3–4 pm.

| Round | Change (2 h, 3 seeds, scored 4–5 pm) | GEH<5 | GEH<10 | Stuck | Not in | Verdict |
|---|---|---|---|---|---|---|
| 15 | Baseline: Webster timing / LP timing | 16% / **20%** | 34% / **43%** | 2,906 / 2,609 | 9,397 / 8,234 | LP holds up over 2 h. |
| 16 | **Green wave on Macleod southbound**: 17 signals on one 150 s cycle, offsets so each southbound through green starts when the platoon from upstream arrives (checked in SUMO: offsets line up to the second). 50 / 40 km/h platoon. | 20 / **22%** | 45 / 45% | 2,644 / 2,545 | 8,130 / 8,157 | 40 km/h kept. |
| 17 | **Keep-clear off** at 818 unsignalised main-road junctions. Macleod SB north of 42 Ave: the queue stopped short of each of ~10 driveways in 150 m, so when 42 Ave went green the front car often wasn't at the line (lane 0: 14 s of green with a car at the line in 10 min). Real queues do block driveways. | **23%** (20–26) | **49%** | 2,419 | 8,266 | Kept. |

**Parallel helpers started (Dec 22, ~9 pm)**, each on its own branch (briefs in the hub notes folder, `traffic-sim-side-briefs.md`): `interchange-geometry` (Glenmore/Blackfoot), `demand-uncounted` (uncounted turns and ramps, City turning counts), `holdout-validation` (travel-time checks we don't fit to). Their winners get merged here.

### Count-site audit (branch `count-audit`, Dec 22)

Checked all 70 count directions against the network and the kc_s1 run (`runs/exp/kc_s1/ed.xml`, 4–5 pm).

- **Direction, units, hour: no errors.** Every edge's heading matches its `dir` (Macleod N/S by heading; A/B pairs are opposite carriageways, on the right-hand side of divided roads). City ADWT is two-way on one centreline, so halving (or the measured Macleod N/S split) is right. The 15-minute station data is labelled by interval start (00:00–23:45, 96 a day, 365 days), so `hourly["16"]` = 16:00–17:00 and the scorer reads the 57600–61200 interval. Counts are average-weekday (ADWT; profile uses weekdays only). Years: Glenmore 2024, all else 2019, profile shape 2019.
- **The big misses are not mapping errors.** Glenmore WB (GLENMORE7/8/10 B), Blackfoot SB (BLACKF3/4/5/6 B), 58 Av, 42 Av and Macleod SB are low *along the whole section* and upstream; the chosen edge sits in the same flow. That is under-delivery (jams upstream / demand), not a misplaced counter.
- **Real mapping defects (fixed by rule in `count_sites`):**
  1. Count point was the middle *vertex*, not the middle by length. City polylines bunch vertices on curves and interchange loops, so the point slid to one end (58AVS2B sat on the Blackfoot ramps; GLENMORE10 188 m off; HERITAGE5 132 m). Now: midpoint by length; if no match there (junction, or OSM and City geometry part), step outwards up to 20–80% of the section.
  2. Missing directions: GLENMORE10 EB (carriageway 81 m from the old point), 42AVS2A EB, SOUTHL8 WB now matched.
  3. Edge choice: prefer a piece that runs past the point, and among pieces about as close as the nearest, the longest (a short piece beside a split carries part of the flow, e.g. Southland WB after the ramp split).
  4. BLACKF2 dropped: only 66 m of it lies inside the network (sink edge; BLACKF2A covers the same road). Sections need ≥150 m inside.
  5. One edge, one count: Glenmore EB 200363292 runs 766 m across the GLENMORE6/7 boundary; GLENMORE6 would have claimed it with a different target. The section whose point lies on the edge keeps it.
- Result: 73 directions (was 70). Regenerate with `build_demand.py --sites-only`.

| Scoring kc_s1/ed.xml (1 seed, 4–5 pm) | GEH<5 | GEH<10 |
|---|---|---|
| Old mapping (70) | 20.0% | 50.0% |
| New mapping (73) | 19.2% | 45.2% |
| Same 69 sites, new edges | 20.3% | 46.4% |

Not a fair A/B yet: kc_s1's demand was fitted by routeSampler to the *old* edges, so moving a target to another piece of the same section loses that fit (e.g. GLENMORE8 EB 198245754 5,764 → 45409785 4,943, the piece before the on-ramp merge). Needs `build_demand.py` rerun on the new targets and a 3-seed experiment before merging.

**Merged (Dec 23, early): count-site audit** (helper branch `count-audit`). Mapping is mostly right: directions, units, hours and years all check out. The big misses are real congestion/demand, not wrong targets. Fixed by rule: count point at the section midpoint *by length* (it had been the middle vertex, which slid onto ramps and junctions: 58AVS2B, GLENMORE10, HERITAGE5), three directions with no edge now matched, pieces that run past the point preferred over short pieces at splits, BLACKF2 dropped (only 66 m inside), one target per edge. 70 → 73 sites. **Scores from here on use the new targets**, so the demand must be rebuilt on them before comparing with earlier rows.

### Hold-out validation (Dec 22, branch `holdout-validation`)

`scripts/validate.py` checks runs against data calibration doesn't use: City permanent stations (Fairmount, Blackfoot, two on Macleod), the 15-minute shape, Macleod corridor travel time, and seed stability. See `plan/validation.md`.

wave40 (3 seeds, 23% / 49%) scores **18 pass, 46 fail**:
- Blackfoot N of 42 Av carries a third to a half of the measured flow.
- Macleod SB runs about 800/h short at Heritage.
- Fairmount is really 2:1 southbound, where calibration assumes 50/50.
- The real hour is flat (PHF 0.95+); the sim's pulses.
- The Macleod corridor runs at 12–14 km/h (LOS F).
- Seed stability passes.

### Acting on the independent review (Dec 23, branch `review`, `plan/independent-review.md`)

- **Finding 1, a real bug (round 8):** ramps ranked as freeways, so at every Glenmore ramp signal Macleod and Blackfoot were the "side street" and their through traffic was capped at 350/lane. Secondary arterials crossing Macleod were capped the same way. Fixed (3289b3d): the main road is the biggest non-ramp road, and only tertiary and smaller roads get the side-street cap. Demand rebuilt with free-flow routing (no `--tt-from`, per finding 7). **On paper, planned flows now match 78% of targets within GEH 5 (was 64%)**; Macleod SB is planned exactly at its counts.
- **Finding 5, target feasibility:** new `scripts/feasibility.py`. 12 of 73 targets couldn't fit the modelled road or the next signal's green. One was a 68 m OSM pinch on Blackfoot NB at 46 Ave (3 → 2 → 3 lanes, one through lane). The pinch rule now reaches 100 m, and the rightmost lane on a widened piece is shared right/through. 81 pinches widened; 11 targets still can't fit.
- **Finding 3, scoring in gridlock:** stopped the overnight sweep, since it was measuring noise in gridlock with buggy demand. Running the demand-scale ladder (0.6–1.0, rerouting off) to separate wrong routes from missing capacity.
- **Findings 2, 6, 7** (thinning collapse, arbitrary left-turn volumes, feedback loops) are with the demand helper, with CalTRACS turning counts as turn constraints.

### Reviews 2, 2b and 3 (Dec 23): what was done

Files: `review` branch `plan/independent-review-2.md` (demand method) and `-3.md` (measured on the PC); `review-2` branch `plan/independent-review-2.md` ("2b", network and signals).

- **Glenmore & Macleod phases (2b F1, 3 F3): fixed in c252992.** Confirmed from the link table: netconvert ran Macleod SB alone (44 s), NB alone (27 s), then the ramps (67 s). `estimate_timings.py` now has `HAND_PHASES`: Macleod through both ways (lefts yielding), Macleod left arrows, ramp lefts. The LP gives 49 / 14 / 75 s. Y there is still 1.36 on the current demand, because the demand plans 1,700/h of ramp lefts (see the next item).
- **Demand shape (2 F1, 3 F1): with the demand helper, top priority.** Trips are local hops (Macleod SB south end: 43 of 2,832 came from the north end). The helper has review 3's four gates (main entrances within 10%, through share over 40%, local-origin share no higher than the pool, Y < 0.9 and single-lane ramps under 1,500/h) and will report them. **No more scoring runs on the current demand.**
- **Glenmore SW at 50 km/h (2b F3, 3 F5): fixed in c252992.** Freeway edges ignore City limits under 70 km/h (those were frontage roads or ramps sharing the name).
- **Heritage had no left lanes or arrows (2b F2): fixed in c252992.** Pass 4 re-runs the left-bay rule on the finished network (33 more pieces, all four Heritage approaches included) and logs netconvert's warnings (2b F5).
- **Not done yet:** ramp guessing on arterials before speeds (2b F3); leftmost lane on widened pieces (2b F4); keep-clear scope (2b F5); feasibility over every signal (2b F2); the Glenmore WB weave (3 F2, with the interchange helper); 42 Ave lanes at Macleod (aerial check needed).
- Network and timings **not rebuilt yet** with these fixes; the next rebuild comes with the new demand.

### Scale ladder (Dec 23, stopped early)

Old demand (after the cap fix), network before the fixes above, 1 seed, 2 h, rerouting off, scored 4–5 pm against counts × scale:

| Scale | GEH<5 | GEH<10 | sim/target | Stuck | Not inserted |
|---|---|---|---|---|---|
| 0.6 | 63% | 78% | 0.83 | 204 | 1,861 of 39,546 |
| 0.7 | 49% | 63% | 0.76 | 483 | 2,654 of 45,688 |

It already jams between 0.6 and 0.7. That fits the reviews: the demand asks for far more turning than real traffic does. Stopped there, since the demand is being rebuilt.

**Latest honest score at full demand (4–5 pm, 3 seeds): 23% within GEH 5, 49% within 10 (keep-clear round, old demand).** Unchanged until the new demand lands.

### Network review (Dec 23, branch `review-3`, `plan/independent-review.md`): what was done (82dce05)

All checked on the rebuilt network with sumolib.

- **F1, Blackfoot at 42 Ave and at 58 Ave unsignalised: fixed.** Both clusters are force-joined in pass 1 (`FORCED_JOINS`, `joins.nod.xml`) and are now 21-link signals. `report()` also flags main roads that meet without a signal near a City signal; on the new network the only flag is a false positive (42 Ave SW/SE name change). Pass 1's warnings now go to `netconvert_pass1.log`.
- **F2, F6, turn lanes and slip lanes rewired as through lanes: fixed.** The pinch rule counts lanes that go straight on, not all lanes. Widened pieces dropped from 81 to 32, and the late-bay pass now finds 3 pieces, not 33. The review's examples all match OSM again: Macleod NB at 61 Ave `s|s|s|s|l`, SB at 42 Ave and at Heritage `s|s|s|l`, Heritage WB `s|s|l`. 5 main-road signal approaches still have a shared left/through leftmost lane, all on widened mid-block pieces, as intended.
- **F3, cross streets with a left turn from every lane: fixed.** `lane_connections()` rewires only the feeder that goes straight on. Southland WB at Macleod is now `s|s|l|l`, EB `s|s|s|l|l`.
- **F4, left-only lanes on widened pieces:** the leftmost lane is left-only only on a stop-line stub (30 m or shorter) whose feeding lane didn't go straight. Blackfoot NB at 46 Ave is now 3 lanes, `rs|s|ls`.
- **F5, Blackfoot at 50 km/h: fixed.** OSM `maxspeed` tags are kept. Blackfoot is now 3.3 km at 80, 5.1 km at 70 and 0.95 km at 50.
- **F7, untagged ways at one lane: fixed by rule.** These take the lane count of the nearest tagged piece of the same road. Blackfoot's north entrance (`200876378`) went from 1 to 3 lanes; 42 Ave SE and 58 Ave SE pieces from 1 to 2; Macleod NB at 71 Ave from 2 to 3. 42 Ave still needs an aerial check.
- **F8, the Glenmore & Macleod ramp lefts that cross each other:** the hand phases were re-derived for the new 18 links (Macleod now has its own left lanes). There are now four phases: Macleod through, Macleod lefts, WB ramp, EB ramp.
- **Not done:** `--ramps.guess` on arterials and the short acceleration lanes (F8, passed to the interchange helper); the `fixes()` candidate test (F8).
- Two signals have pre-existing "incompatible program" warnings (right-on-red `s` against a protected left). These were there before this change.
- **The old demand does not load on this network**, because inner edges at the joined junctions are gone. All 73 count-site edges still exist. The demand helper rebuilds on 82dce05.

### Review 4 (Dec 23, branch `review-4`, `plan/independent-review-4.md`): what was done

- **Demand findings (F1 split of two-way targets, F3 turn ratios with `--turn-ratio-files`, F4 `tmc_turns.py` defects, F5 a per-junction straight-share gate instead of over 40% through): with the demand helper.** Its four gates are now entrances, local-origin share, Y/ramp, and per-junction straight share within 5 points.
- **F2, phase layouts: done.** Hand phases at Blackfoot & 58 Ave (4 phases instead of netconvert's 6) and at Blackfoot & 71 Ave (a SB left arrow). SUMO reports no new conflicts. The green times there will only make sense with the new demand: the old demand sends almost nothing through the rebuilt 58 Ave junction (Y = 0.09).
- **Design hour:** `estimate_timings.py` now designs for 4–5 pm (`--hour 16`), the scored hour.
- **`--ignore-route-errors` removed** from experiment, calibrate, diagnose_jams and watch_signal, so disconnected routes fail loudly. (Unknown edges already stopped SUMO even with the flag.)
- **Open:** sizing the signal plans from the City turning counts instead of the sampled demand (F2 fix 3), once the helper's turning-count mapping is fixed. Rerouting is still 0.5 by default; it gets re-tested on the new demand (review 1 F7).

### Aerial check (Dec 23, branch `review-5`, `plan/aerial-check.md`): topology acted on, lane counts waiting for `review-5b`

- **Missing turns (37 at signals): the cause is OSM `turn:lanes`.** Pass 1 built with the tags has 0 of the 37; built without them it has 36. Mappers tag lane arrows without the kerb-lane right, and netconvert then builds no right turn. **Fix:** `restored_turns()` builds pass 1 a second time without the tags and adds back every movement the tagged build lacks, at signals and from main roads. 59 movements were restored. Turn bans come from restriction relations and apply in both builds. Now 36 of 37 are connected; the one left is a left turn at Heritage & Bonaventure that the check didn't photograph.
- **Blackfoot & 42 Ave and & 58 Ave double lefts (items 1–3): fixed.** `DOUBLE_LEFTS` wires each turning roadway to its cross street only, from both lanes. `JOINED_RIGHTS` adds the two missing slip rights there. Turns aren't restored automatically at these two joined clusters, because the untagged build guessed U-turn-like moves there.
- **Hand phases are now written by movement** (approach edge plus s/l/r), not link index. Restoring rights changed the link counts and had silently dropped the index-based ones. Glenmore & Macleod, Blackfoot & 58 Ave and Blackfoot & 71 Ave all apply. SUMO shows no new conflicts; only the 2 old right-on-red warnings remain.
- **Lane counts (Southland at Macleod, 42 Ave WB, Manhattan, Macleod NB at 71 Ave, the Glenmore off-ramp at Blackfoot, 46 Ave, 61 Ave Chinook exit, 39 Ave): waiting for the blind second reader on `review-5b`.**

### Review 6 (Dec 23, branch `review-6`, `plan/independent-review-6.md`): what was done

- **F1, Blackfoot left bays wired as U-turns:** already fixed in ec01181 (aerial check). Two reviews found it independently. Blackfoot & 42 Ave now gets a sensible netconvert layout on the rewired junction (Blackfoot through, Blackfoot double lefts, 42 Ave, 42 Ave arrows), so it has no hand plan.
- **F2a, shared lanes counted once per movement: fixed.** Y and the LP size each shared lane on its total load.
- **F2b, 14 s minimum on arrows: fixed.** Arrow-only phases get 6 s. Arrows whose lefts are all under 60/h and also yield in another phase are dropped. 14 signals now have fewer phases.
- **F4a, a lead phase at Macleod & 42 Ave:** a hand plan with SB lead, both through, NB lag, then 42 Ave. Its greens come from the old demand until the new demand lands; 42 Ave is over-fed there now.
- **F4b, arrows blocked by a through car in a shared lane: fixed by rule.** Such an arrow phase becomes a lead for that approach.
- **F5a, b, coordination: now the default.** `--coordinate` defaults to `Macleod:S@40,Blackfoot:S@60`, with both corridors on 150 s (7 Blackfoot signals). A plain rerun keeps the waves. F5c, the cost to northbound Macleod (about 6 min end to end), is the known price of a one-way wave.
- **F6, signals stopping one stream for nothing: fixed.** One-phase plans with nothing red are permanent green: Chinook tunnel `4588754037`, `485359333`, `485359341` and `GS_767282626`.
- **F7, yellows:** hand plans take netconvert's yellow, not a flat 4 s.
- **Open:**
  - `--flows tmc` (size plans from the City turning counts; the reviewer's heading-based matcher maps 84–100% at 47 of 53 signals, scripts in the hub scratchpad `r6\`);
  - re-test `--gap` together with the counts;
  - shorter cycles off the corridors (F5d);
  - all-red;
  - actuated control off the corridors only;
  - the 5-lane stop-line piece at Blackfoot & 71 Ave and the three heavy rights onto Blackfoot SB (aerial).
- After this, 16 signals show Y ≥ 0.95 on the **old** demand, because shared lanes are now counted. Re-read this on the new demand.

### Macleod southbound, signal by signal (Dec 23, branch `macleod-sb`)

Walked the 17 southbound Macleod signals (structure, phase plans, on-paper flow per approach, `watch_signal.py` at 90 Ave and 71 Ave).

| Mechanism | Where | Status |
|---|---|---|
| Pinch rule counted a left-only lane as road width, widened the piece past the stop line and wired the left lane straight on: OSM-tagged `left\|through\|through\|through` became `s\|s\|s\|ls` | 42 Ave (51.0162), Glenmore ramps (50.9944), Heritage (50.9797), 99 Ave (50.9611); 45 cases network-wide | Found independently; fixed on main in 82dce05 (same rule) before this branch could merge |
| Left-bay rule skipped `L` (a left at an angle), so the approach kept a shared through/left lane | 75 Ave (50.9861), the MACLEOD15 site (3,042/h) | **Fixed here**: `left_bays()` lower-cases the direction. Adds one piece (`460544438#3`, 3 → 4 lanes); nothing else changes |
| Low-volume legs held a 14 s minimum + yellow each cycle | 71 Ave slip leg (33/h, own phase), 39 Ave (0/h phase), 46/86/94/99 Ave side streets | Arrows handled on main (review 6). Side-street phases: **opt-in `--sparse`** here (busiest movement < 100/h → 7 s, no walk). Gives SB through +3–7 s at 39, 46, 86, 99 Ave |
| 90 Ave: through lanes empty most of their green (180 of ~415 s); left lane lost 81 s to a left-turner stuck in the junction | 50.9724 | Starved from upstream, not the limit |
| 71 Ave: SB through 804/h; lanes lose green "waiting to change lane" on a 5 m approach into a 5-leg cluster | 50.9898 | Main's hand phases changed this since; re-watch on the new demand |
| On-paper SB through exceeds green capacity | Glenmore ramps (2,324/h at 50 s), 71 Ave (2,831/h at 60 s) | Interchange helper / hand phases |

A/B on the 3289b3d demand (old network, 3 seeds, 2 h, 4–5 pm): main 25% (21–27) GEH<5, 37% (34–40) GEH<10; the straight-lane pinch rule applied to every road 19% (18–21), 37% (36–38). It cost Blackfoot and 42 Ave their widened pieces. Main's 82dce05 version is scoped differently. Earlier runs on the pre-fix demand were void (demand file overwritten mid-run). **The `L` bay and `--sparse` are not scored yet:** the old demand doesn't load on 82dce05, and the log says no scoring on it. A/B both when the new demand lands.

### Aerial lane layouts (Dec 23, review-5 + blind re-check review-5b)

The second reader agreed with 38 of 42 claims; neither disagreement was about lanes, turns or islands. **Done:** `AERIAL_LANES` in `build_network.py` (pass 5) sets the lane count and the per-lane moves at 18 stop-line approaches. All 18 were checked on the rebuilt network against the spec, and all 73 count edges still exist. Readings that were ambiguous, and the layout chosen:
- 42 Ave WB at Macleod: `rs|s|l`.
- 58 Ave EB and WB at Blackfoot: `rs|s|s` and `rs|s`, with their lefts on the double-left roadways.
- Macleod SB at 39 Ave: `rs|s|s|l`.

**Not done:**
- turn-lane lengths (the Macleod SB turn lanes at Southland, about 85 m per 5b; the bays in item 11);
- folding `235371190` into Macleod NB at 71 Ave;
- removing the Glenmore mini-signals and stray pieces (item 10; the mini-signals are permanent green now);
- the 39 Ave driveways in the signal;
- bus-only lanes on Heritage at Blackfoot;
- the Southland EB kerb lane.

**Signal plans are now conflict-free.**
- Two G links into one lane: the turn yields.
- Right-on-red only where nothing green enters the same road.
- A last step asks SUMO itself and drops right-on-red from any phase it flags (13 links).
- SUMO reports no conflicts in any estimated plan, including the two long-standing warnings.
- Every wave signal is exactly 150 s.

### Count audit (Dec 23, branch `review-7`, `plan/count-audit.md`): what was done, and a realistic goal

**Headline:** bad targets explain only about 4 of the 55 misses in the keep-clear run. The real gap is missing cars: 52 of 55 misses are under target, at a median of 63%. **But the targets cap the score.** A perfect model would score about 48% on main's targets (before today) and about 78% with split-corrected targets. With single-day counts good to about GEH 3, **the realistic ceiling is about 70–78% GEH<5**, not 85%.

- **F4, dead station days: fixed.** `fetch_profiles()` drops days with a zero bin between 7 am and 9 pm, plus 2019 holidays, and can rebuild offline from the raw downloads. Heritage station shares are now N 2.77% and S 4.94%, matching the audit's 2.77 and 4.96. MACLEOD15 S went from 3,042 to 2,885 (station 2,855–2,875), MACLEOD16 S from 2,780 to 2,636, and MACLEOD17 S from 2,832 to 2,686.
- **F1, per-road 4–5 pm share: fixed.** `ROAD_PEAK_SHARE` in `build_demand.py`. Targets moved by road: Heritage ×1.19, Blackfoot ×1.15, Elbow ×1.12, 42 Ave ×1.08, Sifton ×1.07, Southland and 58 Ave ×0.99, Fairmount ×0.97, Glenmore ×0.97, Macleod ×0.95–1.00.
- **With the demand helper:**
  - F2, direction splits from turning counts (done on its branch: 52–54 targets move);
  - F5, MACLEOD16 and 17 overrides from the turning counts at the target edge;
  - F6, exclude 14 turning counts (COVID, long weekends, construction, an incident, hail), with 2022 counts reading 7% low;
  - F8, Glenmore at 53/47 EB;
  - GLENMORE8 at the 2022–24 mean.
- **Scoring:** treat each target as good to about GEH 3. Report GEH<5 alongside the ceiling, not against 85%.

### Aerial corners (Dec 23, `review-5c`, `plan/aerial-check-5c.md`)

All four are done and checked lane by lane on the rebuilt network; signal plans are conflict-free.
- **58 Ave EB at Blackfoot:** `460544403#0` is now 2 through lanes, and the 891/h of rights use slip `254240237`. This replaces the `rs|s|s` guess logged earlier.
- **Manhattan EB at Blackfoot:** the approach is 4 lanes (slip, 2 through, left), where it was 1 lane for 91 m. The stop line is `s|s|l`, and the 732/h of rights use slip `251569760`.
- **71 Ave WB:** `r|l`, fed lane for lane.
- **Blackfoot SB at 71 Ave:** `495775866` is 4 lanes, `s|s|s|l`. The phantom 5th lane, which was the ramp merge lane, now ends at the bar.
- **Turning-count matching** must point the 58 Ave EB and Manhattan EB rights at the slips (passed to the demand helper).
- **Not done:** Blackfoot SB south of Manhattan (`460544407#0`), which the photo shows as 3 lanes with no median bay. It was seen in passing, not checked.
### Interchange geometry (Dec 23, branch `interchange-geometry`)

**Diagnosis (TraCI probe, 4:15–4:30 pm).** Glenmore WB loses its cars in a chain that starts at the Centre St / Fairmount ramp terminals, not in the weave itself:
- The two terminals are a tight diamond: City signals 42 m apart, 21 m of road (two 10–11 m edges) between the stop lines.
- At the EB terminal, Fairmount SB lane 1 is shared through + left onto the EB on-ramp. That ramp merges into a second short weave on Glenmore EB (`198245754`, 196 m), backs up, and the left-turner stops lane 1.
- The 21 m between the terminals fills; Centre St SB cars stop inside the WB terminal (984 car-s stopped on `:27478569_4_1` in 15 min); the WB ramp's left lane loses its green "yielding" to them.
- The WB off-ramp then passes only 200–350 cars/h, its queue reaches the diverge, lane 0 of the 144 m weave stops and the weave lane changes fail (`217651089` lane 1: 667 s blocked by lane changes).

**Blackfoot.** 58 Ave was a deadlocked grid of give-way nodes (about 40 cars/h through) and NB at 46 Ave had one through lane (an untagged OSM way). Both were fixed on main in 82dce05 (forced joins, untagged lanes), so my own fixes for them are dropped. Before that merge, on the old network, my versions scored 23% (21–24) / 48%, against my baseline of 23% (20–26) / 49%. Blackfoot NB at 46 Ave went from 465–731 to 933–1,054 cars/h.

| Variant (2 h, 3 seeds, 4–5 pm) | GEH<5 | GEH<10 | Glenmore WB `217651089` | Verdict |
|---|---|---|---|---|
| Old network: baseline | 23% (20–26) | 49% | 2,211–2,501 | |
| Old network: tight diamond on one controller (netconvert's joint phases) | 20% (17–21) | 34% | — | Worse: lefts held at red in a shared lane |
| Same, shared-lane turns permissive (`g`) | 24% (23–26), 2 seeds | 39% | 897–1,253 | Worse |
| Main 9bf0932 network, demand repaired with `duarouter --repair`: baseline | **26% (25–29)** | **45%** | 4,138–4,168 | |
| Same + joint diamond | 24% (21–27) | 45% | 4,178–4,313 | No gain |

- Kept as opt-in: `build_network.py --joint-diamonds`, and `--ramp-length=N` for netconvert's guessed acceleration lanes.
- `--ramp-length=250` cuts the guessed ramp lanes from 25 to 9, and four count-site edges (`*-AddedOnRampEdge` / `*-AddedOffRampEdge` on Blackfoot) disappear. It needs `count_sites.json` rebuilt before it can be scored, so it is not tested.
- **Still open:** the EB on-ramp from Fairmount and its 196 m weave are what gate the WB off-ramp. Next: a probe of the EB merge on the new demand, and checking the ramp lane counts (`4483124` and `4813998` have no OSM `lanes` tag, so they are 1 lane) against imagery.

**Interchange helper, merged as log only (branch `interchange-geometry` 6718cb9 kept for reference).** Its opt-in `--joint-diamonds` / `--ramp-length` showed no gain (main baseline 26% vs 24% with one controller for both ramp terminals, 3 seeds each, old demand repaired) and conflicted with main's later rewrites, so the code was not merged. Its diagnosis of Glenmore WB stands and should be re-checked on the new demand: the loss starts at the Centre St / Fairmount ramp terminals (42 m apart, 21 m of road between). Fairmount SB lane 1 carries through and left together; left-turners wait for the EB on-ramp, which backs up from a 196 m weave on Glenmore EB; the 21 m fills, Centre St SB stops inside the WB terminal, and the WB off-ramp then passes only 200–350/h, its queue reaching the 144 m weave. Main's lead-phase rule (review 6) now handles shared through/left lanes at arrows. Still to check: off-ramps `4483124` and `4813998` have no lanes tag (1 lane; the untagged-lanes rule only covers primary/secondary) and need an aerial check; `--ramp-length 250` would remove four Blackfoot count edges.

### Residential red on the jam map (Dec 23, Jaime's question)

**Question:** in the old-network test run (`devtools_oldnet`), what were the short red stubs on residential streets?
- **Answer:** mostly (b), rat-running.
  - 203 side-street pieces were red at 4:30–5:00.
  - Only 2 of them had most of their cars starting or ending a trip there, so (c), local trips, is ruled out.
  - 55 carried fewer than 20 cars, so (d), a colouring artifact, explains about a quarter.
  - 44 feed straight onto a main road, so some (a), spillback, is in there too.
  - The busiest carried 200–360 cars per half hour with almost no trips starting there.
- **Residential and unclassified streets carry 25% of vehicle-km**, while real cities usually see about 10–15% on local streets.
  - Speeds there are already 40 km/h, so the speed limit isn't the cause.
  - The purple shows up at 3:00, before the main roads jam, so it isn't only rerouting around jams: the routes themselves use local streets.

**Jam map changes:**
- side streets under 40 cars/h are hidden;
- busy side streets (150+ cars/h, under 20% of cars starting or ending there) are drawn purple as cut-through traffic.

**New check for each run:** local-street share of vehicle-km at or below about 15%.

**Route choice like a navigation app (Jaime's idea, Dec 23).** Long trips stay on main roads and use side streets only near their start or end. Passed to the demand helper as a variant: routeSampler candidates come from duarouter with residential, unclassified and living_street edges costed about ×3–5, except a trip's first and last edges. It's measured by the local-street share of vehicle-km (target ≤15%, old demand 25%) and by GEH. A local OSRM or GraphHopper router is held back unless the penalty doesn't work. Result: pending.

### Review 8 (Dec 23, branch `review-8`, `plan/independent-review-8.md`): what was done

Each claim was checked on main before acting.
- **No turn bans: fixed.** `macleod.osm.xml` had 0 relations. I fetched the 169 restriction relations for the same bounding box and merged them in without re-downloading, so road IDs are unchanged; the download query now includes them. The network honours them in both builds, so restore-turns no longer re-adds banned turns (46 restored connections, was 59 before this fix).
- **Lane widening undone on runs, and new lanes unfed: fixed** with a new pass 6, `lane_continuity()`. At non-signal junctions it wires every lane that has no exit, or nothing feeding it, straight on to the next piece, repeating until nothing changes. It added 43 lane links. Now every lane has a feed and an exit on `200876378#0/#1` (Blackfoot north entry), `460544443#0` (Macleod NB at 71 Ave) and `460544426#0` (Blackfoot NB at 46 Ave).
- **Interchanges cut by the map crop: partly fixed.** `build_demand.py` now accepts as trip ends the ramps whose far end the crop cuts off (11 pieces, e.g. `1570331000`). The demand helper's pipeline needs the same fix.
- **Signal plan:** must be re-sized from the new demand before any scored run (Blackfoot gets 14 of 150 s at 58 Ave on the old one). It's now a required step.
- **Jam map:**
  - Side streets are now filtered on cars present (at least 1.5 on average), not cars entering. A standing queue has few cars entering, so the old filter hid the worst queues.
  - Short main-road stop-line pieces (under 60 m) are no longer drawn red only because their light is red.
- **Correction to the residential-red answer:** it's both (b) and (a). Cut-through routes put the cars on those streets, and the late-hour red is real standing queues (spillback) once the main roads jam. Very few trips start there.
- **With the demand helper:** turn bans, crop ramps as trip ends, its capacity thinning capping the two new slips at 630/h (counts 891 and 732), its stale signal plan, and 75 scored sites against main's 73.
- **Scoring notes from the review:** about 7 sites sit on entrance edges and so measure the demand file, not the simulation, and failed seeds drop silently. Results should report both.

### Aerial pass 2 (Dec 23, `review-9`, `plan/aerial-check-9.md`): what was done

Each item was re-checked on the current network, which includes review 8; all six held.

**Done**, with every lane fed and wired and the signal plans conflict-free:
- **42 Ave WB into Macleod** (42AVS2B): `127619001#0–#2` now 3 lanes.
- **Macleod SB at Southland:** `1443991191#6` split 110 m from its end; the south part and `1425971199#1/#2` now 5 lanes (kerb lane and the longer bay).
- **Blackfoot SB south of Manhattan:** `460544407#0` is 3 lanes for 299 m, then a new 104 m piece `460544407#0_s` with 4 lanes `rs|s|s|sl`. The count site stays on the north part.
- **Blackfoot SB at 42 Ave** (BLACKF2A): 4 lanes, with the left on 1 lane `453229265#0`.
- **Blackfoot NB at 42 Ave:** the pinch to 3 is gone; 6 lanes throughout.
- **Count-site lane counts:** `-201498655#0` 2 lanes, `464855635#1` (MACLEOD13A) 4, `232815437#3` 2.

**Code:**
- **New `AERIAL_SPLITS`:** splits a piece a given distance from its downstream end, for bays shorter than the piece.
- **New `AERIAL_NUMLANES`:** sets a lane count only, with the wiring left to `AERIAL_CONS`.
- **Fix:** a layout now reads the target's new lane count when the next piece is widened too. Before, it fanned every lane into lane 0.

**Not yet done:**
- Item 5: Macleod at Glenmore, 5 lanes for 200 m.
- Items 6–7: longer weaves and merges. These need road ends moved.
- Item 8: the double-left and bay lengths at 58 Ave EB, Heritage EB and Macleod SB at 42 Ave.
- `1560907168`'s kerb lane, which is wired only to the Manhattan slip.

### First scores on the rebuilt network (Dec 23, demand helper, main f72f806, 3 seeds, 2 h, scored 4–5 pm)

| Demand | GEH<5, main's 73 targets | GEH<5, audited targets | GEH<10 (main / audited) | Stuck | Not in |
|---|---|---|---|---|---|
| ctrl (main's method) | **38%** (36–40) | 21% | 62 / 53 | 636 | 2,217 |
| odtp (OD pool, two-pass, thinning) | 28% (26–30) | 29% (27–32) | 49 / 62 | 275 | 2,810 |
| odtpnt (no thinning) | 13% | 16% | — | 1,186 | 17,358 |

- **The network fixes moved the score up.** Main's method gained 12–15 points (23–26% to 38%) from reviews 3–6 and the aerial lanes. The odtp demand fits the audited targets better.
- **Rat-running comes from en-route rerouting** (probability 0.5), not from the planned routes. Local streets carry 9–11% of vehicle-km in the planned routes but 16–20% in the simulation. Rerouting at 0.1 and 0 is now being tested.
- **odtp gates:** entrances within 10% at 9 of 12; local starts 37% (pool 32%); straight share within 5 points at 42% of approaches; Y≥0.9 at 17 signals. `--tmc-ratios` was too slow and was dropped.
- **Next:** a rebuild on 75c3a22 (reviews 8 and 9) is running, with slip caps raised to 1,200/h and timings estimated from each demand.

### Review 10 (Dec 23, `review-10`, `plan/independent-review-10.md`): what was done

- **Rerouting cost rule: fixed on main.** Rerouted cars used the plain fastest path from an 18 s speed average; the planned routes use priority factor 3. On paper that gives a 16.5% local share against 10.8% for the plan. `experiment.py` now passes:
  - `--weights.priority-factor 3`;
  - a 5 min speed average (`adaptation-steps 300`);
  - `--device.rerouting.threshold.factor 1.25`. SUMO reroutes only if oldTime / newTime > factor, so 1.25 means at least 20% faster, and 0.8 would have allowed slower routes.
  - The probability stays 0.5. Review 10 found that rerouting at 0 scores 8%, with 14,035 vehicles never inserted, because it carries overflow.
- **Fringe entries: fixed on main.** `build_demand.py` sets `departLane="free"`, where it was "best". Glenmore's east entry admitted only about 2,950/h against counts of 4,500–4,800, because "best" put every car in lane 0.
- **With the demand helper:**
  - make the 1-lane ramp check a hard stop: the 01:14 ctrl demand asks the 1-lane `40253559` for 1,800–2,000/h, against a turning count of 504–541;
  - fill ctrl's main gates with real flow: only 68% of the counted gate flow reaches them, and 45% of trips start on local streets;
  - compare methods on one target set: 38% and 28% are each scored on that method's own targets.
- **To note:**
  - About 105–144 of each run's removals are collisions, which `--no-warnings` hides.
  - Departures dip in each hour's last 5 min, a `--write-flows number` artifact.
  - Local OSRM or GraphHopper isn't needed: the planned routes already behave like a navigation app.

### Scores on net7 (Dec 23, main 75c3a22, old rerouting rule, 3 seeds, scored 4–5 pm)

"−ent" means without the 8 count sites within 100 m of an entrance.

| Run | GEH<5 main (−ent) | GEH<5 audited (−ent) | GEH<10 main / audited | Stuck / not in, % of inserted | Collisions | Local veh-km |
|---|---|---|---|---|---|---|
| ctrl | 12% (9%) | 14% (16%) | 27 / 27 | 3.9 / 17.1 | 252 | 27% |
| odtp | **30% (29%)** | 23% (22%) | 48 / 53 | 0.63 / 6.8 | 115 | 19% |
| ctrl, rerouting 0.1 | 14% | 15% | 27 / 23 | 6.9 / 22.6 | — | 15% |
| ctrl, rerouting 0 | 9% | 14% | 17 / 22 | 7.7 / 25.2 | — | 12% |
| odtp, rerouting 0.1 | 14% | 20% | 30 / 36 | 1.9 / 11.6 | — | 11% |
| odtp, rerouting 0 | 6% | 8% | 13 / 17 | 3.5 / 17.8 | — | 9% |

- **ctrl's drop from 38% is its own demand**, per review 10 item 2: it asks the 1-lane Macleod exit for 1,800–2,000/h, so Glenmore WB jams from 3 pm. The net7 network isn't the cause.
- **odtp is now the better method on both target sets**, and is closest to the gridlock gate.
- **Lower rerouting cuts local veh-km but wrecks the score.** That confirms review 10: the fix is the cost rule.
- **Next:** n8 (75c3a22 + ecf167b) with departLane free, the new rerouting rule and the 1-lane ramp cap. Any 1-lane ramp over 1,450/h becomes a 1,400/h routeSampler target; crop-cut exits are exempt.

### Demand helper (Dec 23, branch `demand-uncounted`): uncounted flows, CalTRACS turning counts, demand gates

**Data.** data.calgary.ca has no turning-movement or ramp counts. CalTRACS (trafficcounts.calgary.ca, public) has them: `scripts/fetch_tmc.py` stores the newest weekday study from 2015 on at each of 315 locations, 190 with 4–5 pm, in `data/raw/tmc.json`. `scripts/tmc_turns.py` matches them to the network.
- Matcher: heading check; 3–4 pm filled as 4–5 pm × 0.92; 13 audit-excluded counts dropped, plus the 2015 Glenmore & Blackfoot count kept for shares only; right-turn slips at Blackfoot & 58 Ave and Manhattan.
- The matcher also makes turn ratios, direction splits and straight-on shares.

**Uncounted flows.**
- Macleod lefts planned at 2–4× the counts. Counted lefts are 0–16%, mostly about 5%. Main's demand has e.g. Southland NB 37% vs 16% and 99 Ave SB 9% vs 2%.
- Glenmore EB ramps are fed by too many Fairview/Fairmount interior trips.
- Backlog: 37% of not-inserted cars are at Glenmore WB east (real, counted demand, blocked downstream). About 25% are entrance artefacts: the 58 Ave SE 27 m stub, Blackfoot SB (now 3 lanes), Horton Rd and 7 St SW.

**Targets** (`build_demand.py`, on by default; `--no-tmc-split` gives main's):
- direction splits from the turning counts, at 52–62 sites, keeping two-way levels;
- count-audit fixes 3 and 6 (MACLEOD16/17 overrides, Glenmore 53/47 EB, GLENMORE8 at its 2022–24 mean);
- FAIRMOUNT1 aliased to Centre St, which gives 75 sites.

**Demand.**
- `--od-pool`: through, in, out and local OD with gravity decay and several routes per OD.
- `--entrance-targets`: each main entrance gets its downstream count.
- `--two-pass`: through candidates are sampled first, then the rest against the residual.
- Gates are printed and written to `demand_gates.json`. The through-share gate is replaced by straight-on share within 5 points at main-road approaches (gate 80%).

**3-seed, 2 h, scored 4–5 pm, network f72f806, timings estimated per demand:**

| demand | GEH<5 main targets | GEH<5 audited targets | GEH<10 (main / audited) | stuck | not in | entrances ok | straight ±5 | local starts (pool) | Y≥0.9 | 1-lane ramps >1,500 | local veh-km planned / simulated |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ctrl (main method) | 38% (36–40) | 21% (19–23) | 62 / 53 | 636 | 2,217 | 4/12 | 39% | 58% (32%) | 15 | 1 | 11% / 20% |
| odtp (OD pool, entrance targets, two-pass, thinning) | 28% (26–30) | 29% (27–32) | 49 / 62 | 275 | 2,810 | 9/12 | 42% | 37% (32%) | 17 | 3 | 9% / 16% |
| odtpnt (same, no thinning) | 13% (12–14) | 16% (14–18) | 24 / 24 | 1,186 | 17,358 | 11/12 | 32% | 49% (32%) | 30 | 6 | 14% / 27% (gridlocks) |

Neither demand passes the gridlock gate (stuck under 0.5%, not inserted under 1%). Each demand scores best against the targets it was fitted to. Against the audited targets, odtp is +8 points GEH<5 and +9 GEH<10 with half the stuck cars. Main's targets have a ceiling of about 48% (count audit).

**Tried, no gain:**
- per-cell trip-end caps (cap1 is drastic, cap2 moves the load);
- full absolute TMC turn targets (thinning collapses the pool; without thinning it gives 29% link GEH on paper);
- `--optimize full` (479 distinct routes);
- TMC lefts/rights only (entrance gates fail);
- `--tmc-ratios` (routeSampler turn-ratio mode) did not finish in 45 min on the 95k-route pool.

The local-street share is under 15% in the planned routes. It rises to 16–20% in simulation, which points at en-route rerouting (probability 0.5) rather than at the routeSampler routes. Left shares at Macleod are still 2–4× the counts in every variant: turn GEH<5 is 45% for ctrl and 40% for odtp, over 1,010 counted movements.

**Final demand-helper batch (Dec 23, 75c3a22 + ecf167b, net7).** Both demands were built with departLane free and the new ramp rule: a one-lane ramp over 1,450/h becomes a 1,400/h routeSampler target, crop-cut exits are exempt, and the build stops if a ramp is still over 1,500. Up to 16 thinning rounds, timings estimated from each demand, 3 seeds, 2 h, scored 4–5 pm. "−ent" leaves out the 8 count sites within 100 m of an entrance.

| demand | GEH<5 main 73 (−ent) | GEH<5 audited 73 (−ent) | GEH<10 main / aud | stuck / not in (% of inserted) | collisions | local veh-km planned / sim |
|---|---|---|---|---|---|---|
| ctrl8 (main method) | **37%** (37–38) (42%) | 34% (32–36) (36%) | 57 / 53 | 0.90% / 3.1% | 114 | 10% / 11% |
| odtp8 (OD pool, entrance targets, two-pass) | 28% (26–30) (28%) | **37%** (36–38) (37%) | 52 / **66** | 0.68% / 3.7% | 37 | 7% / 8% |

**Gates:**
- ctrl8:
  - entrances 7 of 12;
  - straight ±5 at 36% of approaches;
  - local starts 51% against a pool of 23% (fail);
  - ramps OK;
  - Y≥0.9 at 17 signals.
- odtp8:
  - entrances 6 of 12;
  - straight ±5 at 36%;
  - local starts 28% against a pool of 32% (pass);
  - ramps OK;
  - Y≥0.9 at 14 signals.

Turn GEH<5 is 45% for ctrl8 and 41% for odtp8, over 1,010 CalTRACS movements. Neither demand passes the gridlock gate yet. ecf167b's rerouting rule brought local veh-km to about 10%.

**Earlier batch on net7, with the old rerouting rule (for the record):**
- ctrl gridlocked: 12% / 14%, stuck 3.9%, not inserted 17%.
- odtp: 30% / 23%, stuck 0.6%, not inserted 6.8%.
- Rerouting at 0.1 or 0 made both worse (6–20% GEH<5): rerouting carries overflow.

### Best so far: n8 (Dec 23, 75c3a22 + ecf167b, 3 seeds, scored 4–5 pm) and the demand merge

| | ctrl8 (main's method) | odtp8 (OD pool) |
|---|---|---|
| GEH<5, main's targets (−ent) | **37%** (37–38) (42%) | 28% (26–30) (28%) |
| GEH<5, audited targets (−ent) | 34% (36%) | **37%** (36–38) (37%) |
| GEH<10, main / audited | 57 / 53 | 52 / **66** |
| Stuck / not inserted, % of inserted | 0.90 / 3.1 | 0.68 / 3.7 |
| Collisions | 114 | 37 |
| Local vehicle-km | 11% | 8% |

- **The rerouting cost rule worked.** Local vehicle-km fell to 8–11%, from 19–27% on net7, and is now under the 15% check. The departLane change and the ramp cap also brought both demands back from gridlock: stuck under 1%, not inserted 3–4%. That's close to the gate, but not yet passing.
- **Gates:** odtp8 passes on local starts (28% against a pool of 32%) and has 14 signals with Y≥0.9. Neither demand passes on entrances (6–7 of 12) or straight share (36%). Turn GEH<5 is 41–45%.
- **`demand-uncounted` merged (5ce7b2c):**
  - `fetch_tmc.py` and `tmc_turns.py`: 190 CalTRACS junctions;
  - TMC direction splits;
  - `--od-pool`, `--entrance-targets` and `--two-pass`;
  - gates printed after sampling;
  - the 1-lane ramp cap.
  - The demands, timings and gates are in `sim/macleod/variants/`, and the audited targets in `variants/count_sites_audited73.json`.
- **Open:**
  - Main's `count_sites.json` (73 sites) and `--sites-only`, which now writes 75 sites with splits at 10, need reconciling with the audited 73 file before scoring switches to the audited targets.
  - Entrance fill: only 7 of 12 entrances are within 10%.
  - Straight share at signals is 36%.

### Honest score with turn bans (Dec 23, `odtp8_main`, main net 75c3a22+, 3 seeds, scored 4–5 pm)

- **The n8 runs were on a network without turn bans.** The OSM file is gitignored, and the helper's worktree copy had 0 relations.
  - The build now calls `ensure_restrictions()` and adds them if they're missing (45400ab).
  - For this run, odtp8 was re-routed onto main's network (`duarouter --repair`, priority factor 3, `variants/demand_odtp_main.rou.xml`), with its own timings (`variants/timings_odtp_main.add.xml`).
- **Results:**

  | Targets | GEH<5 (by seed) | GEH<10 |
  |---|---|---|
  | Audited | **33%** (33 / 36 / 32) | 59% |
  | Main's | 25% (27 / 23 / 23) | 44% |

  - Stuck 406, not inserted 3,069, so the gridlock gate still fails on not inserted.
  - The banned turns were worth about 4 GEH points that the real roads don't allow.
- **Jaime's jam map and drive-it page** come from seed 2: `runs/exp/odtp8_main_s2/jam_map.png`/`.gif` and `runs/trips_odtp8_main_s2.html`, also in her notes folder.
  - Side streets are now mostly free, with only a few short cut-through pieces.
  - The jams are on Macleod (58 Ave to Glenmore, and south of Heritage), 42 Ave and Blackfoot at Glenmore.
  - `jam_map.py --sites FILE` chooses the target set for the dots.

### Aerial pass 3 (Dec 23, `review-11`, `plan/aerial-check-11.md`): what was done

Each item was checked on the current network; all of them held. After the rebuild every lane is fed, the signal plans are conflict-free, and all count edges in both target sets exist.

**Done:**
- **1. BLACKF4 A (`1560907168`, 2,115/h):**
  - 3 through lanes for 411 m, where the net had 2;
  - a 63 m piece `1560907168_n` with the slip and a left bay;
  - `460544426#0` now `s|s|s|l`.
- **2. 58 Ave EB into Blackfoot:** 2 through lanes; all Blackfoot-bound traffic had shared one lane for 95 m.
- **3. Heritage EB into Blackfoot:** `199120402` is now 3 lanes, then a new 61 m piece `199120402_e` with 4 lanes; `468622631` has 5 lanes, wired lane for lane.
- **4. Macleod at Glenmore:** both ramp slips are fed from Macleod, and the SB lane shift is gone. Review 9's "5 lanes" items there were false alarms: review 9 left junction interiors out of its lengths.
- **5. Blackfoot SB at 71 Ave:** the ramp merge lane (lane 0) now runs 85 m, on a new piece `495775864_s`, where it ended in 23 m on the median side.
- **9. Blackfoot NB at 71 Ave:** 100 m kerb right lane on `253744928#1_n`. Its hand phases were renamed to the new piece.
- **10. `460544407#0_s`:** lane 0 is right-only, and through lanes go lane for lane.
- **ELBOW5 A (`1475145921#0`):** now 3 lanes, `rs|s|l`.

**Not yet done:**
- **6. 58 Ave WB and 46 Ave WB at Blackfoot:** they start as 4–61 m stubs from unfed nodes, so a car's turn is fixed by where it is born. Each needs a 150 m feeder edge.
- **7–8.** Weave and merge lengths, measured tip to tip:

  | Weave or merge | Photo | Net |
  |---|---|---|
  | Glenmore weaves | 245, 222, 153, 161 m | 196, 144, 116, 137 m |
  | Macleod on-ramp to Glenmore EB | 147 m | 84 m |
  | Collector merge | at least 150 m | 74 m |

  These need nodes moved.
- **BLACKF8 B:** 2 lanes, not 3. No effect, since it's an exit.

**Also found:**
- `sim/macleod/demand.rou.xml` on main is the pre-review-3 demand, and it no longer loads.
- Main's default demand needs to be rebuilt with the merged method (ctrl8 or odtp8) on this network.

**Score after review 11** (`r11_odtp`: odtp8 re-routed onto this network, timings estimated from it, 3 seeds, scored 4–5 pm):

| Targets | GEH<5 | GEH<10 | Before review 11 (`odtp8_main`) |
|---|---|---|---|
| Audited | **36%** (34–37) | **64%** | 33% / 59% |
| Main's | 26% | 49% | 25% / 44% |

Stuck fell from 406 to 386, and not inserted from 3,069 to 2,707. The gridlock gate still fails on not inserted. Main's `demand.rou.xml`, which is gitignored, is now this demand, and the committed timings are estimated from it.

### Review 12 (Dec 23, `review-12`, `plan/independent-review-12.md`): what was done

**Scoring (93a8ba8):**
- The audited 73 sites, with turning-count direction splits, are now the only target set, in `count_sites.json`. The old 50/50 set is kept as `variants/count_sites_main_5050.json`.
- `build_demand` writes `count_sites_generated.json` and never overwrites the target set.
- `experiment.py --sites FILE` chooses a target set.
- Every result also prints the score without the entrance sites.
- Failed seeds are now reported, not silently dropped.

**Signals and lanes**, A/B with 3 seeds each, 2 h, scored 4–5 pm on the audited targets, all on the odtp8 demand re-routed onto this network:

| Variant | GEH<5 | GEH<10 | Stuck | Not in |
|---|---|---|---|---|
| Before (`r11_odtp`) | 36% | 64% | 386 | 2,707 |
| **`r12_base`**: Macleod & 39 Ave hand phases, 42 Ave WB `r\|s` at 39 Ave SE, shared 150 s cycles | **47%** (47–48), 48% without entrance sites | 65% | 219 | 2,797 |
| Same plus `--gap` (gap-acceptance lefts) | 37% | 60% | 373 | 2,283 |
| `r12_base` without the shared cycles | 46% | 65% | 265 | 3,260 |

- **Macleod & 39 Ave:** netconvert had run Macleod NB and SB in separate phases. The new plan is an SB left lead, then Macleod both ways, then the 39 Ave pair, then the plaza pair. SB goes from 61 to 74 s and NB from 41 to 60 s. This is the big gain: the five Macleod SB sites downstream were each 280–480/h short.
- **Shared cycles:** a signal within 250 m of a wave signal takes the 150 s cycle, with an offset of the neighbour's plus the travel time at 40 km/h. That covers 11 signals and gives +1 point and 460 fewer cars not inserted. Opt out with `--no-harmonise`.
- **Gap-acceptance lefts lose again**, 10 points. That's 2 for 2 against, so `--gap` stays off. The left-arrow problem at Macleod & Southland (item 3) needs fewer planned lefts, not longer arrows.
- **Gridlock gate:** still fails on not inserted (2,797). The Elbow group (item 1, 57% of the backlog) is with a demand helper.

### Review 13 (Dec 23, `review-13`, `plan/independent-review-13.md`): what was done

- **Macleod & 39 Ave:** the review said the hand phases made SB worse. A/B, 3 seeds, scored on the audited targets:

  | Variant | GEH<5 | GEH<10 | Not in |
  |---|---|---|---|
  | `r13_base` (review 12 plan) | 47% | 65% | 2,797 |
  | **`r13_sbprot`**: SB left protected only, so its lead arrow is sized from its own 348/h (29 s), then Macleod both ways with SB through only | **50%** (49–51), 51% without entrance sites | **72%** | **2,299** |
  | `r13_old39` (netconvert's split phases back) | 36% | 68% | 2,423 |

  - **Adopted:** `r13_sbprot`. The concurrent phases were the gain: putting the old plan back loses 11 points. The review was right that the SB left was undersized at 14 s plus a yield.
- **Privacy:** the committed `variants/demand_*.rou.xml` headers carried absolute local paths. They are now stripped (ddbd89b), and `build_demand` makes them repo-relative from now on. The paths remain in two older commits (522f483, e58bd7f); removing them needs a history rewrite, which is waiting on Jaime's decision.
- **Jam map:**
  - On main roads, orange needs at least 15% lane occupancy and red at least 25%. Ordinary red-light queues no longer read as jams: the 3 pm panel is now mostly free.
  - Cut-through is limited to residential streets and tested after red, so it no longer hides queues.
- **Drive-it:** the "Southland → Macleod" label now needs at least 600 m on each road.
- **Still to do:**
  - Show unfinished trips and the wait to get in; mark stops in red on the line.
  - Make a clean clone reproduce the build:
    - `data/raw/speeds.geojson` is required;
    - the `duarouter --repair` step should go into a script;
    - the OSM download should be pinned.
  - Fix the 3 missed and 3 new mixed-cycle pairs, and use offsets that point toward the wave signal.
  - Clear the 8 remaining banned turns (74/h) and the `JOINED_RIGHTS` leftover.
  - Handle the 6 signal lanes with no feed or exit.
  - Fix the 18 s plaza phase at 39 Ave, which serves 0 vehicles.
- **Jaime's visuals:** made from `r13_sbprot_s2`, the 50% model, as `jam_map_50pct.*` and `drive_trips_50pct*` in her notes folder.

### Review 14 (Dec 23, `review-14`, `plan/independent-review-14.md`): what was done

**Where the backlog sits** (2,299 not inserted on `r13_sbprot`):

| Area | Not inserted | Share |
|---|---|---|
| Elbow / Sifton / Riverdale | 1,567 | 68% |
| Macleod SB into Southland | 594 | 26% |
| Macleod & 39 Ave | 120 | 5% |

**With the demand helper:**
- **Item 1, Elbow:**
  - aerial: the loop's lanes are wired backwards, Sifton EB is 2 lanes and Elbow SB at Sifton is 2;
  - demand: 371/h detour 6.3 km via Lansdowne, 413/h are born on a 2.4 m link, Sifton EB gets 0 of about 480;
  - target: the ELBOW4 A direction split needs settling.
- **Item 2, Southland:**
  - turns are planned at 3,841/h against 1,739 counted, and the SB left at 483 against 102;
  - Macleod NB and Southland EB each have one through lane too many at the bar.
- **Item 4, OD pool rules:** drop routes over 1.8× the straight-line distance, give ramp `9608497` a target, cap local sources.

**Done on main:**
- **Item 3 (part):**
  - the "plaza" legs at Macleod & 39 Ave are driveway mouths, so `AERIAL_REMOVE` drops them and the hand plan loses that phase;
  - 39 Ave SE SB at 42 Ave is now `rs|l`.
  - Score (`r14_net`, 3 seeds): 48% GEH<5 (45–51), 72% GEH<10, 2,283 not inserted. That's neutral against 50% (49–51), within seed noise. Kept, because both match the photos.
- **Not yet done, item 3:** the LRT and freight crossing on 39 Ave SE, 88–107 m east of Macleod, isn't in the network. The plan sends 555/h over it against a count of 204, and only 63 down the 42 Ave slip against 427. The fix needs a signal that closes the road part of the time, plus a matching router penalty.
- **Item 5, outputs:** `experiment.py --diag`. Seed 1 writes:
  - `tripinfo.xml`, unfinished trips included;
  - `lanes15.xml`, 15-minute lane data;
  - `vehroutes.xml.gz`, with edge exit times, so turn counts come from routes.

  SUMO 1.29 wrote nothing for an `edgeRelations` element, and the docs don't list a turn output.

### Review 15 (Dec 23, `review-15`, `plan/independent-review-15.md`): what was done

Review 15 is the first lane-level review, built from `--diag` on `r14_net_s1`.

**Applied:**

- **Macleod & 4 St / 56 Ave SW:** deleted the unsignalled left across Macleod (`460544428`→`460544427`) and its U-turn back to SB (`→201498656`). They carried 253–304/h against a count of 11, and shut 2 of 3 NB lanes from 16:15.
- **Macleod & 71 Ave:** slip `235371190` is now right turn only, and its own 32 s phase is gone. 323 of its 335/h were NB through traffic using it as a fourth lane. The new hand plan runs Macleod both ways, then the 71 Ave pair.
- **42 Ave WB at Macleod:** `127619001#3` now has 3 lanes. The kerb lane goes to the slip, and two lanes go to the bar (middle through, median left).

**Scores** (3 seeds, GEH<5 audited):

| Variant | GEH<5 | GEH<10 | Not inserted |
|---|---|---|---|
| `r15_net`, with the review's 39 Ave NB lag | 47% (44–51) | 72% | 2,338 |
| **`r15_nolag`**, NB left back on yield | **50% (47–53)** | **73%** | **2,268** |

- **What `r15_net` showed:** NB MACLEOD14 N, 13 N, 12 N and 58AVS2A/2B A all pass (GEH 0–2), so the 4 St fix works. But the lag took 18 s from SB through, and all five SB Macleod sites lost about 100/h.
- **Correction (review 16):**
  - The lag's cost rests mostly on seed 1; in seeds 2–3 it cost SB only about 10/h.
  - 2,268 not inserted is within noise of earlier runs, not a clear "lowest".
  - The NB pass list is the seed mean, not every seed.
  - **New regression:** MACLEOD13A N went from passing in 3/3 seeds to failing in 3/3 (1,794 against 1,561). The 363/h that the demand planned through the deleted 4 St left now turn left at 53 Ave. The deletion is right for the PM model (OSM: no left Mon–Fri 15:30–18:00). The demand needs refitting.
  - A 5-seed rerun is pending; see review 16.
- **Adopted:** `r15_nolag`. It keeps the NB gains and puts SB back. MACLEOD12 N passes without the lag (GEH 2.0).
- **Not done yet:**
  - item 4: size arrows from max(plan, count); 58 Ave lead–lag;
  - the drive-it and jam-map readers for tripinfo and unfinished trips;
  - the dead phases at Macleod & 61 Ave and Blackfoot & 58 Ave, and Heritage EB.
- **Still failing:** MACLEOD16 S (1,157 against 2,290) and MACLEOD17 S. These are the Southland SB queue, which the helper is working on.

### Review 16 (Dec 23, `review-16`, `plan/independent-review-16.md`): what was done

- **Seed rule, now in `experiment.py`:**
  - Each run also prints sites passing in every seed, GEH<5 on the seed-mean flow, and mean GEH.
  - With 2+ variants it prints each variant's per-seed difference from the first.
  - A variant is "better" only if every seed moves the same way and the mean is at least ±4 points. Otherwise it is neutral, and the decision goes to the target sites.
- **39 Ave NB lag, rerun on 5 seeds with `--diag`:**

  | Variant | GEH<5 | GEH<10 | Not inserted | Sites passing in every seed | Mean GEH |
  |---|---|---|---|---|---|
  | `r16_nolag` | 50% (47–53) | 73% | 2,268 | 33/73 | 8.88 |
  | `r16_lag` | 49% (44–52) | 72% | 2,253 | 31/73 | 9.01 |

  - The lag's per-seed differences are −7, −5, +4, −1, +1, so it is neutral on the score.
  - On the target sites: the lag's target, MACLEOD12 N, passes in 5/5 seeds either way. With the lag, SB loses 55–90/h at MACLEOD12–15 S, and those sites pass in fewer seeds (12 S 4/5, 13 S 4/5, 13A S 4/5, 15 S 2/5, against 5/5, 5/5, 5/5, 4/5 without).
  - No-lag stays. The headline is now 5 seeds: 50% (47–53), 73%.
- **`scripts/rebuild.py`:**
  - It hard-stops on any missing or changed input (OSM, `speeds.geojson`, `tmc.json`), on any `!` line from the build, on duarouter dropping vehicles, and on SUMO signal conflicts.
  - It reports the repair share and checks output hashes. Hashes skip SUMO's dated header comment.
  - `data/inputs.lock.json` pins the inputs by hash. Overpass can't re-serve an old map, so keep the locked OSM file.
  - Run twice from the current inputs, it reproduced byte for byte.
  - Repair changes 23,817 of 115,471 vehicles (20.6%), confirming review 16. The fix is a refit on the current network, which is with the demand helper.
- **For the helper:**
  - the refit;
  - MACLEOD13A N, which needs the 363/h moved by the 4 St deletion (OSM bans that left Mon–Fri 15:30–18:00);
  - 42 Ave EB, where the Macleod SB left at 42 Ave (count 296) should be a turn target.

### Review 17 (Dec 23, `review-17`, `plan/independent-review-17.md`): what was done

**Applied:**

- **`AERIAL_LENGTHS`:** 25 Glenmore weave and merge pieces get their painted length as a driving length (WB weave 144→222 m, loop weave 116→152, EB Macleod merge 84→143, and so on). Shapes, ids and wiring are unchanged, and the demand re-routes the same as before.
- **BLACKF5 B** moved from `495775863`, the piece after the Glenmore WB ramp has taken its cars, to `453229261`, the piece before the ramp.
- **`--diag`** now also writes:
  - `ed15.xml`, always;
  - FCD at 2%;
  - `sumo.log` (warnings on, so moved-on cars are on record);
  - the net hash in `run.json`;
  - four numbers on what the score hides.

**Score** (`r17_len`, 5 seeds):

| Variant | GEH<5 | GEH<10 | Not inserted | Sites passing in every seed | Mean GEH |
|---|---|---|---|---|---|
| `r17_len` | 51% (48–52) | 72% | 2,256 | 34/73 | 8.46 |
| `r16_nolag` | 50% | — | — | 33/73 | 8.88 |

Neutral by the rule, as the review predicted; kept as the base for the refit.

**What the score hides** (seed 1):

| Measure | Cars |
|---|---|
| Never got in | 2,256 |
| Waited over 5 min to get in | 1,015 (longest 91 min) |
| Still driving after 20 min at 17:00 | 413 |
| Moved on by the model | 192 |

**With the demand helper:**
- the way-out rule (`480642837`, HERITAGE5 A);
- ramp `4814000` as an upper limit, not a target;
- the Elbow N entrance, which feeds the plan at 21 sites.

**In progress:** the honest pictures (review 17 section 4), with a visuals helper.
- **Honest pictures (review 17 section 4), done.** `scripts/run_reader.py` is a shared reader for tripinfo, the route file, vehroutes and `sumo.log`.
  - **Check:** never-in cars equal `waiting` in stats.xml. The spec's `loaded − inserted` is always 32 high, because `loaded` counts cars read ahead with departures after 5:00.
  - **Jam map:**
    - waiting badges at entrances, with entrances within 400 m merged;
    - waiting totals in the headline and in each panel title;
    - starved roads drawn dashed grey;
    - triangles where cars were moved on;
    - count dots on the 4–5 pm panels only;
    - a plain-language footer.
  - **Drive-it page:**
    - every sampled car is kept, including those still driving;
    - times are door to door, with the wait to get in shown in red;
    - stops are red dots;
    - new cards for the unluckiest trip and for one car still waiting.
  - Made from `r17_len_s1`.
- **Street maps behind the pictures (Jaime, Dec 23):** "you can't see the surrounding roads anymore."
  - **Drive-it page:** the basemap is now Esri World Street Map, with every street named and no key, so it loads even when the file is opened on a phone. The page also has big labels for Macleod, Blackfoot, Glenmore, Elbow and Heritage, drawn under the trip lines. CARTO was tried first and dropped: its tiles now show an "API key required" watermark.
  - **Jam map:** a faint grey copy of the same street map sits behind the roads. It's cached in `runs/basemap_z14.png`, and the image is drawn without it when offline. Elbow Dr has a label, and the footer credits the map.
- **Count-site patterns (Jaime, Dec 23):** `scripts/site_table.py` gives one row per site, with its class, plan against count against sim, runs passed, never-in, distance to the nearest signal and cause. The write-up is in `plan/site-patterns.md`.
  - 34 of 36 misses are under the count, and only 2 are over.
  - 17 misses come from the demand itself, and the sim matches the plan at every one of them. 8 of these are on Blackfoot.
  - 11 are held out by the entrance backlog, mostly Elbow N.
  - 6 lose cars in a queue on the way.
  - Distance to a signal shows no clear pattern.
- **Progress page:** https://jaimewongly.github.io/calgary-traffic/model/, built by `scripts/build_viewer.py <run>`. It holds the jam GIF, the drive-it page, the score history, the patterns chart and a plain-language log. Pages was already serving `/docs` from main.
- **History rewrite (Dec 23; Jaime's yes in chat):** `git filter-repo --replace-text` replaced the Windows user folder in path strings (`Users\<name>\` and `Users/<name>/`) with `USER`. 5 commits contained it.
  - Force-pushed main and review-12 to review-17. review-16 and -17 changed only because they descend from rewritten commits.
  - Authors are unchanged.
  - A fresh mirror clone shows 0 matches on all 20 refs.
  - Backup: a bundle of the pre-rewrite repo, kept locally outside the repo.
  - The local main and review branches were reset to the new history. The finished `demand-uncounted` worktree and branch were removed.
  - The active demand helper's branch still has the old commits. Bring its work over as a diff, never as a merge.

### Demand helper: Elbow / Sifton / Southland refit (reviews 12-17), branch `worktree-agent-a18089ef3f4ef3416`

- **Network:** this branch's net = main 83f0d3f + review-14 Elbow/Southland lane and connection fixes in `build_network.py` (AERIAL_LANES / AERIAL_NUMLANES / AERIAL_CONS additions). Not yet with main's AERIAL_LENGTHS or the BLACKF5 B move.
- **Fit on the current net (review 16 item 1):** demand built by routeSampler on this net. `duarouter --repair` changes 0 of 109,107 vehicles (0.00%).
- **All new `build_demand.py` behaviour is opt-in.** Final flags: `--od-pool --entrance-targets --two-pass --seed 43 --counted-side-streets --no-short-starts --no-cut-through --review14-targets --od-sanity --start-cap 60 --wayout-own-edges --ramp-upper-limits`. Committed as `sim/macleod/variants/demand_r17e_fix43.rou.xml` and `timings_r17e_fix43.add.xml`.
- **5 seeds, 2 h, scored 4-5 pm:**

  | Variant | GEH<5 | GEH<10 | Stuck | Not inserted | Every seed | Seed-mean flow | Mean GEH |
  |---|---|---|---|---|---|---|---|
  | `r16e_base` (main demand repaired onto this net) | 40% (37-42) | 69% | 421 | 1,627 | 22/73 | 44% | 10.14 |
  | `r16e_fix43` (review-16 flags) | 45% (42-47) | 60% | 713 | 1,130 | 28/73 | 45% | 9.85 |
  | `r17e_fix42` (+ review-17 flags, sampler seed 42) | 45% (44-48) | 68% | 522 | 2,487 | 27/73 | 45% | 10.49 |
  | **`r17e_fix43`** (+ review-17 flags, sampler seed 43) | **59% (56-63)** | **79%** | **212** | **661** | **40/73** | **58%** | **6.37** |

  - `r17e_fix43` vs `r17e_fix42` per seed: +10, +15, +19, +10, +14. Same flags, different sampler seed: build-seed noise is as large as any fix.
  - Not inserted for `r17e_fix43`: Elbow 1, Southland 0, Macleod & 39 Ave 4, other 656 (Heritage W entrance `-480642837` 326, ramp `1570331000` 290).
- **Blackfoot under-delivery (plan vs count):** candidates are not missing (3,800-8,300 candidate routes through each SB site). The SB chain counts need ~800/h joining from Glenmore between BLACKF7 B (2,503) and BLACKF6 B (2,921) while 378 leave; the plan has almost no Glenmore-to-Blackfoot-SB routes. BLACKF5 B is still on `495775863` on this branch. `--expressway-caps` (trunk lane capacity on unsignalised 70+ km/h secondary pieces) did not raise the Blackfoot plan, so it stays opt-in and unused.

### r18: pushier drivers (Jaime: "drivers can be kind of pushy and impatient"), Dec 23

- **Change:** vType `lcAssertive` 1.5 → 2.5 and `impatience` 0 → 0.5. 5 seeds, 2 h, on main's demand and network.
- **Result:**

  | Variant | GEH<5 | GEH<10 | Stuck | Not inserted | Every seed | Seed-mean | Mean GEH |
  |---|---|---|---|---|---|---|---|
  | r18_base | 51% (48–52) | 72% | 202 | 2,256 | 34/73 | 37/73 | 8.46 |
  | r18_pushy | 54% (52–58) | 73% | 163 | 2,104 | 38/73 | 39/73 | 8.06 |

- **By the seed rule:** per seed +0, +5, +0, +5 and +5 (mean +3.3), so neutral on the score.
- **Adopted anyway:**
  - no seed got worse;
  - stuck cars fell 19% and not-inserted fell 7%, which is the target the change was aimed at (wrong-lane and yield teleports);
  - it matches local driver behaviour.
- **r19 is stacked on top:** late merge (`lcStrategic` 0.3) and early-red running (`jmDriveAfterRedTime` 0.5), with `--diag`.

### r19: late merging and early-red running, on top of the r18 pushier drivers (Jaime's answers), Dec 23

| Variant | GEH<5 | GEH<10 | Stuck | Not inserted | Every seed | Seed-mean | Mean GEH |
|---|---|---|---|---|---|---|---|
| r19_pushy | 54% (52–58) | 73% | 163 | 2,104 | 38/73 | 39/73 | 8.06 |
| r19_late (`lcStrategic` 0.3) | 58% (56–59) | 74% | 174 | 1,888 | 38/73 | 43/73 | 7.72 |
| r19_red (`jmDriveAfterRedTime` 0.5) | 53% (49–56) | 71% | 172 | 2,133 | 35/73 | 37/73 | 8.31 |

- **Late merge.**
  - Per seed: +7, +1, +5, +0 and +5 (mean +3.8). Neutral by the rule, but no seed got worse, and not-inserted fell 10%.
  - **Adopted** into `DRIVER_VTYPE`.
  - It doesn't produce zipper merging: at the Glenmore EB Macleod on-ramp the ramp lane is 3.2% → 3.0% occupied. A real zipper would need zipper nodes.
- **Early-red running.**
  - Per seed: +4, −5, −1, −4 and +0. It also raised emergency braking in seed 1 from 18 to 401.
  - **Rejected.**
- **Collisions in seed 1 went up with the pushier drivers:** 33 in r19_pushy, against 18 in r17_len.
- **Review 18 actions, all on main:**
  - `DRIVER_VTYPE` is now the one source of driver settings, and `rebuild.py` writes it into the repaired demand.
  - The 75 Ave SW frontage-road junction 172682787 is joined to the Macleod signal.
  - The 39 Ave SE service stubs 1450412543/1450412564 are removed.
  - Repair share after the rebuild: 21.8%.
  - The A/B is r20.

### r20: the review 18 crash fix, and a test without the stuck-car shortcut, Dec 23

| Variant | GEH<5 | GEH<10 | Stuck | Not inserted | Every seed | Collisions (seeds 1–5) |
|---|---|---|---|---|---|---|
| r20_oldnet (r19 network, late-merge drivers) | 58% (56–59) | 74% | 174 | 1,888 | 38/73 | 35, 31, 37, 31, 33 |
| r20_fix (75 Ave join + 39 Ave stubs) | 51% (48–53) | 72% | 324 | 1,925 | 34/73 | 33, 35, 26, 36, 26 |
| r20_noblock (`--ignore-junction-blocker -1`) | 19% (16–22) | 25% | 2,212 | 11,012 | 11/73 | 4, 5, 8, 10, 4 |

- **r20_fix is worse:** −8, −8, −7, −4 and −8 per seed.
- **Review 19 found the cause.** The 75 Ave join left out node 13151619503, 1.8 m away, so 75 Ave looped through two stop lines. MACLEOD15 S fell from 2,728 to 1,592. Its collision gains were real: 75 Ave 5 → 0, and 39 Ave 14 → 5.
- **Without the stuck-car shortcut the model gridlocks**, so `--ignore-junction-blocker 20` stays.
- **r21:**
  - the join now includes 13151619503;
  - Elbow NB at 50 Ave: the median lane now also feeds a through lane (`460544449#8` lanes (0,0),(1,1),(1,2); review 19 finding 4);
  - `rebuild.py` now drops edges the new network lost (`172500720#6`, 224 routes) before `--repair`, instead of stopping;
  - `timings_estimated.add.xml` is committed with its lock hash (review 19).

### r21–r22: the 75 Ave join, take 2 and take 3, Dec 23

- **r21:** the join with 13151619503 added.
  - 50% against 58%, per seed −7, −7, −7, −11 and −10.
  - MACLEOD15 S fell from 2,728 to 1,299, MACLEOD14 S from 2,379 to 1,588, MACLEOD13A S from 2,131 to 1,605.
  - Review 20: a fifth node, the signalled crosswalk 11800010708, was still outside the join. My note blaming the 118 → 100 s green was wrong: 100 s is about 3,600 cars/h against 2,885 counted.
- **Lock discipline (review 20):** `--update-lock` had pinned the broken network at 2d6d709 and 03b9c34. From now on, A/B rebuilds restore the lock straight away, and the lock and signal file are committed only with an adopted network.
- **r22:** no 75 Ave join, with the 39 Ave stubs removed and the Elbow 50 Ave lane fix.
  - 59% (58–60), 74% GEH<10, not-inserted 1,871, stuck 155, passing every seed 42/73 (was 38), mean GEH 7.63.
  - Per seed +1, +3, +1, +0 and +0: neutral.
  - Collisions fell from 31–37 to 21–26 per run. On 39 Ave in seed 1 they went from 14 to 8.
  - The Elbow lane fix landed but did nothing for its target: ELBOW5 A 974 → 971 against 1,162.
- **r23:** the five-node join against r22, one change.
- **`rebuild.py` (36ae0c8):**
  - stops on nodes reached only by sub-5 m pieces from one signal (12202869616, 58 Ave & 1A St, allowlisted);
  - stops if a route's first or last edge vanishes.
- **The driver package against r17_len (review 20):** r18 + r19 together come out +7, +7, +5, +5 and +11 per seed, so the package passes the seed rule.
- **r23 result:** the five-node 75 Ave join.
  - 59% (58–60), 74% GEH<10, not-inserted 1,856, 42/73 passing every seed.
  - Per seed −1, −1, +1, +1 and +0: neutral.
  - Collisions fell from 21–26 to 16–22 per run, its target. MACLEOD13–15 S pass all 5 seeds; MACLEOD15 S is 2,733.
  - **Adopted**, with its lock and signal file. Rebuilt net hash c9a7f27f78c2, the same as the tested arm.
  - From the r19 net, the crash fixes together took collisions from 31–37 to 16–22 per run with the score unchanged.
- **Adopted headline: 59% GEH<5 (5-seed mean of r23_join5).**

### Review 21 (public pages and pictures), Dec 23

- **Pages and pictures:** findings 1–6 and the root-page title, link and legend are with a visuals helper.
- **Y = 2.19 at 75 Ave checked.**
  - The critical ratio used each lane's whole flow in every phase where any of its moves was green. Macleod's kerb lane (1,074/h through) was counted again in the two frontage-road phases: 0.77 + 0.77 + 0.60 + 0.06.
  - `estimate_timings.py --phase-flow` counts only the moves each phase serves. Y there becomes 0.80, and 9 → 5 signals are flagged over capacity.
  - Greens change at only one signal, 3454574663 (111 → 104 s), because the cycles are set by the green wave (150 s) and the 75 Ave side greens are minimum greens.
  - Kept opt-in: it's correct, but it barely changes the plans.
  - `DEBUG_TLS=<id>` prints a signal's per-link flows.
- **75 Ave side legs:** 39 s of the cycle for about 100 cars/h comes from the four-phase plan's minimum greens. Merging the frontage-road phase into the 75 Ave phase would give Macleod about 14 s more. Not done: Macleod there already passes 5/5.

### r24: `departLane="best"` for every car (review 22, finding 3), Dec 23

- **r24_best against r24_base** (= r23_join5): 62% (62–63) against 59%, GEH<10 78% against 74%, every seed 44 against 42/73, stuck 112 against 163.
  - Per seed +3, +5, +1, +4 and +3 (mean +3.3): neutral by the rule, though all five moved up.
- **Target:** wrong-lane teleports in seed 1 fell from 43 to 17. Elbow N waiting fell from 1,309 to 969, and the 2.4 m link `39596528#0` from 251 to 0.
- **The catch:** not-inserted rose from 1,856 to 2,096. The Glenmore east entrance `217100822` went from 0 to 717 waiting, because "best" puts every car on one lane, as the review warned for freeway entries.
- **r25:** "best" except where a route starts on a motorway or trunk edge (77,341 best, 38,130 free).

### r25: `departLane="best"` except where a route starts on a motorway or trunk edge — adopted, Dec 23

- **r25_bestlocal against r25_base:** 63% (62–64) against 59%, GEH<10 77% against 74%, not-inserted 1,405 against 1,856, stuck 109 against 163, every seed 45 against 42/73, mean GEH 7.17 against 7.74.
- **Per seed** +4, +5, +1, +5 and +4 (mean +4.1): **better** by the rule.
- Wrong-lane teleports in seed 1: 43 → 21. Collisions 17–24 per run.
- `best_lanes()` lives in `rebuild.py`, and `build_demand.py` uses the same function. The rebuilt demand matches the tested file, apart from SUMO's dated header.
- **Headline: 63% GEH<5.**

### Review 25: pipeline changes, Dec 23

- **Hashes:** `rebuild.sha()` now hashes from the root element with CRLF turned to LF, so the same build gets the same hash in any folder. The lock was rewritten in this form.
- **`rebuild.py --check`** compares the inputs and the built files with the lock, without building anything.
- **`best_lanes()`** now covers `<flow>` (the helper's e901da8) and stops on any unmatched free element.
- **`experiment.py`:**
  - each arm's net, routes and signals are frozen to `runs/frozen/<hash>` and run from there;
  - the hashes and the departLane mix go into `run.json` and the results note;
  - `--seed-from` is added.
- **Decision rule, adopted before r26 was read:** the review 25 rule is printed alongside the old one. "Better" means GEH<5 up 2.5 or more, or mean GEH down 0.22 or more with GEH<5 not down. Guards: at most one seed lower, not-inserted up by no more than 150, no site going from 5/5 to 0/5, and no failed seed.
- **Pins:** `eclipse-sumo==1.29.0` and `sumolib==1.29.0`.
- **Committed inputs:** `sim/macleod/macleod.osm.xml` (ODbL) and `data/raw/speeds.geojson` (City OGL), with Jaime's OK. `data/raw/tmc.json` (CalTRACS) stays out, because the site states no licence.

### r26: review 23 network arms, each alone against the r25 base, Dec 23

- **Free check:** r26_base repeats r25_bestlocal to the digit (63.0, 61.6–64.4, 56,637 trips, 109 stuck, 1,405 not inserted).

| Arm | GEH<5 | per seed | mean GEH | every seed | target |
|---|---|---|---|---|---|
| base | 63% | | 7.17 | 45/73 | |
| elbow49 | 65% (64–66) | +1, +3, +3, +0, +3 | 7.01 | 47/73 | ELBOW5 A 978 → 1,092 (0 → 5/5), ELBOW4 B 1 → 5/5 |
| sfdrive | 63% | +0, +0, +0, −1, +1 | 7.12 | 45/73 | SOUTHL7 A 748 → 789; SOUTHL8 B unchanged at 611 (a demand problem) |
| circles | 63% | +0, −1, +1, +0, +1 | 7.05 | 45/73 | collisions in seed 1: 17 → 25 |
| tagged | 63% | +1, −1, +0, −1, +0 | 7.18 | 44/73 | BLACKF7 A 850 → 857 |

- **elbow49 adopted.** It's neutral on the score by both rules, but it clearly hits its target. No site goes from 5/5 to 0/5 (MACLEOD13A N goes 1 → 0, a coin flip).
  - Collisions 20 → 23 a run. Seed 1's extra crashes are at the known 39 Ave spot (12 → 15) and 4 on a Glenmore SW on-ramp.
  - The demand and signal files are unchanged by it.
  - **Headline: 65% (64–66).**
- **The other three** stay as switches. sfdrive and tagged match OSM and are neutral; circles adds collisions.

### r27: review 24 arms against r26_elbow49 (rerun after the stderr fix), Dec 23

- r27_base repeats r26_elbow49 to the digit.

| Arm | GEH<5 | per seed | mean GEH | not-in | target |
|---|---|---|---|---|---|
| base | 65% | | 7.01 | 1,387 | |
| bestneed ("best" only where a lane dead-ends) | 66% | +1, +1, +1, +0, +0 | 7.09 | 1,307 | 58 Ave WB double-left wait in seed 1: 9.2 → 6.1 veh-h |
| elbowsouth (48/33/57) | 65% | +0, −1, +0, +1, +0 | 7.13 | 1,445 | ELBOW4 B 958 → 957: no gain. **Dropped** |
| 42lead (WB lead 26 s at Macleod & 42 Ave) | 67% (66–67) | +1, +1, +3, +1, +1 | 6.87 | 1,363 | WB served 336 → 434/h; 42AVS2 B 1,030 → 1,113 (count 1,087); 42AVS2A B 849 → 932 (904); MACLEOD13A N 0 → 5/5; EB wait 0.6 → 0.9 veh-h |
| both (elbowsouth + 42lead) | 66% | +3, −1, +1, +1, +1 | 7.01 | 1,463 | no better than 42lead alone |

- **42lead** is neutral by both rules, but every seed is up and it hits its target.
  - It's now `LEAD_SPLITS` in `estimate_timings.py`. Only the left becomes protected; SUMO flagged the tested file's two 'G' links into one lane as unsafe, so that merge stays 'g'.
  - Because the built file differs from the tested one by that one letter, it's confirmed on fresh seeds 6–10 (r28) before it's committed.
- **bestneed** is tested on top of 42lead in r28.

### r28: confirm on fresh seeds 6–10, Dec 23–24

- **r28_base** (r26_elbow49 on seeds 6–10): 65% (64–66), mean GEH 7.08. The 65% holds on fresh seeds.
- **r28_lead** (`LEAD_SPLITS`, only the left protected): 67% (66–67), mean GEH 6.97.
  - Per seed +0, +0, +3, +1 and +3, never lower. Neutral by both rules.
  - **Target hit:** 42AVS2 B 1,032 → 1,114 (count 1,122) and 42AVS2A B 848 → 931 (935). MACLEOD13 S and 13A S hold.
  - The sites that changed are all near the line: MACLEOD13A N 1 → 5/5 (GEH 5.2 → 4.3), MACLEOD17 N (unstable), and BLACKF7 B 1 → 0/5 (GEH 5.9 → 6.1).
  - **Adopted, described as "target hit, neutral on score."** Headline on fresh seeds: 67% (66–67).
- **r28_lead_bestneed** (lead + `departLane="best"` only where a start lane dead-ends): 66% (63–67).
  - Per seed against base −3, +0, +3, +1 and +1 (mean +0.5), below lead alone (+1.4). Not-in −103.
  - **Not adopted:** it adds nothing to the score on top of lead, and one seed is −3. r25's rule stays as it is.

### r29: review 32's three arms, seeds 1–5, Dec 24

Against r29_base (main as adopted, r28_lead on seeds 1–5: 66%, mean GEH 6.90). All three are neutral by both rules. Flows are 4–5 pm, 5-seed means.

| Arm | GEH<5 | per seed | mean GEH | not-in | target |
|---|---|---|---|---|---|
| spui (both ramp lefts in one phase) | 66% | +0, +0, +0, +0, −3 | 6.88 | +8 | EB ramp left 800 → 883/h (plan 894); WB left 647 → 658; ramp-left wait 1.4 → 1.0 veh-h; collisions 18 → 21 |
| noloop (drop routes through both ramp lefts) | 64% | −1, −3, +1, −4, −3 | 7.05 | −24 | WB left 647 → 550 |
| 42lag (NB lag 14 → 6 s, shared 14 → 22 s) | 66% | +0, −1, +1, +0, +0 | 6.98 | +24 | 42 Ave EB 124 → 126/h, wait 1.0 → 0.9 veh-h: no gain. **Dropped** |

- **spui hits its target**, but main's demand doesn't load the WB ramp (+11 cars).
  - MACLEOD13A N 5 → 1/5 is a masked site uncovered (review 34): it passed only because the EB ramp left was starved.
  - **Not adopted yet.** It needs a run on the jammed helper build (arm0_base_s43), and the signal has to come from `estimate_timings.py`, not a hand-edited file.
- **noloop is superseded.** Review 34 traced the loop to `duarouter --repair`: 16 fitted flows go 458089290#0 → 314490064#0 over a connection the network lacks. Deleting those cars only removes counts some sites rely on.
  - It's replaced by **r30_reroute**, which keeps the 626 vehicles on the Glenmore mainline. Targets, set before the run: GLENMORE7 B moves toward its count, BLACKF3 B stays unchanged, and 464635539 drops about 131/h.
- **Next: r30_wbramp** (review 33). Two network changes:
  - the third lane on the Glenmore WB off-ramp opens from the side road;
  - 30 m more of two lanes, behind the switch `REVIEW23_ARMS=wbramp`.
  
  Targets, set before the run: GLENMORE8 B, the right-turn time from 40253559 to 40253562, and speed on 40253559.

### r30_wbramp, seeds 1–5, Dec 24

- **67% (66–68)**, per seed +1, +0, +0, +3, +0 against r29_base, mean GEH 6.91 (+0.01), not-in +17. Neutral by both rules.
- **Local targets hit:**
  - waiting on `464635546#0` fell from 2,049 to 19 s, and on `40253559` from 889 to 0 s;
  - speed on `40253559` rose from 39 to 46 km/h;
  - the right turn (`40253562`) holds at 662/h, with no blocking.
- **Count target not moved:** GLENMORE8 B 4,636 → 4,653 (count 5,119). On main's demand the ramp isn't what holds that site back.
- **Sites that changed:** only MACLEOD17 N (unstable), MACLEOD17 S 0 → 1/5, and ELBOW4 B 5 → 4/5 (flow the same).
- **Verdict: a photo-matched geometry fix,** neutral on the score, that takes away the storage limit behind the demand lottery. It's a candidate for adoption together with r30_reroute, to be confirmed on seeds 6–10 against r28_lead once both are in the build pipeline.

### r30_reroute, seeds 1–5, Dec 24

- **65% (64–67)**, per seed −1, +0, +0, −1, −3 against r29_base, mean GEH 6.93 (+0.06), not-in +40. Neutral by both rules.
- **Targets missed** (set before the run):
  - GLENMORE7 B 3,315 → 3,312 (no change);
  - BLACKF3 B GEH 2.6 → 3.3 (meant to stay unchanged);
  - GLENMORE8 B planned 4,917 → 4,785, GEH 6.9 → 8.2.
- **Why (corrected after review 35):** my first reading, "a U-turn back east", was wrong.
  - `314490064#0` and the flows' last edge `53655597` both run **west**. `53655597` is a one-lane edge that ends at the model boundary beside the Glenmore WB mainline exit `276917739`.
  - So these are westbound through trips on a false path: off at Macleod, back on at once.
  - The arm kept the last edge `53655597`, which can only be reached through that ramp. So the shortest path sent 72/h off Blackfoot at 42 Ave and 59/h off Glenmore at Centre St, and none passed GLENMORE7 B.
- **Not adopted.**
  - The true mainline arm is **r32_mainline**: the 589 loop vehicles stay on Glenmore, `48238002` → `1389218070` → `276917739`.
  - Targets, set before the run: GLENMORE7 B GEH 4.6 → about 2.4, GLENMORE8 B unchanged, and `464635539` down about 131/h.
  - For the demand fit: don't end trips on `53655597` from upstream of the Macleod exit.

### r31_wbramp: confirmed on fresh seeds 6–10, Dec 24. **Adopted**

- **Built through `rebuild.py`** with the switch on. Net `a77fec19351d`, demand `2343cf019220`, signals unchanged (`f18d5ab416eb`).
  - The build needed rebuild.py's new split-edge gap fill (6a4fce8). The honest repair share is now 10.1%; the old 21.8% counted split-edge fills as repairs.
- **Score:** 66% (66–67) against r28_lead's 67% (66–67). Per seed +0, +1, −1, −1, +0; mean GEH 7.00 (+0.03); not-in +8. Neutral by both rules. The only site that changed is MACLEOD17 N (unstable in the reference).
- **Targets hit:**
  - waiting on `464635546#0` 1,774 → 4 s, and on `40253559` 673 → 0 s;
  - speed on `40253559` 41 → 46 km/h;
  - the right turn holds at 664/h.
- **Adopted** as a photo-matched geometry fix with no site lost. The headline stays 67% on seeds 6–10 until the pages are rebuilt from a run of this model.
- **Still to do (review 35):** spui and wbramp together, on the jammed helper build, before spui is adopted.

### Demand helper: review 28 arm under review 31's ramp guard, Dec 24 (branch commit 529cf9e, not merged)

- **Stage 1** (9 sampler builds per arm, guard on in both, 1 SUMO seed, verdict on the 70 shared sites; report format written before scoring):
  - the arm passed 35–46 (median 40), and none of its builds jammed;
  - the baseline passed 23–48, with 6 of 9 jammed (median of its 3 clean builds 37);
  - rank-sum 68.5 of 81 (bar 60): **better at stage 1**.
- **Stage 2:** the median build (`r28g_arm_s2`) was rebuilt as a package with its own signals on the uturn53 network.
  - It scored 68% (60–71), 44/73, mean GEH 6.26, **not-in 108**, against r28ref's 66% / 48 / 6.65 / 1,387. I checked these against the helper's log.
  - **Held by the guards:** 7 sites go from 5/5 to 0/5: MACLEOD12 S, MACLEOD14 S, MACLEOD15 N, ELBOW4 B, ELBOW6 B, GLENMORE8 A, SOUTHL5 B.
  - On the 70 shared sites it is level (per seed 0, +1, −9, +3, +1).
  - The same flows on main's signals score 53%, so the package's own signals are essential.
- **The jam isn't one movement.** Unguarded builds jam with the Macleod left anywhere between 773 and 925. The first slowdown in arm0_base_s43 is the Glenmore WB weave on `217651089`.
- **Side-exit rule** (from past `48238002`, ending on `53655597`): it touches 27–120 cars/h per build. It hasn't been run in a build yet.
- **Not adopted.** Next, find out why the 7 lost sites fall; all are now under their counts.

### r32_mainline, seeds 1–5, Dec 24

- **The arm:** the 589 loop vehicles kept on the Glenmore WB mainline (`48238002` → `1389218070` → `276917739`), on the pre-wbramp model, against r29_base.
- **Score:** 65% (64–67), per seed +1, −3, +0, −1, −3; mean GEH 6.82 (−0.07); not-in −4. Neutral by both rules.
- **Targets hit** (set before the run):
  - GLENMORE7 B 3,315 → 3,450, GEH 4.6 → 2.3;
  - GLENMORE8 B 4,636 → 4,660 (6.9 → 6.6);
  - BLACKF3 B 1,858 → 1,864 (2.6 → 2.5).
- **Sites that changed:** MACLEOD17 N (unstable) and MACLEOD13A N 5 → 2/5 (GEH 4.5 → 4.9), the masked site review 34 described.
- **Next step:** it's now a route rule in `rebuild.py` (trips past `48238002` ending on `53655597` get the mainline tail). With 16 flows rewritten, the signals re-estimate slightly at a few junctions, so it's being confirmed as built (r33, seeds 6–10, against r31_wbramp).

### r33_mainline: confirmed as built on seeds 6–10, Dec 24. **Adopted**

- **Built by `rebuild.py`** with the mainline route rule (16 flows). Demand `25248e45ca93`; signals re-estimated, `84041b0c1f95`, a few seconds' change at a few junctions; net `a77fec19351d`.
- **Against r31_wbramp:** 65% (64–66), per seed +0, −3, −1, −1, −3; **mean GEH 6.85 (−0.16)**; not-in −28. Neutral by both rules.
- **Targets hit:**
  - GLENMORE7 B 3,307 → 3,461, GEH 4.8 → 2.1;
  - GLENMORE8 B 4,625 → 4,655 (7.1 → 6.6);
  - BLACKF3 B 1,856 → 1,862 (2.7 → 2.5).
- **Sites that changed:** MACLEOD17 N (unstable) and MACLEOD13A N 5 → 0/5 (GEH 4.3 → 5.2).
  - MACLEOD13A N is the masked site of review 34: it is over its count and passed only while the EB ramp left was starved. It's logged as uncovered, not a regression.
- **Adopted:** the routes now match how drivers would actually go, and mean GEH is better. **The headline on seeds 6–10 is now 65% (64–66), mean GEH 6.85.** The pages get rebuilt from r33_mainline_s6.

### r34: the jammed helper build on main, main's signals against spui, seeds 1–5, Dec 24

- **The demand:** `arm0_base_s43`, re-routed onto main (wbramp and the mainline rule; 8 flows rewritten). It jams on its old network: 45%, not-in 2,147.
- **On main's signals:** 47% (44–49), mean GEH 8.14, not-in 1,487. The WB ramp left carries 722/h at 5 km/h, and the Glenmore WB weave `217651089` runs at 24 km/h. So wbramp alone doesn't clear this build.
- **spui** (signals `e132665d2e2a`): **52% (49–53)**, per seed **+5, +5, +4, +8, +5**, mean GEH 7.75 (−0.39), not-in −377.
  - Better by the old rule. Review 25 rule: held by one guard, HERITAGE4 B 5 → 0/5 (1,262 → 1,124 against 1,359).
- **Targets hit** (set before the run):
  - Glenmore east entrance GLENMORE10 B 4,140 → 4,521 (all of it);
  - WB ramp left 722 → 1,038/h;
  - `40253559` 11 → 46 km/h;
  - the weave 24 → 58 km/h;
  - GLENMORE8 B 4,378 → 5,137 (count 5,119).
- **Verdict:** spui is what keeps a heavy demand build from jamming at Glenmore.
  - It's now a rule in `estimate_timings.py` (`SPUI_OVERLAPS`), which reproduces the tested file byte for byte.
  - It's being confirmed on main's demand, seeds 6–10, against r33_mainline (r35).
  - HERITAGE4 B is to be checked in r35.

### r35_spui: confirmed as built on main's demand, seeds 6–10, Dec 24. **Adopted**

- **Signals** `e132665d2e2a`, made by `SPUI_OVERLAPS` in `estimate_timings.py`.
- **Against r33_mainline:** 65% (64–67), per seed −1, +1, +3, +0, +0; mean GEH 6.81 (−0.04); not-in −6. Neutral by both rules, no site lost.
  - HERITAGE4 B (the r34 guard) holds at 5/5, GEH 0.5.
  - Collisions over seeds 6–10: 85 → 66.
- **Targets:** on main's demand, the WB ramp left goes 531 → 544 and the EB left stays at 883, because main's demand doesn't load these ramps. Under the jammed build (r34) it's +5.8 in every seed and lets the Glenmore east entrance admit all 4,521.
- **Adopted** as what the interchange's lane geometry allows (aerial photo, review 33). It's insurance against the demand lottery, and it costs nothing on main's demand. The headline stays at 65% on seeds 6–10.

### r36_no38a, seeds 6–10, Dec 24. **Not adopted**

- **The arm:** the unsignalled left from 38A Ave SE onto Macleod SB is removed (`132954589#2` → `464665346#0`). 478 vehicles are re-routed through the 39 Ave SE signal, with the same route length; nothing else changes.
- **Score:** 65% (64–66) against r35_spui, per seed +0, +0, −3, +0, +0. Mean GEH 6.90 (+0.10), not-in +6. Neutral.
- **Collisions: 66 → 196** over the 5 seeds, and stuck 89 → 118.
  - The error logs put the growth on `-254096346#4`, the 39 Ave SE approach (8 → 32 logged).
  - That's where reviews 14 and 18 found cars crossing the red queue. The moved cars feed straight into it.
- **Verdict:** the turn is wrong on the ground, but removing it first needs the 39 Ave SE approach fixed (the older open item "39 Ave SE crashes"). The switch `no38a` stays, for testing together with that fix.

### r37: 39 Ave SE merge keep-clear, seeds 6–10, Dec 24. **keep39 adopted**

- **The fault:** at node `370406686`, Burnsland Rd's right turn merges onto a 12 m piece of 39 Ave SE inside the 39 Ave signal's queue. With keep-clear off (pass 3 turns it off at every unsignalled junction on a main road), cars entered with no room. They overlapped by about 7.4 m once every 150 s cycle.
- **keep39** (keep-clear back on at that one node; net `5139066d971a`, otherwise identical to the adopted net):
  - 65% (64–67) against r35_spui, per seed +3, −1, −3, +0, +1; mean GEH 6.79 (−0.01); not-in +26. Neutral, no site changed.
  - **Collisions 66 → 35** over the 5 seeds, and 8 → 0 on `-254096346#4`.
  - **Adopted.** Lock updated; the rebuilt net hash matches the tested file.
- **keep39 + no38a:** 65%, mean GEH 6.93 (+0.12), not-in +46, collisions 50. Fewer collisions than r35, but no better than keep39 alone, and mean GEH is worse. **no38a not adopted**; the switch stays.

### Demand helper: package with the thinning floor (review 36 item 2), Dec 24 (branch, not merged)

- **Changes:** `--protect-sites` (no thinning at audited site edges or their turns; the build stops if a site loses its last route), one ELBOW4 B target (1,105), an EB on-ramp target (577), and a 890/h cap on ramp `40253559`.
- **Packages:** sampler seed 5 only, each rebuilt on 07621b0 with its own signals and uturn53. Seeds 6–10, scored on `count_sites_r28.json`. I checked these figures against the log.

| Variant | GEH<5 | mean GEH | not-in | stuck | vs r33_mainline |
|---|---|---|---|---|---|
| r33_mainline (ref) | 66% (66–67) | 6.49 | 1,380 | 90 | |
| r36pkg (ramp capped) | 70% (67–73) | 5.11 | 346 | 154 | +4.1 per seed; held by guards (6 sites) |
| r36pkgc (ramp not capped) | **72% (70–73)** | 5.18 | 310 | 160 | +5.8, better by the old rule; held by guards (7 sites) |
| r36flows (pkg demand on main's signals) | 37% | 11.03 | 4,583 | 908 | worse |

- **The 6 sites** (5/5 → 0/5): ELBOW3 A, GLENMORE8 A, ELBOW4 B, HERITAGE4 B, 58AVS2A B, SOUTHL5 B.
- **MACLEOD14 S:** the shortfall is at entrances, not on the road. 239 trips start on Burnsland Rd SE (`32097096#0`, a dead-end map-edge source with no target) and none get in.
- **With r36pkgc's ramp at about 1,500/h and the left at about 910/h, nothing jams.** That's with its own signals, on one sampler seed.
- **Not adopted yet.** It needs:
  - a rebuild on main with spui and keep39;
  - caps on untargeted map-edge sources over 300/h;
  - at least 3 sampler seeds;
  - a look at the 6 guard sites.

### r38: the Elbow SB jug-handle loop (review 37 aerial check), seeds 6–10, Dec 24. **loopAB adopted**

- **Background:** the Elbow Dr SW north entrance (`465120934#0`) admitted 350 of 867 planned cars at 4–5 pm, with a 36 min mean wait. 727 of them go through the one-way loop to Lansdowne.
- **Review 37's photo:** the loop has two lanes. Its right lane is a give-way merge behind an island that cannot cross Elbow, and the crossing lane cannot turn right.
- **loopA** (false moves removed): 63% against r37_keep39's 65%, per seed −4, −1, +0, +0, −3; mean GEH 6.73 (−0.07). Neutral. ELBOW5 B goes 5 → 0/5 (GEH 4.4 → 5.6).
- **loopAB** (loopA plus two loop lanes, the left one for the crossing only):
  - **68% (66–70)**, per seed **+1, +3, +1, +5, +3**; **mean GEH 6.06 (−0.73)**; **not-in −636**. **Better by the review 25 rule**, the first arm to earn that.
  - The Elbow north entrance admits 701 against 350 (seed 6), with the mean wait 2,134 → 1,026 s.
  - **Sites gained:** GLENMORE8 B 0 → 5/5 (GEH 6.5 → 3.8), FAIRMOUNT2 A 0 → 4/5, 42AVS2A A 0 → 2/5, ELBOW3 B 0 → 1/5 (GEH 20.5 → 5.9), MACLEOD13A N 0 → 3/5.
  - **Sites lost:** MACLEOD15 N 5 → 3/5 (1,635 → 1,414, GEH 4.9). ELBOW4 B and SOUTHL7 A are 5 → 4/5, both on the line.
  - **Collisions:** 35 → 54, scattered (none in one place more than once).
- **Adopted** (net `2823f8db343a`, demand `6f2325b7aa0d`, signals `ab22e640ade4`; the rebuilt hashes match the tested files).
  - **Headline:** 68% (66–70) on seeds 6–10, mean GEH 6.06.
- **Caveat:** part of the gain at GLENMORE8 B comes from the 371/h Elbow-to-Glenmore-WB detour trips review 37 flagged. They now get in. That detour is the demand helper's arm C.

## Demand helper, review 37 package on fdf1c54: held

Tested on seeds 6–10 against main rebuilt at fdf1c54 (r37ref, 65%), on the helper's branch (not merged).
- **Source cap** (`--cap-sources 300`, map-edge sources with no target): works as a cap (no such source over 366/h after the build), but costs score: on sampler seed 5, 60% vs 67% with the ramp cap and 64% vs 67% without. Manchester Rd SE 4860535#0 still admits nobody at about 300–366/h, so a flat cap is the wrong tool; a target from a nearby count would be better.
- **Robustness across sampler seeds:**
  - no-cap s3 is the best package: 67%, +1.6 a seed, still held by guards (7 sites).
  - s5 is neutral or worse.
  - s2 gridlocks on Blackfoot, 39–42%.
  - The demands that scored 70–72% on 07621b0 score 67% on fdf1c54. The package does not hold up.
- **Ramp cap (890):** no-cap is as good or better on 2 of 3 paired seeds. The cap makes the planned 42 Ave left erratic (0 to 868). Recommendation: drop it and keep the left-turn guard.
- **Guard sites:**
  - short of demand in the plan: GLENMORE8 A, 58AVS2A B, SOUTHL5 B;
  - planned at the count but simulating short under the packages: ELBOW3 A, ELBOW4 B, HERITAGE4 B. Main simulates these three close to the count.
- **Arm C (the Elbow detour):** the 1.8× straight-line rule (`--od-sanity`) was already in every build and takes all 371/h of the 465120934#0 → 276917739 detour off. ELBOW5 B still simulates short (1,199–1,305 vs 1,568).
- **Verdict:** not adopted. All of this was measured before loopAB (2f01192), which changes the Elbow area most.
- **Bug found, fixed on main:** `lead_splits` cut the 26 s lead from a shared phase that one build had sized at 26 s, leaving a 0 s phase that SUMO rejects. The shared rest now keeps at least MIN_ARROW (6 s). Main's timings are unchanged (`--check` ok).

## MACLEOD15 N after loopAB: the Glenmore & Macleod northbound split

MACLEOD15 N fell from 1,635 to 1,414 (count 1,606) in r38. Tracing downstream on seed 6:
- **Where the queue starts:** at the Glenmore & Macleod SPUI. The northbound left lane (460544434#0 lane 3 → 314490064#0) overflows its pocket, and through lane 3 then stalls behind it (lane waits 2,196 s and 4,499 s on 464635537#2 lanes 3 and 4). The queue reaches the count site.
- **The count disagrees with the split.** CalTRACS count 8586 (2026-11-23), 4–5 pm, northbound approach, against the model (r37 / r38):

  | Movement | Count | Model |
  |---|---|---|
  | right (to the EB ramp 40253550) | 220 | 792 / 626 |
  | through | 878 | about 616 / 522 |
  | left | 294 | 252 / 204 |
  | approach total | 1,392 | about 1,350–1,450 |

  The total is right and the split is wrong.
- **Why:** `tmc_turns.py` writes the left and through targets, but drops south_right. That ramp leaves at node 485359375, upstream of the signal cluster, so the fit has no target on it and over-fills the ramp.
- **Next:** with the demand helper (item 7): match movements whose exit diverges just before the cluster, list other counts that lose a movement this way, and refit.

## Review 38 item 7: turn targets for ramps that leave just before a junction (demand helper)

- **What it does:** `tmc_turns.py` can now match a counted turn whose exit ramp leaves up to 150 m before the junction cluster, on a `_link` edge. It's off by default; `--tmc-diverge-targets 150` turns it on. Commit a407ccd, on the helper's branch.
- **Counts that lose a movement this way:** 15 movements across 7 locations, including:
  - Glenmore & Macleod: three rights, 723 / 220 / 463;
  - Macleod & Heritage: all four rights;
  - Macleod & Southland: two rights.
- **Tested** on one sampler seed (42) of the main recipe, seeds 6–10, against r38_loopAB (68%):
  - **with the targets:** 67% (66–68), −1.4 per seed, neutral;
  - **the same seed without them:** 64%, −3.8, worse.

  So the targets are worth +2.4, but this sampler seed starts below main's committed demand.
- **At the SPUI:**
  - NB right 617 → 189 (count 220);
  - MACLEOD15 N 1,414 → 1,519, passing 5/5 (I checked this from the runs' site table);
  - NB left overshoots: 445 against a count of 294.
- **Sites lost with the targets:** GLENMORE8 A, MACLEOD14 S, 58AVS2A B, SOUTHL5 A, BLACKF5 A, SOUTHL6 A, 42AVS2A B and ELBOW4 B (plan 583 vs 1,105).
- **Also from the helper:**
  - the 890 ramp cap is off by default;
  - `--source-targets` changes nothing, because no untargeted source has a counted site on its road;
  - the three sites short in the plan (GLENMORE8 A, 58AVS2A B, SOUTHL5 B) are each held down by a neighbouring target that is already full;
  - sampler seed 2's Blackfoot gridlock tips on the Blackfoot → 53 Ave SE WB left, which plans 160 against 56 and discharges about 35/h. `--turn-cap` is ready but untested.
- **Verdict:** not adopted yet. The 3-seed check waits for the CPU limit to lift.

## Review 38: route patch for the Glenmore NB right, on main's committed demand: worse

- **The committed demand at the SPUI:** it plans 766–805/h on the NB right (count 220), and the whole NB approach at about 1,655 (count 1,392). So the approach is about 260/h too high, as well as split wrongly.
- **Two patches,** each keeping a share so the right lands on about 200 and re-routing the 587/h removed (4–5 pm) to the same destinations:
  - **p38spui** (the ramp closed for them): they leave Macleod further south. 60% (58–62), −8.2 per seed.
  - **p38spui2** (forced straight through the SPUI, then looping back): 59%, −9.3 per seed.
  - **Both:** Macleod NB from MACLEOD17 northward loses 300–370/h, and MACLEOD15 N falls to about 1,040.
- **What that shows:** the destinations of those trips are what's wrong, not their routes, so a route patch only moves the overload.
- **NB left in p38t (445 vs 294):** the plan itself is over, 408. With no target on the left, the sampler refilled the approach through it, and 288 of the 408 end on the one-lane Glenmore WB side exit 53655597.
- **Next, once the CPU limit lifts:**
  - p38t with the NB left (294) also targeted;
  - an arm that drops the excess NB-right trips instead of re-routing them.

## Paused (2026-12-24 evening, Jaime's request: CPU needed elsewhere)

Where things stand for the resume:
- **Model:** main at r38_loopAB, 68% (66–70) on seeds 6–10, mean GEH 6.06.
- **In flight:** p38drop, the committed demand with the excess Glenmore NB-right trips dropped rather than re-routed. The current simulation either finishes or is stopped; the helper's note is `resume_r38.md` in the scratchpad.
- **Queued for after the pause:**
  - p38t plus the NB-left target (294), on sampler seeds 42 and 2 more;
  - `--turn-cap 460544411 -4450423#11 35` on sampler seed 2.
- **Ideas still open:**
  - review 33's rail gates;
  - the other diverge-matched counts (Macleod & Heritage, Macleod & Southland);
  - review 35's remaining guards;
  - the long-detour repair list.

## p38drop: the excess Glenmore NB-right trips dropped, seeds 6–10, Dec 25: worse

- **The arm:** main's built demand minus 1,727 NB-right trips (`464635537#2` → `40253550`, 3–6 pm), on main's network and signals. By hour 766 / 805 / 768 → 196 / 218 / 198 (count 249 / 220 / 247), with every route thinned by the same share. The old PC's file wasn't kept. This one is rebuilt to the logged total and the logged 587 at 4–5 pm; the split of the other two hours is inferred.
- **Reference:** r38ref, run on the Beelink, gives the same headline as r38_loopAB: 68% (66–70), mean GEH 6.06.
- **Score:** 58% (56–60), per seed −8, −8, −8, −12, −12. Mean GEH 6.92 (+0.85), not-in +36 (763 → 799), stuck 110 → 82. **Worse by both rules.**

| 4–5 pm, mean of 5 seeds | Count | r38ref | p38drop |
|---|---|---|---|
| NB right (ramp `40253550`) | 220 | 617 | 190 |
| MACLEOD15 N | 1,606 | 1,414 (3/5) | 1,037 (0/5) |
| MACLEOD16 N | 1,510 | 1,397 (5/5) | 1,127 (0/5) |
| MACLEOD17 N | 1,900 | 1,679 (2/5) | 1,318 (0/5) |
| GLENMORE7 B | 3,587 | 3,636 (5/5) | 3,491 (5/5) |

- **Other sites lost, 5/5 → 0/5:** GLENMORE8 A, GLENMORE8 B, GLENMORE10 A, HERITAGE2 A.
- **What it shows:** the excess is mostly misplaced trips, not extra ones. Macleod NB needs those cars to meet its counts, but they shouldn't turn right at Glenmore. The left and through lanes (`460544434#0`) only go 716 → 758 against a count of 1,172, so clearing the right turn doesn't fill them: the demand has too few trips going through.
- **Next:** p38t plus the NB-left target (294), which refits the destinations.

## Is 85% out of reach? The 70–78% ceiling is an early estimate, not a limit (Dec 27)

- **Where it came from:** the Dec 23 count audit, on the targets and network of that day. It assumed each count is only good to about GEH 3. It has not been redone since.
- **What holds the score now** (`docs/model/site_table.csv`, r38_loopAB): the trip plan itself meets only 56 of 73 counts (77%), before any car is simulated. 85% needs 62 or more.
- **The 17 the plan misses** are concentrated: 8 on Blackfoot, and two roads that get no cars at all in the plan (HERITAGE5 A, count 781; SIFTON1 B, count 653). A road with zero planned cars is a trip-list or matching fault until shown otherwise.
- **So:** aim for 85% again. Fix the plan's misses first, then redo the ceiling estimate on today's targets. The homepage shows 85% as the goal; the lab notebook still shows the old 70–78% band until its next rebuild.

## p39: the trip plan patched instead of refitted, seeds 6–10, Dec 27: better, held by guards

- **Causes of the empty roads:** HERITAGE5 A's exit (`480642837`) was not recognised as a way off the map (`WAYOUT_OWN`). SIFTON1 B was thinned to nothing by the 350/h side-street cap against a count of 653. The plan had almost no Glenmore → Blackfoot southbound trips.
- **Method:** `scripts/patch_demand.py` keeps main's plan and solves a linear programme for the trips to add and remove, hour by hour, within road and turn capacities. **p39links** fits the 73 counts. **p39turns** also pulls 904 counted turns (`tmc_turns.py` from `review-38-wip`) towards their counts. Each has its own signal timings; the same signal step reproduces main's file exactly (ab22e640ade4).
- **On paper, 4–5 pm:** both plans meet 73 of 73 counts (main 55). Turns within GEH 5: 352 → 745 of 904 (p39turns), 358 (p39links).

| 4–5 pm | r38ref | p39links | p39turns |
|---|---|---|---|
| GEH<5 (range) | 68% (66–70) | 72% (70–74) | **79%** (70–88) |
| mean GEH | 6.06 | 3.96 | 3.56 |
| not in | 763 | 1,205 | 86 |
| stuck | 110 | 221 | 223 |

- **Verdict:** p39turns is better by review 16 (+12, +21, +4, +14, +7). Review 25 holds it: ELBOW5 A, ELBOW3 A and BLACKF4 A go 5/5 → 0/5. Not adopted.
- **Caution:** the plan is fitted to the counts it is scored on, so the score alone is not independent evidence. See the permanent stations (`validate.py`), of which the Blackfoot one shares a road section with BLACKF2A.
- **What holds it back:** two jams. Blackfoot NB before 53 Ave SE (`460544411`: 25 → 8 km/h, planned 1,676, ran 1,187 over seeds 6–8) and Elbow NB before Lansdowne (`254243189#10`: planned 1,007, ran 490). Stuck cars doubled. The seed range is wide, so the result is not stable yet.
- **Permanent stations, volume within GEH 5, seeds 6–10:** 18 of 40 station-direction checks → 29 of 40. Better: Blackfoot NB and SB, Fairmount NB, Macleod NB at 53 Ave. Worse: Macleod NB at Heritage (5/5 → 1/5, mean 1,481 → 1,328, station 1,597) and Fairmount SB (4/5 → 0/5).
- **A likely cause at 53 Ave:** 335 planned cars/h turn left off Blackfoot NB and straight back south (`460544411` → `-4450423#11` → `460544407#1`), a U-turn made of two lefts; main plans 468. `review-38-wip` already has the ban (`uturn53`, reviews 28 and 31). Not tested with p39.
- **Next (p40):** ban that U-turn, re-solve p39turns without it, and trace the Elbow queue before the next batch.

## p40: U-turns out, Sifton left turn given its green, seeds 6–10, Dec 27: better, passes every rule

- **Trips:** `patch_demand.py --turns --no-uturns`. Every trip making the 53 Ave or 42 Ave U-turn is removed. On paper it still meets 73 of 73 counts at 4–5 pm, and 744 of 904 turns.
- **Signal:** `scripts/patch_signals.py`, Elbow & Sifton only. The City counted 632 NB lefts/h from one lane; the estimated plan gave that left 21 s of protected green in 150. Now 56 s, together with NB through and the Sifton EB right. This is an estimate from the counts, not the City's timing.

| 4–5 pm | r38ref | p39turns | p40trips (U-turns only) | p40both |
|---|---|---|---|---|
| GEH<5 (range) | 68% (66–70) | 79% (70–88) | 88% (82–92) | **96%** (95–99) |
| mean GEH | 6.06 | 3.56 | 3.13 | 2.34 |
| not in | 763 | 86 | 53 | 9 |
| stuck | 110 | 223 | 244 | 46 |
| permanent stations within GEH 5 (of 40) | 18 | 29 | 32 | 33 |

- **Verdict:** p40both is better by reviews 16 and 25, no guard trips. No site goes from every seed to none. **Adopted Dec 27** (Jaime's go-ahead). `rebuild.py` applies the trips (`variants/demand_patch.json.gz`) and the Sifton plan, and stops unless it gets the tested files.
- **Still short:** 42AVS2B B (0/5), MACLEOD15 N (1/5), 42AVS2A B and FAIRMOUNT2 A (3/5). Stations: Fairmount SB fails in all five seeds (about 515 against 715).
- **96% is a fit, not a prediction.** Hold-out test on paper, 4–5 pm (`--hide 0` to `4`, a fifth of the counts hidden each time): the hidden counts land within GEH 5 in 41 of 73 cases (56%). Of the 18 that main's plan misses, 5 are met unseen and 15 get closer. Of the 55 it meets, 36 stay met. The start plan had itself been fitted to all 73, so even this is not fully blind.
- **Speeds change:** Macleod SB end to end 13.9–17.3 min → 9.4–9.5 min. The homepage's top spot (Macleod SB at Southland) would drop off the list; Macleod NB leads instead. There is no measured travel time here to say which is right.
