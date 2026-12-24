# Independent review 30 of the Macleod model: are the public pages correct?

Written against main at `1cfaac5` (r26 `elbow49` adopted, 65% GEH<5; pages last built at `1867603`), while r28 was running. Review only: no SUMO was run, no simulation was started or stopped, and nothing in main's checkout was written.

## What I had, and what I did

- **Pages:** the four published pages, their pictures and data files, and the scripts that build them.
  - the count and crash map at the site's root (`docs/index.html` with `docs/data/`), "the viewer" below;
  - the progress page (`docs/model/index.html`), which holds the jam map (`jam_map.gif`, `jam_map.png`), the entrances map and the chart of misses;
  - the drive-it page (`docs/model/drive.html`) and the driver sheet (`docs/model/drivers.html`);
  - `jam_map.py`, `run_reader.py`, `run_facts.py` and `build_viewer.py` line by line; `drive_trips.py` (the trip analysis and the page script), `site_table.py` and `entrances_map.py` in part.
- **Runs, read-only:** the five seeds of `r26_elbow49` (what the pages are built from, and the adopted model), with seed 1's 15-minute edge data, trip records, FCD sample and log. The r28 seeds that had finished: all five of `r28_base` and seeds 6 to 9 of `r28_lead`.
- **Inputs:** the frozen network, route file and signal file the run used (`18c0e082f6c6`, `0584414be213`, `fab734d9eeeb`). All three match the committed lock.
- **Checks I ran, with my own scripts:**
  - rescored every seed from `ed.xml`;
  - rebuilt every jam-map frame's classes, badges, triangles and count dots with the map's own code, then split the "standing queue" length by which rule produced it;
  - checked each of the 73 count dots for place and direction;
  - checked each trip on the drive-it page against the FCD, the trip records and the log.
- **Browser:** every page served from a local threaded web server and loaded in headless Edge at 390 × 844 (touch) and 1280 × 800, light and dark, with console, network and layout read through the debugging port. This time things were tapped: the pause button, an answer button, all ten trip cards, the time slider and the crash tab.
- **Earlier work:** reviews 26, 27, 28 and 29 in full. Reviews 1 to 25 searched by topic (pages, jam map, legend, triangles, count dots, warm-up, seeds 6 to 10, favicon) and the passages read in place; I did not read those files end to end.

## Summary, ranked

| # | Finding | Page | Size |
|---|---|---|---|
| 1 | **Half of the jam map's "standing queue" comes from one rule, and a quarter of it from a rule that fires on almost nothing.** The fix for review 26 (never draw a stop line better than the queue behind it) takes any main-type piece behind the approach, however short and however few cars. A 0.2 m link that one car used paints 178 m of Macleod dark red while Macleod runs at 53% of the limit | Jam map, and the "2.2 km" line | 1.20 of the 2.24 km at 4:45–5:00; 0.49 of the 0.66 km at 3:00–3:15 |
| 2 | **The rebuild after r28 will stop, and where it does not stop it prints a wrong sentence.** Seed 1 is typed into `build_viewer.py` in five places; r28 runs are seeds 6 to 10. The "run by run" sentence pairs seed 6 with seed 1. The driver-sheet row is wrong if `bestneed` is adopted | All built pages | Section 3: nine things to do before the build |
| 3 | **The 65% holds on fresh seeds, and `42lead` is not up in every run on them.** `r28_base` on seeds 6 to 10 is 65.2% (64–66), 47 sites in every seed. `r28_lead` on seeds 6 to 9 is level, level, +2 sites, +1 site | Progress page headline and the next "What changed" entry | No change to the headline. The r27 wording "every seed up" must not be carried over |
| 4 | **Triangles mix crashes with stuck cars.** The key says "a car stood here 5 minutes and the model moved it on". The triangle at 39 Ave SE in the last three frames is 13 crash lifts and no stuck car. 35 of the 90 stuck cars get no triangle | Jam map; a tooltip on drive-it | 13 of 29 crashes drawn as stuck cars |
| 5 | **13 of the 73 count dots still sit nearer another road than their own,** and two sections use the letters the other way round | Jam map; "What changed" | Same 13 as review 26 |
| 6 | Smaller things: the viewer opens at 5:00 pm, not the model's 4–5 pm; pictures have no size so the page jumps 750 px when the map loads; the entrances map leaves out 329 waiting cars; typed sentences the build does not check | All | Section 7 |

**What is right** (so nobody rechecks it):
- **The pages show the adopted model.** Every number on the progress page, the drive-it page and the driver sheet matches `r26_elbow49`. The table is in section 1.
- **The time windows.** The frames are the run's own quarter-hours, 54,000 to 61,200 s (3:00 to 5:00 pm). The count dots use the interval 57,600 to 61,200 s (4 to 5 pm), the same one the scorer uses.
- **Directions.** Each direction is drawn to the right of its travel (`move2side` with a positive distance moves right: I tested it). The dots are offset to the right too. The arrowheads point the way the edge runs.
- **The drive-it page.** All nine driven trips: every path point is a recorded position of that car, and time on the road, time stood still, wait outside and clock times equal the trip record.
- **No console error or exception on any page, light or dark, phone or desktop.** No sideways scroll at 390. Every link within the site answers (links to other sites were not fetched). The pause button works.
- **No private detail.** No published file holds a local path, a user folder or an email address.

---

## 1. Which run the pages show

- All built pages say "Built Dec 23, 7:57 pm" or "7:58 pm … from run r26_elbow49_s1". That is the adopted model: r27 adopted nothing, and `42lead` waits on r28.
- The viewer is built from City data only and has no model number on it.

| On the page | Page | My recount from the runs |
|---|---|---|
| GEH<5, mean of 5 runs | 65% (64–66) | 64.9% (64.4–65.8); 47, 48, 47, 47, 48 sites |
| GEH<10 | 77% | 77.3% |
| Pass in every run | 47 of 73 | 47 |
| Count dots, seed 1: match, close, miss | 47, 10, 16 | 47, 10, 16 |
| Cars moved on after 5 minutes (seed 1), of which wrong lane | 90, 18 | 50 jam + 22 yield + 18 wrong lane = 90. The log's 119 adds 29 crashes |
| Hard braking, crashes (seed 1); crashes over 5 runs | 16, 29; 20 to 29 | 16, 29; 29, 20, 22, 24, 20 |
| Stuck over 5 runs | 72 to 90 | 90, 90, 73, 72, 81 |
| Never got in by 5:00, of all cars | 1,379 of 60,799 | 1,379 of 60,799 |
| Waiting at Elbow Dr at 5:00 | 940 | 940 (the map badge says 942: it adds 2 from a link within 400 m) |
| Waiting outside at each frame's end | 106 … 1,379 | 106, 259, 412, 619, 816, 1,007, 1,201, 1,379 |
| Driving over 20 minutes at 5:00 | 236 | 236 |
| Standing queue, last and first frame | 2.2 km, 0.7 km | 2.24, 0.66 with the map's own rule. See section 2 |
| Drive-it header | 1,190 sampled, 1,121 arrived, 69 driving, 23 waited over 5 min | the same |
| Misses on the 5-run mean: all, over, "plan off", on Blackfoot, "held out" | 26, 1, 17, 8, 6 | 26, 1, 17, 8, 6 from the site table, which matches the runs |
| "Run by run +1, +3, +3, +0, +3 points" | | +1, +2, +2, 0, +2 sites, which is those points |
| Start lane: best, free | 77,341, 38,130 | as review 27 counted |

Nothing on these pages is stale today. They go stale the moment `42lead` is committed.

## 2. Jam map: where the "standing queue" comes from (finding 1)

### 2a. What the rule does

Review 26 found that the last 150 m into a light could almost never be drawn as a standing queue, and asked for one `max()`: a stop-line group is never drawn better than the queued piece behind it. That is in `classify` now. The condition on the piece behind is:

- it is a main-road type (links and ramps count),
- it is not itself a stop-line piece,
- it had 30 seconds of car time in the frame.

There is no test of its length, of how many cars it held, or of whether its cars are the approach's cars. One car standing half a minute on a short link is enough.

### 2b. How much of the map it colours

Seed 1, main roads, both directions, in km. "Queue" is the orange class and "standing" the dark red.

| Frame | Standing, as published | by speed between lights | by delay at the light | by the "queue behind" rule |
|---|---|---|---|---|
| 3:00–3:15 | **0.66** | 0.17 | 0 | **0.49** |
| 4:45–5:00 | **2.24** | 0.87 | 0.17 | **1.20** |

The same frames three ways:

| Frame | As published | Without the rule | Rule kept, but only for a real queue behind |
|---|---|---|---|
| 3:00–3:15 | 0.66 | 0.17 | 0.17 |
| 3:15–3:30 | 1.04 | 0.34 | 0.71 |
| 3:30–3:45 | 1.63 | 0.62 | 1.15 |
| 3:45–4:00 | 1.68 | 0.82 | 1.35 |
| 4:00–4:15 | 1.39 | 0.48 | 1.09 |
| 4:15–4:30 | 2.52 | 0.92 | 2.19 |
| 4:30–4:45 | 2.26 | 0.83 | 1.97 |
| 4:45–5:00 | 2.24 | 1.04 | 1.74 |

"A real queue behind" is my test: the piece behind held at least 1.5 cars on average and carried at least a third of the approach's cars.

- The rule is doing what review 26 wanted: most of its length is real (1.74 against 1.04 in the last frame).
- **About 0.5 km in every frame is not.** In the first frame all 0.49 km fails the test.

### 2c. The pieces it gets wrong

| Drawn "standing queue" | Its own speed | Because of | That piece |
|---|---|---|---|
| Macleod Trail S north of 75 Ave, `460544438#3`, 178 m | 51–53% of the limit | `467812949` | a 0.2 m link; 5 cars in the first frame and 1 in the last, of 396 and 705 on the approach |
| 58 Ave SE approach, six pieces, about 150 m | 34–41% on the stop-line piece, 48–93% on the rest | `993523028#1` | a 20 m slip; 5 to 7 cars of 178 to 240 |
| Macleod Trail SW, `201498658#0` and `#1`, 128 m | 68–74% and 30–43% | `201498656` | a 24 m link; 81 to 104 cars of 430 to 664; 1.0 to 2.0 cars on it |
| 42 Ave SE, `198385060`, 89 m | 66% | `453229254` | a 24 m Blackfoot piece holding about 1 car |

The first row is dark red in the first frame and the last, on the busiest road on the map, where traffic is moving.

### 2d. The sentence under the picture

"**2.2 km** of main road had a standing queue at 4:45–5:00 pm … At 3:00–3:15, the first frame, it was 0.7 km."

- 0.49 of the 0.66 km is the rule firing on side links. Without it the first frame has 0.17 km.
- The first frame is also the quarter-hour in which the network fills from empty. 21 main roads are drawn "few cars reached here" in it, against 10 to 14 in every later frame. It is not a calm baseline; it is a start-up.
- So the page says the standing queue grew about threefold. With the artefact out it grew about tenfold, from 0.17 to 1.74 km.
- The PNG's header has the same pair for half-hours ("2.4 km at 4:30–5:00, 0.7 km at 3:00–3:30"). The two "0.7"s are different numbers that happen to round alike.

### Fix

1. In `classify`, count a piece behind only if it is a real queue: at least 1.5 cars on it on average (`present`, which `merge` already computes), and at least a third of the approach's cars entered it. Review 26's "better" fix (walk back along the same road and sum the delay) would do this properly.
2. Compare with the second or third frame, not the fill-up frame, and say so: "At 3:30–3:45 it was …".
3. Add a build check: stop if a piece is drawn "standing queue" while its own speed is over half the limit.
4. After the change, expect the line to read about 1.7 km, and review 26's nine crawling approaches to stay dark. Check both.

## 3. What the rebuild after r28 needs (finding 2)

r28 is the built `42lead` signal file (and `bestneed` on top of it) on seeds 6 to 10. If either is adopted, the pages are rebuilt from an r28 run. I traced that build through the code.

### 3a. It will stop

| Where | What happens with `r28_lead_s6` |
|---|---|
| `build_viewer.py`, `f.stats_seed(f.arm, 1)` in `main`, `funny_rows` and `drivers_html` | "no stats.xml for r28_lead_s1". The diag seed is 6 |
| The `{wrong1:}` and `{brake1:}` tokens | Seed 1 again. Today they are used only for older arms, which have a seed 1 |
| `MILESTONES` and `CHANGES` | The build rightly stops until both name the arm (review 26's guard) |
| `results.csv` | `check_headline` needs the arm's row |
| A seed still running | `score()` reads every `ed.xml` in the arm's folders. A half-written one ends the build with an XML traceback, not a message. `r28_lead_s10` was in that state while I read it |

`site_table.py` already finds seed 6 by itself. `jam_map.py`, `drive_trips.py` and `entrances_map.py` take a run folder and need nothing. The r28 `run.json` files carry the frozen paths and hashes, so no `--net` is needed.

### 3b. It will print something wrong without stopping

1. **"Run by run the change is …"** The `{gain:ARM}` token zips the arm's per-seed scores with the milestone before it. For an r28 arm that pairs seed 6 with `r26_elbow49`'s seed 1, seed 7 with seed 2, and so on. The five numbers would be differences between unrelated runs. The right pair is `r28_base`, which ran the same seeds.
2. **`{newpass:ARM}`** has the same mismatch: "passes in every seed now, in at most one before" would compare seeds 6 to 10 with seeds 1 to 5.
3. **The driver sheet's start-lane row.** It prints `"free" for N that start on a freeway`. Under `bestneed` the counts are 7,823 "best" and 107,648 "free" (review 27), and the "free" cars are everyone whose first road has no dead-end lane. The sentence and its description would both be false.
4. **The footer** says "the first of the 5 runs". Seed 6 is the first of its five, so this stays true only if the headline is the r28 arm on seeds 6 to 10. If the headline is quoted over all ten seeds, "5 runs" is wrong wherever the page says it.
5. **The count-site file.** `score()` rescores every milestone on today's file. If review 28's file is adopted (BLACKF6 A and B moved, 58AVS3 A at 474), the whole chart and every "up from" in the log shift, by +1.4 points at r26 (review 29), with no note. Decide this before the rebuild and add a log entry for the change of ruler.

### 3c. Typed text that will be out of date

- **"Two examples"** on the driver sheet: "On Southland Dr, a driver who needs the left-turn lane is stuck in the queue beside it." In this run all 18 wrong-lane cars are on Macleod Trail (the approach to Southland). The street name is typed.
- **"Too few cars vs. cars stuck outside"** on the progress page: "the trip list has almost no Glenmore-to-Blackfoot trips". Review 28 found the opposite on two ramps: 967 cars an hour against 226 counted, and 1,282 against 300. The paragraph is in `ALLOWED` and no check touches it.
- **"The model's drivers stop and wait for a gap … 18 of the 90"** fills by itself.

### 3d. The lock check on older runs

For a run with no hashes in `run.json` (r26 and before), `checked_inputs` compares the files it is given with **today's lock**, not with what the run used. Main's working lock already names the new signal file. So, reading the code, redrawing the r26 pictures from main's folder now would be refused on the signal file, though the file given is the right one. I did not run it. From a clean checkout of the last commit it still works. That matters only if the jam-map fix is to go out before r28 lands.

### Fix, in order

1. Take the diag seed from the run name everywhere (`int(run.rsplit("_s", 1)[1])`), as `events` already does.
2. Give `{gain:}` and `{newpass:}` an explicit reference arm, and stop unless both arms have the same seed numbers.
3. Decide the headline before building: I would quote the adopted arm on seeds 6 to 10. It is five runs, so the page's wording stays true, and it is a score on seeds the arm was not chosen on.
4. Add the milestone, the change entry and the results row. Write the change entry from section 4, not from the r27 log.
5. If `bestneed` is adopted, rewrite the start-lane row first.
6. Catch a half-written `ed.xml` and say which seed is not finished.
7. Rebuild in this order: `site_table.py`, `jam_map.py`, `drive_trips.py`, `entrances_map.py`, then `build_viewer.py`. All six files in `docs/model/` change. `docs/index.html` and `docs/data/` do not.
8. Check the built pages against a fresh table like the one in section 1.
9. Search the built files for a user folder again. The r28 `run.json` files hold absolute local paths in their `frozen` block; none reaches a page today, and the guard covers HTML only, not the legend JSON.

## 4. The score on fresh seeds (finding 3)

Reviews 25 and 27 warned that 65% was reported on the seeds it was chosen on, and expected about 64 on new ones.

| Arm | Seeds | Sites passing per seed | GEH<5 | GEH<10 | Every seed |
|---|---|---|---|---|---|
| `r26_elbow49` (published) | 1–5 | 47, 48, 47, 47, 48 | 64.9% | 77.3% | 47 |
| `r28_base`, the same model | 6–10 | 48, 48, 47, 48, 47 | **65.2% (64.4–65.8)** | 77.0% | 47 |
| `r28_lead`, the built `42lead` file | 6–9 so far | 48, 48, 49, 49 | 66.4% so far | 76.7% | – |

- **The headline is sound.** The published 65% (64–66), 47 in every run, repeats on five seeds the model has never seen.
- **`42lead` on fresh seeds:** against `r28_base` seed by seed it is 0, 0, +2 sites and +1 site. In r27 it was up in every seed. Four seeds give +1.0 point, which is "neutral" by both rules, as in r27.
- Sites within GEH 10 are one lower in seed 6 (57 to 56).
- Seed 10 had not finished. This is a reading of four seeds, not the result.

**For the page:** the r27 log says "every seed is up". If `42lead` is adopted, the "What changed" entry should say what r28 shows, and name the target it hit (the westbound left at Macleod & 42 Ave), as the `elbow49` entry does.

## 5. Triangles: crashes drawn as stuck cars (finding 4)

- `run_reader.moved_on()` returns every "Teleporting vehicle" line in the log. In seed 1 that is 119: 90 that waited too long and **29 crashes**.
- `jam_map.py` draws a triangle where 3 or more of them fall on one piece in a frame. The key says "a car stood here 5 minutes and the model moved it on".

| | In the run | Drawn as a triangle |
|---|---|---|
| Stood 5 minutes | 90 | 55 |
| Crashes | 29 | 13 |

- **39 Ave SE, `-254096346#4` (12 m):** a triangle in the last three frames, from 4, 5 and 4 lifts. All 13 are crashes. No car stood there.
- **35 stuck cars have no triangle,** because fewer than three fell on their piece in that quarter-hour. The key says "a car".
- **The drive-it page** uses the same list, and its tooltip on a moved car reads "stood here 5 minutes; the model moved the car on". Neither sampled car that was moved in this run was a crash, so nothing is wrong on the page today. With 2% of cars sampled and 20 to 30 crashes a run, one will be.
- In the last frame the "329 waiting · Adams Cres" badge sits on top of the triangle and the queued street it is about, and the "107 waiting" badge half covers a miss marker.

### Fix

1. Have `moved_on()` return the reason, and keep "waited too long" only for the triangles and the tooltip.
2. If the crash spots are worth showing, give them their own mark and key ("cars overlapped here; the model lifted one off").
3. Change the key to "3 or more cars stood here 5 minutes …", or draw from one.
4. Keep badges off triangles and count dots: `untangle` already avoids other badges, so add the markers to what it avoids.

## 6. Count dots: place and labels (finding 5)

### 6a. Place

The dot is put 45 m to the right of the straight line between the piece's two ends. Review 26 counted 13 dots nearer another road than their own. It is still 13, and the same rule.

| Site | Nearer to |
|---|---|
| GLENMORE7 A, GLENMORE8 A and B | a ramp or collector lane beside Glenmore |
| GLENMORE7 B | Macleod Trail SW |
| GLENMORE10 A and B, BLACKF5 A, BLACKF6 A and B | the Glenmore and Blackfoot ramps `9608503`, `9608497`, `45409574` |
| ELBOW5 A | 50 Avenue SW |
| MACLEOD12 N | 39 Avenue SE |
| MACLEOD14 N | 61 Avenue SW |
| HERITAGE5 B | an unnamed link |

- On curved pieces the dot leaves its road: BLACKF7 B is 11 m from its own line, BLACKF7 A and BLACKF5 B 64 m, HERITAGE4 B 60 m.
- No dot is nearer the opposite direction of its own road, so a pair never swaps sides.
- Now that each direction is drawn on its own side, the dot can sit on its own line.

**Fix.** Put the dot at the middle of the piece's own drawn line (the offset line the map already computes, at half its length), not at the middle of the chord.

### 6b. Labels

- In 71 of 73 sites, A is northbound or eastbound and B is southbound or westbound. **ELBOW4 and SIFTON1 are the other way round:** ELBOW4 A runs south, SIFTON1 A runs west. The counts are on the right directions (the heavier southbound figure is on the southbound piece); only the letter differs.
- The progress page prints "the counts it aimed at now pass in every run: ELBOW5 A, ELBOW4 B". Both are Elbow Drive northbound. A reader cannot know that, and the letters suggest two directions.

**Fix.** Print the road, the direction in words and the cross street ("Elbow Dr northbound at 50 Ave"), from the piece's own heading. Keep the site code out of the public text.

### 6c. Pass and fail

- The dots are seed 1 only, and the key says "in this one run". Seed 1 has 47, which equals the mean. Fine.
- Four sites pass or fail by under 35 cars an hour in every seed (review 27). They are drawn like any other match or miss. Not wrong; worth a hollow dot one day.

## 7. Smaller things

### The viewer

- **It opens at 5:00 pm.** The slider starts on the quarter-hour that begins at 5:00, and the tile reads 4,571 cars an hour on the busiest Macleod section. The model's hour is 4 to 5 pm, where the same tile reads 4,505, 4,626, 4,684 and 4,628 (mean 4,611). The model's own 4–5 pm target for that section is 4,712. So the viewer is now within 2 to 3% of the model's target (review 26 found a median of 9% under), but it opens one hour-slot late. Start the slider at 4:00 or 4:30.
- **"Rest of Calgary · coming soon"** still runs under the zoom buttons at 390 (review 26).
- The legend's four colours are the jam map's. On the viewer dark red means "many cars", on the jam map "standing queue". The legend title says so; a reader going from one page to the other may still carry the meaning over.
- Fixed since review 26: the fetch dates show ("fetched Dec 22, 2026"; the crash feed "Dec 22, 2021 to Dec 22, 2026"), the first-draft chips are gone, and the model link is there.

### The progress page

- **Pictures have no width or height.** The three pictures load as they scroll into view, and until then each takes no room. On a phone the page is 10,625 px tall before they load; the jam map then pushes everything below it down by about 750 px. Add `width="540" height="1224"` (and the other two sizes) to the tags.
- **The entrances map** rings 940 and 107 waiting cars. The jam map's third badge, 329 at Adams Crescent and 94 Ave, is not on it, so its red rings add to 1,047 of the 1,379 the text beside it quotes.
- **`favicon.ico` is still the only failed request** (review 26).
- **The PNG's own legend** was not updated with the GIF's: it does not say that each direction is on its own side, and its line samples are full width where the map's are half.
- The time printed inside each GIF frame is about 7 px high at phone width (review 26). The pause button helps; a frame label in page text would finish it.

### The drive-it page

- At 390 the "on the road · free 5:37" label still wraps to three lines (review 26).
- Leaflet is loaded with an integrity hash, which is right. With the map library or the tile server down the page is blank, as before.

### Front end, measured

| | Viewer | Progress | Drive-it | Driver sheet |
|---|---|---|---|---|
| Console errors or exceptions | 0 | 0 | 0 | 0 |
| Failed requests from the site | none | `favicon.ico` | none | none |
| Sideways scroll at 390 | none | none | none | none |
| Requests on first view | 47 | 2, then 3 pictures | 18 | 1 |
| Tapped | slider, crash tab | pause, answer button, every link | all 10 cards | – |
| Result | times and tiles change as they should | pause holds a frame; the answer is saved; all site links answer | each card selects and draws its trip | – |

## 8. The brief's questions, in one place

| Question | Answer |
|---|---|
| Do the pages show the current best run? | **Yes.** Every number matches `r26_elbow49` (section 1) |
| Colours, legends, units | The classes are as the legend says. About 0.5 km a frame is dark red from a rule firing on side links (section 2). Units are right |
| Time window | Frames 3 to 5 pm; count dots and scores 4 to 5 pm, interval 57,600 to 61,200 s. The viewer opens at 5:00 pm |
| Count-site markers and pass/fail | Pass and fail are right for seed 1 (47, 10, 16). 13 dots sit nearer another road (section 6) |
| Stale data | None today. Everything built goes stale when r28 lands (section 3) |
| Wrong edges or geometry | None found. Roads are the network's own lines; the run has no piece the network lacks |
| Inverted directions | None on the map. Two sections use A and B the other way round (section 6b) |
| Mislabelled sites | ELBOW4 and SIFTON1 letters; site codes in public text |
| Broken links or assets | `favicon.ico` only |
| JS errors | None |
| Phone | No overflow. The page jumps when pictures load; small text inside the GIF; one label under the zoom buttons |

## The five most valuable next actions

1. **Tighten the "queue behind" rule** to a real queue (1.5 cars, a third of the approach's cars), move the comparison off the fill-up frame, and add the build check (section 2).
2. **Before the r28 rebuild:** take the diag seed from the run name, give `{gain:}` and `{newpass:}` a reference arm with the same seeds, decide the headline and the site file, and fix the start-lane row if `bestneed` is adopted (section 3).
3. **Write the `42lead` change entry from r28,** not from r27: level in two of the four fresh seeds read so far. The 65% headline stands (section 4).
4. **Keep crashes out of the triangles** and the drive-it tooltip; say "3 or more cars" in the key (section 5).
5. **Put each count dot on its own line and name sites in words** (section 6); then the small items in section 7, starting with picture sizes and the viewer's opening time.

## Not checked

- **Nothing was simulated.** Every figure is from finished runs and from code.
- **The live site.** I checked the files in the repository at `1cfaac5`, served locally. Review 26 found the live site equal to main; I did not fetch it again.
- A real phone. Edge's phone emulation was used, with touch on.
- `r28_lead` seed 10 and every `r28_lead_bestneed` seed: not finished when I read them. Section 4 is four seeds of five.
- Why `r28_lead` is level in seeds 6 and 7. I read the scores, not the sites.
- The "real queue" test in section 2 (1.5 cars, a third of the flow) is my own choice of thresholds. The table shows the result with and without the rule so another choice can be judged.
- The entrances map and the chart of misses beyond their numbers matching the runs and the site table.
- The crash layer's points against the City feed, the signal list, and the viewer's road colours section by section.
- The colour-blindness figures of reviews 21 and 26 were not re-measured.
- The new signal file's phases (`LEAD_SPLITS`) themselves: uncommitted work in main, outside this review.
- Reviews 1 to 25 were searched by topic, not read in full. A finding here may repeat a passage my searches missed.
- The scripts and screenshots for this review are in the session scratch folder `r30` (a temp folder; copy them if they should be kept).
