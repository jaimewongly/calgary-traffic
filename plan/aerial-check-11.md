# Aerial check 11: untiled count sites, trapped lanes, and measured geometry for review 9's open items

Dec 23, branch `review-11`, cut from main `bcab891`. Read-only check: no SUMO runs, no network changes.

This is the third aerial pass. It covers what review 9 (`origin/review-9:plan/aerial-check-9.md`) left out, and it re-measures review 9's open items 5 to 8 so they can be applied. Three of those items turn out to need no change, and three need a different fix from the one review 9 proposed.

## What I used

- **Photo:** City of Calgary `pub_Orthophotos/CurrentOrthophoto` ImageServer, flown July and August 2025, 7.5 cm pixels.
- **Volume:** 25 requests of the 80 allowed (2 service reads, 23 pictures at 10 cm per pixel, up to 410 m by 950 m each).
- **Network:** `sim/macleod/macleod.net.xml` in the main checkout, written Dec 23, 01:07, read with sumolib.
- **How lengths were measured:** each approach was resampled from the photo into a straightened strip that follows the network's own edge geometry, with a 10 m ruler whose zero is the downstream end of the last network edge. The ends of the network pieces are drawn on the same ruler, so photo and network are compared on one scale, junction interiors included. Final readings were taken at 12 to 14 pixels per metre.
- **Scale check:** lane-line dashes repeat every 8.8 to 9.0 m on the ruler (Macleod NB, 11 dashes in 97 m), which is the 3 m line and 6 m gap standard. Cars measure 4.5 to 5 m. The UTM grid scale error here is 0.01%.
- **Accuracy:** lengths are good to about 5 m, tapers to about 10 m.
- **Lane strings** run kerb to median (SUMO lane 0 first): `r` right, `s` straight, `l` left, `R` a lane that can only leave on a slip.
- **"From the bar"** means from the stop bar. Where the ruler zero and the stop bar differ I give both.

## A correction to review 9's method

Review 9 got its "network" lengths by adding up edge lengths. That leaves out junction interiors, which are long where driveways cut the road. Two of its mismatches come from that and not from the network:

- **Macleod SB at 42 Ave:** the ten 4-lane pieces `464665349#0` to `#9` add up to 78 m but span 174 m on the ground.
- **58 Ave EB at Blackfoot:** the pieces span 0 to 268 m with gaps of 10 to 27 m between them.

## What I could not see

- Signal phases, signs and turn bans.
- The kerb lane of Glenmore EB under and just west of the Macleod bridge is in shadow, so I can't say where the collector-road merge lane ends.
- Whether the kerb lane on Macleod SB is signed "right lane must exit" between 61 Ave and Glenmore. Right arrows are painted only in the last 75 m.

## Findings, ranked by likely effect on the score

| # | Place | Photo | Network | Sites affected | Confidence |
|---|---|---|---|---|---|
| 1 | Blackfoot NB into Manhattan, `1560907168` | 3 through lanes all the way. The slip lane is added 140 m before the bar | Kerb lane is slip-only for 473 m, so 2 through lanes | BLACKF4 A (2,115/h), BLACKF3 A | high |
| 2 | 58 Ave EB into Blackfoot | 2 through lanes from 270 m in | Everything for Blackfoot shares 1 lane for about 95 m | 58AVS2B A, BLACKF5, BLACKF4 | high |
| 3 | Heritage EB into Blackfoot | Right lane 215 m, 2 through, 2 lefts (128 m and 85 m) | Through, rights and one left share 1 lane for 145 m; the other lane is left-only | HERITAGE4 A, HERITAGE5 | high |
| 4 | Macleod at Glenmore, both ways | Kerb lane leads into the slip to the ramps | Neither slip lane is fed from Macleod; SB lanes are shifted one to the kerb | MACLEOD14, GLENMORE7, GLENMORE8 | medium-high |
| 5 | Blackfoot SB at 71 Ave | Ramp merge lane open for about 90 m, on the kerb side | Merge in 23 m; the fifth lane sits on the median side | BLACKF6 B, BLACKF7 B | high |
| 6 | 58 Ave WB and 46 Ave WB at Blackfoot | One approach each, 100 m or more | Separate stubs of 4 to 61 m from a node with nothing feeding it | BLACKF4, BLACKF5 | high (network), medium (effect) |
| 7 | Glenmore weaves | 245, 222, 153 and 161 m between painted tips | 196, 144, 116 and 137 m | GLENMORE8, GLENMORE10 | high |
| 8 | Macleod on-ramp merge onto Glenmore EB | 147 m tip to end of taper | 84 m | GLENMORE8 A | medium-high |
| 9 | Blackfoot NB at 71 Ave | Right-turn lane 100 m | None; 3 lanes `rs\|s\|s` | BLACKF7 A | high |
| 10 | Blackfoot SB at 53 Ave, `460544407#0_s` | `r\|s\|s\|s` | Lanes 1 and 2 both go to the same exit lane | BLACKF4 B | medium |
| 11 | Count sites | ELBOW5 A is 3 lanes; BLACKF8 B is 2 lanes | 4 and 3 | Those two | medium |

**Need no change** (review 9 items to drop): Macleod NB at Glenmore lane lengths, Macleod SB at 42 Ave left bay, 58 Ave EB double-left length, Macleod SB at 58 Ave.

---

## 1. Blackfoot NB into Manhattan Rd / 46 Ave: `1560907168` (BLACKF4 A)

**Photo.** Ruler zero is the north end of `460544426#0`; the stop bar is at -3 m.

| Distance on ruler | What is there |
|---|---|
| 180 m and beyond (rail crossing at 183 m) | 3 lanes |
| 175 to 140 m | Kerb flares out on the right; median starts to cut back on the left |
| 137 m to 35 m | Slip lane at the kerb, marked from 137 m. Solid line from 64 m, island from about 10 m |
| 135 m to the bar | Left bay line; full width from about 120 m. A queue of 6 cars stood in it |
| At the bar | Left, 3 through, and the slip behind its island |

At 53 Ave, one block south, Blackfoot NB is also 3 through lanes plus a left bay (about 105 m, taper to 150 m). So 3 through lanes run unbroken from 58 Ave to 46 Ave.

**Network.**
- `1560907168` (3 lanes, 473 m, ends at 85 m on the ruler): lane 0 goes only to slip `251569762`; lane 1 to `460544426#0` lanes 0 and 1; lane 2 to lanes 2, 3 and 4.
- `460544426#0` (5 lanes, 23 m): lanes 1 and 2 both go to `460544415#0` lane 1.
- So through traffic has 2 lanes for 473 m, then 4 lanes for 23 m squeezing into 3.

**Fix.**
- `AERIAL_SPLITS`: `"1560907168": (50, "1560907168_n")`. The split lands at 135 m on the ruler.
- South part (423 m): 3 lanes `s|s|s`.
- North part (50 m): 5 lanes `R|s|s|s|l`.
- `460544426#0`: 4 lanes `s|s|s|l` (now 5).
- `AERIAL_CONS`:
  - `("1560907168", "1560907168_n", [(0, 0), (0, 1), (1, 2), (2, 3), (2, 4)])`
  - `("1560907168_n", "251569762", [(0, 0)])`
  - `("1560907168_n", "460544426#0", [(1, 0), (2, 1), (3, 2), (4, 3)])`
  - `("460544426#0", "460544415#0", [(0, 0), (1, 1), (2, 2)])`, with lane 3 left to `460544418#0`.
- Without a split: wire `1560907168` lane 0 to the slip and to `460544426#0` lane 0, lane 1 to lane 1, lane 2 to lanes 2 and 3. That restores 3 through lanes but leaves the bays 23 m long.

**Confidence:** high. This answers review 9's open question: the kerb lane is not trapped.

## 2. 58 Ave SE eastbound into Blackfoot

**Photo.** Ruler zero is the through stop bar; the left-turn roadway's bar is at 10 m.

| Distance | What is there |
|---|---|
| Beyond 180 m | 2 lanes (the kerb lane is wide) |
| 185 to 150 m | Short right-turn pocket for the side street on the south side, about 30 m |
| 178 to 140 m | Median tapers back; first left lane full width from 140 m |
| 92 m to the bar | Second left lane, marked from 92 m |
| 75 to 35 m | Painted gore between lefts and through lanes; raised island from 35 m |
| 72 to 15 m | Kerb lane for the slip, about 57 m long |
| At the bar | 2 through lanes; 2 left lanes on their own roadway; slip |

So the storage is 130 m for the first left lane and 82 m for the second. Review 9 read "5 lanes to about 185 m"; I read 5 lanes only from 72 m.

**Network.** Left storage is already close: 2 lanes from 122 m (`496322298#0` and `1338653386`) and 1 lane from 203 m. The problem is the feed:

| Piece (ruler span) | Lanes | Wiring now |
|---|---|---|
| `453658299` (224 to 268 m) | 2 | Lane 0 only to `1551626254` lane 0. Lane 1 to lanes 1 and 2 |
| `1551626254` (174 to 203 m) | 3 | Lane 0 only right, into side street `480616084`. Lane 1 to `1338653387` lanes 0 and 1. Lane 2 to lane 2 |
| `1338653387` (132 to 147 m) | 3 | Lane 0 to `1338653386` lane 0 (slip). Lane 1 to lane 2. Lane 2 to lanes 3 and 4 |
| `1338653386` (103 to 122 m) | 5 | Lane 1 is fed only by the side street `480616083` |

Every car bound for Blackfoot (the 891/h right turn, the through lanes and both lefts) has to be in lane 1 of `453658299` and then lane 1 of `1551626254`: one lane for about 95 m. The second through lane at the bar (`460544403#0` lane 0) can only be reached by a lane change in the last 60 m.

**Fix** (`AERIAL_CONS`; no lane counts change):
- `("453658299", "1551626254", [(0, 0), (0, 1), (1, 2)])`
- `1551626254` becomes `R|s|s`: `("1551626254", "1338653387", [(1, 0), (2, 1), (2, 2)])`; lane 0 keeps its right into `480616084`.
- `("1338653387", "1338653386", [(0, 0), (0, 1), (1, 2), (2, 3), (2, 4)])`
- Leave the lengths alone. Do not carry 5 lanes back through `453658299` as review 9 suggested.

**Confidence:** high on the lanes and lengths. Medium on the side-street pocket (short, partly worn paint).

## 3. Heritage Dr eastbound into Blackfoot

**Photo.** Ruler zero is the end of `459807812#0`, at the stop bar. Distances follow the curve.

| Distance | What is there |
|---|---|
| Beyond 225 m | 2 lanes, side street at 225 to 245 m |
| 215 m to the slip | Kerb right-turn lane; right arrows at 156, 100 and 42 m. The red bus pocket is the last 23 m |
| 215 to 170 m | Yellow hatched median |
| 158 m | Median nose; first left lane tapers in, full width from 128 m |
| 85 m to the bar | Second left lane (marked line from 80 m) |
| At the bar | `r` to slip, 2 through, 2 left, all with cars in them |

**Network.**
- `199120402` (2 lanes, 104 to 226 m): lane 0 to `468622631` lanes 0 and 1; lane 1 to lane 2.
- `468622631` (3 lanes, 65 to 88 m): lane 0 to the slip and both through lanes; lane 1 to the first left lane; lane 2 to the second.
- `468622630` is 0 m long, so the 5-lane stretch is only `459807812#0` (4 lanes, 41 m) and the slip.
- So `199120402` lane 1 is a 122 m lane that can only reach the second left lane. Rights, both through lanes and the first left lane all come from lane 0.

**Fix.**
- `AERIAL_SPLITS`: `"199120402": (54, "199120402_e")`. The split lands at 158 m.
- West part (68 m): 3 lanes `r|s|s`.
- East part (54 m): 4 lanes `r|s|s|l`.
- `468622631`: 5 lanes `r|s|s|l|l`, wired lane for lane into `468622630`.
- `AERIAL_CONS`:
  - `("468622641", "199120402", [(0, 0), (0, 1), (1, 2)])`
  - `("199120402", "199120402_e", [(0, 0), (1, 1), (2, 2), (2, 3)])`
  - `("199120402_e", "468622631", [(0, 0), (1, 1), (2, 2), (3, 3), (3, 4)])`
  - `("468622631", "468622630", [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)])`
- Without a split: `199120402` to 4 lanes `r|s|s|l` for its whole 122 m. The first left lane is then about 70 m too long.

**Confidence:** high.

## 4. Macleod at Glenmore (review 9 item 5)

### Southbound

**Photo.** Ruler zero is the end of `200345607#0`; the stop bar is at 7 m. The 61 Ave stop bar is at 386 m.

| Distance | What is there |
|---|---|
| 386 to 155 m | 4 lanes, 14.5 m wide in total. No fifth lane; review 9's "5 lanes for at least 200 m" is not right |
| 155 to 133 m | Median tapers back |
| 133 m to the bar | Left bay; dashed line to 63 m, solid from there |
| 75 and 48 m | Right arrows in the kerb lane; solid line from 48 m; the slip leaves at about 10 m |
| At the bar | Slip, 3 through, left |

So the kerb lane of the 4-lane road is the lane that becomes the slip, and the left bay opens out of the median lane.

**Network.**
- `464635535` (5 lanes, 22 to 98 m): `R|s|s|s|l`. Right lane count.
- `1570329008` (4 lanes, 118 to 344 m): lane 0 to `464635535` lane 1, lane 1 to 2, lane 2 to 3, lane 3 to 4.
- So the median lane is left-only for 226 m, the kerb lane is a through lane, and slip lane 0 of `464635535` is fed only by a side street (`-234839788`). Cars for the Glenmore ramp must change lanes inside 76 m.

**Fix.**
- `AERIAL_CONS`: `("1570329008", "464635535", [(0, 0), (1, 1), (2, 2), (3, 3), (3, 4)])`.
- Optional: `AERIAL_SPLITS` `"1570329008": (20, "1570329008_s")`, south part 5 lanes, to bring the left bay from 118 m to about 138 m. Small gain.
- If turning counts show heavy through use of the kerb lane, also allow `(0, 1)`.

**Confidence:** high on lane counts and the bay length. Medium on the kerb lane being right-only.

### Northbound

**Photo.** Ruler zero is the end of `460544434#0`, at the stop bar.

| Distance | What is there |
|---|---|
| Beyond 330 m | 3 lanes |
| 330 to 310 m | Left lane tapers in |
| 310 m to the bar | Left lane; dashed line to 200 m, solid from there |
| 195 to 165 m | Kerb lane tapers in |
| 160 m to the bar | Kerb lane to the slip |

**Network.** 5 lanes from 0 to 141 m, 4 lanes from 163 to 315 m, 3 lanes beyond 331 m. **The lengths match. Do not widen `460544442#0` to `#2`.**

One wiring flaw: slip lane 0 of `464635537#0` is fed only by side street `-889374463`. `460544442#2` lane 0 goes to lane 1.

**Fix:** `("460544442#2", "464635537#0", [(0, 0), (0, 1), (1, 2), (2, 3), (3, 4)])`.

**Confidence:** high.

## 5. Blackfoot SB at 71 Ave (re-read)

**Photo.** Ruler zero is the end of `495775866`; the stop bar is at 8 m.

- At the bar: 4 lanes, `s|s|s|l`, 3.6, 3.75, 3.3 and 3.5 m wide. Review 5c's reading holds.
- Left bay: solid line from the bar to 78 m, dashed beyond, full width to about 100 m, taper to 150 m.
- Ramp merge lane on the kerb side: 4.2 m wide at 160 m, 3.2 m at 100 m, 2.7 m at 90 m, under 2 m from 70 m to the bar. Usable to about 100 m on the ruler.
- The ramp's solid lines end near 227 m. So the open merge lane is about 125 m long, 90 m of it past the network's merge node at 190 m.

**Network.**
- `202727240` (4 lanes, 23 m): lanes 0 and 1 both go to `495775864` lane 0. The whole merge happens here.
- `495775864` (5 lanes, 133 m): lanes 0, 1, 2 through; lanes 3 and 4 both go to the left lane.
- The `AERIAL_CONS` line `("495775864", "495775866", [(0,0),(1,1),(2,2),(3,3),(4,3)])` is commented "ramp merge lane ends at the bar", but lane 4 is the median lane. The merge lane is lane 0.
- Through capacity is right (3 lanes). The merge is 23 m where the road gives about 90 m.

**Fix.**
- `AERIAL_SPLITS`: `"495775864": (85, "495775864_s")`.
- North part (48 m): 4 lanes; south part (85 m): 4 lanes `s|s|s|l`.
- `AERIAL_CONS`:
  - `("202727240", "495775864", [(0, 0), (1, 1), (2, 2), (3, 3)])`
  - `("495775864", "495775864_s", [(0, 0), (1, 0), (2, 1), (3, 2), (3, 3)])`
  - `("495775864_s", "495775866", [(0, 0), (1, 1), (2, 2), (3, 3)])`
- That gives a 71 m merge and an 85 m left bay.

**Other approaches here.**
- **71 Ave WB:** 2 lanes (`r|l`, two left arrows) for at least 90 m. Network has 2 lanes for 63 m, then `-202727233#0` is 1 lane. Widen `-202727233#0` (26 m) to 2 lanes. Minor.
- **Blackfoot NB:** see item 9.

**Confidence:** high.

## 6. Entry stubs east of Blackfoot at 58 Ave and 46 Ave

**Network.** The model ends about 70 m east of Blackfoot on both streets. The westbound approaches are not one road but separate stubs that start at a node with nothing feeding it:

| Node | Stub | Lanes, length | Goes to |
|---|---|---|---|
| `4721615172` (58 Ave) | `460544413#0` | 2, 26 m | Through only |
| | `478994853#0` | 2, 46 m | Left onto Blackfoot SB |
| | `254240230` | 1, 61 m | Right onto Blackfoot NB |
| `2577745345` (46 Ave) | `460544417#0` | 4, 4 m | Lanes 0, 1, 2 all into lane 0 of Manhattan Rd; lane 3 left |
| | `251569759` | 1, 17 m | Right onto Blackfoot NB |

- A car's turn is fixed by which stub it is born on. The split between left, through and right comes from the source weights, not from the turning counts.
- A 4 m or 26 m edge holds one to four cars per lane, so the queue lives in the insertion backlog and shows up as "not in".
- `460544417#0` puts three lanes into one.

**Photo (58 Ave WB).** 2 through lanes; a 2-lane left roadway behind an island. The median-side left lane runs from the bar to about 85 m, the other for at least 125 m (it runs off the tile). Left arrows at 60 m and 103 m.

**Fix.**
- Add one feeder edge per street, about 150 m long, 2 lanes, ending at the orphan node, and connect it to all the stubs there. Make the feeder the only source.
- `460544417#0`: 3 lanes `s|s|l` with two receiving lanes, or 2 lanes `s|l`.
- Have the turning-count matching set the left, through and right shares at both.

**Confidence:** high on the network facts. Medium on how much the score moves.

**Seen in passing:** `demand.rou.xml` in the main checkout (written 02:35) has routes through `460544405` and `478994856`, which are not in the 01:07 network. It looks like a file for an older network or a build in progress. I did not look further.

## 7. Weaves (review 9 item 6), measured

Positions are on a ruler whose zero is the downstream end of the weave edge. "Tip" is where the two solid lines meet; "nose" is the physical island or barrier end.

| Weave | Edge, length now | Exit tip (nose) | Merge tip (nose) | Tip to tip | Move the diverge node | Move the merge node |
|---|---|---|---|---|---|---|
| Glenmore EB, Fairmount on to Blackfoot off | `198245754`, 196 m | -15 m (-66 m) | 230 m (266 m) | **245 m** | 15 m east | 34 m west |
| Glenmore WB, Blackfoot on to Fairmount off | `217651089`, 144 m | -31 m (-93 m) | 191 m (226 m) | **222 m** | 31 m west | 47 m east |
| Glenmore WB, between the Blackfoot loops | `202727232`, 116 m | -21 m (-53 m) | 132 m (157 m) | **153 m** | 21 m west | 16 m east |
| Blackfoot SB on the bridge, loop on to loop off | `9608498`, 137 m | -11 m (-40 m) | 150 m (171 m) | **161 m** | 11 m south | 13 m north |

- All four are 4 lanes in the photo and in the network.
- The kerb lane on `9608498` has right arrows at 18 m and 43 m: it is trapped to the EB loop, as the network has it.
- Review 9's 240, 220 and 160 m agree with mine. Its 180 m for the bridge is about 20 m long.

**Confidence:** high.

## 8. Merges onto Glenmore EB (review 9 item 7), measured

**Macleod on-ramp, `45409788#1-AddedOnRampEdge`** (4 lanes, 84 m; it spans 54 to 138 m on a ruler whose zero is the east end of `45409788#1`):
- Painted tip at 197 m.
- Merge lane full width (3.3 m) down to 100 m, about 2 m wide at 75 m, gone by 50 m.
- So 147 m from tip to the end of the taper, about 120 m of it usable. Review 9's 190 m is too long.
- **Fix:** move the merge node 59 m west, to 197 m. Leave the east end where it is. The edge becomes about 143 m.

**Collector road, `1269839273`** (4 lanes, 74 m; ruler zero is its east end):
- Painted tip at 96 m.
- The lane continues to at least -55 m, where the Macleod bridge and its shadow cover the kerb. That is at least 150 m.
- **Fix:** move the merge node 22 m west and the lane-drop node at least 55 m east, for about 150 m.

**Confidence:** medium-high for the Macleod ramp. Medium for the collector road, because its end is hidden.

## 9. Blackfoot NB at 71 Ave

- **Photo:** a kerb right-turn lane is added between 125 and 105 m and runs to the bar (at 8 m). 4 lanes at the bar, `r|s|s|s`, with a three-row queue in the through lanes.
- **Network:** `253744928#1` is 3 lanes for 497 m, `rs|s|s`.
- **Fix:** `AERIAL_SPLITS` `"253744928#1": (100, "253744928#1_n")`; north part 4 lanes `r|s|s|s`. The count site stays on the south part.
- **Confidence:** high. Low effect unless the right turn onto 71 Ave is heavy.

## 10. Blackfoot SB at 53 Ave, `460544407#0_s`

- Review 9 read `r|s|s|s` here. The piece built from it is `rs|s|s|sl`, with lanes 1 and 2 both going to `460544407#1` lane 1.
- **Fix:** `("460544407#0_s", "460544407#1", [(1, 0), (2, 1), (3, 2)])`, lane 0 right only, and `("460544407#0", "460544407#0_s", [(0, 0), (0, 1), (1, 2), (2, 3)])`.
- I did not fetch this approach again. Medium confidence, resting on review 9's reading.

## 11. Count-site edges

26 site edges that review 9 had no tile for.

| Site | Edge | Network | Photo | Verdict |
|---|---|---|---|---|
| ELBOW5 A | `1475145921#0` | 4 `r\|s\|s\|l`, 33 m | 3: wide kerb lane (6 m, no line), through, left bay about 30 m | One lane too many. Make it `rs\|s\|l`. Medium |
| BLACKF8 B | `479294068#0` | 3, 368 m | 2 lanes from about 100 m into the edge to its end | One too many. It is an exit edge, so no capacity effect. Medium |
| ELBOW5 B | `-1475145921#1` | 2 | 2 | OK |
| ELBOW6 A, B | `200345622#6`, `-200345622#6` | 2, 2 | 2, 2 (four-lane undivided) | OK |
| ELBOW3 A, B | `477845101#0`, `465120934#0` | 2, 3 | 2; 2 plus a left bay of about 65 m | OK |
| ELBOW4 A, B | `-1421629491`, `46786911` | 2, 2 | 2, 2 (on the bridge) | OK |
| SIFTON1 A, B | `-471673169#0`, `471673169#0` | 1, 1 | 1, 1 (wide lanes, centre line) | OK |
| SOUTHL8 A, B | `1271380624#0`, `1551216239#0` | 2, 3 | 2; 2 plus a left bay of about 90 m | OK |
| HERITAGE2 A, B | `199112780#0`, `199112779#0` | 2, 2 | 2, 2 | OK |
| HERITAGE4 A | `199119018#4` | 2 | 2 | OK |
| 58AVS2A A, B | `1451440584#0`, `55324200#0` | 2, 2 | 2, 2 | OK |
| MACLEOD13 S | `464665342#2` | 3 | 3; a fourth opens just south | OK |
| MACLEOD17 S | `459819178` | 4 | 4 (kerb lane has right arrows); left bay opens at the south end | OK |
| BLACKF2A A | `32098433#0` | 3 | 3 | OK |
| BLACKF3 B | `460544422#1-AddedOnRampEdge` | 4 | 4; the kerb lane runs on to the Manhattan slip | OK |
| BLACKF6 A, B | `202727230#1`, `217651136` | 3, 3 | 3, 3 (the ramp lane beside B is its own edge) | OK |
| BLACKF7 A, B | `253744928#1`, `202727241` | 3, 3 | 3, 3 mid-block | OK (see item 9 for the north end of A) |

Two site edges are entry edges that end at a signal within 81 m: SOUTHL8 B (`1551216239#0`) and ELBOW3 B (`465120934#0`). They measure the demand file, as review 8 noted for others.

## Checked and matching

- **Macleod SB at 58 Ave** (review 9 could not measure the curve). Photo: 3 lanes north of 4 Street; 4 Street adds the kerb lane at about 175 m and the left bay opens at about 185 m; 5 lanes `rs|s|s|s|l` from there to the bar. Network: 5 lanes from 0 to about 150 m, with 4 Street feeding lane 0. Match. High confidence.
- **Macleod SB at 42 Ave** (review 9 item 8). Photo: left bay full width from 185 m, taper to about 210 m. Network: 4 lanes from 0 to 174 m. Match; no change.
- **Blackfoot SB into Manhattan.** Photo: 4 lanes, kerb lane to the slip, left bay 80 to 110 m. Network: the same, left bay 75 m.
- **Blackfoot NB at 53 Ave.** Photo: 3 through and a left bay of about 105 m. Network: 3 through; the left lane on `460544411` is 331 m long, which is harmless.

## Suggested order

1. Item 1, `1560907168` split and rewire.
2. Item 2, three `AERIAL_CONS` lines on 58 Ave EB.
3. Item 3, Heritage EB split and rewire.
4. Item 4, two `AERIAL_CONS` lines at Macleod and Glenmore.
5. Item 5, Blackfoot SB at 71 Ave.
6. Item 6, feeder edges at 58 Ave and 46 Ave.
7. Items 7 and 8, node moves on Glenmore.
8. Items 9 to 11.

Items 1 to 4 each restore a through lane or a lane feed on an approach that carries 1,000 to 2,600 cars an hour past a count site, and they need only splits and connection lines. Items 7 and 8 need nodes moved.
