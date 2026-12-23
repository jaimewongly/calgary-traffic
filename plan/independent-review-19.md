# Independent review 19 of the Macleod calibration: signals against the current demand and drivers

Dec 23, branch `review-19`, cut from main `6e6e211`. Review only: no SUMO was run.

## What I had, and what I did

- **Read first:** every earlier review (1 to 18), with the signal sections of 6, 12, 13 and 15 and all of 17 and 18 in full; the calibration log to r19; `estimate_timings.py`, `rebuild.py` and the join and connection lists in `build_network.py`.
- **Run measured:** the adopted model, `r19_late` (pushier drivers and late merging), 5 seeds, and its `--diag` seed 1 (`vehroutes`, `lanes15`, `sumo.log`). For "old drivers" I used `r17_len` seed 1, which has the same network, demand and signal plan, so the two differ only in the driver settings.
- **Signal plan:** the one those runs used. It is the committed `sim/macleod/timings_estimated.add.xml` (the same as `variants/timings_r15_nolag.add.xml`).
- **Also read:** the three arms of r20 as they finished (`r20_oldnet`, `r20_fix`, `r20_noblock`), because two of them test the give-way fixes from review 18.
- **Counts:** the City turning counts in `tmc.json`, matched to signal approaches with `tmc_turns.match()`: 226 movements at 47 of the 74 signals.
- **Method:** for every car in the diag run I took the time it left each road piece (`vehroutes` exit times). That gives, per signal movement: cars that arrived, cars served, and the delay over the last 400 m before the stop line. Where two signals are closer than 400 m that delay includes the one before.

"Plan" is cars in the 4 to 5 pm departures. "Served" is cars that crossed the stop line 4 to 5 pm. Capacity is 1,800 cars per lane per hour of green arrow or full green.

## Summary, ranked

| # | Finding | Kind | Expected effect of the fix |
|---|---|---|---|
| 1 | **The network main now builds scores 51%, not 58%.** The join added at Macleod & 75 Ave left a 0.4 m loop that goes out of the signal and back in. Cars meet two stop lines 0.4 m apart on unrelated phases. Macleod southbound just north of it falls from 2,728 to 1,592 cars/h | Network, signal | Back to 58%. The r20 "fix" arm becomes a fair test |
| 2 | **The signals are sized from the plan's turns, and those match the City's turning counts at 1 movement in 4.** The refit does not change that (46 of 226 against 52). So each demand build gets a different signal plan: 46 of 74 signals move by 10 s or more between main's demand and the committed refit | Method | A signal plan that stays put across the 5 sampler builds, and does not cap a road at the level the plan was short by |
| 3 | **Macleod & Southland: the driver change moved the queue to the northbound left.** MACLEOD17 N is the one site that got worse (passes 2 seeds of 5, was 5). And 5 of the 6 sites the new drivers won are at this one junction, whose demand is about to change | Signal; method | MACLEOD17 N back in every seed. An honest reading of the driver gain |
| 4 | **Elbow Drive northbound at 50 Ave: the median lane leads only into the left bay.** All through cars use one lane: 857 served on a capacity of 885, a 350 m queue beside an empty lane | Network (lane feed at a signal) | ELBOW5 A passes (+1 site), ELBOW4 B likely; 6 collisions fewer |
| 5 | **Glenmore & Macleod:** the two off-ramp lefts hold 67 s of green for 732 and 894 planned cars where the Nov 2026 count has 541 and 523. Macleod's own lefts get 14 s for counts of 357 and 294. The refit swings the other way: 14 and 90 cars on those ramps | Signal; for the helper | Northbound left wait from about 8 minutes to under 2; a count the refit should be given |
| 6 | **Coordination: the southbound wave still fits the new drivers. Northbound lands on red at 6 signals** and loses as much time as southbound with half the cars | Offsets | No points. About 2 to 3 minutes off a northbound trip |
| 7 | **Left turns on yield now work** in most places (Heritage southbound left wait: 274 s to 55 s). Review 15 and 16's "left arrows at 58 Ave and Heritage" is overtaken. Five lefts still fail | Signal | Narrows the arrow work to five places |
| 8 | **Give-ways before a signal:** the 39 Ave SE pieces did not merge (5 collisions left of 14). Turning the blocker option off gridlocks the model, so it stays | Network, run options | Closes the question r20 asked |
| 9 | Timing settings in the repo that were chosen on an older demand or older drivers | Housekeeping | Fewer wrong leads |

There are no ramp meters in the model: no signal has only a ramp approaching it. Three signals have a ramp as one leg (Glenmore & Macleod, the Glenmore ramp at Blackfoot, and Centre Street at Fairmount); they are ordinary junction signals. Deerfoot is outside the map.

---

## 1. Macleod & 75 Ave: the join made a signal cars cannot get through

**Where:** `scripts/build_network.py` line 138, `"172682787 13151607091 13151607092"` (review 18's fix, on main since `2d6d709`).

**What the build made.** OSM has one more node, `13151619503`, on 75 Ave between the frontage-road node and the two Macleod nodes. With the three nodes joined and that one left out, the short piece of 75 Ave between them became a loop: out of the signal, 0.2 m to node `13151619503`, 0.2 m back into the same signal.

| Piece | Length | Runs |
|---|---|---|
| `172500720#6`, `-172500720#8` | 0.2 m each | signal to node `13151619503` |
| `172500720#7`, `-172500720#6` | 0.2 m each | node `13151619503` back to the signal, **each with its own stop line** |

The rebuilt plan for `cluster_13151607091_13151607092_172682787` has four phases, 96 / 6 / 10 / 22 s (it was 118 / 6 / 14):

| Movement | First stop line is green in | Second stop line, 0.4 m on, is green in |
|---|---|---|
| Macleod northbound left to 75 Ave | the 6 s arrow | the 22 s phase only |
| Macleod southbound right to 75 Ave | the 96 s Macleod phase | the 22 s phase only |
| 75 Ave eastbound across Macleod | the 22 s phase | the 10 s phase only |

No car fits on 0.4 m, so each of these has to wait for a green it can never use.

**What the runs show.**

| | `r20_oldnet` (the network r19 ran on) | `r20_fix` (the network main builds now) |
|---|---|---|
| GEH<5, seeds 1 to 5 | 59, 56, 58, 58, 59 | **51, 48, 51, 53, 51** |
| Cars moved on by the model | 162 to 190 | 306 to 344 |
| – of those, for waiting at a yield | 24 to 33 | 99 to 112 |
| Never got in | 1,845 to 1,932 | 1,831 to 2,209 |
| MACLEOD15 S (just north of 75 Ave), count 2,885 | 2,728, GEH 3.0 | **1,592, GEH 27.3** |
| MACLEOD14 S, count 2,594 | 2,379, GEH 4.3 | 1,762, GEH 17.8 |
| MACLEOD13A S / 13 S / 12 S | GEH 2.7 / 1.1 / 1.2 | GEH 13.0 / 8.0 / 6.7 |
| MACLEOD15 N, count 1,606 | 1,595, GEH 0.3 | 1,238, GEH 9.8 |

- In `r20_fix` seed 1 the lead car in the northbound left lane (`1560907160#1_3`) is moved on by the model 22 times, once every 300 s from 15:09 to the end. That is the time-out. The left never clears by itself.
- 13 more are moved on from Macleod southbound at the 71 Ave stop line (`460544439#0`), 8 from the piece after it (`460544438#2`) and 10 from the frontage road (`-16704511`). None of the three had any before.
- **Collisions:** at the 75 Ave junction 5 became 0, and on 39 Ave SE 14 became 5. The run total hardly moved (33 against 35), because the new queues around 75 Ave made their own (6 on `51312144#3`, 5 more on pieces that had none).

**So:** do not read `r20_fix` as a verdict on review 18's collision fixes. The two fixes did cut collisions where they were aimed. The score loss is this one loop.

**Fix.**
1. Add the missing node to the join: `"172682787 13151619503 13151607091 13151607092"`. Then check the signal has no approach under 1 m.
2. A stop in `rebuild.py`, after the network step: fail if any signal has an approach piece under 1 m whose only feeders leave that same signal. On the old network this finds one existing stub (`1318540792#0` at 58 Ave & 1A Street, worth a look); on the new one it also finds the two at 75 Ave.
3. Rerun the `fix` arm. Expected: 58% with the 75 Ave collisions gone.

**Two smaller things from the same commit.**
- `sim/macleod/timings_estimated.add.xml` and its `.csv` were not committed with it. The committed file still has the old id `GS_cluster_13151607091_13151607092`, and the hash in `data/inputs.lock.json` is of a file that is not in the repo. A fresh clone runs the 75 Ave signal on netconvert's placeholder plan.
- The 150 s cycle at 75 Ave now gives Macleod 96 s, down from 118 s, because the frontage road and 75 Ave each got a phase. After the join is fixed, give it hand phases (Macleod both ways; then both 75 Ave legs and the frontage road together) so Macleod keeps about 118 s.

---

## 2. The signals follow the plan's turns, and the plan's turns are not the City's

**Where:** `estimate_timings.py` line 231, `movement_flows()`: every green is sized from the cars the demand file plans for 4 to 5 pm.

### 2a. How far the design turns are from the counts

226 signal movements have a turning count (count or plan of 50 cars/h or more), at 47 signals.

| | Main's demand | Refit (`demand_r17e_fix43`) |
|---|---|---|
| Planned within GEH 5 of the count | 52 of 226 | 46 of 226 |
| Sum of the gaps, cars/h (counted total 90,426) | 36,428 | 41,467 |
| Plan under half the count | 103 movements: 3,498 planned, 20,180 counted | – |
| Plan over twice the count | 24 movements: 8,958 planned, 2,645 counted | – |

The refit fixed the turns it was given as targets (at Macleod & Southland 8 of the 9 I could match now equal the count) and nothing else.

### 2b. So the signal plan moves with every build

Greens in seconds, main's plan against the refit's own plan (`variants/timings_r17e_fix43.add.xml`). 46 of the 74 signals change by 10 s or more, or change their phases.

| Signal | Phase | Main | Refit | The count needs |
|---|---|---|---|---|
| Glenmore & Macleod | Macleod through | 53 | 92 | about 55 |
| | Each off-ramp left | 30, 37 | 14, 14 | about 23 each |
| Blackfoot & 58 Ave | Blackfoot through | 76 | **34** | about 61 (count 2,205 southbound) |
| Macleod & 39 Ave | Southbound left lead | 33 | 14 | about 15 (count 169) |
| | 39 Ave | 53 | 45 | about 20 (counts 204 and 31) |
| Macleod & 58 Ave | 58 Ave through | 34 | 14 | about 20 (counts 365 and 225) |
| Macleod & 94 Ave | 94 Ave | 45 | 14 | – |
| Blackfoot & 71 Ave | 71 Ave | 6 | 43 | – |

- **Blackfoot & 58 Ave is the one to worry about.** The refit plans 1,166 cars southbound through it (count 2,205), so its signal gives Blackfoot 34 s: room for 1,224. That is the same Blackfoot shortfall review 18 traced to the thinning, now built into the signal. When the refit v2 puts the cars back, they will meet a signal sized for their absence unless the plan is re-estimated, and then it changes again.
- **The median of 5 sampler builds will carry 5 signal plans.** Part of the 14-point spread between build seeds 42 and 43 (review 18) can be the signals, not the routes. Nothing in the results can separate the two.

### 2c. Cars that never get in still earn green

The plan counts every planned car, including the 1,888 that wait outside all hour. At the southern signal of the Elbow group (`cluster_12289004583_…`):

| Approach | Green | Planned | Arrived |
|---|---|---|---|
| Loop leg `39596528#1` | 57 s | 559 | 301 |
| Loop leg `464891514#0` | 45 s | 492 | 81 |
| Elbow northbound `254243189#10` | 36 s | 522 | 453 |

Elbow northbound gets a quarter of the cycle and each car waits 133 s for it. ELBOW4 B, just beyond, passes in 1 seed of 5 (943 against a plan of 974).

### 2d. Fix

1. **Size from counts where there is a count.** In `movement_flows()`, after the plan is read, replace the design flow of every counted movement with `max(plan, count)`; add `--design plan|max|count` so all three can be made. The matching is `tmc_turns.match()`; where the matched pair is not a link of the signal, use the approach edge and the turn direction. This is review 15's "arrows from the larger of plan and count" applied to every phase.
2. **One signal file for all 5 builds.** Estimate it once (`max` or `count`), commit it, and pass it to every build's runs with `-t`. Then the 5 builds differ only in routes.
3. **Print the misfits.** After estimating, list every counted movement whose count is above the capacity it was given. Today that list has 25 movements of 150 cars/h or more (section 7 has the lefts).
4. **Experiment, 5 seeds, on the refit v2 demand:** plan-sized (as now) against `max` against `count`. Judge on the Macleod and Blackfoot sites, never-in, and the spread across builds, not on the headline alone. On today's demand `count` would lose, because the model's cars do not turn where the counts say; that is a statement about the demand.

---

## 3. Macleod & Southland: the queue moved to the northbound left

### 3a. What changed with the drivers

Seed 1, 4 to 5 pm. Old drivers are `r17_len`, new are `r19_late`.

| Movement | Count | Plan | Green | Old: served, wait | New: served, wait |
|---|---|---|---|---|---|
| Macleod southbound through | 1,716 | 1,594 | 76 s | 739, 265 s | 1,021, 122 s |
| Macleod southbound left | 102 | 483 | 10 s arrow, then yield | 245, 23 min | 290, 19 min |
| **Macleod northbound left** | **290** | 406 | 10 s arrow, then yield | 382, 4 min | **282, 16 min** |
| Southland westbound left (2 lanes) | 319 | 471 | 6 s arrow, then yield | 887, 220 s | 664, 148 s |
| Southland eastbound left (2 lanes) | 241 | 452 | 6 s arrow, then yield | 297, 14 min | 433, 144 s |

- The pushier drivers get 280 more southbound cars through. Those cars are what the northbound left has to find a gap in, so it now passes 100 fewer.
- **Northbound lanes behind it** (`463423027#2`, the MACLEOD17 N site): the two median-side lanes went from 563 and 407 cars/h at 52 and 18 km/h to **155 and 42 cars/h at 3 and 0 km/h**. The left-turn queue has taken two through lanes for 300 m.
- **MACLEOD17 N:** 1,856 cars/h and GEH 1.0 in all 5 seeds before; 1,692 and GEH 4.9 now, passing 2 seeds of 5. It is the only site in the 73 that the driver change made worse.
- Southbound, the lane beside the left bay still stands all hour (97% occupied, 9 cars/h): left-turners waiting to get into a bay that is itself only 12% full. That is the 483 planned lefts against a count of 102, which is the helper's.

### 3b. Where the driver gain came from

| | Old drivers | New drivers |
|---|---|---|
| Sites passing on the 5-seed mean | 37 | 43 |
| Gained | – | SOUTHL5 A, SOUTHL5 B, SOUTHL6 A, SOUTHL6 B, SOUTHL7 A, MACLEOD14 S |
| Lost | – | none on the mean; MACLEOD17 N in "every seed" |

Five of the six are on Southland Drive, either side of this junction. MACLEOD16 S and 17 S also rose by 400 and 150 cars/h without passing. The drivers were chosen on a demand that sends 3,841 turning cars an hour through a junction that counts 1,739 (review 14), and the refit takes those cars away.

**So:** after the refit v2 is in, rerun the driver A/B (old, pushy, pushy and late) on it, 5 seeds. The settings may well stay, since they match what Jaime described. But the 7 points belong to this junction and may not come with them.

### 3c. Fix

Hand phases, sized from the 2024 count. They fit the 150 s cycle (review 14 said so; the sums below confirm it):

```python
    # Review 19: Macleod & Southland. NB left 290/h had a 10 s arrow; protected lefts all round.
    "GS_cluster_12637191679_30035310": [
        {"459807829#0": "*"},                              # NB lead: left arrow with NB through
        {"459807829#0": "sr", "1425971197#0": "sr"},       # Macleod both ways, lefts held
        {"1425971197#0": "*"},                             # SB lag: left arrow with SB through
        {"202588225#0": "l", "459807827#0": "l"},          # Southland double lefts, arrow only
        {"202588225#0": "sr", "459807827#0": "sr"},        # Southland through
    ],
```

| Phase | Needs (count ÷ capacity × 150 s) | Give |
|---|---|---|
| Northbound left, 290 on 1 lane | 24 s | 27 s |
| Southbound left, 102 | 9 s | 10 s |
| Southland double lefts, 319 and 241 | 13 s | 15 s |
| Southland through, 593 on 2 lanes | 25 s | 27 s |
| Macleod both ways | – | 46 s |
| Yellows, 5 × 5 s | | 25 s |

Southbound through then has 46 + 10 + 5 = 61 s (room for about 2,200 against a count of 1,716) and northbound 78 s.

- Do it with the refit, not before: on main's demand the southbound left is 483, and no phase layout serves that.
- It needs the two held-back lane fixes at this junction (review 18, finding 4), since the link numbering changes.
- Expected: MACLEOD17 N back to all 5 seeds. With the refit's turns, MACLEOD16 S and 17 S are the helper's to claim.

---

## 4. Elbow Drive northbound at 50 Ave: one lane does the work of two

**Where:** `build_network.py` line 320 gives the stop-line piece `1475145921#0` (the ELBOW5 A site) three lanes, `rs|s|l`. Nothing says how the two lanes before it feed them, and netconvert chose:

| Lane of `460544449#8` (26 m before) | Leads to |
|---|---|
| Kerb lane | both through lanes |
| Median lane | **the left bay only** |

So every northbound through car has to be in the kerb lane for the last 350 m.

| Piece (back from the stop line) | Kerb lane: cars/h, speed, occupied | Median lane |
|---|---|---|
| `460544449#8` | 689, 6 km/h, 51% | 282, 16 km/h, 12% |
| `460544449#7` | 583, 5 km/h, 55% | 392, 31 km/h, 8% |
| `460544449#6` | 505, 4 km/h, 56% | 449, 40 km/h, 6% |
| `460544449#5` | 485, 5 km/h, 52% | 475, 31 km/h, 7% |

- Through cars served: 857 on 59 s of 120. One lane carries 885. The count is 705 through with 86 left.
- Delay from 55 Ave to 50 Ave: 178 s a car, 788 cars. It is one of the longest waits for a through movement anywhere in the model outside Southland and the Elbow entrance.
- **ELBOW5 A:** count 1,162, plan 1,100, simulated 974, GEH 5.8, fails in all 5 seeds. With the plan delivered it is GEH 1.8.
- **Six of the run's 35 collisions** are in this queue (`460544449#5` and `#8`): it stands across 54 Ave and the next side street, and side-street cars drive into it after 20 s. They are not near a signal, but it is the same mechanism as review 18's.
- The old drivers show the same picture, so this is not a driver effect.

**Fix.** One line in `AERIAL_CONS`:

```python
    ("460544449#8", "1475145921#0", [(0, 0), (1, 1), (1, 2)]),   # review 19: median lane goes through and feeds the left bay
```

Expected: ELBOW5 A passes (+1 site), ELBOW4 B from 1 seed of 5 toward 5, and the 6 collisions go.

**The same shape, not binding yet:** 42 Ave eastbound at Manhattan Road (`183084829#0`, 9 m): the kerb lane feeds both through lanes and the median lane only a left. It carries 595 cars/h today, all in one lane. 42AVS2 A counts 1,078 there and one lane on 75 s of 120 carries 1,125. When the refit feeds 42 Ave eastbound it will bind. `("183084829#0", "183084829#1", [(0, 0), (1, 1)])`, after a look at the photo.

I scanned every signal approach for this (fewer lanes leading to the through lanes than there are through lanes). There are 27; apart from these two and the known 42 Ave pieces (reviews 13 and 16), the pinch is one or two pieces back in free flow and the lanes rebalance.

---

## 5. Glenmore & Macleod

Seed 1 of `r19_late`, with the City's count of Nov 23, 2026.

| Movement | Green | Capacity | Count | Plan | Served | Wait |
|---|---|---|---|---|---|---|
| Macleod southbound through, 3 lanes | 53 s | 1,908 | 1,761 | 1,894 | 1,839 | 73 s |
| Macleod southbound left | 14 s arrow, then yield | 168 on the arrow | 357 | 538 | 359 | 64 s |
| **Macleod northbound left** | 14 s arrow, then yield | 168 on the arrow | 294 | 294 | **232** | **7.8 min** |
| Macleod northbound through | 53 s | 1,908 | 878 | 567 | 501 | – |
| Off-ramp left from Glenmore westbound, 2 lanes | 30 s | 720 | 541 | 732 | 696 | 96 s |
| Off-ramp left from Glenmore eastbound, 2 lanes | 37 s | 888 | 523 | 894 | 806 | 150 s |

- The two ramps hold 67 s because the plan has 35% and 71% more left-turners on them than the count.
- The northbound left yields to 1,839 southbound cars in three lanes. Gap-acceptance arithmetic gives it about 90 cars/h on the yield and 168 on the arrow, so it cannot carry 294. Its wait rose from 4.8 to 7.8 minutes with the new drivers, and southbound through from 61 Ave to here from 30 s to 53 s a car.
- By the count the cycle would be: Macleod lefts 26 s, ramps 23 s each, Macleod through 62 s. Southbound through falls from 0.96 of capacity to about 0.80.

**For the helper.** The refit `fix43` plans **14 and 90** cars/h on these two ramp lefts (count 541 and 523), and its signal plan gives each ramp 14 s. About 960 real cars an hour leave Glenmore for Macleod here and are missing from the refit. Give the refit this junction's 12 counted turns as targets, the way `--review14-targets` does for Southland. The same goes for Blackfoot & 58 Ave (2025 count), Macleod & Heritage and Macleod & 58 Ave (2022 counts): at those four junctions the refit is within GEH 5 of the count on 6 of 33 movements (main's demand: 9).

**Fix.** With section 2d in place this junction sizes itself. Until then it is not worth a hand edit: on main's demand the ramps really are asked for 732 and 894.

---

## 6. Coordination along the corridors

Measured from stop line to stop line, through cars only, 4 to 5 pm. "On green" is the share of cars that would meet a green if they drove the link without stopping.

### 6a. The southbound waves still fit

| Road | Links | On green | Delay per link | Speed of an unstopped car | Wave speed |
|---|---|---|---|---|---|
| Macleod southbound | 16 | 74 to 96% at 15 of them | 7 to 26 s at 13 | 36 to 50 km/h on 12 of them | 40 |
| Blackfoot southbound | 6 | 91 to 100% at 5 | 8 to 21 s | 47 to 63 km/h | 60 |

- The new drivers did not change the travel speeds, so the offsets do not need redoing for them.
- Two Macleod links are bad, and neither is the offset: 61 Ave to Glenmore (53 s, the junction is full, section 5) and 90 Ave to 94 Ave (146 s, the Southland queue).
- Blackfoot's last link, 71 Ave to Heritage, is 50 s on a 33 s green.

### 6b. Northbound lands on red

| Link, Macleod northbound | Cars/h | On green | Delay per car |
|---|---|---|---|
| 99 Ave to Southland | 655 | 40% | 71 s |
| Hull Ave to Heritage | 1,079 | 27% | 51 s |
| Heritage to 75 Ave | 1,019 | 41% | 40 s |
| Chinook tunnel signal to 58 Ave | 1,468 | 27% | 39 s |
| 45 Ave to 42 Ave | 1,379 | 30% | 33 s |
| 42 Ave to 39 Ave | 1,357 | 66% | 41 s |

- A northbound through car collects 457 s of signal delay over the 17 links. A southbound one collects 456 s, 146 of it in the Southland queue. Northbound has half the cars and runs at 0.3 to 0.45 of capacity, with 60 to 85% green at most signals. Arriving at random it would lose 5 to 15 s a signal.
- Blackfoot northbound: 31% on green into 58 Ave (36 s), 47% into the Glenmore ramp signal (30 s), 21% into 42 Ave (74 s).
- Review 6 said the same of 5 links. Nothing has been done because no count site depends on it: the northbound sites pass.

### 6c. Side streets into Macleod, and the cycle mix

- Unchanged from reviews 13 and 15: Heritage westbound from Flint Road meets green 16% of the time and waits 68 s; Southland westbound from Bonaventure 23% and 51 s; Southland westbound from Acadia to Fairmount 20% and 62 s.
- Still 40 plans at 150 s, 33 at 120 s and one at 122 s.

### 6d. Fix

1. **A paper offset search, no simulation needed.** The diag run already holds every car's crossing time at every signal. For each wave signal, slide its offset from −75 to +75 s and recompute who meets a green, both directions, holding the upstream departures as measured. Keep the southbound band; take any shift that lowers northbound delay without raising southbound. Most Macleod greens are 100 to 128 s of 150 and the southbound band needs about 55, so there is slack at 10 of 17 signals.
2. Judge it on corridor travel time from the diag seed (`drive_trips.py` already has door-to-door times), not on GEH.
3. Do it after sections 1 to 3, and once, with the cycle-mix clean-up reviews 12 and 13 asked for.

---

## 7. Left turns under the new drivers

With `impatience` 0.5 a car turning on yield takes shorter gaps. Wait over the last 400 m, seed 1:

| Left turn | Arrow | Old drivers: served, wait | New drivers: served, wait |
|---|---|---|---|
| Macleod southbound at Heritage | 6 s | 355, 274 s | 267, 55 s |
| Macleod southbound at 90 Ave | 6 s | 476, 179 s | 468, 78 s |
| Horton Road at Southland | 14 s | 204, 12 min | 277, 75 s |
| Southland eastbound at Macleod | 6 s | 297, 14 min | 433, 144 s |
| Southland eastbound at Bonaventure | 6 s | 226, 139 s | 180, 38 s |
| Heritage westbound at Flint Road | 6 s | 317, 100 s | 292, 35 s |
| Macleod southbound at 58 Ave | 6 s | 383, 83 s | 381, 70 s |

- **Review 15 action 4 and review 16 action 3** (left arrows at Macleod & 58 Ave and Heritage, lead-lag at 58 Ave) were written for the old drivers. Both lefts now pass their cars with a wait of about a minute. Drop them from the list.
- **Is the yield too generous now?** At 58 Ave 381 cars/h turn left through 1,468 oncoming cars in three lanes on 92 s of yield and a 6 s arrow; handbook gap acceptance gives about 300. At Heritage the model is below the handbook figure. So it is in the right range, a little high where three lanes are crossed. The counts there are lower than the plan (203 at 58 Ave), so it costs nothing today.

**The five that still fail:**

| Left turn | Count | Served | Wait | Why | Fix |
|---|---|---|---|---|---|
| Macleod northbound at Southland | 290 | 282 | 16 min | 10 s arrow | Section 3 |
| Macleod northbound at Glenmore | 294 | 232 | 7.8 min | 14 s arrow, 1,839 oncoming | Section 5 |
| 42 Ave westbound at Macleod | 217 | 373 | 5.6 min | No arrow at all, 40 s of yield | Split the 42 Ave phase: westbound first with its left on an arrow |
| Elbow northbound at Sifton | – | 372 | 3.7 min | 10 s arrow for a plan of 385 | Re-estimate with the Elbow refit |
| 94 Ave westbound at Macleod | – | 13 of 296 | never | Macleod southbound is standing where it wants to turn in | Goes with the Southland queue |

**One setting behind this.** `estimate_timings.py` line 40 credits a yielding left with 1,400 cars per lane per hour whatever is coming the other way (`SAT_PERMISSIVE`), so the LP sees no need for more than the 6 s minimum arrow. `--gap` rates it by the oncoming flow. Its help text says "tested: worse, 27% vs 38%"; that test was three demands and two driver settings ago. Retest it on the refit v2, and only for lefts that cross three or more lanes.

---

## 8. Give-ways just before a signal

**What r20 settled.**

| Arm (range over seeds) | GEH<5 | Never got in | Moved on | Collisions |
|---|---|---|---|---|
| `r20_oldnet` | 56 to 59% | 1,845 to 1,932 | 162 to 190 | 31 to 37 |
| `r20_fix` (section 1) | 48 to 53% | 1,831 to 2,209 | 306 to 344 | 26 to 36 |
| `r20_noblock` (`--ignore-junction-blocker -1`), seeds 2 to 4 | 18 to 22% | 9,162 to 12,154 | 1,787 to 2,047 | 5 to 10 |

- **The option has to stay at 20.** Without it the model locks up. So each place has to be fixed in the network.
- **39 Ave SE.** Removing the two service stubs did not merge the pieces: other roads still meet at those nodes. The approach is still four pieces (4.1, 30.9, 11.0 and 11.9 m), and Burnsland Road still joins 58 m before the stop line. The red queue there is about 118 m a cycle, so it still stands across the junction. Collisions on `-254096346#4`: 14 before, 5 after. That is enough of a gain to keep; the last 5 need the 39 Ave demand fixed (555 planned against a count of 204, review 14), which shortens the queue.

**Where else a side road joins inside the red queue.** I listed every give-way junction within 60 m upstream of a stop line, with the side road's flow and the length of queue one red builds:

| Signal approach | Side road | Distance to the stop line | Side flow | Queue per red | Collisions, `r19_late` seed 1 |
|---|---|---|---|---|---|
| 39 Ave SE at Macleod | Burnsland Road | 58 m | 56/h | 118 m | 14 |
| 58 Ave at Elbow Drive | link `48235629#1` | 9 m | 319/h | 41 m | 0 |
| 58 Ave SW at 1A Street | 2 Street SW | 45 m | 173/h | 30 m | 0 |
| Elbow group, `1531877323` | `39596527#0` | 18 m | 85/h | 33 m | 0 |
| 53 Ave SW at Macleod | 2 Street SW (two legs) | 30 m | 61 and 29/h | 30 m | 0 |
| 99 Ave SE at Macleod | node `4847720205`, link `492794677` | 49 m | – | – | 3 |

- 50 side entries in all carry 20 cars/h or more. Only 39 Ave SE, 75 Ave and 99 Ave SE have collisions. The 58 Ave at Elbow one is the next to watch: the side link is busier than the road it joins.
- The other collisions in the run: 6 in the Elbow queue (section 4), 5 rear-end taps in the Glenmore weaves, 2 on Macleod.

**What collisions cannot tell you.** SUMO does not check for crashes between crossing streams inside a junction unless asked (`--collision.check-junctions`). So the missing all-red and short yellows (review 13) cannot show up in this count however the drivers are set. If all-red is ever added, turn that check on for one diag seed first to see what is there.

---

## 9. Timing settings chosen on an older demand or older drivers

| Where | What it says | State now |
|---|---|---|
| `HAND_PHASES`, Macleod & 39 Ave (lines 95 to 101) | Southbound left lead; northbound lag rejected at "47% vs 50%" | Tested on 3 then 5 seeds with the old drivers. The lead is 33 s for a plan of 348; the count is 169. The 39 Ave phase is 53 s for 590 cars from the east leg; the count is 204. Macleod through gets 52 s where the counts would allow about 90. Not wrong for today's plan; wrong the day the 39 Ave demand is fixed |
| `--gap` help text (line 357) | "tested: worse, 27% vs 38%" | Section 7. Retest |
| `--hour 0` help text | "tested: worse" | Same age. Low value; leave, but do not quote it |
| `--sparse` | "untested pending the new demand" | Still untested. It would shorten the 14 s side phases at 46 Ave, 71 Ave and 75 Ave, which serve about 20 to 100 cars an hour |
| `DEFAULT_WAVE`, 40 and 60 km/h | Set from the old runs' speeds | Still right (section 6a) |
| `variants/timings_r17e_fix43.add.xml` | The refit's plan | For the helper's network, not main's (review 18), and sized for 1,166 on Blackfoot (section 2b). Do not reuse |
| `variants/timings_odtp*.add.xml`, `timings_ctrl`, `timings_r13_sbprot` | Old plans | For networks that no longer exist. Delete or move to an `old/` folder |
| `rebuild.py` line 44, `DEMAND_SRC` | `demand_odtp.rou.xml` | Every rebuild sizes the signals from the pre-refit plan with 21.8% of routes repaired. When the refit is adopted this line has to change with it |

---

## Which failing sites a signal can reach today

| Sites | Simulated against plan | Cause | Section |
|---|---|---|---|
| MACLEOD17 N | −220, passes 2 of 5 | Northbound left arrow at Southland | 3 |
| ELBOW5 A, ELBOW4 B | −126, −31 | Lane feed at 50 Ave; Elbow group split | 4, 2c |
| MACLEOD16 S, 17 S | −632, −384 | Southland left queues; demand first | 3 |
| GLENMORE7 B and 8 B, the three 42 Ave eastbound, ELBOW3 B, 5 B, 6 B, MACLEOD14 S, BLACKF4 B, 5 B | −180 to −715 | Cars waiting outside at the Elbow entrance | Not a signal |
| 17 others | 0 | The plan is short | Not a signal |

So the signals can win about 2 sites today. Their larger part is at the refit: they decide whether the cars it adds can get through.

## The five most valuable next actions

1. **Add node `13151619503` to the 75 Ave join, add the stop in `rebuild.py`, commit the rebuilt signal file, rerun the fix arm** (section 1). Until then main builds a 51% model.
2. **One signal file from counts for all 5 refit builds** (`--design max`, section 2d), with the turning counts at Glenmore & Macleod, Blackfoot & 58 Ave, Macleod & Heritage and Macleod & 58 Ave given to the refit as targets (section 5).
3. **The Elbow at 50 Ave connection line** (section 4). One line, +1 to +2 sites, 6 collisions.
4. **Southland hand phases with the refit, then the driver A/B again on the refit demand** (section 3).
5. **The paper offset search for northbound Macleod and Blackfoot** (section 6d), after the rest.

## Not checked

- Nothing was simulated. Every "expected" is from the plan, the counts, the lane data and the logs.
- Car-level numbers are from seed 1 of each run. Site numbers are 5-seed means.
- The turning counts are matched by `tmc_turns.match()`. Review 4 found mislabels in an older version of it; I spot-checked Southland, Glenmore, 39 Ave, 58 Ave and Heritage by hand and they agree with the raw counts.
- The counts are single days from 2018 to 2026. As design volumes for a signal they are still far closer than the plan.
- The real signal timings. Everything here is against counts and against the model's own demand.
- Whether adding the node to the join gives a clean cluster. It needs one build and a look at the link table.
- The gap-acceptance figures are handbook arithmetic (critical gap 4.5 s, follow-up 2.5 s), good to perhaps 20%.
- The lane layout at Elbow & 50 Ave and at 42 Ave & Manhattan against the photo. Review 11 set the stop-line lanes; I only read how the network feeds them.
- The scripts for this review are in the session scratch folder `r19` (a temp folder; copy them if they should be kept).
