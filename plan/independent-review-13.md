# Independent review 13 of the Macleod calibration: regressions after review 12, the jam map and the drive-it page, and the reachable score

Dec 23, branch `review-13`, cut from main `d0eab2d`.

## What I had, and what I did

- **Read first:** the calibration log and the earlier reviews. Reviews 8, 10, 11 and 12 in full; reviews 1 to 7, 5b, 5c and 9 by their summaries, tables and the sections that touch the items below (review 7's rows for MACLEOD12 and the 39 Ave count). Where a finding repeats one of them I say so.
- **Files measured** (main checkout, read-only): `macleod.net.xml` (03:43), `timings_estimated.add.xml` (04:01, identical to `variants/timings_r12_base.add.xml`), `demand.rou.xml` (03:43), `count_sites.json`, the hourly edge data of `r11_odtp_s1..3`, `r12_base_s1..3` and `r12_noharm_s1..3`, and for the visuals `runs/exp/odtp8_main_s2` (`ed15.xml`, `fcd.xml.gz`) with the two outputs in the hub notes.
- **No SUMO simulation.** Python and sumolib on those files. In the review worktree I also ran `build_network.py` twice (33 s each), `estimate_timings.py` (7 s, which includes its own 1-second SUMO load check) and one `duarouter --repair` (18 s), to test reproducibility.
- **Not available:** the r12 runs have no 15-minute data, no lane data and no FCD, so nothing below is by lane or by quarter-hour for r12.
- **Not checked:** the drive-it page on a real phone. The Browser pane would not open the local file, so the phone findings come from the code and the saved screenshot `drive_trips_new_demand_phone.jpg`.

"Plan" for a road means cars in the 4–5 pm departures whose route uses it. Simulated numbers are 3-seed means for 4–5 pm.

## Summary, ranked

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | The new plan at Macleod & 39 Ave passes **fewer** southbound cars than the plan it replaced: 2,172/h against 2,516/h, with free road below the junction. All five Macleod southbound sites it was meant to fix got worse. The 11-point gain of r12 came from 42 Ave, Blackfoot and Macleod northbound | Regression | Edge data, r11 against r12 |
| 2 | The jam map's purple is not cut-through traffic. On 20 of the 27 purple pieces most cars start or end their trip within 400 m. 20 are `unclassified` roads, and 24 are jammed streets that purple hides | Jam map | Routes and `ed15.xml` |
| 3 | The jam map calls an ordinary red light a jam. In the first 15 minutes of the run, 39 of 61 main-road approaches to a signal are orange or red; away from signals 352 of 381 pieces are green | Jam map | `ed15.xml` |
| 4 | The drive-it page shows real simulated paths with exact timing, but only cars that finished. It leaves out time spent waiting to get onto the map (up to 90 minutes), and a stopped car draws no red on its line | Drive-it | FCD against the page data |
| 5 | The shared 150 s cycles moved the mixed-cycle problem one signal out and missed three of review 12's pairs. The offsets line up the first phase of each plan, not the green that feeds the next signal: toward the wave signal, the first car arrives on red at all 9 pairs and waits 58 s or more at 8 | Signals | Plans and routes |
| 6 | The build is deterministic and the plan reproduces byte for byte, but a clean clone does not reach it: no City speed file means no speed limits and no error, the demand step is not in any script, and the OSM download is not pinned | Reproducibility | Three rebuilds |
| 7 | Smaller items: 8 banned turns remain (74 cars/h use one), 6 lanes with no feed or exit at signals, an 18 s phase for 0 cars at 39 Ave, no all-red anywhere | Network, signals | Measured |
| 8 | Reachable now: about 60–65% GEH<5 with three junction fixes and the Elbow work. This demand file's ceiling is 77% | Score | Per-site table |

Nothing that reviews 8, 9, 11 or 12 fixed has been undone in the network (section 7).

---

## 1. Macleod & 39 Ave: southbound got worse

**Where:** `HAND_PHASES` in `estimate_timings.py`, the entry for `cluster_10216135056_…` (lines 90–99).

**The plan matches the connections.** 38 links, every state string 38 long, every link has a green, no green goes to red without a yellow. Cycle 150 s: southbound lead 14, both directions 60, yellow 4, 39 Ave pair 50, yellow 4, plaza pair 14, yellow 4. Southbound through has 74 s (was 61), northbound 60 s (was 41). That part is as the log says.

**The result is the opposite of the log's reading.** The log calls this "the big gain: the five Macleod SB sites downstream". Cars per hour, 4–5 pm:

| Site | Target | r11 (old plan) | r12_base | r12_noharm | GEH r11 → r12 |
|---|---|---|---|---|---|
| MACLEOD12 S (the approach itself, `464665346#1`) | 2,786 | 2,502 | 2,123 | 1,843 | 5.5 → 13.4 |
| MACLEOD13 S | 2,546 | 2,149 | 2,031 | 1,831 | 8.2 → 10.8 |
| MACLEOD13A S | 2,258 | 1,885 | 1,641 | | 8.2 → 14.0 |
| MACLEOD14 S | 2,594 | 2,119 | 1,931 | | 9.8 → 13.9 |
| MACLEOD15 S | 2,885 | 2,476 | 2,338 | | 7.9 → 10.7 |

- The approach stands at 6 km/h and 45% occupancy. The road below the stop line (`198367275#0` to `464665349#7`) runs at 33–54 km/h at 5–9% occupancy in all three runs. So the queue is made at this junction, not downstream.
- Through capacity on paper is 3 lanes × 1,800 × 74/150 = 2,664/h. The old plan passed about 2,170 through cars in 61 s, which is at saturation. The new one passes about 1,800 in 74 s: a third of the green is lost.
- The left turn is the likely cause. The plan has 348 southbound lefts an hour in one lane. The old plan gave them 61 s of protected green. The new one gives 14 s of arrow (168/h) and then a yield against 1,505 northbound cars on three lanes, which by gap acceptance is about 140/h more. The left lane cannot clear, and the whole approach is only 175 m from the map edge, so a left-turner who cannot reach the bay stops in a through lane. The left's exit road took the same 380 cars/h in both runs, so the lefts were served as before but stood longer.
- `estimate_timings.py` rates a yielding left at 1,400/h (`SAT_PERMISSIVE`), so the sizing step saw spare capacity and held the arrow at its minimum. Reviews 1, 6, 10 and 12 raised that rate; this is its cost at one junction.
- I can't prove the mechanism without lane output. The flow numbers are measured.

**Where r12's gain came from.** Eight sites moved to GEH<5: 42AVS2 B (296 → 1,071), 42AVS2A B (238 → 892), BLACKF3 A, BLACKF3 B, BLACKF4 A, BLACKF5 A, BLACKF7 B and MACLEOD12 N. That is the 42 Ave lane fix, the 50 s that 39 Ave SE now gets (was 18 s), and Macleod northbound.

**One more thing in the same plan.** The plaza phase (14 s + 4 s yellow) serves `-482385667` and `1450412539`, which have 0 planned and 0 simulated cars. That is 12% of every cycle at the corridor's first meter.

**The City's count** (Aug 2, 2024, which review 7 excluded for level) has 9% of southbound cars turning left here. The plan has 12.5%.

**Fix.**
1. Make the southbound left protected only: in phase 2 write `"464665346#1": "sr"`. The sizing then gives the lead what the left needs, about 29 s for 348/h.
2. Take the plaza pair out as its own phase (run it with the 39 Ave pair, yielding), or hold it at 7 s.
3. With both, southbound through gets about 85 s and northbound about 55 s (1,505/h needs 42 s).
4. Test it as a one-junction A/B against the old netconvert phases at this signal, with everything else as r12. Read MACLEOD12 S first: it needs 2,530/h or more to pass.

**Expected:** 3 to 5 sites (MACLEOD12 S to 15 S), and 42AVS2B A, which is starved by the same shortfall (353/h of 644 enter 42 Ave eastbound at 46 km/h).

## 2. Jam map: the purple is mostly not cut-through

**Where:** `jam_map.py` lines 59 and 186–191. A side street is purple when 150 or more cars an hour enter it and under 20% of them start or end **on that piece**.

Measured on `odtp8_main_s2`, 4:30–5:00 pm (the map in Jaime's notes), against the planned routes:

| | Pieces |
|---|---|
| Purple | 27 (1.7 km) |
| Type `unclassified` (Horton Road SW 9, 3 Street SW 3, 1A Street SW 2 …) | 20 |
| Type `residential` | 7 |
| Most of its cars start or end their trip within 400 m | **20** |
| Speed class "jammed" (under 30% of the limit) | **24** |

- **A street is cut into pieces at every corner**, so a trip that starts two pieces away counts as "through". 70% of all cars on the purple pieces are within 400 m of their own start or end. Horton Road is purple because 275 cars an hour are born at its north end (the point source in review 12, section 1b), not because anyone cuts through.
- **Review 8 asked for purple on `residential` only.** That was not done.
- **Purple wins over red.** The purple test runs before the jam test, so a street that is both shows purple. 24 of the 27 are standing queues that the legend describes as busy.
- The three real cases are `-16680462#1` (5 Street SE, 351 cars, 4 local), `1564272686` (Haddon Road SW, 244, 13 local) and Horton Road's south end.

**Fix.**
1. Decide "cut-through" from routes, not from the piece: a car is cutting through when it is more than 400 m from both ends of its trip. `experiment.py` can write `--vehroute-output` for the sampled cars, or use the planned routes.
2. Residential streets only.
3. Draw jammed first. Show cut-through as a purple outline round the speed colour, so both can be read.

## 3. Jam map: a red light reads as a jam

**Where:** `jam_map.py` line 184: `speed ÷ limit`, where speed is averaged over the time cars spend on the piece.

A car that waits 40 s at a light on a 300 m piece averages 35% of the limit. That is "crawling" with no congestion at all. In the first quarter-hour, on an empty network:

| Main-road pieces of 60 m or more, 3:00–3:15 | Green | Yellow | Orange | Red |
|---|---|---|---|---|
| Ending at a signal (61) | 11 | 11 | 13 | 26 |
| Others (381) | 352 | 13 | 10 | 6 |

- 4.9 km of main road is red in the 3:00–3:30 panel, 9.8 km at 4:00–4:30 and 12.3 km at 4:30–5:00, of about 76 km. About 5 km of the red is there before any jam.
- Review 8 found this for pieces under 60 m, and those are now hidden (99–104 pieces per panel). The longer approaches still have it.

**Fix.** On a piece that ends at a signal, colour by time per car against the cycle: green under half a cycle, yellow up to one, orange up to two, red over two ("you wait more than two lights"). Both numbers are in the data (`sampledSeconds ÷ entered`). Keep `speed ÷ limit` between signals and on Glenmore.

**Other checks on the map.**
- **Time windows: correct.** Each panel uses the 15-minute blocks that begin inside it; titles and the 12-hour clock are right; the dots use the 4–5 pm hour from `ed.xml` and the same count as `experiment.py` (entered + departed).
- **The dots are the same in all four panels** but sit on panels labelled 3:00 and 3:30. Draw them once, or only on the 4–5 pm panels.
- **Both directions overlap.** One panel pixel is about 6 m and the two directions of a road are 7–15 m apart, so the worse direction covers the other. Macleod southbound jams while northbound flows, and the map cannot show it.
- **A main road with no cars is grey**, the same as a side street, and grey is not in the legend. A road starved by a jam upstream looks like a road that is not modelled.
- **The file in the notes is two builds old.** `jam_map_new_demand.*` and `drive_trips_new_demand.html` are from `odtp8_main_s2` (33%). The r12 runs (47%) have no `ed15.xml` or FCD, so no current picture exists.
- **A run does not keep its network.** `run.json` holds the path of `macleod.net.xml`, which has been rebuilt since. The pictures for `odtp8_main_s2` can no longer be remade exactly. Copy the network into the run folder, or store its hash and refuse on a mismatch (review 8 asked for the hash).

## 4. Drive-it page

**Real paths, right timing.** For all 8 trips on the page, travel time, time stood still and length match the raw FCD to the second (for example the Heritage trip: 767 s, 307 s stood, 5.5 km). The free-flow time is the same path at the speed limit, as the footer says. Five of the eight cars left their planned route on the way, so the page shows what the simulation did, not the plan.

**What it leaves out.**

| Of 1,159 sampled cars | |
|---|---|
| Shown as candidates (finished inside 3–5 pm) | 1,058 |
| Still driving at 5:00, dropped | 95 (8%) |
| Removed by SUMO mid-trip, dropped | 3 |
| Waited over a minute to get onto the map | 63 (31 over 5 minutes, longest 90 minutes) |

- **"Left (pm)" is when the car got onto the map**, not when it wanted to leave. The wait outside is the largest delay in this model and the page does not show it. The 3,069 cars that never got in are not in the sample at all.
- **Only finished trips** can be "typical", so the worst trips are never picked.
- **A stop draws nothing.** The line is coloured by the speed at each point, and a standing car covers no distance. The Heritage trip stood 5:07 of 12:47 and its line is almost all green in the screenshot.
- **Pattern labels do not always fit.** "Southland → Macleod" shows a car from Blackfoot via Heritage, Fairmount, 94 Ave and 2 Street, 8.4 km. The test only asks for 150 m on Southland somewhere before Macleod. "Blackfoot northbound, end to end" ends at 46 Ave.
- **Two of the three random trips are the same trip** (46 Ave SE to Glenmore via Blackfoot) at different times.

**Phone.**
- The layout is built for a phone: viewport tag, bottom sheet, 40–48 px buttons, safe-area padding, dark mode.
- **In the saved phone screenshot the start of the selected trip is under the sheet** and no base map is drawn. The code pads the fit by the sheet's height, so this may be the screenshot's timing; it needs one look on a real phone.
- **The grab bar does nothing.** The sheet is fixed at half the screen and cannot be pulled down, so the map is never more than half the screen.
- The title is cut to "Macleo… › Drive along · odtp8_…".
- The page needs the internet (Leaflet from unpkg, tiles from Esri) and has to be opened from a web address on a phone; `--docs` writes `docs/trips.html` for that.

**Fix.**
1. Record the wait outside: add `--tripinfo-output` for the sampled cars and show "waited 4:10 to get on the road".
2. Include unfinished trips, marked "still driving at 5:00".
3. Colour the line by average speed over each 100 m of road, stops included, so a queue is red.
4. Tighten the patterns: the trip must start on the first road and end on or just past the last. Drop random trips that repeat a from/to pair.
5. Make the grab bar collapse the sheet to one line.

## Ideas for the two visuals (for a non-engineer)

**Clearer**
- Plain words in the legends: "moving, slowing, crawling, stuck" for the roads; "matches the City's count, close, off" for the dots. Leave "GEH" and "% of limit" for the footer.
- One headline number per panel: "12 km of main road stuck at 4:30 (5 km at 3:00)".
- Two thin stripes per road, one per direction, like a phone map's traffic layer.
- Name the stop by its signal: "Stood 1:10 at Macleod & Southland". The page has the street only; the nearest signal's cross street is in the network.

**More fun**
- A play button on the drive-it page: a dot drives the route at 20× speed with a running clock and a second, ghost dot that drives the same route with no traffic. The gap between them is the delay, and no number has to be read.
- Three cars per pattern in place of one: luckiest, typical and unluckiest of the sample ("6:10, 12:47, 21:30").
- "This car changed its mind": mark the cars that left their planned route and draw the planned route as a dotted line.
- Put the jam map on the same Leaflet page with a time slider from 3:00 to 5:00, in place of the PNG and GIF. Tap a road for cars per hour, speed and the City's count. Tap a jam to list the sampled cars that drove through it.
- "Race two routes": pick two trips between the same two places by different roads and play them together.

## 5. Shared cycles and offsets

**Where:** `estimate_timings.py` lines 401–416 and 571–574.

**What the rule did.** 10 signals went from 120 to 150 s (the log's 11 includes `4588754037`, which is a permanent green and was already 150 s). Yellows are unchanged at all of them.

**What it missed or made.**

| Pair | Distance | Cycles | Note |
|---|---|---|---|
| The two southern Elbow group signals | 78 m | 150 / 120 | Review 12's 39 m pair; neither is near a wave signal |
| `GS_27478569` and `GS_767282626` (Centre Street / Fairmount) | 40 m | 120 / 150 | |
| `joinedS_2111078521_31364987` and Macleod & 58 Ave | 183 m by road | 122 / 150 | Review 12's 122 s plan, still 122 s |
| `172423734` and Macleod & Heritage | 175 m by road | 120 / 150 | 253 m between centres, so missed by 3 m |
| `172421088` and Macleod & Heritage | 212 m by road | 120 / 150 | |
| 3 Street & 61 Ave and 1A Street & 61 Ave | 137 m | 150 / 120 | New: the first was harmonised |
| 79 Ave & Heritage and 77 Ave & Heritage | 192 m | 150 / 120 | New |
| 1 Street & 42 Ave and 42 Ave & 39 Ave SE | 207 m | 150 / 120 | New, on the 42 Ave chain |

- The test is a straight line between junction centres and only to a wave signal. Review 12 measured along the road. A big junction's centre is 40–70 m from its stop lines.
- **The offset is the neighbour's offset plus travel time.** A wave signal's offset places its southbound green; its first phase can be anything. So the rule lines up two first phases. For the heaviest movement between each pair, at 40 km/h:

  | Direction | First car arrives on green | On red |
  |---|---|---|
  | Wave signal → neighbour (10 pairs) | 8 (but 47–99 s into the green at six) | 2 (waits of 4 and 6 s) |
  | Neighbour → wave signal (9 pairs) | 0 | **9**: waits of 58–122 s at eight, 1 s at the other |

  The second row is the one that matters, because the queue that blocks is the one into Macleod. Examples: Southland westbound from Bonaventure, 1,011/h, waits 58 s for a 38 s green; Southland eastbound from Horton, 790/h, 65 s; 42 Ave westbound from 1 Street, 447/h, 74 s.
- The A/B agrees that the offsets do little: +1 point, inside the seed range. The 460 fewer cars not inserted are likely from the cycle alone.

**Fix.**
1. Measure along the road, and repeat until nothing changes, so a chain of close signals all share one cycle.
2. Set each neighbour's offset from one movement: its green toward the wave signal starts so that the first car arrives as the wave signal's side-street green opens.
3. Round every plan to a whole 120 or 150 s.

## 6. Reproducibility from a clean clone

**What works.**
- With main's `macleod.osm.xml` and `data/raw/speeds.geojson`, `build_network.py` in a fresh worktree gives a network identical to main's below the header, and identical patch files (`aerial.con.xml`, `continuity.con.xml`, `lanes.con.xml`, `restored_turns.con.xml`, `left_bays.con.xml`, `speeds.edg.xml`).
- `estimate_timings.py` on that network and main's demand rewrites the committed plan with no difference.
- `duarouter -n macleod.net.xml -r variants/demand_odtp.rou.xml --repair --weights.priority-factor 3` rewrites main's `demand.rou.xml` with no difference.
- The passes run in a fixed order and the hand phases all resolve.

**What a clean clone hits.**

| Gap | What happens |
|---|---|
| No `data/raw/speeds.geojson` (gitignored; `fetch_data.py` makes it) | The build prints one bracketed line and carries on with **no City speed limits**. I built it: 40,607 lines of the network differ. The committed `speeds.edg.xml` is not used as a fallback |
| The demand step | The `duarouter --repair` command above is in no script and not in the README. Without it there is no `demand.rou.xml`, and `estimate_timings.py` needs one |
| The README | Stops at `smoke_test.py`. It does not mention the demand, the plan, `experiment.py` or the visuals |
| The OSM download | Live, with no date. A mapper splitting one way renumbers its pieces, and the hard-coded edge ids (`AERIAL_*`, `HAND_PHASES`, `DOUBLE_LEFTS`, the count sites) stop matching. Each mismatch prints a line starting "!" and the build continues |
| `fetch_data.py` | Also live. Count targets and speeds can move under the committed files |
| `variants/demand_odtp.rou.xml` | The committed input. How it was made (the `build_demand.py` flags) is not recorded |

**Fix.**
1. One script, `scripts/rebuild.py`: network, demand re-route, plan, in order, each step stopping on any "!" line.
2. Stop the build when the speed file is missing, or fall back to the committed `speeds.edg.xml`.
3. Pin the map: add `[date:"2026-12-23T00:00:00Z"]` to the Overpass query and commit the file's SHA-256; stop on a mismatch.
4. Write the hashes of the network, demand, plan and target file into `run.json` and `results.csv` (review 8, still open).

**Seen in passing:** `variants/demand_odtp.rou.xml` and `variants/demand_ctrl.rou.xml` carry full local Windows paths, with the PC's user folder name, in their headers. The repository is public. Strip the header comment before committing route files.

## 7. Turn bans, aerial patches, lane continuity, restore-turns

**They interact cleanly in general.** No signal has a link without a green. Every fix from reviews 9, 11 and 12 that I looked for is in the network with the lanes and feeds the log gives: `1560907168` and `_n`, `460544426#0`, `199120402` and `_e`, `468622631`, `495775864` and `_s`, `253744928#1_n`, `1475145921#0`, `127619001#0–#2`, `453229265#0`, `460544407#0` and `_s`, `-198384136#2`, `200876378#0`.

**Leftovers.**

- **8 banned turns are still in the network** (79 before review 8). Bans are applied only when OSM is read in pass 1. Every later pass reads the SUMO network, so any connection file can put a banned turn back.

  | Banned turn | Put back by | Planned 4–5 pm |
  |---|---|---|
  | Blackfoot SB → 58 Ave WB (`460544406#0` → `460544404#0`) | `JOINED_RIGHTS` | 0 |
  | 42 Ave EB → Blackfoot SB (`460895719#0` → `460895718#0`) | `JOINED_RIGHTS`, aerial pass | 0 |
  | 42 Ave WB → Macleod NB (`198384138#0` → `234839792#0`) | aerial pass, left bays | 0 |
  | 42 Ave EB → Macleod SB (`460895709#0` → `460895707#0`) | pass 1 | 1 |
  | 99 Ave SE → Macleod (`-463423024#1` → `463423026`) | restore-turns | **73** |
  | Macleod → 99 Ave SE and SW (two) | restore-turns | 0 |
  | `32220759` → `463415912#1` (left, no signal) | pass 1 | 0 |

  Review 8 asked for `JOINED_RIGHTS` to be deleted; it is still there. The effect today is 74 cars an hour. The fix is a check at the end of the build that reads the relations and fails on any banned connection.
- **Lane continuity skips signals**, so these still have a lane with no feed or no exit:
  - 42 Ave eastbound through the 1 Street signal: `127619018#0` lane 1 has no exit, `127619018#3` lane 1 no feed. One working lane, as review 8 found.
  - `-127619018#9` lane 1 (42 Ave westbound leaving 39 Ave SE): the new through lane of review 12 feeds lane 0 only.
  - `464855635#4` lane 1 (Macleod northbound, 109 m, 1,751/h planned): no feed.
  - `453229249` (42 Ave SE): 3 of 4 lanes with no feed. `198384138#0` lane 2 and `202727237` lane 1: as in review 8.
- **Yellow and all-red.** Harmonising changed no yellow. No plan has an all-red phase, which the script's header lists as open. Against a rough version of the usual rule (yellow by approach speed, all-red by the length of the path across), every signal is short: 54 of 70 by more than 2 s, 22 by more than 3 s. The widest are Macleod & 61 Ave (51 m, 4 s yellow, about 5 s short) and Macleod & 71 Ave (61 m). Of the harmonised signals the shortest is 3 Street & 61 Ave (37 m, 3 s yellow). In SUMO this costs 24–26 collisions a run (r12) and makes capacity look about 5% better than a real plan would. Adding all-red will lower the score a little, so do it once, for every signal, and not in the middle of an A/B.

## 8. What score is reachable

The 73 sites on r12, by what stops them:

| Group | Sites | Which |
|---|---|---|
| Pass now | 33–35 (47%) | |
| Plan is right, simulation loses it | 24 | |
| – Macleod southbound from 39 Ave | 5 | MACLEOD12 S, 13 S, 13A S, 14 S, 15 S |
| – Elbow | 6 | ELBOW3 A and B, ELBOW4 B, ELBOW5 A and B, ELBOW6 B |
| – Southland and Macleod south of Heritage | 7 | MACLEOD16 S, 17 S, SOUTHL5 A and B, SOUTHL6 A and B, SOUTHL7 A |
| – 42 Ave eastbound | 3 | 42AVS2 A, 42AVS2A A, 42AVS2B A |
| – Glenmore westbound, Blackfoot | 3 | GLENMORE7 B (6.2), GLENMORE8 B (9.3), BLACKF7 A (5.1) |
| The demand never asks for it | 16 | BLACKF5 B, HERITAGE5 A and B, SIFTON1 A and B, SOUTHL8 B, BLACKF6 A and B, BLACKF2A A and B, BLACKF4 B, BLACKF8 A, 58AVS3 A, 42AVS2B B, FAIRMOUNT2 A, ELBOW4 A |

- 39 of the 40 misses are too low; one (SOUTHL6 B) is too high. Simulated over counted is 0.80.
- **Ceiling of this demand file:** 56 of 73 = 77%.
- **Reachable with work already defined:**

  | Step | Sites likely | Score after |
  |---|---|---|
  | Now | | 47% |
  | Macleod & 39 Ave southbound (finding 1) | +3 to +5, and 42AVS2B A | 52–55% |
  | Elbow group (with the demand helper) | +4 to +6 | 58–63% |
  | Macleod & Southland lefts (review 12, item 3) | +3 to +5 | 62–70% |
  | 42 Ave eastbound at Manhattan, Glenmore westbound | +1 to +3 | 63–74% |

  **A fair expectation is 60–65%.** Each freed queue sends its cars to the next one, so the high ends will not all arrive together.
- Beyond 77% needs the 16 sites the demand never asks for. BLACKF5 B alone (target 4,225, plan 1,510) is a siting question from review 12.

## Next 5 actions, by value

1. **Macleod & 39 Ave southbound:** protected left sized to its volume, plaza phase folded away, one-junction A/B against the old phases. 5 to 6 sites; one hand-phase edit and one 3-seed run.
2. **Elbow group** (in progress): 6 sites and 57% of the backlog. When it lands, re-run `estimate_timings.py`, because the three signals there still run 150 / 120 / 120 with offset 0.
3. **Macleod & Southland:** hold the planned lefts to the turning counts and make the dual lefts protected. 7 sites sit behind it and 22% of the backlog.
4. **The 16 never-asked sites:** re-site BLACKF5 B, feed HERITAGE5 A and SIFTON1 B, fill the SOUTHL8 B and BLACKF8 A entrances, raise Blackfoot northbound (BLACKF2A A, BLACKF6 A). This is the only route past 77%.
5. **One rebuild script with hard stops, and a `--detail --fcd-sample 0.02 --tripinfo` seed on every headline run** (findings 6 and 4). No points, but every A/B above depends on the first, and the second gives Jaime a current jam map and drive-it page and gives the next review lane and delay data.

The visual fixes (findings 2 to 4) are small edits to two scripts and need no run beyond the one in action 5.
