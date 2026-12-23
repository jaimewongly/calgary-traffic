# Independent review 10 of the Macleod calibration: demand and route choice

Written Dec 23, about 1:55 am, on `origin/main` at `fc7a12f`.

## What I had, and what I did

- **Read:** the calibration log and every earlier review (branches `review`, `review-2` to `review-9`, `5b`, `5c`), so nothing here repeats them on purpose. Where I confirm an old finding with new numbers I say so.
- **Code:** main's `scripts/experiment.py` and `scripts/build_demand.py`; the helper's `build_demand.py` on `demand-uncounted` (`f63dafa`), read-only.
- **Files measured** (all in the helper's scratch folder, `...\s\123220475552\scratchpad\demand\`):
  - network `net7.xml`, which is main at `75c3a22`, and `net5.xml`, which is `f72f806`;
  - the two demands built at 1:14 and 1:18 am on `net7`: `n2_ctrl.rou.xml` (main's method) and `n2_odtp.rou.xml` (the OD method);
  - hourly edge data from the helper's runs `n5ctrl`, `n5odtp` (finished, the 38% and 28% in the log) and the `n7…` runs that were going while I worked.
- **No simulations.** I ran duarouter about 40 times as a dry run (2–12 s each) and Python on the files above. My scripts are in `...\s\455091824081\scratchpad\r10\`.
- **Not available:** no run writes `tripinfo` or `fcd`, so simulated numbers come from hourly edge data and `stats.xml`. Runs use `--no-warnings`, so no run records *where* a car was removed.
- **A caution on the old demand.** The `n5ctrl` demand file was overwritten at 1:14 am by the `net7` rebuild. Where I compare "planned" with `n5` runs, the plan is the newer file.
- **Still running when I stopped:** `n7ctrl` at rerouting 0.5 (first hour written, second not). `n7odtp` at 0.5 and 0.1, and `n7ctrl` at 0 and 0.1, had finished.

## Summary

The log's reading is "rat-running comes from en-route rerouting at 0.5". That is right, and the cause is narrower than the share of cars that reroute. **The cars that reroute use a different cost rule from the one the routes were planned with.** Three more things sit beside it, and two of them will make tonight's `n7` scores look like a network regression when they are not.

| # | Finding | Kind | Evidence |
|---|---|---|---|
| 1 | Rerouting picks the plain fastest path on an 18-second average of speeds. The planned routes were built with main roads favoured. That one difference reproduces the 16–20% local share on paper | Run settings | Code, SUMO defaults, dry runs, 3 rerouting levels |
| 2 | Turning rerouting down does not put cars back on the main roads. At 0 and 0.1 the `net7` runs gridlock (8% and 12–16% GEH<5). The main roads carry the same 76–77% of plan either way | Runs | `n7ctrl_rr0`, `n7ctrl_rr01` |
| 3 | The `ctrl` demand rebuilt at 1:14 am asks a one-lane ramp for 1,800–2,000 cars/h. Glenmore westbound is jammed from 3 pm in every `n7ctrl` run. This is the demand draw, not reviews 8 and 9 | Demand | Measured, plan and runs |
| 4 | Glenmore's east entrance lets in about 2,950 cars/h whatever is asked of it (count 4,500–4,800). The road is moving at 68 km/h while cars wait outside | Insertion setting | 8 runs, lane wiring |
| 5 | `ctrl` fills 68% of the counted flow at the 12 main gates and makes up the rest inside: 45% of trips start on local streets. One 100 m side street is asked to start 816 cars/h | Demand | Measured |
| 6 | The signal plan is sized for the planned turns. With rerouting at 0.5, side-street approaches get 1.4–1.7 times their planned cars and main-road approaches 0.76–0.80 | Signals and demand | Measured |
| 7 | Departures thin out by a third in the last 5 minutes of every hour, and the 3–4 pm backlog is inserted during the scored hour | Departure profile | Measured |
| 8 | One car in five that is "stuck and removed" was removed for a collision, not for waiting | Scoring | `stats.xml` |
| 9 | Navigation-app routing: the plan already has it. A local OSRM or GraphHopper would add nothing | Jaime's question | Dry runs |

---

## 1. Rerouting uses a different cost rule from the plan

**Where.** `scripts/experiment.py` lines 37–40, and the same in `scripts/calibrate.py` lines 50–51:

```
--device.rerouting.probability 0.5  --device.rerouting.period 120  --device.rerouting.adaptation-steps 18
```

**What those three settings do, with SUMO 1.29's defaults for the rest** (read from `sumo --save-template`):

| Setting | Value in the runs | What it means |
|---|---|---|
| `probability` | 0.5 | Half the cars carry a rerouting device |
| `pre-period` | 60 (default) | Those cars are re-routed before they depart. Their planned route is replaced at the start, not only when they meet a jam |
| `period` | 120 | They re-route again every 2 minutes |
| `adaptation-interval` × `adaptation-steps` | 1 s × 18 | Edge speeds are averaged over **18 seconds**. The default is 180 s. The signal cycles are 120–150 s |
| `threshold.factor`, `threshold.constant` | 1 and 0 (defaults) | Any faster path wins, by however little |
| `weights.priority-factor` | 0 (default) | No preference for bigger roads |

**The plan uses a different rule.** Candidates are routed with `--duarouter-weights.priority-factor 3` (`build_demand.py` line 351; the helper's OD pool, its line 523, uses the same 3). With the priorities in this network (1 to 14), that multiplies each road's travel time:

| Road class | Priority | Time multiplied by |
|---|---|---|
| motorway | 14 | 1.00 |
| primary (Macleod) | 12 | 1.46 |
| secondary (Blackfoot, Heritage) | 11 | 1.69 |
| tertiary | 10 | 1.92 |
| motorway ramps | 9 | 2.15 |
| unclassified | 4 | 3.31 |
| residential | 3 | 3.54 |

So a residential street costs 2.4 times a piece of Macleod at the same speed in the plan, and exactly the same in the simulation.

**Three problems follow.**
1. **Half the cars drop the planned route for the plain fastest one.** That alone moves traffic to side streets, before any jam.
2. **An 18-second average is shorter than a red light.** A stop-line piece whose queue has stood for 18 s reads as nearly stopped. A car that re-routes at that moment sees the main-road approach as blocked and the unsignalised side street as free. Thirty seconds later the answer is the opposite.
3. **No threshold.** A path one second faster is taken, so routes flip with the signal phase.

**Evidence 1: three rerouting levels, same demand, same network** (`n7`, 3–4 pm, before the big jams; share of vehicle-km on residential and unclassified streets):

| Demand | Planned | Rerouting 0 | 0.1 | 0.5 |
|---|---|---|---|---|
| ctrl | 9.8% | 10.8% | 12.8–12.9% | 19.5–19.9% |
| odtp | 8.0% | — | 9.8% | 15.1–15.5% |

At 4–5 pm, rerouting 0.5: `n5ctrl` 20.4–20.7%, `n5odtp` 16.2–16.6%, `n7odtp` 18.9–19.3%.

**Evidence 2: the same trips routed four ways** (duarouter dry run; every 4–5 pm trip in the demand, routed on the hourly travel times measured in `n5ctrl_s1` or `n5odtp_s1`):

| Cost rule | ctrl: local share | odtp: local share |
|---|---|---|
| The planned routes | 9.8% | 7.7% |
| Fastest at free flow, no road preference | 12.2% | 9.4% |
| **Fastest on the run's travel times, no road preference (what the device does)** | **16.5%** | **13.5%** |
| Same travel times, priority factor 1 | 12.0% | 9.7% |
| Same travel times, priority factor 2 | 11.3% | 8.5% |
| **Same travel times, priority factor 3 (the plan's rule)** | **10.8%** | **8.4%** |
| Same travel times, local streets ×3 | 9.3% | 7.1% |

The plain-fastest row lands on the simulated number. The priority-factor row lands back on the plan. The cost of the preference is small: mean trip time on the run's travel times is 561 s plain fastest and 572 s with factor 3 (ctrl), against 681 s for the planned routes.

**Evidence 3: where the extra cars turn up** (`n7`, 3–4 pm, cars arriving at signal approaches, simulated ÷ planned):

| Approach class | ctrl, rerouting 0.5 | ctrl, rerouting 0 | odtp, rerouting 0.5 |
|---|---|---|---|
| Arterial (141 approaches) | 0.76 | 0.77 | 0.80 |
| Collector (79) | 1.16 | 0.76 | 1.06 |
| Local (60) | 1.36 | 0.87 | 1.71 |

Examples at 0.5: Centre Street S `198245755#7` planned 17, simulated 330; 42 Avenue SE `453229248#0` planned 6, simulated 291; 5 Street SW `-52808756#2` planned 41, simulated 387.

**Fix (one line in `BASE`, then one A/B).**

```
--weights.priority-factor 3
--device.rerouting.adaptation-interval 10  --device.rerouting.adaptation-steps 30
--device.rerouting.threshold.factor 1.2    --device.rerouting.period 300
```

- The first line is the one that matters. It is a SUMO routing option as well as a duarouter one, so it should reach the rerouting device; the A/B's local share will confirm it. Use the same number as the candidates, so a rerouted car and a planned car agree on what "better" means.
- The second gives a 5-minute average (two cycles) in place of 18 s.
- The third makes a car switch only for a 20% gain.
- `scripts/watch_signal.py` line 35 turns rerouting on without the 18, so the probe runs already use a different average (180 s) from the scored runs. Take the options from one shared list.

**Expected effect.**
- Local share: from 16–20% to about 11–13%. That meets the log's 15% check.
- GEH: small on its own, perhaps 0 to +3 points, for the reason in finding 2. It should cut the "yield" removals (191 of 625 in `n5ctrl_s1`), which are cars waiting 5 minutes at a give-way to get back onto a main road.
- One check that costs nothing: `--device.rerouting.output` writes the edge weights the device used. Read one stop-line edge through a cycle to see the 18 s effect directly.

## 2. Less rerouting is not the fix: the main roads are full either way

The log says rerouting at 0.1 and 0 is being tested. Those `ctrl` runs finished while I worked (`net7`, scored 4–5 pm on main's 73 targets):

| Rerouting | GEH<5 | GEH<10 | sim ÷ count | Never got in | Removed |
|---|---|---|---|---|---|
| 0 (1 seed) | 8% | 15% | 0.43 | 14,035 | 4,192 |
| 0.1 (3 seeds) | 12–16% | 26–29% | 0.46–0.48 | 12,273–12,980 | 3,757–3,939 |
| 0.5 | still running; 26–30% at 3–4 pm | | 0.67–0.69 at 3–4 pm | | |

`n7odtp` on the audited targets: 21% at 0.1 (2 seeds; 6,654–6,856 never in) and 21–27% at 0.5 (3 seeds; 3,804–4,318 never in). On main's targets the 0.5 runs read 27–33%.

**How to read it.**
- Round 10c's old result holds on the new network: with little rerouting, the first jam locks.
- The table in finding 1 shows *why* rerouting helps: arterial approaches get 76–77% of their planned cars with rerouting at 0 or at 0.5. Rerouting does not take cars off the main roads. The main roads are at their limit, and rerouting carries the overflow round the side.
- So the 16–20% local share is two things added together: a wrong cost rule (finding 1), and real overflow from main roads that pass about three-quarters of what is asked. Fixing the rule removes the first. The second goes only when the demand and the junctions do (findings 3 to 5).
- **Do not drop the probability to fix rat-running.** Keep 0.5 (or test 0.3) with the cost rule fixed.

## 3. The `ctrl` demand rebuilt at 1:14 am jams Glenmore westbound from 3 pm

`n5ctrl` scored 38%. The `n7ctrl` runs use a `ctrl` demand that was sampled again on `net7`, and in their first hour they are already at 26–30% GEH<5 where `n5ctrl` had 40–41%. **This will look as if reviews 8 and 9 made the network worse. The files say it is the new demand draw.**

**The Glenmore westbound exit to Macleod**, `40253559`, is one lane and 89 m long:

| | Planned on the ramp, 3–4 pm | Passed | Speed on the ramp | Glenmore WB east entrance `217100822` |
|---|---|---|---|---|
| `n5ctrl_s1` (old draw) | not on disk | 611 | 47 km/h | 75 km/h |
| `n7ctrl_s1` (new draw) | **1,797** (1,987 at 4–5 pm) | 382 | 3 km/h | 16 km/h |

- The queue runs back up the freeway: `48238002` 18 km/h, `1525303464` (the GLENMORE8 westbound count site) 22 km/h, `217651089` 13 km/h, and the entrance 2 km away.
- The plan sends 1,571 of those cars left onto Macleod southbound at the ramp signal (`464635539`). The City's turning count for that left (`464635545` → `460544435` in the helper's `turns.xml`) is **504–541**.
- The network on that path is the same in `net5` and `net7`: I compared lanes and lane links on all ten pieces from the east entrance to the west end.

**Why the draw can do this.**
- The thinning loop stops after 8 rounds whatever is still over (`build_demand.py` line 430; review 1 said so). The helper's last log line reads "85 roads and 25 turns over capacity" when it stops.
- `ctrl` has no turning counts, so nothing tells it the ramp is 500, not 1,800.
- The helper's gate file for this demand lists four one-lane ramps over 1,500/h: `4814000` 2,305, `1570329825` 2,224, `53655597` 1,996, `40253559` 1,987.

**Glenmore is being used as a distributor, not a freeway.** Cars that stay on Glenmore from the east edge to the west edge, 4–5 pm, planned:

| | Enter at the east edge | Still on at the west edge | Enter at the west edge | Still on at the east edge |
|---|---|---|---|---|
| ctrl | 3,800 | 782 (21%) | 1,232 | 941 |
| odtp | 4,067 | 378 (9%) | 4,045 | 3,100 (one flow) |

The count 500 m before the west end (GLENMORE7 westbound, `1389218070`) is 3,600–3,800. The plans meet it and then send 1,550–2,200 of those cars down the last one-lane exit, `1570329825`. The helper's "entrance-to-exit share" gate reads 75–100% on Glenmore because a ramp cut by the map edge counts as an exit.

**Fix.**
1. Before scoring any demand, print the planned load on every one-lane ramp and refuse to run above about 1,500/h. The helper computes this already (`ramps_over_1500`); make it a stop, for `ctrl` too.
2. Give `ctrl` the turning counts at the ramp signals only (Glenmore at Macleod, at Blackfoot, at Centre Street/Fairmount) as real targets. These are counts, so the sampler filling them is right.
3. Let the thinning loop run until nothing is over, or fail loudly.
4. Add a through target on Glenmore: the mainline pieces just past each exit (`276917739` west, `37352479` east is already a site) at the section count minus the exit's turning count.

**Expected effect.** `n7ctrl` back to the `n5ctrl` level (38% on main's targets) at least. Glenmore westbound sites GLENMORE8 B and GLENMORE10 B are at 2,600–3,000 of 5,800 and 4,800 in the finished `n7` runs, and the same queue blocks the Macleod ramp signal.

## 4. Glenmore's east entrance admits about 2,950 cars an hour, whatever is asked

Cars entered on `217100822` (Glenmore westbound, 3 lanes, the map's east edge) in the first hour:

| Run | Planned | Entered | Speed on the edge |
|---|---|---|---|
| `n7odtp_s1`, `_s2`, `_s3` | 3,628 | 2,959 / 2,960 / 2,963 | 68 km/h |
| `n7odtp_rr01_s1`, `_s2` | 3,628 | 2,977 / 2,948 | 68 km/h |
| `n7ctrl_s1`, `_s2`, `_s3` | 3,479 | 2,893 / 2,898 / 2,944 | 16 km/h (finding 3's queue) |

In the `odtp` runs the road is moving at 68 km/h and 669 cars are left outside after one hour. By 5 pm `n7odtp_s1` has let in 5,975 of 7,695, with 1,720 outside and the edge at 64 km/h. That is not a queue reaching the entrance.

**Likely cause: `departLane="best"`** (`build_demand.py` line 437). "Best" means the lane a car can stay in longest. I followed the lane links: a car bound for the Macleod exit or the last exit must be in lane 0 at the entrance (`217100822` lane 0 → `202727232` lane 1 → `1570327368` lane 0 → `217651089` lane 1 → `1525303464` lane 0 → `45409779` lane 0 → `48238002` lane 0 or 1). Those two exits take 1,940 of the 3,628 planned cars in `odtp` and 2,419 of 3,479 in `ctrl`. One lane at 80 km/h takes about 2,000–2,600 insertions an hour. The other two lanes sit nearly unused.

I did not run it, so treat the cause as likely, not proven. The cap itself is measured.

**Why it matters.**
- GLENMORE10 westbound is this edge. Its target is 4,521–4,810. It cannot pass.
- Everything downstream on Glenmore westbound starts 1,500 cars short.
- Round 10b tried "any free lane" everywhere and it was worse. That test was on side streets too, in gridlock. This is one freeway edge.

**Fix.** For trips starting on a fringe motorway edge, write `departLane="free"` and `departSpeed="avg"`. Finding 3's fix (fewer cars leaving at the exits) lowers the lane-0 load as well. Check: one 1-hour run, read `departed` on `217100822`.

**The other places cars never get in** (`n7ctrl_s1`, 2,136 left outside by 4 pm; the top 12 edges hold 2,071):

| Edge | What it is | Planned 3–4 pm | Entered | Cause |
|---|---|---|---|---|
| `217100822` | Glenmore WB, east edge | 3,479 | 2,893 | This finding, plus finding 3's queue |
| `-32091792#5` | 5 Street SE, one lane, 100 m, not at the map edge | 691 | 130 | The sampler put 816 cars/h on one side street (finding 5) |
| `478994853#0` | A 46 m two-lane slip ending at a signal (51.0014, −114.0477) | 1,115 | 671 | A map-edge stub at a stop line |
| `9608497` | One-lane ramp, 715 m | 1,123 | 991 | One lane asked for 1,330/h at 4–5 pm |
| `251569759` | A 17 m one-lane slip | 459 | 328 | A 17 m entrance |

With rerouting at 0 the list grows to 14,035 and is led by the same stubs and by Macleod's north entrance `204201284#0` (62 m, 1,355 left outside). Review 3 asked for entrances to start a block further out; that is still open and these are the edges.

## 5. `ctrl`: the gates are under-filled and side streets make up the difference

Review 3 found this in the old demand. These are the numbers for the current one, since the 38% belongs to this method.

**The 12 main entrances, 4–5 pm** (the helper's gate files; counts on the section each entrance feeds):

| | Planned to enter | Counted | Share |
|---|---|---|---|
| ctrl (main's targets) | 14,855 | 21,809 | 68% |
| odtp (audited targets) | 19,327 | 22,069 | 88% |

Worst in `ctrl`: Glenmore eastbound at the west edge 1,232 of 3,816; Blackfoot at the south edge 531 of 1,128; Blackfoot at the north edge 788 of 1,598; Heritage at the east edge 544 of 921.

**Whole demand, 4–5 pm:**

| | ctrl | odtp |
|---|---|---|
| Trips | 35,992 | 33,571 |
| Enter at a map edge | 51% | 68% |
| Edge to edge | 22% | 45% |
| Inside to inside | 14% | 16% |
| Start on a residential, unclassified or tertiary street (pool) | 45% (23%) | 32% (32%) |
| Mean trip length | 2.8 km | 3.1 km |
| Trips under 1.5 km / under 2 km | 15% / 28% | 11% / 25% |
| Different routes used | 4,213 | 1,646 |
| Share of trips on the 100 busiest routes | 44% | 54% |
| Biggest single route | 941 cars/h | 3,100 cars/h |

- The network is 3.6 km by 7.3 km. A 2.6 km median trip in it means most cars cross less than half of it.
- No trip is under 1 km (`--min-distance 1200`), so very short trips are not a problem. The short end is 1.2–1.5 km hops.
- **Point sources.** 1,361 inside streets start trips; 12 of them start over 100 cars/h and hold 2,757 cars. `-32091792#5` (5 Street SE, one lane, 100 m) starts 816/h, every one bound for Glenmore's east exit. `4860578#1` (Stanley Road SW, residential) starts 465/h. A one-lane street at a give-way passes a few hundred.
- **On paper** `ctrl` matches 75% of main's targets and 45% of the audited ones; `odtp` matches 82% of the audited and 47% of main's. Each method is fitted to its own target set, so the two scores in the log (38% and 28%) are not comparing the same thing. Pick one target set before the next A/B.

**3–4 pm against 4–5 pm.** The pattern is stable: 96% of 4–5 pm trips are on routes also used at 3–4 pm, and none of the 107 heavy turns at signals changes by more than 30% once scaled. Planned trips 3–4 pm are 0.90 of 4–5 pm, as in the counts. The sampler is not a source of hour-to-hour noise.

**Fix.** The helper's OD pool and entrance targets already do the right thing; `ctrl` should not be the benchmark. For whichever method is kept: cap trip starts per street (a one-lane street at about 150/h, the helper's `--trip-end-cap` exists) and apply finding 3's ramp targets.

## 6. The signal plan is sized for turns the simulation does not make

`estimate_timings.py` reads the planned demand file. The fixed plans then meet the traffic in finding 1's third table: side-street approaches with 1.4–1.7 times their planned cars and main roads with 0.76–0.80.

- A side street planned at 17 cars/h gets a minimum green; at 330 it queues back and its drivers re-route again.
- This is one more reason the cost rule has to match: the plan, the signals and the simulation should all describe the same turns.
- Do **not** re-size signals from simulated flows. That is a third feedback loop (review 1, finding 7).
- **Calibrators:** none are in use, and I would not add any. A calibrator inserts or removes cars to hit a count, so the site passes by construction and the error moves downstream. routeSampler is the right tool here.
- **routeSampler settings:** no `--optimize`, one draw (seed 42), 8 thinning rounds. Review 3 covered these. One new point: every run seed uses the same draw, and finding 3 shows what one unlucky draw does. Score two sampler seeds before believing a demand A/B (review 8 said this; it now has an example).

## 7. Departure profile

**Within the hour.** `--write-flows number` spreads each route's cars evenly from its first departure to the end of the hour, so the last car of every route leaves one gap before the hour ends. With 2,405 one-car routes and 1,624 two-car routes, the last minutes of each hour are thin:

| ctrl, 4–5 pm, departures per 5 minutes | 2,996 | 3,049 | 3,067 | 3,070 | 3,224 | 3,014 | 3,339 | 3,034 | 3,348 | 3,139 | 2,762 | **1,950** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

- The last quarter-hour is 0.86 of the first (odtp 0.93). The peak-hour factor is 0.93 (odtp 0.97). The real one is 0.95 or more.
- The same dip falls at 3:55–4:00, so the network gets a breather just before the scored hour.
- Review 2 checked for a surge at the top of the hour and found none. That is right. The dip at the end is the other side of it.
- **Fix:** drop `--write-flows` (routeSampler then writes single cars at random times), or use `--write-flows poisson`. Small effect on GEH.

**Across 3–5 pm.**
- The run starts at 3:00 on an empty network. With 3-minute trips that costs about 5 minutes. Fine.
- Cars that could not enter at 3–4 pm enter at 4–5 pm and are counted there: 2,136 in `n7ctrl_s1`, 1,099 in `n7odtp_s1`. Review 8 raised this; these are the sizes. They are 4–7% of an hour's trips, on a handful of edges.
- **The score at 4–5 pm is mostly decided by 4:00.** `n7ctrl` is at 0.67 of the counts by the end of the first hour. A jam that forms at 3:10 is still there at 4:30.
- **Fix:** report GEH for both hours side by side, and set `--max-depart-delay 600` so a car that cannot enter within 10 minutes is dropped and counted as "never in" in its own hour.

## 8. Stuck and removed: one in five is a collision

`stats.xml`, finished runs, 3–5 pm:

| Run | Removed | Jam | Give-way | Wrong lane | Collision | Never in |
|---|---|---|---|---|---|---|
| `n5ctrl_s1` | 625 | 235 | 191 | 66 | **133** | 2,179 |
| `n5ctrl_s2` | 684 | 248 | 236 | 56 | **144** | 2,045 |
| `n5odtp_s1` | 264 | 100 | 63 | 25 | **76** | 2,670 |
| `n5odtp_s2` | 242 | 59 | 72 | 12 | **99** | 2,869 |
| `n7odtp_s1` | 387 | 92 | 130 | 35 | **130** | 4,318 |
| `n7odtp_s2` | 361 | 97 | 128 | 31 | **105** | 3,804 |

- The four kinds add up to the total, so SUMO counts collision removals as "teleports". In `odtp` they are 28–41% of the removed cars.
- 130–140 collisions in two hours is not normal for SUMO. They usually point at lane links that cross inside a junction, or at two green streams into one lane.
- `--no-warnings` hides where they happen.
- **Fix:** one run with `--collision-output` and without `--no-warnings`; group by junction. Report collisions separately from stuck cars.
- "Give-way" removals (191–236 in `ctrl`) are cars that waited 5 minutes to enter a road. They should fall with finding 1.

## 9. Navigation-app routing: it is already in the plan

Jaime's idea was that long trips should stay on main roads and use side streets only at their ends. **The planned routes already do that:**

| Planned, 4–5 pm | ctrl | odtp |
|---|---|---|
| Local share of vehicle-km, all trips | 9.8% | 7.7% |
| Trips under 2 km | 24% | 28% |
| Trips 2–4 km | 7.9% | 6.9% |
| Trips over 4 km | 6.0% | 2.0% |
| Local vehicle-km more than 400 m from either end of the trip | 1.8% of all vehicle-km | 1.6% |

It is the simulation's rerouting that isn't app-like (finding 1).

**How to emulate an app with what is installed.** Three ways, tried as dry runs on the same trips and the run's travel times:

| Rule | ctrl local share | odtp |
|---|---|---|
| Priority factor 3 (one option, in duarouter and in SUMO) | 10.8% | 8.4% |
| A class table: residential ×3, unclassified ×2.5, tertiary ×1.5 | 9.4% | 7.4% |
| OSRM's car-profile speeds (residential and unclassified 25 km/h, tertiary 40, secondary 55, primary 65, motorway 90) as a ceiling | 11.5% | 9.3% |
| No preference | 16.5% | 13.5% |

All three land in the same place. OSRM's profile makes a residential street about 1.6–2 times slower than its posted speed, which is what the priority factor already does.

**A local OSRM or GraphHopper: not worth it.**
- It would use the same OpenStreetMap extract and a class-speed table, which duarouter does in one option.
- Its routes come back as coordinates or OSM way IDs, and would have to be matched onto SUMO's split, widened and joined edges.
- What a real app has that this lacks is live traffic. SUMO's rerouting device is exactly that, once it uses the same road preference.
- The log's plan to cost side streets ×3–5 "except a trip's first and last edges" needs no exception: a trip's first and last streets are fixed, so a penalty on them changes nothing.

**One gap that is real:** `ctrl` still has one route per pair of ends (review 2, finding 4; `randomTrips.py` is called with no random factor). The helper's pool uses `--weights.random-factor 2`, which review 4 thought too wide. Its pool's local share is fine (7.7% planned), so 2 has not sent through traffic down side streets; 1.5 would still be the safer number.

---

## Checked and found fine

- **`--weights.priority-factor` exists in SUMO 1.29 itself**, in its routing options, not only in duarouter.
- **Hour-to-hour pattern** is stable (finding 5).
- **Trip totals by hour** follow the counts (0.90).
- **No trips under 1 km**; no intrazonal noise to remove.
- **Lanes and lane links on Glenmore westbound** are identical in `net5` and `net7`.
- **Planned local share** is 8–10% in both demands, as the log says.

## Not checked

- Where cars are removed, and where the collisions are (no log).
- The 4–5 pm hour of `n7ctrl` at rerouting 0.5 (still running).
- Whether `departLane` is the whole cause in finding 4.
- The audited target for Blackfoot southbound at BLACKF5 (4,225/h on three signalised lanes) looks higher than the road can pass. Review 8 noted the gap between the two target sets there. Worth one look with `feasibility.py`.

## Ranked fixes

| # | Fix | Cost | Expected effect on GEH<5 | Expected effect on local share |
|---|---|---|---|---|
| 1 | One-lane ramp check as a hard stop, ramp-signal turning counts as targets for `ctrl`, thinning until nothing is over (finding 3) | An hour of code, a re-sample | Restores the `n5` level on `net7` (from 26–30% in the first hour back to about 38–40%) and likely adds Glenmore westbound and the Macleod ramp sites: +3 to +6 beyond that | Down a little: less overflow |
| 2 | `--weights.priority-factor 3`, a 5-minute speed average and a 20% threshold for rerouting; keep the probability (finding 1) | One line, one 3-seed A/B | 0 to +3; fewer give-way removals | 16–20% → 11–13% |
| 3 | `departLane="free"`, `departSpeed="avg"` on fringe motorway entrances (finding 4) | Minutes, one 1-hour run to confirm | +1 to +3 (GLENMORE10 B directly, GLENMORE8 B and 7 B downstream) | None |
| 4 | One target set for every A/B; cap trip starts per street; two sampler seeds (findings 5 and 6) | Small | Makes the scores comparable; removes two point sources holding 1,300 cars/h | Down a little |
| 5 | Collisions logged and reported apart (finding 8) | One logged run | Unknown until located; 20–40% of removals | None |
| 6 | `--max-depart-delay 600`, both hours reported, no `--write-flows` (finding 7) | Minutes | ±1; cleaner reading | None |
| 7 | OSRM or GraphHopper | Days | None over fix 2 | None over fix 2 |

**Order I would run them in:** 1 and 3 together in the demand rebuild, then 2 as a clean A/B on that demand, then 5. Don't spend a run on rerouting 0 or 0.1 again: both gridlock on this demand, and the question they were meant to answer is settled by the dry runs in finding 1.
