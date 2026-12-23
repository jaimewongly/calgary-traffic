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
