# Review 7: audit of the counts themselves

Reviewer: a fresh session on the PC, Dec 22. Read-only. No SUMO runs.

Earlier reviews checked the network, the demand and the signals against the counts. This one checks the counts: what each number is, when it was measured, how it was turned into a 4–5 pm target, and whether it describes a normal weekday.

## What I had, and what I did

- **Read:** `plan/calibration-log.md`, `plan/validation.md`, review 4, `scripts/fetch_data.py`, `scripts/build_demand.py`, and the demand helper's `fetch_tmc.py`.
- **Data in the repo:** `sim/macleod/count_sites.json` (the 73 targets on main), the helper's `count_sites.json` (the same sites with direction splits from turning counts), the four flow maps in `data/raw/`, the two Macleod station files, and the helper's `tmc.json` (190 turning counts).
- **Data fetched:** daily totals and the 3–4, 4–5 and 5–6 pm volumes for every day, 2015 to Nov 2026, at 12 City permanent stations (`vuyp-sbjp`, six grouped queries). Four are in or beside the network (Blackfoot north of 42 Av, Macleod north of 53 Av, Macleod north of Heritage, Fairmount). The rest are for season, weekday and year factors (Glenmore causeway, Glenmore at Richard Rd, 14 St NW, Anderson, Crowchild, Ogden, 162 Av). Also the dataset descriptions of the flow maps.
- **Run used for "current misses":** `runs/exp/kc_s1..3` (keep-clear round, 3 seeds, scored 4–5 pm). It is the last full-demand score in the log.
- Scripts are in my scratchpad, not the repo.

One correction to the brief I was given: the model is not yet at 85%. The log's latest honest score is 23% within GEH 5. 85% is the goal.

## Summary

**The counts are mostly sound. They do not explain the current misses.** On the last scored run 55 of 73 directions miss GEH 5. With every target corrected as below, 4 of those 55 would pass, and 11 of the 18 current passes would fail. 52 of the 55 misses are below their target, at a median 63% of it. The corrected targets add up to 4% more traffic than today's, not less. The model is short of cars; the targets are not too high.

**But the targets cap the score.** A perfect model, scored against today's targets, would fail many of them:

| Targets | Off by more than GEH 5 from the audited value | Best possible score |
|---|---|---|
| Main (`count_sites.json`, 50/50 splits) | 38 of 73 (15 by more than GEH 10) | about 48% |
| Helper branch (splits from turning counts) | 16 of 73 (3 by more than GEH 10) | about 78% |

Neither reaches 85%. The split fix (review 4) removes most of the gap. What is left is new in this review: the daily-to-hourly factor.

| # | Finding | Sites touched | Kind |
|---|---|---|---|
| 1 | The share of the day that falls in 4–5 pm (8.16%) is Macleod's. It is applied to every other road. Heritage, Blackfoot and north Elbow peak harder: 9–10% | 9 sections well supported, about 20 directions | Target level |
| 2 | The 50/50 split is wrong at 25 directions. Confirmed independently; my splits match the helper's | 25 directions | Known (review 4), not yet on main |
| 3 | Bad targets explain about 4 of the 55 current misses | — | Accounting |
| 4 | The Macleod-north-of-Heritage station was dead for 161 days of 2019 and the zero days were kept. Southbound targets at MACLEOD15, 16 and 17 are 5–6% high | 6 directions | Bug |
| 5 | One target for a long section whose flow changes along it. MACLEOD16 southbound falls from about 2,650 to 2,100 between Heritage and Southland; the target is 2,780 | MACLEOD16, MACLEOD17, 58AVS2B, 58AVS3 | Target placement |
| 6 | Turning counts: 80 of 190 are from the school summer break, but summer costs only 4–5% at 4–5 pm. 14 counts should be dropped. 2022 counts read 7% low | 14 excluded, 29 from 2022 | Turning counts |
| 7 | Mixed years: Glenmore is the 2024 map, the rest 2019. The 4–5 pm hour in 2025 is back at its 2019 level, so no year factor is needed. GLENMORE8 jumped 10% in one map year | 6 directions | Year |
| 8 | Glenmore is split 50/50. Measured: 53–57% eastbound | 6 directions | Split |
| 9 | Smaller items and things checked and found fine | — | — |

## What each count is

### The 73 link targets (37 road sections)

| Question | Answer |
|---|---|
| Source | City flow maps: 2019 (`qeqv-tb2c`) for 34 sections, 2024 (`cauu-7hnw`) for the three Glenmore sections |
| Type | Not a count. The map is the City's estimate for each section, built from short counts and adjusted with the permanent stations. The City does not publish which count, where in the section, or on what date |
| Units | Vehicles in 24 hours, both directions together, rounded to 1,000. The 2019 map calls it Average Annual Weekday Traffic, "adjusted for seasonal variation to represent the average weekday". So season, Stampede and holidays are already averaged out |
| Year | "2019" is the map's year. The 2024 map's own description says it is "based on 2023 data and may reflect prevailing conditions including construction, detours" |
| Hour conversion | Daily count × share of the day in 4–5 pm. The share comes from the two Macleod stations' 2019 profile: 8.16% two-way |
| Direction | Macleod: the station's north/south split. All other roads: 50/50 |
| COVID | None. No link target uses 2020 or 2021 |
| Holiday, weekday | Not applicable to an annual average |

Two things in that table carry the risk: the hour conversion (finding 1) and the unknown count location inside a section (finding 5).

**The map and the stations agree on the daily number.** Where a station sits on a counted section, the map matches it:

| Section | Map, 2019 | Station, 2019 weekdays |
|---|---|---|
| MACLEOD13A (station north of 53 Av) | 47,000 | 46,500–47,200 |
| MACLEOD15 (station north of Heritage) | 58,000 | 57,500 |
| BLACKF2A (station north of 42 Av) | 34,000 | 33,700 |

So the daily counts are good. The errors are in what is done with them.

### The 190 turning counts

| Question | Answer |
|---|---|
| Source | CalTRACS, one study per junction: the newest weekday study since 2015 that covers 4–5 pm |
| Type | A single day, counted by camera or by hand. 33 are 24-hour studies; 157 are 6-hour studies (7–9, 11–1, 4–6) |
| Units | Vehicles per hour by approach and movement, trucks included |
| Years | 2015–19: 66. 2020–21: 4. 2022: 29. 2023–26: 91 |
| Months | June 45, July 27, August 43, September–November 57, February–May 18 |
| Weekdays | Mon 39, Tue 50, Wed 37, Thu 38, Fri 26 |
| Day flags | 80 in the school summer break (Jun 27–Aug 31). 6 in Stampede. 5 on the Friday before a long weekend. 4 COVID (the City's note says so). 6 during the October 2025 teacher strike (City note). 4 the Thursday before Canada Day. 8 the Tuesday after a long weekend |
| City notes that matter | Construction (3), a leg closed (1), a hail storm (1), an incident on Glenmore (1), a train backing up one leg (1) |

80 of them touch one of the 37 counted sections. The full list is in the appendix.

## The factors, measured

All from the City's permanent stations, 2015–2026 without 2020–21. Each is the 4–5 pm two-way volume on that kind of day, divided by the same station's normal day in the same year. Normal day: Tuesday to Thursday, January–June or September–November, no holiday near. The number is the median over the stations; the range is across stations.

| Kind of day | 4–5 pm volume vs normal | Range | Days |
|---|---|---|---|
| June before school ends | 1.01 | 0.97–1.02 | 1,300 |
| Last days of June (school out) | 0.97 | 0.89–1.01 | 200 |
| July outside Stampede | 0.96 | 0.87–1.01 | 1,100 |
| Stampede weekdays | 0.97 | 0.83–1.02 | 430 |
| August | 0.95 | 0.87–1.00 | 1,000 |
| January, February | 0.95 | 0.91–0.97 | 2,800 |
| March | 0.97 | 0.90–0.99 | 1,500 |
| Monday (not summer) | 0.96 | 0.91–0.99 | 2,200 |
| Friday (not summer) | 0.97 | 0.84–1.05 | 2,500 |
| Friday before a long weekend | 0.91 | 0.73–1.05 | 430 |
| Thursday before a Friday holiday | 0.99 | 0.97–1.05 | 100 |
| Tuesday after a long weekend | 0.98 | 0.95–1.01 | 530 |
| Teacher strike, Oct 6–28 2025 | 0.99 | 0.93–1.02 | 128 |
| Christmas break | 0.75 | 0.49–0.99 | 530 |

- Summer matters less than review 4 feared. At 4–5 pm it is 4–5% on the big roads. Blackfoot: 0.94–0.96. Macleod: 0.95–1.00. It is larger on small roads: Fairmount 0.87–0.89.
- Stampede is no different from the rest of July.
- The long-weekend Friday is the worst ordinary day: 0.86 on Blackfoot, 0.96–0.98 on Macleod.
- The teacher strike left the 4–5 pm volume unchanged.
- **Day-to-day noise.** On normal days the 4–5 pm volume at one station varies by 4–7% (one standard deviation) two-way, and 4–10% per direction. A single-day count carries that noise whatever its date. At 2,500 cars an hour, 5% is GEH 2.5.

**Year, 4–5 pm volume against 2019** (Blackfoot, Glenmore causeway, 14 St NW, Ogden Rd):

| 2015 | 2016 | 2017 | 2018 | 2019 | 2020–21 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.02 | 1.01 | 0.98 | 0.99 | 1.00 | 0.67–0.92 | 0.93 | 0.955 | 0.975 | 1.00 | 0.97 |

- Daily totals were 5–8% under 2019 in 2024 and about 3% under in 2025 (Blackfoot, Glenmore causeway). The peak hour has recovered fully and the rest of the day has not.
- So the 2019 maps can be used for a 2025 base year as they are. 2022 counts need × 1.075 if used as absolute numbers.
- On the two COVID count days: Mar 16, 2021 was 0.76 of 2019, Nov 4, 2020 was 0.85.

**Share of the day in 4–5 pm, two-way, by road** (station, normal days):

| Road | Share | Split at 4–5 pm |
|---|---|---|
| Macleod north of 53 Av, 2019 | 8.1–8.2% | 41 / 59 southbound |
| Macleod north of Heritage, 2019 | 7.7–7.8% | 36 / 64 southbound |
| Glenmore causeway, 2024–25 (2019: 7.8%) | 8.1–8.2% | 57 / 43 eastbound |
| 14 St NW, 2019–26 | 8.4–8.6% | — |
| Anderson Rd, 2024–26 | 9.2–9.6% | 37 / 63 westbound |
| Blackfoot north of 42 Av, 2019 and 2024–26 | 9.8–10.1% | 45–48 / 52–55 southbound |
| Fairmount, 2019 and 2024–26 | 10.3–11.1% | 26–34 / 66–74 southbound |
| Ogden Rd, 90 Av SW, Southland west | 10–11% | — |

## 1. The 4–5 pm share is Macleod's, used for every road

**Where:** `build_demand.py`, `hourly_shares()`, line 89 onward: "Average shape over all station-directions". The stations are the two on Macleod. Every non-Macleod target is the daily count × 8.16%.

Macleod is the flattest road in the area: it is full for hours, so no single hour holds much of the day. Roads that feed commuters home peak harder. The table above shows it at every station that is not Macleod or Glenmore.

**Check against the turning counts.** For each section I took every turning count on it, read the two-way flow on the leg that lies along the section, corrected each for its date (the stations' volume on that exact day against a normal day, and the year index), and divided by the two-way target. Median by road:

| Road | Sections | Corrected turning counts ÷ target | Implied share |
|---|---|---|---|
| Heritage | 4 (20 legs) | 1.19 (sections 1.12, 1.18, 1.20, 1.41) | 9.7% |
| Elbow | 4 (30 legs) | 1.12 (0.96, 1.12, 1.12, 1.47) | 9.1% |
| Blackfoot | 7 (16 legs) | 1.09 (1.03–1.35); the station says 1.13–1.19 at BLACKF2A | 8.9–9.8% |
| 42 Av | 3 | 1.08 | 8.8% |
| Sifton | 1 | 1.07 | 8.7% |
| Southland | 4 (20 legs) | 0.99 | 8.1% |
| 58 Av | 3 | 0.99 | 8.1% |
| Macleod | 7 (35 legs) | 0.97 | 7.9% |
| Fairmount | 1 | 0.97 | 7.9% |

Review 4 found the two-way totals right "on median". That holds: the median road is near 1.0. But Heritage and Blackfoot are not median roads, and they carry a third of the targets.

**The well-supported cases** (three or more legs all on the same side of the target, or a station):

| Section | Two-way target | Evidence, two-way, corrected | Low by |
|---|---|---|---|
| HERITAGE4 | 1,796 | 2,270–2,540 (3 legs, 2025–26) | 26–41% |
| ELBOW3 | 1,306 | 1,680–1,960 (3 legs, 2026) | 29–50% |
| BLACKF8 | 1,958 | 2,310–2,650 (3 legs, 2024–26) | 18–35% |
| HERITAGE5 | 1,550 | 1,770–2,080 (4 legs, 2018–26) | 14–34% |
| HERITAGE2 | 1,470 | 1,660–1,870 (8 legs, 2022–24) | 13–27% |
| BLACKF2A | 2,776 | 3,130–3,310 (station, 2019 and 2024–26) | 13–19% |
| HERITAGE3 | 1,714 | 1,750–2,210 (5 legs, 2022–25) | 2–29% |
| ELBOW6 | 2,122 | 2,160–2,820 (7 legs, 2018–25) | 2–33% |
| BLACKF4, 5, 6, 7 | 3,020–4,734 | 2–4 legs each | −1% to 22% |

ELBOW3 is far enough off that the daily count itself (16,000) is in doubt. A 24-hour study at 36 Av (Nov 4, 2026) is there to check it against.

**What it costs.** After the split fix, 16 targets are still off by more than GEH 5. 12 of them are level errors from this finding. The largest: ELBOW3 B (671 → about 1,120), BLACKF8 B (1,327 → about 1,940), HERITAGE4 B (1,144 → about 1,680).

**Fix.**
1. In `hourly_shares()`, replace the single share with one per road:

   | Road | 4–5 pm share, two-way | Source |
   |---|---|---|
   | Macleod, Glenmore, Southland, 58 Av, Fairmount | 8.2% (as now) | Stations; turning counts 0.97–0.99 |
   | Blackfoot | 9.5% | Station 9.8–10.1%; turning counts 8.9% |
   | Heritage | 9.7% | Turning counts, 20 legs |
   | Elbow south of Sifton, 42 Av, Sifton | 8.8–9.1% | Turning counts |
   | BLACKF2A | Use the station: 1,500 north, 1,740 south | Station on the section |

2. Better, where a section has three or more date-corrected legs, take the level from them and keep the daily count as a cross-check. Print both.
3. ELBOW3: check the daily count against the 24-hour study before trusting either.
4. `plan/validation.md` says the flow-map target at Blackfoot north of 42 Av (1,388) agrees with the station northbound, and concludes the miss there is not a bad target. Northbound, yes. Southbound the station says 1,660–1,800, so that target is low by GEH 7–9.

## 2. The 50/50 split (review 4's finding 1), confirmed

I recomputed the splits a different way from review 4 and the helper: by geometry from the City's section lines, not by walking the network. Results agree with the helper's `count_sites.json` to within a few points on every section. 25 of the 73 main targets move by more than GEH 5 on the split alone.

- **Still open:** main's `count_sites.json` and `counts.edgedata.xml` are the 50/50 ones. Every score in the log is against them.
- **Glenmore** has no split in either file (finding 8).
- **Macleod's split changes along the road** (finding 5). It is 36/64 at the Heritage station and about 42/58 by Southland.

## 3. How many current misses are bad targets

Run: `kc_s1..3`, mean flow per site over the three seeds, 4–5 pm.

| | Against main's targets | Against the helper's | Against audited targets |
|---|---|---|---|
| Within GEH 5 | 18 of 73 | 10 | 11 |
| Within GEH 10 | 34 | 31 | 27 |

Of the 55 misses against main's targets:

| | Sites |
|---|---|
| Would pass against the audited target | 4: ELBOW5 A, SOUTHL8 A, SOUTHL7 A, BLACKF6 A |
| Improve by GEH 5 or more, still fail | 7: BLACKF3 A, BLACKF4 A, BLACKF5 A, MACLEOD16 S, 58AVS2B B, SOUTHL6 B, 42AVS2B A |
| Unchanged or worse | 44 |

Of the 18 passes, 11 fail against the audited target. They passed because a wrong target happened to sit near a wrong flow. BLACKF7 is the clearest: the model puts 1,525 and 1,609 on it, the 50/50 targets are 1,510 each, and the real road carries about 930 north and 2,400 south.

**So: about 4 of 55 misses (7%) are explained by bad targets.** The rest are the model. Two things follow.

- The score against today's targets flatters the model slightly. Against audited targets it would read about 15%, not 25%.
- The big shortfalls sit where the targets are, if anything, too low: Blackfoot southbound north of Heritage (the model carries 46–670 where 1,700–4,000 drive) and Glenmore westbound (1,300–2,300 against about 3,700–5,600).

The audited targets are estimates. Most rest on single-day counts with 5% noise each. Treat a site's audited number as good to about GEH 3, and the totals above as good to within two or three sites.

## 4. A dead station in the Macleod profile

**Where:** `fetch_data.py`, `fetch_profiles()`.

The station north of Heritage stopped reporting on July 1, 2019. The dataset has rows for the rest of the year with a volume of zero. 161 of its 365 days are all zeros. `fetch_profiles()` keeps them, takes the median of each 15-minute bin over all weekdays, and takes the median daily total the same way. With 45% of the days at zero, each median lands low in the real days' range, by a different amount for each bin and each direction.

| | Used in the targets | From the 139 working weekdays |
|---|---|---|
| 4–5 pm northbound, share of the day | 2.87% | 2.77% |
| 4–5 pm southbound | 5.25% | 4.96% |
| Two-way | 8.12% | 7.73% |

The effect on the targets, which use this station for everything south of Glenmore:

| Site | Target now | Corrected | Station on the section |
|---|---|---|---|
| MACLEOD15 S | 3,042 | 2,879 | 2,855–2,875 |
| MACLEOD15 N | 1,665 | 1,604 | 1,591–1,614 |
| MACLEOD16 S | 2,780 | 2,631 | — |
| MACLEOD17 S | 2,832 | 2,681 | — |

- Each is GEH 3 on its own, so it does not flip a pass. But these are the corridor's headline numbers.
- The hold-out check is not affected. `validate.py` drops zero days, and its reference at this station (2,853 southbound) is right. Only the calibration target (3,042) is high.
- The station north of 53 Av has 35 zero days. Its shares come out right all the same (8.16% against 8.14–8.20%).
- The 3–4 pm and 5–6 pm targets are distorted the same way.

**Fix.** In `fetch_profiles()`, drop any day with a zero 15-minute bin between 7 am and 9 pm, as `validate.py` already does for its references. Drop statutory holidays too. Then rebuild `profiles.json` and the targets.

## 5. One number for a section whose flow changes along it

The flow map gives one number per section. The model places it at the section's midpoint by length. The City's count was taken somewhere in the section, not published. On a short section between two junctions this does not matter. On a long one with busy side streets it does.

**MACLEOD16** (Heritage to Southland, 1.6 km). Southbound at 4–5 pm, from the turning counts, corrected for date:

| Where | Date | Southbound | Northbound |
|---|---|---|---|
| Leaving Heritage (north end) | Oct 4, 2022, 24 h | 2,650 | 1,580 |
| Arriving at 86 Av | Oct 17, 2023 | 2,510 | 1,490 |
| Leaving 86 Av | Oct 17, 2023 | 2,260 | 1,380 |
| Arriving at 90 Av | Jun 3, 2024, 24 h | 2,170 | 1,550 |
| Leaving 90 Av | Jun 3, 2024, 24 h | 2,120 | 1,530 |
| Arriving at Southland (south end) | Aug 15, 2024 | 2,110 | 1,790 |
| **Target at the midpoint (about 90 Av)** | | **2,780** (2,631 after finding 4) | 1,521 |

- Southbound drops by 500 along the section. No count anywhere in it reaches the target. At the midpoint the evidence is 2,100–2,300.
- The model delivers 1,942 there. Against 2,780 that is GEH 17. Against 2,290 it is GEH 7.6. More than half of the shortfall at this site is the target.
- This is also where the Heritage station's 36/64 split stops being true.

**MACLEOD17** (south of Southland). Target 1,550 north, 2,832 south. Three legs (2018, 2024), corrected: 1,840–1,940 north, 2,490–2,670 south. The northbound target is low by about 350 (GEH 8). It uses the split of a station 2.5 km north, on the other side of Southland.

**58AVS2B** (58 Av, Macleod to Blackfoot). Two-way flow, corrected, is about 1,280–1,410 at the west end (1 St SE) and 1,920–2,120 at the east end (5 St to Blackfoot), July 2024 and September 2025. The target is 1,958 two-way at the midpoint. Direction: 62–69% eastbound at the east end, 38% at the west end.

**58AVS3** (58 Av east of Blackfoot). About 1,600–1,700 two-way between Blackfoot and Burbank Rd, about 1,100 east of Burbank. The target is 1,470 two-way, and only one direction of this section has an edge.

**Fix.**
1. For MACLEOD16 and MACLEOD17, set the target from the turning counts at the edge where the target sits, with the two-way level scaled as in finding 1: about 1,510 / 2,290 and 1,900 / 2,580 (north / south).
2. For 58AVS2B and 58AVS3, move the target to the edge beside the junction that has a count, or give the site a wider tolerance.
3. A general rule: where a section has turning counts at both ends that differ by more than 15%, do not put one target at the midpoint. Place two, one near each end.

## 6. The turning counts

They are single days, so each needs its date checked. The appendix lists all 190 with a verdict.

| Verdict | Counts | Share of the counted volume | Meaning |
|---|---|---|---|
| ok | 70 | 36% | Normal day, factor 0.95 or more, not 2022 |
| ratios only | 30 | 15% | Summer or beside a holiday, but the factor is 0.95 or more. Shares are safe; the level is a little low |
| scale | 76 | 39% | Factor under 0.95, or a 2022 count. Divide by the factor if used as a number of cars |
| exclude | 14 | 9% | COVID, long-weekend Friday, construction, incident, hail, a closed leg |

**Exclude these 14:**

| Junction | Date | Why | Feeds |
|---|---|---|---|
| Glenmore & Blackfoot interchange | Wed Aug 12, 2015 | Construction east and west, 50 km/h limits, summary only, 11 years old | BLACKF5, BLACKF6, GLENMORE10. It is the only count for the Glenmore split. Use for ratios until a newer one exists |
| 39 Av & Macleod | Fri Aug 2, 2024 | Friday before the August long weekend, and a train backed up the east leg. Reads 26% below the link target; the day explains 15% | MACLEOD12 |
| 58 Av & Elbow | Fri Jun 28, 2019 | Friday before Canada Day; school out | ELBOW5, ELBOW6 |
| Elbow & Sifton | Fri Sep 4, 2026 | Friday before Labour Day | ELBOW3, ELBOW4, SIFTON1 |
| 39 Av & Manchester Rd | Fri Aug 29, 2025 | Friday before Labour Day; Blackfoot ran at 0.75 that afternoon | — |
| 46 Av & Stanley Rd | Fri Oct 10, 2025 | Friday before Thanksgiving | — |
| 51 Av & Elbow; 58 Av & 9 St SE; 4A St & 50 Av | Tue Mar 16, 2021 | COVID (0.76 of 2019) | ELBOW5, 58AVS3 |
| Willow Park Dr & Willowburn Cr | Wed Nov 4, 2020 | COVID (0.85) | — |
| Elbow & Madison Av | Thu Jun 25, 2026 | Construction west of the junction; Elbow reads 15–20% under its neighbours | ELBOW5 |
| 1A St & 55 Av | Mon Jun 29, 2026 | South leg closed | — |
| 69 Av & Elbow | Tue Jun 19, 2018 | Incident on Glenmore held up northbound Elbow 4:15–4:40 | — |
| Heritage Meadows Way & Brick entrance | Mon Jul 23, 2018 | Hail storm 4:45–5:30 | — |

For each junction, `fetch_tmc.py` keeps only the newest study. Where that one is excluded, take the next newest.

**Other points.**
- **2022.** 29 counts, among them the four biggest on Macleod (42 Av, 50 Av, 58 Av, Heritage). 4–5 pm volumes that year were 0.93 of 2019 and of 2025. If these are ever used as numbers of cars, multiply by 1.075.
- **The teacher-strike counts** (6, all on Elbow, Blackfoot at Manhattan, and two small streets) are fine for volume. Their turns into school streets may not be.
- **Blackfoot & Heritage, Jul 23, 2026.** It sets the splits for BLACKF7, BLACKF8, HERITAGE4 and HERITAGE5. That summer the Blackfoot station (4 km north) read 910–1,015 northbound from July to September against 1,330–1,480 in the other months of 2026, with southbound normal in August. Something reduced northbound Blackfoot: construction or a failed lane detector. The count's northbound Blackfoot is 794 against 1,038 at 71 Av in 2019. Check this count against the junction's previous study before leaning on it.
- **Link count against the sum of the turning counts.** Done per section in the main table. No section has the turning counts contradicting each other beyond what date and position explain, except Elbow north of Glenmore (ELBOW5). There the 2019 counts read 2,520–2,700 two-way after correction and the 2025–26 counts 2,240–2,450. Elbow may have lost about 10% since 2019. The stations do not show that on other roads.
- **Review 4's "Macleod southbound is 10–30% lower in the recent turning counts".** After date correction the gap is 3% on median over 35 legs. What remains is MACLEOD16's position effect (finding 5) and the one long-weekend count at 39 Av.

## 7. Mixed years

- **34 sections are the 2019 map; the three Glenmore sections are the 2024 map.** The model has no stated base year.
- **It matters less than it looks.** The 4–5 pm hour in 2025 is at 1.00 of 2019 at the four stations that span both. 2024 was 0.975, 2026 is 0.97. Using 2019 targets for a 2025 model needs no factor.
- **GLENMORE8** (Macleod to Blackfoot) reads 136,000 in 2019, 131,000 in 2022, 133,000 in 2023 and 146,000 in 2024. A 10% jump in one map year, on a road where the causeway station rose 2%. The 2024 map's description says it is "based on 2023 data". The neighbours did not jump (GLENMORE10: 122,000, 123,000, 121,000). I would use the 2022–24 mean, 137,000, which lowers each GLENMORE8 target from 5,958 to about 5,590 (GEH 4.8). Review 4 noted the target is 1,986 cars per lane on three lanes.
- **Fix.** Write the base year into `plan/validation.md`: a normal Tuesday-to-Thursday in school term, 2025. Use the 2019 maps unscaled. Scale 2022 turning counts by 1.075 and 2024 ones by 1.025 where they are used as numbers.

## 8. Glenmore's direction split

All three Glenmore sections are 50/50 in both target files. No turning count gives the split on the main line. What exists:

| Where | When | Eastbound share at 4–5 pm |
|---|---|---|
| Glenmore causeway station (2 km west) | 2024–25 | 57% (2019: 51%) |
| Glenmore west of 18 St SE station (2 km east) | 2017 | 53% |
| Glenmore & Blackfoot interchange count | Aug 2015 | 53% |

At 53/47, each westbound target falls by 6% and each eastbound one rises by 6% (GEH 4–5 each). At 57/43 it is 14% (GEH 9–11). Westbound Glenmore is where the model is shortest, but the shortfall there is 50–65%, so this explains none of those misses. It will matter once the model is close.

**Fix.** Use 53/47 eastbound until there is a count. Add the main-line split at Macleod and at Blackfoot to the data request.

## 9. Smaller items, and what was checked and found fine

**Smaller items**
- **The warm-up and later hours.** Non-Macleod targets use Macleod's shape for 3–4 pm (0.905 of 4–5 pm) and 5–6 pm (0.93). Blackfoot's are 0.81–0.88 and 0.83–0.86. Fairmount's are 0.75–0.85 and 0.92–0.94. The warm-up hour is loaded about 7% too heavily on Blackfoot. Only 4–5 pm is scored.
- **Average weekday against normal day.** The map's average includes Mondays, Fridays and summer. A normal Tuesday-to-Thursday in term is 1–2% above it at 4–5 pm. Too small to correct.
- **Rounding.** Daily counts are rounded to 1,000: up to 3% on the smallest sections (15,000–18,000).
- **Station file quirks, for `validate.py`.** On Oct 5–8, 2026 seven of the nine stations then reporting read about half their normal volume, all at once, with no zero bins. The "drop days with a zero" rule does not catch that. The medians are safe; a mean would not be.
- **The "All Modes" counts.** 112 studies. I could not confirm from `tmc.json` whether the vehicle fields exclude bicycles. On these roads it would be a handful an hour.
- **`build_demand.py` line 80** places the two Macleod stations at latitudes 51.0005 and 50.9800. They are at 51.0072 and 50.9827. No section changes station because of it.

**Checked and found fine**
- **The daily counts.** The map equals the stations at all three sections that have one.
- **Macleod north of Glenmore.** MACLEOD13A's targets (1,573 / 2,260) equal the station on it (1,556–1,573 / 2,234–2,295). MACLEOD13 and MACLEOD14 are within 3–8% of their corrected turning counts.
- **Southland, 58 Av west of Macleod, Sifton, Fairmount (two-way).** Levels within 7%.
- **Units and direction.** Two-way daily totals halved or split; nothing counted twice. One edge has one target.
- **COVID.** No link target uses 2020–21. Four turning counts do, and the City marks them.
- **Stampede.** Six turning counts fall in it. It makes no measurable difference at 4–5 pm.
- **No Christmas-break or statutory-holiday counts** among the 190.

## Ranked fix list

By how many of the 73 targets each moves by more than GEH 5, then by size.

| # | Fix | Targets moved by more than GEH 5 | Effort |
|---|---|---|---|
| 1 | Merge the helper's direction splits into main's `count_sites.json` (review 4, finding 1) | 25 | Already written on the helper branch |
| 2 | Per-road 4–5 pm share: Blackfoot 9.5%, Heritage 9.7%, Elbow and 42 Av about 9%; BLACKF2A from its station | 12 more, after fix 1 | A table in `hourly_shares()` |
| 3 | MACLEOD16 and MACLEOD17 from the turning counts at the target edge (about 1,510 / 2,290 and 1,900 / 2,580) | 2, both on the headline corridor | Two overrides |
| 4 | Drop the 14 excluded turning counts; take the next newest study at those junctions | Protects fixes 1–3 from seven bad inputs | A list in `fetch_tmc.py` |
| 5 | Drop dead-station days and holidays in `fetch_profiles()` | 0 alone; 6 Macleod targets move 5–6% | A few lines |
| 6 | Glenmore 53/47 eastbound; GLENMORE8 at the 2022–24 mean | 0 each alone (GEH 4–5); 1 together (GLENMORE8 westbound, 5,958 → about 5,260) | Two overrides |
| 7 | 58AVS2B and 58AVS3: move the target beside a counted junction | 2 | Site placement |
| 8 | Check ELBOW3's daily count against the 24-hour study at 36 Av | 2 (counted in fix 2) | One lookup in CalTRACS |
| 9 | State the base year (2025, normal Tuesday–Thursday in term); scale 2022 turning counts by 1.075 where used as numbers | — | Documentation |
| 10 | Check the Blackfoot & Heritage count of Jul 23, 2026 against the junction's earlier study | Up to 8 | One lookup |
| 11 | Per-road 3–4 pm and 5–6 pm shapes | — | With fix 2 |

After fixes 1–8, score every run against the new targets and keep the old score beside it for one round, so the change in the number is seen to come from the targets.

**What not to expect.** These fixes raise the ceiling from about 48% to where 85% is reachable. They will not raise the score: on the last run it would fall from 25% to about 15%, because eleven passes were accidents. The shortfall on Blackfoot southbound, Glenmore westbound and Macleod southbound is real and is larger against the corrected targets.

## Main table: the 37 counted sections

Sorted by how far main's target is from the audited one.

- **Daily count:** the flow map's number and its year.
- **Target now:** main's 4–5 pm targets. A is the direction the City drew the section in: east on the avenues, Heritage, Southland and Glenmore; north on Blackfoot, Fairmount and Elbow (south on ELBOW4); west on Sifton. Macleod is north / south.
- **Evidence:** turning-count legs that lie along the section and the years they span. COVID counts and the Elbow & Madison construction count are left out. Long-weekend and summer counts are kept, with their factor.
- **Level:** date-corrected two-way flow from those legs ÷ the two-way target. Median and range.
- **Share:** the first direction's share in those legs.
- **Audited:** my best target for each direction. Sections with fewer than three legs are blended with their road's median. BLACKF2A, MACLEOD13A and MACLEOD15 use the station on the section. MACLEOD12, 13 and 14 are unchanged. Glenmore is 53/47 at the same level.
- **GEH:** between the target and the audited value, the larger of the two directions. First main's targets, then the helper's.

| Section | Daily count | Target now | Evidence | Level | Share | Audited | GEH main | GEH helper |
|---|---|---|---|---|---|---|---|---|
| BLACKF5 | 58,000 (2019) | AB 2367/2367 | 2 legs, 2015–2025 | 1.09 (1.03–1.14) | 23% | 1161/3980 | 29 | 5 |
| BLACKF8 | 24,000 (2019) | AB 979/979 | 3 legs, 2024–2026 | 1.35 (1.18–1.35) | 26% | 697/1937 | 25 | 15 |
| HERITAGE4 | 22,000 (2019) | AB 898/898 | 3 legs, 2025–2026 | 1.41 (1.26–1.41) | 33% | 846/1681 | 22 | 14 |
| BLACKF6 | 45,000 (2019) | AB 1836/1836 | 2 legs, 2015–2019 | 1.18 (1.14–1.22) | 31% | 1292/2871 | 21 | 6 |
| BLACKF7 | 37,000 (2019) | AB 1510/1510 | 2 legs, 2019–2026 | 1.11 (1.03–1.20) | 28% | 928/2395 | 20 | 5 |
| BLACKF4 | 45,000 (2019) | AB 1836/1836 | 4 legs, 2025 | 1.09 (0.99–1.14) | 34% | 1351/2636 | 17 | 4 |
| ELBOW3 | 16,000 (2019) | AB 653/653 | 3 legs, 2026 | 1.47 (1.29–1.50) | 41% | 791/1124 | 16 | 15 |
| FAIRMOUNT2 | 17,000 (2019) | AB 694/694 | 1 leg, 2015 | 0.97 (0.97–0.97) | 26% | 345/1004 | 15 | 1 |
| SOUTHL8 | 31,000 (2019) | AB 1265/1265 | 5 legs, 2016–2024 | 0.99 (0.91–1.09) | 35% | 870/1647 | 12 | 2 |
| BLACKF3 | 35,000 (2019) | AB 1428/1428 | 2 legs, 2022–2025 | 1.06 (1.05–1.06) | 40% | 1231/1827 | 10 | 3 |
| MACLEOD16 | 53,000 (2019) | NS 1521/2780 | 6 legs, 2022–2024 | 0.88 (0.85–0.98) | 40% | 1512/2293 | 10 | 10 |
| HERITAGE2 | 18,000 (2019) | AB 735/735 | 8 legs, 2022–2024 | 1.18 (1.13–1.27) | 42% | 722/1006 | 9 | 5 |
| 42AVS2B | 18,000 (2019) | AB 735/735 | 3 legs, 2019–2022 | 1.08 (1.06–1.36) | 37% | 586/997 | 9 | 4 |
| BLACKF2A | 34,000 (2019) | AB 1388/1388 | 1 leg, 2022 | 1.03 (1.03–1.03) | 47% | 1500/1740 | 9 | 7 |
| MACLEOD17 | 54,000 (2019) | NS 1550/2832 | 3 legs, 2018–2024 | 1.02 (0.99–1.03) | 42% | 1903/2580 | 8 | 8 |
| 58AVS2B | 24,000 (2019) | AB 979/979 | 5 legs, 2024–2025 | 0.98 (0.65–1.08) | 62% | 1180/737 | 8 | 7 |
| ELBOW6 | 26,000 (2019) | AB 1061/1061 | 7 legs, 2018–2025 | 1.12 (1.02–1.33) | 44% | 1055/1322 | 8 | 4 |
| 58AVS2A | 19,000 (2019) | AB 775/775 | 1 leg, 2022 | 0.99 (0.99–0.99) | 38% | 587/949 | 7 | 0 |
| ELBOW4 | 30,000 (2019) | AB 1224/1224 | 1 leg, 2026 | 1.12 (1.12–1.12) | 46% | 1254/1489 | 7 | 9 |
| HERITAGE5 | 19,000 (2019) | AB 775/775 | 4 legs, 2018–2026 | 1.20 (1.14–1.34) | 48% | 897/966 | 6 | 9 |
| ELBOW5 | 30,000 (2019) | AB 1224/1224 | 19 legs, 2016–2026 | 0.96 (0.92–1.25) | 43% | 1017/1341 | 6 | 2 |
| HERITAGE3 | 21,000 (2019) | AB 857/857 | 5 legs, 2022–2025 | 1.12 (1.02–1.29) | 46% | 889/1036 | 6 | 5 |
| SOUTHL7 | 24,000 (2019) | AB 979/979 | 4 legs, 2018–2026 | 0.99 (0.97–1.07) | 42% | 808/1135 | 6 | 2 |
| 58AVS3 | 18,000 (2019) | A 735 | 3 legs, 2023–2025 | 1.08 (0.78–1.16) | 37% | 588 | 6 | 6 |
| SIFTON1 | 15,000 (2019) | AB 612/612 | 4 legs, 2015–2026 | 1.07 (0.95–1.15) | 58% | 760/548 | 6 | 3 |
| SOUTHL6 | 21,000 (2019) | AB 857/857 | 6 legs, 2018–2024 | 1.06 (1.00–1.17) | 44% | 808/1012 | 5 | 2 |
| SOUTHL5 | 30,000 (2019) | AB 1224/1224 | 5 legs, 2024 | 0.95 (0.87–1.00) | 46% | 1063/1253 | 5 | 3 |
| GLENMORE8 | 146,000 (2024) | AB 5958/5958 | none | – | – | 6315/5601 | 5 | 5 |
| GLENMORE10 | 121,000 (2024) | AB 4938/4938 | none | – | – | 5234/4642 | 4 | 4 |
| GLENMORE7 | 96,000 (2024) | AB 3918/3918 | none | – | – | 4153/3683 | 4 | 4 |
| 42AVS2 | 25,000 (2019) | AB 1020/1020 | 6 legs, 2016–2022 | 1.08 (0.84–1.09) | 48% | 1058/1142 | 4 | 3 |
| MACLEOD15 | 58,000 (2019) | NS 1665/3042 | 8 legs, 2017–2026 | 0.99 (0.93–1.02) | 36% | 1604/2879 | 3 | 3 |
| 42AVS2A | 20,000 (2019) | AB 816/816 | 2 legs, 2022 | 0.86 (0.84–0.88) | 47% | 740/838 | 3 | 1 |
| MACLEOD12 | 58,000 (2019) | NS 1941/2789 | 4 legs, 2022–2025 | 0.89 (0.85–0.98) | 46% | 1941/2789 | 0 | 0 |
| MACLEOD13 | 53,000 (2019) | NS 1774/2549 | 6 legs, 2022–2024 | 0.97 (0.92–1.00) | 38% | 1774/2549 | 0 | 0 |
| MACLEOD13A | 47,000 (2019) | NS 1573/2260 | 4 legs, 2017–2022 | 1.04 (0.99–1.07) | 38% | 1573/2260 | 0 | 0 |
| MACLEOD14 | 54,000 (2019) | NS 1808/2597 | 4 legs, 2019–2026 | 0.92 (0.87–1.11) | 38% | 1808/2597 | 0 | 0 |

## Appendix: the 190 turning counts

Sorted by 4–5 pm volume. **Factor:** the 4–5 pm volume that day against a normal 2019 day, from the stations' readings on that exact date where three or more reported, otherwise from the month, weekday and year tables above. **Sections:** counted sections the junction touches.

| Junction | Date | Cars 4–5 pm | Study | Day flags and City notes | Factor | Verdict | Sections |
|---|---|---|---|---|---|---|---|
| Glenmore Tr SE & Blackfoot Tr SE | 2015-08-12 Wed | 12,975 | 6 h | summer break; City: Interchange summary. Movement breakdown available by calling 311. Construction present Eas | 0.97 | exclude | BLACKF5, BLACKF6, GLENMORE10 |
| Blackfoot Tr SE & 58 Av SE | 2025-09-25 Thu | 6,078 | 6 h | – | 1.01 | ok | 58AVS2B, 58AVS3, BLACKF4, BLACKF5 |
| Glenmore Tr SW & Macleod Tr SW | 2026-11-23 Mon | 6,026 | 24 h | – | 0.92 | scale | GLENMORE7, MACLEOD14, MACLEOD15 |
| Macleod Tr S & Southland Dr SE | 2024-08-15 Thu | 5,912 | 6 h | summer break | 0.93 | scale | MACLEOD16, MACLEOD17, SOUTHL5, SOUTHL6 |
| Macleod Tr S & Heritage Dr SE | 2022-10-04 Tue | 5,845 | 24 h | – | 0.96 | scale | HERITAGE2, HERITAGE3, MACLEOD15, MACLEOD16 |
| 61 Av SW & Macleod Tr SW | 2019-06-05 Wed | 5,138 | 6 h | – | 1.04 | ok | MACLEOD14 |
| Macleod Tr S & 42 Av SW | 2022-08-23 Tue | 5,060 | 24 h | summer break | 0.92 | scale | 42AVS2B, MACLEOD12, MACLEOD13 |
| Macleod Tr S & 73 Av SW | 2017-06-06 Tue | 4,812 | 6 h | – | 0.98 | ok | MACLEOD15 |
| Blackfoot Tr SE & Heritage Dr SE | 2026-07-23 Thu | 4,788 | 6 h | summer break | 0.96 | ratios only | BLACKF7, BLACKF8, HERITAGE4, HERITAGE5 |
| Macleod Tr S & 99 Av SE | 2018-08-17 Fri | 4,767 | 6 h | summer break | 0.95 | scale | MACLEOD17 |
| Blackfoot Tr SE & Manhattan Rd SE | 2025-10-15 Wed | 4,733 | 6 h | City: Data collected during 2025 teacher strike | 1.03 | ok | BLACKF3, BLACKF4 |
| 58 Av SW & Macleod Tr SW | 2022-10-17 Mon | 4,722 | 24 h | – | 0.92 | scale | 58AVS2A, MACLEOD13A, MACLEOD14 |
| Macleod Tr S & 75 Av SW | 2024-08-20 Tue | 4,597 | 6 h | summer break | 0.92 | scale | MACLEOD15 |
| 69 Av SE & Macleod Tr S | 2017-06-06 Tue | 4,568 | 6 h | – | 0.98 | ok | MACLEOD15 |
| 50 Av SW & Macleod Tr SW | 2022-08-25 Thu | 4,428 | 6 h | summer break | 0.93 | scale | MACLEOD13, MACLEOD13A |
| 14 St SW & Heritage Dr SW | 2022-09-19 Mon | 4,385 | 24 h | – | 0.90 | scale | – |
| Blackfoot Tr SE & 53 Av SE | 2025-09-23 Tue | 4,324 | 6 h | – | 1.00 | ok | BLACKF4 |
| 71 Av SE & Blackfoot Tr SE | 2019-06-14 Fri | 4,279 | 6 h | – | 0.98 | ok | BLACKF6, BLACKF7 |
| 86 Av SE & Macleod Tr S | 2023-10-17 Tue | 4,260 | 6 h | – | 0.99 | ok | MACLEOD16 |
| 14 St SW & 75 Av SW | 2022-11-23 Wed | 4,231 | 24 h | – | 0.90 | scale | – |
| 36 Av SE & Macleod Tr S | 2025-02-06 Thu | 4,177 | 24 h | – | 0.90 | scale | MACLEOD12 |
| 4 St SW & Macleod Tr SW | 2017-06-15 Thu | 4,064 | 6 h | – | 0.99 | ok | MACLEOD13A |
| 11 St SE & Heritage Dr SE | 2026-08-05 Wed | 4,024 | 6 h | summer break | 0.92 | scale | – |
| Macleod Tr SW & 45 Av SW | 2024-08-16 Fri | 3,933 | 6 h | summer break | 0.90 | scale | MACLEOD13 |
| Blackfoot Tr SE & 42 Av SE | 2022-06-27 Mon | 3,867 | 6 h | summer break (school out) | 0.91 | scale | 42AVS2A, BLACKF2A, BLACKF3 |
| Macleod Tr S & 90 Av SE | 2024-06-03 Mon | 3,802 | 24 h | – | 0.95 | ok | MACLEOD16 |
| 39 Av SE & Macleod Tr S | 2024-08-02 Fri | 3,700 | 6 h | Fri before Heritage Day long weekend; summer break; City: Backup on East leg observed due to train | 0.85 | exclude | MACLEOD12 |
| Macleod Tr SW & 46 Av SW | 2024-08-19 Mon | 3,692 | 6 h | summer break | 0.89 | scale | MACLEOD13 |
| Glenmore Tr SW & Elbow Dr SW (North Int) | 2022-08-31 Wed | 3,395 | 6 h | summer break | 0.91 | scale | ELBOW6, GLENMORE7 |
| Bonaventure Dr SE & Heritage Dr SE | 2024-10-23 Wed | 3,288 | 6 h | – | 1.02 | ok | HERITAGE3 |
| Elbow Dr SW & Heritage Dr SW | 2024-10-23 Wed | 3,223 | 6 h | City: North and south leg vehicle volumes impacted by construction from 11:00-15:00. | 1.02 | ok | HERITAGE2 |
| Southland Dr SW & Southport Rd SW | 2024-11-13 Wed | 3,165 | 24 h | – | 0.98 | ok | SOUTHL5 |
| Acadia Dr SE & Southland Dr SE | 2024-06-05 Wed | 3,111 | 24 h | – | 1.01 | ok | SOUTHL7, SOUTHL8 |
| 49 Av SW & Elbow Dr SW | 2016-06-24 Fri | 2,926 | 6 h | – | 0.92 | scale | ELBOW5 |
| Southland Dr SE & Bonaventure Dr SE | 2018-07-17 Tue | 2,924 | 6 h | summer break | 0.96 | ratios only | SOUTHL6 |
| Heritage Dr SE & Heritage Meadows Wy SE | 2018-07-30 Mon | 2,855 | 6 h | summer break | 0.96 | ratios only | HERITAGE5 |
| 54 Av SW & Elbow Dr SW | 2019-04-25 Thu | 2,761 | 6 h | – | 1.02 | ok | ELBOW5 |
| Southland Dr SW & Sacramento Dr SW | 2024-10-01 Tue | 2,753 | 24 h | Tue after Truth & Reconciliation | 1.02 | ratios only | SOUTHL5 |
| 58 Av SW & Elbow Dr SW | 2019-06-28 Fri | 2,696 | 6 h | Fri before Canada Day long weekend; summer break (school out) | 0.90 | exclude | ELBOW5, ELBOW6 |
| 85 Av SE & Blackfoot Tr SE | 2024-07-16 Tue | 2,674 | 6 h | summer break | 0.97 | ratios only | BLACKF8 |
| Southland Dr SE & Fairmount Dr SE | 2018-08-30 Thu | 2,672 | 6 h | summer break | 1.00 | ratios only | SOUTHL6, SOUTHL7 |
| Heritage Dr SE & Ashworth Rd SE | 2025-05-26 Mon | 2,639 | 6 h | – | 1.02 | ok | HERITAGE4 |
| 52 Av SW & Elbow Dr SW | 2019-05-29 Wed | 2,611 | 6 h | – | 1.02 | ok | ELBOW5 |
| Elbow Dr SW & 50 Av SW | 2022-08-25 Thu | 2,586 | 6 h | summer break | 0.93 | scale | ELBOW5 |
| Southland Dr SE & 7 St SE | 2016-07-27 Wed | 2,556 | 6 h | summer break | 0.92 | scale | SOUTHL8 |
| Elbow Dr SW & Sifton Bv SW | 2026-09-04 Fri | 2,551 | 6 h | Fri before Labour Day long weekend | 0.89 | exclude | ELBOW3, ELBOW4, SIFTON1 |
| Elbow Dr SW & Malibou Rd SW | 2018-08-28 Tue | 2,543 | 6 h | summer break | 1.01 | ratios only | ELBOW6 |
| Glenmore Tr SW & Elbow Dr SW (South Int) | 2022-08-31 Wed | 2,528 | 6 h | summer break | 0.91 | scale | ELBOW6, GLENMORE7 |
| Southland Dr SE & Maplecreek Dr SE | 2016-09-01 Thu | 2,520 | 6 h | – | 1.02 | ok | SOUTHL8 |
| 11 St SE & Heritage Meadows Wy SE | 2018-07-27 Fri | 2,472 | 6 h | summer break | 0.96 | ratios only | – |
| Elbow Dr SW & Crescent Bv SW | 2026-06-24 Wed | 2,453 | 6 h | – | 1.01 | ok | ELBOW5 |
| 68 Av SW & Elbow Dr SW | 2026-08-20 Thu | 2,390 | 6 h | summer break | 0.93 | scale | – |
| Elbow Dr SW & Britannia Dr SW | 2025-10-07 Tue | 2,382 | 6 h | City: Data collected during 2025 teacher strike | 1.00 | ok | ELBOW5 |
| 69 Av SW & Elbow Dr SW | 2018-06-19 Tue | 2,368 | 6 h | City: Incident westbound Glenmore near Sarcee Tr.  affecting northbound Elbow between 16:15-16:4 | 1.02 | exclude | – |
| Glenmore Tr SW & 5 St SW (North Int)  | 2024-10-29 Tue | 2,364 | 24 h | – | 0.98 | ok | GLENMORE7 |
| 11 St SE & 64 Av SE | 2019-08-22 Thu | 2,351 | 6 h | summer break | 0.96 | ratios only | – |
| 47 Av SW & Elbow Dr SW | 2018-08-21 Tue | 2,337 | 6 h | summer break | 0.98 | ratios only | ELBOW5 |
| 56 Av SW & Elbow Dr SW | 2025-10-06 Mon | 2,326 | 6 h | City: Data collected during 2025 teacher strike | 0.94 | scale | ELBOW5 |
| 42 Av SE & Brandon St SE | 2016-06-21 Tue | 2,256 | 6 h | – | 1.01 | ok | 42AVS2 |
| 70 Av SW & Elbow Dr SW | 2017-06-20 Tue | 2,254 | 6 h | – | 0.99 | ok | – |
| 53 Av SW & Elbow Dr SW | 2025-10-06 Mon | 2,216 | 6 h | City: Data collected during 2025 teacher strike | 0.94 | scale | ELBOW5 |
| Elbow Dr SW & 75 Av SW | 2019-06-21 Fri | 2,211 | 6 h | – | 0.97 | ok | – |
| 61 Av SW & Elbow Dr SW | 2025-06-02 Mon | 2,162 | 24 h | – | 0.99 | ok | ELBOW6 |
| 42 Av SE & Cleveland Cr SE | 2022-06-30 Thu | 2,132 | 6 h | Thu before Canada Day; summer break (school out) | 0.90 | scale | 42AVS2, 42AVS2A |
| Glenmore Tr SW & 5 St SW (South Int)  | 2024-10-29 Tue | 2,129 | 24 h | – | 0.98 | ok | GLENMORE7 |
| 39 Av SE & 42 Av SE | 2022-06-30 Thu | 2,081 | 6 h | Thu before Canada Day; summer break (school out) | 0.90 | scale | 42AVS2 |
| Centre St S & 61 Av SE | 2019-08-29 Thu | 2,044 | 6 h | summer break | 0.99 | ratios only | – |
| Heritage Dr SW & Haddon Rd SW | 2024-09-19 Thu | 2,002 | 24 h | – | 0.99 | ok | HERITAGE2 |
| Heritage Dr SE & 79 Av SE | 2024-07-16 Tue | 1,981 | 6 h | summer break | 0.97 | ratios only | HERITAGE5 |
| 42 Av SE & East Of Macleod Tr S | 2019-07-16 Tue | 1,959 | 6 h | summer break | 0.94 | scale | 42AVS2B |
| 5 St SE & 58 Av SE | 2024-07-15 Mon | 1,953 | 6 h | summer break | 0.90 | scale | 58AVS2B |
| 36 Av SW & Elbow Dr SW | 2026-11-04 Wed | 1,946 | 24 h | – | 0.96 | ok | ELBOW3 |
| Elbow Dr SW & Madison Av SW | 2026-06-25 Thu | 1,926 | 6 h | City: Construction west of intersection | 0.98 | exclude | ELBOW5 |
| Heritage Dr SW & Horton Rd SW | 2024-10-15 Tue | 1,904 | 24 h | Tue after Thanksgiving | 1.02 | ratios only | HERITAGE2 |
| Fairview Dr SE & Heritage Dr SE | 2025-05-26 Mon | 1,879 | 6 h | – | 1.02 | ok | HERITAGE3 |
| 5 St SE & Southland Dr SE | 2026-08-19 Wed | 1,869 | 6 h | summer break | 0.92 | scale | SOUTHL7 |
| Heritage Dr SW & Churchill Dr SW | 2018-06-27 Wed | 1,864 | 6 h | summer break (school out) | 1.00 | ratios only | – |
| Superstore Ent SE & Heritage Dr SE | 2024-07-16 Tue | 1,843 | 6 h | summer break | 0.97 | ratios only | – |
| 2 St SE & Southland Dr SE | 2024-07-11 Thu | 1,812 | 6 h | Stampede; summer break | 0.98 | ratios only | SOUTHL6 |
| 51 Av SW & Elbow Dr SW | 2021-03-16 Tue | 1,801 | 6 h | COVID; City: 6hr study. Collected during Covid-19 pandemic. Volumes affected as of mid-March 2020 | 0.76 | exclude | ELBOW5 |
| Southland Dr SW & Midblock Crosswalk | 2026-06-26 Fri | 1,787 | 6 h | – | 0.88 | scale | – |
| 58 Av SE & Burbank Rd SE | 2023-04-25 Tue | 1,780 | 6 h | – | 0.95 | scale | 58AVS3 |
| Heritage Dr SW & Hamlet Rd SW | 2025-05-22 Thu | 1,753 | 6 h | – | 1.04 | ok | – |
| Bonaventure Dr SE & 99 Av SE | 2017-06-16 Fri | 1,688 | 6 h | – | 0.97 | ok | – |
| 42 Av SE & 1 St SE | 2022-06-30 Thu | 1,647 | 6 h | Thu before Canada Day; summer break (school out) | 0.90 | scale | 42AVS2, 42AVS2B |
| Elbow Dr SW & 94 Av SW | 2015-10-02 Fri | 1,625 | 6 h | – | 0.99 | ok | – |
| 5 St SW & 58 Av SW | 2024-10-29 Tue | 1,624 | 24 h | – | 0.98 | ok | – |
| Elbow Dr SW & Springwood Dr SW | 2015-08-21 Fri | 1,622 | 6 h | summer break | 0.89 | scale | – |
| 86 Av SE & Bonaventure Dr SE | 2015-06-08 Mon | 1,581 | 6 h | – | 0.97 | ok | – |
| Heritage Dr SW & Haysboro Cr SW | 2024-10-21 Mon | 1,565 | 6 h | – | 0.87 | scale | – |
| Bonaventure Dr SE & 90 Av SE | 2024-06-03 Mon | 1,562 | 24 h | – | 0.95 | ok | – |
| Heritage Dr SW & Healy Dr SW | 2024-10-21 Mon | 1,499 | 6 h | – | 0.87 | scale | HERITAGE2 |
| Heritage Dr SW & 11 St SW | 2024-10-21 Mon | 1,476 | 6 h | – | 0.87 | scale | – |
| 61 Av SW & 1A St SW | 2026-10-07 Wed | 1,471 | 6 h | – | 0.97 | ok | – |
| 38 Av SW & 13A St SW | 2019-10-10 Thu | 1,445 | 6 h | – | 1.02 | ok | SIFTON1 |
| Heritage Dr SW & 10 St SW | 2024-10-21 Mon | 1,444 | 6 h | – | 0.87 | scale | – |
| Fairmount Dr SE & Franklin Dr SE | 2015-04-08 Wed | 1,431 | 6 h | – | 1.02 | ok | FAIRMOUNT2 |
| Elbow Dr SW & 96 Av SW | 2023-11-28 Tue | 1,409 | 6 h | – | 1.00 | ok | – |
| 90 Av SE & Fairmount Dr SE | 2024-06-03 Mon | 1,361 | 24 h | – | 0.95 | ok | – |
| Manilla Rd SE & Manhattan Rd SE (South Int) | 2024-07-10 Wed | 1,343 | 6 h | Stampede; summer break | 0.97 | ratios only | – |
| 14 St SW & 38 Av SW | 2026-03-02 Mon | 1,337 | 24 h | – | 0.90 | scale | SIFTON1 |
| 1 St SE & 58 Av SE | 2024-07-15 Mon | 1,334 | 6 h | summer break | 0.90 | scale | 58AVS2B |
| Elbow Dr SW & 89 Av SW | 2024-10-17 Thu | 1,313 | 24 h | – | 1.01 | ok | – |
| Elbow Dr SW & Southampton Dr SW (North Int) | 2023-09-21 Thu | 1,300 | 6 h | – | 0.96 | ok | – |
| Heritage Meadows Wy SE & Ent To Brick / Supe | 2018-07-23 Mon | 1,291 | 6 h | summer break; City: 16:45-17:30 hail storm. | 0.95 | exclude | – |
| Sifton Bv SW & 38 Av SW | 2015-08-11 Tue | 1,274 | 6 h | summer break | 0.96 | ratios only | SIFTON1 |
| 3 St SW & 61 Av SW | 2026-10-06 Tue | 1,245 | 6 h | – | 0.97 | ok | – |
| Elbow Dr SW & 104 Av SW | 2019-08-19 Mon | 1,245 | 6 h | summer break | 0.93 | scale | – |
| 5 St SW & Chinook Mall South Ent SW | 2024-11-12 Tue | 1,227 | 24 h | Tue after Remembrance Day | 0.96 | ratios only | – |
| 86 Av SE & Fairmount Dr SE | 2015-08-19 Wed | 1,215 | 6 h | summer break | 0.91 | scale | – |
| 42 Av SE & Highfield Av SE | 2016-06-24 Fri | 1,179 | 6 h | – | 0.92 | scale | – |
| Elbow Dr SW & Hays Dr SW | 2026-08-04 Tue | 1,173 | 6 h | Tue after Heritage Day; summer break | 0.92 | scale | – |
| 5 St SW & Chinook Mall Middle Ent SW | 2024-11-12 Tue | 1,157 | 24 h | Tue after Remembrance Day | 0.96 | ratios only | – |
| Manilla Rd SE & Manhattan Rd SE (North Int) | 2024-07-10 Wed | 1,114 | 6 h | Stampede; summer break | 0.97 | ratios only | – |
| Acadia Dr SE & Willow Park Dr SE | 2015-08-18 Tue | 1,102 | 6 h | summer break | 0.98 | ratios only | – |
| 9 St SE & 42 Av SE | 2022-06-29 Wed | 1,094 | 6 h | summer break (school out) | 0.91 | scale | – |
| Acadia Dr SE & Mapleton Dr SE | 2026-11-04 Wed | 1,086 | 24 h | – | 0.96 | ok | – |
| 42 Av SE & 7 St SE | 2022-06-29 Wed | 1,081 | 6 h | summer break (school out) | 0.91 | scale | – |
| Flint Rd SE & Fielding Dr SE | 2015-04-09 Thu | 908 | 6 h | – | 1.06 | ok | – |
| 46 Av SE & 7 St SE | 2024-07-10 Wed | 881 | 6 h | Stampede; summer break | 0.97 | ratios only | – |
| 5 St SW & Chinook Mall North Ent SW | 2024-11-13 Wed | 878 | 24 h | – | 0.98 | ok | – |
| 71 Av SE & Blackfoot Tr Service Rd SE | 2019-06-14 Fri | 861 | 6 h | – | 0.98 | ok | BLACKF6, BLACKF7 |
| 58 Av SE & 9 St SE | 2021-03-16 Tue | 836 | 6 h | COVID; City: 6hr study. Collected during Covid-19 pandemic. Volumes affected as of mid-March 2020 | 0.76 | exclude | 58AVS3 |
| 5 St SW & 50 Av SW | 2024-10-29 Tue | 815 | 24 h | – | 0.98 | ok | – |
| Fairmount Dr SE & 99 Av SE | 2023-08-30 Wed | 809 | 6 h | summer break | 0.94 | scale | – |
| 1 St SW & 50 Av SW | 2022-08-24 Wed | 803 | 6 h | summer break | 0.90 | scale | – |
| 1 St SE & 50 Av SE | 2022-08-30 Tue | 802 | 6 h | summer break | 0.92 | scale | – |
| 6 St SE & Acadia Dr SE | 2015-08-20 Thu | 763 | 6 h | summer break; City: School not in session. | 0.98 | ratios only | – |
| Fairmount Dr SE & Frobisher Bv SE | 2023-09-05 Tue | 760 | 6 h | Tue after Labour Day | 0.96 | ratios only | – |
| 4 St SW & 50 Av SW | 2018-07-24 Tue | 752 | 6 h | summer break | 0.97 | ratios only | – |
| 50 Av SW & 1A St SW | 2022-08-24 Wed | 751 | 6 h | summer break | 0.90 | scale | MACLEOD13, MACLEOD13A |
| 34 Av SW & Mission Rd SW (East Int) | 2023-05-08 Mon | 741 | 6 h | – | 0.93 | scale | – |
| 50 Av SW & Lrt Tracks (E Of Centre St) | 2019-07-15 Mon | 736 | 6 h | summer break | 0.95 | scale | – |
| Centre St SW & 50 Av SW | 2022-08-24 Wed | 723 | 6 h | summer break | 0.90 | scale | – |
| Highfield Ci SE & 46 Av SE | 2024-07-10 Wed | 679 | 6 h | Stampede; summer break | 0.97 | ratios only | – |
| 58 Av SW & Meadowview Rd SW | 2024-07-15 Mon | 652 | 6 h | summer break | 0.90 | scale | ELBOW6 |
| Crescent Bv SW & Lansdowne Av SW | 2024-10-22 Tue | 642 | 24 h | – | 0.98 | ok | – |
| 39 Av SE & Manchester Rd SE | 2025-08-29 Fri | 641 | 6 h | Fri before Labour Day long weekend; summer break | 0.87 | exclude | – |
| 42 Av SW & Stanley Dr SW | 2019-05-02 Thu | 636 | 6 h | – | 1.03 | ok | – |
| Fairmount Dr SE & Flavelle Rd SE | 2023-08-31 Thu | 631 | 6 h | summer break | 0.95 | scale | – |
| 50 Av SE & 1A St SE | 2022-08-30 Tue | 626 | 6 h | summer break | 0.92 | scale | – |
| Horton Rd SW & Hull Av SW | 2024-10-15 Tue | 599 | 24 h | Tue after Thanksgiving | 1.02 | ratios only | – |
| 4A St SW & 69 Av SW | 2015-08-11 Tue | 557 | 6 h | summer break | 0.96 | ratios only | – |
| 5 St SW & 75 Av SW | 2024-10-17 Thu | 555 | 24 h | – | 1.01 | ok | – |
| 36 Av SE & Manchester Rd SE | 2023-07-04 Tue | 543 | 6 h | Tue after Canada Day; summer break | 0.94 | scale | – |
| 68 Av SW & 4A St SW | 2015-07-17 Fri | 530 | 6 h | summer break | 0.89 | scale | – |
| 50 Av SW & Stanley Rd SW | 2022-08-23 Tue | 513 | 6 h | summer break | 0.92 | scale | – |
| 4A St SW & 50 Av SW | 2021-03-16 Tue | 506 | 6 h | COVID; City: 6hr study. Collected during Covid-19 pandemic. Volumes affected as of mid-March 2020 | 0.76 | exclude | – |
| 4A St SW & 75 Av SW | 2022-10-31 Mon | 500 | 6 h | – | 0.94 | scale | – |
| Stanley Rd SW & 42 Av SW | 2022-06-30 Thu | 488 | 6 h | Thu before Canada Day; summer break (school out) | 0.90 | scale | – |
| 5 St SW & 57 Av SW | 2024-06-20 Thu | 453 | 6 h | – | 0.99 | ok | – |
| 1 St SE & Builders Rd SE | 2019-05-02 Thu | 445 | 6 h | – | 1.03 | ok | – |
| 7 St SW & 75 Av SW | 2022-10-25 Tue | 441 | 6 h | – | 0.97 | scale | – |
| 4A St SW & 67 Av SW | 2025-10-03 Fri | 426 | 6 h | – | 0.99 | ok | – |
| Haddon Rd SW & 94 Av SW | 2017-06-02 Fri | 362 | 6 h | – | 0.99 | ok | – |
| 50 Av SE & 2 St SE | 2022-08-25 Thu | 361 | 6 h | summer break | 0.93 | scale | – |
| 50 Av SE & 3 St SE | 2022-08-25 Thu | 346 | 6 h | summer break | 0.93 | scale | – |
| 5 St SW & 56 Av SW | 2024-06-20 Thu | 334 | 6 h | – | 0.99 | ok | – |
| 5 St SE & Willow Park Dr SE | 2026-06-05 Fri | 332 | 6 h | – | 0.95 | scale | – |
| Haddon Rd SW & Hogarth Cr SW (North Int) | 2016-06-13 Mon | 300 | 6 h | – | 1.00 | ok | – |
| Arlington Dr SE & Ashworth Rd SE | 2018-08-20 Mon | 289 | 6 h | summer break | 0.95 | scale | – |
| Sacramento Dr SW & 104 Av SW | 2019-09-27 Fri | 281 | 6 h | – | 1.00 | ok | – |
| 73 Av SW & 75 Av SW | 2018-06-04 Mon | 266 | 6 h | – | 1.00 | ok | – |
| 3 St SW & 57 Av SW | 2026-06-22 Mon | 263 | 6 h | – | 0.97 | ok | – |
| 1A St SW & 53 Av SW | 2019-07-17 Wed | 257 | 6 h | summer break | 0.98 | ratios only | – |
| 6 St SW & 69 Av SW | 2024-10-29 Tue | 247 | 24 h | – | 0.98 | ok | – |
| 6 St SE & Allison Dr SE | 2015-08-17 Mon | 245 | 6 h | summer break | 0.95 | scale | – |
| 5 St SW & 54 Av SW | 2017-06-22 Thu | 237 | 6 h | – | 1.00 | ok | – |
| Willow Park Dr SE & Willowburn Cr SE (W Int) | 2020-11-04 Wed | 227 | 6 h | COVID; City: 6hr mio study. Collected during Covid-19 pandemic. Volumes affected as of mid-March 202 | 0.85 | exclude | – |
| 1A St SW & 55 Av SW | 2026-06-29 Mon | 168 | 6 h | summer break (school out); City: South leg closed for construction | 0.89 | exclude | – |
| Stanley Dr SW & Crescent Bv SW | 2018-06-18 Mon | 167 | 6 h | – | 0.96 | ok | – |
| 68 Av SW & 7 St SW | 2022-07-06 Wed | 165 | 6 h | summer break | 0.92 | scale | – |
| 51 Av SW & 4 St SW | 2016-07-25 Mon | 151 | 6 h | summer break | 0.94 | scale | – |
| 8 St SW & 49 Av SW | 2015-08-14 Fri | 147 | 6 h | summer break | 0.92 | scale | – |
| 4A St SW & 73 Av SW | 2017-06-09 Fri | 142 | 6 h | – | 1.04 | ok | – |
| 83 Av SE & Arlington Dr SE | 2023-06-05 Mon | 128 | 24 h | – | 0.93 | scale | – |
| 36 Av SW & 12 St SW | 2022-09-27 Tue | 119 | 6 h | – | 0.96 | scale | – |
| 36 Av SW & 11 St SW | 2022-09-21 Wed | 118 | 6 h | – | 0.98 | scale | – |
| 5 St SE & Woodsworth Rd SE | 2016-07-11 Mon | 115 | 6 h | Stampede; summer break | 0.91 | scale | – |
| 54 Av SW & 4 St SW | 2017-08-01 Tue | 112 | 6 h | summer break | 0.95 | scale | – |
| 52 Av SW & 4 St SW | 2015-04-08 Wed | 108 | 6 h | – | 1.02 | ok | – |
| 10 St SW & 38 Av SW | 2015-07-24 Fri | 86 | 6 h | summer break | 0.91 | scale | – |
| 3 St SE & 96 Av SE | 2015-04-09 Thu | 86 | 6 h | – | 1.06 | ok | – |
| 47 Av SW & 8 St SW | 2023-11-20 Mon | 85 | 6 h | – | 0.94 | scale | – |
| 47 Av SW & Crescent Bv SW | 2025-10-16 Thu | 70 | 6 h | City: Data collected during 2025 teacher strike | 1.01 | ok | – |
| 11 St SW & 73 Av SW | 2017-06-15 Thu | 61 | 6 h | – | 0.99 | ok | – |
| Belvedere Rd SW & Bel-Aire Pl SW | 2026-09-29 Tue | 54 | 6 h | – | 0.97 | ok | – |
| 39 Av SW & 4A St SW | 2025-06-20 Fri | 41 | 6 h | – | 0.93 | scale | – |
| 46 Av SW & Stanley Rd SW | 2025-10-10 Fri | 39 | 6 h | Fri before Thanksgiving long weekend; City: Data collected during 2025 teacher strike | 0.94 | exclude | – |
| 4A St SW & Riverdale Av SW | 2024-10-22 Tue | 10 | 24 h | – | 0.98 | ok | – |
