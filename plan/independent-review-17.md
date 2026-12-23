# Independent review 17 of the Macleod calibration: Glenmore weaves and merges, the last count-site checks, and honest pictures of stuck and waiting cars

Dec 23, branch `review-17`, cut from main `83f0d3f`.

## What I had, and what I did

- **Read first:** the calibration log; aerial reviews 9 and 11 in full; reviews 13 to 16 for their Glenmore, backlog and visuals sections and action lists; review 14's backlog and Elbow sections; reviews 1 to 8, 10, 12, 5, 5b and 5c by their headings, summary tables and every mention of Glenmore or `BLACKF5`. Where a finding repeats one of them I say so.
- **Run measured:** the adopted model, `r16_nolag`, 5 seeds (`ed.xml`), and its `--diag` seed 1 (`tripinfo.xml`, `lanes15.xml`, `vehroutes.xml.gz`, `stats.xml`), all in the main checkout's `sim/macleod/runs/exp/`, read-only.
- **Demand and network:** `sim/macleod/demand.rou.xml` and `macleod.net.xml` as built at `83f0d3f`.
- **Photo:** City `CurrentOrthophoto` ImageServer (July and August 2025, 7.5 cm). 1 service read and 8 pictures; 1 more request was refused for size. Each picture is a straightened strip along the network's own median-lane geometry at 7 to 8 pixels per metre, with a 10 m ruler and the ends of the network pieces drawn on it (review 11's method). Lengths are good to about 5 m.
- **No SUMO simulation.** Python and sumolib only. I ran `netconvert` three times (2 seconds each) on a scratch copy of the network to prove that the patch in section 2 builds.
- **Scripts and crops** are in the session scratchpad folder `r17` (a temp folder; copy them if they should be kept).
- **Not done:** the demand helper's items (Elbow and Sifton, Southland, MACLEOD13A N, the 42 Ave SB-left target). Where I touch them it is to pass on a number.

"Plan" for a road means cars in the 4–5 pm departures whose route uses it. Simulated numbers are for 4–5 pm. Lane 0 is the kerb lane.

## Summary, ranked

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | **GLENMORE7 B and 8 B do not lose a single car in the weaves.** All of their shortfall is cars that never got onto the map: 371 an hour that the plan starts at the Elbow Drive north entrance and sends to Glenmore westbound by way of Blackfoot. Lengthening the weaves will not move either site today | Demand | Section 1 |
| 2 | The same entrance props up the plan at 21 count sites. 12 of the 36 sites that fail in seed 1 fail only because their cars are waiting outside the map. When the helper moves those trips, GLENMORE7 B and 8 B will fail on paper unless Glenmore westbound gets about 370 to 510 real cars an hour in their place | For the helper | Sections 1c, 3c |
| 3 | The weaves and one merge are short, as review 11 measured: 116, 144 and 84 m in the network against 152, 222 and 148 m painted. They cope today (44 to 75 km/h), but the two tightest are close to the edge. A tested patch, `AERIAL_LENGTHS`, fixes all of them without moving a node | Network | Section 2 |
| 4 | The pictures still hide the model's biggest delay. At 5:00, 2,273 cars had never got onto the map and 519 had been driving over 20 minutes. Neither picture reads `tripinfo.xml`, and `--diag` writes no FCD, so no drive-it page can be made from the adopted run. Exact reading rules and wording are in section 4 | Visuals | Section 4 |
| 5 | Every one of the 73 count-site edges now has a photo check of its lanes. Two old loose ends have causes: HERITAGE5 A gets no cars because the exit beside it is not recognised as a way out of the map, and BLACKF5 B sits on the piece after the Glenmore ramp has taken its cars | Count sites | Section 3 |

---

## 1. Where GLENMORE7 B and 8 B lose cars

### 1a. The accounts, car by car

Seed 1 of `r16_nolag`. Each planned 4–5 pm car through the site is followed in `tripinfo.xml` and `vehroutes.xml.gz`.

| | GLENMORE8 B (`1525303464`) | GLENMORE7 B (`1389218070`) |
|---|---|---|
| Count | 5,119 | 3,587 |
| Plan | 4,976 | 3,587 |
| Simulated, 5 seeds | 4,535 (4,499–4,596), GEH 8.4 | 3,254 (3,241–3,277), GEH 5.7 |
| Planned cars that drove past | 4,450 | 3,202 |
| Planned cars that **never got onto the map** | **385** | **385** |
| – from the Elbow Drive north entrance `465120934#0` | 371 of 371 planned | 371 of 371 planned |
| – from Southland westbound entrance `1340646383` | 14 | 14 |
| Planned cars that left their route (off at Fairmount instead) | 141 | 0 |
| Planned cars lost on Glenmore itself | **0** | **0** |

- The other big sources all arrive in full: the Glenmore east entrance (3,096 and 2,225 planned), the Blackfoot north entrance, 58 Ave, Macleod. Their mean wait to get in is 0 to 7 seconds.
- Add the 385 back and both sites pass: 4,903 against 5,119 (GEH 3.1) and 3,634 against 3,587 (GEH 0.8).
- The 371 are review 14's detour: Elbow Drive, Lansdowne, 42 Ave, Blackfoot, Glenmore westbound, 6.3 km to end 2.9 km away. 236 of them are planned up the Blackfoot southbound ramp `4814000` and 135 round the northbound loop `45409647`. That entrance let in none of its 867 cars planned for 4–5 pm, and 368 of the 783 planned for 3–4 pm.

So review 16's action 4 ("+1 site likely, +2 possible" from the weaves) cannot deliver. Its premise, that the plan is right and the simulation loses the cars, is half true: the plan's number is right and its cars are not real.

### 1b. The lane data agrees

`lanes15.xml`, eight quarter-hours from 3:00 to 5:00. Speed limit 80 km/h throughout.

| Piece | Lanes | Cars per 15 min, per lane | Speed, km/h | Reading |
|---|---|---|---|---|
| `217100822`, east entrance | 3 | 4,521/h in total, exactly the plan | 71 | Everything gets in |
| `202727232`, weave between the Blackfoot loops (116 m) | 4 | 54–118, 394–448, 301–353, 304–358 | 62–75 | Free |
| `1570327368`, between the weaves | 3 | 299–374, 312–365, 259–323 | 48–62, 66–71, 74–76 | Free |
| `4814000`, Blackfoot southbound ramp | 1 | 240–321 (1,154/h; plan 1,400) | 52–60, 37 in the last quarter | Short of cars, not queued: 16–23 cars per km until 4:45 |
| `217651089`, weave Blackfoot ramp to Fairmount exit (144 m) | 4 | 218–317, 297–326, 293–394, 249–357 | 43–51, 47–53, 66–69, 73–75 | The two kerb-side lanes run at 55–65% of the limit. Working, with little to spare |
| `1525303464`, GLENMORE8 B | 3 | 356–441, 311–397, 242–329 | 62–65, 69–71, 74–76 | Free |
| `48238002`, exit lane to Macleod (63 m) | 4 | 293–349 in the exit lane | 44–62 | Free |
| `1389218070`, GLENMORE7 B | 3 | 162–233, 207–289, 220–320 | 66–77 | Free |

- No lane of the Glenmore westbound mainline is slower than 43 km/h in any quarter, and none fills.
- The ramp `4814000` flows at a steady 1,150 an hour from 3:15 on. It is not held back by the merge; the cars meant for it are outside the map.
- One thing to watch: in the last quarter the Fairmount off-ramp `4483124` drops to 29 km/h and 30 cars per km. It does not reach Glenmore before 5:00.

**Eastbound, for comparison.** GLENMORE8 A and 10 A pass (GEH 3.6 and 2.5), but the same entrance holds 356 of GLENMORE8 A's planned cars outside. The Macleod on-ramp merge `45409788#1-AddedOnRampEdge` (84 m) is the tightest spot on Glenmore: from 3:15 on the merge lane runs at 26–35 km/h and the lane beside it at 33–47 km/h, with up to 46 cars per km between 4:15 and 4:45. It passes 1,124 ramp cars an hour today. The plan is 1,353; 210 of the missing ones are the Elbow cars.

### 1c. For the helper: what the Elbow north entrance holds up

The 867 cars an hour planned from `465120934#0` (4–5 pm) end at: Glenmore west exit 371, Glenmore east exit 146, Elbow Drive south 140, Blackfoot north exit 103, the Glenmore-to-Blackfoot ramp `9608503` 75, Southland west 32. Only 140 stay on Elbow Drive.

They are counted in the plan of 21 sites:

| Site | Elbow-entrance cars in its plan | What happens when they are moved to Elbow Drive |
|---|---|---|
| GLENMORE7 B | 371 | Plan 3,216 against 3,587: GEH 6.4, fails |
| GLENMORE8 B | 371 | Plan 4,605 against 5,119: GEH 7.4, fails |
| GLENMORE8 A | 356 | Plan 5,466 against 5,772: GEH 4.1, passes |
| GLENMORE10 A | 146 | Plan 4,953 against 5,099: passes |
| 42AVS2 A, 42AVS2A A, 42AVS2B A | 339 each | Review 16 section 5: all three fail on paper |
| MACLEOD13A S, MACLEOD14 S | 242 each | 2,131 against 2,258 passes; 2,405 against 2,594 (GEH 3.8) passes |
| BLACKF4 B, BLACKF3 B | 236 each | BLACKF4 B falls further (2,204 against 2,820) |
| BLACKF2A A | 103 | Already short |
| BLACKF7 A, BLACKF7 B | 75 each | Already short |
| ELBOW3 B, ELBOW4 A, ELBOW5 B, ELBOW6 B | 867, 867, 286, 140 | The helper's own sites |
| MACLEOD15 S, MACLEOD16 S, SOUTHL5 B | 32 each | Small |

**What Glenmore westbound needs in their place.** By the counts, with the plan's own loop and exit volumes:

- GLENMORE8 B = east entrance 4,521 + northbound loop − southbound loop 785 + ramp `4814000` − Fairmount exit 651.
- With the Elbow cars gone the loop carries 356 and the site needs the ramp to carry about **1,680**, against 1,164 real cars planned on it now.
- `4814000` has a target of exactly 1,400 in both hours. It is one of the "one-lane ramps capped at 1,400/h as targets" in `build_demand.py` (line 907). A target is a floor as well as a ceiling, so the sampler filled the ramp to 1,400 with whatever would go there, the 236 Elbow cars included.
- The count behind BLACKF5 B (4,225 southbound out of the 58 Ave junction, section 3b) says the same from the other side: about 1,300 more cars an hour come down Blackfoot to this ramp and the bridge than the plan's 2,910.

So: make the ramp figure an upper limit and not a target, put BLACKF5 B on the right piece, and let Blackfoot southbound between 58 Ave and Glenmore rise. Do the weave patch of section 2 first, because 1,680 an hour into a 144 m weave that is already at 43–53 km/h with 1,150 is asking for the jam review 10 found at the Macleod exit.

---

## 2. Weaves, merges and lane drops against the photo

### 2a. Measured

Ruler along the median lane; "tip" is where the two solid lines meet, "nose" the end of the island or barrier. Crops: `w1_seg*.png`, `w2_seg*.png`, `wm_seg*.png`, `ww_seg*.png`, `em_seg*.png`, `em_zoom1.png`.

| # | Piece | Photo | Network | Verdict |
|---|---|---|---|---|
| 1 | WB weave, Blackfoot southbound ramp on to Fairmount exit, `217651089` | 4 lanes. Merge tip 47 m east of the network's merge point (nose 82 m east). Exit tip 31 m west of the diverge point (nose 93 m west). **222 m tip to tip** | 4 lanes, 144 m | **78 m short.** Same as review 11 to the metre |
| 2 | WB weave between the Blackfoot loops, `202727232` | 4 lanes. Merge tip 16 m east (nose 40 m), exit tip 21 m west (nose 53 m). **152 m** | 4 lanes, 116 m | **36 m short.** Review 11 had 153 m |
| 3 | WB exit lane to Macleod, `48238002` | Kerb line starts to flare 7 m before the network's lane starts, full lane width for the last 20 to 35 m, painted tip 15 m past the network's diverge point (nose 63 m past). **About 85 m** | 4 lanes, 63 m; ramp `40253559` 1 lane for 89 m | 22 m short. Minor. Not measured before. The ramp is 2 lanes from about 63 m past the tip; the network's one-lane part is about 10 m longer than that. Close |
| 4 | WB exit at the west end, `1389218070-AddedOffRampEdge` to `1570329825` | The exit is **west** of the 5 Street bridge: the kerb flares from about 50 m past the network's diverge point, painted tip about 75 m past, nose about 130 m past. No extra lane before it; a barrier separates Glenmore from the frontage road all the way from Macleod | 84 m extra lane ending at the diverge point, **east** of the bridge | The network's exit is about 75 m early and has a lane the road does not. Generous, so it loses nothing. Not measured before. Leave it |
| 5 | WB lane drops | 3 lanes after each exit; no lane is added or dropped on the mainline between Blackfoot and the map edge except the four pieces above | The same | Match |
| 6 | Macleod on-ramp to Glenmore **westbound** | Runs beside Glenmore behind the barrier to the 5 Street signal | Leaves the map on its own edge `53655597`; it never joins Glenmore in the model | Nothing to measure. GLENMORE7 B is the piece under the Macleod bridge, between the exit and this ramp |
| 7 | EB merge, Macleod on-ramp, `45409788#1-AddedOnRampEdge` | Double solid line ends (merging allowed) 59 m west of the network's merge point; lane full width for about 95 m, then tapers out by the Fairmount bridge. **148 m** | 4 lanes, 84 m | **64 m short.** Review 11 had 147 m. This is the piece under the most strain (section 1b) |
| 8 | EB weave, Fairmount on to Blackfoot off, `198245754` | Not re-measured. Review 11: 245 m | 196 m | 49 m short. Runs at 66–71 km/h today |
| 9 | Blackfoot southbound on the bridge, `9608498` | Not re-measured. Review 11: 161 m | 137 m | 24 m short |

- All lane counts on Glenmore match the photo. Reviews 9 and 11 were right on every length I re-measured.
- The east end has no merge: the westbound-to-northbound ramp `9608497` is its own entrance edge in the model.

### 2b. The patch: lengths, not node moves

`build_network.py` has no way to move a node, and moving one along a curved road leaves kinks in the pieces on both sides. SUMO lets a piece of road have a driving length different from its drawn length, and that is all a weave needs: the lane-change model works on the driving length. The drawing, the connections, the signals and the edge ids stay as they are, so no route needs repair.

Each lengthened piece takes its metres from its neighbours, so every trip through keeps its length (westbound mainline 2,073 m before and 2,072 m after; eastbound 1,279 m both).

```python
# Review 17: weave and merge lengths on Glenmore, painted tip to painted tip
# (aerial reviews 9, 11 and 17). Driving length only: shapes, lanes and wiring
# are untouched, and the neighbouring pieces give up the same metres.
AERIAL_LENGTHS = {
    # WB weave, Blackfoot SB ramp on -> Fairmount off: 144 m -> 222 m
    "217651089": 222, "4814000": 666, "4483124": 206, "1525303464": 270,
    # WB weave between the Blackfoot loops: 116 m -> 152 m
    "202727232": 152, "217100822": 382, "45409647": 365,
    "1570327368": 271,   # between the two weaves: 21 m to the east one, 47 m to the west one
    "1570327369": 312,   # WB->SB loop: 21 m to the Glenmore weave, 13 m to the bridge weave
    # EB merge of the Macleod on-ramp: 84 m -> 143 m (merging starts 59 m further west)
    "45409788#1-AddedOnRampEdge": 143, "314490063": 201, "1269839274": 415,
    # EB weave, Fairmount on -> Blackfoot off (review 11): 196 m -> 245 m
    "198245754": 245, "45409785": 206, "463645026": 87, "1552206536": 232, "4813998": 89,
    # Blackfoot SB on the bridge, loop on -> loop off (review 11): 137 m -> 161 m
    "9608498": 161, "495775863": 400, "4472710": 263, "463617349": 69,
    # WB exit lane to Macleod: 63 m -> 85 m
    "48238002": 85, "45409779": 174, "1389218070": 516, "40253559": 74,
}
```

In `aerial_lanes()`, after the `AERIAL_NUMLANES` loop:

```python
    for eid, m in AERIAL_LENGTHS.items():
        if net.hasEdge(eid):
            edges.append(f'  <edge id="{eid}" length="{m:.1f}"/>')
        else:
            print(f"  ! aerial length: {eid} not in the network")
```

**Tested** (netconvert 1.29 on a scratch copy of the current network, the same call as pass 5):

- all 25 pieces take the new length on every lane;
- no other edge changes length, no connection changes, the signals are the same;
- the lengths survive a further netconvert pass (I ran pass 6's `continuity.con.xml` over the result);
- 2 seconds, no new warnings.

After the change: `rebuild.py --update-lock`, since the network hash changes. Count sites GLENMORE8 A and B, GLENMORE7 B, GLENMORE10 B and BLACKF5 B are among the shortened pieces; a site counts cars entering, so its score does not depend on the length.

**If node moves are still preferred**, review 11's table holds as written, plus one new row: Macleod exit lane, diverge node `26781316` 15 m west and node `26781315` 7 m east.

**Confidence:** high on rows 1, 2 and 7 (two independent readings agree within 2 m). Medium on row 3 (the taper has no clear start).

### 2c. What to expect from it

- **Today: nothing on the score.** No car is lost in these pieces.
- **Speeds:** the two kerb-side lanes of `217651089` and the merge at `45409788#1-AddedOnRampEdge` should come up from 26–53 km/h toward the 60s.
- **When the demand is fixed:** the westbound weave will be asked for about 500 more ramp cars an hour (1,680 against the 1,154 it gets now). That is when the missing 78 m decides whether GLENMORE7 B and 8 B hold. The eastbound merge is strained with what it carries today; whether it gets more depends on what replaces the Elbow cars. Apply the patch before the helper's demand lands, so the refit is judged on the right road.

---

## 3. Count sites

### 3a. Coverage

I matched all 73 site edges in `count_sites.json` against the tables of reviews 9 and 11. **Every one is in a table**: 48 in review 9 and the other 25 (plus ELBOW5 A again) in review 11. Review 9's "not covered" list (ELBOW3, ELBOW4, ELBOW6, SIFTON1, SOUTHL8, HERITAGE2, 58AVS2A, BLACKF6, BLACKF7 and some B sides) was cleared in full by review 11. Review 14 re-read the Elbow, Southland and 39 Ave approaches.

Of the lane counts those reviews found wrong, all are fixed in the current network except two that give the model more road than there is. I looked at both again:

| Site | Edge | Photo (this review) | Network | Verdict |
|---|---|---|---|---|
| BLACKF8 B | `479294068#0` | 3 lanes for about the first 100 m, then 2; a bay opens on the median side near the end | 3 lanes, 368 m | Exit edge, 1,529/h planned on what is mostly 2 lanes. No effect on the count. Leave. Medium confidence |
| SOUTHL5 B | `251360615-AddedOffRampEdge` | 2 lanes; the left bay opens 40 m into the piece, and the slip only flares about 25 m past its end | 4 lanes for 84 m | 40 m of extra bay and 84 m of slip lane the road does not have. Harmless. Leave |

Crops: `b8_seg*.png`, `s5_seg*.png`.

### 3b. Two sites that cannot pass, and why

**HERITAGE5 A (`-498573669#1`, count 781, plan 0).** Known as "unfed" since review 12; nobody had said why.

- The model's Heritage Drive ends 4 m past the 6 Street junction. The exit piece is `480642837`.
- `write_weights()` in `build_demand.py` (line 368) calls an edge a way out of the map only if **every edge leaving its end node** is its own reverse. This node also has the slip `32220759` leaving it, which `480642837` does not connect to. So the edge is not a way out, its trip-end weight is 0.0 in `weights.dst.xml`, and no trip can end there.
- The entrance beside it, `-480642837`, is found (770 cars an hour start there). The rule is the same but looks at edges arriving, and there the reverse is the only one.
- **Fix:** test the edge's own connections, not the node's edges:

  ```python
  is_sink = all(o.getID() in rev2 for o in e.getOutgoing()) and at_edge(e.getToNode(), k)
  is_source = all(i.getID() in rev for i in e.getIncoming()) and at_edge(e.getFromNode(), k)
  ```

  I ran both rules on the current network: 38 ways out become 39, the new one is `480642837`, none is lost, and the 41 entrances are unchanged.
- **Effect at the next refit:** HERITAGE5 A becomes reachable (+1 site), and Heritage eastbound through Blackfoot gets its cars (count 581, simulated 0, review 15), which also changes the signal sizing there.

**BLACKF5 B (`495775863`, count 4,225, plan 1,510, GEH 50).** Review 12 asked which piece the count belongs to. The 4,225 is the section's two-way total with a direction split read from the turning counts at its ends (review 7: 1,161 and 3,980, from the 58 Ave junction on Sep 25, 2025 and the 2015 interchange count). `495775863` is the 3-lane piece **after** the Glenmore westbound ramp has left, the emptiest piece of the section. A southbound flow of that size fits only the piece before the ramp, `453229261` (4 lanes, 316 m, between 58 Ave and the ramp; plan 2,910, simulated 2,698). The 58 Ave eastbound right turn alone adds 891 an hour there (review 11).

- **Fix:** put BLACKF5 B on `453229261`.
- It will still fail at first (GEH 22), but now for a reason the demand can act on: Blackfoot southbound south of 58 Ave is planned 1,300 an hour light. Section 1c shows where a third of that belongs.

### 3c. Why each failing site fails, from the diag run

36 sites fail in seed 1. For each I split the planned cars into: drove past, never got onto the map, left their route.

| Group | Sites | Count |
|---|---|---|
| **Cars are outside the map.** The plan is within GEH 5 of the count, and adding back the cars that never got in makes the site pass | GLENMORE7 B, GLENMORE8 B, 42AVS2 A, 42AVS2A A, 42AVS2B A, MACLEOD14 S, MACLEOD17 S, ELBOW3 B, ELBOW5 B, ELBOW6 B, SOUTHL5 A, BLACKF7 A | 12 |
| **Cars left their route.** Rerouting took them round a queue | MACLEOD16 S (905 of 2,290 planned cars went another way), SOUTHL6 A (164), SOUTHL7 A (180), ELBOW5 A (77) | 4 |
| **The plan itself is short** (review 13's "never asked") | BLACKF5 B, ELBOW4 A, HERITAGE5 A, HERITAGE5 B, SIFTON1 A, SIFTON1 B, SOUTHL8 B, BLACKF2A A, BLACKF2A B, BLACKF4 B, BLACKF6 A, BLACKF6 B, BLACKF7 B, BLACKF8 A, 42AVS2B B, 58AVS3 A, FAIRMOUNT2 A | 17 |
| **The plan is over** | MACLEOD13A N (review 16), SOUTHL6 B (182 cars rerouted in) | 2 |
| Plan a little short and simulation a little shorter | ELBOW4 B | 1 |

- **MACLEOD14 S** is in the first group: 339 of its planned cars never got in (242 from the Elbow north entrance, 97 from Burnsland Road), against a shortfall of 257. Review 16's action 3 expected to win it with left arrows at 58 Ave and Heritage. The arrows are still worth doing for MACLEOD15 S (161 cars left their route there), but MACLEOD14 S is an entrance problem.
- No site fails because cars are stuck on a road that should carry them, other than through these three channels. That is worth printing on every diag run (action 4).

---

## 4. Honest pictures

### 4a. What the adopted run holds, and what the pictures show of it

`r16_nolag` seed 1, 3:00 to 5:00.

| | Cars |
|---|---|
| Wanted to travel | 60,799 |
| Got onto the map | 58,526 |
| – finished | 54,681 |
| – still driving at 5:00 | 3,845 (normal: a typical trip takes 5½ minutes, so about this many are always mid-trip) |
| – still driving at 5:00 after more than 20 minutes | **519** (265 after more than 30) |
| – got in, but waited over 5 minutes outside first | **993** (675 over 15 minutes; longest 92 minutes) |
| **Never got onto the map** | **2,273** (3.7%) |
| Lifted forward by the simulation after standing 5 minutes ("teleports") | 221 |

Waiting outside, by time and entrance:

| Time | Waiting | Where (20 or more) |
|---|---|---|
| 3:30 | 309 | Elbow Dr north 251, the link in the Elbow loop 57 |
| 4:00 | 789 | Elbow Dr north 563, Elbow loop 125, Adams Cres 78, Burnsland Rd 20 |
| 4:30 | 1,427 | Elbow Dr north 934, Adams Cres 208, Elbow loop 194, Burnsland Rd 48, Southland Dr west 23 |
| 5:00 | 2,273 | Elbow Dr north 1,282, Adams Cres 338, Elbow loop 261, Southland Dr west 209, Burnsland Rd 97, Horton Rd 43, 94 Ave 33 |

- Time waited outside: 482 vehicle-hours by cars that later got in, and 1,346 by cars that never did. Time lost on the road: 3,351 vehicle-hours. **A third of all delay in the model is off the picture.**
- The cars still driving with over 10 minutes lost are on Macleod Trail S (344), Southland Drive (147), Elbow Drive (65), 94 Ave (39) and Horton Road (39).

**What the pictures do today** (neither script has changed since review 13's commit `544436d`):

- `jam_map.py` reads `ed15.xml` and `ed.xml` only. An entrance road is red when full. The 2,273 are nowhere.
- `drive_trips.py` reads `fcd.xml.gz` only. It drops every car that had not arrived by 5:00, every car that was lifted forward, and shows "left" as the moment the car got onto the map.
- `experiment.py --diag` writes tripinfo, lane data and routes for seed 1, but **no FCD and no 15-minute edge data** unless `--detail` and `--fcd-sample` are also typed. The r16 diag seed has `ed15.xml` (so a jam map can be made) and no `fcd.xml.gz` (so no drive-it page can). Confirmed in the run folder.

### 4b. `experiment.py --diag`: one seed that feeds everything

When `--diag` is set, for seed 1:

1. Write `ed15.xml` whether or not `--detail` was given.
2. Add the FCD options with a sample of 0.02 unless `--fcd-sample` says otherwise (`--device.fcd.probability 0.02 --device.fcd.deterministic`, as now). About 17 MB gzipped for a 2-hour run.
3. Drop `--no-warnings` for that seed and add `--log <run>/sumo.log`, so each lift is on record with its lane and time (`Teleporting vehicle '…'; waited too long (jam), lane='…', time=…`). I could not check the exact wording without a run; match on `Teleporting vehicle` and `lane='`.
4. Copy the route file's path into `run.json` relative to the repo (it is already there as `routes`), and write the network's hash next to it (review 13).
5. Print four more numbers per variant, from `tripinfo.xml` and `stats.xml`, beside "not in": waited over 5 minutes to get in; still driving after 20 minutes; longest wait; lifted forward.

Seed 1 of the diag run then differs from the other seeds only in what it writes, not in what it simulates. FCD and the log do not change the random numbers.

### 4c. How both scripts should read the run

One shared reader (a small module both scripts import), with these rules:

| Thing | Rule |
|---|---|
| A car's row | `tripinfo.xml`, one `<tripinfo>` per car that got onto the map. Read with `iterparse`; the file is 27 MB |
| Got onto the map at | `depart` |
| Wanted to leave at | `depart − departDelay`. I checked all 58,526 rows against the route file: it equals the route file's `depart` every time |
| Wait to get in | `departDelay` |
| Entrance | `departLane` without its `_n` lane suffix |
| Still driving at the end | `arrival="-1"`. Then `duration` is the time on the road so far and `routeLength` the distance so far |
| Time stood still | `waitingTime` (below 0.1 m/s) |
| Time lost | `timeLoss` |
| **Never got in** | Not in tripinfo at all. They are the vehicles in the route file (`routes` in `run.json`) with `depart` before the run's `end` whose id has no tripinfo row. Entrance = first edge of the route. Wanted to leave = `depart`. Waited so far = `end − depart` |
| Cross-check | never-in count = `loaded − inserted` in `stats.xml` (2,273 here). Stop with a message if it differs |
| Waiting outside at time *t*, per entrance | cars with wanted ≤ *t* and (never in, or got in after *t*) |
| Which cars are in the FCD sample | their tripinfo row has `fcd_` in `devices` |
| Where a still-driving car is at 5:00 | from FCD if sampled; otherwise the first edge of its last route in `vehroutes.xml.gz` that has no exit time |
| Lifted forward | lines of `sumo.log` (4b item 3); total from `<teleports>` in `stats.xml` |

If `tripinfo.xml` is missing, both scripts still run, print the three totals from `stats.xml`, and say in the picture's footer: "Waiting cars are not shown: this run was made without --diag."

### 4d. `jam_map.py`

1. **A badge at each entrance** with 20 or more cars waiting at the end of the panel's time slice. A white rounded label with a dark outline, placed just outside the map at the start of the entrance road, pointing in: a small car shape and "1,282 waiting". Merge entrances within 400 m of each other (Elbow Drive north and the loop link, 355 m apart, become "1,543 waiting · Elbow Dr"). At 3:30 that is one badge; at 5:00 six.
2. **One line under the title:** "At 5:00, 2,273 of 60,799 cars (4%) were still waiting to get onto the map, and 519 had been driving for over 20 minutes."
3. **In each panel's title:** "3:30–4:00 pm · 789 waiting outside".
4. **Legend entry:** the badge, with "cars waiting to get in: the road ahead is full, so the model holds them at the edge. In real life they would be queued further back, off this map."
5. **Starved roads** (review 13: a main road with no cars is grey, like a side street). Where a main road carried under half its plan in the slice, draw it as a thin dashed line in the muted colour with the legend "few cars reached here (held up earlier)". Plan per road and slice comes from the route file, which the reader already has open. Elbow Drive south of Sifton and Glenmore's ramps from Blackfoot are the cases today.
6. **Where cars were lifted forward:** a small hollow triangle at each place with 3 or more lifts in the slice, legend "a car stood here 5 minutes and the model moved it on". Only when `sumo.log` exists.
7. Draw the count-site dots only on the 4–5 pm panels (review 13).

### 4e. `drive_trips.py`

1. **Keep every sampled car.** Today `analyse()` returns nothing for a car that had not arrived, or that has a gap in its track. Instead:
   - not arrived: keep it, flag `unfinished`;
   - a gap of more than 1.5 s or 80 m: keep it, cut the line there, join the two ends with a thin dashed line and a tooltip "stood here 5 minutes; the model moved the car on".
2. **Join each car to its tripinfo row** and show three times where there is one today: "wanted to leave 4:02 · got on the road 4:21 · arrived 4:38". The big number becomes door to door (wait outside plus drive), with "of which 19:00 waiting to get onto the map" under it in the red used for late trips.
3. **Unfinished card:** "still driving at 5:00 · 14 min in · 2.1 of 5.5 km done". Planned length is the route's length in `vehroutes.xml.gz`.
4. **A stopped car is red on its line.** Colour each 75 m of the path by distance over the time spent in it, stops included, against the limit. Draw each standstill of 3 seconds or more as a red dot on the line (the fourth speed colour, not the ink colour), sized by time as now. The Heritage trip of review 13 (stood 5:07 of 12:47, line almost all green) then shows three red stretches.
5. **Pick the typical trip by door-to-door delay**, unfinished cars included and ranked as at least their delay so far. Add two cards after the patterns: "Unluckiest sampled trip" (largest door-to-door delay) and "Still waiting" (one car that never got in: its planned route as a grey dashed line, a badge at its entrance, "wanted to leave 3:41 · still outside at 5:00").
6. **First line of the sheet:** "Of 1,170 sampled cars: 1,093 arrived, 77 were still driving at 5:00, 20 waited over 5 minutes to get in. About 45 more never got onto the map." (These are what a 2% sample of this run would give.)
7. Review 13's other items still stand: the grab bar, the pattern that needs a real start and end, no repeated from/to pair among the random trips.

### 4f. Wording, for someone who is not a traffic engineer

- Say "waiting to get in", "still driving at 5:00", "the model moved it on". Not "not inserted", "unfinished", "teleported".
- Say once, in the footer of both: "The model covers only this part of the city. When a road at the edge is full, cars that want to enter wait outside. A long wait at an entrance means the model has a problem there (often too many cars sent to that entrance), not that the real street has a 90-minute queue."
- Red is for cars that are stopped or roads that are full. The badge is not red: it is a count, and the fault is usually the model's.

---

## 5. The next five actions

These leave out the helper's work (Elbow and Sifton, Southland, MACLEOD13A N, the 42 Ave SB-left target).

| # | Action | Expected effect |
|---|---|---|
| 1 | **Honest pictures** (section 4): FCD, `ed15.xml` and the log in `--diag`; the shared tripinfo reader; badges and the two lines on the jam map; wait, unfinished and red stops on the drive-it page | No points. The pictures then show the 2,273 waiting, the 993 who waited over 5 minutes and the 519 long drives. This has been asked for by reviews 13, 15 and 16 and is the only item here that the model's owner sees directly |
| 2 | **`AERIAL_LENGTHS`** (section 2b): 25 lengths, 5 lines of code, already test-built | No points today. Kerb-side speeds in the westbound weave and the eastbound merge up from 26–53 km/h. It is the condition for the next refit: about 500 more cars an hour on the westbound ramp will meet a weave of the right length. Protects GLENMORE8 A and 10 A (passing, behind the tightest merge) and gives 7 B and 8 B a road that can carry their count |
| 3 | **Three fixes to what the refit is asked for** (sections 1c, 3b), to queue for the helper's next fit: the way-out rule (HERITAGE5 A); BLACKF5 B onto `453229261`; one-lane ramp figures as upper limits, not targets, starting with `4814000` | HERITAGE5 A becomes reachable: +1 site, and Heritage eastbound at Blackfoot gets its 581 cars. BLACKF5 B goes from GEH 50 on the wrong piece to a real shortfall the sampler can work on. GLENMORE7 B and 8 B keep a source for their count when the Elbow trips go: without it both fail on paper (GEH 6.4 and 7.4), with it +2 sites |
| 4 | **Print the "why" table on every diag run** (section 3c): per failing site, planned cars that drove past, never got in (by entrance) and left their route. About 60 lines in `experiment.py`, from files `--diag` already writes | No points. It would have shown before reviews 16 and 17 were asked that the Glenmore shortfall and MACLEOD14 S are entrance problems. Twelve sites (16 points) are in that group today; the table says which fixes can reach which sites |
| 5 | **Left arrows from the larger of plan and count at Macleod & 58 Ave and Heritage, and lead–lag at 58 Ave** (review 15 item 4, still open), judged on MACLEOD15 S only | MACLEOD15 S is 52 cars an hour short and passes in 4 of 5 seeds; 161 of its planned cars leave their route. +1 site in every seed is the fair hope. Do not expect MACLEOD14 S from it (section 3c) |

- **Order:** 2 before the helper's demand lands. 3 goes to the helper now. 1 and 4 share the tripinfo reader, so build them together.
- **The gate:** none of these moves "not inserted". That is still the Elbow and Southland work.

## Not checked

- Other seeds at car level. Only seed 1 has the diag files. The site flows are stable across the 5 seeds (GLENMORE7 B 3,241–3,277, GLENMORE8 B 4,499–4,596).
- Whether SUMO's lane changing gains as much from the longer weave as the lengths suggest. That needs a run: 5 seeds with and without the patch, judged on the speeds of `217651089` lanes 0 and 1 and `45409788#1-AddedOnRampEdge` lanes 0 and 1, not on the score.
- The collector-road merge onto Glenmore eastbound (`1269839273`, 74 m; review 11: at least 150 m). Its end is under the Macleod bridge. Its merge lane carries about 340 cars an hour at 47–59 km/h, so I left it out of the patch.
- The exact text of SUMO's lift messages, and the size of a 2% FCD file on the current model.
- The real flow on ramp `4814000`. The 1,680 in section 1c comes from the count targets and the plan's loop volumes, not from a ramp count. The 2015 interchange count (review 7: "movement breakdown available by calling 311") would settle it.
- Where the City's BLACKF5 station physically is. The move in 3b rests on the turning count that set the direction split.
- Signs and arrows on the exit lanes. I read paint and kerbs only.
