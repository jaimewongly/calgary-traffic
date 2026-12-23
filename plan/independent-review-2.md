# Independent review 2 of the Macleod calibration: network conversion and signals

Reviewer: a fresh session on the Mac, Dec 22–23. Read-only audit; nothing was simulated or rebuilt.

**A note on file names.** While I was reading, another session pushed its own second review to the `review` branch (commit `3e9bb9e`, also called `plan/independent-review-2.md`). This file is on the `review-2` branch and is a separate document. I call the other one "the parallel review" below. It covers the demand method; this one covers the OpenStreetMap-to-SUMO conversion and the signal plans. If the two branches are ever merged, one of the two files needs renaming.

## What I had, and what I could not check

**Had:** the scripts, plan documents and small committed files in `sim/macleod/` and `docs/data/`, read at main `211acf8`; the first review (`bfe5acd`); the parallel review (`3e9bb9e`). This Mac has a plain Python, so I could run arithmetic on the committed files.

**Did not have:** the network, the OSM extract, the demand, the raw City data and every run output. No SUMO. So:

- I could not read a lane count, road type, junction shape or connection from the network. Every network statement below is from the conversion code, or from three committed files:
  - `timings_estimated.add.xml` (committed with the keep-clear round, so it has the left bays, the LP splits and the 40 km/h green wave, but its flows come from the demand before review 1's cap fix);
  - `speeds.edg.xml` (last committed at step 3; the rule that writes it has not changed);
  - `approaches.csv` (step 3, before pinches and bays; lane counts from it may be out of date).
- Which signal ID is which junction is not in any committed file. I worked it out from the green-wave offsets (finding 1). It is an inference, and the first check is to confirm it.
- Nothing here was confirmed by a run. Every finding ends with a check for the PC that needs no simulation.

## What became of review 1

Main records this at `211acf8`: finding 1 fixed (`3289b3d`), finding 5 acted on (`feasibility.py`, pinch rule), finding 3 in progress (scale ladder), findings 2, 6 and 7 with the demand helper. Findings 4 and 8 (assumed 50/50 targets, Glenmore's shape) have no change yet. I don't repeat any of them, or the parallel review's demand findings.

## Summary

Review 1 and the log both treat the signals as a timing question: how many seconds each phase gets. Nobody has looked at **which movements run together**. That comes from netconvert's guess and has never been checked, and at the corridor's busiest junction it is wrong in a way no timing can fix.

| # | Finding | Kind | Confidence |
|---|---|---|---|
| 1 | Glenmore & Macleod runs northbound and southbound Macleod in separate phases; southbound gets 27% of the cycle | Signal layout from netconvert | High on the plan; the junction match is inferred |
| 2 | Six more Macleod signals give southbound less green than the count needs; the cross street's modelling is the cause at three of them | Signal layout, lanes | Medium–high |
| 3 | Glenmore's western section is modelled at 50 km/h, and the ramp guess ran on arterials | Speeds, ramps | High for the speed; medium for the ramps |
| 4 | On a widened piece the leftmost lane is still left-turn only, so some widenings add no through lane | Lanes, turn lanes | High (code); size needs the PC |
| 5 | Three conversion habits that hide problems | Method | — |
| 6 | Where I agree or disagree with the parallel review | — | — |

## 1. Glenmore & Macleod: Macleod's two directions never run together

**Where:** `timings_estimated.add.xml`, signal `joinedS_2103349249_485359384_cluster_2818419609_…`. The phases come from netconvert (`build_network.py`, pass 1, `--tls.join` with the default layout). `estimate_timings.py` only changes how long each one lasts.

**The plan as committed** (150 s cycle, 20 signal-controlled links, `Y = 1.05`, marked oversaturated):

| Phase | Seconds | Links green |
|---|---|---|
| 1 | 40 | 0–5, 15–19 |
| 2 | 28 | 0–5, 8–12 |
| 3 | 70 | 0–5, 6–7, 13–14 |

Three groups take turns, and nothing in one group ever runs with another:
- Links 15–19 and links 8–12 are five links each. `approaches.csv` lists six approaches at this junction, and the only two with more than two lanes are Macleod northbound and southbound (4 lanes each, own left lane). So these are Macleod's two directions, each with its through lanes and its left turn green together.
- Links 6–7 and 13–14 are two 2-lane approaches: the two off-ramp left turns.
- Links 0–5 are green all the time: the two short 2-lane pieces inside the junction.

So Macleod southbound runs alone for 40 s, then Macleod northbound alone for 28 s, then the ramps for 70 s. A real interchange signal of this kind runs both through directions together, then the left turns.

**How I matched the ID to the junction.** The green wave sets each signal's offset to the travel time from the first signal at 40 km/h, minus the time into the cycle when southbound through turns green. Using the City's signal positions:

| Junction | Travel time mod 150 s | Offset in the file | Signal |
|---|---|---|---|
| 42 Ave | 27 | 27 | `cluster_1412036289_…` |
| 58 Ave | 22 | 25 | `GS_cluster_12457541059_…` |
| 61 Ave | 59 | 62 | `GS_cluster_12249862115_…` |
| Glenmore | 94 | 97 | `joinedS_2103349249_…` |
| 71 Ave | 140 | 143 | `cluster_11800010674_…` |
| Heritage | 91 | 93 | `cluster_2429679078_…` |
| Southland | 87 | 89 | `GS_cluster_12637191679_…` |

All 16 offsets in the file fit this way within 0–5 s, each with southbound through in the first phase. Glenmore and Heritage are close (97 and 93), so I separated them by link counts: the Glenmore plan has the 2-lane ramp groups, and the other has four approaches of 4, 5, 4 and 5 links with no right turns, which is Heritage's row in `approaches.csv`.

**What it costs.** 40 s of 150 is 27%.

| | Through lanes | Most it can pass | Count |
|---|---|---|---|
| Southbound, textbook 1,800/h of green | 3 | 1,440 | 2,597 just north (MACLEOD14), 3,042 just south (MACLEOD15) |
| Southbound, SUMO's measured 2,140 | 3 | 1,710 | |
| Southbound, all 4 lanes, 2,140 | 4 | 2,280 | |
| Northbound (28 s), 3 lanes at 2,140 | 3 | 1,200 | 1,665 to 1,808 |

Southbound Macleod cannot pass its count at this signal under any reading. That matches where the model loses its cars: in fix 11 the three sites around it were the worst on Macleod (MACLEOD13 S 783 of 2,549, MACLEOD14 S 1,003 of 2,597, MACLEOD15 S 1,473 of 3,042), and the hold-out station north of Heritage is 800/h short.

**Why the log missed it.**
- Review 1's finding 1 was the demand cap at this same junction. That cap held the planned southbound flow to 1,400/h, which is about what the signal can pass, so the two errors hid each other. With the cap fixed, the demand now plans 2,600+ into a signal that passes 1,400–1,700.
- Rounds 4, 7, 13 and 14 all changed green times and concluded "timing splits aren't the lever". That is true: the splits can only share 138 s among three groups that each need about half of it.
- The build plan noted "five signals are still over capacity" at step 5 and never came back to them. The file now marks four; three are on Macleod (Glenmore, 71 Ave, Southland).

**Check (no simulation).**
1. For this signal, print each link index with its from-edge name, lanes and turn direction (`tls.getConnections()` in sumolib), next to the three phase strings. Confirm links 15–19 and 8–12 are Macleod southbound and northbound.
2. Then for every signal: list pairs of opposing through movements on the same road that are never green in the same phase. Each one is a split-phase signal that netconvert invented.

**Fix.** Write this signal's phases by hand once the link order is known: Macleod through both ways together, Macleod left turns together, ramp left turns together. `estimate_timings.py` can carry a small table of hand-written phase strings for named signals and still size the greens with the LP. Do the same for any other signal the second check finds.

## 2. Six more Macleod signals give southbound less green than the count needs

With the signals matched, the committed plan gives a southbound through share at every Macleod signal. "Lanes needed" is the count just upstream, divided by 1,800/h times the green share.

| Signal | Southbound green | Per lane per hour | Count upstream | Through lanes needed | What takes the rest |
|---|---|---|---|---|---|
| 42 Ave | 62 s (41%) | 744 | 2,789 | 3.7 | 42 Ave: 59 s plus a 17 s phase |
| 58 Ave | 56 s (37%) | 672 | 2,260 | 3.4 | 58 Ave: 50 s, two 14 s arrows |
| 61 Ave | 71 s (47%) | 852 | 2,597 | 3.0 | Four phases |
| Glenmore | 40 s (27%) | 480 | 2,597 | 5.4 | Finding 1 |
| 71 Ave | 74 s (49%) | 888 | 3,042 | 3.4 | Five phases, four of them at the 14 s minimum, 20 s of yellow |
| Heritage | 73 s (49%) | 876 | 3,042 | 3.5 | Heritage: 69 s |
| Southland | 78 s (52%) | 936 | 2,780 | 3.0 | Three more phases |

At SUMO's own 2,140/h the lanes needed are 16% lower. The other nine signals give southbound 59–82% and are fine. Macleod has three through lanes at most of these (`approaches.csv`), so all seven rows are at or over the limit before any lane is blocked by a turner.

Three of these are caused by how the cross street is modelled, not by Macleod:

- **42 Ave.** 42 Avenue has one shared lane each way at Macleod (`approaches.csv`), with a target of 735–1,020/h. One lane carrying that needs half the cycle, so the LP gives 42 Avenue 76 s and Macleod 62 s. Both reviews said 42 Avenue's own sites can't be met with one lane. The larger cost is here: it takes the green from the first signal on the corridor. With three through lanes, every southbound site downstream starts from about 2,230/h at most.
- **Heritage.** The plan has two phases and no left arrows: every left turn at this junction, on both roads, has only a yielding green across three or four oncoming lanes. That passes about two cars a cycle (roughly 50/h per approach). Anything above that sits in the left lane until it overflows into the through lanes. `approaches.csv` shows own left lanes on all four approaches, and other junctions with own left lanes did get arrows (50 Ave has 14 s ones), so something specific stopped netconvert building them here. Heritage itself gets 69 s for a road whose targets (735–900/h each way) are under a third of Macleod's.
- **71 Ave.** `Y = 1.40`, the worst in the file. One approach of four links has a phase of its own (the fifth phase), which again looks like a split phase. `approaches.csv` shows Macleod northbound with two lanes here and three shared lanes southbound.

**Why `feasibility.py` doesn't show all of this.** It walks from each count edge to the next signal only, so signals that are not the first one after a count site are never tested. It also counts a link as green when it is `g`, and it assumes every through lane is free of turners.

**Check (no simulation).** Extend `feasibility.py` to walk every signal along Macleod, Blackfoot and the main cross streets in both directions: through lanes, green share, capacity, and the larger of the counts on either side. Print the cross street's share and lane count beside it. Rebuild the plan from the current demand first, since the committed one predates the cap fix.

**Fix.**
- 42 Avenue's lanes at Macleod, by hand from an aerial photo. This is the cheapest single change in this review.
- Left arrows at Heritage: find why netconvert built none (print the lane-to-lane connections of the four left lanes), then add the phase.
- 71 Ave: check the northbound lane count and the lone fifth phase.

## 3. Glenmore's western section runs at 50 km/h, and the ramp guess ran on arterials

**Where:** `build_network.py`, `speed_patch()` (lines 370–392) and the pass-1 `--ramps.guess`.

**Speeds.** An edge takes the speed of the nearest City segment within 35 m whose street name starts with the same word. With no match, the rule is: keep the edge if its type contains "motorway" or its speed is under 75 km/h; otherwise set 50 (60 for ramps), as an "unposted arterial". So a freeway piece can end up at 50 in two ways: OpenStreetMap tags it `trunk` and the City layer has no segment within 35 m of that carriageway, or the nearest segment called "Glenmore…" is a 50 km/h frontage road or ramp. I can't tell which happened; the result is the same.

Evidence in the committed `speeds.edg.xml`:

| Count site | Edge | Target, 4–5 pm | Speed in the patch |
|---|---|---|---|
| GLENMORE7 eastbound | `200363292` | 3,918 | 50 km/h |
| GLENMORE7 westbound | `1389218070` | 3,918 | 50 km/h |
| GLENMORE8, GLENMORE10 | four edges | 4,938–5,958 | not in the patch (kept as built) |
| BLACKF6, BLACKF7, BLACKF8 | six edges | 979–1,836 | 50 km/h |

So Glenmore changes from freeway speed to 50 km/h and back inside the model. A lane at 50 km/h carries about 13% less than at 80 in SUMO's car-following model, and the speed step makes its own shockwave. Blackfoot Trail near Glenmore is posted above 50 as far as I know; check whether its 50 came from the City layer or from this default. One related gap: `LANE_CAP` in `build_demand.py` has no entry for `trunk_link`, so any ramp of that type falls to the 400/lane default.

**Ramps.** `--ramps.guess` adds an acceleration or deceleration lane where a ramp joins a road faster than 79 km/h (netconvert's default threshold). It runs in pass 1, before the speeds are corrected, when untagged arterials still carry netconvert's 80–100 km/h type guess (the script's own comment says so).

- The patch file lists 13 guessed ramp pieces (`…-AddedOnRampEdge`, `…-AddedOffRampEdge`). Their final speeds are 50 km/h (nine), 60 (two) and 70 (two). None is at freeway speed, so every one listed was added to an arterial. (The patch lists only edges whose speed it set, so a guessed piece on the freeway itself would not appear.)
- Five count sites sit on such pieces: BLACKF2A B, BLACKF3 A and B, SOUTHL5 A and B. Review 1 noted this as a matching problem. The pieces also have one lane more than the real road for 100 m, so the lane count used for those sites is not the road's.
- `lane_patch()` skips every edge with "Added" in its name, so a stub or pinch beside one of these pieces is never repaired.
- I cannot tell whether the real freeway merges on Glenmore got acceleration lanes. A piece that pass 1 saw as slower than 79 km/h gets none, and a ramp that meets a freeway at a plain junction must stop and wait for a gap. The build plan lists "the Glenmore → Blackfoot ramp merge" as open, which is what that would look like.

**Check (no simulation).**
1. Print type, lanes, speed and length of every edge named Glenmore Trail and Blackfoot Trail, in order along the road.
2. For every node where a ramp joins Glenmore: lanes before and after on the mainline, the length of any added lane, and the node type.
3. List the 13 "Added" pieces with their road names.

**Fix.** Set speeds before guessing ramps: give netconvert the speed patch in pass 1 (or pass a type file with Calgary defaults), and limit the guess to real ramps (`--ramps.guess` only where the mainline is motorway or trunk, or list the merges with `--ramps.set`). Use a longer `--ramps.ramp-length` than the 100 m default for Glenmore. In `speed_patch()`, treat `trunk` like `motorway` when the City layer has no match.

## 4. On a widened piece the leftmost lane is still left-turn only

**Where:** `build_network.py`, `lane_connections()`, the line `hi = n - 1 if lefts and n - lo > 1 else n` (main `211acf8`).

Commit `211acf8` fixed the right side of this: the rightmost lane of a widened piece used to be right-turn only, which left Blackfoot northbound at 46 Ave with one through lane out of three. The left side has the same rule and is unchanged. Whenever a widened piece has any left exit at its end, its leftmost lane carries left turns only.

- That is right at a stop line with a real left-turn lane.
- It is wrong for a pinch in the middle of a block, where the "left exit" is a side street or a median opening. A piece widened from 2 to 3 lanes gets through, through, left-only: two through lanes, the same as before the widening. A piece widened from 1 to 2, which is the 42 Avenue case the rule was written for, gets one through lane and one left-only lane.
- 81 pieces are now widened. The log judged the pinch round by the score (28–33%, inside the noise), so nobody has counted how many through lanes it actually added.

Two smaller points in the same code:
- **Bay length is not guaranteed.** `left_bays()` extends a bay upstream only through pieces with the same lane count and type. OpenStreetMap usually splits a way exactly where the lane count changes, so the chain often stops at the first piece, and the "60 m bay" is as long as that piece. A 12 m bay holds one car.
- **Widened pieces never get a bay** (`e.getID() in widen` is skipped), and neither does an approach whose first piece is fed by a widened piece.

**Check (no simulation).** One table answers this finding and half of finding 3. Walk Macleod, Blackfoot, Glenmore, 42 Ave, 58 Ave, Heritage and Southland edge by edge in each direction and print: edge, length, lanes, lanes that have a straight-on connection, speed, and whether the edge is in `lanes.edg.xml` or `left_bays.edg.xml`. Any dip in the straight-on column is a bottleneck made by the conversion. Add the length of every bay.

**Fix.** Make the leftmost lane left-only only when the piece ends at a signal and the upstream piece already had a left-only lane; otherwise share it (left and through).

## 5. Three conversion habits that hide problems

- **All three netconvert passes run with `--no-warnings`.** netconvert reports the very things this review is guessing at: lanes with no connection, junction clusters too complex to join, signals whose program it could not build, connections it dropped. Run each pass once with warnings written to a file (to a scratch output, so the working network is untouched) and read it. This is minutes of netconvert, not a simulation.
- **Keep-clear is off at every unsignalised junction touched by a major road**, not only at driveways. The list (818 nodes) is any node with an incoming motorway-to-tertiary edge, so it includes ramp merges and crossings between two main roads. Round 17 kept it on a 23% against 20–22% result, when the log's own rule says one seed wanders 3 points. Limit it to junctions whose other legs are service or residential roads, and re-test once runs are clean.
- **`experiment.py --net` reuses the base signal plan.** A variant network is run with `timings_estimated.add.xml` built for the base network. If the variant adds or removes a connection at a signal, the phase strings no longer line up with the links. SUMO stops if the lengths differ, but not if they are equal and the order changed. Rounds 11, 12 and 17 compared networks; check each variant had its own plan.

## 6. Where I agree or disagree with the parallel review

- **No top-of-hour surge: agreed, and I checked it too.** I suspected `--write-flows number` released every flow at the top of the hour. routeSampler on SUMO's main branch adds a random start inside the first period of each flow, so it doesn't. A ten-second confirmation on the installed version: the `begin` values in `demand.rou.xml` should not all be whole hours.
- **Signals on one corner of a divided junction: agreed, with two additions.** By my count the file has 74 signals for 70 full City signals in the padded box, so at least four junctions are split across several controllers. Two of the single-phase ones, `485359333` and `485359341`, have node numbers next to those in the Glenmore & Macleod signal's name, so they are probably fragments of that interchange. They are always green, so they do no harm there, but they confirm the junction was not joined cleanly, which fits finding 1.
- **Left bays after the reload: probably fine.** The committed plans show a separate 14 s phase in which only the last link of each Macleod approach is `G`. That is what a rebuilt program with a bay looks like.
- **Freeway speed: the evidence points the other way.** The parallel review worried about a 160 km/h default. The committed patch shows 50 km/h on Glenmore (finding 3).
- **"Green time on Macleod is not what the model lacks": true at nine signals, not at seven.** The argument was that real pedestrian phases are longer, so the real Macleod gets less green than the model's and still carries the counts. That holds where the model gives Macleod 60–80%. It does not hold at Glenmore (27%) or at the six in finding 2, where the split or the cross street's lanes take the green.
- **Its demand findings (independent origins and destinations, one route per pair, the two entrances) and this review are not alternatives.** Its entrance finding names 42 Ave & Macleod as the gate for southbound Macleod. Finding 2 here gives the numbers for why.

## Suggested order

1. **Print the link table for Glenmore & Macleod** (finding 1, check 1). Five minutes. If it confirms the split phase, write that signal's phases by hand before any further run: no result at the Macleod sites means much until it is fixed.
2. **The edge-by-edge lane table** (finding 4), which also lists Glenmore's and Blackfoot's speeds (finding 3).
3. **42 Avenue's lanes at Macleod and Heritage's left arrows** (finding 2), then rebuild the plan and extend `feasibility.py` to every signal.
4. **Speeds before ramps** (finding 3), and one netconvert pass with warnings on (finding 5).
5. Then read the scale ladder. Until step 1 is done, expect it to jam at Glenmore & Macleod first at any scale above about 0.6.
