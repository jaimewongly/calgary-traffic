# Calibration log

One fix at a time, in order of how many cars each trouble spot loses. After each fix:
- rebuild what it touches;
- run a quick score: 1 seed, 3–5 pm, GEH at 4–5 pm;
- run the health check.

GEH < 5 is the share of the 70 counted road-directions within GEH 5. The target is 85%.

| # | Fix | Trouble spot | GEH < 5 (4–5 pm) | GEH < 10 | Stuck & removed | Notes |
|---|-----|--------------|------------------|----------|-----------------|-------|
| 0 | First demand + Webster timings | everywhere | 1% | 4% | 25.6% of trips | Gridlock |
| 1 | Realistic capacities, real entrances, route thinning, 120 s cycles, calmer drivers, rerouting | everywhere | 29% | 47% | 4.7% | Full 3–7 pm run |
| 2 | No U-turns at signals (258 removed); pass-2 build kept U-turns across divided-road medians | Blackfoot S of Glenmore: a U-turner waiting inside the junction cost lane 2 about half its green | 21% | 33% | 4.7% | The spot itself improved (BLACKF6 B 315 → 812, count 1,836), but the demand had to be re-sampled for the new network and that moved jams elsewhere (Glenmore WB 5,582 → 3,005). Lesson: re-sampling adds noise, so the next step feeds measured travel times back into routing. |
| 3 | Lanes carried to the stop line at 7 short stubs (OSM dropped turn lanes in the last 0–20 m) + candidates routed on travel times measured in run 2 (feedback) | Macleod SB at Southland (5 lanes → 3 in a 0 m piece) and 6 others | **39%** | **64%** | 345 per 2 h (~0.5%) | Big jump. Glenmore WB 3,005 → 6,178 (count 5,958); 42 Ave, Sifton, Macleod NB and Blackfoot all recovered. Still short: Macleod SB at MACLEOD15 (422 vs 3,042), MACLEOD14 S, Blackfoot NB (BLACKF4 B). |
| 4 | *(reverted)* Signal plans designed for each movement's own busiest hour instead of 5–6 pm | Macleod & 50 Ave | 36% | 54% | 349 | Clean A/B (same demand): **worse** than fix 3 (39% / 64%). Every phase gets longer at once, so cycles hit the 150 s cap. Back to 5–6 pm design. Also found: my bottleneck ranker counted trips that *end* on a road as "lost"; fixed. |
| 5 | *(superseded)* No trips starting or ending mid-block on arterials (about 15% did) | Trips "vanishing" just before busy stretches | 27% | 47% | 107 | Worse. It exposed two thinning flaws: arterial lane capacity (1,000/h) was below what Macleod's counts show it carries, and route survival was a product over every thinned road, which wiped out long Macleod trips (MACLEOD16 S planned 0 vs count 2,780). |
| 6 | Arterial lane capacity 1,300/h (secondary 1,000); a route survives thinning with the chance of its tightest road, not the product | Demand side | 16% | 30% | 2,874 | The **planned demand now matches 84% of counts on paper** (was 69%), so the demand is finally honest. But the simulated network can't carry it and gridlocks: about 10,000 cars never got in. Earlier, better scores partly came from demand that went easy on the busy roads. From here the problem is **network capacity**: a chain of southbound Macleod signals passes only 930–1,590 of 2,500–2,800 cars/h. |
| 7 | *(reverted)* Signal plans designed for 4–5 pm (southbound Macleod's peak) | Southbound Macleod signals | 14% | — | 2,585 | Clean A/B on round 6 demand: no better (16% → 14%). Timing splits aren't the lever. |

**Where this stands (Dec 22):**
- **Best simulated result so far is round 3:** 39% within GEH 5, 64% within GEH 10, about 0.5% of cars stuck.
- **Demand:** since round 6 it matches 84% of counts on paper.
- **The gap is network capacity.** The simulated roads carry less than the real ones on southbound Macleod and Glenmore westbound.
- **Next:**
  - Measure saturation flow at a Macleod signal in SUMO against the 1,800 cars/h/lane textbook value (the "known-answer" test).
  - Check lane counts against reality (aerial imagery or City data).
  - Look at the Glenmore ↔ Blackfoot merges.
| — | **Known-answer test** (`tests/saturation/run_test.py`): one isolated signal, endless queue | — | — | — | — | A SUMO lane discharges about **2,140 cars per hour of green** (textbook 1,800–1,900). So lanes aren't too weak in general; Macleod's losses come from specific junctions. Watching Macleod & 71 Ave: moving lanes discharge about 2,100/h, but a shared through/left lane loses 123 of 192 green seconds behind left-turners, and Macleod gets only 32% of the cycle. |
| 8 | Movement ceilings by priority: side street into a bigger road 350/lane, main-road lefts 450, rights 600 (was a flat 550) | Macleod & 71 Ave, side streets | 17% | 30% | 3,185 | No real change vs round 6 (16% / 30%). Side-street turns weren't the main limit. |
| 9 | **Right turn on red** at all 74 signals (Alberta rule; SUMO's default doesn't allow it) | All signals | 17% | — | 2,680 | Clean A/B on round 8 demand: GEH unchanged, slightly fewer stuck cars (3,185 → 2,680) and cars not getting in (8,717 → 8,105). Realistic, so it stays. |

**Next suspect:** junction blocking. At the Glenmore → Centre St ramp signal, left-turners with a protected green lose most of it waiting for cross-street cars stuck *inside* the junction. The same pattern showed up at Blackfoot and Macleod, so it's worth testing network-wide (e.g. faster junction-blocker relief, keep-clear markings).
