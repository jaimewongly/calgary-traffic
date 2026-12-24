# Independent review 33 of the Macleod model: aerial and geometry checks of the parts nobody had looked at, ranked by the traffic through them, and what the r29 experiments could break

Written against main at `b1d13ae` (42 Ave westbound left arrow adopted, 67% GEH<5 on seeds 6–10), while the r29 arms were running.

## What I had, and what I did

- **Nothing was simulated and nothing was built.** Every model figure is read from the frozen network `18c0e082f6c6`, the routes `0584414be213`, the signal file `f18d5ab416eb` and the five `r28_lead` runs (seeds 6–10).
- **Flows** are 5-seed means for 4–5 pm unless a seed is named. Lane-level and per-car figures are seed 6 only (the one seed with car records). "Plan" means cars in the route file.
- **Photo:** the City of Calgary orthophoto (`CurrentOrthophoto` ImageServer, July and August 2025, 7.5 cm). 1 service read and 19 pictures, at 6 to 17 cm per pixel. Lengths read from them are good to about 10 m.
- **Map tags:** the committed OpenStreetMap extract. It keeps 35 nodes tagged as railway level crossings although the rail lines themselves are filtered out.
- **Earlier work:** reviews 30, 31 and 32 in full; review 23 (the last geometry audit) and review 28 in their coverage and "checked" sections; the five aerial checks (5, 5b, 5c, 9, 11) by heading and by the passages that touch anything below. For reviews 1 to 29 I searched all files for every junction id, edge id and street in this review. Where something was seen before, the review is named.
- **The r29 arms** (`spui`, `noloop`, the 42 Ave lag) are not on main or on any branch, so I did not read their files. Section 2 is what main's network, plan and runs say about each idea.

## How the places were chosen

- I listed every junction that takes in 300 cars an hour or more in `r28_lead` (all 80 signals, and the busier junctions without one), and searched every earlier review for its id and its incoming edges.
- Review 23 had read the signals below against map tags and the run, but looked at a photo for only two places. So "not examined" here means: never checked against a photo.

| Never checked against a photo | Cars in, 4–5 pm | Delay, veh-h | This review |
|---|---|---|---|
| Macleod & 45 Ave SW | 4,636 | 3.4 | Photo. Matches |
| Macleod & 53 Ave SW | 4,333 | 4.9 | Photo. Matches |
| Macleod & 46 Ave SW | 4,224 | 0.4 | Not viewed |
| Macleod & 99 Ave | 3,763 | 3.1 | Photo. Matches; one leg has no cars (finding 6) |
| Macleod & 86 Ave / Hull Ave | 3,658 | 2.6 | Not viewed |
| Macleod & 90 Ave SE | 3,602 | 6.4 | Photo. Matches on Macleod; side street one lane short (finding 4) |
| Southland & Bonaventure | 3,586 | 17.6 | Overview only; nothing wrong seen |
| Southland & Horton / Southport | 2,577 | 6.6 | Overview. Slip lanes are in the network; Southport has no demand (finding 6) |
| 58 Ave & Centre St | 2,327 | 11.1 | Photo. **A rail crossing 90 m west of it is missing** (finding 3) |
| Heritage & Bonaventure / Flint | 2,287 | 10.3 | Overview only; nothing wrong seen |
| Glenmore & Macleod, the two off-ramps behind the stop lines | 1,320 and 1,175 | 8.4 and 16.0 | Photo. **Westbound ramp is short of storage** (finding 1) |
| Macleod & 38A Ave SE (no signal) | 4,596 | 4.9 on the side street | Photo (finding 5) |

## Summary, ranked by likely effect on the score

| # | Finding | Where | Likely effect |
|---|---|---|---|
| 1 | **The Glenmore westbound off-ramp to Macleod has less room in the model than on the ground, at both ends.** The right-turn lane opens about 95 to 105 m before the stop line; the model has 59 m. Two lanes run back about 175 to 200 m; the model has 159 m and then one lane. Review 32 showed the jam starts when the left-turn queue fills this room | `464635546#1`, `40253559` | The jam line of review 31 (about 900 lefts an hour) moves up by a tenth to a quarter with no signal change, and the free right turn stops being blocked each cycle. GLENMORE8 B (0 of 5, GEH 6.9) is at GEH 2.9 if the ramp passes its plan |
| 2 | **The r29 arms.** The photo confirms the two ramp lefts pass side by side, 12 m apart, so `spui` is right about the road. The model's two kerb-lane paths touch, and they are the two that are neighbours on the ground. `noloop` removes cars that prop five count sites; BLACKF3 B goes from GEH 2.5 to 4.1 if nothing replaces them. The 42 Ave lag cut is safe: 17 through cars an hour use the seconds it removes | Glenmore & Macleod; Blackfoot southbound; Macleod & 42 Ave | `spui`: +1 site possible, with MACLEOD13A N at GEH 4.9 if every planned car arrives. `noloop`: no flip on arithmetic, mean GEH up about 0.12 if cars are only removed |
| 3 | **Five streets cross the LRT and freight tracks at gates, and the model has no crossing on any of them.** Review 14 found the one on 39 Ave SE. The other four carry more: 58 Ave SW 1,855 cars an hour, Heritage Drive 1,821, 61 Ave SW 707, 50 Ave about 250 | `55324178#7`, `201498651`, `201502703`, `198245751#0` and their pairs | Small on the score today (the nearby sites pass with room). About 5,600 cars an hour cross tracks that never close; the gates are down roughly a fifth of the hour |
| 4 | **Macleod at 45, 53, 90 and 99 Ave match the photo** on the main road: three through lanes, a left bay each way, slip lanes where the photo has them. 90 Ave SE westbound has two lanes at the stop line and the model one | `202588234#5` | None today (93 cars an hour) |
| 5 | **38A Ave SE: 75 cars an hour turn left across Macleod with no signal,** waiting 3.7 minutes each; 133 are planned. The median is open there, so the turn is possible, but nobody would choose it at 4:30 pm with a signal 100 m south | `132954589#2` → `464665346#0` | Small. It is a route-cost error, and it feeds the 39 Ave SE queue review 14 described |
| 6 | **Two real signal legs carry no cars at all:** 99 Ave SW at Macleod (a full leg with a left-turn lane and two slip lanes) and Southport Road at Southland (15 cars in, 0 out; the City counted 3,165 through that junction in 24 hours) | `16680424#0`, `459807816#0` | Demand, not geometry. Listed so the demand helper has the places |

**The main result is a negative one.** Outside the Glenmore ramp, I found no geometry error in the uncovered areas that explains a failing count site. The sites in these areas pass (58AVS2A, HERITAGE2, MACLEOD13 to 15 N), and the main-road lanes match the photo wherever I looked. The remaining misses are demand, as reviews 28 and 31 said.

---

## 1. The westbound off-ramp at Glenmore & Macleod is short of room

Reviews 31 and 32 traced the 15 to 20 point "lottery" between demand builds to this ramp. Review 32 found the cause is storage: each red stores about 91 m of left-turners per lane, the right-turners have 65 m to themselves, and the jam starts when the queue reaches the one-lane piece. Review 32 asked for the photo. Aerial check 9 had measured the ramp before any of this was known and called it "close".

### What is on the ground

Read west to east from the stop line (at about −114.0712):

| Part | Photo | Model |
|---|---|---|
| Three lanes: right, left, left | From the stop line back to the west kerb of the side road, at about −114.06975: **95 to 105 m** | `464635545`, 59 m, plus a 16 m junction where the lanes fan out |
| How the third lane starts | A new lane opens on the kerb (north) side just past the side road. The two existing lanes run straight on into the two left-turn lanes | The same wiring: kerb lane → right and first left, inner lane → second left. **The wiring is right; the length is not** |
| Two lanes | From the side road back to about −114.0685 (± 20 m): 175 to 200 m from the stop line | `464635546#1` (22 m) and `464635546#0` (49 m): two lanes start at −114.06883, **159 m** from the stop line |
| One lane | From the painted exit nose at about −114.0682 | `40253559`, 74 m |
| Side road from the north | A two-way access road joins at −114.0696 | `47472277#0`, in the network, 0 cars |

- So the right-turn lane is 20 to 45 m shorter in the model than on the ground, and the two-lane part 15 to 40 m shorter.
- Aerial check 9 read 78 m and 175 m. The two readings agree on the two-lane part. For the third lane I measured from where the kerb lane is full width beside the side road; check 9 may have measured the painted line.

### Why it matters now

- Review 32's arithmetic: a 120 s red at 732 lefts an hour stores 91 m a lane. With 65 m free, the left queue covers the mouth of the right-turn lane in every cycle. With 95 m free, it reaches the mouth only at the end of the red.
- The right turn is the larger half of the ramp: 662 cars an hour against 654 on the left, and it never needs to stop.
- Review 32 put the jam line where the stored queue reaches the one-lane piece, at about 900 to 978 lefts an hour. Its 137 m is the sum of the edge lengths; with the junction pieces between them the model has 159 m, which is the figure to set beside the photo.
- Each 10 m of two-lane room is about 6% more. 175 to 200 m is 10 to 26% more.
- That would put the line near 1,000 to 1,150. The jammed helper builds in review 31 asked 978 to 1,092, so this covers some of them and not all. It is a help to the `spui` arm, not a replacement for it.

### Fix (one arm, network only)

1. Give `464635546#1` three lanes, with the new lane on the kerb side: `464635546#0` lane 0 → lanes 0 and 1, lane 1 → lane 2; then lane for lane into `464635545`. The side road `-47472277#0` joins lane 0.
2. Split `40253559` and give its west 30 m a second lane, or move the start of `464635546#0` 30 m east and take the metres from `40253559`. Review 17's length patch already sets `40253559` to 74 m, so keep the total.
3. Run it against `r28_lead` on the same five seeds, and on one jammed helper build (`arm0_base_s43`), before or beside the `spui` arm, not mixed into it.

**Judge it on:** the right-turners' time from `40253559` to `40253562` staying near 22 s to 5:00 (it doubles to 44 s today), speed on `40253559` over 40 km/h, and GLENMORE8 B. On the jammed build: the east entrance admitting all 4,521.

**The eastbound ramp needs nothing.** Its third lane starts about 18 m east of 4A Street SW in the photo; `455709532` has three lanes for 119 m from that street. And 4A Street SW does join the ramp road at a T, as the model has it (review 32 left that open).

---

## 2. The r29 experiments: what main's files say could go wrong

### 2a. `spui`: both ramp lefts in one phase

**The photo supports it.** One picture of the bridge deck (7 cm a pixel) shows the tyre marks of all four left turns.

- The westbound ramp's left runs from the north-east corner to Macleod southbound. The eastbound ramp's left runs from the south-west corner to Macleod northbound. The two bands are near-parallel diagonals about 12 m apart, centre to centre. They do not cross.
- The other diagonal, which does cross them, is the pair of Macleod left turns onto the on-ramps.
- So the junction is built for three phases, as review 32 said: Macleod through, Macleod lefts together, ramp lefts together.

**Three things to watch in the runs.**

1. **The two kerb lanes.** On the ground each ramp's kerb lane takes the outside of its curve, so the two kerb lanes are the neighbours, a few metres apart. In the model these are the one pair whose drawn paths touch (links 0 and 6; review 32). If the arm gives both a green together, SUMO's cars will brake for each other inside the junction or overlap.
   - Check: collisions and hard braking at `cluster_2818419609_…`, and cars per second of green on each ramp's kerb lane against its inner lane. If the kerb lanes pass fewer, the drawing is in the way.
   - The lasting fix is two connection shapes drawn 12 m apart, as the photo has them.
2. **Lane use on the westbound ramp.** The inner lane of `464635546#0` carries 55 cars a quarter-hour against 287 (review 32). A longer green for a lane few cars use gives little. Finding 1 is the other half of this fix.
3. **A site that passes only because cars are missing.** MACLEOD13A N is over its count: 1,737 simulated, 1,759 planned, 1,561 counted. At 1,737 it is GEH 4.3. At the full plan it is 4.86. The eastbound ramp left serves 811 of 894 planned today; a `spui` arm that serves them all sends more cars north. Expect this site at the line, and do not read a flip there as a fault in the arm.

**The upside, on paper:** GLENMORE8 B is at 4,637 against a plan of 4,917 and a count of 5,119. At its plan it is GEH 2.9. That is one site.

### 2b. `noloop`: dropping routes that use both ramps

In `r28_lead_s6`, 123 cars crossed the westbound ramp left between 4 and 5 pm on the loop review 32 described. All 123 end on `53655597`. They start at the Blackfoot north entrance (68), the Glenmore east entrance (33) and the 58 Ave stub `478994853#0` (22).

Count sites those 123 cars pass, and what each site reads if the cars are removed and nothing takes their place:

| Site | Loop cars | Now (5-seed mean, count) | GEH now | GEH without them |
|---|---|---|---|---|
| GLENMORE8 B | 124 | 4,637 of 5,119 | 6.9 | 8.7 |
| BLACKF5 B | 91 | 2,709 of 4,225 | 25.8 | 27.5 |
| BLACKF3 B | 69 | 1,862 of 1,972 | 2.5 | **4.1** |
| BLACKF4 B | 69 | 2,267 of 2,820 | 11.0 | 12.4 |
| BLACKF2A B | 69 | 1,388 of 1,690 | 7.7 | 9.6 |

- No site changes sides on this arithmetic. BLACKF3 B keeps a margin of 0.9.
- Mean GEH rises by about 0.12 from these five sites. The adoption rule counts 0.22 as a real change, so a correct `noloop` arm can read as "slightly worse".
- If the arm rebuilds the demand, the sampler will refill these sites from other routes. Review 31 saw what that can do: the 53 Ave U-turn came back as a loop round the block.

**Check on paper before the scores are read:**
- the plan on BLACKF3 B stays over 1,900;
- no new car on `1560907165#1` (67 Ave SW) that came from `460544435`;
- the U-turn lane on the east side of the bridge, `200345609`, stays near its 6 cars an hour. It is real (the photo shows both U-turn lanes), it is the mirror of the lane the loop ends on, and the sampler has not used it yet;
- `53655597` still receives about 640 cars. With the loop gone, they can only come from Macleod. The count for that on-ramp is about 1,017 (review 32), so the on-ramp's two feeds should rise, not fall.

### 2c. Macleod & 42 Ave: northbound lag 14 s → 6 s

Northbound Macleod's through cars in `r28_lead_s6`, by second of the cycle in which they crossed the stop line (`464665343#2`, 1,444 cars):

| Window | What the signal shows | Through cars an hour |
|---|---|---|
| 14 to 68 s | Macleod both ways | 1,337: the queue, then arrivals; it is empty by 68 s |
| 68 to 80 s | still green | 0 |
| 80 to 88 s | green, southbound closing | 67 |
| 88 to 94 s | lag, first 6 s | 21 |
| 94 to 102 s | **lag, the 8 s to be removed** | **17** |

- 15 right-turners an hour also cross in those 8 s; they may turn on red.
- So the cut delays 17 cars an hour by one cycle. Northbound has 80 s of green left for 1,444 cars in three lanes.
- The northbound left bay is 81 m (`464665343#0` to `#2`). The plan puts 1 car an hour in it and the count 53. A 6 s arrow passes about 70.
- MACLEOD12 N and MACLEOD13 N are 1 to 3% under their counts and would not notice 17 cars.

**Regression risk: low.** Two things to print with the result:
- the phases after the lag start 8 s earlier, the westbound arrow among them. Check that 42AVS2 B stays near 1,114 and the left still passes about 393;
- 42 Ave eastbound has one shared lane at the stop line (`460895709#0`, 30 m). Its 24 left-turners an hour wait for a gap and hold the lane. More green helps only if the lane is not blocked: print served against planned there, as review 31 asked.

---

## 3. Rail crossings: five gated streets, none in the model

### What is on the ground

The Red Line LRT and a freight track run side by side through the middle of the map, just east of Macleod. The map extract tags each place a street crosses them, with gates, bells and lights. The photos of 58 Ave and Heritage Drive show three tracks at street level with gate arms.

| Street | Tracks | Model edges (the crossing is mid-edge; there is no node) | Cars an hour, both ways | Nearest signals |
|---|---|---|---|---|
| 58 Ave SW | 3, half gates | `55324178#7` (25 m along), `-55324178#7` | **1,855** (756 + 1,099) | Centre St about 90 m east; 1A St about 115 m west |
| Heritage Drive SW | 3, half gates | `201498651` (its first metre), `201502703` (43 m along) | **1,821** (1,063 + 758) | Macleod about 105 m east; Haddon Rd about 100 m west |
| 39 Ave SE | 2 + 2 | `254096346#5`, `-254096346#5` | 994 | Macleod 60 to 90 m west. Review 14, still open |
| 61 Ave SW | 3, full gates | `198245751#0` (131 m along), `134045085#1` | 707 | Centre St and 1A St, about 100 m each |
| 50 Ave SW / SE | 3 to 4, half gates | `1336341341`, `1336341342`, `464256398`, `1336341340#0` | about 250 | Macleod 150 m west |

Also tagged, and not worth an arm:
- 42 Ave SE crosses two single freight tracks (907 cars an hour). The LRT is in a cutting there and does not cross.
- Blackfoot Trail crosses an industrial spur between 46 and 53 Ave (3,661 cars an hour, lights and bells, no gates).
- Freight trains are a few a day. I have no timetable for them.

### How often the gates are down

- The City's 2025 service notice gives a Red Line train every 7 minutes each way at peak times. That is about 17 trains an hour over each crossing. Some seasons run more often; check the current timetable.
- I assumed 40 s of gates down per train (a guess; time one from a video or on site). That is about 11 minutes in the hour, a fifth, less where two trains overlap.

### What it costs, and why it is ranked third

- A stream that loses 40 s in every 210 s, at a third of its capacity, waits about 5 s a car on average. That is about 2.8 veh-h at 58 Ave and 2.7 at Heritage, against 1,499 for the whole map.
- Capacity is not the problem: two lanes with a fifth of the hour gone still pass about 2,800.
- **The queues are.** Westbound on 58 Ave there are about 67 m between the Centre Street signal and the tracks: room for about 18 cars in two lanes. A green at Centre Street releases two lanes for 55 s. Gates that come down in that green fill the 67 m in under 20 s and block the junction.
- Westbound on Heritage the same holds: cars leaving Macleod & Heritage have about 105 m and three lanes before the tracks. That signal is one of the eight busiest in the model (4,559 cars an hour, 23 veh-h).
- 58AVS2A A and B and HERITAGE2 A and B pass at GEH 0.0 to 1.0 today. They have room to lose a few cars, so I expect no site to flip. The cost shows in travel time, in the jam map, and in how cheap 58 Ave looks to the router next to Glenmore.

### Fix (one arm, after the Glenmore work)

The extract has no rail lines, so SUMO cannot build a rail crossing. A plain signal does the job:

1. In `build_network.py`, split the two edges at each crossing and make the new node a signal (start with 58 Ave and Heritage).
2. Give each a fixed plan with a 420 s cycle: 40 s red at 0 s and 40 s red at about 180 s (one train each way), green otherwise. 420 s does not divide by 150 or 120, so the reds drift against the road signals, as trains do.
3. Offset 58 Ave and 61 Ave by the train's run time between them (Chinook station is in between).
4. Run 5 seeds against the adopted model. This is the first test where the wave offsets on Macleod are not the only timing in the corridor.

**Judge it on:** no site flipping, delay on `55324178#7` and `201502703`, and whether the Centre Street and Macleod & Heritage junctions block (cars lifted at those two junctions).

---

## 4. Macleod's minor signals against the photo

Review 23 read these against map tags. I looked at four in the photo, the four with the most traffic that had no photo.

| Junction | Photo | Model | Verdict |
|---|---|---|---|
| Macleod & 45 Ave SW | T-junction, west leg only. Northbound: three through lanes and a left lane. Southbound: three lanes, no left | `464855636#1` `s\|s\|s\|l`; `463645029#2` `rs\|s\|s` | Match |
| Macleod & 53 Ave SW | Four legs. Each Macleod approach: three through lanes and a left bay. Side streets: one lane each way, the east one wider at the stop line | `464855638#1`, `464855635#1` `rs\|s\|s\|l`; side streets 1 lane | Match. Possibly a second lane on 53 Ave westbound (155 cars an hour, 53 s wait each) |
| Macleod & 90 Ave SE | East leg is a street, west leg a car-park entrance. Macleod: three through lanes and a left each way. **90 Ave westbound: two lanes at the stop line** (three cars queued in the left one) | Macleod `rs\|s\|s\|l` both ways. `202588234#5`: **1 lane**, `rsl` | Macleod matches. Side street one lane short |
| Macleod & 99 Ave | Slip lanes with islands on all four corners. Macleod: right-turn lane, three through, left, each way. West leg: a left lane and a through lane | Five lanes upstream, slips as their own edges, `rs\|s\|s\|l` at the stop line. West leg `16680424#0` `s\|l` | Match |

- 90 Ave westbound has 14 s of green in 150. One lane passes about 170 an hour; it carries 93. Add the second lane (the last 30 m of `202588234#5`, `r\|l`) when a demand build raises that flow, not before.
- **No speed, priority or lane-count error on Macleod itself at any of the four.**

## 5. 38A Ave SE: a left turn across Macleod that nobody would make

- 38A Ave SE meets Macleod 100 m north of the 39 Ave signal, with no signal of its own. The photo shows the raised median starting just south of the mouth, so the opening is real and a left turn out is physically possible.
- The model lets cars turn left there, across three northbound lanes (1,870 cars an hour) and into the southbound stream (2,650): `132954589#2` → `464665346#0`.
- 133 cars an hour are planned to do it. 75 manage, at 1 km/h on the last three pieces of the street and 3.7 minutes of waiting each (4.9 veh-h). They come from Burnsland Road, where review 14 found 104 cars held out.
- The router sends them there because an unsignalled left has no cost in the plan. Signs at the mouth cannot be read from above.

**Fix:** remove that one connection (and the matching left into 38A Ave from Macleod southbound, which no car uses). The cars go to the 39 Ave SE signal, which is where the count has them. Do it in the same arm as review 14's 39 Ave SE work, since it adds about 75 cars to that approach.

## 6. Two signal legs with no cars (for the demand helper)

- **99 Ave SW at Macleod.** A full leg with a left-turn lane, a through lane and two slip lanes. `16680424#0` carries 0 cars in and `471129697` 18 out. Nothing starts on the streets behind it.
- **Southport Road SW at Southland.** The photo shows two lanes northbound at the stop line and slip lanes both ways. `-459807816#2` carries 15 cars and `459807816#0` none; about 30 edges of the Southport office streets have no trip starting or ending. The count audit lists a 24-hour count of 3,165 at this junction (Nov 2024).
- At 4 to 5 pm an office park empties. This is review 31's finding 4 (local trips have no direction) at two named places. Both are at the south edge, upstream of SOUTHL5 A and B, which pass.

---

## Checked and found fine

So nobody rechecks them.

- **The eastbound off-ramp at Glenmore & Macleod:** three lanes (two left, one right) from 18 m east of 4A Street SW; the model has 119 m of three lanes from that street.
- **4A Street SW joins the eastbound ramp road** at a T, as in the model.
- **Both U-turn lanes round the bridge abutments exist** (`200345617` west, `200345609` east).
- **The lane wiring where the westbound ramp widens to three** matches the paint (finding 1).
- **Southland & 2 Street SE:** the median is open and there is a left bay eastbound, as in the model (`1551216211`, 51 m). The 291 cars an hour turning there are a demand question (reviews 13 and 22).
- **Southland & Horton / Southport:** the slip lanes in the photo are separate edges in the network (`251360616` and the Horton slip). Horton Road's three lanes match.
- **Heritage & Bonaventure / Flint, Southland & Bonaventure, 58 Ave & Centre St:** at overview scale (15 cm a pixel) the number of approach lanes and the bays agree with the model. I could not count through lanes on Southland east of Bonaventure with confidence.
- **Signal or no signal.** At every place I viewed, the model has a signal where the photo shows signal heads and none where it does not (38A Ave, 2 Street SE).
- **Speeds** at every junction above are the tagged or City values review 23 listed.

## The five most valuable next actions

1. **Lengthen the westbound ramp's room at Glenmore & Macleod** (finding 1): three lanes on `464635546#1`, and 30 m more of two lanes. One network arm on seeds 6–10, then one jammed helper build. It is the same queue the `spui` arm is aimed at, from the other side.
2. **Read the `spui` runs for the kerb lanes and for MACLEOD13A N** (2a), and if the arm is adopted, draw the two kerb-lane paths apart.
3. **Screen `noloop` on paper for BLACKF3 B, `200345609` and the on-ramp's two feeds** before its score is read (2b).
4. **Add the 58 Ave and Heritage Drive crossings as fixed-time signals** (finding 3), then 61 Ave and review 14's 39 Ave SE.
5. **Remove the left out of 38A Ave SE** with the 39 Ave SE work (finding 5), and give the helper the two empty legs (finding 6).

## Not checked

- **Nothing was simulated.** Every "expect" is arithmetic from the plan, the photo, green times and one seed's car records.
- **The r29 arms' own files and runs.** They are not on main or a branch.
- **Lengths** are from pictures at 6 to 15 cm a pixel, read by eye against the picture's scale: about ± 10 m. Where the westbound ramp goes from one lane to two is ± 20 m.
- **Train frequency and gate time.** 7 minutes is the City's 2025 peak notice; 40 s is my assumption. Whether the LRT signals give trains priority at the nearby road signals is unknown.
- **Signs.** Turn bans at 38A Ave cannot be read from above.
- **Not viewed at all:** Macleod at 46 Ave (margin only), 86 Ave / Hull and 94 Ave; Elbow Drive at 47, 55 and 58 Ave; 5 Street SW and its Glenmore ramp pair; 58 Ave at 1A, 2, 3 and 4 Street; 61 Ave at 1A and 3 Street; Fairmount at Farrell, Flint and 90 Ave; Heritage at Haddon, 77 and 79 Ave; Bonaventure at 86, 90, 94 and 99 Ave; Southland at Haddon, 5 Street SE and Acadia. Apart from Macleod at 46, 86 and 94 Ave, each takes in under 2,300 cars an hour, and review 23 found their tags and waits ordinary.
- **Lane-level and per-car figures are seed 6 only.**
- I read reviews 1 to 29 by search, not end to end. A finding here may repeat a passage my searches missed.
- The scripts and pictures for this review are in the session scratch folder `r33` (a temp folder; copy them if they should be kept).

## Sources

- City of Calgary `CurrentOrthophoto` image service (photography July and August 2025)
- [CTrain service information, Calgary Transit](https://www.calgarytransit.com/content/transit/en/home/service-updates/ctrain-service.html)
- [Safety gets a boost at 58th Avenue SE crossing, Calgary Transit](https://transit-prd.calgary.ca/news/58-Ave-SE-crossing.html)
- [Glenmore Trail, Wikipedia](https://en.wikipedia.org/wiki/Glenmore_Trail)
