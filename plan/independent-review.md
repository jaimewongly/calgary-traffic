# Independent review of the Macleod calibration

Reviewer: a fresh session, Dec 22–23. Read-only audit; nothing was simulated.

**What I had.** The committed files only: the scripts, the plan documents, and the small data files in `sim/macleod/` (`count_sites.json`, `capacity_guards.json`, `timings_estimated.*`, `approaches.csv`, `calibration_fix*.json`). I did not have the network, the demand or any run output, so every finding below is from reading code and the committed data. Each one ends with a check that needs no simulation, or one short run at most.

**Count sites.** The count-site audit (70 → 73 sites, new edges) was merged while I was reading. The code references below are to the merged version. The per-site simulated numbers are from fix 11, which was scored on the old 70 edges; the sites I quote kept the same targets, and BLACKF6 A kept the same edge.

**The newest committed score is `calibration_fix11.json`: 15.7% within GEH 5 at 4–5 pm, 1 seed.** The log's later rounds (up to 23%) have no result file in git, so the numbers quoted here are from fix 11.

## Summary

The log's current conclusion is "the demand is honest; the gap is network capacity". I think that is wrong in two ways.

- **The demand is not honest.** One of the guards added in round 8 caps Macleod's and Blackfoot's own through traffic at 350 cars/h per lane at the Glenmore interchange signals (finding 1), and the thinning loop has cut some roads to 0.3% of their candidate routes (finding 2).
- **The score cannot reach 85% even with a perfect model.** 59 of the 73 targets are an assumed 50/50 split of a daily total, and a real split like Macleod's own (59/41) already fails GEH 5 (finding 4).

Ranked by likely impact:

| # | Finding | Kind | Confidence |
|---|---|---|---|
| 1 | Macleod and Blackfoot are treated as the "side street" at ramp signals; their through traffic is capped at 350/lane | Bug in demand | High (code + guards file) |
| 2 | Route thinning has collapsed the candidate pool and never checks its own result | Demand method | High |
| 3 | The run is gridlocked, so GEH is measuring the gridlock, not the calibration | Scoring | High |
| 4 | Most targets are assumptions with more error than GEH 5 allows | Scoring | High |
| 5 | Nobody checks that a target fits the road it is assigned to (42 Ave has 1 lane and a 1,020/h target) | Network / targets | Medium–high |
| 6 | Left turns: the amount is an artefact of the random trips, and the signal plan assumes they discharge ten times faster than they can | Demand + signals | Medium |
| 7 | Two feedback loops move the simulated routes away from the routes that were fitted to the counts | Method | Medium |
| 8 | Glenmore's targets use Macleod's daily shape and a single matched edge | Targets | Medium (needs the network to confirm) |
| 9 | Smaller items | Various | — |

## 1. Macleod and Blackfoot are capped as "side streets" at the Glenmore ramp signals

**Where:** `scripts/build_demand.py` lines 366–394 (the round 8 "movement ceilings by priority").

**What the code does.**
- `rank()` strips `_link` from the road type, so a `motorway_link` ramp ranks 6, the same as the freeway.
- `top` is the highest rank among all roads entering a signal. At a ramp terminal that is the ramp (6).
- `minor = rank(ein) < top and "_link" not in ein.getType()`. Macleod (primary, 4) and Blackfoot (trunk or primary) are below 6 and are not links, so they are `minor`.
- A `minor` approach gets `cap = 350` per lane on **every** movement, including straight through. The "main-road through traffic is exempt" branch is never reached for them.

So at each signal where a Glenmore ramp meets Macleod or Blackfoot, the arterial's through movement is limited to 350 cars/h per lane, and the ramp is treated as the main road.

**Evidence in `capacity_guards.json`** (share of candidate routes kept):

| Movement | Kept | What it is |
|---|---|---|
| `202727230#1 -> 202727230#2` | 0.005 | Straight on along the same Blackfoot way. `202727230#1` is the count site BLACKF6 A (target 1,836/h) |
| `202727237 -> 202727230#2` | 0.000 | Into the same Blackfoot piece |
| `200345607#0 -> 460544435` | 0.021 | `200345607#0` is the Macleod southbound approach at Glenmore & Macleod (4 lanes, `approaches.csv`) |
| `458089290#0 -> 460544435` | 0.018 | The westbound ramp's left onto the same Macleod piece |

**Evidence in the score (fix 11, 4–5 pm).** The roads on either side of these signals are the worst in the table:

| Site | Count | Simulated |
|---|---|---|
| BLACKF5 B | 2,367 | 267 |
| BLACKF6 B | 1,836 | 387 |
| BLACKF4 A | 1,836 | 419 |
| MACLEOD14 S | 2,597 | 1,003 |
| MACLEOD15 S | 3,042 | 1,473 |
| MACLEOD13 S | 2,549 | 783 |

A 4-lane approach capped at 350/lane passes at most 1,400/h. The targets on either side are 2,600–3,000.

**Why the log missed it.** Round 8 was judged by the simulated score (17% vs 16%, "no real change"). The on-paper match was last reported in round 6 (84%), before this cap existed.

**Check (no simulation).** For every signal, print the approaches marked `minor` with their road name. Any Macleod, Blackfoot, Heritage or Southland approach in that list is this bug. Then re-read `sampler_mismatch.xml` for the on-paper match at the Macleod and Blackfoot sites.

**Fix.** Compute `top` without ramps, or rank `_link` roads below the road they join.

## 2. Route thinning has collapsed the candidate pool

**Where:** `scripts/build_demand.py` lines 396–450.

**Evidence.**
- The build plan describes 29 road and 40 turn guards. The committed file has **421 roads and 72 turns**.
- 96 roads and 25 turns keep under 10% of their candidates. The lowest keep 0.3–0.8%.

**Why it spirals.**
- routeSampler picks candidates with replacement. When 90% of the routes through a road are dropped, it fills the same counts by reusing the survivors more often, so the load barely falls.
- The loop then multiplies the keep share by `0.9 / ratio` again. After eight rounds the share is near zero and the demand runs on a handful of routes repeated hundreds of times.
- A route survives with the chance of its tightest road, so one bad guard (such as finding 1) removes whole families of long routes.

**Three more gaps in the loop.**
- It stops after 8 rounds whether or not anything is still over capacity. The last sample is never re-checked, and the guards computed from it are written to the file but not applied.
- Counted roads are skipped entirely (`if e_id in counted: continue`), so no check ever asks whether a target fits its own road (finding 5).
- Arterial lanes are allowed 1,300/h (`LANE_CAP["primary"]`). A signalised lane discharging 2,140/h of green (the saturation test) needs 61% of the cycle as effective green to carry that. Round 6, which raised it from 1,000, is where stuck cars went from 107 to 2,874, and they have not come back down since.

**Check (no simulation).** From `demand.rou.xml`: the number of distinct routes, and the share of all trips carried by the 100 most-used routes. Compare with round 3's demand if it is still on disk.

**Better method.** Give routeSampler the constraint directly instead of deleting candidates: turn counts or turn ratios at the main signals (`--turn-files`), and `--optimize full`. Even rough turn shares (for example 10% left, 10% right on Macleod) are a stronger and more honest constraint than 493 guards.

## 3. GEH is being read off a gridlocked run

**Evidence (fix 11).**
- Simulated flow summed over the 70 sites is 65,334 against 112,132 counted: **58%**.
- 58 sites are under, 11 over.
- 2,842 cars removed as stuck and 9,516 never inserted, in two hours.
- Every result file since fix 6 looks the same: 14–17%, 2,500–3,200 stuck, 8,000–10,000 not inserted.

In this state a site passes or fails according to where the jam happens to sit, not according to anything the change under test did. That is why rounds 7 to 17 all land within a few points of each other, and why one seed "wanders ±3 points". The A/B tests are comparing noise.

**The test the log hasn't run: scale the demand down.** Fixed routes, rerouting off, one seed, `--scale 0.6`, then 0.7, 0.8, 0.9, and score each against the targets times the same factor.
- If 0.6 runs clean and scores well, the structure is right and the question is only where capacity runs out. The first junction to jam as the scale rises is the next thing to fix.
- If 0.6 already scores badly with no jams, the routes themselves are wrong (findings 1, 2 and 6), and no signal or network change will help.

One short run per step, and it separates "wrong demand" from "too little capacity", which two days of rounds have not.

**Also:** make "under 0.5% stuck and under 1% not inserted" a gate. Below the gate, don't record a GEH number at all.

## 4. Most targets are assumptions, with more error than GEH 5 allows

**Where:** `hourly_shares()` in `scripts/build_demand.py`.

**What the 73 targets are.**
- 14 (Macleod) use a measured 2019 direction split and daily shape.
- **59 are half of a two-way daily total, times the average shape of the two Macleod stations.** Both directions get the same number (`count_sites.json`: every non-Macleod pair is identical).

**Why that caps the score.** For a target T per direction, a true flow that differs by more than about 5/√T fails GEH 5:

| Target per direction | True split that fails |
|---|---|
| 612 (Sifton) | beyond 60/40 |
| 979 (58 Ave, Southland, Blackfoot 8) | beyond 58/42 |
| 1,836 (Blackfoot 4, 6) | beyond 56/44 |
| 5,958 (Glenmore 8) | beyond 53/47 |

Macleod's own measured PM split is 59/41 at 53 Ave (2,789 vs 1,941) and 65/35 at Heritage (3,042 vs 1,665). Elbow, Blackfoot and Fairmount are commuter roads parallel to it. If they are tidal like Macleod, a model that reproduced reality exactly would fail most of those sites.

So "85% within GEH 5" is not a reachable target with these numbers, and part of the current miss is not model error.

**On the count-site audit.** It concluded that "halving is right" because the City total is two-way. Halving gives the right daily number per direction only if the road is balanced over the day, and says nothing about the 4–5 pm split. The audit checked position, heading, units and hour; it did not check this, so its conclusion that the misses are "not wrong targets" holds for mapping only.

**What to do.**
- Report three scores: the 14 measured sites; the assumed sites scored on the **two-way sum** (which the daily count does support); and all 73 as now.
- Hold the 85% target to the first two only.
- Look for real direction data: the City has 37 permanent stations, and any on Glenmore, Blackfoot or Elbow would give a better shape than Macleod's.

## 5. No check that a target fits the road it is assigned to

**42 Avenue.** `approaches.csv` gives 42 Avenue SE one lane each way, with a shared left/through/right lane, at five signals. The build plan flagged this in step 3 as "probably missing lane tags… still to do". It was never done, and counted roads are exempt from every capacity check.

| Site | Target | Simulated (fix 11) |
|---|---|---|
| 42AVS2 A | 1,020 | 127 |
| 42AVS2 B | 1,020 | 475 |
| 42AVS2A B | 816 | 139 |
| 42AVS2B A | 735 | 39 |

The audit moved these sites to other pieces of 42 Avenue, so the lane count on the new edges needs reading from the network; `approaches.csv` shows 1 lane on most 42 Avenue approaches and 2 on a few westbound ones.

One shared lane through a signal carries perhaps 500–700/h. A 1,020/h target on it cannot be met, and the attempt backs up into Macleod at 42 Ave, which is where the log saw the first jam of the afternoon (3:04 pm, round 11).

**Macleod south of Glenmore.** `approaches.csv` shows 3 lanes with a shared left/through/right lane at 75, 86, 90 and 94 Ave, and **2 lanes** northbound at 71 Ave. The southbound target there is 2,780–3,042/h, which needs every lane at 53–56% effective green with nothing blocking. Round 12 added left bays; `approaches.csv` may predate that, so regenerate it and look again.

**Check (no simulation).** One table: for each of the 73 sites, target ÷ (lanes on the matched edge × lane capacity), and the same at the next signal downstream using its green share from `timings_estimated.add.xml`. Anything above about 0.9 is either a wrong lane count, a wrong edge match, or a wrong target. I expect 42 Ave, parts of Macleod southbound, and possibly Glenmore (finding 8) to show up.

## 6. Left turns: the amount is arbitrary, and the plan assumes they clear ten times faster than they can

**The amount.** There are no turning counts, so the turn shares in the demand come from the random-trip pool: which origin and destination weights `FRINGE_W` happened to produce, then what survived thinning. Nothing ties them to reality. The only limit is 450/h per lane for main-road lefts.

**The capacity the plan assumes.** `estimate_timings.py` rates a permissive left at `SAT_PERMISSIVE = 1,400` cars/h of green (the LP's default; the gap formula is opt-in). Against 2,500/h of opposing Macleod traffic, the script's own gap formula gives about **130/h**. So the default plan believes lefts are served in the permissive phase, gives the arrow its 14 s minimum (the `/ 14 /` in most rows of `timings_estimated.csv`, worth about 170 cars/h), and in SUMO the lefts overflow the 60 m bays into the through lanes.

**The log's own evidence.** Round 14b turned the honest gap formula on and the score fell from 38% to 27%, "because it moves green from Macleod through traffic to left arrows". The log filed that as "worse". I read it as the model reporting that the demand contains more left turns than the junctions can serve together with the through counts. The note beside it says as much: "left-turn demand is uncounted, so may be too high."

**Check (no simulation).** From `demand.rou.xml`, left-turn share by approach at the Macleod signals for 4–5 pm. Typical arterial lefts are 5–15% of the approach. Then compare each left's demand with what its arrow can serve (arrow seconds ÷ cycle × 1,800, plus about two cars per cycle).

## 7. Two feedback loops pull the simulation away from the fitted routes

- **`--tt-from`** routes the candidates on travel times from an earlier run. Since round 6 every earlier run has been gridlocked, so the candidates are routed around jams that were themselves artefacts. There is no convergence test; each pass is a new random draw (round 2's lesson, "re-sampling adds noise", still applies).
- **Rerouting at run time** (`--device.rerouting.probability 0.5`). The routes were chosen so that the counted roads match. Half the cars then abandon those routes every two minutes. That can only move flow off the fitted roads: in fix 11 the over-count sites are the parallel roads (Fairmount A 1,102 vs 694, Southland 6 B 1,200 vs 857, Heritage 4 B 1,208 vs 898) while Macleod is under.

Round 10c found 50% rerouting scored best, but that was measured inside gridlock, where rerouting works as jam relief. Re-test it once the run is clean (finding 3).

## 8. Glenmore's targets

- **Shape.** Glenmore's hourly target is 146,000 × 4.08% = 5,958 per direction, using the Macleod stations' daily shape. A freeway at capacity has a flatter peak than a signalised arterial; a peak-hour share nearer 7% two-way would give about 5,100. At this volume a 7% error is already GEH 5.
- **Both directions get 5,958**, the same 50/50 assumption as finding 4, where the tolerance is tightest (53/47).
- **One edge carries the whole count.** `count_sites()` matches each direction to the single nearest edge of the highest road class. If OpenStreetMap splits Glenmore into parallel carriageways there (through lanes plus collector lanes, both tagged motorway), half the road is being asked to carry all of it. The count-site audit improved this (longest piece that runs past the midpoint), and its own note shows how much the choice matters: moving GLENMORE8 eastbound to the piece before the on-ramp merge changed the simulated flow from 5,764 to 4,943. BLACKF3 and SOUTHL5 are still matched to `…-AddedOnRampEdge` / `…-AddedOffRampEdge` pieces, which sit inside a ramp junction.
- **Capacity.** 5,958/h needs three full lanes at the 2,000/h freeway ceiling, with nothing to spare.

**Check (no simulation).** Lane count and length of the six matched Glenmore edges, and whether another same-direction motorway edge runs within about 60 m.

## 9. Smaller items

- **Year mix.** Glenmore's counts are 2024; everything else is 2019. Flows at the ramps won't balance exactly.
- **No all-red.** `estimate_timings.py`'s docstring says 2 s all-red; the committed plans go straight from yellow to the next green. Slightly optimistic capacity, and it contributes to cars caught inside junctions.
- **Stuck cars skip roads.** A teleported car is not counted on the roads it jumps over, which lowers counts further in jammed runs.
- **Roads on the edge of the box.** Elbow Drive and Blackfoot run close to the west and east boundaries, so their junctions have lost legs. Their turn patterns will be distorted however the demand is built.
- **Fixed-time plans.** The real signals are actuated and coordinated; a fixed plan built from invented turn flows wastes green on phases with no demand. SUMO's actuated control is worth one test once the run is clean. It won't fix oversaturation.
- **Stale documentation.** The build plan still describes routeSampler with "29 road and 40 turn guards"; `calibrate.py`'s header describes 5 seeds over 3–7 pm.

## Suggested order

1. Fix the `minor` classification (finding 1) and re-sample. Read the on-paper match per site before simulating anything.
2. Build the feasibility table (finding 5) and fix what it shows, starting with 42 Ave's lanes.
3. Run the demand-scale ladder with rerouting off (finding 3). This says whether the remaining problem is routes or capacity.
4. Replace thinning with turn-share constraints in routeSampler (findings 2 and 6).
5. Change the score to measured sites plus two-way sums (finding 4), and stop recording GEH from runs that fail the gridlock gate.
