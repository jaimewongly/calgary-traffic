# Hold-out validation

Calibration fits one thing: hourly flows on about 70 counted road directions, scored by GEH. A model can score well there and still be wrong: right totals in the wrong direction, a flat hour where the real one has a spike, roads at a crawl. `scripts/validate.py` checks the model against data that calibration does **not** use. Think of it as testing a controller on a disturbance it wasn't tuned for.

```
.venv/Scripts/python scripts/validate.py --fetch                       # (re)download the references
.venv/Scripts/python scripts/experiment.py --hours 2 --seeds 3 --detail "name=..."   # --detail adds 15-min edge data (ed15.xml)
.venv/Scripts/python scripts/validate.py sim/macleod/runs/exp/name     # all seeds name_s*, or one run folder
```

It reads the network named inside `ed.xml`, so it works on any experiment or run folder. Without `ed15.xml` the 15-minute checks are skipped. Every line prints PASS, FAIL or INFO. INFO means there is no measured reference to pass or fail against.

## The references

### 1. City permanent count stations inside the network

Source: City of Calgary Open Data, [Traffic Counts at Permanent Stations](https://data.calgary.ca/d/vuyp-sbjp) (`vuyp-sbjp`, 15-minute counts by direction) and [Permanent station locations](https://data.calgary.ca/d/sqwx-tjsy) (`sqwx-tjsy`). Downloaded 2026-12-22 by `validate.py --fetch` into `sim/macleod/validation_refs.json`.

Four stations lie inside the network:

| Station | Years used | Days | 4–5 pm NB / SB (median) | Used by calibration? |
|---|---|---|---|---|
| Fairmount Dr SE north of Avonburn Rd SE | 2024–2026 | 476 | 353 / 715 | No. The nearest counted section, FAIRMOUNT2, uses the flow map with an assumed 50/50 split. Its edge isn't this one. |
| Blackfoot Tr SE north of 42 Av SE | 2024–2026 | 431 | 1,399 / 1,659 | Same road section as BLACKF2A, whose target comes from the 2019 flow map (1,388/h each way, assumed 50/50). The station counts are a separate, newer measurement. |
| Macleod Tr S north of Heritage Dr | 2017–2019 | 387 | 1,597 / 2,853 | Partly. Calibration takes Macleod's hourly shape and N/S split from this station's 2019 data. The edge itself isn't a target. |
| Macleod Tr SW north of 53 Av | 2017–2019 | 523 | 1,524 / 2,270 | Partly, as for Heritage. |

Rules for the reference values:
- Weekdays only, in Jan–Jun and Sep–Nov (no summer holidays or December).
- 2020–21 skipped (COVID). Use the last three years with data.
- Drop days with any zero 15-minute count between 2 and 7 pm (sensor outage).
- Take the median for each 15-minute bin.
- The dataset repeats some rows, so they are de-duplicated by `id`.
- The Macleod stations stopped reporting in 2020, so they reflect 2017–19 traffic.

Checks at each station:
- **Volume** (pass: GEH < 5). Simulated flow on the nearest edge with the same road name and direction, in the scored hour, against the station median. The line says whether the edge, or a same-road edge within 60 m, is a calibration target. Where it is, the line also gives the flow-map target, so you can see the two City sources disagree (Blackfoot SB: station 1,659 vs flow-map 1,388).
- **Direction split** (pass: northbound share within 5 points). This is a true hold-out at Fairmount and Blackfoot, where calibration assumed 50/50. It isn't one on Macleod, where calibration used the station's own split.
- **15-minute shape** (pass: each of the four 15-minute bins within GEH 5, compared as hourly rates). Also prints the peak-hour factor: hourly volume ÷ (4 × busiest 15 min). Calibration only sees hourly totals, so this is a hold-out everywhere. It shows whether the model's hour has the real one's peaking, or whether queues flatten it.

The 5-point split tolerance and GEH 5 per 15-minute bin are our choices. GEH 5 is the usual hourly calibration bar (the same one the project targets). We apply it to 15-minute rates as a strict, simple rule.

### 2. Macleod Trail corridor travel time (plausibility only)

**No measured PM travel time for this stretch is public.** What I checked:

- [Travel Times](https://data.calgary.ca/d/aeb8-fh2w) (`aeb8-fh2w`): the City's live INRIX feed, updated every 20 minutes. It holds only the current value (68 rows, no history). Its Macleod segments run from Anderson Rd or 25 Av S to downtown, well beyond our 5 km. It could be logged over weekday PM peaks, but the segment ends would still not match the network.
- [Travel Time Reliability Study in Calgary](https://www.calgary.ca/Transportation/TP/Documents/Planning/Transportation-Data/tmr-travel-time-reliability-in-calgary.pdf) (City of Calgary): gives buffer-time indices for six goods corridors (Glenmore among them). It doesn't cover Macleod, and gives no segment travel times.

So the check is a plausibility band, not a pass/fail:
- `validate.py` follows Macleod NB and SB through the network (shortest path between the outermost Macleod edges; it prints the share of the path that is on Macleod).
- It sums the hourly edge travel times (`traveltime` in edgeData).
- It compares that with free flow at the posted limits in the network, which come from the City speed-limit layer.
- It prints the resulting level of service. HCM's motorized-vehicle LOS for urban streets uses travel speed as a share of base free-flow speed: A > 80%, B > 67%, C > 50%, D > 40%, E > 30%, F ≤ 30%. Source: TxDOT Traffic Safety Program manual, [Table 9-12 "HCM's LOS Criteria: Motorized Vehicle Mode"](https://www.txdot.gov/manuals/des/tsp/chapter-9-segment-analysis--freeways--multi-lane-h/9-3-hcm-based--mesoscopic--analysis/9-3-4-measures-of-effectiveness--moes-/9-3-4-4-arterials--or-urban-streets-.html), which reproduces the HCM thresholds in mi/h (for example 44/37/28/22/17 at 55 mi/h).

Read it like this: a busy suburban arterial at PM peak is commonly D or E. A whole-corridor average at F, below 30% of free flow, means gridlock rather than heavy traffic. If a measured reference turns up (a City travel-time study, or a purchased INRIX or TomTom extract), replace the band with it.

### 3. Stability across seeds

Run on a seed group (`name_s1..sN`):
- **GEH<5 spread**: pass if ≤ 10 points between the best and worst seed.
- **Flow scatter**: median coefficient of variation of the counted-road flows; pass if ≤ 5%. Also prints the worst site.
- **Travel-time scatter**: CV of the Macleod corridor time; pass if ≤ 10%.

These thresholds are ours. The question is whether one seed is enough to tell variants apart: if the seeds scatter more than the effect you're testing, you need more seeds.

## Current best run (wave40, 3 seeds, 3–5 pm, scored 4–5 pm)

RESULTS_PLACEHOLDER
