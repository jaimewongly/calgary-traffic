# Aerial check 9: interchanges, turn-bay lengths, bus lanes and count sites

Dec 23, branch `review-9`, cut from main `fc624b6`. Read-only check: no SUMO runs, no network changes.

This is a second ground-truth pass over what reviews 5, 5b and 5c did not cover. Read those first (`origin/review-5:plan/aerial-check.md`, `origin/review-5b:plan/aerial-check-5b.md`, `origin/review-5c:plan/aerial-check-5c.md`).

## What I used

- **Photo:** City of Calgary `pub_Orthophotos/CurrentOrthophoto` ImageServer, flown July and August 2025, 7.5 cm pixels.
- **Volume:** 34 requests (1 service read, 33 pictures) of the 80 allowed.
- **Tile size:** 480 m square around each signal, 480 m strips along Glenmore, and 210 m squares at count sites, at 12 cm per pixel. So every approach is visible for 200 m or more behind its stop bar, which was the weak spot of the earlier checks.
- **How lengths were measured:** each approach was cut out as a straightened strip with a 10 m ruler along it, starting at the stop bar. Lengths are good to about 10 m. Where a bay ran off the tile I say "at least".
- **Network:** `sim/macleod/macleod.net.xml` written Dec 23, 00:00, read with sumolib.
- **Lane strings** run kerb to median: `r` right, `s` straight, `l` left. "Slip" is a right-turn lane behind an island.
- **Confidence:** high = lane lines, arrows or islands plainly visible; medium = read from kerbs, queues or partly shadowed; low = said so.

## What I could not see

- Signal phases, signs and turn bans.
- Parts of the collector road west of Macleod and the kerb side of the Glenmore mainline under the Macleod bridge are in shadow.
- I did not view 71 Ave & Blackfoot again; review 5c measured it and I have nothing to add.
- Bus lanes: I looked at every tile I fetched, not the whole map.

## Top mismatches

| # | Place | Photo | Network | Confidence |
|---|---|---|---|---|
| 1 | 42 Ave WB into Macleod | 3 lanes for about 115 m | 1 lane between 38 m and 106 m back (`127619001#0` to `#2`), and that is a count site | high |
| 2 | Macleod SB at Southland | left bay about 150 m, kerb right lane at least 215 m | 5 lanes for 42 m, then 3 | high |
| 3 | Blackfoot SB left onto 42 Ave | 1 lane on its own roadway | `453229265#0` is 2 lanes for 140 m | high |
| 4 | Blackfoot SB south of Manhattan | 3 lanes; a kerb lane for the last 100 m; no left bay | `460544407#0` is 4 lanes for 411 m with a left-only lane | high |
| 5 | Macleod at Glenmore, both approaches | 5 lanes for at least 200 m | 5 lanes for 91 m (SB) and 114 m (NB), then 4 | medium-high |
| 6 | Glenmore weaves | WB Blackfoot to Fairmount about 220 m; WB between the loops about 160 m; Blackfoot SB on the bridge about 180 m | 144 m, 116 m, 137 m | medium-high |
| 7 | Macleod on-ramp to Glenmore EB | merge lane about 190 m | 84 m | medium-high |
| 8 | 58 Ave EB at Blackfoot | double left bay about 185 m | about 107 m, fed by 3 and then 2 lanes | medium-high |
| 9 | Heritage EB at Blackfoot | double left bay 120 to 150 m | 41 m (64 m counting a 3-lane piece) | medium-high |
| 10 | Count-site edges | 58 Ave SE WB 2 lanes; Macleod NB at 53 Ave 4 lanes; 42 Ave SW EB 2 lanes | 3, 5 and 1 | high |

Ramps `4483124` and `4813998` are **right at 1 lane**. No fix needed.

## 1. Glenmore Trail interchanges

### 1a. Fairmount to Blackfoot (the two weaves)

Measured along Glenmore from lon -114.06125 eastward.

| Item | Photo | Network | Verdict |
|---|---|---|---|
| EB weave, Fairmount on-ramp to Blackfoot off-ramp | 4 lanes. Painted merge tip at -114.0606, painted exit tip at -114.0572: **about 240 m**. Physical exit nose 60 m further east | `198245754` 4 lanes, 196 m | Lanes match. About 45 m short |
| WB weave, Blackfoot SB on-ramp to Fairmount off-ramp | 4 lanes. Merge tip at -114.0566, exit tip at -114.0597: **about 220 m**. Physical exit nose at -114.0606 | `217651089` 4 lanes, 144 m | Lanes match. **About 75 m short** |
| `4483124`, WB off-ramp to Fairmount | 1 lane from the gore. 2 lanes for the last 65 m before the Fairmount signal (solid line 15 to 45 m, dashed to 65 m) | `4483124` 1 lane 237 m, then `1487860184#0` 2 lanes 51 m | **Match** |
| `4813998`, EB off-ramp to Blackfoot | 1 lane at the gore and for about 100 m. Then 2 lanes for about 70 m to the split, and a 2-lane left roadway of about 80 m to the stop bar | `4813998` 1 lane 104 m, `-AddedOffRampEdge` 2 lanes 79 m, `202727237` 2 lanes 89 m | **Match** |
| Fairmount EB on-ramp | 1 lane, joins as an added lane | `463645026` 1 lane | Match |

- **One wiring point on `4813998-AddedOffRampEdge`:** lane 0 goes only to the right-turn ramp `45409574` and lane 1 only to the left roadway `202727237`. So the two left lanes are fed by one lane for 79 m. The photo shows the split after 70 m of two full lanes; I could not read arrows. Letting lane 0 also feed `202727237` lane 0 would be the safer reading. Low confidence.
- **Fix for the weaves:** move the diverge node of `217651089`/`4483124` about 40 m west and the merge node with `4814000` about 35 m east, so `217651089` is about 220 m. Likewise stretch `198245754` to about 240 m. Medium-high confidence; the painted tips are clear.

### 1b. Glenmore at Blackfoot

Measured along Glenmore from lon -114.0545 eastward. The bridge is at -114.0520.

| Item | Photo | Network | Verdict |
|---|---|---|---|
| EB, loop on-ramp from Blackfoot SB | Added lane from -114.0537 for **about 277 m**, then tapers out | `1552206537` 4 lanes 270 m, lane 0 ends | **Match** |
| EB east of that | 3 lanes; the NB-to-EB ramp adds a lane at -114.0468 | `37352479` 3 lanes, network ends | Match |
| WB, between the two loops | 4 lanes. Loop on-ramp tip at -114.0503, loop exit tip at -114.0526: **about 160 m** | `202727232` 4 lanes, 116 m | About 45 m short |
| WB to NB ramp `9608497` | 2 lanes wide at the gore, 1 lane within 100 m | 1 lane | Match |
| Loops `1570327369`, `45409647`, `4472710`; ramps `4814000`, `9608503` | 1 lane each | 1 lane each | Match |
| Blackfoot SB on the bridge | 4 lanes. Loop on-ramp joins 240 m north of the signal; the kerb lane (right arrows) is trapped to the EB loop, exit tip 70 m north of the signal: **about 180 m** | `9608498` 4 lanes, 137 m | About 40 m short |
| Blackfoot SB at the ramp signal | 3 lanes | `463617349` 3 lanes | Match |
| Blackfoot NB north of the signal | 3 lanes, then an exit lane for the NB-to-WB loop for **about 150 m** | `202727230#2` 3 lanes, `9608506` 4 lanes 63 m | Exit lane about 90 m short. Minor |
| Blackfoot SB, 58 Ave to the Glenmore WB exit | 4 lanes; kerb lane has right arrows and drops at the exit | `453229261` 4 lanes 316 m | Match |
| Blackfoot NB, ramp `9608497` merge | Added lane, continues to 58 Ave | `495775869` 4 lanes | Match |

- **Fix:** lengthen `202727232` to about 160 m and `9608498` to about 180 m by moving their end nodes. Medium-high confidence.

### 1c. Glenmore at Macleod

| Item | Photo | Network | Verdict |
|---|---|---|---|
| EB off-ramp, last stretch to Macleod | 3 lanes for **at least 150 m, probably 200 m** (the far end is in a building shadow). 2 lanes from there back to 5 St | `455709532` 3 lanes 119 m, then `217179247` 2 lanes 168 m | 3-lane part 30 to 80 m short |
| WB off-ramp | 3 lanes for about 78 m, 2 lanes to about 175 m, 1 lane beyond | `464635545` and stub: 3 lanes 66 m; 2 lanes to 137 m; `40253559` 1 lane | Close. 2-lane part about 40 m short |
| WB on-ramp | 2 lanes for at least 200 m | `1551614709`, `455709526#1` 2 lanes | Match |
| EB on-ramp | 2 lanes for 83 m, kerb lane with turn arrows into the side street, then 1 lane | `464635543` 2 lanes 81 m `r\|s`, `314490063` 1 lane | Match |
| EB on-ramp merge onto Glenmore | Painted tip at -114.0667, lane gone by -114.0639: **about 190 m** | `45409788#1-AddedOnRampEdge` 4 lanes, 84 m | **About 105 m short** |
| EB merge from the collector road (`4790331`) | Tip at -114.0740; 4 lanes to about -114.0720, where the bridge shadow starts: **at least 125 m** | `1269839273` 4 lanes, 74 m | About 50 m short |
| WB exit lane to Macleod | Extra lane for about 100 m before the gore | `48238002` 4 lanes, 63 m | Minor |
| Glenmore mainline | 3 lanes each way between the ramps | 3 | Match |

- **Fix:** make `45409788#1-AddedOnRampEdge` about 190 m (start the merge about 70 m further west, end it about 35 m further east). Make `1269839273` about 130 m. Give the east 60 m of `217179247` a third lane. Medium-high on the two merges, medium on the off-ramp.

## 2. Turn-bay storage at the 10 busiest signals

Lengths are from the stop bar. "Network" is how far back the same number of lanes runs.

### Macleod & Southland

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | Left bay full width to **about 150 m**, taper ends about 178 m (ten cars queued to 95 m). Kerb lane with right arrows runs **at least 215 m**. 3 through | `1425971198` 5 lanes 42 m, then `1425971199#1`, `1443991191#6` 3 lanes | **Both turn lanes 42 m. Not 85 m either: about 150 m** |
| NB | Left bay about 125 m. Kerb lane at least 215 m, right arrows from 130 m | 5 lanes 122 m, then 4 | Match |
| EB | 2 left lanes about 150 m; 2 through; kerb lane to slip | 5 lanes 60 m, 6 lanes to 114 m, then 3 and 2 | Storage 114 m against 150 m. `459807814` should be 5, not 6 |
| WB | 2 left: inner about 115 m, outer runs on. 4 lanes from 115 m to the next signal at 205 m | 4 to 5 lanes for 89 m, then `459807824#0` 3 lanes | `459807824#0` one lane short (medium) |

- **Fix, SB:** make `1425971199#1` (46 m) and the south 110 m of `1443991191#6` carry the kerb lane (4 lanes), and add the left lane from 150 m in. In `lanes.edg.xml` terms: split `1443991191#6` about 110 m from its south end; south part 5 lanes `r|s|s|s|l`, `1425971199#1` and `1425971199#2` 5 lanes. High confidence.

### Macleod & Glenmore

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | 5 lanes (kerb lane to slip, 3 through, left) for **at least 200 m** | 5 lanes to 91 m, then `1570329008` 4 lanes | **One lane short from 91 m** |
| NB | 5 lanes for **at least 215 m**; left-bay solid line to 150 m | 5 lanes to 114 m, then `460544442#2`, `#1`, `#0` 4 lanes | **One lane short from 114 m** |

- **Fix:** 5 lanes on the south 115 m of `1570329008`, and on `460544442#0` to `#2`. Medium-high: four dashed lines are visible at 150 and 200 m on both sides.

### Macleod & Heritage

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | 5 lanes for at least 215 m | 5 lanes to 219 m | Match |
| NB | Left bay about 145 m. No separate lane for the slip beyond about 20 m | Left to 137 m; 5 lanes from 29 to 113 m | One extra lane for 84 m. Minor |
| EB | Left bay about 65 m, taper to about 90 m | 43 m | Still short, as review 5 said |
| WB | Left bay about 115 m; kerb lane about 85 m | Both to 97 m | Match |

### Macleod & 58 Ave

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| NB | Left bay about 190 m; 3 through | 4 lanes to 172 m | Match |
| EB | Left bay about 75 m | 65 m | Match |
| WB | Left bay about 100 m, long taper | 90 m | Match |
| SB | Road curves; I could not measure it reliably | 5 lanes 128 m | Not checked |

### Macleod & 42 Ave

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | Left bay about **165 m** | 4 lanes to 80 m, then `198367275#3` 3 lanes | **Half length** |
| NB | Left bay about 95 m, taper to 150 m | 81 m | Match |
| WB | **3 lanes for about 115 m** (kerb lane with right arrows to the slip, 2 at the stop bar), 2 lanes beyond | 3 lanes 38 m; then `127619001#2`, `#1`, `#0` **1 lane from 38 to 106 m**; 2 lanes beyond | **One-lane gap where the road has 3** |
| EB (east of the junction, leaving) | 2 lanes | `232815437#3` 1 lane | One short |

- **Fix, WB:** `127619001#0`, `#1`, `#2` to 3 lanes, wired as `198384138#0` is now. `127619001#2` is count site 42AVS2B (792/h). High confidence.
- **Fix, SB:** `198367275#3` (57 m) and `198367275#2` (20 m) to 4 lanes with the median lane left-only. Medium-high.

### Blackfoot & 58 Ave

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | Left bay about 105 m; kerb lane about 150 m | 4 to 5 lanes to 118 m | Match |
| NB | 2 left lanes about 160 m; kerb lane the whole block | `460544410#0` 5 lanes 60 m, `495775868` 5 lanes to 165 m | Road is 6 wide here. One left lane is only 60 m long |
| EB | 5 lanes (kerb, 2 through, 2 left) from about 20 m to **about 185 m** | Left roadway `496322298#0` 88 m plus 19 m; then `1338653387`, `1551626254` 3 lanes; `453658299` 2 lanes | **Double left 107 m against 185 m** |
| WB | 2 left lanes about 120 m | `478994853#0` 2 lanes 46 m | Short; I did not trace the feeding edges |

- **Fix, EB:** carry 5 lanes (`s|s|s|L|L`, as `1338653386`) back through `1338653387`, `1551626254` and `453658299`. Medium-high.

### Blackfoot & 42 Ave

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | **1 left lane** on its own roadway, left arrow painted, island nose 62 m back. 3 through plus slip | `453229265#0` **2 lanes**, 140 m; `200876378#1-AddedOffRampEdge` 5 lanes | **One left lane too many** |
| NB | 2 left lanes, about 160 m and 140 m. Kerb right lane about 205 m | 6 lanes from 24 to 95 m; then `453229256` 4 lanes, `465134761`, `465134762` **3 lanes** (108 to 119 m); then 4 | **3-lane pinch where the road is 6 wide** |
| EB | Left lane about 65 m | 31 m | Short. Minor |
| WB | Left bay about 100 m; kerb flare about 20 m | Left 91 m; right lane 81 m | Match |

- **Fix, SB:** `453229265#0` to 1 lane, `200876378#1-AddedOffRampEdge` to 4 lanes (`s|s|s|L`). This agrees with review 5b ("1 lane, sure"). High confidence. That edge is count site BLACKF2A.
- **Fix, NB:** `453229256`, `465134761`, `465134762` to 6 lanes like `453229257`, or at least 5. Medium-high.

### Blackfoot & Heritage

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| SB | Left bay about 105 m. 2-lane slip: outer lane about 135 m, inner at least 215 m | Left 117 m; slip `1339366306#0` 2 lanes 105 m | Match |
| NB | Left bay about 120 m; kerb right lane about 160 m | Both 148 m | Match |
| EB | 2 left lanes, **120 to 150 m**. Kerb right lane about 195 m | `459807812#0` 4 lanes 41 m, `468622631` 3 lanes to 64 m, `199120402` 2 lanes | **Left storage a third of the real length** |
| WB | 4 general lanes for about 65 m, 2 lanes beyond | 4 lanes 46 m | Close |

- **Fix, EB:** 4 lanes `s|s|l|l` on `468622631` and the east 70 m of `199120402`. Medium-high.

### Fairmount & Heritage

| Approach | Photo | Network | Verdict |
|---|---|---|---|
| WB | Left bay about 105 m | 104 m | Match |
| EB | Left bay at least 115 m (runs off the tile) | 77 m | Possibly short. Medium |
| NB, SB | 1 wide lane each | 1 | Match |

### Blackfoot & 71 Ave

Not re-read. See review 5c; `495775864` is still 5 lanes for 133 m.

## 3. Bus lanes

- **Heritage at Blackfoot, both directions.** Each approach has a red-painted pocket with a diamond at the kerb, **about 22 to 25 m long**, right at the stop line between the slip island and the through lanes. It is a queue jump, not a lane. Upstream of it the kerb lane is an ordinary right-turn lane with right arrows.
- **Network:** `459807812#0` (EB) and `459807803#0` (WB) are 4 lanes `rs|s|l|l`, all open to cars. The photo has 2 through and 2 left general lanes on both, so **the lane count for cars is right** and the bus pocket is not being counted as a through lane. High confidence.
- The only flaw is the `r` on lane 0: rights use the slips (`432461923` and the east-side slip), not the signal. Minor.
- **Elsewhere:** the network has two bus-only lanes in total, `203521468` and `-203521468` (the transit link at Heritage station). I saw no other bus lane markings on Macleod, Blackfoot, Southland, 58 Ave or 42 Ave in the tiles I fetched. The kerb lanes on Macleod at Southland and Glenmore carry right arrows, not diamonds.

## 4. Blackfoot SB south of Manhattan, `460544407#0`

**Photo** (51.0098 down to the 53 Ave signal at 51.0060):

- Mid-block: **3 lanes** for the whole 300 m.
- A kerb lane is added **about 100 m** before the stop bar: 4 lanes at the bar, `r|s|s|s`. No arrows are painted.
- **No median left bay.** The grass median runs straight to its nose at the junction.

**Network:** `460544407#0` is 4 lanes for 411 m, `rs|s|s|l`. Lane 3 goes only to `4450423#11`, a zero-length stub onto Blackfoot NB.

**Fix:**
- Split `460544407#0` 100 m from its south end.
- North part (311 m): 3 lanes `s|s|s`.
- South part (100 m): 4 lanes `r|s|s|s`, lane 0 to `-4450423#10` (and through, if you want it shared).
- Drop the left-only lane. If the U-turn or left through the median gap is wanted, let the median through lane share it.

**Confidence:** high on 3 lanes, the 100 m kerb lane and no bay. Medium on the kerb lane being right-only. The earlier review's reading is confirmed.

## 5. Count-site edges

48 of the 73 site edges checked. "OK" means the lane count matches the photo.

| Site | Edge | Network | Photo | Verdict |
|---|---|---|---|---|
| 42AVS2B B | `127619001#2` | 1 | 3 (2 plus right lane) | **Wrong** (see section 2) |
| 42AVS2B A | `232815437#3` | 1 | 2 | **Wrong** |
| 58AVS2B B | `-201498655#0` | 3 `rs\|s\|l` | 2; four-lane undivided road, no bay | **Wrong** |
| MACLEOD13A N | `464855635#1` | 5 `rs\|s\|s\|s\|l` | 4: 3 through and a left bay | **Wrong** |
| BLACKF4 B | `460544407#0` | 4 | 3, 4 for the last 100 m | **Wrong** (section 4) |
| BLACKF2A B | `200876378#1-AddedOffRampEdge` | 5 | 4 | **Wrong** (section 2) |
| SOUTHL5 B | `251360615-AddedOffRampEdge` | 4 for 84 m | 3, with a slip flare of about 30 m | Minor |
| ELBOW5 A | `1475145921#0` | 4 `r\|s\|s\|l` | Probably 3 and a short right flare | Low confidence |
| 58AVS2B A | `201498655#0` | 2 | 2 | OK |
| MACLEOD12 N, S | `464665351#0`, `464665346#1` | 3, 4 | 3, 4 | OK |
| MACLEOD13 N | `464855636#1` | 4 `s\|s\|s\|l` | 3 through, left bay about 50 m | OK |
| MACLEOD13A S | `206148231#0` | 3 | 3 | OK |
| MACLEOD14 N, S | `464649291`, `464649290#0` | 4, 5 | 4, 5 | OK (N medium) |
| MACLEOD15 N, S | `51312144#2`, `460544438#3` | 3, 4 | 3, 3 plus a left bay | OK |
| MACLEOD16 N, S | `494694095#12`, `32218141#16` | 4, 3 | 4, 3 | OK |
| MACLEOD17 N | `463423027#2` | 4 | 4 | OK |
| 42AVS2 A, B | `198384136#3`, `-198384136#3` | 2, 2 | 2, 2 | OK |
| 42AVS2A A, B | `-198384137#1`, `198384137#1` | 2, 2 | 2, 2 | OK |
| SOUTHL5 A | `205116244-AddedOnRampEdge` | 3 | 3 | OK (medium) |
| SOUTHL6 A, B | `202588233#0`, `199122217#0` | 2, 2 | 2, 2 | OK |
| SOUTHL7 A, B | `1551216225`, `1340648174#1` | 3 for 102 m, 2 | 2 plus a left bay of about 100 m, 2 | OK |
| HERITAGE3 A, B | `52559068#0`, `-52559068#0` | 2, 2 | 2, 2 | OK |
| HERITAGE4 B | `199120399` | 2 | 2 | OK |
| HERITAGE5 A, B | `-498573669#1`, `498573669#0` | 3, 2 | 2 plus a short left bay, 2 | OK (medium) |
| FAIRMOUNT2 A, B | `1337665022#0`, `-1337665022#0` | 2, 2 | 2, 2 | OK |
| GLENMORE7 A, B | `200363292`, `1389218070` | 3, 3 | 3, 3 | OK |
| GLENMORE8 A, B | `45409785`, `1525303464` | 3, 3 | 3, 3 | OK |
| GLENMORE10 A, B | `37352479`, `217100822` | 3, 3 | 3, 3 | OK |
| BLACKF3 A | `198385059#1-AddedOffRampEdge` | 4 | 4 | OK |
| BLACKF4 A | `1560907168` | 3 | 3 | OK |
| BLACKF5 A, B | `9608508`, `495775863` | 3, 3 | 3, 3 | OK |
| BLACKF8 A | `459820282` | 3 | 3 | OK |
| 58AVS3 A | `460544390` | 2 | 2 | OK |

- **Fixes:** `-201498655#0` to 2 lanes `rs|ls`. `464855635#1` to 4 lanes `rs|s|s|l`. `232815437#3` to 2 lanes. The other three are covered in sections 2 and 4.
- **One thing worth a look:** `1560907168` (BLACKF4 A, 473 m) is `R|s|s`: its kerb lane connects only to the Manhattan slip, so through traffic has 2 lanes at the far end. I had no tile at Manhattan to check whether the kerb lane is really trapped.
- Not checked (no tile): ELBOW3, ELBOW4, ELBOW6, SIFTON1, SOUTHL8, HERITAGE2, 58AVS2A (seen only at low zoom, looked right), BLACKF6, BLACKF7, and the B side of a few sites above.

## Suggested order

1. `127619001#0` to `#2` (one-lane gap on 42 Ave WB, count site).
2. `453229265#0` and `200876378#1-AddedOffRampEdge` (phantom second left lane on Blackfoot SB at 42 Ave).
3. Macleod SB at Southland storage.
4. `460544407#0` split.
5. The three wrong count-site edges in section 5.
6. Storage: Macleod at Glenmore both ways, Macleod SB at 42 Ave, 58 Ave EB and Heritage EB at Blackfoot, Blackfoot NB pinch at 42 Ave.
7. Weave and merge lengths on Glenmore.

Items 1 to 5 change capacity or a count comparison directly. Items 6 and 7 change how far queues reach and how hard merging is, which matters most in the 4:30 to 5:30 runs.
