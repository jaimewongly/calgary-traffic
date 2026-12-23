# Aerial check 5b: blind second reading

A second reader looked at six of the fifteen intersections in the City aerial
photo without seeing the first reader's notes (`plan/aerial-check.md` on
`review-5`). Part 1 below was written and committed before those notes were
opened. Part 2 compares the two.

## How the photos were read

- Source: City of Calgary public orthophoto ImageServer
  (`pub_Orthophotos/CurrentOrthophoto`, `exportImage`), flown July and August
  2025, 7.5 cm pixels. No account or key.
- 13 requests in total: one service-info call, six overview tiles, six
  native-resolution tiles (about 220 m square, 3000 px). Each approach was then
  cropped and enlarged locally, so no further requests were needed.
- Coordinates came from the junction positions in `sim/macleod/macleod.net.xml`.
- "SB approach" means traffic travelling south into the intersection. Lanes are
  listed from the median outward. "Slip" means a right-turn lane that passes
  behind a raised corner island.
- Confidence: **sure** = lane lines, arrows or islands plainly visible;
  **likely** = inferred from queues, solid lines or the receiving lanes;
  **can't tell** = said so.

## Part 1. Blind readings

### Blackfoot Trail & 42 Ave SE (51.01596, -114.04856)

| Approach | Left | Through | Right | Arrows seen | Confidence |
|---|---|---|---|---|---|
| SB (north leg) | 1 lane, in its own roadway behind a long raised and grass island, own stop bar | 3 | 1 lane into a slip behind a corner island | one faint marking in the left lane | sure |
| NB (south leg) | 2 lanes (double bay) between two raised islands, own stop bar | 3 | 1 lane into a slip behind a corner island | two left arrows in the bay; right arrows in the curb lane | sure |
| EB (west leg, 42 Ave) | innermost lane beside a narrow median; no arrows, no solid bay line | 2 more full lanes | short curb lane into a slip behind a corner island | none | lane count sure; whether the inner lane is left-only or left+through: can't tell |
| WB (east leg, 42 Ave) | 1 lane, set off by a long solid line | 2 | short curb lane into a slip behind a corner island | none | sure |

- Leaving lanes: NB 4, SB 4, EB 2 plus a slip merge lane, WB 2 plus a slip merge.
- All four corners have a right-turn slip island.
- Turns that clearly exist: NB left onto 42 Ave WB via the double bay; SB left
  onto 42 Ave EB via the separated single lane; WB left and EB left; all four
  rights.
- Nothing is physically blocked. A side road with a yellow centre line joins
  42 Ave about 60 m west of Blackfoot on the north side.

### Blackfoot Trail & 58 Ave SE (51.00141, -114.04874)

| Approach | Left | Through | Right | Arrows seen | Confidence |
|---|---|---|---|---|---|
| SB (north leg) | 1 lane, behind a solid line and a small raised island at the stop bar | 3 (cars queued in each) | 1 lane into a slip behind a corner island | none | sure |
| NB (south leg) | 2 lanes (double bay), very long, own stop bar set back from the through bar | 3 | 1 lane into a slip behind a corner island | right arrows in the curb lane | sure |
| EB (west leg, 58 Ave) | 2 lanes in their own roadway between two raised islands, own stop bar | 2 | 1 lane into a slip behind a corner island | none | sure |
| WB (east leg, 58 Ave) | 2 lanes in their own roadway between two raised islands, own stop bar | 2 | 1 lane into a slip behind a corner island | two left arrows upstream of the bay | sure |

- Leaving lanes: NB 3 plus a slip merge, SB 3 plus a slip merge, EB 2 plus a
  slip merge, WB 2 plus a slip merge.
- All four corners have a slip island.
- Turns that clearly exist: double lefts NB, EB and WB; single left SB; all
  four rights.
- Nothing is physically blocked.

### Macleod Trail & Southland Dr (50.96503, -114.07161)

| Approach | Left | Through | Right | Arrows seen | Confidence |
|---|---|---|---|---|---|
| SB (north leg) | 1 lane, long, behind a solid line (about ten cars queued) | 3 | 1 marked right-turn lane at the curb; **no** island on this corner | three right arrows in the curb lane | sure |
| NB (south leg) | 1 lane, long, behind a solid line (about ten cars queued) | 3 | 1 lane into a slip behind a large corner island | right arrows in the curb lane | sure |
| EB (west leg, Southland) | 2 lanes behind a solid line (seven cars queued in each) | 2 | a slip leaves the curb lane behind a corner island; the curb lane itself also runs on to the stop line beside the island | none | lefts and 2 throughs sure; whether the curb lane also carries through traffic: can't tell |
| WB (east leg, Southland) | 2 lanes behind solid lines (a bus is in the outer one) | 2 | 1 lane into a slip behind a corner island | none | likely (solid lines and lane positions, no arrows visible) |

- Leaving lanes: NB 3 plus a slip merge, SB 3 becoming 4 where the slip joins,
  EB 3 (the third starts where the NB slip joins), WB 2.
- Slip islands on three corners (NE, SE, SW). The NW corner (SB right) is a
  plain corner.
- Turns that clearly exist: all four lefts, all four rights.
- Nothing is physically blocked.

### Macleod Trail & 71 Ave (50.98964, -114.07133)

| Approach | Left | Through | Right | Arrows seen | Confidence |
|---|---|---|---|---|---|
| SB (north leg) | 1 lane behind a solid line | 3 | 1 lane that flares out into a slip behind a small corner island | none | sure |
| NB (south leg) | 1 lane behind a long solid line | 3 | 1 lane into a slip behind a corner island | none | sure |
| EB (west leg, 71 Ave SW) | no separate bay; 2 lanes at the stop line, cars in both | shared | shared; plain corner | none | 2 lanes sure; which lane does what: can't tell |
| WB (east leg, 71 Ave SE) | 1 marked left lane behind a solid line | 1 lane, shared with the right turn | shared; plain corner | one left arrow in the left lane | sure |

- Leaving lanes: NB 3, SB 3, EB 1 (wide), WB 1 (wide).
- Slip islands on the NW corner (SB right) and SE corner (NB right) only.
- Turns that clearly exist: SB left, NB left, WB left; all rights. EB left is
  not blocked by anything.
- Nothing is physically blocked.

### Macleod Trail & 39 Ave (51.01867, -114.06287)

Macleod runs north-northeast here; "SB" is the south-southwest direction.

| Approach | Left | Through | Right | Arrows seen | Confidence |
|---|---|---|---|---|---|
| SB (north leg) | 1 short bay behind a solid line, cut into the narrow median | 3 | none separate; from the curb through lane | none | sure |
| NB (south leg) | 1 lane behind a very long solid line, own stop bar | 3 | none separate; from the curb through lane | none | sure |
| EB (west leg, 39 Ave SW) | no bay | 1 unmarked lane for everything; cars parked on the south side | shared | none | sure it is narrow; no markings to read |
| WB (east leg, 39 Ave SE) | no bay | 1 lane beside a yellow centre line, wide enough that two cars might sit side by side | shared | none | 1 marked lane sure; informal second lane: can't tell |

- Leaving lanes: NB 3, SB 3, EB 1, WB 1.
- No slip islands on any corner.
- Turns that clearly exist: SB left and NB left via single bays.
- Nothing is physically blocked.

### Blackfoot Trail & Heritage Dr (50.98079, -114.05004)

Blackfoot runs northwest to southeast here; "SB" is the southeast direction.
Heritage comes in from the west and curves away north on the east side.

| Approach | Left | Through | Right | Arrows seen | Confidence |
|---|---|---|---|---|---|
| SB (northwest leg) | 1 lane behind a long solid line | 3 | **2 lanes** leave behind a long solid line into a two-lane slip behind a corner island | arrows in both slip lanes | sure (second slip lane: likely to sure) |
| NB (southeast leg) | 1 lane behind a solid line | 3 | 1 lane into a slip behind a corner island | right arrows in the curb lane | sure |
| EB (west leg, Heritage) | 2 inner lanes, each bounded by a solid line | 2 | red-painted bus lane with a diamond at the curb for the last 50 m, then a separate slip lane behind a corner island | right arrow in the slip lane, diamond in the bus lane | lane count sure; double left likely |
| WB (east leg, Heritage) | at least 1 lane beside the median behind a solid line | cars queued three abreast in the next three lanes | red-painted bus lane with a diamond at the curb, and a slip lane behind a corner island | diamond in the bus lane | 4 general lanes plus bus lane sure; whether it is 1 left + 3 through or 2 left + 2 through: can't tell |

- Leaving lanes: NB 3 plus a slip merge, SB 3 plus a slip merge, EB 2 plus a
  slip merge, WB 2 plus the two-lane slip joining.
- All four corners have a slip island.
- Turns that clearly exist: all four lefts, all four rights.
- Nothing is physically blocked.

### What was hard to read

- Whether a lane is left-only or shared, where there is no arrow (42 Ave EB,
  71 Ave EB, Heritage WB).
- Whether a curb lane beside a slip island also carries through traffic
  (Southland EB).
- Lane lines close to stop bars are worn; counts were taken 30 to 60 m back
  and checked against queued cars.

## Part 2. Comparison with the first reader

Written after Part 1 was committed (`dffa2b2`). Part 1 was not edited
afterwards. Two more photo tiles were fetched for the re-checks, 15 requests
in all.

Every photo claim the first reader made about these six intersections is
listed. Their network IDs are left out here; the network is checked separately
below.

### Claim by claim

| # | Intersection | First reader's claim | Mark | What I saw |
|---|---|---|---|---|
| 1 | Macleod & Southland | Slip islands on NE, SE and SW corners; NW is an ordinary corner | AGREE | Same |
| 2 | Macleod & Southland | SB: right-only lane with arrow, 3 through, 1 left | AGREE | Same, three right arrows |
| 3 | Macleod & Southland | SB: all 5 lanes run 150 m or more | **DISAGREE** | Re-fetched a tile further north. 5 lanes for about 85 m. The right-turn lane tapers in 85 to 95 m back, the left lane 95 to 110 m back. Beyond about 110 m there are 3 lanes. |
| 4 | Macleod & Southland | NB: 1 left, 3 through, right lane to slip | AGREE | Same |
| 5 | Macleod & Southland | NB left bay over 100 m | AGREE | 5 lanes still present at the tile edge, about 97 m back |
| 6 | Macleod & Southland | NB left queue of 6 | **DISAGREE** (trivial) | 9 cars in the left lane in the same photo. Changes nothing in the network. |
| 7 | Macleod & Southland | EB: 2 left, 2 through, right lane to slip | AGREE | Same count. I could not tell whether the kerb lane also carries through traffic; it runs on to the stop line beside the island. |
| 8 | Macleod & Southland | WB: slip, 2 through, 2 left | AGREE | Same |
| 9 | Macleod & Southland | Both Southland right-turn slips exist | AGREE | Both there; cars on the WB one |
| 10 | Macleod & Southland | Road upstream of the EB approach is 4 to 5 lanes, not 6 | AGREE | 5 lanes 60 to 75 m back |
| 11 | Macleod & 39 Ave | SB: 3 through (kerb shared right), 1 left | AGREE | Same |
| 12 | Macleod & 39 Ave | SB: 4 lanes upstream too | AGREE | I first read 3 lanes beyond 60 m. The re-fetched tile shows a median opening about 80 to 100 m back with its own left lane before it, so there are 4 lanes on both sides of the opening. |
| 13 | Macleod & 39 Ave | SB: no right-only lane | AGREE | Same |
| 14 | Macleod & 39 Ave | NB: 1 left (bay 45 m or more), 3 through | AGREE | Same |
| 15 | Macleod & 39 Ave | 39 Ave EB and WB: 1 lane each | AGREE | Same |
| 16 | Macleod & 71 Ave | Islands and slips on NW and SE corners | AGREE | Same |
| 17 | Macleod & 71 Ave | NB: 1 left bay, 3 through, right lane to slip; 5 lanes at the stop line | AGREE | Same |
| 18 | Macleod & 71 Ave | NB: 4 lanes 60 m back | AGREE | 4 lanes from about 45 m back |
| 19 | Macleod & 71 Ave | SB: slip, 3 through, 1 left | AGREE | Same |
| 20 | Macleod & 71 Ave | SB left bay 55 m or more | AGREE | Lane present to the crop edge, about 55 m |
| 21 | Macleod & 71 Ave | 71 Ave EB: 2 lanes at the stop bar for 30 m or more | AGREE | 2 lanes for about 37 m |
| 22 | Macleod & 71 Ave | 71 Ave WB: through/right lane and a left lane, arrow visible | AGREE | Same |
| 23 | Macleod & 71 Ave | WB right turn is an ordinary corner | AGREE | Plain kerb, no island |
| 24 | Blackfoot & 58 Ave | Four islands; 58 Ave left lanes on their own strip between two islands | AGREE | Same |
| 25 | Blackfoot & 58 Ave | SB: slip, 3 through, 1 left | AGREE | Same |
| 26 | Blackfoot & 58 Ave | SB left bay 50 m or more | AGREE | Same |
| 27 | Blackfoot & 58 Ave | NB: 2 left, 3 through, right lane to slip | AGREE | Same |
| 28 | Blackfoot & 58 Ave | EB: 2 left on their own roadway, 2 through, slip | AGREE | Same |
| 29 | Blackfoot & 58 Ave | WB: slip, 2 through, 2 left on their own roadway | AGREE | Same, two left arrows |
| 30 | Blackfoot & 42 Ave | Four islands | AGREE | Same |
| 31 | Blackfoot & 42 Ave | SB: slip, 3 through, 1 left on its own roadway behind a grass median; one wide lane, one arrow, 60 m or more | AGREE | Same |
| 32 | Blackfoot & 42 Ave | NB: 2 left (two arrows) on their own roadway, 3 through, right lane to slip | AGREE | Same |
| 33 | Blackfoot & 42 Ave | EB: 1 left, 2 through, slip | AGREE | Same lane count. There is no arrow, so "left only" is an inference; it fits, because only 2 lanes leave eastbound. |
| 34 | Blackfoot & 42 Ave | WB: slip, 2 through, 1 left | AGREE | Same |
| 35 | Blackfoot & 42 Ave | SW slip (EB to SB) exists | AGREE | Same |
| 36 | Blackfoot & Heritage | Four islands, roads at an angle | AGREE | Same |
| 37 | Blackfoot & Heritage | SB: 2 right-turn lanes (two arrows) onto a slip, 3 through, 1 left | AGREE | Same |
| 38 | Blackfoot & Heritage | The SB slip is signalised | CAN'T TELL | A mast arm stands near where the slip joins Heritage, but I can't tell from above whether it controls the slip |
| 39 | Blackfoot & Heritage | The two right lanes run beside the through lanes for 60 m or more | AGREE | Same |
| 40 | Blackfoot & Heritage | NB: 1 left, 3 through, right lane to slip | AGREE | Same |
| 41 | Blackfoot & Heritage | EB: 2 left, 2 through, slip | AGREE | Same. Not mentioned by the first reader: a red bus-only lane at the kerb for the last 50 m. |
| 42 | Blackfoot & Heritage | WB: 2 left, 2 through, slip (their confidence: medium) | CAN'T TELL | 4 general lanes plus a red bus-only lane. Cars queue three abreast and no arrows are readable, so 1 left + 3 through is also possible. |

### Score

| | Count |
|---|---|
| Claims | 42 |
| AGREE | 38 |
| DISAGREE | 2 |
| CAN'T TELL | 2 |

- Agreement: **38 of 42, 90%**. Of the 40 claims I could decide, 38 agree: 95%.
- Neither disagreement is about a lane count, a turn or an island.

### Network claims checked

Checked with sumolib against `sim/macleod/macleod.net.xml` in the main
checkout, written Dec 22 at 23:45. That is the same minute as commit `ec01181`,
so this is the network after the aerial-check fixes, not the 23:19 build the
first reader saw.

| First reader's claim (23:19 build) | Now (23:45 build) | Verdict |
|---|---|---|
| `453229265#0` is 2 lanes, 139 m, and connects only to a U-turn onto `460895716#0` | 2 lanes, 140 m. Both lanes now turn left onto `453229250#0` (42 Ave eastbound). No U-turn. | Description of the edge confirmed. The fault is fixed, so the "U-turn only" part can no longer be seen. |
| `1425971197#0` has 5 lanes, 0 m long, `rs\|s\|s\|s\|ls` | 5 lanes, 0 m. Kerb lane right + straight, three straight, median lane left + straight. | **Confirmed, still wrong.** The photo shows right-only, 3 through, left-only. |
| `496322298#0` (2 lanes, 88 m) connects only to `460544404#0` | 2 lanes, 88 m. Both lanes now turn left onto `460544412#0` (Blackfoot northbound). | Edge confirmed; fault fixed |
| `464665350#1` is `rs\|s\|Ls\|r`: the median lane's only connection is a right turn into `482385667` | Unchanged: lane 3 goes only to `482385667`; the left onto 39 Ave shares lane 2 | **Confirmed, still wrong** |
| `464665346#1` is 5 lanes, 93 m, `r\|s\|s\|s\|l` | 5 lanes, 94 m, same layout | **Confirmed, still wrong** (the photo shows 4 lanes, no right-only lane) |
| `459807803#0` is `s\|s\|l\|l` | `rs\|s\|l\|l`: the kerb lane now also turns right onto `459807800#0` | Lane count confirmed. The right turn is new or was missed; harmless, since the real right turn uses the slip. |
| No right turn `459807827#0` → `459807825#0`, `202588225#0` → `459807823#0`, `-460544440` → `464635538#0` | All three exist now | Fixed |

Also still present in the 23:45 build, as the first reader described them:
`460895719#0` middle lane shares the left (`rs|ls|l`), and `460544443#0` is
3 lanes with a shared left.

Every network claim I checked was either confirmed as written or matches a
fix in `ec01181`. None was wrong.

### Verdict on the first reader

**Reliable for what matters to the model.** On six intersections, read without
their notes, every one of their lane counts, every left bay (single or
double), every slip island and every "this turn exists" matched mine.

Trustworthy:

- Lane counts at the stop line, on all approaches.
- Single against double left-turn lanes, and left lanes on their own roadway.
- Which corners have a slip island and which are plain.
- Turns that physically exist, so the "missing turn" list can be believed.
- Lane arrows where they reported them.
- Their statements about the network: edge IDs, lane counts and connections
  were accurate.

Shaky:

- **Lengths beyond the edge of their picture.** Their tiles were 130 to 150 m
  wide, so they could see about 70 m from the centre. "150 m or more" for
  Macleod southbound at Southland was a guess, and it is about 85 m. Treat any
  bay length they give above about 60 m as "at least 60 m", and measure before
  using it.
- **Lanes with no arrows where cars queue across them**, such as Heritage
  westbound at Blackfoot. They marked it medium confidence, which was right.
- **Anything about signals**, such as "signalised slip". They said so
  themselves.
- **Incidental counts**, such as queue lengths. Not used by the model.

What this means for the lane counts that are waiting:

- The first reader's lane-count fixes can go ahead as listed, with one change:
  at Macleod & Southland southbound, make the turn lanes about 85 m, not 150 m.
- Two things neither fix list covers yet: the red bus-only lanes on Heritage
  at Blackfoot (both directions, last 50 m), and the Southland eastbound kerb
  lane, which may carry through traffic as well as feeding the slip.
