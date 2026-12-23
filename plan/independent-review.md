# Independent review: the OpenStreetMap to SUMO network conversion

Reviewer: a fresh session on the PC, Dec 22 (late). Branch `review-3`, cut from main `c252992`.

**File name.** Four reviews already exist on other branches: `independent-review.md`, `-2.md` and `-3.md` on `origin/review`, and a different `-2.md` on `origin/review-2`. Below they are "review 1", "review 2" (demand), "review 3" (measured on the PC) and "review 2b" (network and signals). This file is on its own branch. If the branches are ever merged, rename it.

## What I had, and what I did

- **The built network**, read with sumolib: `sim/macleod/macleod.net.xml`, written at 22:23. That is **before** commit `c252992`, so it has no pass 4 (late left bays) and no freeway speed fix. Every score in the log so far came from a network like this one. Where pass 4 changes a finding, I say so; I ran its rule as a dry run on the built network.
- **The OSM extract** (`macleod.osm.xml`), the patch files the build wrote (`lanes.*`, `left_bays.*`, `right_on_red.nod.xml`), the current `timings_estimated.add.xml` and `demand.rou.xml`, and the City signal and speed files.
- **No simulation.** One thing was run: netconvert's pass 1, once, with the same options as `build_network.py` but with warnings on and the output in a temp folder (3.7 seconds, nothing in the repo touched). It shows what netconvert built before the script's patches, which is the evidence for findings 2 to 4.
- **Planned flows** are 4–5 pm from the current `demand.rou.xml`.
- **Not checked against reality.** I had no aerial photos. "OSM says" means the tags in the extract.

## Summary

The earlier reviews looked at the demand, the signal timings and a few named places. Nobody had compared the built network with OSM lane by lane, or checked which junction nodes each signal really controls. Doing that shows two things.

- **Two of the biggest junctions on Blackfoot Trail have no working signal** (finding 1).
- **The script's own lane patches undo what netconvert got right.** netconvert read OSM's turn lanes correctly in pass 1. The pinch and stub patches then rewired those lanes, at most Macleod signals (findings 2 to 4 and 6).

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | Blackfoot Trail at 42 Avenue and at 58 Avenue: the crossings are unsignalised | Signals, junction joining | Measured in the network |
| 2 | 25 signal approaches lost their left-turn lane: the patch made it a shared through and left lane | Lane patch | Measured, and compared with pass 1 |
| 3 | The same patch gave cross streets a left turn from every lane; Southland at Macleod now gets 14 s and 20 s of green | Lane patch | Measured |
| 4 | Eight widened pieces gained no through lane, among them 42 Avenue at Manhattan Road | Lane patch | Measured (review 2b predicted it) |
| 5 | 3.8 km of Blackfoot Trail runs at 50 km/h where OSM says 80 | Speeds | Measured |
| 6 | At least 19 slip-lane merges lost their own lane and now give way | Lane patch | Measured |
| 7 | OSM ways with no `lanes` tag become one lane: Blackfoot's north entrance and 470 m of 42 Avenue | Lane counts | Measured |
| 8 | Smaller items | Various | — |
| 9 | Checked and found fine | — | — |

Findings 2, 3, 4 and 6 are one function, `lane_connections()`, plus the pinch rule that feeds it.

## 1. Blackfoot Trail at 42 Avenue and at 58 Avenue has no working signal

**What the network has.** Both are crossings of two divided roads, so each is several nodes about 20 m apart. In the built network one inner node carries a signal and every node where the two roads actually cross is a plain give-way junction.

| City signal | Signal in the network | Crossing nodes left as give-way |
|---|---|---|
| 42 Avenue & Blackfoot Trail | `4499930209`: 6 links, one 0 m piece of 42 Avenue and a turn lane | `12368523551`, `12368523552`, `12368523553`, `12368523555` |
| 58 Avenue & Blackfoot Trail | `4721615175`: 3 links, two turn lanes only | `2600328343`, `2600328388`, `74823699`, `74823691` |

**Who gives way to whom** (link states in the network; planned cars per hour):

| Node | Has priority | Gives way |
|---|---|---|
| `2600328343` | 58 Avenue `460544403#0` (1,059) | **Blackfoot southbound `478994848`, 4 lanes (2,341)** |
| `2600328388` | Blackfoot northbound `460544410#0` (1,028) | 58 Avenue `460544402` (1,164) |
| `74823699` | Blackfoot southbound `460544406#0` (1,378) | 58 Avenue `478994856` (1,491) |
| `74823691` | Blackfoot northbound `478994852` | 58 Avenue `460544413#0` (1,427) |
| `12368523551`, `…553` | Blackfoot, 4 lanes each way (563 and 1,146) | 42 Avenue through and left |

So at 58 Avenue, 2,341 cars/h on Blackfoot southbound must find gaps in 58 Avenue traffic, and 1,100 to 1,500 cars/h each way on 58 Avenue must cross Blackfoot twice with no signal. At 42 Avenue, Blackfoot never stops.

**Keep-clear is off at all eight crossing nodes** (`right_on_red.nod.xml`, round 17), so a queue on one road may stand across the other.

**This explains things the log and review 3 put down to demand.**
- Review 3, finding 4: "58 Avenue SE stub `460544413#0` … 0.5 km/h, 851 cars never entered", blamed on a short stub being given too many trips. That edge is the 58 Avenue approach that gives way at `74823691`.
- Hold-out validation: "Blackfoot N of 42 Av carries a third to a half of the measured flow."
- Fix 11: the Blackfoot sites were the worst in the table (BLACKF5 B 267 of 2,367).
- The planned flow on 42 Avenue across Blackfoot is only 85 and 242 cars/h against a count of 816 beside it. The thinning loop has cut it, most likely because nothing gets through.

Sites next to these two junctions: BLACKF3, BLACKF4 and BLACKF5 (both directions), 58AVS2B, 58AVS3 and 42AVS2A. That is about 11 of the 73.

**How it happened.**
1. OSM tags the signals on the approach stop lines, not on the crossing nodes.
2. Pass 1 will not join the nodes. Its warning (hidden by `--no-warnings`): `Not joining junctions 12368523551,12368523552,12368523553,12368523555,4499930209,4499930218 (6 incoming edges)`. The 58 Avenue nodes are further apart than the 10 m join distance. After pass 1 all of these nodes are give-way junctions.
3. `fixes()` (`build_network.py` lines 158–168) then signalises **the one node nearest the City's point**.
4. `report()` calls a City signal "matched" when any signal is within 50 m, so `signal_check.json` says 51 of 51.

Review 2 guessed this mechanism (its finding 5.1). Review 3 answered that "only four of 74 signals span more than one junction node, so half-signalised divided junctions are not a general problem". That is the wrong way round: a signal on one node of an unjoined junction is exactly a signal that spans one node.

**Fix.**
- Force the two clusters to join in pass 1 with a node file (an explicit join is not subject to the "6 incoming edges" test):
  - `<join nodes="12368523551 12368523552 12368523553 12368523555 4499930209 4499930218"/>`
  - `<join nodes="2600328343 2600328388 74823699 74823691 4721615160 4721615163 4721615167 4721615173 4721615175"/>`
- Then print the phases netconvert builds for the two new signals. If it splits the directions, write them by hand as was done for Glenmore & Macleod.
- In `fixes()`, signalise every node within `SNAP_M` that has crossing movements between two roads, not the nearest one.
- In `report()`, fail a City signal when a node within 45 m of it still has a through or left movement that gives way to another road. This is a ten-line check and would have caught both.

## 2. 25 signal approaches lost their left-turn lane

**What OSM says, and what pass 1 built.** OSM gives most Macleod approaches a `turn:lanes` tag such as `left|none|none|none`: one left-turn lane and three through lanes. Pass 1 honours it. Pass 2 does not keep it:

| Approach | OSM | Pass 1 (netconvert alone) | Built network |
|---|---|---|---|
| Macleod NB at 61 Ave, `464649292#1` | `left\|none\|none\|none\|none` | `s\|s\|s\|s\|l` | `s\|s\|s\|s\|ls` |
| Macleod SB at 42 Ave, `464665349#9` | `left\|none\|none\|none` | `s\|s\|s\|l` | `s\|s\|s\|ls` |
| Macleod SB at Heritage, `32219831#0` | `left\|through\|through\|through` | `s\|s\|s\|l` | `s\|s\|s\|ls` |
| Heritage WB at Macleod, `459807836#0` | `left\|none\|none` | `s\|s\|l` | `s\|s\|ls` |

(Lanes are listed right to left; `ls` is a lane that both turns left and goes straight.)

**How it happens.**
1. Past the junction the road is one lane narrower, because the left-turn lane has ended. That is correct: `464649291` is tagged 4 lanes after a 5-lane approach.
2. A little further on it widens again for the next junction's turn lane. The pinch rule (`lane_patch()`, lines 267–289) sees "narrower than the road on both sides" and widens the piece. It counts turn lanes as if they were through lanes.
3. `lane_connections()` (lines 301–304) then connects **lane i to lane i for every lane** of the approach, the left-turn lane included.

**How many.** About 40 of the 81 widened pieces are fed this way. At signals, 25 approaches on primary and secondary roads have a shared left and through lane. 22 of them feed a widened piece, and on 20 OSM tags that lane left-only:

- **Macleod (11):** 42 Ave (both directions), 45 Ave NB, 46 Ave NB, the Chinook tunnel signal NB, 61 Ave NB, Glenmore (both), Heritage (both), 99 Ave SB.
- **Blackfoot (2):** at Heritage, both directions.
- **Heritage (3):** at Macleod (both directions) and at Bonaventure / Flint WB.
- **Southland (4):** at Bonaventure (both), at Horton EB, at Macleod WB.

**What it costs.**
- **No left arrows.** netconvert only builds a protected left phase for a lane that is left-only. In the current plan the left turn is never `G` at Heritage & Macleod (all four approaches), 42 Avenue & Macleod (both Macleod lefts), 45 Avenue, Blackfoot & Heritage (both Blackfoot lefts) and Bonaventure & Southland. The left-turners wait in a through lane for a gap in three or four lanes of oncoming traffic. Round 12 saw exactly this ("the left lane losing 246 of 420 green seconds behind one car waiting to turn left") and answered it with a bay rule. The lane was there in OSM all along.
- **The plan counts a through lane that isn't usable.** `estimate_timings.py` sizes Macleod's green from the number of lanes with a through link. At 42 Avenue it sees four southbound through lanes and gives them 49 s of 150. With the three real lanes that is 3 × 1,800 × 49/150 = 1,760 cars/h against a count of 2,789 (MACLEOD12 S), at the first signal on the corridor.
- **Where an arrow does exist, a through car at the head of the lane blocks it** (61 Ave NB, 46 Ave NB, 99 Ave SB, and phase 2 of the hand-written Glenmore & Macleod plan, whose lane 3 carries both links 11 and 12).

**Pass 4 does not fix it.** The log's entry for `c252992` says "Heritage & Macleod had no left lane on any of its four approaches". This is why. A dry run of the pass 4 rule on the built network adds a lane to 33 pieces, 20 of them signal approaches, and 17 of those already have a left lane in OSM. The result:
- The OSM left lane stays a through lane, so Macleod gets a through lane that does not exist (61 Ave NB becomes five through lanes and a bay; OSM has four and a bay).
- Some new bays hold two cars: 14 m at Glenmore & Macleod SB (`200345607#0`), 12 m NB (`460544434#0`), 25 m and 29 m at Heritage & Macleod.

**Fix.** Stop the damage at its source, and the bay rules have much less to do:
- **Pinch rule:** compare through lanes, not all lanes. Use OSM's `turn:lanes` where present (lanes tagged only `left`, `right` or `merge_to_*` are not through lanes); otherwise count the upstream lanes that have a straight connection into the piece in the pass 1 network. A piece is a pinch only if it has fewer lanes than that on both sides, or has no `lanes` tag at all (finding 7).
- **`lane_connections()`:** for each feeder, keep the pass 1 lane-to-lane links and add links only for lanes that already went straight. A lane that only turned stays a turn lane.

## 3. Cross streets were given a left turn from every lane

`lane_connections()` loops over **every** edge that enters a widened piece and has the same lane count (line 301: `for u in d.getIncoming()`), not only the edge that feeds it straight on. A cross street that turns left onto the widened piece gets lane i to lane i as well.

| Approach | OSM | Pass 1 | Built network | Green in the plan |
|---|---|---|---|---|
| Southland WB at Macleod, `202588225#0` | `left\|left\|through\|through` | `s\|s\|l\|l` | `ls\|ls\|ls\|ls` | **14 s of 150** |
| Southland EB at Macleod, `459807827#0` | `left\|left\|through\|through\|through` | `s\|s\|s\|l\|l` | `ls\|ls\|ls\|l\|l` | **20 s of 150** |
| Heritage WB at Blackfoot, `459807803#0` | `left\|left\|through\|through` | `s\|s\|l\|l` | `ls\|ls\|l\|l` | 26 s of 120 |
| Heritage EB at Blackfoot, `459807812#0` | `left\|left\|none\|none` | `s\|s\|l\|l` | `ls\|ls\|l\|l` | 40 s of 120 |
| Horton Road at Southland, `251360620#1` | `left\|left;through\|right` | — | `lr\|ls\|l` | 14 s |

Two consequences:
- **Left turns from the kerb lane cross the through lanes of their own approach.**
- **netconvert can no longer run the two directions together, so it splits them.** These are the only split phases left in the network besides Glenmore & Macleod: Southland's two directions at Macleod, and Heritage's at Blackfoot. Southland westbound has 617 planned cars/h and 14 s; eastbound has 979 and 20 s. Review 2b's finding 2 listed Southland among the Macleod signals short of green and could not see why.

**The same loop put U-turns back.** At 39 Avenue & Macleod, all four lanes of Macleod northbound (`464665350#1`) have a U-turn link onto the southbound stub `198367275#0` (pass 1 had one, from the left lane). `no_uturns.con.xml` deletes it and `lanes.con.xml`, read after it, adds four. Round 2 removed U-turns because one waiting car cost a lane half its green.

**Fix.** In line 301, rewire `u` only when its connection to `d` is straight (`any(c.getDirection() == "s" for c in u.getConnections(d))`). Then check that no signal has two opposing through movements that are never green together; after this fix and finding 1, there should be none.

## 4. Eight widened pieces gained no through lane

Review 2b's finding 4 predicted this from the code (`hi = n - 1 if lefts`, line 314: the leftmost lane of a widened piece is left-only whenever any left exit exists). It said the size needed the PC. Here it is: 11 pieces end in a left-only lane, and on eight of them that costs a through lane. The line is unchanged on main.

| Piece | Where | OSM / pass 1 | Built | Through lanes | Planned |
|---|---|---|---|---|---|
| `183084829#1` | 42 Ave EB at Manhattan Rd / Cleveland Cr signal | no tag, 1 lane | 2 lanes `rs\|l` | **1** | 683 (count 816–1,020 either side) |
| `-183084829#0` | 42 Ave WB, same junction | no tag, 1 lane | 2 lanes `s\|l` | **1** | 1,005 |
| `460544443#0` | Macleod NB at 71 Ave | no tag, 2 lanes | 3 lanes `rs\|s\|l` | **2** of 3 | 1,665 (60 s green of 150: room for 1,440) |
| `460544426#0` | Blackfoot NB at 46 Ave | no tag, 1 lane | 3 lanes `rs\|s\|l` | **2** of 3 | 1,767 |
| `1340648174#0` | Southland WB | 2 lanes | 3 lanes `rs\|s\|l` | 2 of 3 | |
| `478994856`, `236469159#0`, `251569761` | 58 Ave SE, 50 Ave SE, Manhattan Rd | | `s\|l` or `rs\|l` | 1 of 2 | |
| `-460544448#1`, `1425971197#0`, `495775866` | Elbow, Macleod at Southland, Blackfoot | | | probably right: the lane feeding it is a real left-turn lane | |

Two of these are the cases the log says were fixed:
- **42 Avenue's "2 → 1 → 2 lanes for 27 m at a signal"** (round 11) still has one through lane each way. The left lane on 42 Avenue EB leads only into Cleveland Crescent, a residential street.
- **Blackfoot NB at 46 Avenue** (review 1's finding 5, `211acf8`) went from one through lane to two, not three.

Each is also a trap: the piece before it sends lane i to lane i, so a through car in the left lane arrives on a left-only lane with as little as 2 m to change. Review 3 counted 196 cars removed for being in the wrong lane.

**Fix.** Make the leftmost lane of a widened piece left-only only when the lane feeding it was left-only in pass 1 (or in OSM's `turn:lanes`). Otherwise share it. Let the bay rule run on widened pieces too.

## 5. 3.8 km of Blackfoot Trail runs at 50 km/h where OSM says 80

| Road | OSM `maxspeed` | In the network | Length |
|---|---|---|---|
| Blackfoot Trail SE | 80 | **50** | 3,840 m |
| Blackfoot Trail SE | 70 | 70 | 5,026 m |
| Glenmore Trail SW | 80 | 50 | 1,882 m (reviews 2b and 3; fixed in `c252992`) |

**Cause.** `speed_patch()` line 428: an edge with no City match is kept only if it is a motorway or slower than 75 km/h; anything else is assumed to be netconvert's type guess and set to 50. A real tagged 80 on a secondary road cannot be told from a guess, so it is overwritten. The `c252992` fix covers motorways only. The City file has just 141 segments, and for Blackfoot it has 684 m at 70 and 450 m at 50, so nearly all of this comes from the default, not from City data. Review 2b asked which; this is the answer.

**Where.** From just north of the Glenmore interchange to the south edge of the map, both directions: the edges of BLACKF6, BLACKF7 and BLACKF8.

**Cost.** About 13% less lane capacity than at 80, Blackfoot looks slower than Macleod to the router, and the travel-time validation is off.

**Fix.** Keep the network's speed whenever it differs from the type default in the network's own `<type>` table (that means OSM had a tag), or read `maxspeed` from the OSM file directly. Apply the 50 km/h default only to untagged ways.

## 6. At least 19 slip-lane merges lost their own lane

Where a right-turn slip lane or ramp joins Macleod or Blackfoot just after a junction, OSM adds a lane: 3 lanes before, 4 after. Pass 1 gets this right (`460544432`, 3 lanes, connects to lanes 1–3 of `4648128#0` and the ramp keeps lane 0). The pinch rule then widens the 3-lane piece to 4 and connects lane 0 to lane 0, so the slip lane now shares its lane with the main road and gives way (link state `m`).

| Slip lane | Joins | Before / after in OSM |
|---|---|---|
| `40253562` (Glenmore ramp) | Macleod NB | 3 / 4 |
| `40253558` (Glenmore ramp) | Macleod SB | 3 / 4 |
| `52559074`, `202588206` | Macleod at Heritage and at 99 Ave | 3 / 4 |
| `254240237`, `32095623`, `32097448`, `465134765` | Blackfoot | 3 / 4 |
| `251360618` | Southland | 2 / 3 |
| 10 more | Macleod, Blackfoot, Heritage, Southland | join a guessed acceleration lane (`…-AddedOnRampEdge`) that the widened main road now also feeds |

In the last group the main road's kerb lane runs into the acceleration lane, which ends 84 m later, so through traffic has to merge back as well.

**Fix.** The same as finding 2: a piece that is narrower because a lane is added after it is not a pinch.

## 7. OSM ways with no `lanes` tag become one lane

netconvert's default is one lane each way for secondary and tertiary roads and two for primary. Where a mapper left the tag off one way of a road that is tagged on both sides, the model has a one-lane piece.

| Way | Road | In the network | Same road next to it |
|---|---|---|---|
| `200876378` | Blackfoot southbound, the north entrance | **1 lane for 201 m** | 3 lanes |
| `127619018` (two-way) | 42 Avenue SE, west of the 4-lane section | 1 lane each way for about 235 m (2 at the bays) | `lanes=4` |
| `232815437`, `127619001` | 42 Avenue, the one-way pieces just east of Macleod; both 42AVS2B count edges are on them | 1 lane | — |
| `460544443`, `460544426`, `183084829` | the stubs in finding 4 | widened, with the left-only problem | 3, 3, `lanes=4` |

- **Blackfoot's entrance** is review 3's "enters on one lane; check an aerial photo" (847 cars left outside in `kc_s1`). The cause is the missing tag. BLACKF2A B (1,388) is counted on the next edge.
- **42 Avenue** has been flagged by reviews 1, 2 and 2b and by the build plan. It is still one lane each way at the 42AVS2B count edges (735 each way). The missing tag is the mechanical cause; an aerial photo should confirm the real count.

Total with no tag: 650 m of secondary road at one lane, and 8.4 km of tertiary.

**Fix.** Before pass 1, write an edge patch (or a small OSM pre-pass): a secondary or primary way with no `lanes` tag takes the per-direction lane count of the same-named way it joins. List what was changed, so each can be checked by eye.

## 8. Smaller items

- **`--no-warnings` on every pass hides netconvert's own diagnosis** (review 2b asked for this to be read; pass 4 now logs, the others do not). Pass 1 prints 100 lines. The useful ones: the `Not joining junctions` line in finding 1; 38 of `Minor green from edge … Maybe a left-turn lane is missing`; 67 of `Cannot apply` / `Ignoring turn sign information`; and `Intersecting left turns at junction 'cluster_2818419609…' from lane '464635541#0_0' and lane '458089290#0_0'`.
- **Glenmore & Macleod, ramp phase.** That last warning is live: the two off-ramp left turns cross inside the junction (link 6 must yield to link 13 in the junction's own table) and both are `G` in the same phase, in netconvert's plan and in the hand-written one. The westbound ramp is planned at 1,702 cars/h. Give them separate phases or check them in the GUI.
- **Glenmore's acceleration lanes are short.** Eastbound after the 5 Street on-ramp (`1269839273`) the extra lane is 74 m; after the Macleod on-ramp (`45409788#1-AddedOnRampEdge`) it is netconvert's guessed 84 m. Real ones are several times that. Set `--ramps.ramp-length` to about 250 and lengthen the OSM one by an edge patch. Review 3's 144 m weave is the same kind of problem.
- **Guessed ramps.** Review 2b counted 13 from the speed patch. The network has 27 `Added…RampEdge` pieces: 2 on Glenmore, 3 on ramps and 22 on arterials (11 on Blackfoot, 3 each on Macleod and Southland).
- **`fixes()` candidate test.** `len(incoming) + len(outgoing) >= 3` is true for any mid-block node of a two-way road. Use the number of distinct neighbouring nodes.

## 9. Checked and found fine

So nobody rechecks them:

- **The network never has fewer lanes than OSM's tags.** 158 edges on main roads differ from OSM and every one has more: from the patches, or from a guessed ramp lane.
- **netconvert honours `turn:lanes`** wherever the script leaves its work alone (both Macleod approaches at 58 Avenue, for example).
- **No dead lanes** on main roads apart from acceleration-lane ends and the cut ends of roads at the edge of the map.
- **All 74 signal plans have the right number of links**, and no link is red for the whole cycle.
- **No main-road through movement gives way at an unsignalised junction**, apart from the two junctions in finding 1.
- **One arterial node is "right before left"** (Elbow Drive, `2547688929`); it has no cross traffic.
- **Glenmore's lane counts match OSM** (three, with a fourth at ramps). Whether OSM matches the road needs a photo.

**Not checked:** real-world lane counts; what netconvert does to the signal programs in pass 4; City signals in the padding ring outside the corridor box.

## Suggested order

1. **Join and signalise Blackfoot at 42 Avenue and at 58 Avenue** (finding 1), and add the check to `report()`. No Blackfoot, 42 Avenue or 58 Avenue result means much until this is done.
2. **Fix `lane_connections()` and the pinch rule** (findings 2, 3, 4 and 6). Three small edits: rewire only straight feeders; keep turn-only lanes turn-only; count through lanes when looking for pinches. Then compare each signal approach with OSM's `turn:lanes` again; the list in finding 2 should be empty.
3. **Lanes for untagged ways, and Blackfoot's speed** (findings 7 and 5).
4. **Rebuild the timings** on the new network and re-read review 2b's table of southbound green on Macleod. Several rows will change, because the plan was counting lanes that are not there.
5. Pass 4 can stay as a safety net, but after step 2 it should find few approaches. If it still finds many, something in step 2 was missed.
