# Independent review 35 of the Macleod model: are the public pages correct, and what changed on main since review 34

Written against main at `0f11d86` (r29 and `r30_wbramp` logged; the adopted model is still `r28_lead`, the 42 Ave westbound left arrow). Two more commits landed while I worked (`21c1504`, the `r30_reroute` log entry, and `6a4fce8`, a change to `rebuild.py`). I read both; section 1 is about the first.

## What I had, and what I did

- **Nothing was simulated and nothing was built.** No SUMO, netconvert or duarouter was started. I read finished run folders, the frozen networks and route files, the committed code and the published files.
- **Pages:** the count and crash map at the site's root ("the viewer"), the progress page with the jam map, the entrances map and the chart of misses, the drive-it page and the driver sheet, with their data files.
- **The live site.** I fetched all 12 published files from the public address and compared them byte for byte with main. They are the same. Every outside link was fetched for its status.
- **Runs, read-only:** the five seeds of `r28_lead` (what the pages show), `r28_base`, all four r29 arms, `r30_wbramp` and `r30_reroute`.
- **My own scripts:**
  - a scorer that repeats the hour, the formula and the rules. It matches `results.csv` on eight arms;
  - the jam map's numbers recomputed from `r28_lead_s6` with the map's own code, then every "standing queue" piece checked against its own speed;
  - each drive-it trip checked against the run's trip records;
  - the viewer's box and hourly figures checked against the model's network and count targets;
  - the base and `wbramp` networks compared edge by edge on the ramp;
  - the `r30_reroute` route file compared car by car with main's.
- **Browser:** each page served from a local web server and loaded in one headless Edge at 390 × 844 (touch) and 1280 × 800. Console, network and layout were read through the debugging port. Things were tapped: the time slider, a coloured cell, the zoom button, the crash tab, the pause button, an answer button and all ten trip cards. The server and the browser were stopped by process id afterwards.
- **Earlier reviews:** 30, 32, 33 and 34 in full; 31's summary and its section on the pages; 21 and 26 by heading; all of 2 to 34 searched for each finding below. Where something was seen before, the review is named.

## Summary, ranked

| # | Finding | Where | Size |
|---|---|---|---|
| 1 | **The `r30_reroute` log entry has the direction wrong, and the arm that ran is not the one review 34 asked for.** The loop cars leave Glenmore westbound and rejoin it **westbound**; they are through trips, not U-turns. The arm kept their last edge (a cut-off collector) and took a shortest path to it: 72 cars an hour now leave Blackfoot at 42 Ave and drive down Macleod, 59 leave Glenmore at Centre Street. None stays on the mainline, so GLENMORE7 B could not move | `plan/calibration-log.md` (`21c1504`), the demand helper's next task | The mainline arm is still untested. On paper it is +131 cars at GLENMORE7 B (GEH 4.6 → 2.4) with no loss at GLENMORE8 B |
| 2 | **The viewer still lights only the first download box.** 13 of the model's 37 counted road sections are drawn grey under "Rest of Calgary · coming soon": all of Elbow Drive, four Blackfoot sections, Sifton and more. It says "51 signals on the corridor"; the model has 74 signal plans. Its cars-per-hour figure uses one Macleod day shape for every road and is 15 to 18% under the model's own targets on Blackfoot and Heritage | Viewer | Third review to find it (21, 26). The model is three times the box now |
| 3 | **The progress page links to a write-up that describes a model seven adoptions old.** "Write-up of the patterns" opens `plan/site-patterns.md`: "current best model (`r17_len`)", 37 of 73 matching, 36 misses of which 2 over, 1,300 cars waiting at Elbow. The page beside the link says 49, 24, none over, 953 | Progress page, the public repository | New. `plan/site_table.csv`, `plan/site_causes.png` and three lines of the README are stale too |
| 4 | **The pages show the adopted model and every number checked is right.** Stamps, scores, jam-map lengths, badges, dots and all nine driven trips match `r28_lead` | All built pages | Nothing stale in the built pages. Section 4 |
| 5 | **`wbramp`: the default build is unchanged, and the arm built what review 33 drew, plus 8 m.** The switch is one additive block. But a failed patch only prints a line, and the switch name and the lock do not record which arm was on | `build_network.py`, `rebuild.py` | No regression found. Three small guards. Section 5 |
| 6 | Smaller things: the triangle key on the PNG says "quarter-hour" on half-hour panels; two numbers for the same Elbow queue (953 and 957); one trip label reads as a turn onto Glenmore; the headline is 67% on seeds 6–10 and 66% on seeds 1–5; `favicon.ico` still fails | All | Section 6 |

**What is right** (so nobody rechecks it):
- **The live site equals main.** All 12 files are identical.
- **No private detail.** No tracked file holds a local path, a user folder or an email address of a person (the one address in the repository is the City's access and privacy office). The pictures carry no metadata beyond the drawing library's name. Committed SUMO files hold relative paths only.
- **No broken link.** Every link and data file answers, on the site and off it, except `favicon.ico`. The repository is public, so the two GitHub links open for anyone.
- **No console error or exception on any page, phone or desktop.** No sideways scroll at 390. The pause button, the answer buttons, the slider, the crash tab and all ten trip cards work.
- **The r29 and `r30_wbramp` log entries are right.** Every score, per-seed difference, not-in count and edge figure in them matches my recount (section 5c).
- **The lock holds.** `rebuild.py --check` passes on main's built files: network `18c0e082f6c6`, routes `0584414be213`, signals `f18d5ab416eb`.
- **The jam map's "standing queue" is real now.** All 2.16 km in the last frame and all 1.15 km at 3:30–3:45 are pieces whose own speed is under 30% of the limit. Review 30's artefact (a side link painting Macleod dark red) is gone.

---

## 1. `r30_reroute`: the log's reason is wrong, and the mainline arm has not been run

### 1a. What the log says

The entry added in `21c1504` reads: the 16 flows "come off Glenmore westbound, go south on Macleod, and join the **eastbound** on-ramp (`314490064#0`) back the way they came. That's a U-turn … There is no 'mainline' route for them."

### 1b. What the network says

| Edge | Runs | From → to (longitude) |
|---|---|---|
| `314490064#0` | west | at −114.0719, feeding `912994007` |
| `912994007`, `1551614709` | west | −114.0720 → −114.0732 |
| `53655597` (every loop car's last edge) | west | −114.0774 → −114.0826, on the north side of Glenmore, ending at the map's west edge |

- So the fitted route is: off Glenmore **westbound**, across Macleod, and back onto the **westbound** side. Reviews 32 and 34 both described it that way.
- These are westbound through trips that use the ramps in place of the bridge. They are not U-turns.
- `53655597` is the cut end of the westbound collector (review 17). It can only be reached through the interchange. That is why a shortest path to the same last edge finds no mainline route.

### 1c. What the arm did

I compared the route file the arm ran (`6853e16450b3`) with main's, car by car. 589 cars differ, all of them loop cars; first and last edges are the same for every one. For the 131 that leave between 4 and 5 pm:

| From | Cars | New path | Signals passed |
|---|---|---|---|
| Blackfoot north entrance | 72 | off Blackfoot at 42 Ave, west on 42 Ave, **left at Macleod & 42 Ave**, 1.9 km south on Macleod, left onto the westbound ramp | 11 (was 8) |
| Glenmore east entrance | 34 | off Glenmore at Centre Street, 61 Ave SW, Macleod southbound, left onto the westbound ramp | 6 (was 4) |
| 58 Ave stub | 25 | the same Centre Street path | 7 (was 5) |

- **No car goes through GLENMORE7 B.** Its target was "moves toward its count". It could not move.
- GLENMORE8 B loses all 131 on paper, as in `noloop`. BLACKF3 B, 4 B and 5 B lose 72 each on paper.
- **72 cars an hour are added to the westbound left at Macleod & 42 Ave**, the arrow adopted in r28. Its plan goes from 403 to 475. Review 32 measured that arrow full at about 393. In the runs the piece feeding it gained 4 cars (439 → 443), and not-in rose by 40. The cars did not arrive.
- The Centre Street path is a second "leave and rejoin" trip, one exit earlier. The log says "via Fairmount and 42 Ave"; no car uses Fairmount.

So the arm swapped one false path for three others. Its score (65.2%, per seed −1, 0, 0, −1 and −2 sites) says nothing about review 34's idea.

### 1d. The arm review 34 asked for

"The same 12 flows, with everything after `48238002` replaced by the mainline to the west edge (through GLENMORE7 B)." That changes the **last edge**.
- `48238002` feeds `1389218070` lane for lane, and `1389218070` is GLENMORE7 B's own edge. The path exists.
- On arithmetic: GLENMORE7 B 3,315 → about 3,446 against 3,587 (GEH 4.6 → 2.4). GLENMORE8 B and the Blackfoot sites keep their cars. The ramp left falls to about 600.

### 1e. The flow and car counts

- The fitted demand file has 16 flows and 626 cars over the missing link `458089290#0` → `314490064#0`. The log's figures are those.
- Main's route file has 589 loop cars (review 34's figure). Repair sent the other 37 another way.

### Fix

1. **Correct the log entry:** westbound, not eastbound; through trips on a false path, not U-turns; the paths taken were 42 Ave and Macleod, and Centre Street and 61 Ave.
2. **Tell the demand helper the corrected reason.** "No off-ramp to opposite on-ramp trips" does not describe these flows and will not catch them. The rule is: no route leaves and rejoins the same road in the same direction at one interchange.
3. **Run the mainline arm:** end the flows on the Glenmore mainline's west edge. One route file, seeds 1–5 against `r29_base`.
4. **Screen any rerouted file on paper before it runs:** cars added per signal movement against that movement's served flow. The 42 Ave left would have shown at once.

**Verify:** no car with `458089290#0` and `217179248`; none of the changed cars on `198384138#0` or Centre Street; GLENMORE7 B at 3,400 to 3,480.

---

## 2. The viewer still shows the first download box

### 2a. What is lit

- The page lights a road if any point of it is inside a box: longitude −114.079 to −114.052, latitude 50.963 to 51.016. That is `CORRIDOR_BBOX`, the first download box.
- The model's network now runs from −114.095 to −114.040 and from 50.959 to 51.023.

| | Viewer | Model |
|---|---|---|
| Counted road sections lit | 24 of the model's 37 | 37 |
| Count sites inside the box | 40 of 73 | 73 |
| Signals | "51 signals on the corridor" | 74 signal plans (80 signal nodes, 55 inside the box) |
| Title | "Calgary › Macleod Trail" | "Macleod Trail, Blackfoot, Glenmore, Elbow and Heritage" |

- **Drawn grey, under "Rest of Calgary · coming soon":** ELBOW3, 4, 5 and 6 (all of Elbow Drive), BLACKF2A, 3, 4 and 8, SIFTON1, HERITAGE5, SOUTHL8, 58AVS3 and MACLEOD12.
- The page's own button, "The traffic model →", leads to a model that simulates every one of them.
- Reviews 21 and 26 found the same 13. Nothing has changed in the box.

### 2b. The hourly figure

- The slider label reads "Counted cars per hour on each road". The figure is the daily count times one day shape, the mean of two 2019 Macleod stations. For 4 to 5 pm that is 7.95% of the day on every road.
- The model's targets use each road's own hourly shares. For the 36 two-way sections, viewer against model target at 4–5 pm:

| Section | Viewer | Model target | Difference |
|---|---|---|---|
| Heritage 2 to 5 | 1,431 to 1,749 | 1,746 to 2,134 | −18% |
| Blackfoot 2A to 5 | 2,703 to 4,611 | 3,196 to 5,452 | −15% |
| Glenmore 7 and 10 | 7,632, 9,619 | 7,632, 9,620 | 0 |
| Macleod 15 (the "busiest section" tile) | 4,611 | 4,491 | +3% |
| Glenmore 8 | 11,607 | 10,891 | +7% |
| Macleod 16 | 4,213 | 3,800 | +11% |

- Median −9.5%; four sections are more than 15% off. The footer does say how the figure is made. The label above the slider does not.

### 2c. What works

- It opens at 4:30 pm (review 30 asked). The slider runs 12:00 am to 11:45 pm and the tile follows it: 4,505, 4,626, 4,684 and 4,628 through the model's hour.
- The fetch dates show ("fetched Dec 22, 2026"; the crash feed "Dec 22, 2021 to Dec 22, 2026").
- The "coming soon" label is clear of the zoom buttons at 390 now.
- Tapping a coloured cell zooms to the corridor, and roads and signals draw.

### 2d. On a phone

- The page opens on all of Calgary with 11 small coloured cells. **Three taps on "+" land on another part of the city with nothing lit**, because the button zooms to the middle of the map, half of which is under the sheet. The hint says "tap the coloured cells, or zoom in".
- On desktop the lit cells are about 12 px each in a 1280 px window.

### Fix

1. Light every road with a model count site (or every road inside the network's own bounds, read from the built network), and count the model's signals for the tile.
2. Change the title to match the model page, or to "South Calgary".
3. Use the count sites' own hourly targets where a road has them; say "estimated from the daily count" in the label for the rest.
4. Open zoomed to the lit area, on phone and desktop.

**Verify:** all 37 sections coloured; the signal tile reads 74 or says what it counts; Blackfoot 5 reads about 5,450 at 4–5 pm.

---

## 3. The page links to a write-up of an old model

- Under the chart of misses: "Write-up of the patterns" → `plan/site-patterns.md` on GitHub. The repository is public and the link opens.

| | The linked write-up | The page beside the link |
|---|---|---|
| Model | "the current best model (`r17_len`)", Dec 23 morning | `r28_lead` |
| Sites matching | 37 of 73 | 49 on the mean; 48 in every run |
| Misses | 36, of which 2 over the count | 24, none over |
| Held at an entrance | 11 sites; about 1,300 cars at Elbow Drive | 6 sites; 953 |
| Lost in a queue | 6 sites, "most on Southland" | 1, on Macleod |

- The chart in the write-up (`plan/site_causes.png`) is the old one; the page's own chart is current.
- `plan/site_table.csv` is not the `r28_lead` table either.
- **The README** (the repository's front page):
  - "Turning-movement counts … are used to time the signals." Review 31 found this false on the page, and the page was corrected in `b1d13ae`. The README still says it.
  - "First draft … Delay, A–F grades and the 'What if' panel come after calibration" and "42 Av S to Southland Dr": the area and the state are both out of date.
  - It has no link to the published pages, and the repository has no homepage set.
- `plan/build-plan.md` still gives a target of 85% and scores 5–6 pm.

### Fix

1. Have `site_table.py` (or the page build) write the write-up's numbers and copy the chart and table into `plan/`, in the same step that builds the page. Or drop the link until it does.
2. Add the write-up to what the build checks: stop if its model name is not the page's.
3. README: the two page addresses at the top, the corrected sentence about signals, and one line on where the model stands.

---

## 4. The built pages against the adopted model

### 4a. Which run

- All three built pages say "from run r28_lead_s6", network `18c0e082f6c6`, routes `0584414be213`. That is the adopted model: r29 and r30 adopted nothing, and the lock is unchanged.
- The pages have no entry for r29 or r30. That is right for "one point per adopted change".

### 4b. Numbers

| On the page | Page | My recount |
|---|---|---|
| GEH<5, mean of 5 runs, and range | 67% (66–67) | 66.6% (65.8–67.1); 48, 48, 49, 49, 49 sites |
| GEH<10 | 77% | 76.7% |
| Pass in every run | 48 | 48 |
| Count dots, this run | 48, 8, 17 | 48, 8, 17 |
| Misses on the mean, of which over | 24, none | 24, 0 |
| Chart of misses | 49 pass; 17, 6 and 1 by cause; 8 on Blackfoot | the same, from the site table |
| Standing queue, last frame and 3:30–3:45 | 2.2 km, 1.1 km | 2.16, 1.15 |
| PNG header, half-hours | 1.4 km, 1.0 km | 1.42, 0.99 |
| Waiting outside at each frame's end | 106 … 1,424 | 106, 258, 399, 607, 816, 1,022, 1,228, 1,424 |
| Driving over 20 minutes at 5:00 | 280 | 280 |
| Cars moved on, of which drawn | 80 stood too long (98 with crashes) | 80 and 98 |
| Waiting at Elbow, of all | 953 of 1,424 | 953 and 1,424 |
| Entrances map | 20,635 an hour at the edge, 11,203 inside | 31,838 leave 4–5 pm; 65% at the edge ("about two-thirds") |
| "Counters jump by about 800" on Blackfoot southbound | | 1,972 → 2,820 |
| Drive-it header | 1,190 sampled, 1,113 arrived, 77 driving, 25 waited over 5 min | the same |
| Nine driven trips: leave, arrive, time on the road, time stood still | | equal to the trip records, to the second |

Nothing on the built pages is stale.

### 4c. Labels, legends, units and times

- Frames are the run's own quarter-hours, 3:00 to 5:00 pm. The dots are on the last four frames only, and the key says so.
- The legend's four classes are what the code draws. The delay rule for the last 150 m is explained in plain words.
- The triangle key matches the GIF: 3 or more cars in a quarter-hour, crashes left out.
- Clock times on the drive-it cards are right (a trip that left at 56,076 s reads "3:34").

### 4d. What the pages say the model does

Plain and fair, where I checked:
- waiting cars are called a fault of the model, not a real queue, on all three pages;
- the score's ceiling and the two rulers (old counts, today's counts) are explained;
- the two sentences review 31 flagged are corrected;
- the driver sheet marks each assumption as matching, unknown or probably not.

### 4e. Front end, measured

| | Viewer | Progress | Drive-it | Driver sheet |
|---|---|---|---|---|
| Console errors or exceptions | 0 | 0 | 0 | 0 |
| Failed requests from the site | `favicon.ico` | none | none | none |
| Sideways scroll at 390 | none | none | none | none |
| Tapped | slider, cell, "+", crash tab | pause, play, answer button | all 10 cards | – |
| Result | times and tiles change; the cell zooms in | a frame is held and released; the answer is saved | each card selects and draws its trip | – |
| Desktop, 1280 × 800 | loads; lit area very small | one column, no overflow | sheet beside the map | – |

---

## 5. Main since review 34

### 5a. Is the default build unchanged? Yes

- `58976c2` adds one block to `build_network.py`, all of it inside `if "wbramp" in ARMS`. With the switch off, no table changes.
- Main's built network, routes and signals hash to the lock. That network file was written after the switch existed.
- I did not rebuild from the committed code (no netconvert was run).

### 5b. Did the arm build what review 33 drew? Yes, plus 8 m

Base network `18c0e082f6c6` against the arm's `a77fec19351d`:

| Piece | Base | `wbramp` |
|---|---|---|
| `40253559` | 1 lane, 74 m | 1 lane, 44 m |
| `40253559_e` (new) | – | 2 lanes, 30 m |
| `464635546#0` | 2 lanes, 49.5 m | 2 lanes, **57.4 m** |
| `464635546#1` | 2 lanes, 22 m | 3 lanes, 22 m |
| `464635545` | 3 lanes, 58.7 m | 3 lanes, 58.7 m |

- The wiring is review 33's: kerb lane → lanes 0 and 1, inner lane → lane 2, then lane for lane. The side road joins lane 0.
- `464635546#0` grew by 7.9 m because the wider `#1` reshaped the node between them. So the arm adds about 38 m of two-lane room, not 30. That is inside the photo's band (175 to 200 m, ± 20), at its top.
- The rest of the network is the same: one more edge, one more node, 74 signals.

### 5c. The log entries against the runs

- **r29:** every figure matches. "WB left 647 → 658" is the stop-line piece `464635539`; review 34's 640 is the next piece. "Ramp-left wait 1.4 → 1.0 veh-h" is that same piece. The larger effect, 16.7 → 4.0 veh-h on the eastbound ramp approach, is not in the row.
- **`r30_wbramp`:** 67.1% (65.8–68.5); per seed +1, 0, 0, +2 and 0 sites; not-in +17. Waiting on `464635546#0` 2,049 → 19 s and on `40253559` 889 → 0 s; speed 39 → 46 km/h. All as logged.
- Two things the entry leaves out:
  - **The queue moved; it did not shrink much.** Waiting on the whole ramp, gore to stop line, is 41,650 s in the base and 36,710 s in the arm (11.6 → 10.2 veh-h, −12%). The three-lane piece `464635545` is unchanged at 30,500 s.
  - **`spui` clears the same pieces, and more.** In `r29_spui`, waiting is 0 s on `40253559`, 0 s on `464635546#0` and 1 s on `#1`, and it halves on `464635545` (30,500 → 14,500 s). On main's demand the two arms overlap almost fully.
- One of the three targets set before the run (the right-turners' time from `40253559` to `40253562`) is reported as a flow, 662 an hour, not as a time.

### 5d. Three small guards

1. **A failed patch only prints.** If a split is skipped (the piece is shorter than the split plus 10 m), nothing is printed at all; the length patch then shortens the unsplit piece, and the lane and wiring patches print a "!" line and the build goes on. Here it worked. With an arm switched on, stop on any "!" line and on a skipped split.
2. **The lock does not record the switch.** `REVIEW23_ARMS` left set in a shell, with `--update-lock`, would pin an arm as the model without a trace. Write the arms into the lock and refuse `--update-lock` while any is set.
3. **The name.** `REVIEW23_ARMS=wbramp` is a review 33 arm, and the comment above the switch lists three older ones.

### 5e. The newest commit (`6a4fce8`), read but not reviewed in depth

- `rebuild.py` now fills a one-edge gap in a route before repair, and measures the repair share against the cleaned source. That is what a split like `40253559_e` needs.
- It fills **any** gap that exactly one edge bridges, not only gaps made by a split. A removed turn with a one-edge way round would be filled the same way, and no longer counted as a repair.
- The commit message says the 21.8% repair share becomes "an honest figure". The lock on main still holds 0.2178, and the stop at 25% now measures a smaller quantity than it did.

### Fix

- Test `wbramp` and `spui` together on the jammed helper build before adopting both. On main's demand either one clears the ramp's upstream pieces.
- Limit the gap fill to edges named in `AERIAL_SPLITS`, print the filled count, and rewrite the lock's share with the new measure.

---

## 6. Smaller things

### Jam map

- **The PNG's triangle key says "in that quarter-hour".** The PNG's panels are half-hours, and its triangles count 3 or more cars in the half-hour (5 or 6 at most places). The key text is shared with the GIF. Say "in that frame's time".
- **953 and 957.** The text and the entrances map say 953 waiting at Elbow Drive. The jam map's badge says 957, because it adds 4 from an entrance within 400 m. Review 30 saw the same pair (940 and 942).
- The line under the picture and the PNG header give 1.1 km and 1.0 km for "then". One is a quarter-hour, the other a half-hour. Each is right for its own picture.

### Progress page

- **The headline is the upper of two readings.** The same model is 66.6% on seeds 6–10 (the page) and 66.3% on seeds 1–5 (`r29_base`). Over ten seeds it is 66.4%, which prints as 66%. The chart's last step reads 65 → 67; on matched seeds the arrow is +1.4 points both times. Review 34 asked for the ten-seed figure; `r29_base` now exists, so it costs nothing.
- **"What changed" is out of order** at one place: Dec 23, 9:02 am sits below 8:58 am.
- **The chart of misses** is 1,290 px wide and shown at 330 px on a phone. Its labels are about 4 px high until tapped.
- "8 of the 17 sites … are on Blackfoot, and 8 of those ask for fewer cars than were counted" reads as a subset. It is all 8 (and all 17).
- `favicon.ico` is still the only failed request (reviews 26 and 30).

### Drive-it

- **"Heritage → north on Macleod → Glenmore"** reads as a turn onto Glenmore. The trip shown drives north past Glenmore to the map's north edge (5.5 km). The rule is "reaches Glenmore or beyond". Say "past Glenmore".
- The big road labels crowd the trip on a phone. "Elbow Dr" sits on Macleod Trail at the opening zoom, and "Glenmore Tr" is covered by a stop dot.
- "on the road · free 5:31" still wraps to three lines at 390 (reviews 26 and 30).
- The unluckiest trip's note says "after 0 minutes waiting outside". Leave the clause out when the wait is zero.
- No sampled car was moved on in this run, so the dashed line in the key has nothing to show. Not wrong.

### Repository

- The repository is public. Commits carry the author's email address, as any public repository does. If that is not wanted, GitHub's no-reply address can be used for later commits.

---

## The brief's questions, in one place

| Question | Answer |
|---|---|
| Do the pages show the adopted model? | **Yes.** `r28_lead_s6`, network `18c0e082f6c6`, routes `0584414be213`. Every number checked matches (section 4) |
| Stale data? | **Not on the built pages.** Stale: the viewer's lit box (section 2), the linked write-up, `plan/site_table.csv` and the README (section 3) |
| Labels, legends, units, times | Right, except the PNG's "quarter-hour" triangle key, the viewer's "Counted cars per hour", and one trip label (sections 2b and 6) |
| Phone and desktop | Work at both sizes, with no error and no overflow. On a phone the viewer's "+" zooms away from the lit area |
| 404s | `favicon.ico` only |
| Plain and accurate about the model | Yes on the progress, drive-it and driver pages. The viewer says "coming soon" over roads the model has |
| Leaks | None in any tracked file |
| Regressions in `58976c2` and `0f11d86` | None. The default build is unchanged and the log entries match the runs (section 5) |
| The `wbramp` switch | Builds review 33's layout, plus 8 m. Three small guards (section 5d) |
| Anything newer | `21c1504` logs `r30_reroute` with the wrong direction and reason (section 1) |

## The five most valuable next actions

1. **Correct the `r30_reroute` entry and what was passed to the demand helper, and run the mainline arm** (end the loop flows on the Glenmore west edge). The arm that ran sent the cars down 42 Ave and Centre Street (section 1).
2. **Make the viewer cover the model's area:** all 37 sections lit, the model's signal count, a title that matches, and each counted road's own 4–5 pm figure (section 2).
3. **Regenerate or unlink the patterns write-up, and fix the README:** page links at the top, the signal-timing sentence, where the model stands (section 3).
4. **Before adopting `wbramp` with `spui`, run both on the jammed helper build.** On main's demand they clear the same queue. Add the three build guards (section 5).
5. **Small page fixes in one pass:** the PNG triangle key, one number for the Elbow queue, the "past Glenmore" label, the ten-seed headline, the favicon, and the viewer's opening zoom (section 6).

## Not checked

- **Nothing was simulated or built.** Every "expect" is arithmetic from plans, counts and finished runs.
- **A real phone.** Edge's phone emulation was used, with touch on. Dark mode was not re-run (review 30 did).
- **The jam map's rules were not re-derived.** I ran the map's own code on the run and checked its output piece by piece against each piece's own speed. Review 30 took the rules apart.
- **The count dots' places** (review 30's 13 dots). The code now puts each dot on its own drawn line; I did not measure them again.
- **The entrances map** beyond its totals and its three rings.
- **The crash layer** against the City's feed, and the viewer's volumes against a fresh download. The data are as fetched on Dec 22.
- **The driver sheet's settings** against the route file, beyond the start-lane counts review 31 confirmed.
- **Whether a rebuild from the committed code gives the locked network.** I checked the built files against the lock and read the diff.
- **The mainline arm's numbers.** I checked that the path exists, not that all 12 flows have a clear run to the west edge.
- **Why the 72 rerouted Blackfoot cars did not reach the 42 Ave left.** I read the plan and the served flow, not the queue.
- **`6a4fce8`** was read, not tested.
- **Per-car figures** (trips, cars moved on, waiting) are from seed 6 alone.
- Reviews 2 to 29 were searched, not read end to end. A finding here may repeat a passage my searches missed.
- The scripts and screenshots for this review are in the session scratch folder `r35` (a temp folder; copy them if they should be kept).
