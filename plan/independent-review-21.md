# Independent review 21 of the Macleod model: are the public pages correct and honest?

Dec 23, branch `review-21`. Review only: no SUMO was run.

## What I had, and what I did

- **Read first:** reviews 13, 17 and 20 in full (the ones about the pictures and the score rule), the findings lists of all the others, the calibration log to r23, and the sources of the four pages (`docs/index.html`, `docs/model/index.html`, `drive.html`, `drivers.html`, `scripts/jam_map.py`, `run_reader.py`, `build_viewer.py`).
- **Main moved while I worked.** I started on `b2a2f9e` and finished on `a722430`, which adopted the five-node 75 Ave join (r23) and redrew the pictures from `r23_join5_s1`. **Everything below is checked against `a722430`.** Section 9 lists what the update fixed.
- **The live site is main.** The files served at the public address have the same hashes as `docs/` at `a722430` (checked for the model page, the drive page and the jam GIF after the update, and for all 12 files before it).
- **Runs, read-only:** all five seeds of `r23_join5`, with seed 1's 15-minute edge data, trip records, FCD sample, driven routes and log; `r17_len_s1` and `r22_fix_s1` for comparison.
- **Phone view:** each page drawn in a 390-pixel-wide frame in headless Edge. Not on a real phone, and nothing was tapped.

## Summary, ranked

| # | Finding | Page | What to do |
|---|---|---|---|
| 1 | **The jam map's legend does not describe its colours.** Of the 13.5 km drawn yellow ("slow, 50–70% of limit") at 4:30–5:00, 3.4 km is under 30% of the limit and 3.8 km is at 30–50%. 40 red stop-line pieces are not drawn at all, and they hold 11% of all main-road delay, three of them at Macleod & Southland | Jam map | Colour by delay per car, or say the real rule in the legend; draw the hidden pieces |
| 2 | **In the GIF the purple "cut-through street" turns grey** in six of the eight frames, all four 4–5 pm frames among them, the same grey as "few cars reached here". The GIF is the picture on the page; at phone width its legend text is about 6 pixels high | Jam map | Fixed palette for the GIF; move the legend into the page as text |
| 3 | **"23% where it started" and the first step of the chart compare two different yardsticks.** 23% was scored on the old targets, where a perfect model scores about 48%. The same run scored on both gives 25% and 33%. "Tap a point for what it was" does nothing on a phone | Model page | Start the chart at the first score on today's 73 targets; put the notes in the table |
| 4 | **Three things on the model page still describe the 51% model:** the "what the misses have in common" card (36 misses, now 30), the first question ("47 of the 192"), and Elbow's "1,323". The driver sheet gives two different values for the same setting. The times are wrong: the newest entry says "late evening" and was committed at 1:33 pm | Model page, driver sheet | One build step that fills every number from the adopted run; real clock times |
| 5 | **The viewer page calls itself a simulator that tests signal timings, has no link to the model page, and shows 13 of the model's 33 counted roads as "Coming soon".** Its cars-per-hour figure is a median 13% below the model's target for the same road and hour. In crash mode the legend's "20+" is the cells' scale; circles go deep red at 8 | Viewer | Rename, link, widen the box, per-road hour shares, a second legend row |
| 6 | **The colours are not colour-blind-safe.** Green and red are 25 apart for the most common kind of colour blindness (104 for normal vision), yellow and orange 16; for the other kind green and orange are 21 | All three maps | A scale that gets darker as it gets worse; never colour alone |
| 7 | Drive-it: every path is on real, connected roads and every time matches the run to the second. Small faults: "km planned" is 13–28% short, two labels are wrong, the title is cut off | Drive-it | Section 5 |

**The headline is right.** 59% and 74% are the 5-seed means of the adopted arm's own run.

---

## 1. The headline score

The agreed rule: the 5-seed mean GEH<5 of the adopted arm's own run, and nothing else.

| | Page | Recomputed from `r23_join5` seeds 1–5 |
|---|---|---|
| GEH<5 | 59% | 43, 42, 44, 43, 43 of 73: mean **58.9%** (57.5–60.3) |
| GEH<10 | 74% | **73.7%** |
| Adopted arm | "Crash fixes", pictures from `r23_join5_s1` | the log's last line names `r23_join5` as adopted |

- It follows the rule. The log, `results.csv` and the page agree.
- The page gives no range and no "passing in every seed" figure (42 of 73, 58%). Review 20's rule asked for both beside the headline.
- "74% within GEH 10" is 73.7 rounded. Fine.
- "A realistic best is about 70–78%" matches the count audit in the log.

**What is not like-for-like** is the third number and the chart. That is finding 3, in section 6.

## 2. The jam map shows the run it names

Checked against `r23_join5_s1`, which is seed 1 of the adopted arm.

| On the picture | From the run's files |
|---|---|
| "1,909 of 60,799 cars were still waiting" | 60,799 wanted to travel, 1,909 never got in |
| "309 had been driving for over 20 minutes" | 309 |
| Badges at 5:00: 1,560 Elbow Dr, 349 Adams Cres | Elbow Dr 1,309 + the loop link 251 = 1,560. Adams Cres 318 + 94 Ave 31 = 349 |
| Waiting at 3:30, 4:00, 4:30 | 307, 763, 1,347 (the same in the panel titles) |
| Dots: 43 green, 10 amber, 20 red | 43, 10, 20 for seed 1 |
| Time windows and clock labels | correct (as review 13 found) |

So the numbers are right, and the dots are one seed of five (43 of 73 is 58.9%, by chance the same as the mean).

**Are the jams where the simulation jams?** Mostly. I ranked main-road pieces by time lost (vehicle-hours, 4:30–5:00) and looked up the colour each is drawn in.

| Drawn as | Share of main-road delay |
|---|---|
| Red | 38% |
| Orange | 19% |
| Yellow | 23% |
| Green | 8% |
| **Not drawn** | **11%** |

- Of the 25 pieces with the most delay, 19 are red, 1 orange, 2 yellow and **3 are not drawn**: `459807829#0` (Macleod southbound), `459807827#0` (Southland Drive SW) and `202588225#0` (Southland Drive SE). All three are the last piece before the stop line at Macleod & Southland, the model's worst junction.
- The red on the picture is real: Macleod southbound at Southland and north of 42 Ave, Elbow Drive north of Sifton, Bonaventure Drive, 42 Avenue SE, Blackfoot at 58 Ave. Each is in the top 25.

## 3. The jam map's legend is not the rule the map uses (finding 1)

**The legend:** free (≥70% of limit), slow (50–70%), crawling (30–50%, filling), jammed (<30%, full).

**The code** (`jam_map.py`, in `draw`): on a main road the speed class is then capped by how full the road is. Under 15% occupied, nothing worse than yellow. Under 25%, nothing worse than orange. A red piece under 60 m that ends at a signal is skipped.

That was added for a good reason (review 13: a red light read as a jam). But the legend still gives speed bands, and a reader takes yellow to mean "50–70% of the limit".

| 4:30–5:00, main roads, 78 km | By speed alone | As drawn |
|---|---|---|
| Green | 57.3 km | 57.3 km |
| Yellow | 6.3 km | **13.5 km** |
| Orange | 4.1 km | 3.1 km |
| Red | 10.6 km | **3.5 km** |
| Not drawn | – | 0.85 km (40 pieces) |

- Of the 13.5 km of yellow, 3.4 km moves at under 30% of the limit and 3.8 km at 30–50%. More than half the yellow is outside the band the legend gives it.
- Of the 3.1 km of orange, 2.8 km is under 30%.
- Example: `32218417`, Macleod southbound, 175 m, 5 lanes, 31% of the limit, 9 vehicle-hours lost in the half hour. It is yellow, "slow".
- The hidden pieces are drawn as nothing, so the background street shows through and the worst 60 m before a stop line looks like an empty road.

**Fix.**
1. Best: on a piece that ends at a signal, colour by delay per car against the cycle (review 13's proposal: under half a cycle, up to one, up to two, over two). Both numbers are in the edge data. Keep speed ÷ limit away from signals. Then the legend can say what it means in plain words: "one light or less", "two lights", "more than two".
2. Until then, make the legend true: "moving", "slowing (or slow but not full)", "queue forming", "standing queue", with the footer giving the rule.
3. Never skip a piece. Give a short stop-line piece the colour of the piece behind it.
4. Add one line under the title, as review 13 suggested: "3.5 km of main road has a standing queue at 4:30 (0.7 km at 3:00)".

## 4. The GIF, and the map on a phone (finding 2)

- **Purple is lost.** The legend swatch for "cut-through street" is `#7b3fbf` in the PNG. In six of the eight GIF frames, including all four 4–5 pm frames, it is grey, about `#6c737e`, and so are the purple streets. "Few cars reached here" is a dashed line in almost the same grey. Only frames 1 and 3 keep a purple, and frame 1's is muddy. The frames are reduced to 256 colours one by one, and purple seldom makes the cut.
- **The GIF is what the page shows.** At 390 wide the picture is about 300 pixels across, so the legend text is about 6 pixels high and the footer smaller. The caption under it explains four colours and the tags. It does not mention purple, the triangles, the dashed lines or the dots.
- The GIF cannot be paused, and each frame shows for 1.4 seconds.
- Both directions of a road still overlap (review 13). On the phone picture one direction of Macleod hides the other.
- The subtitle says "macleod/macleod.net.xml", which is every network there has ever been.

**Fix.**
1. Build one palette from all frames plus the legend colours and use it for every frame (`quantize(palette=...)` with dithering off).
2. Put the legend in the page as HTML under the picture, all eight entries, in the page's own type size. Crop it from the GIF.
3. Show the four 30-minute panels as a swipeable row or a slider in place of the auto-playing GIF.
4. Print the run's network hash in place of the file name.

**Two pictures, one disagreement.** The entrances map rings one entrance (Elbow Drive, 1,309 waiting). The jam map badges two groups (1,560 and 349). Adams Crescent's 318 and the Elbow loop link's 251 have no ring because they are not edge entrances, but the caption says "red ring = cars that never got onto the map". Ring every start point with 20 or more, as the jam map does.

## 5. Drive-it: real roads, right times (finding 7)

Checked all 10 trips on the page against the run.

| Check | Result |
|---|---|
| Every edge of each driven route is in the adopted network | 9 of 9 driven trips, 0 missing |
| Each edge connects to the next | 0 broken links in 491 edges |
| Page path against the car's recorded positions | within 0.7 m at every point |
| Time on the road, time stood still | equal to the FCD and the trip record to the second, all 9 |
| "Wanted to leave", wait outside | equal to the trip record |
| The "still waiting" car's planned route | 106 edges, all in the network, all connected, 0.6 m from the drawn line |
| Header: 1,180 sampled, 1,104 arrived, 76 still driving, about 38 more never in | 1,180 in the FCD; 38 is 2% of 1,909 |

So the routes are real and the numbers are honest. The page now does what reviews 13 and 17 asked: wait outside, unfinished trips, red stops.

**Small faults.**
- **"km planned" is short.** The plan length adds up the road pieces and leaves out the distance inside junctions; "km done" comes from the trip record, which includes it. For the Southland trip the driven length is 7.99 km and the same route's pieces add to 6.22 km (28% short); for the Heritage trip 6.61 against 5.84 (13%). Before the redraw this showed as "8.3 of 6.6 km done". Today it shows as "0.2 of 6.2 km done" and "5.8 km planned". Use the route's length with junctions for both.
- **Labels.** "Blackfoot northbound, end to end" starts on Heritage Drive and ends at 46 Ave (review 13, still there). One random trip reads "Blackfoot Tr SE → Blackfoot Tr SE"; its first road is an unnamed ramp. The unluckiest trip says "via side streets" and never leaves Elbow Drive.
- **The unluckiest trip needs one more sentence.** It spent 74 minutes covering 220 m of Elbow Drive after 32 minutes outside. That is the model's Elbow entrance fault, not a street. The footer says so in general; the card should say so.
- **The "still waiting" car's plan is odd:** Elbow Drive north to Southland Drive SW by way of Lansdowne Avenue, Crescent Boulevard, 4 Street, 50 Avenue and Macleod, when Elbow Drive runs straight there. It is what the trip table holds, so it is honest, but it is a poor advertisement and a demand finding for the helper.
- **Phone.** The layout fits. The title is cut to "Macleod … › Drive along · r23_joi…". The grab bar still does nothing, so the map is the top half of the screen and the trip list scrolls inside the bottom half (review 13).

## 6. The model page (findings 3 and 4)

### 6a. The start of the chart is on a different yardstick

- "23%" is the keep-clear round of Dec 22: 3 seeds, the old targets. The count audit found a perfect model would score about 48% on those targets.
- The next point, "Turn bans back, 33%", is on the audited targets. The log scored that one run both ways: **25% on the old targets, 33% on the audited ones.** So 8 of the first 10 points of rise are the change of targets.
- The chart's note for the first point does say "earlier count targets". It is a hover note. On a phone a tap shows nothing, so "Tap a point for what it was" is an instruction that does not work. The table under the chart has no notes column.
- The points up to "4 St turn out" are 3-seed means; from "5-run scoring" on they are 5-seed means. The page does say when that changed.
- "Each point is one adopted change." Two of them (pushy drivers +3.3, late merging +3.8) were neutral by the seed rule and pass only as a pair. The log now says this; the page does not.

**Fix.** Start the chart at 33% and say "first score on today's 73 count sites". Keep 23% as a sentence: "an earlier version scored 23% on a rougher set of counts, which is not comparable". Replace the third headline number with "42 of 73 pass in every one of the 5 runs". Add a "What it was" column to the table and drop the tap instruction, or make a tap fill a line of text under the chart.

### 6b. Numbers left over from the 51% model

| On the page | Where it is from | Adopted model |
|---|---|---|
| "only 2 of 36 are over the count" and the bar chart | `r17_len` | 30 misses, 1 over. "8 of these 17 on Blackfoot" is still right |
| "This causes 47 of the 192 cars that get stuck" | `r17_len_s1`, before the pushier drivers, which were adopted to cut exactly this | 186 moved on in `r23_join5_s1`; the wrong-lane share has not been recounted |
| Elbow Drive "1,323 over the 2-hour run" | `r17_len_s1` | 1,309, as the entrances map beside it says |
| Driver sheet: 192 moved on, 22 hard brakings | `r17_len_s1` | not recounted; only the crash row was updated |
| Footer: "Pictures from run r23_join5_s1" | – | true for three pictures, not for the bar chart |

- **Driver sheet, same setting, two values.** "Getting into the right lane … Setting: strategic 1 (default)" and, six rows down, "strategic 0.3 (since Dec 23)". The adopted value is 0.3 (`DRIVER_VTYPE`). The first row's description ("move into their turning lane well ahead") is the old behaviour.
- **Times.** The chart and the "What changed" list say "noon" for a result logged at 10:06 am, "evening" for 10:45 am, "afternoon" for 10:21 am and "late evening" for 1:33 pm. The earlier entries carry real clock times. A reader at 2 pm sees news from tonight.

**Fix.** `build_viewer.py` already takes the run name. Have it also redraw the bar chart, recount the driver sheet's table and the question text from that run, and stop if any number in the page text is typed by hand where the run can supply it. Take the times from the run's `results.csv` row.

### 6c. Things that are right

- The "Where the cars come from" figures: 11 entrances, 20,635 an hour at the edge and 11,203 inside (65% and 35%, "about two-thirds"), 867 an hour at Elbow Drive.
- "The score held at 59%" and "16 to 22 crashes per run, from 31 to 37".
- The two failed joins (r20, r21) never reached the page as a score. The older line "a fix … is being tested" now sits under an entry that closes it.
- At 390 wide nothing overflows; the cards, the chart and the answer boxes all fit.

## 7. The viewer page (finding 5)

This is the page at the site's root, the City-data map.

- **What it says it is.** The title is "Calgary Signals · traffic simulator" and the description "find hotspots and test traffic-light timing changes". It shows counts and reported crashes. Nothing on it simulates or tests anything. The header says "first draft", a chip says "Macleod Trail · building", and a tile says "grade, after calibration".
- **No way to the model.** The model page links here. This page has no link to the model page, the score or the jam map. Someone who opens the root address never learns a model exists.
- **"Coming soon" covers roads the model already has.** The page lights up roads with a point inside a box that stops at longitude −114.052 and latitude 51.016. The model's network is wider. Of the model's 33 counted road sections, 13 are grey "Coming soon": every Blackfoot section tested (2, 3, 4, 8), Elbow 3 to 6, Sifton, Heritage 5, Southland 8, 58 Ave 3, Macleod 12. One more (58AVS2) is missing from the data file.
- **Two different "counts" for the same road and hour.** The page spreads each road's daily count over the day with Macleod's shape (8.0% of the day in 4–5 pm). The model uses per-road shares since the count audit. For the 29 two-way sections both have, the page's 4–5 pm figure is a median 13% below the model's target: Heritage 4 is 1,749 against 2,134 cars an hour, Blackfoot 3 is 2,782 against 3,290, Macleod 16 is 4,213 against 3,800.
- **Legend, traffic:** "Cars per hour (both ways)", 0 to 6,000+. Correct: the counts are two-way. Glenmore is 7,600 to 11,600, so all of it sits at the top colour.
- **Legend, crashes:** one bar, "Crashes a year (cells; circles per signal)", 0 / 7 / 14 / 20+. Cells use that scale. Circles reach the top colour at 8 a year. A deep red circle reads as 20+.
- **Crash numbers:** "last 5 years" is right (the file runs Dec 22, 2021 to Dec 22, 2026), and the note about what the feed is and is not is good.
- **Phone:** fits. The "Rest of Calgary · coming soon" label is cut off at the right edge.

**Fix.**
1. Title "Calgary traffic counts and crashes". Description to match. One button at the top: "The traffic model: 59% of counts matched".
2. Take the lit area from the model's count sites, not from the download box.
3. Ship the per-road hour shares in `profiles.json` and use them, so both pages give the same number for a road at 4:30.
4. Two legend rows in crash mode: cells 0 to 20+, circles 0 to 8+.

## 8. Colours (finding 6)

The same four colours are used on all three maps: `#2f9e5a`, `#e9c43b`, `#ef7a2e`, `#b3261e`. I ran them through the standard colour-blindness simulation and measured how far apart they end up (a difference under about 25 is hard to tell on a thin line; for normal vision the closest pair, orange and red, is 34 and the rest are over 45).

| Pair | Red-green blind, common kind (deutan) | Other kind (protan) |
|---|---|---|
| Green – red (free against jammed; a pass dot against a fail dot) | **25** | 29 |
| Yellow – orange | **16** | 29 |
| Green – orange | 40 | **21** |
| Dark theme: orange – red | **19** | 31 |

- The scale does not get steadily darker: yellow is the lightest, green and orange are nearly the same lightness, red is darkest. So lightness cannot stand in for hue.
- In the viewer the colours are blended into a continuous ramp, which makes it worse between the stops.
- The count-site dots use green, amber and red with nothing else to tell them apart.

**Fix.**
1. A scale that darkens as it worsens. One I tested: blue `#2c7fb8`, yellow `#f0c419`, orange `#e66101`, dark red `#6b0f1a`. Every pair is over 55 apart for both kinds except yellow against orange, which is 24 for deutan and 37 for protan, so also apply item 2. It puts the free colour close to the cut-through purple, so draw cut-through as an outline or a dashed line.
2. A second cue: line width by class (the worst is the thickest), and for the dots a tick, a dash and a cross inside.
3. Check any final choice with a simulator before it ships; I tested one candidate only.

## 9. What the update to `a722430` fixed, and what it left

I had written findings against `b2a2f9e`. Checked again on `a722430`:

| Finding on the old pages | Now |
|---|---|
| Pictures were from `r17_len_s1` (51%, old drivers) under a 58% headline. The Southland Drive west queue on the map (241 waiting, 73 vehicle-hours lost) was gone from the adopted model (25 vehicle-hours, no badge) | **Fixed.** All three pictures are from the adopted arm |
| Main built the 49.6% network: four-node join in `build_network.py`, the lock at `6de98a35…`, the signal file for the broken junction | **Fixed.** Five-node join, new lock, and the log says the rebuilt hash equals the tested arm's. I did not re-hash it |
| "A fix for the crash glitches … is being tested" as the newest line | **Fixed** by the new entry above it |
| Headline 58% (`r19_late`, 57.8%) | **Updated** to 59% from `r23_join5`. Both followed the rule |
| "8.3 of 6.6 km done" on a drive-it card | **Gone from view**, because that trip is no longer shown. The cause is still there (section 5) |
| Legend against colours, hidden stop-line pieces | Still there, new figures in section 3 |
| GIF purple turns grey | Still there (it was all 8 frames; now 6) |
| 23% yardstick, tap notes, wrong times | Still there, and a new "late evening" was added |
| Misses card, question text, Elbow 1,323, driver sheet "strategic 1" | Still there |
| Viewer page: all of section 7 | Untouched |
| Colours | Untouched |

## 10. Spot check: the junction adopted an hour ago

No review has looked at the five-node Macleod & 75 Ave junction as built. From the adopted network and seeds 1 to 3 of `r23_join5`, 4–5 pm:

| | Value |
|---|---|
| Junction | one signal, four approaches, shortest 45 m. Review 20's out-and-back test finds only the known stub at 58 Ave & 1A Street |
| Macleod southbound (count 2,885) | 2,721, 2,770, 2,705 |
| Macleod northbound into it | 1,632 to 1,641 (MACLEOD15 N count 1,606) |
| 75 Ave eastbound | 101 cars, all served, about 55 s wait each |
| Frontage road | 3 cars |
| Cars moved on at the junction, crashes at it (seed 1) | 0 and 0. 11 of the run's 19 crash lines are still on 39 Ave SE (`-254096346#4`) |

It works. Two things to tidy:

- **The plan is 95 / 14 / 14 / 11.** 75 Ave and the frontage road each get their own phase, 33 seconds of the cycle with the yellows, for 101 and 3 cars an hour. Macleod's green fell from 118 to 95 s. That still clears today's flow, but the margin is about 3,600 against 2,885. Review 20 asked for the two side legs to run together.
- **`timings_estimated.csv` gives this junction Y = 2.19, the highest of all 74 signals, flagged oversaturated**, while the run shows no queue to speak of. Either the estimator's figure is wrong for joined junctions or the plan is far from what it thinks it built. Worth ten minutes before the next refit sizes greens from Y.

## The five most valuable next actions

1. **Make the jam map's legend true and stop hiding pieces** (section 3). It is the picture the page leads with.
2. **Fix the GIF palette and move the legend into the page** (section 4). Small change, and it is what a phone reader sees.
3. **Start the score chart on today's targets, replace "23% where it started", and put the notes where a tap can reach them** (section 6a).
4. **One build step for every number on the model page and driver sheet, with real times** (section 6b).
5. **Viewer page: honest title, a link to the model, the model's own area and hour shares** (section 7). Then the colour scale on all three maps (section 8).

## Not checked

- A real phone, dark mode, and anything that needs a tap: the stop tooltips on the drive page, the answer buttons, the copy button.
- That SVG hover notes do nothing on a tap: this is from how phone browsers treat them, not from a test.
- The lock hashes on `a722430` against a fresh rebuild.
- The crash layer's point data against the City feed, and the signal list.
- The 15-minute GIF frames one by one; I checked the 30-minute panels, the 5:00 frame and every frame's legend colours.
- The colour-blind figures are from a simulation of one candidate palette and the current one, not from a person.
- The scripts for this review are in the session scratch folder `r21` (a temp folder; copy them if they should be kept).
