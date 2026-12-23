# Aerial check 5c: three heavy rights onto Blackfoot and the 71 Ave stop line

Dec 23, branch `review-5c`. Read-only check; no SUMO runs, no network changes.

- **Imagery:** City of Calgary `pub_Orthophotos/CurrentOrthophoto` ImageServer (2025, 7.5 cm), 6 `exportImage` requests of about 270 m each, read at full resolution (9 cm per pixel).
- **Network compared:** `sim/macleod/macleod.net.xml` as rebuilt on Dec 22 at 23:52 (pass 5, with `AERIAL_LANES`). It was rebuilt while this check ran; everything below is against the rebuilt file.
- Lane lists run from the kerb lane (SUMO lane 0) to the median. Lengths are measured off the photo, good to a few metres.
- **Painted arrows:** the photo shows arrows clearly where they exist (71 Ave, Blackfoot NB at 58 Ave). The 58 Ave EB, Manhattan EB and Blackfoot SB approaches have none painted, so their lane uses below are read from islands, solid lines and bays.

## Summary

| # | Place | On the ground | Network now | Verdict |
|---|---|---|---|---|
| 1 | 58 Ave EB at Blackfoot | Stop line: 2 through lanes. Rights leave on an island slip with its own lane on Blackfoot SB. Lefts on the 2-lane roadway | `460544403#0` is 3 lanes `rs\|s\|s`; slip `254240237` is right | One through lane too many at the stop line, plus a phantom signal right |
| 2 | Manhattan EB at Blackfoot | Stop line: `l`, `s`, `s` (3 lanes, about 60 m long). Rights leave on an island slip into an 85 m merge lane | `460544424#0` is 4 lanes `r\|s\|s\|l` but 7 m long, fed by one lane for 91 m | The single feeding lane is the real fault |
| 3 | 71 Ave WB at Blackfoot | 2 lanes for about 80 m: left (arrows) and right. No slip, no island; the right joins the Blackfoot NB kerb lane | Signal approach `-202727239` is 1 lane, 0.2 m, left and right shared | Rights are stuck behind lefts; needs 2 lanes |
| 4 | Blackfoot SB stop line at 71 Ave | 4 lanes: `s`, `s`, `s`, `l`. No arrows painted. OSM's 4 is right | `495775866` is 5 lanes, 4 of them through, the left shared | One through lane too many, and the left should be on its own |

## 1. 58 Ave SE eastbound at Blackfoot (right turn 891/h)

**Photo** (51.0013, -114.0491):
- West of the island nose, 58 Ave EB is 5 lanes: kerb lane, 2 through lanes, 2 left lanes. The 2 left lanes sit north of a raised island and have their own stop bar.
- The kerb lane is continuous for more than 100 m and is trapped into the slip. Its lane line ends about 20 m before the stop bar, where the slip peels off behind a raised corner island.
- **At the stop bar there are exactly 2 lanes, both through** (about 3.8 m each), between the left-turn island and the corner island. No right turn is possible at the signal.
- **Slip:** one lane, about 6 m wide, with a crosswalk and no stop bar. A solid white line separates it from Blackfoot SB for about 45 m past the island. **It has its own receiving lane:** Blackfoot SB is 3 lanes at the intersection and 4 lanes south of it, and the slip lane is the fourth. No yield to Blackfoot traffic. (The lane line between the slip lane and the next lane is missing for about 60 m after the solid line; 4 marked lanes follow.)

**Network:**
- `1338653386` (5 lanes) → `1338653385` (3 lanes: lane 0 to slip `254240237`, lanes 1–2 on) and `496322298#0` (2 left lanes). Matches the photo.
- Slip `254240237` (1 lane, 79 m) → `453229261` lane 0, with `460544400#0` lanes 0–2 → `453229261` lanes 1–3. Own lane, no yield. Matches the photo.
- **`460544403#0` is 3 lanes `rs|s|s`** (lane 0 → `460544400#0` right and `460544408#0` through). OSM tags it `lanes=2`. The log lists this approach as an ambiguous reading; the photo is not ambiguous at the stop bar.

**Suggested fix:**
- `AERIAL_LANES`: `460544403#0` → 2 lanes `s|s` (lane 0 → `460544408#0`:0, lane 1 → `460544408#0`:1). Delete `460544403#0` → `460544400#0`.
- `1338653385` → `460544403#0`: lane 1 → 0, lane 2 → 1. Lane 0 stays slip-only.
- If any count or signal phase is keyed on the right turn from `460544403#0`, point it at `254240237`.
- Optional: slip speed is 16.7 m/s (60 km/h) on a curve of about 30 m radius; about 9 m/s is realistic.

**Confidence:** high on the lanes, the island and the slip's own lane. Medium that there is no yield sign (signs are not readable; the solid line and added lane say free flow).

## 2. Manhattan Rd SE eastbound at Blackfoot (right turn 732/h)

**Photo** (51.0112, -114.0490):
- Manhattan Rd EB is 2 lanes from Manilla Rd. About 85 m before the stop bar a kerb lane is added, and the median narrows to open a left lane, full width for the last 60 m or so.
- **At the stop bar there are 3 lanes: left (behind a solid line), through, through.** 46 Ave on the far side has 2 receiving lanes. The WB approach mirrors this.
- The kerb lane leaves about 16–20 m before the stop bar onto a **slip behind a raised corner island**, with a crosswalk and no stop bar.
- **Slip receiving lane:** a solid line for about 22 m, then the slip lane runs beside Blackfoot's 3 SB lanes as a fourth lane, full width for about 85 m, and tapers to nothing by about 130 m (before the rail crossing at 51.0095). So it is a merge lane, not a continuous lane.

**Network:**
- Slip `251569760` → `460544407#0-AddedOnRampEdge` lane 0, which ends after 84 m. **This matches the photo well; leave it.**
- `460544424#0` is 4 lanes `r|s|s|l` but only **7 m long**. It is fed by `251569763-AddedOffRampEdge` (91 m, 2 lanes): lane 0 → slip, **lane 1 → everything else**. Upstream `251569763` is 1 lane (4 m), and on `198384141#14` only lane 0 goes straight on (lane 1 is left-only to Manilla Rd).
- So lefts and both through lanes share one lane for 91 m where the road has 3, and one left-turner blocks the approach.
- Lane 0 of `460544424#0` is a right turn at the signal that the island makes impossible. It duplicates the slip.

**Suggested fix:**
- `251569763-AddedOffRampEdge` → 4 lanes: lane 0 → `251569760` (slip), lanes 1, 2 → through lanes of `460544424#0`, lane 3 → its left lane. (This gives the left lane 91 m against about 60 m plus taper on the ground; close enough.)
- `251569763` → 2 lanes; `198384141#14` lane 1 → also straight on, so 2 lanes carry through.
- `460544424#0` → 3 lanes `s|s|l`; delete its right to `460544421#0` and let the slip carry every right. As at 58 Ave, re-point anything keyed on that right turn to `251569760`.

**Confidence:** high on the lane count, the island slip and the merge-lane length. Medium on `l|s|s` as the lane uses (no arrows; read from the solid line, the bay and the 2 receiving lanes).

## 3. 71 Ave SE westbound at Blackfoot (right turn 452/h)

**Photo** (50.9884, -114.0532):
- 71 Ave is two-way with a yellow centre line. The WB half is about 7.3 m wide: **2 lanes, the inner one marked with 2 left arrows over about 80 m**, the kerb lane unmarked.
- **No slip lane and no island.** The right turn is a plain corner of about 15 m radius into Blackfoot NB, which has 3 lanes and **no added lane**. Right-turners use the signal (or turn on red) and yield to NB through traffic.
- The frontage road ("Blackfoot Trail SE", `23224161#0`) meets 71 Ave about 25 m east of Blackfoot. A box with a painted X lies across its mouth, in line with the left lane. Read here as a keep-clear box, not an island.

**Network:**
- `-1558039028#1` (42 m) and `-1558039028#0` (21 m) are 2 lanes, but on `#0` **lane 1 goes only to the frontage road** and lane 0 carries everything for Blackfoot.
- The signal approach itself is `-202727239`: **1 lane, 0.2 m long**, right → `202727230#0`:0 and left → `202727241`:1, 2. One left-turner waiting for green stops every right-turner.
- OSM agrees with the photo: ways `1558039028` and `202727239` carry `turn:lanes:backward=left|right`. Way `202727239` has no `lanes` tag, so it was built with 1.

**Suggested fix:**
- `-202727239` → 2 lanes: lane 0 right → `202727230#0`:0; lane 1 left → `202727241`.
- `-1558039028#0`: lane 0 → `-202727239`:0; lane 1 → `-202727239`:1 and, as now, `23224161#0`.
- Add the approach to `AERIAL_LANES` as `r|l`. `approaches.csv` line 88 then reads 2 lanes.

**Confidence:** high on 2 lanes, no slip and no added lane on Blackfoot NB. Medium-high that the arrow lane continues to Blackfoot (the box could be read as an island; the 80 m length, the second arrow and the OSM tags on `202727239` say it continues).

## 4. Blackfoot SB stop line at 71 Ave (edge `495775866`)

**Photo** (stop bar at 50.9884, -114.0537):
- **4 lanes at the stop bar: 3 through lanes (3.6 m each) and 1 left lane (3.5 m)** behind a solid line about 100 m long. **No arrows painted on any lane.** OSM's `left|none|none|none` is right.
- Right of the kerb through lane there is a strip 1.2 m wide behind a dashed line. It is the tail of the Glenmore ramp's merge lane, not a lane.
- That merge lane, north to south: separated from the 3 Blackfoot lanes by solid lines from the gore (50.9916) to about 50.9905; an open fourth lane, 3.7–4.5 m wide, to about 50.9899; then the kerb closes in: 3.7 m wide at 160 m from the stop bar, 2.5 m at 115 m, 2.2 m at 70 m, 1.2 m at the bar.
- The median narrows over the same stretch to open the left lane, full width from about 100 m out.

**Network:**
- `495775866` (2.4 m): 5 lanes, set in `lanes.edg.xml` to match the piece upstream. Lanes 0–3 through and lane 4 through plus left, into 3 receiving lanes.
- `495775864` (133 m): 5 lanes, OSM `left|none|none|none|merge_to_left`. The tag is fair, but the merge lane is only usable for the first 30–40 m of this piece.
- `202727240` (23 m): 4 lanes, lane 0 (the ramp lane) ends.

**Suggested fix:**
- `495775866` → 4 lanes: lanes 0, 1, 2 → `202727241`:0, 1, 2; lane 3 → `202727239` (left only). Drop its `numLanes="5"` line and the five connections in `lanes.con.xml`.
- `495775864` → 4 lanes `s|s|s|l` for most of its length. Best: a netconvert split, `<edge id="495775864"><split pos="40" lanes="1 2 3 4"/></edge>`, so the merge lane ends 40 m in, as on the ground. Simple version: 4 lanes throughout, with the ramp lane ending on `202727240` as now (merge room 23 m against about 60 m real, so watch the ramp).
- Do not keep 5 lanes with the kerb lane ending at the stop line: that stores about 12 vehicles in a lane that isn't there.

**Confidence:** high on 4 lanes at the stop bar, 3 through plus 1 left, and no arrows. Medium on exactly where the merge lane stops being usable (between 160 m and 115 m from the bar).

## Not checked

- Signs (yield, no-turn-on-red) and signal heads: not readable from above.
- 58 Ave WB, Manhattan WB and the Blackfoot approaches at these signals, other than as noted.
- One thing seen in passing: Blackfoot SB at the next signal south of Manhattan (`460544407#0`, 51.0061) shows 3 mid-block lanes, a kerb lane added about 100 m out, and no median bay. The network has `rs|s|s|l` there. Worth a look when that signal is next reviewed.
