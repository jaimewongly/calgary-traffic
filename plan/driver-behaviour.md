# How the model's drivers behave

Each assumption the simulation makes about drivers, and whether it seems to match Calgary driving.

| What | What the model's drivers do | Setting | Calgary? | Note |
|---|---|---|---|---|
| Following distance | Keep about 1 second of travel time to the car ahead, plus 2.5 m when stopped. | SUMO's standard Krauss driver, 1 s gap | Matches Calgary driving | Typical city gaps are 1–1.5 s. |
| Dawdling | Each second, a driver may speed up a little less than they could, so traffic isn't perfectly smooth. | imperfection 0.2 (SUMO's default is 0.5) | Unknown |  |
| Speed | Each driver picks a personal speed of the posted limit plus or minus about 10% (80–120%). | City speed limits; spread ±10% | Unknown | Many Calgary drivers go 10–15 km/h over on Macleod and Glenmore, so the model may be a little slow. |
| Reaction time | No separate reaction delay: drivers look and decide once a second, and the 1 s gap covers reacting. | 1 s steps | Matches Calgary driving |  |
| Speeding up and braking | Pull away briskly (0 to 50 km/h in about 5 s); brake comfortably at up to 4.5 m/s². | accel 2.6, decel 4.5 m/s² | Matches Calgary driving |  |
| Getting into the right lane | Drivers move into their turning lane well ahead. If they can't, they stop at the end of the lane and wait for a gap. | strategic 1 (default) | Probably not | Real drivers force their way in, or carry on and turn later; the model's drivers wait politely. |
| Letting people in | Drivers will slow down to open a gap for someone changing lanes. | cooperative 1 (the most willing) | Matches Calgary driving | Fits busy times, when most people let one in. |
| Squeezing into gaps | Drivers accept lane-change gaps a bit tighter than SUMO's default. | assertive 2.5 (since Dec 23; was 1.5) | Unknown | Raised after you said drivers are pushy. |
| Passing slower cars | Drivers change lanes to get past slower cars, at half SUMO's usual eagerness. | speed gain 0.5 | Unknown |  |
| Keeping right | Drivers don't move back to the right lane after passing. | keep right 0 (off) | Matches Calgary driving | Normal for city roads here. |
| Merging where a lane ends | Drivers merge early, as soon as they see a gap. Nowhere in the model do drivers use both lanes and take turns at the merge point (a zipper). | lane changes later, strategic 0.3 (since Dec 23); no zipper merges | Probably not | Jaime: people go all the way to the end, then get in. Late lane changes tested and kept. Measured: at the Macleod on-ramp to Glenmore eastbound, the ramp lane is 5% full and the lane beside it 17%. |
| Left turns on a green ball | Drivers turn only when oncoming cars are far enough away, using SUMO's standard gap rules. A driver waiting inside the intersection can finish the turn when the light changes. | SUMO's gap rules (default) | Unknown | Real drivers often take the last left or two on the yellow; how closely the model copies that hasn't been checked. |
| Right on red | Where it's allowed, drivers stop, then go when there's a gap. | allowed where signs allow | Matches Calgary driving |  |
| Yellow light | A driver stops if they can stop comfortably, otherwise goes through. | default | Matches Calgary driving |  |
| Red light | Nobody ever goes through a red. | never | Probably not | Jaime: sometimes people run a red. Tested: it caused far too much hard braking, so not kept for now. |
| Patience at side streets | A driver waiting at a stop sign never gets pushier, however long they wait. | impatience 0.5, assertive 2.5 (since Dec 23) | Probably not | Jaime: drivers can be pushy and impatient. Tested and kept: fewer stuck cars. |
| Rerouting | Half the cars have a navigation app. Every 2 minutes they check the last 5 minutes of travel times, and switch if another route is at least 20% faster. Routes favour main roads over side streets. | 50% of cars, 2 min, 20% faster, main roads ×3 | Unknown |  |
| A car stuck in the intersection | If a car sits in the intersection for 20 s, the others treat it as if it weren't there and drive through. | 20 s | Model shortcut | This stops one stuck car locking up a whole junction. |
| Stuck for 5 minutes | A car that hasn't moved for 5 minutes is lifted off the road and put back further along its route. | 5 min | Model shortcut | Shown on the jam map as triangles. |
| Crashes | Cars can't really crash. When the road shapes force two cars to overlap, one is lifted off and put back further along. | default | Model shortcut |  |

## Odd effects, counted (one run, 3–5 pm)

| What | How many | Where |
|---|---|---|
| Cars moved on after standing 5 minutes | 192 | 89 in ordinary jams (Macleod 29, Elbow Dr 20, 94 Ave SE 20); 47 stuck in the wrong lane, unable to get into their turning lane (Southland Dr 23, Macleod 23); 38 waiting to pull out that never found a gap (94 Ave SE 17, Elbow Dr 9). |
| Hard braking ("slammed on the brakes") | 22 | 14 on Macleod. The hardest was 9 m/s², a full emergency stop. Usually a car cutting into a gap that's too short, or a light changing. |
| "Crashes" (cars overlapping) | 18 (now 16–22) | Far too many. Real life: the City's incident feed has about 1 reported crash on these roads per 10 weekday afternoons, 3–5 pm (121 in 5 years, most at Glenmore & Blackfoot). The feed misses minor ones, so the true number is somewhat higher, but nowhere near 18. The model's are quirks, not real crashes: 6 happen at one junction near 75 Ave SW & Macleod, on the same route every 20 minutes, and 6 on a 7 m piece of 39 Ave SE, where cars bump into each other. Each car is lifted off and put back. The pushier drivers raised it to 31–37 a run. Rebuilding those two junctions brought it back to 16–22. The rest are scattered; still too many, and still glitches, not real crashes. |
| Trouble at the Glenmore merges and weaves | 0 | Cars weave at 47–74 km/h with none stuck. |

Examples:

- On 94 Ave SE, near Southland, a driver waits to pull into the queue. The model's driver only goes when there's a proper gap, never gets impatient, and nobody waves them in. After 5 minutes the model lifts them out. A real driver would have nosed in.
- On Southland Dr, a driver who needs the left-turn lane is stuck in the queue beside it. A real driver squeezes in; the model's driver waits at the end of its lane until it's moved on.

Generated by `scripts/build_viewer.py` (edit `DRIVERS` there).
