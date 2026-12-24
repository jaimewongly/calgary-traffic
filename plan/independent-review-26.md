# Independent review 26 of the Macleod model: are Jaime's pages correct?

Written against main at `4ec0fc4` (r25, `departLane="best"` except on motorway and trunk starts, 63% GEH<5). Review only: no SUMO was run, and nothing in main's checkout was written.

## What I had, and what I did

- **Pages:** the four published pages and their builders.
  - the count and crash map at the site's root (`docs/index.html`), called "the viewer" below;
  - the progress page (`docs/model/index.html`), which holds the jam map (`jam_map.gif`, `jam_map.png`);
  - the drive-it page (`docs/model/drive.html`);
  - the driver sheet (`docs/model/drivers.html`);
  - `jam_map.py`, `drive_trips.py`, `run_reader.py`, `run_facts.py` and `build_viewer.py`, read line by line.
- **The live site is main.** All 12 files served at the public Pages address have the same hashes as `docs/` at `4ec0fc4`.
- **Runs, read-only:** the five seeds of `r23_join5` (what the pages are built from) and of `r25_bestlocal` (the adopted model), with seed 1's 15-minute edge data, trip records, FCD sample and log. `results.csv` had 33 rows; r26 had not been written to it yet.
- **Network:** main's `macleod.net.xml`. Without its date line it hashes to `c9a7f27f78c2`, the same as `net_r26base` and as the log's adopted network.
- **Checks I ran:** I rebuilt the jam map's colour for every road piece from `ed15.xml` with the map's own code, for both runs, and measured what the picture cannot show. I checked every trip on the drive-it page against the FCD, the trip records and the log.
- **Browser:** every page loaded from a local web server in headless Edge at 390 × 844 and at 1280 × 800, light and dark, with console, network and layout read through the debugging port. Nothing was tapped.
- **Earlier work:** review 21 (the last review of these pages) in full; the summaries of reviews 22 to 25; every page, picture and legend finding in reviews 1 to 20, found by search and read in place (mainly 8, 13, 15 and 17); the log from r20 to r25. I did not re-read the network, signal and demand sections of reviews 1 to 20 line by line.

## Summary, ranked

| # | Finding | Page | Size |
|---|---|---|---|
| 1 | **Every page still shows the 59% model.** The adopted model is 63%. No page carries a build date, and nothing in the build checks that the run it is given is the adopted one. Three hand-edited lists and one missing driver row have to change before the rebuild | All four | One adoption behind since 5:17 pm, Dec 23 |
| 2 | **The two directions of a road are drawn on one line, the worse one on top.** 77% of the road drawn as "queue" or "standing queue" at 4:30–5:00 lies over an opposite direction that is "moving". The picture cannot say which way a jam runs | Jam map | 2.3 of 3.0 km |
| 3 | **The last 150 m into a light can almost never be drawn as a standing queue.** The delay is measured inside those 150 m only. No stop line out of 197 is "standing queue". Nine approaches crawl at under 9 km/h with a queue right behind them and are drawn "slow" or "moving" | Jam map | 9.4 km of approach under 30% of the limit; 0.03 km drawn as such |
| 4 | **The page builders read live files, and print a network stamp they never check.** The network comes from the path in `run.json`, which is main's working file. The same network has three different stamps in three runs. If an r26 network arm is adopted before the pictures are drawn, they are drawn on the wrong map with no warning | Jam map, drive-it, progress | A risk for the rebuild after r26 |
| 5 | **The drive-it page misses most of the cars the model moved on.** A car is marked only if it jumps over 80 m or vanishes for over 1.5 s. Most are put down 11 to 46 m ahead in the same second | Drive-it | 3 of 4 missed in the adopted run, 4 of 6 in the published one |
| 6 | The count-site legend says "last two frames"; the dots are on the last four. The "1.6 km" line is for a half-hour, beside a sentence about quarter-hour frames | Progress | Wording |
| 7 | The viewer was only half fixed after review 21: still a green-to-red scale, 13 of 37 counted road sections "Coming soon", and an hourly figure a median 9% under the model's target | Viewer | Section 7 |

**What is right.** Every number on the progress page matches `r23_join5`. Every trip on the drive-it page matches the run to the second and to the metre. The times are the simulated clock. No page has a console error, and nothing overflows at 390 pixels. No published file holds a local path, a user folder or an email address.

---

## 1. Which run each page is built from

| Page | Built from | Says so | Adopted model |
|---|---|---|---|
| Progress page, headline | `r23_join5`, 5 seeds | Footer: "from run r23_join5_s1 … scores … from all 5" | `r25_bestlocal` |
| Jam map (GIF and PNG) | `r23_join5_s1` | In the picture, grey, about 6 px high on a phone | – |
| Drive-it | `r23_join5_s1` | Title bar and footer | – |
| Driver sheet | `r23_join5_s1` | Footer | – |
| Viewer | City data fetched Dec 22 | Nowhere | – |

- `docs/` was last built at 3:05 pm on Dec 23 (`b4765ee`). r25 was adopted at 5:17 pm (`4ec0fc4`). So the pages are one adoption behind, which the brief expects.
- **No page has a date.** A reader cannot tell a page built today from one built last week. The run name is there, but "r23_join5_s1" means nothing to Jaime.
- **The newest "What changed" entry is 1:30 pm** and says "The score held at 59%".

### 1a. The numbers the pages show against the two runs

All recomputed from the seeds' `ed.xml` and seed 1's trip records. The `r23_join5` column equals the published pages in every row.

| | Published (`r23_join5`) | Adopted (`r25_bestlocal`) |
|---|---|---|
| GEH<5, mean of 5 seeds | 59% (58–60) | **63% (62–64)** |
| Sites passing per seed | 43, 42, 44, 43, 43 | 46, 46, 45, 47, 46 |
| GEH<10 | 74% | 77% |
| Pass in every seed | 42 of 73 | 45 of 73 |
| Misses on the 5-seed mean, of which over the count | 30, 1 | 28, 1 |
| Dots on the jam map (seed 1): match, close, miss | 43, 10, 20 | 46, 11, 16 |
| Never got in by 5:00 (seed 1) | 1,909 of 60,799 | 1,444 of 60,799 |
| Waiting outside at 3:30, 4:00, 4:30 | 307, 763, 1,347 | 258, 617, 1,021 |
| Driving over 20 minutes at 5:00 | 309 | 256 |
| Most cars waiting at 5:00, by entrance | Elbow Dr 1,309 (badge 1,560 with the loop link), Adams Cres 318 (badge 349 with 94 Ave) | Elbow Dr 947, Adams Cres 328, the slip `478994853#0` 96, 94 Ave 32, Southland Dr SW 26. The badges will group these within 400 m |
| Standing queue on main roads, 4:30–5:00 against 3:00–3:30 | 1.6 km, 0.4 km | 1.6 km, 0.2 km |
| Cars moved on after 5 minutes (seed 1), of which wrong lane | 170, 43 | 86, 21 |
| Crashes per run | 16 to 22 | 17 to 24 |

Both rows of `results.csv` match my recount to the decimal (58.9 / 73.7 / 42 and 63.0 / 77.0 / 45).

**Use the right-hand column to check the rebuilt pages.** If a rebuilt page from `r25_bestlocal_s1` shows a different number, the build read something else.

### 1b. What the rebuild needs that is not automatic

`build_viewer.py` takes the run name and fills the numbers. It does not know which run is adopted.

1. **`MILESTONES` ends at "Crash fixes", `r23_join5`.** Built from an r25 run as it stands, the headline would say 63% over a chart that ends at 59%.
2. **`CHANGES` has no r25 entry.**
3. **The driver sheet has no row for the lane a car starts in.** That one setting is the whole of r25 (+4 points). `driver_rows` has nothing that reads `departLane`.
4. **Three files do not exist yet for r25:** `site_table_r25_bestlocal.csv`, the jam map with its legend file, and the drive-it page. The build stops with a clear message for each, which is right.
5. **The first question to Jaime quotes "43 of the 170".** It will become "21 of the 86", which the build does fill. The question itself (do drivers force their way over?) is the one r25 half answers; consider rewording it.

**Fix.**
- Stop the build unless the last `MILESTONES` entry and the newest `CHANGES` entry name the arm being built.
- Print "Built Dec 23, 7:40 pm from the adopted model (run …)" at the top of the progress page, on the drive-it title bar and on the driver sheet, taken from the clock at build time. Put "Counts and crashes as fetched Dec 22" on the viewer.
- Add a driver row: "Which lane a car starts in: the lane that leads where it is going, except on freeway entrances, where it takes any free lane". Read both counts from the route file (77,341 and 38,130 in the log).

## 2. Jam map: what the colours measure

Traced from `jam_map.py` to `ed15.xml`.

| On the picture | Rule in the code | Right? |
|---|---|---|
| Colour between lights | Mean speed on the piece ÷ its speed limit: ≥70%, 50–70%, 30–50%, under 30%. The mean is weighted by time spent on the piece, so stopped cars count | Yes, and the legend says it |
| Colour in the last 150 m into a light | Time lost per car on those pieces ÷ the light's cycle: under ½, ½–1, 1–2, over 2 | The rule is as the legend says. What it can show is the problem: section 4 |
| Time window | PNG panels: 30 minutes each, 3:00 to 5:00. GIF frames: 15 minutes each. Both from the run's own 15-minute blocks, 54,000 s to 61,200 s | Yes. The clock labels are the simulated clock |
| Seeds | Seed 1 only | Said in the page footer, not beside the picture |
| Count dots | GEH of 4–5 pm flow (entered + started on the piece) against the count, seed 1. The same rule as the scorer | Yes. Shown on the frames inside 4–5 pm |
| "1.6 km … standing queue" | Length of main-road pieces in the worst class, both directions added, 4:30–5:00 panel | Yes, but see sections 3 and 4 for what it leaves out |
| Waiting badges | Cars due by the end of the frame and not yet in, by entrance, grouped within 400 m, 20 or more | Yes (review 21 checked each one) |
| Units | km, cars, minutes | Yes |

**Review 21's fixes that landed:** the legend is page text now, in two columns; the palette is blue to dark red with line width as a second cue; no piece is skipped; purple survives in all 8 frames (I counted the exact key colours in each frame: purple is 351 to 476 pixels in every one).

**Small things still wrong.**
- **"Count sites, 4:00–5:00 pm (last two frames)".** The GIF has 8 quarter-hour frames, and the dots are on frames 5 to 8. The text is typed into `jam_legend_html`; it was right for the 4-panel PNG. Take the count from the frame list.
- **"1.6 km … at 4:30–5:00 … Each frame is a quarter-hour."** The figure is the half-hour panel's. In the adopted run the last quarter-hour frame has 1.8 km. Say "in the last half hour", or compute it for the last frame.
- **The dot counts are one run of five,** under a headline that is the mean of five. For r23 and for r25, seed 1 happens to equal the mean (43 and 46 of 73). Add "in this one run" to the legend heading so it stays true when it does not.
- **Blue means two things:** a moving road and a matched count. The shapes differ, so it reads, but a blue dot on a blue road nearly vanishes. A white fill with a tick would stand out.
- **13 of the 73 dots sit nearer another road than their own.** The dot is 45 m to the right of the piece's straight-line middle. At the Glenmore interchanges that lands on a ramp. Put the dot on the piece's own line and let the direction offset from section 3 separate the pairs.
- **"Few cars reached here"** is a thin dashed grey over a blue road. The two colours are 27 apart for normal vision. I could not find the dashes in the 5:00 frame at phone size, though 13 pieces qualify.

## 3. Jam map: two directions on one line (finding 2)

**How it is drawn.** Each road piece is drawn along its edge line from the network. For an undivided two-way street, both directions have the same line. For a divided road the two lines are 10 to 30 m apart. The colours are painted in order, worst last.

| | |
|---|---|
| Main road in the model | 83.7 km |
| Has an opposite direction within 5 m | 20.0 km |
| within 15 m | 52.4 km |
| within 30 m | 78.1 km |
| One GIF pixel | about 7 m |
| Width of a 4-lane "standing queue" line in the GIF | about 10 pixels, 70 m |

So on 78 of 84 km one line covers both directions, and the worse colour is the one that shows.

**What that hides, adopted run, 4:30–5:00:**

| | km |
|---|---|
| Drawn "queue" or "standing queue" | 3.0 |
| … lying over an opposite direction that is "moving" | **2.3** |
| … over one that is "slow" | 0.1 |
| … where both directions are queued | 0.4 |
| Any better direction hidden under a worse one | 6.0 |

- By road: Macleod southbound 0.53 km, Macleod northbound 0.52 km, 42 Ave westbound 0.20, Southland eastbound 0.19, Bonaventure southbound 0.19, Elbow southbound 0.17, Fairmount southbound 0.16.
- The reader sees a dark stretch on Macleod and cannot tell that at one place it is the southbound queue for Southland and at another the northbound queue. For a 4–5 pm picture the direction is the news.
- The published `r23_join5` picture is the same: 5.5 km hidden, 2.3 km of it a moving direction under a queue.

**Fix.** Draw each direction on its own side.
1. Move each piece to the right of its travel by a fixed distance on the page (about 2.5 points in the GIF), not by metres. `sumolib.geomhelper.move2side` does it in map units; convert from points with the panel's scale.
2. Halve the line widths so the pair fits where one line is now.
3. Put one small arrowhead per direction on the long roads, or the words "southbound" and "northbound" once beside Macleod.

I drew both versions for Macleod around Southland from the adopted run (`stacked_vs_offset.png` in the scratch folder). With a 9 m offset and thinner lines, the two Macleod queues separate cleanly and the map loses nothing.

## 4. Jam map: the stop-line rule cannot show a standing queue (finding 3)

Review 21 asked for approaches to be classed by delay against the cycle, so an ordinary red light stops reading as a jam. That part works: at 3:00–3:30, when little is queued, 9.9 km of approach is drawn two or more classes better than its speed alone would give, which is right for cars waiting at an ordinary red.

**The problem is the window.** The delay is the time lost on the last 150 m only (the stop-line piece and the pieces behind it up to 150 m).

- To lose over two cycles inside 150 m, at a 150 s cycle, a car must average under 1.7 km/h there. A queue that moves up one green at a time is faster than that at its head, however long it is.
- So the worst class is out of reach at the place where the queue is caused.

**Adopted run, 4:30–5:00, main roads:**

| Approach pieces (35.5 km, 42% of main road), by speed | Drawn moving | slow | queue | standing queue |
|---|---|---|---|---|
| ≥70% of limit (17.8 km) | 17.5 | 0.3 | – | – |
| 50–70% (4.9 km) | 4.9 | – | – | – |
| 30–50% (3.4 km) | 3.2 | 0.2 | – | – |
| under 30% (9.4 km) | 5.7 | 2.6 | 1.1 | **0.03** |

- Of 197 main-road stop lines, 175 are "moving", 16 "slow", 6 "queue" and **none** "standing queue".
- The 1.6 km headline is therefore almost all road between lights. The length of standing queue at the lights themselves is counted as zero.

**Where it misleads.** 13 approaches are drawn "moving" or "slow" while the piece right behind them, coloured by speed, is "queue" or "standing queue". The nine that crawl at under 9 km/h:

| Approach | Speed in the last 150 m | Delay there | Drawn | Behind it |
|---|---|---|---|---|
| 39 Avenue SE, `-254096346#1` | 4.9 km/h | 0.88 cycle | slow | standing queue |
| Bonaventure Drive SE, `202588222#18` | 5.1 | 0.68 | slow | standing queue |
| Macleod Trail S, `1425971197#0` | 5.8 | 0.85 | slow | standing queue |
| Elbow Drive SW, `1475145921#0` | 6.1 | 1.00 | slow | standing queue |
| Southland Drive SW, `251360068#0` | 6.8 | 0.66 | slow | standing queue |
| Macleod Trail S, `460544434#0` | 8.5 | 0.54 | slow | standing queue |
| Bonaventure Drive SE, `202588222#10` | 8.7 | 0.42 | moving | queue |
| `1531877323` (18 m) | 2.7 | 0.24 | moving | standing queue |
| 58 Avenue SW, `-4786466#2` (9 m) | 4.6 | 0.14 | moving | standing queue |

- On the picture each of these is a dark line that turns yellow or blue just before the light, as if the jam cleared there.
- The legend's sentence "near a light the colour says how many light cycles a car loses there" is true only of the last 150 m. A car in the Macleod queue above loses 0.85 of a cycle in the last 198 m and more in the 200 m before it.

**Fix.** Keep the delay rule, and stop it from under-reading.
1. Simplest: a stop-line group is never drawn better than the main-road piece directly behind it when that piece is "queue" or "standing queue". One `max()` in `classify`.
2. Better: when the piece behind the 150 m is queued, keep walking back while the pieces are under 30% of the limit (and before the next light), and sum the delay over the whole queue. Then "over 2 cycles" means what the legend says.
3. Change the legend sentence to "in the last 150 m" until then.
4. After either fix, recompute the "km of standing queue" line; it will rise.

## 5. Map and geometry

| Question | Answer |
|---|---|
| Are roads in the right place? | Yes. Pieces are drawn along the network's own lines over a street map of the same projection; the main roads sit on their streets in every frame I looked at |
| Right direction? | Direction is not drawn at all (section 3) |
| Junction-internal pieces | Not drawn and not in the edge data. Large junctions show as small gaps, which is honest |
| Service roads | 2,700 pieces, 106 km, 41% of the network's pieces. Drawn only in the pale background grey. None is coloured in either run |
| `unclassified` roads | 49 km treated as side streets: coloured only with a standing queue |
| Side streets coloured at 4:30–5:00 | Three pieces, in both runs (below) |

**The red residential stubs Jaime flagged.** Review 8 counted 201 red side-street pieces. In the adopted run at 4:30–5:00 there are three:

| Piece | Length | Cars standing on it | Speed | Trips that start or end on it |
|---|---|---|---|---|
| Adams Crescent SE, `-16706412` | 250 m | 33 | 0.2 km/h | all of them |
| 94 Avenue SE, `-16680421#6` | 81 m | 11 | 0.1 km/h | none |
| 94 Avenue SE, `-1557527882#2` | 66 m | 8 | 0.1 km/h | none |

- The last frame (4:45–5:00) adds Horton Road SW (62 m) and Manchester Road SE (97 m).
- These are true to the simulation: 52 cars stand there. They are also the Adams Crescent fault review 22 diagnosed (a crescent asked for 278 cars an hour, emptying at one car per 5 minutes).
- The picture draws them the same dark red as a real queue on Macleod. The "349 waiting · Adams Cres" badge beside them is the only hint.

**Fix.** Draw a queued side street that is also a badge entrance with a hatched or outlined line, and add a key: "queue behind a model entrance, not a real jam". The list of entrances with 20 or more waiting is already in hand when the frame is drawn.

**Stated lengths against drawn lengths.** 16 pieces have a stated length 15 m or more off their drawn length: the Glenmore weaves and merges set from aerial photos (`AERIAL_LENGTHS`), for example `217651089` (222 m stated, 143 m drawn) and `1570327368` (271 m stated, 339 m drawn). That is deliberate. On the pictures the effect is under 80 m and cannot be seen at map scale. On the drive-it page a car on a shortened piece moves along the line at up to 1.4 times its real speed for a few seconds; its colour is computed from its real speed, so nothing is mis-coloured.

## 6. Drive-it page

### 6a. The published page against the run

All 10 trips, against `r23_join5_s1`:

| Check | Result |
|---|---|
| Every point of each path is a recorded position of that car | 9 of 9 driven trips, 0 points off (the path is the FCD, thinned) |
| Time on the road | Equal to the trip record, all 9 |
| Stood still | Equal to the trip record in 8; 4,326 s against 4,331 s for the Elbow car (5 s lost in its gap) |
| Wait outside, wanted-to-leave time | Equal, all 9 |
| The "still waiting" car | 7.5 km planned, 1,309 waiting at its entrance: both right |
| Header: 1,180 sampled, 1,104 arrived, 76 still driving, about 38 more never in | Right |
| Times | Simulated clock, 3:00 to 5:00 pm |

**Lanes and turns.** The line is the car's own position every second, so it follows the lane the car was in, through each junction. There is no map-matching to go wrong.

**Speeds.** Over 474,000 recorded seconds in the adopted run, no car is over 1.2 times its lane's limit (highest 1.19). The fastest trip on the page reaches 91 km/h on Glenmore (limit 80). The colour is distance over time in each 75 m against the limit, as the legend says. Free-flow time is the same path at the limit.

**Signals.** The page draws no signals and names a stop only by the street the car stood on. At least three of the stops on the page have no name at all (the car stood inside a junction or on an unnamed ramp), so the note reads "Stood 0:34 from 4:48 pm". Review 13 asked for "Stood 1:10 at Macleod & Southland"; that is still open and would fix the blanks too.

### 6b. Cars the model moved on are mostly not marked (finding 5)

The page marks a move with a dashed line when a car's track has a gap over 1.5 s or a jump over 80 m. SUMO usually puts a moved car on the next free piece in the same second.

| Run | Sampled cars moved on | Gap and jump | Marked |
|---|---|---|---|
| `r25_bestlocal_s1` | 4 events, 3 cars | 1 s and 46 m; 1 s and 29 m; 5 s and 18 m; 1 s and 11 m | 1 of 4 |
| `r23_join5_s1` | 6 events, 6 cars | 1 s and 28 m; 1 s and 29 m; 1 s and 11 m; 27 s and 107 m; 1 s and 46 m; 15 s and 41 m | 2 of 6 |

- An unmarked move shows as "stood 5:00" followed by an unbroken line. The card does not say "the model moved it on", and the count printed at build time is low.
- None of the 10 trips on the published page is affected: only the Elbow car was moved, and it is marked.
- With 2% of cars sampled and 86 to 170 moves a run, most builds will have a few. One will reach a card sooner or later.

**Fix.** Do not infer it from the track. `run_reader.moved_on()` already returns the time, lane and car of every move from the log. Pass each car its own list and cut the line at those times.

### 6c. Smaller things

- **Three of the ten cards are the same trip:** Glenmore end to end, about 2:15, no stops (one pattern card and two of the three random ones). Skip a random trip whose "via" equals a card already shown.
- **At 390 pixels** the "on the road · free 5:37" label wraps to three lines and the end marker covers the "Glenmore Tr" label on the first card. The 11.5 px labels under the numbers are small.
- **The footer says "network macleod/macleod.net.xml"** (review 21 asked for the hash on the jam map; this page was missed).
- **The page needs two outside servers** (the map library and the street tiles). Both loaded; with either down the page is blank. Fine for now.

## 7. The viewer (the root page)

Fixed since review 21: the title and description, a "The traffic model →" button, and two legend rows in crash mode.

Still there:

| | |
|---|---|
| Colours | Green `#2f9e5a` to red `#b3261e`, blended. For the common colour blindness green and red come out 25 apart (104 for normal vision), yellow and orange 16. The jam map and drive-it moved to the blue-to-dark-red scale; this page did not |
| "Coming soon" | 13 of the model's 37 counted road sections are grey: every Blackfoot section tested (2A, 3, 4, 8), Elbow 3 to 6, Sifton, Heritage 5, Southland 8, 58 Ave 3, Macleod 12. The lit box is still the download box |
| Two "counts" for one road | The page spreads each daily count with one average shape (7.9% of the day in 4–5 pm). The model uses each road's own share. Over 36 two-way sections the page is a median 9% under the model's target, from 18% under (Heritage 2: 1,431 against 1,746) to 11% over (Macleod 16: 4,213 against 3,800) |
| Chips | "first draft", "Macleod Trail · building", "16 Ave N · next", "grade, after calibration". The model is at 63% and has a page; these read as if nothing exists yet |
| Phone | The "Rest of Calgary · coming soon" label runs under the zoom buttons |
| Date | No "as fetched" date for the counts or the crash feed |

**Fix.** As review 21, section 7, items 2 and 3, plus: use the jam map's four colours here, replace "grade, after calibration" with the model's score and a link, and add the fetch date.

## 8. Front end

Tested at 390 × 844 (phone, touch) and 1280 × 800, light and dark.

| | Viewer | Progress | Drive-it | Driver sheet |
|---|---|---|---|---|
| Console errors or exceptions | 0 | 0 | 0 | 0 |
| Failed or 404 requests from the site | `favicon.ico` | `favicon.ico` | `favicon.ico` | `favicon.ico` |
| Sideways scroll at 390 | none | none | none | none |
| Requests on first view | 47 | 1, then 3 pictures as they scroll in | 18 | 1 |
| Script time | 0.03 s | 0 | 0.02 s | 0 |
| Page height at 390 | one screen | 9,507 px | one screen | 7,465 px |

- **Weight.** Progress page: 30 KB of HTML, then the GIF 385 KB, the entrances map 778 KB and the bar chart 64 KB, each loaded as it comes into view. The full-size PNG is 1.9 MB behind a link. Viewer: 1.03 MB of count and signal data up front, 708 KB of crash data only when Crashes is opened. Drive-it: 49 KB plus map tiles. Nothing is slow. The entrances map could be a third of its size as a 256-colour PNG.
- **The only 404 is the favicon,** on every page. Add a one-line `<link rel="icon" href="data:,">` or a small icon.
- **The GIF plays for ever and cannot be paused** (review 21). Eight frames at 1.4 s; a reader cannot hold 4:30 to study it. The text inside it is about 6 px high at phone width. A row of eight small buttons, or a slider over eight still pictures, fixes both.
- **Colours.** Jam map and drive-it, simulated: moving against standing queue is 68 apart for the common colour blindness and 58 for the other; the weak pair is slow against queue, 18 and 30, where the width step (1.2 against 1.5) is also the smallest. Widen that step to 1.2 against 1.8. Cut-through purple against moving blue is 19 for the common kind; review 21 suggested an outline or dashes for cut-through. The viewer is in section 7.
- **Tap targets.** Text links are 16 to 17 px high (the page's own links, the footer). The answer buttons and the big buttons are fine.
- **Private details.** I searched every published HTML, JSON and GeoJSON file for a drive letter, a user folder, a home path, an email address and the PC's user name: none. The PNGs carry only "Matplotlib version 3.11.2". `build_viewer.py` refuses to publish a page with a Windows user folder in it, which is a good guard. Two things to know, not faults: Jaime's first name is in visible text on the progress page and the driver sheet ("as Jaime described") and in a code comment in the drive-it page; the GitHub account name is in the repository links and in the site's address.

## 9. The builders read live files (finding 4)

Review 25 found this for the experiment arms. The page builders have the same habit, and it matters for the rebuild after r26.

- **The network.** `jam_map.py`, `drive_trips.py` and `run_facts.py` open the path in `run.json`. For `r23_join5_s1` and `r25_bestlocal_s1` that path is main's working network file. Today it is still the adopted network (`c9a7f27f78c2` without the date line). r26 tests three network arms. If one is adopted and main's file is rebuilt before the pictures are drawn from an older run, the pictures are drawn on a network the run never used.
- **Nothing would stop it.** A piece in the run but not in the network is skipped without a count (`if e is None … continue`). A changed junction would simply lose its colour.
- **The stamp is not checked.** The jam map prints "network b54de20c9b74" from `run.json`; it never hashes the file it reads. And the stamp is the raw file hash, date line included: the same network is `b54de20c…` in r23's `run.json`, `4534b862…` in r25's and `1c778c56…` in r26's. So the stamp on the published picture cannot be matched to the lock or to any other run.
- **The route file.** r23's `run.json` names main's working demand file, which has since been replaced by the r25 demand. The reader's cross-check (cars with no trip record = cars waiting in `stats.xml`) still passes, because the two files hold the same cars. A demand arm with different cars would be caught; one with the same cars and different routes would not, and the "few cars reached here" lines and the planned route of the "still waiting" car come from that file.
- **Relative paths.** r25's `run.json` gives its route file as a relative path. `run_reader.py` resolves it against the folder the script lives in, and `run_facts.py` against the folder the command is run from. From a worktree or another folder the first fails cleanly; the second fails with a bare file error.

**Fix.**
1. In `run_reader.Run`, hash the network and the route file the way `rebuild.sha()` does (without the date line) and stop if either differs from the run's record. That needs `experiment.py` to store those hashes; review 25's "new hashes" change is the place.
2. Count the run's pieces that are missing from the network, and stop above zero.
3. Print the date-free hash on the pictures and in the page footer, so it can be matched to the lock.
4. Once runs use frozen copies, write the frozen paths in `run.json` and the page builders need no other change.
5. Until then: draw the r25 pictures before any r26 network arm is rebuilt into main's working file, or pass `--net` with the frozen `net_r26base` copy.

## 10. The brief's questions, in one place

| Question | Answer |
|---|---|
| Does each page show what it claims? | The numbers, yes, for the run it names. The jam map's picture misleads in two ways (sections 3 and 4) |
| Jam colour scale: ratio or density, which window? | Speed ÷ limit between lights; delay ÷ cycle in the last 150 m. Half-hour panels in the PNG, quarter-hours in the GIF |
| Counts and GEH against `results.csv` | Equal for `r23_join5`. The adopted row is `r25_bestlocal` and is not on the pages yet |
| Seeds | Headline: mean of 5, said. Pictures and dots: seed 1, said in the footer only |
| Times | The simulated clock, 3–5 pm; counts scored 4–5 pm |
| Units | Right |
| Stale? | One adoption behind. Run named; no date |
| Edges in the right place and direction | Place yes; direction not drawn |
| Two-way roads | Stacked on one line, worst on top |
| Junction pieces, service roads | Not coloured |
| Red residential stubs | Three pieces now, all the Adams Crescent entrance fault |
| Drive-it: lanes, turns, speeds, signals, teleports | Real positions; speeds within 1.19 of the limit; no signals shown; most moved-on cars unmarked |
| Phone, console, 404s, speed, colours, leaks | Section 8 |

## The five most valuable next actions

1. **Before the rebuild:** add the r25 milestone, change entry and driver row; make the build stop when the run is not the newest milestone; print a build date (section 1b). Then check the rebuilt pages against the table in 1a.
2. **Draw each direction on its own side of the road** (section 3). It is the largest thing the jam map cannot say today.
3. **Stop a stop line from being drawn better than the queue behind it** (section 4, fix 1), and correct the legend sentence.
4. **Have the builders check the network and route file against the run, and stop on a missing piece** (section 9). Draw the r25 pictures before main's network file changes.
5. **Mark moved-on cars from the log, not from the track** (section 6b); fix "last two frames" (section 2).

## Not checked

- A real phone. Nothing was tapped: the stop notes on the drive-it page, the answer buttons, the copy button, the time slider and the crash filters are untested.
- The entrances map and the bar chart of misses, beyond their published numbers matching the site table (30 misses, 17 "plan off", 8 of them on Blackfoot, 9 "held out"). Review 21 checked both.
- The crash layer's points against the City feed, and the signal list.
- The drive-it page that r25 would produce; I checked its inputs (speeds, moved-on cars), not a built page.
- The colour-blindness figures are from a simulation, not from a person.
- The stacked-direction picture I drew is my own emulation of the map's drawing rule for one area, not a crop of the published GIF.
- Reviews 1 to 20 outside their page, picture and legend findings.
- The scripts and screenshots for this review are in the session scratch folder `r26` (a temp folder; copy them if they should be kept).
