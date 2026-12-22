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
