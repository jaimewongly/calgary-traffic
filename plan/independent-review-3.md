# Third independent review of the Macleod calibration: measured on the PC

Reviewer: a fresh session on the PC, Dec 22 (late evening). Read-only audit.

**File name.** I was asked to write `plan/independent-review.md`. That file already holds review 1, and main's calibration log refers to its finding numbers, so I left it alone and used `-3`. Two other reviews exist: `independent-review-2.md` on this branch (demand method; "review 2" below) and a different file of the same name on the `review-2` branch (network and signals; "review 2b" below).

## What I had, and what I did not do

Unlike reviews 1, 2 and 2b, I had the built files: the network, the candidates, the current demand (`demand.rou.xml`, written 22:23 after review 1's fixes) and the run outputs in `sim/macleod/runs/`. So most of this review is the other reviews' "checks for the PC", run and reported with numbers, plus what the numbers showed that nobody had guessed.

- **No SUMO run.** Nine SUMO jobs were already running. Everything is from reading files with Python.
- **One routeSampler trial** (4 seconds, output to a temp folder, nothing in the repo touched). See finding 1.
- **Planned numbers** are from the current `demand.rou.xml`, 4–5 pm.
- **Simulated numbers** are from `runs/exp/kc_s1` and `kc_s2` (the keep-clear round, 3–5 pm, 23% within GEH 5). That run used the demand and network from *before* review 1's fixes. No newer finished run was on disk; the scale ladder (`sc60`, `sc70`) was still running. Where a finding depends on that, I say so.

## Summary

The log's position is: the demand is roughly right on paper (78%), and the remaining gap is capacity. The files say otherwise.

- **The planned trips have the right totals on each counted road and the wrong shape.** Of 2,832 cars planned on Macleod southbound at the south end, 43 came down Macleod from the north end. 59% of all trips start on a local street. Every car that is not a through car has to turn on and turn off, and the junctions cannot carry those turns (finding 1).
- **Two specific places then set the ceiling**, whatever the timing: a 144 m weave on Glenmore westbound (finding 2) and the phase layout at Glenmore & Macleod (finding 3).

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | The demand is local hops, not through traffic; the on-paper match hides it | Demand method | Measured in `demand.rou.xml` |
| 2 | Glenmore westbound: one 144 m weave and two single-lane ramps asked for about 2,000 cars/h each | Network + demand | Measured, plan and `kc_s1` |
| 3 | Glenmore & Macleod: Macleod southbound gets 29% of the cycle and cannot pass its count | Signal layout | Measured (confirms review 2b) |
| 4 | The 8,300 cars that never get in are at seven entrances, and each has a different cause | Network edge | Measured in `kc_s1`, `kc_s2` |
| 5 | 1.9 km of Glenmore runs at 50 km/h | Speeds | Measured |
| 6 | Smaller items | Various | — |
| 7 | Checks the other reviews asked for: answers | — | — |

## 1. The demand is local hops, not through traffic

Review 2 predicted this from the code and asked for three numbers. Here they are, with two it did not ask for.

**Through share (4–5 pm, planned).**

| Road | On the first count edge | On the last | On both |
|---|---|---|---|
| Macleod southbound (`464665346#1` → `459819178`) | 1,498 | 2,832 | **43** (2%) |
| Glenmore westbound (`217100822` → `1389218070`) | 3,860 | 3,918 | 1,471 (38%) |
| Glenmore eastbound (`200363292` → `37352479`) | 1,370 | 4,938 | 1,137 (23% of the last) |

**Where the cars on a counted road started.**

| Count site | Planned | Started on that road's entrance | Started on a residential, unclassified or tertiary street |
|---|---|---|---|
| MACLEOD17 S (south end) | 2,832 | 38 | 2,580 (91%) |
| MACLEOD16 S | 2,780 | 125 | 2,221 (80%) |
| MACLEOD15 S | 3,042 | 446 | 2,355 (77%) |
| GLENMORE10 A (eastbound, east end) | 4,938 | 1,137 | 3,550 (72%) |

**Whole demand, 4–5 pm (33,810 cars).**
- 59% of trips start on a residential, unclassified or tertiary street. In the candidate pool that share is 32%. The sampler nearly doubles it.
- Mean trip: 2.8 km, 177 s at free flow, 3.1 counts passed.
- 1,583 different starting edges. Two of the busiest are stubs: `460544413#0` (58 Avenue SE, tertiary, 27 m long) starts 1,427 cars/h, and `32219518#0` (6 Street SE, one lane, 31 m) starts 857.

**The main entrances are under-filled on paper, before any simulation.**

| Entrance | Planned to enter | Count on that section | Short |
|---|---|---|---|
| Glenmore eastbound, west edge | 1,370 | 3,918 | 2,548 |
| Macleod southbound, north edge | 894 | 2,789 (MACLEOD12 S) | about 1,900 |
| Glenmore westbound, east edge | 3,860 | 4,938 | 1,078 |
| Blackfoot southbound, north edge | 1,035 | 1,388 | 353 |

About 5,900 cars/h that should arrive on a main road arrive from side streets instead.

**Why the sampler does this.** `build_demand.py` lines 421–426 call routeSampler with no `--optimize` (the installed 1.29 default is none). It then picks routes at random and stops using any route that would overshoot a count. A long route passes many counts, so it is blocked as soon as any one of them fills. A short hop from a side street passes one or two and stays eligible to the end. So the later the pick, the shorter the trip, and the downstream counts fill with local hops before the through routes are placed. That is why Glenmore eastbound's own entrance, which *is* a count edge, sits at 1,370 of 3,918 while the count 2 km further on is exactly met.

**What it costs at the junctions.** These are planned 4–5 pm volumes:

| Movement | Planned | Lanes |
|---|---|---|
| 42 Avenue SW, left onto Macleod | 652 | 1 |
| 71 Avenue SW, left onto Macleod | 600 | 1 (the 350 cap is not being met) |
| Macleod northbound, left at Southland | 547 | 1 |
| Heritage, left onto Macleod | 470 | 1 |
| 58 Avenue SW, left onto Macleod | 450 | 1 |
| Glenmore westbound ramp, left onto Macleod | 1,702 | 2 |

A one-lane left with a 14–20 s arrow in a 150 s cycle serves about 170–250 cars/h. `timings_estimated.csv` (current) agrees that the plan cannot be served: six signals have Y ≥ 0.95, and Glenmore & Macleod is at 1.36, Macleod & 71 Ave 1.23, Macleod & Southland 1.16, Elbow & 58 Ave 1.12. Y above 1 means no timing exists that serves the planned turns. Those signals will gridlock in any run.

**The thinning loop is still collapsing** (review 1, finding 2). After the rebuild: 622 roads and 58 turns thinned, 154 roads and 29 turns below 10% kept, and 16,812 of 96,000 candidates left. The loop (line 416) stops after 8 rounds with caps still broken, as 71 Avenue shows.

**The on-paper score is not evidence.** I ran routeSampler once on the same thinned pool with `--optimize full`, 4–5 pm only. In 4 seconds it reached **94.5% within GEH 5 on paper using 65 distinct routes**. So 73 link counts can be matched almost perfectly by a demand that is plainly absurd. A higher on-paper match (64% → 78% → 84%) says nothing about whether the trips are right. Do not use `--optimize full` as the fix; it shows the counts barely constrain the pattern.

**Every origin–destination pair has one route** (review 2, finding 4): 31,230 pairs in `candidates.rou.xml`, each with exactly one route. Confirmed.

**What to do.**
1. Add four gates to `build_demand.py`, printed after sampling, and do not simulate a demand that fails them:
   - each main entrance within 10% of the count on its section;
   - through share on Macleod and Glenmore (a first guess: over 40%; Calgary's own origin–destination data, if any, should replace the guess);
   - share of trips starting on local streets no higher than in the candidate pool;
   - Y below 0.9 at every signal, and no single-lane ramp above 1,500/h.
2. Fill the through trips first. Options, cheapest first:
   - `--minimize-vehicles 0.5` to `0.9` (prefers routes passing many counts);
   - sample in two passes: entrance-to-exit candidates only, then use the result as `--init-input` for a second pass with the local candidates;
   - CalTRACS turn counts as `--turn-files` at the Macleod signals (already planned).
3. Give each pair several routes (`randomTrips.py --random-routing-factor`), as review 2 said.
4. Drop the thinning loop once turn counts constrain the turns.

## 2. Glenmore westbound: one weave and two single-lane ramps

Glenmore is about a quarter of all counted volume, and GLENMORE8 B (5,958/h) is the largest single target.

**The geometry in the network** (east to west):

| Edge | What it is | Lanes | Length |
|---|---|---|---|
| `217100822` | Entrance, GLENMORE10 B | 3 | 398 m |
| `1570327368` | Mainline | 3 | 339 m |
| `4814000` | On-ramp joining at the next edge | 1 | 713 m |
| `217651089` | **Weave**: lane 0 is the on-ramp's lane and leaves again to off-ramp `4483124` | 4 | **144 m** |
| `1525303464` | GLENMORE8 B | 3 | 301 m |
| `40253559` | Off-ramp to Macleod, 50 km/h | 1 | 89 m |
| `1389218070` | GLENMORE7 B | 3 | 531 m |

**What the current plan asks of it (4–5 pm).**
- On-ramp `4814000`: **1,899 cars/h on one lane**, all of which must move left across 144 m against 4,066 on the mainline.
- GLENMORE8 B: 5,958 on three lanes, or **1,986 per lane**. That is the practical limit of a SUMO freeway lane with nothing merging.
- Off-ramp `40253559`: **2,040 cars/h on one lane**, then 1,702 of them turn left onto Macleod at the signal in finding 3.

The counts force the off-ramp figure: 5,958 at section 8 and 3,918 at section 7, with one westbound off-ramp between them in the network. The on-ramp figure is partly finding 1: the entrance is 1,078 short, so the ramps make it up.

**What happened in `kc_s1`, 4–5 pm** (older demand, same geometry):

| Edge | Speed | Cars out |
|---|---|---|
| Entrance `217100822` | 13 km/h | 2,275 |
| `1570327368` | 10 km/h | 2,484 |
| On-ramp `4814000` | 3 km/h | **57** |
| Weave `217651089` | 8 km/h | 2,501 |
| GLENMORE8 B `1525303464` | **67 km/h** | **2,287** (count 5,958) |
| Off-ramp `40253559` | 35 km/h | 1,076 |

The queue runs from the east entrance to the end of the weave and the road is free after it. The weave passed 2,300 cars/h on three lanes. This one spot explains GLENMORE8 B, GLENMORE7 B and GLENMORE10 B all being low, and it holds 2,974 of the 8,326 cars that never entered (finding 4). The log's count-site audit read this as "low along the whole section, so under-delivery upstream"; it is one bottleneck with a known address.

**What to do.**
1. Look at the real interchange on an aerial photo: how long the shared lane between that on-ramp and off-ramp really is, how many lanes the Macleod off-ramp has, and whether Glenmore has three or four through lanes between Blackfoot and Macleod. I could not check reality from here.
2. After finding 1 is fixed, re-read the planned ramp volumes. If a single-lane ramp is still asked for more than about 1,500/h, the target difference between sections is wrong for this hour (review 1's findings 4 and 8: assumed 50/50 split and Macleod's daily shape on a freeway).
3. One short A/B once the demand is rebuilt: lengthen the weave lane (extend lane 0 back along `1570327368`). If GLENMORE8 B recovers, the weave was the limit; if not, the ramp volumes are.

## 3. Glenmore & Macleod: southbound Macleod gets 29% of the cycle

Review 2b inferred this from green-wave offsets and asked for confirmation. Confirmed with the network's own link list. Signal `joinedS_2103349249_485359384_cluster_…` controls Macleod and the Glenmore ramps. Current plan, 150 s:

| Phase | Green | Who moves (planned cars/h) |
|---|---|---|
| 1 | 44 s | Macleod southbound through (2,324, four lanes) and its left (374) |
| 2 | 27 s | Macleod northbound through (1,302, four lanes) |
| 3 | 67 s | Westbound off-ramp double left (1,702) |

Macleod's two directions never run together. Southbound's capacity is 4 × 1,800 × 44/150 = **2,112 cars/h**, below its own planned flow and well below the counts on either side (2,597 and 3,042). Northbound gets 18% of the cycle. No timing change fixes this while the layout stays, and it sits in the middle of the corridor, so every southbound count south of it is starved.

**What to do.** Write the phases for this one signal by hand: both Macleod directions together, then the ramp lefts. Real ramp terminals run that way. Then check the other signals where netconvert joined several nodes into one program (finding 7 lists them).

## 4. The cars that never get in: seven entrances, different causes

`kc_s1`, 3–5 pm: 65,602 planned, 57,276 entered, 8,326 never entered (`kc_s2`: 8,350, same list). Planned departures against the `departed` value per edge:

| Entrance | Planned | Entered | Left outside | Speed on the edge, 4–5 pm | Cause |
|---|---|---|---|---|---|
| Glenmore westbound, east edge | 8,346 | 5,372 | 2,974 | 13 km/h | The weave (finding 2) |
| Macleod northbound, south edge (`204201284#0`) | 3,862 | 2,931 | 931 | 3 km/h | The edge is 62 m long and the first signal is 175 m in |
| 58 Avenue SE stub (`460544413#0`) | 1,095 | 244 | 851 | 0.5 km/h | A 27 m tertiary stub given arterial volumes (finding 1) |
| Blackfoot southbound, north edge (`200876378#0`) | 2,569 | 1,722 | 847 | 5 km/h | Enters on **one lane**; Blackfoot is three |
| Horton Road SW | 777 | 393 | 384 | 2 km/h | Local street given 390/h |
| Elbow Drive, edge | 1,243 | 972 | 271 | 2 km/h | 81 m to the first signal |
| Heritage Drive SE, edge | 1,928 | 1,690 | 238 | 10 km/h | The edge is 4 m long |

These seven hold 78% of the missing cars; the top 25 hold 90%.

**One correction to review 2.** It named Macleod southbound at the north edge as a failing gate. In `kc_s1` that entrance runs free (67 km/h) and admits every car it is asked to. It is short because the plan only asks it for about 1,100 cars/h against a count of 2,789 (finding 1), not because it jams.

**What to do.**
- Print this table after every run (`experiment.py` already reads `departed`). A site whose entrance is jammed should be reported as "gate", not scored.
- Where the first signal is within about 200 m of the edge (Macleod south, Elbow, Heritage), start the model one block further out, so the queue has somewhere to stand and is seen as a queue.
- Check the one-lane Blackfoot entrance against an aerial photo.

## 5. 1.9 km of Glenmore runs at 50 km/h

Motorway edges by speed limit in the network: 3,308 m at 80 km/h and **1,882 m at 50 km/h**. The 50 km/h pieces are the western section (`200363292`, `1269839273`, `1389218070`), and the Macleod off-ramp `40253559` is 50 as well. Review 2b found the same in `speeds.edg.xml`; the built network confirms it. `speed_patch()` (`build_network.py` lines 380–385) takes the nearest City segment whose name starts with the same word within 35 m, so a 50 km/h "Glenmore" frontage or ramp segment has been applied to the freeway.

Review 2 asked whether any freeway edge kept SUMO's 160 km/h default. None did.

Effect: small on capacity, but it lowers the priority-weighted routing's use of Glenmore, slows a 50 km/h single-lane ramp that is asked for 2,040 cars/h, and will distort the travel-time validation. Fix: never let the City layer lower a motorway below its OpenStreetMap limit.

## 6. Smaller items

- **The Chinook tunnel signal on Macleod** (`4588754037`; by its position and single approach this is the City's "1/4 signal" at the tunnel entrance, which I inferred and did not map). The network has one approach and no conflicting traffic, yet the plan stops Macleod for 9 s (4 s yellow, 5 s red) every 120 s. It is on a 120 s cycle inside the 150 s green wave, so it drifts across the platoon. Make it permanently green until the tunnel traffic is modelled.
- **Cycle mix.** 54 signals run 120 s, 19 run 150 s, one runs 140 s. Cross streets next to a 150 s Macleod signal cannot stay in step with it.
- **Stuck-car types in `kc_s1`:** 2,630 removed, of which 726 were waiting to enter a road from a give-way and 196 were in the wrong lane for their turn. The first fits side streets overloaded by finding 1. The second is worth a look once the demand is fixed: it points at turn lanes that can only be reached from one lane.
- **13,780 cars were still in the network at 5 pm** in `kc_s1`. At free flow the planned demand would have about 1,700 inside at any moment.

## 7. Checks the other reviews asked for: answers

| Asked by | Check | Answer |
|---|---|---|
| Review 2, finding 1 | Through shares, ramp volumes, counts per car | Finding 1 and 2 above. Through share on Macleod southbound is 2–3%. |
| Review 2, finding 2 | Entrance table | Finding 4 above. |
| Review 2, finding 4 | Routes per origin–destination pair | Exactly one for all 31,230 pairs. |
| Review 2, finding 5.1 | Signals with one green phase | `485359341` (a Glenmore ramp link, always green: harmless), `4588754037` (Chinook tunnel, see finding 6), `485359333` (one ramp link) and `GS_767282626` (Fairmount). Only four of 74 signals span more than one junction node, so half-signalised divided junctions are not a general problem. |
| Review 2, finding 5.3 | Freeway speeds | No 160 km/h; 1.9 km at 50 km/h (finding 5). |
| Review 2b, finding 1 | Is that signal Glenmore & Macleod, and are the Macleod directions split? | Yes to both (finding 3). |

**Found fine, so nobody rechecks them:**
- No signal controls a freeway mainline edge.
- The scorer and the sampler count the same thing (`entered + departed`), on the same hour.
- The sampler books a car to the hour it departs, not the hour it passes the counter. With a mean free-flow trip of 3 minutes that is a small error.

**Not checked:** review 2's finding 5.2 (left-bay signal letters), review 2b's findings 2 and 4, the real-world lane counts, and anything in the scale-ladder runs.

## Suggested order

1. **Stop simulating until the demand passes the four gates in finding 1.** They take seconds to compute. The current demand fails all four, and no network or signal change can make a run of it score well.
2. **Rebuild the demand through-trips-first**, with several routes per pair and the CalTRACS turn counts. Read the gates, not the on-paper GEH.
3. **Hand-write the Glenmore & Macleod phases** (finding 3) and fix the Glenmore speed rule (finding 5). Both are small edits.
4. **Aerial check of four places:** the Glenmore westbound weave and Macleod off-ramp, the one-lane Blackfoot entrance, and Glenmore's through-lane count.
5. **Then one 2-hour run**, and print the entrance table (finding 4) beside the score.
6. Review 1's finding 4 still stands and still caps the score: 59 of the 73 targets are an assumed 50/50 split.
