# Independent review 14 of the Macleod calibration: aerial ground truth for the backlog junctions, and the demand behind the remaining 2,299

Dec 23, branch `review-14`, cut from main `9446a71`.

## What I had, and what I did

- **Read first:** the calibration log; reviews 9, 11, 12 and 13 in full; the earlier ones (1 to 8, 5b, 5c, 10) by their summaries and "not covered" lists. Where a finding repeats one of them I say so.
- **Run measured:** `sim/macleod/runs/exp/r13_sbprot_s1..3` (the 50% model): `ed.xml`, `ed15.xml`, `stats.xml`. The committed `timings_estimated.add.xml` is byte-identical to `variants/timings_r13_sbprot.add.xml`. There is no summary, tripinfo or lane output, so nothing below is by lane.
- **Demand:** `sim/macleod/demand.rou.xml`, 60,799 departures 15:00–17:00, 31,838 of them 16:00–17:00. "Plan" for a road or a turn means cars in the 16–17 departures whose route uses it.
- **Turning counts:** the CalTRACS file `data/raw/tmc.json` (190 junctions, in the demand helper's worktree; it is gitignored and not in the main checkout's `data/raw`). A planned turn is measured by where a route enters and leaves a 90 m circle round the count point, so slip lanes are included.
- **Photo:** City `CurrentOrthophoto` ImageServer (July and August 2025, 7.5 cm). 30 picture requests (2 refused for size) and 2 service reads. Overviews at 14–22 cm per pixel, zooms at 5.5 cm, and straightened approach strips at 8 pixels per metre with a 10 m ruler whose zero is the downstream end of the last network edge (review 11's method, junction interiors included). Lengths are good to about 5 m.
- **No SUMO runs.** Python and sumolib only.
- **Crop files** are in `C:\Users\USER\AppData\Local\Temp\claude\s\455091824081\scratchpad\r14` (a temp folder; copy them if they should be kept). `*_net.png` is the same crop with the network drawn on it.
- **Lane strings** run kerb to median (SUMO lane 0 first): `r` right, `s` straight, `l` left.

## Summary, ranked

| # | Finding | Kind | Backlog or sites |
|---|---|---|---|
| 1 | Macleod & Southland: the plan sends 3,841 turning cars an hour through a junction where the City counted 1,739. The southbound left is 483 against a count of 102 (4.7×). With the counted turns, protected arrows fit in the 150 s cycle; with the planned turns they cannot | Demand | 594 not inserted (26%); MACLEOD16 S, 17 S, SOUTHL5 A, 6 A, 7 A |
| 2 | Elbow group: the loop is a real jug-handle, about 55 m long and two lanes wide, so the short links are real. The network wires its lanes the wrong way round, so everything shares one lane. The demand through it is not real: 371 cars/h go from Elbow Drive to Glenmore by way of Lansdowne, 42 Ave and Blackfoot (6.3 km for 2.9 km), and Lansdowne carries 594/h against a count of 130 | Network and demand | 1,567 not inserted (68%); 6 to 8 Elbow and Sifton sites |
| 3 | 39 Ave SE crosses the LRT and freight tracks at grade 90 m east of Macleod. The network has no crossing. The plan sends 555 cars/h west over it to Macleod (count 204, with "backup due to train" noted) and only 63 down the 42 Ave slip to Macleod northbound (count 427) | Route choice, network | 42AVS2B B (GEH 18.8); 46 + 18 s of side green at Macleod & 39 Ave |
| 4 | Top-20 OD check: two U-shaped pairs (839 cars/h), one pair born on the 2.4 m link (413/h) and four local point sources (1,191/h). 5.2% of all trips are more than twice as long as the straight line between their ends | Demand | Blackfoot sites, Southland backlog |
| 5 | Lane fixes from the photo: 39 Ave SE southbound at 42 Ave has two lanes, not one; Sifton eastbound has a right lane and a left lane; Macleod northbound and Southland eastbound each have one through lane too many at the Southland stop bar; the "plaza" phase at 39 Ave is two driveway stubs | Network | 42 Ave eastbound sites; signal sizing |
| 6 | Local-street share is fine: 7.1% of vehicle-km planned, 7.5% simulated. What is not fine is where trips start: 13 local edges start 100 or more cars an hour each, 2,269 in all | Demand | – |

The score I measure on these files is 37 of 73 sites on the 3-seed mean (36 / 37 / 37 by seed), which matches the log's 50%.

---

## 1. Where the 2,299 are now

Seed 1: 60,831 loaded, 58,457 inserted, 2,342 waiting; 244 teleports (116 jam, 51 yield, 53 wrong lane); 24 collisions. The 3-seed mean of planned minus inserted is 2,299, the same as the log, so the table is complete.

| Edge | Road | Planned, 2 h | Inserted (seeds) | Not in | Share | Starts failing |
|---|---|---|---|---|---|---|
| `465120934#0` | Elbow Drive SB, north edge | 1,650 | 377 / 334 / 362 | 1,292 | 56% | first 15 minutes |
| `39596528#0` | 2.4 m link in the Elbow loop | 819 | 536 / 567 / 530 | 275 | 12% | first 15 minutes |
| `-16706412` | Adams Crescent SE | 552 | 208 / 215 / 243 | 330 | 14% | 15:30 |
| `1340646383` | Southland Drive EB, west edge | 1,273 | 1,081 / 1,059 / 1,072 | 202 | 9% | 16:15 |
| `32097096#0` | Burnsland Road SE | 246 | 141 / 133 / 151 | 104 | 5% | 15:15 |
| `16680407#9` | Horton Road SW | 529 | 482 / 529 / 472 | 35 | 2% | 16:15 |
| `-1557527882#2` | 94 Avenue SE | 45 | 16 / 20 / 19 | 27 | 1% | 15:15 |
| `204201284#0` | Macleod SB, north edge | 4,941 | 4,894 / 4,941 / 4,939 | 16 | 1% | 16:30 |
| `-464574224#0`, `201498657#5` | 54 Ave SW, 4 Street SW | 180 | | 18 | 1% | |

By group:

| Group | Not in | Share | Against review 12 (r11) |
|---|---|---|---|
| Elbow / Sifton / Riverdale | 1,567 | 68% | 1,555 (57%): unchanged |
| Macleod southbound into Southland (Adams, 94 Ave, Southland west, Horton) | 594 | 26% | 592 (22%): unchanged |
| Macleod & 39 Ave (Burnsland, Macleod north edge) | 120 | 5% | 233: the north entrance is fixed, Burnsland is not |
| Blackfoot north entrance via 42 Ave | 0 | 0% | 282: fixed by review 12's lanes and review 13's plan |
| Others | 18 | 1% | |

**Reading.** Reviews 12 and 13 cleared the signal-made queues at 39 Ave and 42 Ave (about 400 cars). What is left is 94% in two places, and both are demand faults sitting on top of one network fault each. Fixing the Elbow group alone leaves about 730 and still fails the gate (about 600); the Elbow group and Southland together leave about 140.

## 2. Macleod & Southland

### 2a. The photo, all four legs

Crops: `southland_macleod_ov.png`, `strip_southland_1425971197_0.png` (SB), `strip_southland_459807829_0.png` (NB), `strip_southland_459807827_0.png` (EB), `strip_southland_202588225_0.png` (WB).

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | **One** left lane, full width from about 170 m (ten cars queued to 95 m). 3 through. Kerb lane with right arrows; it runs back past 300 m, so the road is 4 lanes from 170 to 300 m. No slip: rights turn at the bar | `r\|s\|s\|s\|l`, 5 lanes from 243 m; 3 lanes from 243 to 318 m (`1443991191#6`, `#4`) | Lanes at the bar match. Bay 70 m too long (harmless). One lane short from 243 to 318 m |
| NB | **One** left lane from about 135 m (eight cars to 70 m). 3 through. Kerb lane with right arrows at 132, 90 and 48 m leaves on the slip 30 m before the bar | `459807829#0`: **4** through lanes and the left, after the slip has left | **One through lane too many at the bar** |
| EB | **Two** left lanes, full width for 60 m (queues of 4 and 7), fed by one wide lane from 60 to about 128 m. 2 through. Kerb lane leaves on the slip about 30 m before the bar | `459807827#0`: **3** through and 2 left; `459807814` 6 lanes from 60 to 128 m | **One through lane too many at the bar**; `459807814` one too wide |
| WB | **Two** left lanes for about 90 m. 2 through. Kerb lane to the slip | `202588225#0` `s\|s\|l\|l`, 5 lanes to 104 m | Match |

- All four lefts are real, and each has its own lane or lanes. Nothing in the layout calls for more left capacity than a single lane north–south and a pair east–west.
- `AERIAL_LANES` has `"459807827#0": "r|s|s|l|l"`, but the right turn is on the slip, so lane 0 came out as a third through lane. The same happened northbound.

**Patch entries.**

```python
# Review 14: Macleod & Southland. The kerb lane leaves on the slip before the bar.
AERIAL_LANES.update({
    "459807829#0": "s|s|s|l",      # Macleod NB at Southland: 3 through + left (net had 4 through)
    "459807827#0": "s|s|l|l",      # Southland EB at Macleod: 2 through + 2 left (net had 3 through)
})
AERIAL_NUMLANES.update({"459807814": 5,                      # Southland EB, 60-128 m: R|s|s|l|l, not 6
                        "1443991191#6": 4, "1443991191#4": 4})   # Macleod SB kerb lane runs back past 300 m
AERIAL_CONS += [
    ("1269875223", "459807829#0", [(1, 0), (2, 1), (3, 2), (4, 3)]),   # lane 0 keeps the slip 52559303
    ("459807814", "52559296", [(0, 0)]),
    ("459807814", "459807827#0", [(1, 0), (2, 1), (3, 2), (4, 3)]),
]
```

High confidence on the lane counts at the two stop bars; medium on `459807814` (the feeder lane is about 6 m wide and unmarked).

### 2b. The planned turns against the count

CalTRACS "MACLEOD TR S & SOUTHLAND DR SE", Aug 15, 2024, 4–5 pm. Cars per hour.

| From | Left: count / plan | Through: count / plan | Right: count / plan | Approach: count / plan |
|---|---|---|---|---|
| North (Macleod SB) | **102 / 483** (4.7×) | 1,716 / 1,594 | 146 / 509 (3.5×) | 1,964 / 2,586 |
| South (Macleod NB) | 290 / 406 (1.4×) | 1,314 / 934 | 199 / 572 (2.9×) | 1,803 / 1,912 |
| East (Southland WB) | 319 / 471 (1.5×) | 593 / 540 | 106 / 434 (4.1×) | 1,018 / 1,445 |
| West (Southland EB) | 241 / 451 (1.9×) | 550 / 339 | 336 / 515 (1.5×) | 1,127 / 1,305 |
| All | 952 / 1,811 | 4,173 / 3,407 | 787 / 2,030 | 5,912 / 7,248 |

- Review 12's "2–4×" holds for the lefts as a group (1.9×) and understates the worst one. **The rights are worse than the lefts: 2.6× as a group.** 53% of the planned cars turn here; 29% of the counted ones do.
- The plan is 23% over the count on the whole junction and 32% over on the southbound approach, where the simulation passes 1,274 of 2,586.
- The count agrees with the audited link targets round it: out to the south 2,371 against MACLEOD17 S 2,580; northbound in 1,803 against MACLEOD17 N 1,900; westbound in 1,018 against SOUTHL6 B 962. So it can be used at its own level.

**Where the extra turns come from.** Three of the top 14 OD pairs end on the Macleod south exit and reach it by a turn at or beside this junction:

| Cars/h | From | Turn it adds | Count check |
|---|---|---|---|
| 300 | Bonaventure Drive SE (`202588222#2`) | Southland WB left to Macleod SB | Bonaventure & Southland (2018): the right turn onto Southland WB is 77; the plan has 312 |
| 278 | Adams Crescent SE (`-16706412`) | 94 Ave WB left onto Macleod, then SB through | A residential crescent. The photo (`strip_m94_-16680421_3.png`) shows one lane on 94 Ave SE, as in the network |
| 275 | Horton Road SW (`16680407#9`) | Southland EB right to Macleod SB | Horton & Hull (2024): 147 southbound on Horton in total |

These 853 cars/h are how the sampler makes MACLEOD17 S (2,580) out of MACLEOD16 S (2,290). The count makes it with 336 from the west, 319 from the east and 1,716 straight on.

**Proposed turning targets** (the count, to be given to routeSampler as `edgeRelation` targets for this one junction, 4–5 pm; scale the other hours by the site profile):

| Movement | Edges | Target |
|---|---|---|
| SB left | `1425971197#0` → `199122215#0` | 102 |
| SB through | → `459807825#0` | 1,716 |
| SB right | → `251360066#0` | 146 |
| NB left | `459807829#0` → `251360066#0` | 290 |
| NB through | → `459807823#0` | 1,314 |
| NB right (slip) | `1269875223` → `52559303` | 199 |
| WB left | `202588225#0` → `459807825#0` | 319 |
| WB through | → `251360066#0` | 593 |
| WB right (slip) | `1425971201#1` → `52559304` | 106 |
| EB left | `459807827#0` → `459807823#0` | 241 |
| EB through | → `199122215#0` | 550 |
| EB right (slip) | `459807814` → `52559296` | 336 |

The log says full turn targets everywhere collapsed the pool. That is a different thing from 12 targets at the one junction that holds a quarter of the backlog. If even that is too much for the sampler, give it only the four lefts and four rights as upper bounds and cap the three point sources above at 40/h (Adams), 150/h (Horton) and 80/h (the Bonaventure right).

### 2c. What the signal can do with each

Now: 76 s Macleod through, 10 s north–south arrows, 38 s Southland through, 6 s east–west arrows; every left also runs on yield (the two dual lefts included).

| | Counted volumes | Planned volumes |
|---|---|---|
| North–south lefts, protected only, 1,800/h per lane | 28 s (NB 290) | 44 s (SB 483) |
| Macleod through (SB, 3 lanes) | 52 s | 48 s |
| East–west dual lefts, protected only | 17 s (WB 319) | 24 s (WB 471) |
| Southland through, or the walk across Macleod | 38 s | 38 s |
| **Sum, yellows included** | **135 s** | **154 s** |

With the counted turns the junction works at about 0.9 with protected lefts and no yield. With the planned turns no plan fits. This is why longer arrows and gap-acceptance both lost: the fault is in the demand. Change the demand first, then make all four lefts protected only (`HAND_PHASES`, as at 39 Ave) and let the sizing step give each arrow its own volume.

## 3. The Elbow Drive / Sifton / Riverdale group

Crops: `elbow_group_ov.png`, `elbow_south_jn.png`, `elbow_south_zoom.png`, `elbow_north_zoom.png`, `strip_sifton_465120934_0.png`, `strip_sifton_471673168_1.png`, `strip_sifton_46786905_0.png`.

### 3a. What is on the ground

South of the river bridge Elbow Drive runs straight through two signals 95 m apart, with a **jug-handle on each side**:

- **West loop** (`464891509#1`, `#2`, `39596528#0`, then `39596528#1` or `464891514#0`). It leaves the north signal, curves round a grass island and comes back to the south signal. It is **two lanes wide for its whole length, about 55 m**, with a dashed line. Riverdale Avenue eastbound joins it at the top behind a small island. At the bottom a painted gore splits it: the **outer lane** runs on south, past a crosswalk, and merges into Elbow southbound (and turns right into Lansdowne Avenue west); the **inner lane** goes to a stop bar facing Elbow Drive, to cross to Lansdowne Avenue east or turn left.
- **East loop** (`39596527#0`, one lane) and a one-way northbound roadway (`17619550`, `1531877323`) that brings Lansdowne Avenue and the loop to the north signal.
- **Elbow Drive itself:** 2 lanes southbound and 3 northbound between the signals, 2 + 2 on the bridge.

So the answers to the two questions:

- **The 2.4 m link is real** as a piece of road: it is the 2 m of the loop between the gore and the Lansdowne west corner. It is not a place a trip can start.
- **The one-lane 3–33 m link is real as a road but is not one lane.** The loop is two lanes. Its pieces are short because the junction boxes take up most of its 55 m.

Everything else matches: lane counts on the bridge, the straight link `-464891516#2` (2 lanes), the northbound left lane at Sifton (about 90 m, six cars queued), no approach from Lansdowne east into the south signal (the yellow line there is a one-way edge line).

### 3b. The wiring fault

| Lane of the loop (`464891509#2`) | Photo | Network |
|---|---|---|
| Outer (lane 0) | On south: Elbow SB merge, and right into Lansdowne west | Lansdowne west only (0 planned cars) |
| Inner (lane 1) | To the stop bar: across to Lansdowne east, or left | Everything: the SB merge **and** the stop bar |

- Elbow traffic enters the loop into lane 1 only (`464891509#1` is one lane, wired to lane 1). Riverdale enters into lane 0 and must change lanes within 23 m.
- So the 648 cars/h planned for the merge and the 506 planned for the crossing share one lane behind two different greens (56 s and 44 s of 150). The loop passes 148 of 741.

```python
# Review 14: Elbow Dr west jug-handle (2 lanes, ~55 m). Outer lane runs on to the SB merge
# and Lansdowne west; inner lane goes to the stop bar. The net had every movement on lane 1.
AERIAL_NUMLANES.update({"39596528#0": 1})
AERIAL_CONS += [
    ("464891509#1", "464891509#2", [(0, 0), (0, 1)]),
    ("39596522", "464891509#2", [(0, 0), (0, 1)]),          # Riverdale EB into the loop
    ("464891509#2", "39596528#0", [(0, 0)]),
    ("464891509#2", "464891514#0", [(1, 0)]),
    ("39596528#0", "32097788", [(0, 0)]),
    ("39596528#0", "39596528#1", [(0, 0)]),
]
# Sifton Blvd EB at Elbow: a right lane and a left lane for the last ~30 m (right arrow painted)
AERIAL_LANES.update({
    "471673168#1": "r|l",
    # Elbow SB at Sifton: 2 lanes and a concrete median; the net's lane 2 is a U-turn-only lane
    # on the entrance edge, where departLane="free" puts cars
    "465120934#0": "rs|s",
})
```

High confidence on all of these. The Sifton lanes matter as soon as Sifton is fed: 93% of its cars turn right, and one left-turner now blocks them.

### 3c. The demand through the group

| Movement | Count, 4–5 pm | Plan | Source |
|---|---|---|---|
| Sifton EB into Elbow (right / left) | 421 / 34 | 0 / 0 | Elbow & Sifton, Sep 4 (excluded for level by review 7; used here for shares). Sifton & 38 Ave, 2015: 533 |
| Elbow NB left into Sifton | 632 | 385 | same |
| Elbow SB into the loop at the north signal | – | 727 of 867 | |
| Elbow SB straight on (`-464891516#2`) | – | 140 | |
| Lansdowne Ave, away from Elbow, at Crescent Blvd | **130** | **594** (4.6×) | Crescent & Lansdowne, Oct 22, 2024 |
| Lansdowne Ave, toward Elbow | 300 | 260 | same |

Three OD pairs make the pattern:

| Cars/h | Pair | What it is |
|---|---|---|
| 371 | Elbow north entrance → Glenmore west exit (`276917739`) | Route: Elbow, the loop, Lansdowne, Crescent Blvd, 42 Ave SW, 42 Ave SE, Blackfoot SB, Glenmore WB. **6.3 km to end 2.9 km away, 500 m east of Elbow Drive.** The crop cuts the Elbow–Glenmore interchange, so the only way to that exit is round by Blackfoot. A real driver stays on Elbow Drive |
| 413 | Born on the 2.4 m link → Elbow south exit | The sampler's make-up for the pair above: Elbow southbound through trips with no entrance left to start from |
| 385 | Elbow south entrance → Sifton WB | Real (count 632) |

**Fix, for the demand helper.**
1. Move the 371 to "Elbow north entrance → Elbow south exit (`-200345622#6`)", on `-464891516#2`. Remove the 413 born on the link. ELBOW6 B is then met by real through trips.
2. Feed Sifton eastbound from the map edge at 455–650/h, 93% right.
3. Cap Lansdowne eastbound (`4868585#0`) at about 150/h.
4. No trip starts on `39596528#0`, `464891509#1`, `#2`, `39596528#1` or `464891514#0`.
5. Then re-estimate the three signals. The south one gives Elbow Drive 38 s of 150 today and the loop 100 s, because it was sized from this demand. Sifton eastbound has 6 s of 120.

**One target to check.** ELBOW4 A (southbound on the bridge) is 1,625 and ELBOW3 B (the entrance north of Sifton) 867. The 758 between them can only come from Sifton, whose own target is 653 each way and whose counts are 455 (2026) and 533 (2015). The Sep 4 count has the bridge at 46% southbound; the target file has 60%. With flow kept whole, ELBOW4 A is about 1,290–1,480 and ELBOW4 B about 1,250–1,440. Until that is settled ELBOW4 A cannot pass whatever the demand does.

## 4. Macleod & 39 Ave, and 42 Ave at 39 Ave SE

Crops: `macleod39_ov.png`, `macleod39_zoom.png`, `strip_m39_464665346_1.png` (SB), `strip_m39_464665350_1.png` (NB), `strip_m39_-254096346_1.png` (39 Ave SE), `42ave_39ave_ov.png`, `strip_4239_-198384136_2.png`, `strip_4239_254096346_11.png`, `macleod42_ne.png`, `strip_38A_to_macleod.png`.

### 4a. Layout

| Item | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | 3 through and a left bay behind a solid line, about 95 m; 4 lanes upstream (the fourth serves the median opening at 38A Ave) | `rs\|s\|s\|l`, 4 lanes | Match |
| Macleod NB | 3 through and a left bay, about 100 m | `rs\|s\|s\|l`, 4 lanes to 104 m | Match |
| 39 Ave SW (west leg) | 1 lane each way | 1 | Match |
| 39 Ave SE (east leg) | 1 wide lane each way (about 6.9 m) | 1 | Match |
| **Level crossing** | **The LRT and freight tracks cross 39 Ave SE 88 to 107 m east of the stop bar**, with crossbucks and keep-clear boxes | Nothing: no rail edge, no crossing node | **Missing** |
| "Plaza" legs `-482385667`, `1450412539` | Two driveway mouths at the corners of car lots. No signal heads face them | Two legs of the signal, with their own 14 s + 4 s phase | **Not a phase** |
| 38A Ave SE (Burnsland's way out) | Unmarked side street, stop-controlled, at a median opening 105 m north of the bar | Left turn across 3 lanes of Macleod NB allowed | Match, but see 4c |

- **Split phase:** both Macleod lefts have their own bay, so nothing in the layout asks for split phases. Reviews 12 and 13 were right to run the two directions together with protected lefts.

### 4b. The route choice

| Movement | Count | Plan | Source |
|---|---|---|---|
| 39 Ave SE WB at Macleod, all | **204** | **555** | 39 Ave & Macleod, Aug 2, 2024 (excluded for level; the count sheet notes "Backup on East leg observed due to train") |
| – of it, right to Macleod NB | 96 | 421 | same |
| 39 Ave SE WB at Manchester Rd | 233 | 584 | Aug 29, 2025 (excluded for level) |
| 39 Ave SW EB at Macleod (west leg) | 31 | 247 | Aug 2, 2024 |
| 42 Ave WB at 39 Ave SE: right into 39 Ave | **152** | **583** | 39 Ave & 42 Ave, June 30, 2022 |
| 42 Ave WB at 39 Ave SE: straight on | 898 | 539 | same |
| 42 Ave WB at Macleod: right, on the slip `132985468` | **427** | **63** | Macleod & 42 Ave, Aug 23, 2022 |
| 42 Ave WB at Macleod: left / through | 217 / 260 | 403 / 44 | same |

- About 430 cars an hour that really stay on 42 Ave and take the slip onto Macleod northbound are planned across the tracks on 39 Ave SE. Their origins are far away: 143 from the Glenmore west entrance, 108 from the ramp `9608497`, 88 from the 58 Ave stub. With no crossing in the network, 39 Ave is the faster path on paper.
- Even allowing for the two excluded counts being low days, the east leg is planned at more than twice its count, and the west leg at eight times.
- Effects: 42AVS2B B (`127619001#2`, target 940) has 510 planned and 445 simulated; the 39 Ave pair takes 46 s of every cycle at the corridor's first signal.

**Fix.**
1. Put the crossing in. The simplest form: make the node at the west end of `-254096346#5` a two-phase fixed signal that stops the road about a quarter of the time (for example 40 s in 150 s; about 24 trains an hour in the peak at 35–40 s each is my assumption, not a measurement). Give the same edge a travel-time penalty in the router so planned routes see it.
2. Turn targets or caps for the sampler: `-254096346#1` at 230/h, `4450427#1` at 40/h, `132985468` at 427/h, and `-198384136#2` → `-254096346#13` at 152/h.
3. Remove the driveway stubs and their phase:

```python
# Review 14: the "plaza" legs at Macleod & 39 Ave are driveway mouths, not signal legs
# (0 planned, 0 simulated cars; 18 s of every 150 s cycle). New list, applied with
# netconvert --remove-edges.explicit in the aerial pass; then drop phase 4 from HAND_PHASES.
AERIAL_REMOVE = ["482385667", "-482385667", "1450412539", "-1450412539"]
```

4. With side volumes of 204 and 31 the 39 Ave phase needs about 30 s (the walk across Macleod sets it). Macleod then has about 30 s more per cycle than now.

### 4c. Burnsland Road (104 not inserted)

All 135 cars/h born on Burnsland Road go by 38A Ave and turn **left out of a stop sign across three lanes of Macleod northbound** (1,926/h), 105 m before the 39 Ave stop line. That turn exists, but nobody makes it 135 times an hour. Cap the source at about 30/h, or send it to the 39 Ave SE signal.

### 4d. 42 Ave at 39 Ave SE

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| 39 Ave SE southbound | **2 lanes for the last 72 m**, left arrows painted in the median-side lane | `254096346#11`: 1 lane, 74 m, carrying left (392/h), right and through | **One lane short** |
| 42 Ave WB | 2 lanes, both with a five-car queue to 55 m; a keep-clear box in the inner lane | `r\|s` (review 12) | Through uses both lanes |
| 42 Ave EB | 2 lanes | 2 | Match |
| South leg | A loading yard gate and a crosswalk | Driveway edges | Match |

```python
# Review 14: 42 Ave at 39 Ave SE
AERIAL_LANES.update({
    "254096346#11": "rs|l",        # 39 Ave SE SB: 2 lanes for 72 m, left arrows in the median lane
    "-198384136#2": "rs|s",        # 42 Ave WB: both lanes go through (review 12 had r|s)
})
AERIAL_CONS += [
    ("-198384136#2", "-127619018#9", [(0, 0), (1, 1)]),    # also feeds lane 1 (review 13's unfed lane)
    ("-198384136#2", "-254096346#13", [(0, 0)]),
]
```

High confidence on the southbound two lanes. `rs|s` is right for the road; it only becomes safe once the right turn is back near its count of 152, so apply it with fix 2 of 4b, not before.

## 5. OD sanity: the top 20 pairs

The 20 largest pairs hold 11,253 of the 31,838 trips. Thirteen are plain: Glenmore end to end (3,325 and 1,181), Glenmore to its ramps, Macleod to Glenmore and to Heritage, Elbow end to end. (One of them, 231 cars/h from the Glenmore east entrance to the Manhattan slip, is 4.0 km for 1.9 km and worth a look.) Seven are not:

| Cars/h | Pair | Problem |
|---|---|---|
| 468 | Ramp `9608497` (Glenmore WB to Blackfoot NB, a map-edge entrance) → Blackfoot south exit | **A U-turn:** north on Blackfoot, round by 53 Ave SE, south on Blackfoot past Glenmore again. 4.6 km for 2.0 km. The ramp starts 1,282 cars/h in all and has no count on it, so the sampler uses it as a free source for the Blackfoot southbound sites |
| 413 | The 2.4 m link → Elbow south exit | Section 3c |
| 371 | Elbow north → Glenmore west, by 42 Ave and Blackfoot | Section 3c |
| 338 | Manitou Road SE (`607405284#17`, 27 m) → 3 Street SW | One 27 m industrial edge starts 338 cars/h |
| 300 | Bonaventure Dr → Macleod south | Section 2b |
| 278 | Adams Crescent → Macleod south | Section 2b |
| 275 | Horton Road → Macleod south | Section 2b |

Across all trips:

| Measure | Value |
|---|---|
| Planned route time over fastest time, free flow | median 1.00, 95th percentile 1.11. Given its ends, each route is sensible |
| Trips longer than twice the straight line between their ends | **1,650 of 31,838 (5.2%), 8.3% of vehicle-km** |
| Trips starting on an edge under 50 m or a `_link` | 6,690 (21%) on 132 edges |
| Trips starting on an edge that has a road upstream (not a map-edge entrance) | 8,368 (26%) |
| Local edges starting 100 or more cars/h | 13 edges, 2,269 trips (Manitou 338, Adams 278, Horton 275, Parkhill St 245, 3 St SE 160, 67 Ave SW 158, Burnsland 135, 62 Ave SE 135 …) |

So the routing is fine and the **choice of ends** is the fault: pairs that only exist because the crop cut a shorter way, and point sources where a neighbourhood's trips are all born on one edge.

**Fix, in `build_demand.py`'s OD pool.**
1. Drop a candidate when its length is over 1.8 times the straight line between its ends (trips over 1.5 km), or when it uses both directions of one road.
2. Give the ramp `9608497` an entrance target. Glenmore & Blackfoot (2015, kept for shares) has the movement.
3. Spread each local source over the edges of its block, with no more than about 60/h on any one residential or unclassified edge and none on an edge under 30 m (review 12 asked for the last part; 21% of trips still start that way).

## 6. Local-street share

| | Vehicle-km on residential, unclassified and service roads |
|---|---|
| Planned routes, 16–17 departures | 7.1% (residential 4.5, unclassified 2.6) |
| Simulated, 15–16 | 7.7% |
| Simulated, 16–17 | 7.5% |

- Under the 15% check, and rerouting adds only 0.4 of a point (it added 7–10 before review 10's cost rule).
- 22.7% of trips start on a local street and 23.7% end on one.
- The share is low partly because 2,299 cars, many of them local starts, never get in. Expect about 8% once they do.

## 7. Other items checked in the photo

- **Macleod & 94 Ave** (`strip_m94_*.png`): 94 Ave SE westbound is one wide lane (six cars queued at midday); the network has one. Macleod southbound has 4 lanes from at least 150 m back; the network has 4 for 83 m, then 3. Small.
- **Elbow NB at Sifton:** 2 through and a left lane of about 90 m; matches.
- **Southland at the signals each side of Macleod** (the second rows of the EB and WB strips): 2 through lanes and a left bay of about 80 m at each; matches.
- **Not looked at:** Macleod & 99 Ave, Bonaventure & Southland, the Glenmore & Elbow interchange at the crop edge, anything north of 38A Ave.

## 8. The five most valuable next actions

| # | Action | Expected effect |
|---|---|---|
| 1 | **Elbow group, network and demand together** (3b, 3c): the loop wiring, Sifton `r\|l`, Elbow SB `rs\|s`; move the 371 to the Elbow south exit, remove the 413 born on the link, feed Sifton at 455–650/h, cap Lansdowne at 150/h; re-estimate the three signals; settle ELBOW4's split | Up to 1,567 fewer not inserted (2,299 → about 730). 5 to 7 sites: ELBOW3 B, ELBOW4 B, ELBOW5 A and B, ELBOW6 B, SIFTON1 A and B. About +7 to +10 points |
| 2 | **Macleod & Southland demand** (2b, 2c): the 12 counted turns as targets (or caps on the lefts, rights and the three point sources); then protected-only lefts sized from them; the two stop-bar lane fixes (2a) | Up to 594 fewer not inserted. **With action 1 the gate passes (about 140 left of 600).** 3 to 5 sites: MACLEOD16 S, 17 S, SOUTHL5 A, 6 A, 7 A. About +4 to +7 points |
| 3 | **39 Ave SE** (4b–4d): the level crossing, caps on the east and west legs, 427 on the 42 Ave slip, driveway stubs out, 39 Ave SE southbound `rs\|l` at 42 Ave | 2 to 4 sites: 42AVS2B B (GEH 18.8), then MACLEOD13A S, 14 S or 15 S from about 30 s more Macleod green, and some of the three 42 Ave eastbound sites. The last 120 of the backlog. About +3 to +5 points |
| 4 | **OD pool rules** (5): the 1.8× straight-line filter, a target on ramp `9608497`, local sources spread and capped | Removes 1,650 U-shaped trips an hour and the 13 point sources. Frees the sampler to fill Blackfoot southbound from real entrances: BLACKF4 B, 6 B, 2A B are 300–1,070/h short in the plan. +1 to +3 points, and it protects actions 1 and 2 from the sampler making new point sources elsewhere |
| 5 | **Outputs for the next round:** one seed of every headline run with `--tripinfo-output` (unfinished trips included), lane-level edge data and turn counts at the 12 Southland movements | No points. Without it the next review still cannot say which lane a queue is in or what a signal served per movement (reviews 12 and 13 asked for the same) |

- **Together:** from 37 sites to about 47–53 of 73 (64–73%), with the gate passing after actions 1 and 2. Each freed queue sends its cars on to the next one, so the low end is the fair expectation.
- **Order:** 1 and 2 are both with the demand helper and should be one re-fit, not two. Apply the network patches of sections 2a, 3b and 4d first, so the re-fit and the timing estimate see the right lanes.
- **Still open from review 13 and not touched here:** the cycle-pair offsets, the 8 banned turns (the 42 Ave WB → Macleod NB one is served by the slip, so the ban is right and the slip target in action 3 is the fix), 5 of the 6 unfed lanes, all-red times.

## Not checked

- Anything that needs a run: every effect above is an estimate from counts, plans and lane capacity.
- Train frequency and closure time at the 39 Ave crossing.
- Whether the Sep 4 Elbow & Sifton count's direction share holds on an ordinary day; it is the only count at that junction.
- Signs, turn bans and signal phases, which the photo does not show.
