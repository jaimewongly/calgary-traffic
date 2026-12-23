# Independent review 8 of the Macleod calibration: what tonight's fixes left behind

Reviewer: a fresh session on the PC, Dec 23 (about 1 am). Branch `review-8`, cut from main `8e44b03`.

## What I had, and what I did

- **Read:** `plan/calibration-log.md` on main, and every earlier review: 1, 2, 3 (`review`), 2b (`review-2`), the network review (`review-3`), 4, the aerial checks 5 / 5b / 5c, 6 and the count audit 7.
- **Code:** `build_network.py`, `estimate_timings.py`, `experiment.py`, `jam_map.py` on main; the demand helper's `build_demand.py` on `demand-uncounted` (`2763ffb`, read-only).
- **Data:** the main checkout's network (`macleod.net.xml`, written 00:00), its patch files and netconvert logs, `timings_estimated.add.xml` (00:01), `count_sites.json`; the helper's network (00:03), its newest `demand.rou.xml` (00:14, still being worked on) and `data/raw/tmc.json`; the run `runs/exp/devtools_oldnet` for the jam map.
- **One outside lookup:** the turn-restriction relations for the corridor box from the public Overpass API (169 relations, box only, no project details sent).
- **No SUMO run.** Everything is Python and sumolib over those files. Scripts are in the hub scratchpad under `r8\`.
- **Not checked:** real-world lane counts; anything that needs a run; `validate.py`, `feasibility.py`, `calibrate.py`.

I do not repeat earlier findings. Where one is still open and matters here, I say so in one line.

## Summary

Tonight's fixes worked junction by junction. What they left behind is at the edges of the map and in the joins between the passes.

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | The map's west and east cut lines pass through the Glenmore interchanges at Elbow Drive and at Blackfoot. Eleven ramp pieces start or end at the cut with nothing attached, and the demand code never lets a ramp be a trip end. About 3,000 cars/h of real entering traffic and 1,850 cars/h of leaving traffic have no way in or out | Network edge + demand | Measured, paths and turning counts |
| 2 | The OpenStreetMap download has no turn bans in it at all. The restore-turns step then adds back 25 turns that OSM bans, 21 of them at corners where a slip lane already carries that turn. The helper's newest demand puts 3,300 cars/h on banned movements | Network + demand | Measured, 169 relations |
| 3 | A bug in the lane-widening pass undoes itself on any run of two or more widened pieces. Blackfoot's north entrance is one working lane for 201 m, and 42 Ave eastbound is one working lane for 300 m | Pass order | Measured, `lanes.con.xml` |
| 4 | The aerial pass widens the stop-line piece but does not feed the new lanes. Macleod northbound at 71 Ave has its left lane on a 5 m piece that no lane leads into; Blackfoot northbound at 46 Ave the same on 23 m | Pass order | Measured |
| 5 | Five places where the helper's demand method will fight this network | Demand | Measured on its 00:14 demand |
| 6 | The committed signal plan gives Blackfoot 14 s of green at 58 Ave. It is sized from a demand that no longer loads. The waves themselves are right | Timings | Measured |
| 7 | Scoring: about 7 of the 73 sites measure the demand file, not the simulation; two target sets are in use; seeds do not vary the demand | Scoring | Code + files |
| 8 | Jam map: the new "under 40 cars/h" filter hides the 55 most jammed side streets, not artifacts. The real artifact is on main roads | Tool | Measured on `devtools_oldnet` |
| 9 | Smaller items, and what was checked and found fine | — | — |

Findings 1 and 2 are new mechanisms. Findings 3 and 4 are regressions: the log records both places as fixed.

---

## 1. The map is cut through two interchanges, and ramps can't be trip ends

**Where:** `fetch_data.CORRIDOR_BBOX` with `PAD = 0.004` (crop at longitude −114.083 and −114.048); `build_demand.py` line 288 on main and line 362 on the helper: `if "_link" in e.getType(): continue  # ramps are not trip ends`.

Elbow Drive sits on the west cut line and Blackfoot Trail is 50 m inside the east one. Glenmore's ramps and collector roads at both interchanges leave or join the freeway outside the box. Inside the box they are loose ends:

| Loose end | What it is | Real 4–5 pm volume (turning counts) |
|---|---|---|
| Source `1570331000` (2 lanes) | Glenmore eastbound's collector road, which leaves the freeway west of the box and runs to 5 St | **1,939** at 5 St (457 left, 1,482 straight; 2024 count) |
| Sinks `53655597`, `200345628#0`, `40253551` | Westbound collector road and the on-ramp from 5 St, joining the freeway west of the box | about **1,650** at 5 St (1,150 through + 504 from 5 St) |
| Source `9608497` (715 m) | Glenmore westbound to Blackfoot northbound | 300 (2015 count) |
| Sink `9608503` (781 m) | Blackfoot northbound to Glenmore eastbound | 200 |
| Source `478994853#0` | 58 Ave westbound double left onto Blackfoot southbound | **611** |
| Sources `254240230`, `251569759`; sink `251569762` | Right-turn slips at 58 Ave and 46 Ave | 208 at 58 Ave |
| Source `200345626` | A ramp at 7 St SW | not counted |

None of them has an edge upstream (or downstream), so only a trip that starts or ends on them can use them, and the code forbids that. The result, from sumolib shortest paths:

- Glenmore eastbound from the west edge to Elbow Drive: **5.0 km through 66 edges**. The real exit leaves the freeway just west of the box. The Elbow ramp junctions themselves (434 cars/h off the eastbound ramp) sit on the cut line.
- Elbow Drive to Glenmore westbound at the west edge: 5.0 km.
- Glenmore westbound from the east edge to Blackfoot northbound: 2.7 km, by going south to 71 Ave and back.
- 58 Ave westbound to Blackfoot southbound: 970 m around the block. The stop-line edge `460544413#0` has no left turn, because the aerial fix put the lefts on the turning roadway, and the turning roadway is one of the loose ends.

**A check on the size.** The targets say Glenmore eastbound grows from 4,045 at the west edge (GLENMORE7, helper's set) to 5,803 past 5 St (GLENMORE8): 1,758 cars/h join at the 5 St on-ramp. In reality most of them are the 1,482 that came along the collector road. In the model the collector road is empty, so the sampler has to find those 1,758 on Elbow Drive, 5 Street and the streets around Chinook.

**Why this ranks first.** Traffic between Glenmore west and the Chinook, Elbow and 5 Street area has to use the Macleod interchange or local streets in the model. That is the junction every review has found overloaded: the ramp lefts at Glenmore & Macleod were planned at 1,700/h, and the helper's 00:14 demand still has three single-lane ramps over 1,500/h (`40253559` 1,743, `314490063` 1,687, `4813998` 1,567). The Glenmore westbound chain and the Macleod sites beside the interchange all sit downstream of this. Review 1 noted in passing that Elbow and Blackfoot are near the boundary; nobody had listed what was cut.

**Fix.**
1. Small edit, do first: let a ramp or slip be a trip end when it is a loose end at the cut (no incoming edge for a source, no outgoing edge for a sink). In `write_weights()`, skip `_link` edges only when they are not fringe sources or sinks. The helper's `write_od_pool()` picks them up from `fringe_src` and `fringe_dst` with no further change.
2. Give those entrances targets from the turning counts above, the way `entrance_sites()` does for main roads. `1570331000` needs about 1,900/h; without a target the sampler has no reason to use it.
3. Later: widen the netconvert crop by about 500 m on the west and east only, so both interchanges and Blackfoot's east legs are whole. The east legs at 42, 46 and 58 Ave are 10–95 m stubs today, so their queues have nowhere to stand and cars are inserted at the stop line.

## 2. No turn bans in the map, and the restore step adds banned turns

**Where:** `download_osm()` in `build_network.py`, lines 41–52; `restored_turns()` lines 504–541; `JOINED_RIGHTS` line 483.

The Overpass query asks for ways and signal nodes only. `macleod.osm.xml` contains **no `<relation>` element** (`grep -c "<relation"` gives 0). OSM holds **169 turn-restriction relations** in the box: 65 no-right-turn, 51 no-left-turn, 22 no-U-turn, 26 "only" rules and a few timed ones. So the docstring's claim, repeated in the log, that "turn bans (OSM restriction relations) apply in both builds, so none comes back" is not true. Neither build has any.

That changes the reading of the aerial check's "37 missing turns". At a corner with a channelised right, mappers do two things: tag the lanes without a right arrow, and add a no-right-turn relation at the stop line, because the right turn leaves earlier on the slip. The lane tags were the only thing keeping those turns out.

- Of the 61 turns that `restored_turns()` and `JOINED_RIGHTS` add, **25 are banned by a relation**, and at **21 of those a slip lane of two or three edges already makes the turn**. Examples: Southland westbound to Macleod northbound (`202588225#0` → `459807823#0`, relation 6794898, slip `52559304`); all four corners of Blackfoot & Heritage; Macleod & Heritage; Macleod & 99 Ave; both Macleod-to-ramp rights at Glenmore.
- Both hand-added `JOINED_RIGHTS` are among them: 42 Ave eastbound to Blackfoot southbound (slip `32097448`) and Blackfoot southbound to 58 Ave westbound (slip `254240234`).
- The network holds **79 banned movements** in all, 27 of them left turns that were never removed. Two are on the corridor at unsignalised junctions: Macleod to 78 Ave SW (`449214589` → `459807837`) and Heritage Dr SE at `480642837` → `32220759`, which the helper's demand uses for 155 cars/h.
- **The helper's 00:14 demand puts 3,314 cars/h on banned movements at 4–5 pm.** The largest: 899/h turning right from Blackfoot northbound onto Heritage at the stop line (`459807806#0` → `459807808#0`), from a lane shared with through traffic. The City counted 178 on that turn, and they use the slip.

A duplicate right at the stop line makes a through lane a shared lane, adds a link to the signal, and gives the turning-count matcher a junction pair to pin the right turn on, so the cars queue at the light when the real ones bypass it.

**Fix.**
1. Fetch the relations without touching the rest of the map, so edge ids stay as they are: one more Overpass call, `relation["type"="restriction"](box); out body;` in XML, saved beside the map and passed as a second file in `--osm-files`. netconvert applies restrictions on import.
2. Leave `restored_turns()` as it is. With bans present in both builds, the 25 drop out by themselves, and the turns that the lane tags wrongly remove at ordinary corners still come back.
3. Delete `JOINED_RIGHTS`.
4. In the turning-count matcher, send a right turn to the slip wherever one exists, as it already does at 58 Ave and Manhattan. Then re-read the per-junction straight-share gate; several of its worst rows are at these corners.
5. Add to `report()`: any connection that a relation bans, by name.

## 3. Widened runs keep one working lane

**Where:** `lane_connections()`, line 563: `for i, l in enumerate(u.getLanes()[:n])`.

`u` is read from the pass 1 network, where a piece that is about to be widened still has its old lane count. For two widened pieces in a row, A then B:

- handling A writes A → B for every new lane (`0→0`, `1→1`);
- handling B then writes `<delete from="A" to="B"/>` and re-adds only the lanes A had in pass 1 (`0→0`).

The later lines win. `lanes.con.xml` lines 192–197 show it for `127619018#0` → `127619018#3`. The new lanes exist but nothing leads into or out of them.

| Place | Edges | In the network now | Log says |
|---|---|---|---|
| Blackfoot southbound, north entrance | `200876378#0` (147 m), `#1` (54 m) | 3 lanes, but lanes 1 and 2 of `#0` have no way on. Every car is inserted on lane 0 | "went from 1 to 3 lanes" |
| 42 Ave eastbound, Macleod to 1A St | `127619018#0`, `#3`, `#5` (163 m) dead second lane; `#6`, `#7` second lane not fed | 1 working lane | "42 Ave SE pieces from 1 to 2" |
| 42 Ave westbound | `-127619018#9` | second lane not fed | |
| 58 Ave eastbound | `1338653387` | kerb lane not fed | |

- The Blackfoot entrance carries a target of 1,598/h (1,690 on the helper's targets), and the helper plans 1,486 through it. One lane cannot insert that reliably, and everything on Blackfoot southbound is downstream.
- 42 Ave between Macleod and 1A St is also one lane each way on the 66 m either side of the count site 42AVS2B (`232815437#3`, `127619001#2`; targets 644 and 940 on the helper's set). The untagged-lanes rule skips those ways because the tagged neighbour is named "42 Avenue SE" and they are "42 Avenue SW"; `same()` compares full names. That is the same name change the log calls a false positive in `report()`.

**Fix.** Use the widened count for the feeder: loop over `range(n)`, keep the turn-only test only for lanes that exist in pass 1, and write each `delete` once. Compare road names without the quadrant in `same()`. Then add a check to `report()` that fails the build: on main roads, no lane without a way on except at the map edge, and no lane without a way in on a piece shorter than 60 m.

## 4. Aerial lanes that nothing leads into

**Where:** `aerial_lanes()`, lines 276–332. It sets the lane count and rewrites the piece's outgoing turns. It never touches the connections coming in, and netconvert keeps the old ones.

| Approach | Piece | Feeder | Lanes with no way in |
|---|---|---|---|
| Macleod northbound at 71 Ave | `460544443#0`, **5 m**, `r\|s\|s\|s\|l` | `51312144#7`, 3 lanes; lanes 1, 2 → lanes 1, 2 | right, third through, **left** |
| Blackfoot northbound at 46 Ave | `460544426#0`, **23 m**, `r\|s\|s\|s\|l` | `1560907168`, 3 lanes; lanes 1, 2 → lanes 1, 2 | right, third through, **left** |
| Chinook exit at 61 Ave | `463680489#0`, 54 m, `r\|s\|l` | one lane in | through, left |
| 42 Ave eastbound at Manhattan | `183084829#1`, 2 m | | left/through |
| 42 Ave westbound at Macleod, eastbound leaving it, eastbound at Manhattan; Glenmore off-ramp at Blackfoot | `198384138#0`, `232815437#1`, `198384136#7`, `202727237` | | one lane each, on 38–89 m |

- At the first two, a left-turner arrives in lane 2 and must cross two lanes in 5 m or 23 m. When it can't, it stops at the bar in a through lane until it is teleported. Both approaches have two usable through lanes, not three. The City counted 226 lefts/h at 46 Ave, and the turn-ratio demand will put them there.
- Before the aerial pass these two had a shared through/left lane. That blocked too, but the lead-phase rule from review 6 was written for it. The new layout has no such help.
- Macleod & 71 Ave is a wave signal on the headline corridor. Blackfoot northbound at 46 Ave is fed by the BLACKF4 count edge.

**Fix.** For each `AERIAL_LANES` entry, carry the new lanes back upstream for about 60 m (the chain logic in `left_bays()` does this), or at least connect the feeder's outer lanes to every new lane beside them. The log lists "turn-lane lengths" as not done; this is more than length, since the lanes have no entry at all.

## 5. Where the helper's demand method will fight this network

Read on `demand-uncounted` at `2763ffb` and its 00:14 demand, which was still changing.

1. **Its capacity thinning caps the two slips the aerial check just fixed.** `LANE_CAP` gives a `secondary_link` 700/h a lane, and thinning cuts to 90% of that: 630. The slips are single-lane `secondary_link` edges with counted flows of **891** (58 Ave, `254240237`) and **732** (Manhattan, `251569760`). Counted turns are removed from the turn caps, but the edge cap on the slip itself still applies. The 00:14 demand has 109 and 154 on them. Exempt any edge that carries a counted movement.
2. **Loose ends and banned turns** (findings 1 and 2): 0 cars planned on the 58 Ave westbound double left against 611 counted; 449 on a banned right from the same stub.
3. **Entrances that are one lane or a stub** (findings 1 and 3): Blackfoot's north entrance; 58 Ave westbound enters on a 26 m edge at the stop line with 974/h planned.
4. **Its signal plan is older than its network.** The helper's `timings_estimated.add.xml` (23:58) has the wrong number of links at 10 signals of its 00:03 network, so SUMO will stop. Main's plan fits the helper's network exactly (all 74 signals have the same links in both). Rebuild the plan from the new demand before the first run.
5. **Two target sets.** The helper scores 75 sites with splits from the turning counts; main's committed file has 73 at 50/50. `experiment.py` reads whichever checkout it runs in, and `results.csv` does not record which. One example of how far apart they are: BLACKF5 southbound is 2,726 on main and 4,225 on the helper.

Its gates at 00:14: straight-share within 5 points at 42% of approaches (gate 80%), three ramps over 1,500/h. Local streets carry 8.7% of vehicle-km at 4–5 pm, which is in the normal range.

## 6. The signal plan in the repository, and the waves

- **The committed plan must not be run with the new demand.** `estimate_timings.py` reads `demand.rou.xml`, and main's is the 22:23 demand that no longer loads. Movements through rebuilt junctions count as zero, so those phases sit at their minimum:
  - Blackfoot & 58 Ave: Blackfoot through gets **14 s of 150** (count 2,205/h, needs about 70 s).
  - Blackfoot & 42 Ave 47 s; Blackfoot & Heritage 28 s.
  - Macleod & 42 Ave: southbound 51 s, where review 6 sized 76 s.
  The log says as much. The risk is the order of work: a first run of the new demand on this file would be read as a demand result.
- **Guard:** make `movement_flows()` stop when more than a few percent of the route edges are missing from the network.
- **Waves: fine.** All 24 wave signals are exactly 150 s. Each southbound through green starts within 1 s of a 40 km/h platoon on Macleod (17 signals) and a 60 km/h one on Blackfoot (7). The four permanent greens are in place. No link in any of the 74 plans is without a green, and every state string has the right length.

## 7. Scoring

- **About 7 of the 73 sites sit on the first edge in from the map edge** (`entered + departed` there is the insertion count): GLENMORE7 A, GLENMORE10 B, BLACKF8 A, ELBOW3 B, SOUTHL8 B, and ELBOW6 A and SIFTON1 B, which are fed only by a dead-end turnaround. They pass whenever the demand file holds the count and the entrance isn't blocked. With entrance targets the demand is fitted to exactly these. Report the score with and without them.
- **Late insertions cross the hour.** There is no `--max-depart-delay`, so a 3–4 pm backlog is inserted during 4–5 pm and counts there.
- **`--seeds` varies SUMO's randomness only.** The demand is one routeSampler draw (seed 42). When two demand methods are compared, the sampling noise is not in the range shown. Use two sampler seeds for a demand A/B.
- **A seed that fails is dropped without a word**, and the average is over the rest.
- **Record the targets with the result:** number of sites and a hash of `count_sites.json`, the network and the plan file, in `results.csv` and `run.json`.
- Rerouting is still on at 0.5 by default (review 4, open). With turn ratios shaping the routes, it works against them.

## 8. The jam map

Checked on `devtools_oldnet`, 4:30–5:00 pm, the run Jaime looked at.

- **The red stubs were mostly real standing queues, and the new filter hides the worst of them.** Commit `8e44b03` hides side streets with under 40 cars/h entering. Under the old rule 201 side-street pieces were red. The filter now hides 55 of them, and **all 55 hold four or more cars on average**: for example `-1549807575#1`, 79 m, 10.7 cars standing, 66% occupied, 24 cars/h entering. Few cars enter because nothing moves. The log's reading of these 55 as "a colouring artifact" is the wrong way round.
- **Fix:** test for cars present, not cars entering. Hide a side street when it holds fewer than about three cars on average (`sampledSeconds` ÷ slice length).
- **The real artifact is on main roads.** They have no length or volume floor. 762 main-road pieces are red in that half hour; 546 are shorter than 60 m, and 205 hold fewer than two cars. A short piece at a stop line is mostly waiting time at any signal, so it reads as "jammed" at free flow. Merge pieces shorter than 60 m into their upstream neighbour before colouring, or apply the same floors.
- **Purple is over-drawn.** 645 pieces are "cut-through" in that half hour, at least 165 of them `unclassified`. Mall ring roads and industrial collectors are meant to carry through traffic. Limit purple to `residential`.
- The count dots use the current checkout's `count_sites.json`, not the run's (see finding 7).

## 9. Smaller items, and what was checked and found fine

**Smaller items**
- `AERIAL_LANES` lists `460544424#0` twice (`r|s|s|l`, then `s|s|l`). Python keeps the second, which is the intended one. Delete the first.
- In `HAND_PHASES` the comment for Blackfoot & 71 Ave sits above the Macleod & 42 Ave entry.
- Restoring turns also added off-ramp-to-on-ramp links at Glenmore & Macleod (`458089290#0` → `314490064#0`, `464635541#0` → `460544433#0`). The aerial check said the photo doesn't show them. Free-flow routing with a random factor of 2 can find "off and straight back on" cheap; none is used in the 00:14 demand.
- Five count sites sit on netconvert's guessed ramp pieces (`BLACKF2A` B, `BLACKF3` both ways, `SOUTHL5` both ways). Fine today; any change to `--ramps` settings moves them.
- 58AVS3 has one direction only, because the westbound side is the stub in finding 1.
- Heritage's west entrance (`468618133#0`) is a 20 m edge at a signal; 743 cars/h are inserted at the stop line.

**Checked and found fine**
- All 73 count edges exist, and the helper's network gives the same edge for every site.
- No signal plan has a link with no green; state lengths match; wave cycles and offsets are exact (finding 6).
- The hand plans name only approaches that exist, after the aerial rewiring.
- Glenmore's mainline has no dead or unfed lanes in either direction.
- The helper's network and main's have identical signal links at all 74 signals.

## Suggested order

1. **Turn bans** (finding 2, fix 1–3): one download and two small edits, then rebuild.
2. **The widening bug and the aerial feeders** (findings 3 and 4), with the two `report()` checks so they can't come back.
3. **Loose ends as trip ends, with targets from the turning counts** (finding 1, fixes 1–2), and the slip exemption (finding 5.1), on the demand branch.
4. Merge the helper's targets, rebuild the demand, **then** rebuild the signal plan from it (finding 6).
5. First run: 2 h, 3 seeds, score reported with and without the boundary sites (finding 7).
6. The jam-map filter (finding 8) any time.
