# Second independent review of the Macleod calibration

Reviewer: a fresh session on the Mac, Dec 22–23. Read-only audit; nothing was simulated or rebuilt.

## What I had, and what I could not check

**Had:** the scripts, the plan documents, the first review, and the small committed files in `sim/macleod/` and `docs/data/`, read at main `211acf8`.

**Did not have:** the network, the OSM extract, the demand and candidate routes, the raw City data, and every run output. Python and SUMO are not installed here. So:

- Nothing below was confirmed by a run. Each finding ends with a check for the PC that needs no simulation, or reads files from a run that already exists.
- I cannot see road types, lane counts or which signal ID is which junction. Where I name a junction, it comes from `approaches.csv`, which was last written at 11:35 on Dec 22, before the pinch and left-bay rounds. Lane counts quoted from it may be out of date.
- Three committed files are older than the current model, and I say so where I use them:
  - `calibration_fix11.json` is the newest per-site result in git (round 11, 1 seed, old 70 sites).
  - `capacity_guards.json` dates from 19:01 on Dec 22, before the fix to review 1's finding 1.
  - `timings_estimated.*` is current (the green-wave plan).
- I read `routeSampler.py` and `randomTrips.py` from SUMO's GitHub main branch, not from the version installed on the PC.

## What became of the first review

Main at `211acf8` records this, and I agree with all of it:

| Review 1 finding | Status |
|---|---|
| 1. Macleod and Blackfoot capped as side streets | Fixed in `3289b3d`. I read the fix and it does what it says. On paper 64% → 78%. |
| 3. Scoring in gridlock | Sweep stopped; demand-scale ladder running. |
| 5. Targets that can't fit their road | `feasibility.py` written; 81 pinches widened; 11 targets still don't fit. |
| 2, 6, 7. Thinning, left-turn volumes, feedback loops | With the demand helper, using CalTRACS turn counts. `--tt-from` dropped. |
| 4, 8. Assumed 50/50 targets; Glenmore's shape | No change yet. Still stands. |

I don't repeat those. One of them matters more than its place in review 1 suggests: 42 Avenue's lanes (finding 2 below).

## Summary

The log's view after review 1 is "fix the demand bugs, then find where capacity runs out". I think two structural things sit underneath that, and neither is in the log or review 1:

- **The trips have no pattern.** Where a car starts and where it ends are drawn independently, so very few candidate trips stay on the road they entered on. Most of the traffic on Glenmore and Macleod has to turn off within the model, and other traffic has to turn on to replace it. That is where the impossible turn volumes come from (finding 1).
- **Two entrances account for most of the missing cars**, and both fail at the gate itself: Macleod southbound at the north edge and Glenmore westbound at the east edge (finding 2).

| # | Finding | Kind | Confidence |
|---|---|---|---|
| 1 | Origins and destinations are drawn independently: too few through trips, far too much turning | Demand method | Code: certain. Size: needs the PC |
| 2 | Two entrances hold most of the missing cars; the count there measures the gate | Network edge, scoring | High (fix 11 data) |
| 3 | The signal plan is built for the planned turns, at a capacity the simulator doesn't give | Signals | Medium |
| 4 | Every origin–destination pair has exactly one route | Demand method | High (code) |
| 5 | Three network-conversion checks nobody has run | Network | Unverified |
| 6 | Smaller items | Various | — |
| 7 | Things I checked and found fine | — | — |

## 1. Origins and destinations are drawn independently

**Where:** `build_demand.py`, `write_weights()` and the `randomTrips.py` call (lines 240–288 and 333–339).

**What the code does.** Each candidate trip picks a start edge by weight and, separately, an end edge by weight. The weights depend only on road type: motorway 60, trunk 40, primary 25, secondary 12. The only link between the two ends is that they must be 1,200 m apart.

**What that means.** A car entering on Macleod at 42 Ave picks its exit from every exit in the model in proportion to weight.
- Macleod's far end has weight 25. Glenmore's two ends have 60 each.
- So before sampling, that car is about five times more likely to leave by Glenmore than to carry on down Macleod, and the Macleod exit is a few percent of all its choices.
- The same holds on Glenmore: by my estimate from the weights, about one candidate in eight that enters at one end leaves at the other. The PC can compute the exact shares.

routeSampler does not correct this. It picks an open count at random, then a random candidate through it (`sampleRoutes()`), so the mix of the sample follows the mix of the pool. A long route gets some extra chances because it passes more counts, but nothing tells the sampler what share should be through traffic.

**Why it matters.** The counts fix how many cars are on each road. They say nothing about how long each car stays on it. If few cars stay, then to hold 2,800 cars/h on Macleod at every count site, cars must leave and be replaced at every block. Every one of those is a turn through a signal.

Glenmore shows the size of it. The 4–5 pm targets per direction are 3,918 (section 7), 5,958 (section 8) and 4,938 (section 10).
- The counts alone need at least 2,040/h to join between sections 7 and 8, and 1,020/h to leave between 8 and 10: about 3,060/h of ramp traffic per direction.
- If only a quarter of section 7's cars carry on to section 10, about 2,900 must leave and about 3,960 must join: roughly 6,900/h per direction, more than twice the minimum.
- All of it goes through the ramp signals at 5 Street, Macleod, Centre Street/Fairmount and Blackfoot.

**Evidence in `capacity_guards.json`.** The turns the thinning loop cut hardest are ramp turns, and ramps were never affected by review 1's bug (the `_link` test excluded them):

| Turn | Kept | What it is (`approaches.csv`) |
|---|---|---|
| `202727237 -> 202727230#2` | 0.000 | Glenmore eastbound off-ramp onto Blackfoot |
| `-912995526 -> 4790331` | 0.015 | 5 Street southbound left-turn lanes at Glenmore |
| `458089290#0 -> 460544435` | 0.018 | Glenmore westbound off-ramp, double left onto Macleod |
| `1487860184#0 -> -4483123#1` | 0.027 | Glenmore westbound off-ramp at Centre Street |
| `1487860184#0 -> 463680493#0` | 0.045 | Same ramp, the other turn |

A kept share of 2–4% after at most seven rounds means the sampler kept refilling these turns far above their ceiling every round. That is what a pool with too much turning looks like.

**How this differs from review 1's finding 6.** That finding said left-turn volumes are arbitrary. This is the cause, and it reaches further than left turns: ramp volumes, trip lengths and weaving on Glenmore all come from the same independent draw. Turn counts at a few signals will fix those signals. They won't fix the pool.

**Check (no simulation), from `demand.rou.xml`:**
1. Through share. Of the cars on the first Macleod southbound count edge (`464665346#1`), what share also pass the last (`459819178`)? The same for Glenmore eastbound (`200363292` to `37352479`) and westbound, and for Blackfoot.
2. Ramp volumes. Planned cars per hour on each Glenmore ramp, against the 3,060/h minimum above.
3. Counts passed per car. If the average is near 1 to 2, the trips are short hops.

I expect through shares well under 30%. If they come out at 50% or more, I'm wrong and this finding can be dropped.

**Fix.**
- Build through trips on purpose: a set of candidates that enter and leave on the same road (Glenmore end to end, Macleod end to end, Blackfoot end to end), sized so the sampler can choose a realistic share.
- Then let the CalTRACS turn counts set the rest. The Glenmore/Macleod count (Nov 2026) gives the ramp volumes directly.
- A cheap first test: routeSampler's `--minimize-vehicles 0.5` to `0.9` prefers routes that pass several counts, which pushes toward through trips. Read the on-paper match and the three numbers above before simulating anything.

## 2. Two entrances hold most of the missing cars

**Evidence (fix 11, 4–5 pm).** Two count sites sit on the road where cars enter the model:

| Site | What it is | Count | Simulated | Short by |
|---|---|---|---|---|
| MACLEOD12 S | Macleod southbound, north edge | 2,789 | 611 | 2,178 |
| GLENMORE10 B | Glenmore westbound, east edge | 4,938 | 2,152 | 2,786 |

That is about 5,000 cars in one hour that never got in at two entrances. The whole run had 9,516 cars waiting outside at 5 pm. Blackfoot at the north edge is similar (BLACKF2A: 207 and 345 against 1,388). The newer runs still report 8,000+ not inserted, so I expect the same picture there.

**Two things follow.**

*The count at an entrance measures the gate, not the road.* A car waiting to enter is on no edge, so no count sees it. The run reports it only as one total. A table by entrance would show at a glance which gates are failing, and I think it will show two or three, not twenty.

*Both gates fail close to the edge.*
- **Macleod southbound.** The model's north edge is about 450 m north of 42 Avenue. Four lanes hold roughly 240 cars there, which is five minutes of the target flow. The first signal is 42 Avenue & Macleod.
  - `approaches.csv` gives 42 Avenue one shared lane each way at that signal (left, through, right and U-turn all in one lane).
  - The section just east of Macleod has a target of 735/h each way. One shared lane needs about 35–40% of the cycle to pass that.
  - Macleod southbound needs 45–50% for its 2,789/h. With left-turn phases and lost time, the two don't fit in one cycle.
  - The real 42 Avenue has two lanes each way there. The build plan flagged it in step 3, review 1 flagged it in finding 5, and the newest log says 11 targets still don't fit. If 42 Avenue is among them, this one signal may be holding back the whole of Macleod southbound.
- **Glenmore westbound.** The first thing it meets is the Blackfoot interchange, then the Centre Street and Macleod off-ramps: the ramps in finding 1's table. Review 1's bug fix has changed the Macleod signal there, so this needs looking at again in a current run.

**Check (no simulation).** From `demand.rou.xml` and an existing run's `ed.xml`: for each entrance edge, planned departures in 4–5 pm against the `departed` value. List the ten largest gaps. Then run `find_bottlenecks.py` down from the top two only.

**Fix.**
- Fix 42 Avenue's lanes by hand against an aerial photo (four approaches).
- Report entrance sites as their own line in the score. While a gate is jammed, every site downstream of it is starved, and those misses say nothing about the roads they are on.
- Later: start the model one signal further out on Macleod and Glenmore, so the first signal inside is not also the gate.

## 3. The signal plan is built for the planned turns, at a capacity the simulator doesn't give

**Where:** `estimate_timings.py`, `lp_split()`; `build_demand.py` lines 388–398; `calibrate.py` and `experiment.py` (rerouting options).

Three places each use their own number for what one lane of a turn can carry in an hour:

| Place | Number |
|---|---|
| Demand ceilings | 350 (side street), 450 (left), 600 (right), whatever the signal gives |
| Signal plan | 1,800 × green share, or 1,400 for a left that yields, with no start-up loss |
| Simulator | About 2,140 per hour of green minus about 2 s per phase; a yielding left gets only the gaps |

They disagree most where it hurts.

- **A minimum phase serves about 170 cars/h per lane.** In the committed plans, 69 of the 132 phases that aren't a signal's longest sit at exactly 14 s, and at 17 signals every phase but the longest does. 14 s of green in a 150 s cycle passes about 7 cars per lane per cycle. The demand ceilings allow two to three and a half times that.
- **When the main road can't be satisfied, everything else is cut to the bone.** The LP raises the worst movement first. If that is Macleod's through traffic and it is over capacity, Macleod takes all the spare green and every other phase gets only enough to be no worse off than Macleod. The most overloaded Macleod signal in the file (`cluster_11800010674_…`, Y = 1.4) is 74 / 14 / 14 / 14 / 14. Side streets and turn lanes at that signal are designed to fall behind every cycle. Their queues then block the lanes beside them.
- **The plan is designed for turns the simulation doesn't make.** It reads turning flows from the planned routes. Then half the drivers re-route every two minutes. Any turn the plan gave 14 s because the demand had been thinned there can be flooded by re-routed cars. Review 1's finding 7 covered re-routing pulling flow off the fitted roads. This is its other cost.

**One inference worth keeping.** The plan gives pedestrians 14 s to cross Macleod, which is seven to nine lanes wide. A real crossing needs about 30 s. So the real Macleod gets less green than the model's, and still carries the counts. Green time on Macleod is not what the model lacks, which matches rounds 4, 7 and 14a. The loss is blocking: turn lanes spilling over, side-street queues, ramps backing up.

**Check (no simulation).** One table per signal approach: planned flow, capacity under the committed plan (lanes × 2,140 × (green − 2 s) ÷ cycle, with yielding lefts at the gap rate that `--gap` already computes), and the simulated flow from an existing `ed.xml`. Sort by planned ÷ capacity. Then sort by simulated ÷ planned to see where re-routing has sent cars the plan didn't expect.

**Fix.** Use one capacity rule in all three places: derive the demand ceilings from the plan's green, or the other way round. Round 14b turned on the honest left-turn rate without lowering the left-turn demand, so green moved from Macleod to the arrows and the score fell. The two have to change together, and the CalTRACS counts are what make the left-turn demand trustworthy.

## 4. Every origin–destination pair has exactly one route

**Where:** the `randomTrips.py` call. The router is deterministic, and with `--tt-from` now dropped, every trip between the same two edges gets the same path: the fastest at free flow, with major roads favoured three times over.

**Why it matters.**
- All traffic from Glenmore's east end to the Chinook area uses one ramp. In the guards file both turns off the Centre Street westbound ramp are among the hardest-thinned.
- When that ramp is over its ceiling, the sampler can't move those cars to the Macleod or 5 Street ramps, because no candidate goes that way. Thinning deletes the trips instead. That is one reason thinning collapses (review 1's finding 2).
- Real drivers spread over Macleod, Blackfoot, Elbow and Fairmount until the routes take about the same time. The model can't, so it leans on re-routing during the run to do it, which undoes the fit to the counts.

**Check (no simulation).** In `candidates.rou.xml`, group trips by first and last edge and count the distinct routes in each group. I expect exactly one.

**Fix.** `randomTrips.py --random-routing-factor 1.5` to `2` varies the router's weights for each trip, so each pair gets several plausible routes. The sampler then chooses among them using the counts. That is the job re-routing is doing badly now. One rebuild of the candidates, no simulation needed to see the result.

## 5. Three network-conversion checks nobody has run

I can't verify these without the network. Each takes minutes.

1. **Signals added at one corner of a divided junction.** `fixes()` in `build_network.py` signalises the single node nearest the City's point, and the second netconvert pass runs without `--tls.join`. Where Macleod is two one-way roads, a junction is two to four nodes, so the others stay as yield junctions. The committed plans hold four signals with one green phase, which is what a signal on a node with no conflict looks like: `485359341` (green for the whole 120 s), `4588754037`, `485359333` and `GS_767282626`. **Check:** for each City signal, list the junction nodes within 40 m that are not signal-controlled and have crossing traffic. For those four IDs, print which roads they control.
2. **Left-turn bays after the reload.** The bay lanes and their connections are added by re-reading a finished network, which keeps the old signal programs. **Check:** for each bay lane, print its signal letter in every phase. It should be `G` in the arrow phase and `g` in the through phase. If a new lane copied the through lane's letters, its left turn runs with the through green and is red during the arrow.
3. **Freeway speed.** `speed_patch()` skips motorway edges that the City's layer doesn't match, so they keep whatever netconvert gave them. If an edge has no speed tag in OpenStreetMap, SUMO's default for a motorway is 160 km/h. **Check:** print the speed of every Glenmore edge.

## 6. Smaller items

- **Target against the City's own station on the same section.** MACLEOD15 southbound has a target of 3,042. The Heritage station lies on that section and measured 2,853 (2017–19 clean days), or 2,582 in the 2019 profile the target's shape comes from. The target is already GEH 3.5 from the station. Where a station sits on a counted section (MACLEOD15, MACLEOD13A, BLACKF2A), use the station's hourly figures as the target. BLACKF2A would become 1,399 and 1,659 in place of 1,388 each way.
- **Duplicate rows.** `validate.py` removes the dataset's repeated rows by `id`; `fetch_profiles()` does not. At the Heritage station the daily total (26,234 northbound) is 7% above the sum of its 15-minute medians (24,538). It only affects the north/south split, and there only slightly, but the two scripts should clean the data the same way.
- **Shared lanes counted twice in the plan.** `lp_split()` gives each movement the full capacity of every lane it can use. A lane shared by through and right traffic is counted once for each, so approaches with shared lanes look better served than they are.
- **`approaches.csv` is stale.** It predates the pinch and left-bay rounds. Regenerate it, since both reviews have leaned on it.
- **Documentation.** The build plan's step 4 still describes routeSampler with ceilings as targets and "29 road and 40 turn guards".

## 7. Things I checked and found fine

So nobody spends time on them again:

- **No top-of-hour surge.** With `--write-flows number`, routeSampler starts each flow at a random offset inside its hour, so a route used once does not depart at exactly 4:00:00.
- **Scoring matches the sampler.** Both count a car on the edge where it starts (`entered + departed`), and neither counts one twice.
- **Hour indexing.** `experiment.py` scores the last full hour correctly for 1-hour and 2-hour runs, and the new `--scale` scoring multiplies the counts by the same factor.
- **The 53 Avenue station agrees with the flow map.** Its daily total is 46,045 against 47,000 for MACLEOD13A, and its 4–5 pm southbound flow is 2,270 against a target of 2,260.
- **Glenmore's three counts can be satisfied together**, given the ramps between them. They are demanding (finding 1), not contradictory.

## Suggested order

1. **Three numbers from the current `demand.rou.xml`:** through shares, ramp volumes, counts passed per car (finding 1), plus routes per pair from the candidates (finding 4). Ten minutes, no simulation. These say whether the demand's shape is the problem before any more rounds are spent on capacity.
2. **The entrance table** from an existing run (finding 2), and 42 Avenue's lanes fixed by hand.
3. **Rebuild the candidates** with through trips and `--random-routing-factor`, then sample with the CalTRACS turn counts. Read the on-paper match and the same three numbers.
4. **The per-movement table** (finding 3), then one capacity rule for the ceilings and the plan.
5. **The three network checks** (finding 5), in any gap.
6. Then read the scale ladder. If 0.6 runs clean and scores badly, that points at findings 1 and 4. If it scores well, the first junction to jam as the scale rises is the next thing to fix, and my guess is that it will be one of the two gates.
