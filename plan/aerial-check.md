# Aerial check: the real intersections against the SUMO network

Review 5, Dec 22 (late). Branch `review-5`, cut from main `9bf0932`.

Earlier reviews compared the network with OpenStreetMap. This one compares it with a photograph of the road.

## What I used

- **Photo:** the City of Calgary's own orthophoto, `gis.calgary.ca/arcgis/rest/services/pub_Orthophotos/CurrentOrthophoto/ImageServer`. Public, no account. The service says: photographed **July 1, July 8 and August 12, 2025**, 7.5 cm pixels, copyright City of Calgary. Lane lines, stop bars, turn arrows, islands and signal masts are all readable.
- **Volume:** 29 requests in total (27 pictures, 2 metadata reads). The pictures are in a scratch folder, not in the repo.
- **Network:** `sim/macleod/macleod.net.xml` written Dec 22, 23:19, which is after `82dce05`. Read with sumolib. No simulation was run.
- **How to read the lane strings:** lanes are listed kerb to median. `s` straight, `l` left, `r` right, `rs` shared. "Slip" means a right-turn lane that leaves before the stop line and passes behind an island.

## What I could not see

- **Signal phases.** A photo shows masts and stop bars, not arrows on the signal head. "Signalised" below means stop bars and masts are there.
- **Turn bans on signs.** A missing right turn is called a mismatch only where the corner is an ordinary corner or has a slip lane.
- **Bay lengths** are rough: I read them off one 130 to 150 m picture per junction, so "at least 50 m" often means the bay ran off the picture.
- **Paint changes.** The photo is from summer 2025. The counts are 2019 to 2024. Nothing looked newly built, but I can't rule out re-striping.

## Summary

All 15 junctions are signalised in the photo and are traffic lights in the network. Lane counts on Macleod itself are mostly right now. The trouble is in three places: turns that don't exist in the network, the left-turn roadways on Blackfoot, and cross streets.

| # | Intersection | Mismatches | Worst mismatch |
|---|---|---|---|
| 1 | Macleod & Glenmore | 1 (minor) | Two extra mini-signals and ramp-to-ramp links the photo doesn't show |
| 2 | Macleod & Heritage | 1 (minor) | Eastbound left bay is about 85 m, network has 42 m |
| 3 | Macleod & Southland | 5 | No right turn from Southland onto Macleod, either way; southbound Macleod has 5 through lanes where there are 3 |
| 4 | Macleod & 58 Ave | 1 | No right turn from 58 Ave westbound onto Macleod northbound |
| 5 | Macleod & 42 Ave | 4 | No right turn from Macleod northbound onto 42 Ave; 42 Ave westbound is one lane short |
| 6 | Macleod & 39 Ave | 3 | Northbound left lane is wired to a parking lot; left turns share a through lane |
| 7 | Macleod & 71 Ave | 4 | Northbound has 5 lanes in the photo, 3 in the network, with a shared left |
| 8 | Blackfoot & Glenmore | 1 | The off-ramp's two left-turn lanes are one lane |
| 9 | Blackfoot & 58 Ave | 3 | Both double left-turn roadways on 58 Ave lead only to a U-turn |
| 10 | Blackfoot & 42 Ave | 5 | Blackfoot southbound cannot turn left onto 42 Ave at all |
| 11 | Blackfoot & Heritage | 0 | Matches |
| 12 | Blackfoot at 46 Ave | 3 | Northbound has no left bay; both side streets are 1 lane where there are 3 plus a slip |
| 13 | Fairmount & Heritage | 2 | No right turn from Heritage onto Fairmount, either way |
| 14 | 42 Ave & Manhattan Rd | 2 | 42 Ave has one through lane each way at the signal; the photo shows two |
| 15 | Macleod & 50 Ave, Macleod & 61 Ave | 5 | Three right turns missing at 50 Ave; the Chinook exit is 1 lane, not 3 |

**Three patterns account for most of it.**

1. **Missing turns at signals.** A script pass over all 80 signals finds 30-odd turns between two real roads with no connection. I looked at 14 of them on the photo: 13 are plainly a normal corner or a slip lane in real life, and one (Macleod & 61 Ave) is in shadow but looks the same. The list is at the end.
2. **Blackfoot's left-turn roadways.** At 42 Ave and 58 Ave the left-turn lanes run on their own strip of road between two islands. After the forced join in `82dce05` four of those strips connect only to the opposite direction of the same road, which is a U-turn.
3. **Cross streets with one lane.** 46 Ave, Manhattan Rd, 71 Ave SW and the Chinook exit come in as one lane doing everything. The photo shows a left lane, one or two through lanes and a slip.

## Per intersection

### 1. Macleod & Glenmore: `cluster_2818419609_3205388415_3205388416_485359389_#1more`

Photo: a single-point interchange. Macleod is on the bridge, Glenmore runs underneath, and all four ramps meet at one signal on the deck. Tyre marks show the four left-turn arcs crossing in the middle.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | right lane to slip, 3 through, 1 left; 5 lanes for 130 m or more | `200345607#0` `s\|s\|s\|l`, 5 lanes for 76 m upstream | Match |
| Macleod NB | 1 left (90 m or more), 3 through, right lane to slip | `460544434#0` `s\|s\|s\|l`, 5 lanes for 72 m upstream | Match |
| EB off-ramp | 2 left lanes, right slip | `455709532` `s\|L\|L` | Match |
| WB off-ramp | 2 left lanes, right slip | `464635545` → `464635539` 2 lanes | Match |

- **Mismatch (minor, medium confidence):** the network has two more signals, `485359384` and `2103349249`, 6 m before the main one on each ramp, 3 links each. They exist to serve `200345609` and `200345617`, which let a car go from one off-ramp straight to the opposite on-ramp. The photo shows one stop line per ramp and no marked path for that. Worth removing both edges and both signals so the ramp lefts pass one signal, not two.

### 2. Macleod & Heritage: `cluster_2429679078_30001592_667719032_667719095`

Photo: four slip lanes with islands.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | slip, 3 through, 1 left | `32219831#0` `s\|s\|s\|l` | Match |
| Macleod NB | slip, 3 through, 1 left | `459807832#0` `s\|s\|s\|l` | Match |
| Heritage WB | slip, 2 through, 1 left, bay 90 m or more | `459807836#0` `s\|s\|l`, 96 m | Match |
| Heritage EB | slip, 2 through, 1 left, bay about 85 m | `201502693#0` `s\|s\|l`, bay 42 m | Bay short |

- The southbound side is 5 lanes wide for more than 200 m north of the stop line. The network has 5 lanes for 174 m, then 4 (`493339826`), then 3. Minor.

### 3. Macleod & Southland: `cluster_12637191679_30035310_667719395_667720378`

Photo: slip lanes with islands on the north-east, south-east and south-west corners. The north-west corner is an ordinary corner.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | right-only lane (arrow visible), 3 through, 1 left; all 5 lanes run 150 m or more | `1425971197#0`, 0 m long, `rs\|s\|s\|s\|ls`; 5 lanes for 42 m, then 3 | **5 through lanes instead of 3; turn lanes 42 m instead of 150 m** |
| Macleod NB | 1 left (queue of 6, bay over 100 m), 3 through, right lane to slip | `459807829#0` `rs\|s\|s\|s\|l` | **4 through instead of 3** |
| Southland EB | 2 left, 2 through, right lane to slip | `459807827#0` `s\|s\|s\|l\|l` | **3 through instead of 2; kerb lane should be the right turn** |
| Southland WB | slip, 2 through, 2 left | `202588225#0` `s\|s\|l\|l` | Lanes match |

- **Mismatch (major):** no right turn from Southland EB onto Macleod SB (`459807827#0` → `459807825#0`), and none from Southland WB onto Macleod NB (`202588225#0` → `459807823#0`). I found no slip edge for either within 150 m. Both slips are in the photo with cars on them.
- Southbound lanes 2 and 3 both feed exit lane 2 of `459807825#0`.
- `459807814` upstream of the eastbound approach is 6 lanes for 54 m, all straight. The road there is 4 to 5 lanes.

### 4. Macleod & 58 Ave: `cluster_12457541059_12457541060_12457541061_12457541062`

Photo: ordinary corners, no islands.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | 4 through (kerb lane shared right), 1 left | `201498658#1` `rs\|s\|s\|s\|l` | Match |
| Macleod NB | 1 left, 3 through (kerb shared right) | `464649287#1` `rs\|s\|s\|l` | Match |
| 58 Ave EB | 1 left, 2 through | `55324171#1` `rs\|s\|l` | Match |
| 58 Ave WB | 2 through, 1 left | `1451440581#0` `s\|s\|l` | Lanes match |

- **Mismatch:** no right turn from 58 Ave WB onto Macleod NB (`1451440581#0` → `460544429#0`).

### 5. Macleod & 42 Ave: `cluster_1412036289_1412036319_27337338_677703751`

Photo: Macleod runs at an angle here. Island and slip on the north-east corner (42 Ave to Macleod northbound) and small islands on the west side.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod NB | 1 left, 3 through, right from the kerb lane at an ordinary corner | `464665343#2` `s\|s\|s\|l` | **No right turn** |
| Macleod SB | 3 through, 1 left | `464665349#9` `s\|s\|s\|l` | No right turn (minor: local street) |
| 42 Ave WB | 3 lanes for 90 m or more: kerb lane to the slip, then 2 lanes at the stop bar | `198384138#0` 2 lanes, 52 m, `rs\|l` | **One lane short** |
| 42 Ave EB (west side, local) | 1 lane left and through, slip right | `460895709#0` 1 lane + slip `232815436` | Match |

- **Mismatch (major):** Macleod NB cannot turn right onto 42 Ave eastbound (`464665343#2` → `232815437#1`). That is the way from Macleod to Blackfoot.
- **Mismatch (major):** 42 Ave westbound. The two stop-bar lanes have no arrows I can read. The street opposite is a one-lane local road, so both lanes must mostly turn left onto Macleod southbound. The network gives that left one lane and puts the right turn at the stop line instead of on the slip. Medium confidence on "two left lanes", high on "three lanes".
- **Mismatch:** 42 Ave eastbound leaving the junction is 2 lanes in the photo and 1 lane for 51 m in the network (`232815437#1`).

### 6. Macleod & 39 Ave: `cluster_10216135056_13302702747_27337902_4752133606_#1more`

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | 3 through (kerb shared right), 1 left; 4 lanes upstream too | `464665346#1` 5 lanes, 93 m, `r\|s\|s\|s\|l` | **One lane too many** |
| Macleod NB | 1 left (bay 45 m or more), 3 through | `464665350#1` `rs\|s\|Ls\|r` | **Left lane miswired** |
| 39 Ave EB, WB | 1 lane each | 1 lane each | Match |

- **Mismatch (major):** northbound, the median lane's only connection is a right turn into parking-lot road `482385667`. The real left turn onto 39 Ave shares through lane 2. It should be `rs|s|s|l`.
- **Mismatch:** the southbound right-only lane doesn't exist. The kerb lane is shared.
- **Mismatch (minor):** two parking-lot driveways (`-482385667`, `1450412539`) are full signal approaches. The signal has 34 links.

### 7. Macleod & 71 Ave: `cluster_11800010674_12588680133_172682934_2434370559_#1more`

Photo: islands and slips on the north-west and south-east corners.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod NB | 1 left bay, 3 through, right lane to slip: 5 lanes at the stop line, 4 lanes 60 m back | `460544443#0` 3 lanes `rs\|s\|ls`, plus one-lane link `235371190` fed from the kerb lane of `51312144#7` (`R\|s\|s`) | **Two lanes short, left shared** |
| Macleod SB | slip, 3 through, 1 left (bay 55 m or more) | `460544439#0` `rs\|s\|s\|l`, 4 lanes for 38 m | Lanes match, bay short |
| 71 Ave EB | 2 lanes at the stop bar for 30 m or more | `460544437#0` 1 lane | One lane short |
| 71 Ave WB | through/right lane, left lane (arrow visible) | `-460544440` `s\|l` | **No right turn** |

- **Mismatch (major):** northbound. OpenStreetMap draws the turn lane as a separate link, and the network treats it as its own approach with left, right and through. Macleod is left with two clean through lanes. This is the junction the log has watched since the known-answer test.
- **Mismatch:** no right turn from 71 Ave WB onto Macleod NB (`-460544440` → `464635538#0`).

### 8. Blackfoot & Glenmore: `cluster_30001743_577418441`

Photo: Blackfoot crosses over Glenmore. Three loops and the direct ramps are free-flowing with no signals, and the network has none there. The one signal is south of the bridge, where the eastbound off-ramp meets Blackfoot.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| EB off-ramp | Splits about 60 m back: a free branch to Blackfoot southbound, and **2 lanes** to the signal, both turning left to Blackfoot northbound | `202727237` 1 lane, 97 m, `lr` | **One lane short** |
| Blackfoot SB | 3 through | `463617349` 3 lanes | Match |
| Blackfoot NB | 3 through | `202727230#1` 3 lanes | Match |

- **Mismatch (major):** Glenmore eastbound to Blackfoot northbound has half its real capacity.
- The network also allows a right turn at the signal. The corner in the photo is square, and southbound cars use the free branch. Minor.

### 9. Blackfoot & 58 Ave: `cluster_2600328343_2600328388_4721615160_4721615163_#5more`

Photo: four islands. On 58 Ave the left-turn lanes are on their own strip of road between two islands.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Blackfoot SB | slip, 3 through, 1 left (bay 50 m or more) | `460544406#0` `s\|s\|s` + left link `478994859#0` | Lanes match |
| Blackfoot NB | 2 left, 3 through, right lane to slip | `460544410#0` `s\|s\|s\|l\|l` | Match |
| 58 Ave EB | 2 left on their own roadway, 2 through, slip | `460544403#0` `rs\|s\|l` + link `496322298#0` (2 lanes, 88 m) | **Left roadway goes nowhere useful** |
| 58 Ave WB | slip, 2 through, 2 left on their own roadway | `460544413#0` `rs\|ls` + link `478994853#0` (2 lanes, 45 m) | **Left roadway goes nowhere useful** |

- **Mismatch (major):** `496322298#0` connects only to `460544404#0`, which is 58 Ave westbound. It should go to Blackfoot northbound, `460544412#0`. Eastbound left-turners use one lane of the main edge instead of two.
- **Mismatch (major):** `478994853#0` connects only to `460544408#0`, 58 Ave eastbound. It should go to Blackfoot southbound, `460544400#0`. Westbound lefts share a through lane.
- **Mismatch:** no right turn from Blackfoot SB onto 58 Ave WB (`460544406#0` → `460544404#0`). The north-west slip is in the photo.
- Both westbound edges have no incoming edge: the network ends there.

### 10. Blackfoot & 42 Ave: `cluster_12368523551_12368523552_12368523553_12368523555_#2more`

Photo: four islands.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Blackfoot SB | slip, 3 through, 1 left on its own roadway behind a grass median (one wide lane, one arrow, 60 m or more) | `453229264#0` `s\|s\|s` + link `453229265#0` (2 lanes, 139 m) | **No left turn onto 42 Ave** |
| Blackfoot NB | 2 left (two arrows) on their own roadway, 3 through, right lane to slip | `198385051#0` `s\|s\|s` + link `453229266#0` (2 lanes, 51 m) `rs\|ls` | **Left roadway miswired** |
| 42 Ave EB | 1 left, 2 through, slip | `460895719#0` `s\|ls\|l` | Middle lane wrongly shares the left |
| 42 Ave WB | slip, 2 through, 1 left | `453229248#0` `s\|ls\|l` | Middle lane wrongly shares the left |

- **Mismatch (major):** `453229265#0` connects only to `460895716#0`, Blackfoot northbound. That is a U-turn. Nothing connects Blackfoot southbound to 42 Ave eastbound (`453229250#0`).
- **Mismatch (major):** the northbound left roadway carries right turns, through traffic, lefts and a U-turn. It should be two left lanes onto 42 Ave westbound (`453229247#0`) and nothing else.
- **Mismatch:** no right turn from 42 Ave EB onto Blackfoot SB (`460895719#0` → `460895718#0`). The south-west slip is in the photo.
- The southbound left roadway is 2 lanes in the network and one wide lane in the photo.

### 11. Blackfoot & Heritage: `cluster_12451356075_12451356076_12451356077_12451356078`, slip signal `4315021820`

Photo: four islands, roads at an angle.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Blackfoot SB | 2 right-turn lanes (two arrows) onto a signalised slip, 3 through, 1 left | `459807806#0` `s\|s\|s\|l`; slip `1339366306#0` 2 lanes, 104 m | Match |
| Blackfoot NB | 1 left, 3 through, right lane to slip | `459807805#0` `s\|s\|s\|l` | Match |
| Heritage EB | 2 left, 2 through, slip | `459807812#0` `s\|s\|l\|l` | Match |
| Heritage WB | 2 left, 2 through, slip (queue three to four abreast) | `459807803#0` `s\|s\|l\|l` | Match, medium confidence |

- The southbound slip starts as one lane (`432461924`, 124 m). In the photo the two right lanes run beside the through lanes for 60 m or more. Minor.

### 12. Blackfoot at 46 Ave and Manhattan Rd: `cluster_2577745303_2577745311_31424652_74823659`

Photo: four grass islands with slips.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Blackfoot NB | 1 left bay (45 m or more), 3 through, right lane to slip: 5 lanes | `460544426#0` 3 lanes, `rs\|s\|ls` | **No left bay** |
| Blackfoot SB | slip, 3 through, 1 left | `460544414#0` `rs\|s\|s\|l` | Lanes match |
| Manhattan Rd EB | 1 left, 2 through, slip | `460544424#0` 1 lane, 35 m, `lrs` | **Two lanes short** |
| 46 Ave WB | slip, 2 through, 1 left | `460544417#0` 1 lane, 17 m, `lrs` | **Two lanes short** |

- The log (review 3, F4) set northbound to `rs|s|ls` on purpose. The photo shows a marked left bay with a car in it 45 m back, and its own stop bar.

### 13. Fairmount & Heritage: `cluster_2091587317_29399051`

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Heritage EB | 1 left, 2 through | `468622647#2` `s\|s\|l` | **No right turn** |
| Heritage WB | 2 through, 1 left | `468622636#0` `s\|s\|l` | **No right turn** |
| Fairmount NB, SB | one wide lane each, 5 to 7 m at the stop line | 1 lane each | Match |

- **Mismatch:** no right from Heritage EB onto Fairmount SB (`-202588215#27`) or from Heritage WB onto Fairmount NB (`172500735#0`). Both are ordinary corners.

### 14. 42 Ave & Manhattan Rd: `30001872`

Photo: 42 Ave is four lanes, undivided, with no left bays.

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| 42 Ave EB | 2 through lanes, and a separate slip lane to Manhattan Rd starting about 40 m back | `198384136#7` 2 lanes, 31 m, `R\|s`; then `183084829#1` `rs\|ls` | **One through lane for 31 m** |
| 42 Ave WB | 2 lanes, no arrows: kerb lane through and right, inner lane through and left | `198384137#4` `rs\|l` | **One through lane** |
| Manhattan Rd NB | 2 lanes with arrows: left, and through/right | `-4868479#1` `rs\|l` | Match |
| Cleveland Cres SB | 1 lane | 1 lane | Match |

- Review 3 (F4) flagged the eastbound side. It is still there: the kerb lane is forced onto the slip and one lane is left for through traffic.
- Westbound, the inner lane is left-only in the network. Medium to high confidence that it is shared in reality: there is no bay and no arrow.

### 15a. Macleod & 50 Ave: `cluster_27338065_677703267`

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod NB | 1 left, 3 through | `464855642#1` `s\|s\|s\|l` | **No right turn** |
| Macleod SB | 3 through, 1 left | `464855640#1` `s\|s\|s\|l` | No right turn (local street) |
| 50 Ave EB | left bay about 30 m, 2 lanes | `-464256400#2` `s\|s\|l` | **No right turn** |
| 50 Ave WB | right, through, left; 3 lanes for 40 m or more | `-32886547#1` `r\|s\|l`, 3 lanes for 11 m | Bay short |

- Missing: Macleod NB → 50 Ave EB (`32886547#0`), 50 Ave EB → Macleod SB (`464855641#0`), Macleod SB → 50 Ave WB (`464256400#1`). All ordinary corners.

### 15b. Macleod & 61 Ave (Chinook): `cluster_12249862115_12249862116_12249862117_694984785`

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| Macleod SB | 4 through, 1 left | `464649290#0` `rs\|s\|s\|s\|l` | Match |
| Macleod NB | 1 left, 4 through | `464649292#1` `s\|s\|s\|s\|l` | **No right turn** onto 61 Ave (`200345625#0`) |
| 61 Ave WB | 3 lanes; the left lane holds a 5-car queue | `198492045#0` `r\|s\|l`, 47 m | Match |
| Chinook exit EB | 3 lanes with arrows | `463680489#0` 1 lane, service road, `lrs` | **Two lanes short** |

- The north-bound right is under a footbridge shadow in the photo. Medium confidence.

## Ranked fix list

Ranked by how much traffic the mistake touches.

1. **Reconnect Blackfoot's left-turn roadways at 42 Ave and 58 Ave.** Four links: `453229265#0` → `453229250#0`; `453229266#0` → `453229247#0` only, both lanes; `496322298#0` → `460544412#0`; `478994853#0` → `460544400#0`. Drop their U-turn connections. Then take the left turn off the main edges (`460544403#0` lane 2, `460544413#0` lane 1, and the middle lanes of `460895719#0` and `453229248#0`). These came with the forced joins, so write the connections by hand in the same place as `FORCED_JOINS`.
2. **Put back the missing right turns** (list below). Start with Southland ↔ Macleod (both slips), Macleod NB → 42 Ave, the three at 50 Ave, 58 Ave WB → Macleod NB, 71 Ave WB → Macleod NB and Heritage ↔ Fairmount. I did not find the cause. Two things to check first: OpenStreetMap `turn:lanes` tags that say `through` on the kerb lane where the mapper meant `through;right` (netconvert obeys them), and slip-lane ways swallowed by a junction join. Add a check to `report()`: at a signal, every pair of real roads should have a connection unless OpenStreetMap has a turn restriction.
3. **Macleod & Southland lanes.** Southbound `r|s|s|s|l`, not `rs|s|s|s|ls`, with the turn lanes about 150 m long. Northbound 3 through lanes with the right on the slip. Eastbound `r|s|s|l|l`.
4. **Macleod NB at 71 Ave.** Five lanes: left bay, 3 through, right lane to the slip. Fold link `235371190` back into a left lane.
5. **Blackfoot & Glenmore off-ramp `202727237`:** 2 lanes, both left, for the last 60 m.
6. **42 Ave.** Westbound at Macleod: 3 lanes for 90 m, slip plus two left lanes. Eastbound leaving Macleod: 2 lanes (`232815437#1`). At Manhattan Rd: eastbound `198384136#7` needs a third lane for the slip so two go through; westbound `198384137#4` should be `rs|ls`.
7. **Blackfoot at 46 Ave.** Northbound: add the left bay and the right lane (`l` only on the bay). Manhattan Rd and 46 Ave approaches: left, 2 through and a slip each.
8. **Macleod & 39 Ave.** Northbound `rs|s|s|l`. Southbound 4 lanes, not 5. Take the two driveways out of the signal.
9. **Chinook exit at 61 Ave** (`463680489#0`): 3 lanes. **71 Ave EB:** 2 lanes.
10. **Glenmore & Macleod:** remove `200345609`, `200345617` and the two mini-signals.
11. **Bay lengths:** Heritage EB at Macleod (85 m), Macleod SB at 71 Ave (55 m or more), 50 Ave WB (40 m or more).

## Turns with no connection at a signal

From a script over every signal: pairs of real roads (service roads left out) with no connection, U-turns left out. Slip lanes that the network has as separate edges are already removed from this list. "Photo" means I looked at that corner.

| Signal | Missing turn | From → to | Photo |
|---|---|---|---|
| Macleod & Southland | right | `459807827#0` → `459807825#0`; `202588225#0` → `459807823#0` | Slips exist |
| Macleod & 42 Ave | right | `464665343#2` → `232815437#1`; `464665349#9` → `183084830#0` | Ordinary corner; small island |
| Macleod & 50 Ave | right | `464855642#1` → `32886547#0`; `-464256400#2` → `464855641#0`; `464855640#1` → `464256400#1` | Ordinary corners |
| Macleod & 58 Ave | right | `1451440581#0` → `460544429#0` | Ordinary corner |
| Macleod & 61 Ave | right | `464649292#1` → `200345625#0` | Likely |
| Macleod & 71 Ave | right | `-460544440` → `464635538#0` | Ordinary corner |
| Fairmount & Heritage | right | `468622636#0` → `172500735#0`; `468622647#2` → `-202588215#27` | Ordinary corners |
| Blackfoot & 42 Ave | left | `453229264#0` or its link → `453229250#0` | Left roadway exists |
| Blackfoot & 42 Ave | right | `460895719#0` → `460895718#0` | Slip exists |
| Blackfoot & 58 Ave | right | `460544406#0` → `460544404#0` | Slip exists |
| Macleod & 46 Ave | right | `464855632#0` → `-32107201#4` | Not viewed |
| Macleod & 53 Ave | right | `464855638#1` → `4860560#8` | Not viewed |
| Macleod & 99 Ave | right ×4 | `-463423024#1` → `463423026`; `16680424#0` → `471129700`; `459819177#0` → `471129697`; `463423028#0` → `463423024#0` | Not viewed |
| Macleod & Hull Ave / 86 Ave | left | `-480642293#2` → `494694095#27` | Not viewed |
| Heritage & Bonaventure / Flint | right ×2, left | `-468618128#1` → `172504676#0`; `201502708#1` → `-172504677#8`; `201502708#1` → `52559071#0` | Not viewed |
| Heritage & 79 Ave | right | `463396865` → `463396861` | Not viewed |
| Southland & Bonaventure | right ×2 | `1551216213#0` → `-202588222#20`; `459807828#1` → `202588204#0` | Not viewed |
| Southland & Horton / Southport | right ×2 | `251360068#0` → `459807816#0`; `459807818#0` → `459807817#0` | Not viewed |
| Southland & 5 St SE | right | `1551216225` → `16680462#0` | Not viewed |
| Southland & Acadia | right | `1551216239#0` → `199122210#0` | Not viewed |
| Southland & Sacramento | right | `205116248#0` → `196601273#0` | Not viewed |
| 61 Ave & 1A St | right ×2 | `1271955342#1` → `201157565#0`; `1590887770#0` → `198245772#0` | Not viewed |
| 61 Ave & 3 St | right | `1271948657#0` → `-4860557#10` | Not viewed |
| 61 Ave & Centre St | left | `4483122#0` → `196550941#0` | Not viewed |
| 50 Ave & Elbow | right | `460544450#0` → `460544448#0` | Not viewed |

Some of the "not viewed" rows may be real bans. None of the ones I viewed looked like one.
