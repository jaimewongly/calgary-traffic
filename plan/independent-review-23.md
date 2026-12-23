# Independent review 23 of the Macleod model: aerial and network-geometry audit of the parts no earlier review covered

## What I had, and what I did

- **Network:** the adopted `macleod.net.xml` (hash `c9a7f27f78c2`, the five-node 75 Ave join), read with sumolib, and the pinned OSM file it is built from.
- **Runs:** the five `r23_join5` seeds (59% GEH<5). Edge flows, speeds, waiting and teleports are 5-seed means for 4 to 5 pm. Lane-level numbers and the teleport log are seed 1 only, because only seed 1 keeps them. I also read the edge files of `r24_best`, which finished while I worked (62%).
- **Photo:** the City of Calgary orthophoto (`CurrentOrthophoto` ImageServer, summer 2025). It still answers from here. I used 2 requests.
- **Earlier work:** reviews 1 to 22 and the calibration log.
- **Nothing was simulated.** One netconvert test conversion was done in scratch (section 1).
- **Lane strings** run kerb to median: `r` right, `s` straight, `l` left.

## Which parts had been checked before

I listed all 80 signals in the network and searched every earlier review for each one, by junction id and by street names.

**Checked against a photo or lane by lane (reviews 3, 5, 5b, 5c, 9, 11, 14, 15, 17, 19, 20):**
- Macleod at 39, 42, 50, 58, 61, 71 and 75 Ave, Glenmore, Heritage and Southland.
- Blackfoot at 42, 46, 53, 58 and 71 Ave, Glenmore and Heritage.
- The Glenmore mainline, its weaves and merges.
- The Elbow / Sifton / Riverdale / Lansdowne group, 42 Ave at 39 Ave SE and at Manhattan Rd, Fairmount at Heritage.
- The lanes of all 73 count-site edges (review 17).

**Never checked for geometry (this review):**

| Area | Signals |
|---|---|
| Macleod, minor crossings | 45, 46, 53, 86 (Hull), 90, 94, 99 Ave, and the Chinook north access |
| Elbow Drive south of Lansdowne | 47, 50 (downstream side), 55, 58 Ave, and the Glenmore ramp ends |
| 5 Street SW | 50 Ave, 58 Ave, two mid-block signals, the Glenmore ramp pair, Meadowview |
| 58 Ave between Macleod and Blackfoot | 1A St (two), Centre St, 2 St, 3 St, 4 St |
| 61 Ave | 3 St, 1A St, Centre St |
| Fairmount Drive | Glenmore ramp, Farrell, Flint, 90 Ave, Southland |
| Heritage Drive | Haddon, Bonaventure / Flint, 77 Ave, 79 Ave, the west end |
| Bonaventure Drive | 86, 90, 94, 99 Ave, Southland |
| Southland Drive | Haddon, Southport / Horton, 5 St SE, Acadia |
| Other | the two traffic circles on Crescent Boulevard, the map's edge ring |

## Summary, ranked

| # | Finding | Where | Likely effect | Evidence |
|---|---|---|---|---|
| 1 | **Elbow Drive northbound: after 50 Ave the median through lane runs into the left-turn bay for 49 Ave.** Through cars must all use the kerb lane across the stop line. This is the cause of review 19's "one lane does the work of two", and it is on the far side of the junction, which is why the r21 lane fix changed nothing | `460544448#0` into `1270800555` | ELBOW5 A fails in all 5 seeds (966 against a plan of 1,082 and a count of 1,162). A 300 m queue back through 51 to 53 Ave | Lane data, OSM tags, photo, test conversion |
| 2 | **Southland westbound enters the map on a 76 m piece that ends at the Acadia stop line.** Cars are born in a lane and cannot change it | `1551216239#0` (SOUTHL8 B) | 11 to 12 wrong-lane teleports an hour in every r23 seed, the second-largest teleport source in seed 1. `r24_best` removes the teleports. The piece will still gate the entrance when its demand is raised from 611 to the counted 1,697 | Edge files, both arms |
| 3 | **Service roads make up 41% of the network's edges, and 16 signals have a service road as a leg.** At Southland & Fairmount two driveway mouths 7 to 8 m long are signal legs, and the westbound left bay leads only to one of them | 16 signals; worst at Southland & Fairmount | Small on the score. Extra signal links, a wrong lane layout, and more junction-blocking | Network, OSM, photo |
| 4 | **The two traffic circles on Crescent Boulevard cost nothing to cross.** Their ring pieces are 0.2 m long and cars pass at 30 to 44 km/h | `172441167#*`, `172441168#*` | Keeps the Lansdowne / Crescent short cut cheap: 656 cars an hour against a count of about 130 (review 14) | Edge files |
| 5 | **Blackfoot northbound runs at 50 km/h for 489 m south of 71 Ave; southbound beside it runs at 70 to 80.** A City segment marked "N/S, 50" is applied to one carriageway only | `253744928#1`, `253744928#1_n` (BLACKF7 A) | BLACKF7 A passes at GEH 4.5, 67 cars under its plan. Small | Speed patch, OSM, City file |

Everything else I checked in the uncovered areas came out clean. The list is at the end, so nobody repeats it.

---

## 1. Elbow Drive northbound loses a lane just past 50 Ave

**What the run shows (seed 1, 4 to 5 pm).**

| Piece | Lane | Cars | Speed |
|---|---|---|---|
| `1475145921#0` (the stop line) | kerb | 781 | 7 km/h |
| | middle | 165 (149 of them changed out of it) | 5 km/h |
| | left bay | 0 | |
| `460544448#0` (first 9 m after the junction) | kerb | 841 | 43 km/h |
| | median | **0** | |
| `1270800555` (next 15 m, 3 lanes) | kerb | 120 | 49 km/h |
| | middle | 811 | 45 km/h |
| | median | 0 | |

- The signal gives Elbow northbound 59 s of 120 s. Two lanes at that share would pass about 1,750 cars an hour; one lane passes about 885. The approach passes 964.
- The queue stands on `460544449#5` to `#8` at 6 to 12 km/h, about 300 m, past 51 and 53 Ave. Those four pieces hold about 19 car-hours of waiting in the hour. The four yield teleports at 51 Ave and 53 Ave in seed 1 are side-street cars that cannot get into it.

**Why.**

- `460544448#0` has 2 lanes. `1270800555` has 3: the slip lane from 50 Ave westbound (`238693001`) is given the kerb lane to itself, so the two mainline lanes land on lanes 1 and 2.
- 13 m later, on `1270800556#0`, lane 2 is the left-turn bay for 49 Ave and nothing else (`rs|s|l`).
- So the median through lane at the 50 Ave stop line leads only into a left turn 37 m on. SUMO's drivers know that, and every through car moves to the kerb lane before the light.
- OSM agrees with the photo and not with the network: `1270800556` is tagged 3 lanes forward, `left||`, meaning two through lanes and a bay that opens on the median side.
- The photo (City orthophoto, 2025) shows two northbound through lanes continuous across 50 Ave, the slip merging into the kerb lane behind a yield line, and a short left-turn bay with its arrow opening beside the centre line about 25 m before 49 Ave.

**Why earlier fixes missed it.** Review 19 (finding 4) saw one lane doing the work and widened the feed into the stop line. Review 11 set the stop-line lanes from the photo. Both are upstream. The log records the result: "ELBOW5 A 974 → 971".

**I scanned the whole network for the same pattern** (a through lane at a signal whose straight path ends within 120 m). This is the only signal that has it.

### Fix (one arm)

One entry for `AERIAL_CONS`:

```
460544448#0 -> 1270800555:  lane 0 -> 0,  lane 1 -> 1,  lane 1 -> 2
```

- I applied exactly this to the adopted network with netconvert in scratch. One connection is removed, two are added, no edge and no signal link changes, so the signal file still fits.
- The slip lane then shares lane 0 with the mainline kerb lane. Check in the built network that the slip is the one that gives way.
- **Expect:** ELBOW5 A from 966 to about 1,080 (GEH about 2.4, a pass: +1 site, +1.4 points), the 51 to 53 Ave queue gone, and Elbow northbound sites further on (ELBOW4 B, passing 2 of 5) a little higher.
- **Judge it on:** the cars in the median lane of `460544448#0` (0 today), then ELBOW5 A in each seed.

---

## 2. Southland westbound enters on a 76 m piece at a stop line

- `1551216239#0` is the first piece inside the map, 76 m, 3 lanes `rs|s|l`, and it ends at the Acadia Drive signal. It is also the SOUTHL8 B count site.
- All 611 cars an hour start on it. With `departLane="free"` a car is placed in whichever lane has room, and 76 m at a red light is not enough to change.

| | r23_join5 (5 seeds, identical to within 1) | r24_best |
|---|---|---|
| Teleports on the piece, 4 to 5 pm | 12 | 0 |
| Waiting per car | 68 s | 19 s |
| Mean speed | 4 km/h | 10 km/h |

- In seed 1 of r23 this piece gave 23 of the run's 43 wrong-lane teleports over the two hours.
- **`r24_best` fixes the teleports here.** That is one more reason to adopt it.
- **What stays.** The demand asks for 606 cars where the count is 1,697 (reviews 12, 13 and 17: "the plan itself is short"). The signal gives Southland 50 s of 120 s, so two through lanes pass about 1,500 and the bay a little more. A filled entrance will sit at the limit of a 76 m piece with no room to sort itself, and the cars that do not fit will show as "never got in", as at Elbow north.

**The same shape elsewhere on the map's edge** (entry piece, distance to the stop line, cars starting per hour):

| Piece | Where | Length | Starts | Status |
|---|---|---|---|---|
| `465120934#0` | Elbow north, at Sifton | 81 m | 151 of 867 asked | Reviews 12, 18, 22 |
| `478994853#0` | 58 Ave westbound double-left at Blackfoot | 46 m | 382 | Review 11 item 6, not done |
| `460544413#0` | 58 Ave westbound at Blackfoot | 26 m | 81 | Review 11 item 6, not done |
| `460544417#0` | 46 Ave westbound at Blackfoot | 5 m | 97 | Review 11 item 6, not done |
| `468618133#0` | Heritage, west end | 20 m | 743 | Review 8; no delay today |
| `1551216239#0` | Southland, east end | 76 m | 611 of 1,697 counted | **New** |

### Fix (one arm)

Add a feeder edge of about 300 m east of `1551216239#0` (2 lanes, widening to 3 for the last 90 m, which is review 11's reading of the photo), move the entrance and the count site's start point onto it, and keep SOUTHL8 B on the old piece. Run it only together with a demand that fills the entrance, since at 611 cars `r24_best` already clears it. Judge it on cars that never got in at this entrance and on SOUTHL8 B.

---

## 3. Service roads in the network, and as signal legs

- The OSM query keeps `highway=service` ways unless they are tagged as parking aisles, driveways or alleys. Most car-park roads carry no such tag.
- **Result:** 2,700 of the network's 6,566 edges are service roads, 107 km of them. Every one that meets a main road adds a node there. Macleod southbound into 42 Ave is ten pieces for that reason (review 11).
- Reviews 5, 12, 14 and 18 each removed one or two of these by hand (the 39 Ave "plaza" legs, the 42 Ave driveway, the 39 Ave SE stubs). Nobody had listed them all.

**16 signals have a service road as a leg.** Most are real: Chinook's entrances at 61 Ave and the north access, the mall entrances at 75, 90 and 46 Ave, the north leg at 58 Ave & Centre St. A left bay that leads only into a mall entrance is correct there.

**Southland & Fairmount is not.**
- The join swallowed two driveway mouths on Fairmount's south leg, just south of the stop line: `486718811` and `1466128948`, 7 to 8 m each. Both are now legs of the signal, in and out.
- Westbound Southland (`1551216249#0`, 1,082 cars an hour) is `rs|s|l|l` in the network. Its median lane leads only to the east driveway. The real left turn onto Fairmount shares lane 2 with the west driveway.
- OSM tags the approach `left|||right`, and the photo shows the same four lanes: a kerb lane, two through lanes and one left bay.
- The cost today is small (17 s per car, and SOUTHL7 B passes), because the road beyond has two lanes either way. It is wrong all the same, and the signal carries links nobody uses.

### Fix (one arm)

Add `486718811`, `-486718811`, `1466128948` and `-1466128948` to `AERIAL_REMOVE`, and set `1551216249#0` to `r|s|s|l` in `AERIAL_LANES`. Judge it on the lane string, the signal's link count, and waiting on `1551216249#0`.

A wider change, for later and as its own arm: drop service roads that are dead ends or shorter than about 30 m at the query. It would change hundreds of node ids, so it needs a full rebuild and a demand repair, not a patch.

---

## 4. The Crescent Boulevard traffic circles

- OSM has two roundabouts on Crescent Boulevard, at 4 Street and near Lansdowne. Both are in the network and SUMO marks them as roundabouts.
- They are mini circles, so the ring pieces are tiny: 11 of the 14 are 0.2 to 3 m long. The ring keeps the street's 40 to 50 km/h.
- In the run, cars cross them at 30 to 44 km/h with no waiting at all. A real circle of this size is taken at about 20 km/h.
- 656 cars an hour use the northern one. Review 14 put Lansdowne at Crescent at 594 simulated against 130 counted.

This is a demand problem first (reviews 12, 14, 18, 22). The geometry makes it worse by pricing the short cut too low.

### Fix (one arm)

Set 20 km/h on the 14 ring pieces and on the last piece of each approach, as a small edge patch after the speed pass. Judge it on the flow through `172441168#1` and on Elbow southbound sites; expect no score change by itself.

---

## 5. Blackfoot northbound at 50 km/h south of 71 Ave

- OSM tags `253744928` at 80 km/h. The network has 50 km/h on `253744928#1` and `253744928#1_n`, 489 m.
- The speed patch takes the nearest City segment of the same street name within 35 m. The City file has one "BLACKFOOT TR SE, N/S, 50" segment 400 m long here. It lands on the northbound carriageway only. Southbound beside it keeps 70 to 80.
- Every other main road matches its OSM tag (table at the end).
- BLACKF7 A sits on the slow piece: 839 simulated, 906 planned, 975 counted, GEH 4.5. It passes, with little to spare.

One of the two carriageways is wrong. I cannot tell which from the files; a 50 km/h stretch 400 m long on an expressway is unlikely.

### Fix (one arm)

In `speed_patch`, do not let a City match lower an edge whose OSM way carries its own `maxspeed`. Here that returns the two pieces to 80. Judge it on BLACKF7 A and on route choice between Blackfoot and Macleod northbound.

---

## Checked and found fine

So nobody rechecks them.

- **One-way streets.** Every one-way OSM road is one-way in the network and every two-way road has both directions. (A first pass by way id gave 58 false alarms, because joined edges keep the first way's id. Compare by node pairs.)
- **Lane counts.** No main-road edge has fewer lanes than its OSM tag, apart from four that the aerial reviews set on purpose (`495775864`, `495775864_s`, `1475145921#0`, `453229265#0`).
- **Speed limits.** Macleod 60 and 70, Blackfoot 70 and 80, Glenmore 80, Heritage and Southland 60, Elbow 50 with its 40 zone, collectors 50. Only section 5 differs. Untagged ramps keep 80 km/h, loops included; this was not worth an arm.
- **Signals.** No full signal in OSM is missing. The OSM signal nodes that are not signals in the network are pedestrian crossings (Bonaventure near 91 Ave, Horton Road, 71 Ave west of Macleod) or lie on the map's cut edge.
- **Turn bans.** The same 8 banned turns that reviews 13 and 16 listed are still present, the three at Macleod & 99 Ave among them. Nothing new.
- **Out-and-back nodes.** Only `12202869616`, already on the allow list.
- **Short approaches fed by a real junction.** Ten found. All are bays behind a slip lane or the second half of a split signal, and none holds a queue.
- **Through lanes at signals.** Apart from section 1, every through lane at every signal carrying 300 cars an hour or more continues for at least 90 m.
- **OSM turn lanes against the network.** About 100 approaches differ. I read each one at a signal. They are mid-block pieces of a tagged way, bays moved by the aerial reviews, or the map-edge junctions of review 8.
- **The uncovered signals, approach by approach.** Macleod at 45, 46, 53, 86, 90, 94 and 99 Ave are all `rs|s|s|l` on the main road with one-lane side streets, as tagged. Bonaventure is two lanes each way with shared turns, as tagged. Elbow at 47, 55 and 58 Ave match their tags. The 58 Ave and 61 Ave signals between Macleod and Blackfoot match.
- **Waiting at the uncovered signals** is 10 to 30 s per car, ordinary for a signal, except where a covered junction's queue reaches them (94 Ave and Bonaventure behind Southland: reviews 19 and 22).

## The five most valuable next actions

1. **Section 1's connection fix**, as one arm against the adopted model: 5 seeds, judged on ELBOW5 A and the median lane of `460544448#0`.
2. **Adopt `departLane="best"`** if the seed rule holds; it removes section 2's teleports without touching the network.
3. **Section 3's four driveway edges at Southland & Fairmount**, one arm.
4. **Section 5's speed rule**, one arm.
5. **Section 2's feeder edge and section 4's circle speeds**, each as its own arm, and only alongside the demand refit they belong to.

## Not checked

- Nothing was simulated. Every "expect" is from lane data, the plan and capacity arithmetic.
- Lane-level numbers and teleport places are seed 1 only.
- Photos: I looked at two places (Elbow north of 50 Ave, Southland & Fairmount). The other uncovered signals were checked against OSM tags and the run, not a photo. Bay lengths there are unchecked.
- Which Blackfoot speed is the posted one.
- Whether the slip from 50 Ave gives way after section 1's fix; it needs a look at the built junction.
- The service-road count per signal says nothing about which entrances have their own signal heads.
- The scripts for this review are in the session scratch folder `r23` (a temp folder; copy them if they should be kept).
