# What Calgary publishes

Checked on 2026-12-22 against the City of Calgary Open Data portal (data.calgary.ca, a Socrata site).
Every dataset below has a JSON/CSV/GeoJSON API at `https://data.calgary.ca/resource/<id>.json`.

## Traffic volumes

| Dataset | ID | What's in it | Use here |
|---|---|---|---|
| [Traffic Volumes for 2024](https://data.calgary.ca/d/cauu-7hnw) | `cauu-7hnw` | Average Daily Weekday Traffic (ADWT), two-way, per road section, with line geometry. 334 sections. The City notes the numbers come from 2023 counts. | Main calibration targets |
| [Traffic Volumes for 2023](https://data.calgary.ca/d/bjag-w7zi), [2022](https://data.calgary.ca/d/57me-rcwr) | `bjag-w7zi`, `57me-rcwr` | Same format | Gap filling, trend |
| [Traffic Volumes for 2019](https://data.calgary.ca/d/qeqv-tb2c), [2018](https://data.calgary.ca/d/wwf6-cpsg), [2017](https://data.calgary.ca/d/nvuz-qykn), [2016](https://data.calgary.ca/d/6wve-2ets) | | Older flow maps. They cover more road sections than the 2022–2024 maps. | Gap filling |
| [Traffic Counts at Permanent stations](https://data.calgary.ca/d/vuyp-sbjp) | `vuyp-sbjp` | **15-minute counts by direction**, 2015 to Nov 2026, about 17.8 million rows | Shape of the day (time slider), peak-hour calibration |
| [Permanent station locations](https://data.calgary.ca/d/sqwx-tjsy) | `sqwx-tjsy` | 37 stations, 22 marked operational | Placing the counts |
| [Bike and Pedestrian Counts](https://data.calgary.ca/d/pede-tz7g) | `pede-tz7g` | Bike and pedestrian counts | Later: pedestrian demand at crossings |
| [Travel Times](https://data.calgary.ca/d/aeb8-fh2w) | `aeb8-fh2w` | **Live** car travel times on 7 corridors, including 5 Macleod Trail segments | Checking simulated travel times |

**Gaps to know about**

- The 2022–2024 flow maps leave out some roads. For example, Macleod Trail sections 9–18 (from 25 Av S to Glenmore Trail) were last published in 2019. `scripts/fetch_data.py` keeps the newest count for each section and labels it with its year.
- The two permanent stations on Macleod (north of 53 Av and north of Heritage Dr) were live from 2015 to 2020. We use their 2019 weekday profile for the shape of the day and scale it to the newer daily totals.
- Turning-movement counts (how many cars turn left, go straight or turn right at each intersection) are **not on the open data portal, but they are public in [CalTRACS](https://trafficcounts.calgary.ca/)**: 331 count locations in our network box, many from 2022-2026. See `plan/data-requests.md`. Until they're pulled in, we estimate turns (see the build plan).

## Signals

| Dataset | ID | What's in it |
|---|---|---|
| [Traffic Signals](https://data.calgary.ca/d/qr97-4jvx) | `qr97-4jvx` | 1,829 rows: about 1,231 full signals (979 four-way, 252 T), plus half and quarter signals, pedestrian flashers and RRFBs, and fire signals. Includes location, install date, ped buttons, countdown timers, accessible signals. Updated daily. |
| [Traffic Signal Signs](https://data.calgary.ca/d/83ga-sdh2) | `83ga-sdh2` | Signs mounted at signals, such as no-turn-on-red and lane-use signs |
| [Crosswalks](https://data.calgary.ca/d/hxgg-rpad) | `hxgg-rpad` | Crosswalk locations |
| [Speed Limits](https://data.calgary.ca/d/2bwu-t32v) | `2bwu-t32v` | Posted limits by road |
| [Street Centreline](https://data.calgary.ca/d/4dx8-rtm5) | `4dx8-rtm5` | The City's own road geometry |

## Do signal timings exist publicly?

**No.** The open data has signal *locations* but no cycle lengths, splits, offsets or phase sequences. The City says its timing plans are built for the busiest part of each peak, and many signals are actuated, meaning detectors change the timing as traffic arrives.

Ways to get real timings later:

1. **[Traffic Signal Operation Report](https://www.calgary.ca/roads/conditions/intersection-reports-plans.html)**: the City sells these per intersection, for a date and time. They take 6–8 weeks and cost about $331 each, mostly bought by lawyers and insurers after crashes. Buying one for Macleod & Heritage would be a cheap way to check our estimates.
2. **311 service request** asking about timing at a named intersection. It's free, but answers vary.
3. **FOIP request** for the Macleod Trail timing plans, the formal access-to-information route.
4. **Watch them**: time a few cycles with a stopwatch, or from a traffic camera. The City publishes [Traffic Cameras](https://data.calgary.ca/d/k7p9-kppz).

Until then the model uses **estimated timings**, labelled as estimates everywhere in the app. They follow standard practice: Webster's optimum cycle from the estimated flows, splits in proportion to critical flow ratios, plus minimum pedestrian walk and clearance times.
