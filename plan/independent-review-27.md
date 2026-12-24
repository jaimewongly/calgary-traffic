# Independent review 27 of the Macleod model: fresh regressions from the r26 adoption and the review 25 pipeline

Written against main at `1867603` (r26 `elbow49` adopted, 65% GEH<5), while r27 was running.

## What I had, and what I did

- **Read first:** reviews 23, 24 and 25 in full; the summary and run sections of review 26; the summaries and findings lists of reviews 1 to 22; the calibration log to r26.
- **Code:** `rebuild.py` and `experiment.py` line by line; the `dd4a8e8` diff of `build_network.py`, `build_demand.py`, the lock, `.gitignore`, the README and `requirements.txt`.
- **Runs, read-only:** the hourly edge files and `stats.xml` of all five seeds of `r25_bestlocal`, `r26_base`, `r26_elbow49`, `r26_sfdrive`, `r26_circles` and `r26_tagged`; seed 1's 15-minute edge and lane data for `r26_base` and `r26_elbow49`; `r23_join5` for six start edges.
- **r27, as far as it had got:** `r27_base` seeds 2 to 5 were finished. `r27_base` seed 1 and `r27_bestneed` seed 1 were running. `42wblead` and `elbowsouth` had not started. So for the arms I checked the **inputs** (the `bestneed` demand and the two signal files), not results.
- **Files hashed:** the committed OSM extract, speed limits and signal file in a fresh worktree; main's built network, demand and signal file; every file in `runs/frozen/`; the r26 and r27 variant files.
- **Nothing was simulated.** No SUMO, netconvert or duarouter was run. Nothing in main's checkout was written, and no process was stopped.
- Hashes are `rebuild.sha()` (review 25's content hash), first 12 characters. Lane strings run kerb to median. "veh-h" is SUMO's `timeLoss` in vehicle-hours for 4 to 5 pm.

## Summary, ranked

| # | Finding | Kind | Size |
|---|---|---|---|
| 1 | **Every `--diag` seed stalls three minutes in, and the PC was one launch from a full stop.** The seed-1 SUMO of each arm blocks on its warning pipe at about 4 kB and holds its slot until the launcher has queued every other job. At 8:40 pm, 11 of the 12 SUMO processes on the PC were stalled like this (2 of main's, 9 of the helper's) and one was working | Bug, live | No score effect. It decides whether r27 and the helper's batch finish at all. r26 took 2 h 24 min for 25 runs because of it |
| 2 | **elbow49 moved the Elbow queue 1 km north.** The south signal of the Elbow group passes the same 597 cars an hour as before. Of the 114 extra cars past 50 Ave, 50 reach it. Delay there is up in every seed, and 35 more cars an hour take the Crescent Boulevard short cut. ELBOW4 B now passes 5 of 5, by 9 to 19 cars | Fresh regression, real | ELBOW4 B's 1.4 points sit on a margin of 1 to 2% |
| 3 | **Four sites sit within 35 cars an hour of the GEH 5 line in every seed.** ELBOW4 B, GLENMORE7 B and ELBOW5 B just inside, MACLEOD13A N just outside. A change of half a percent in Glenmore's flow takes GLENMORE7 B from 5 of 5 to 0 of 5 and trips the new guard | How to read r27 | 5.5 points that can change sides on a 1 to 2% flow change |
| 4 | **`42wblead` has no site to win and leaves 42 Ave eastbound one lane at 0.8 to 0.9 of a 14 s green.** The two westbound sites it protects already pass 5 of 5; the third cannot pass. It also interacts with `elbowsouth`, and r27 tests each alone | Arm design | Score: 0 expected. Judge it on delay, and run the pair before adopting both |
| 5 | **The lock still stops a clean clone, for a file the build never reads.** `tmc.json` is a required input, and nothing in `rebuild.py`'s chain opens it. Also: later arms are frozen only when they reach the head of the queue, and the `bestneed` rule exists only in a scratch script | Pin | Reproducibility; no score effect |

**What is sound:**
- The committed OSM extract and speed limits are the files the lock pinned before the rewrite, byte for byte.
- The new hashes agree everywhere I could test them: worktree, main, frozen copies and variants.
- `r27_base` seeds 2 to 5 repeat `r26_elbow49` to the last digit.
- The `best_lanes()` guard is correct and changes nothing in main's model.
- The `bestneed` demand is exactly review 24's rule, with every route untouched.
- The other things that moved under elbow49 (MACLEOD17 N, MACLEOD13A N, Macleod at Glenmore, collisions) are seed noise. The evidence is in section 2c.

---

## 1. The `--diag` seed stalls, and takes a slot with it

### 1a. What happens

- `experiment.py` starts each SUMO with `stderr=subprocess.PIPE` (line 225) and reads that pipe only in the scoring loop, after **every** job has been launched.
- For the `--diag` seed it removes `--no-warnings` and adds `--log`. SUMO then writes each warning to the log file and to stderr.
- A Windows pipe holds 4,096 bytes. When it is full, SUMO blocks on the next warning. Nothing reads the pipe until the launch loop ends.
- The blocked process is still "running", so it keeps one of the launcher's `--max-parallel` places and one of the 12 shared slots.

### 1b. Evidence, 8:37 to 8:41 pm

| Process | Started | CPU time, two samples 20 s apart | `sumo.log` |
|---|---|---|---|
| `r27_base_s1` | 7:50 pm | 180.4 s, 180.4 s | 4,130 bytes, ends mid-line at 15:32 simulated |
| `r27_bestneed_s1` | 8:18 pm | 191.5 s, 191.5 s | 4,129 bytes, ends mid-line |
| Nine helper runs, each an arm's seed 1 | 5:32 to 8:13 pm | unchanged in all nine | 4,129 to 4,131 bytes in the four I opened |
| One helper run, a seed 2 | 8:23 pm | 636 s, 647 s | none (not a diag seed) |

- Every stalled log stops within 35 bytes of the pipe size. The finished diag logs (`r25_bestlocal_s1`, `r26_elbow49_s1`) are 26 to 29 kB.
- No file in `r27_base_s1` has been written since 7:53 pm.
- **12 SUMO processes were alive, which is `SUMO_SLOTS`.** `take_slot()` waits while that is true. `r27_bestneed_s2` had its `run.json` at 8:18 pm and no SUMO 20 minutes later.

### 1c. What it has cost, and what comes next

- **r26:** 25 runs took from 5:23 to 7:47 pm. Each arm's seed 1 stalled as it was launched, so the batch ran on 5, then 4, 3, 2 and 1 places of 6. `r26_elbow49_s1` started at 5:23 and finished at 7:22. The same shows in r25 (review 25: "`run.json` at 16:27:48, SUMO's first file at 16:41:10").
- **Results are not harmed.** A stalled run resumes when its pipe is read, and its numbers are the same. `r27_base` seeds 2 to 5 prove the rest of the path.
- **The stop.** A launcher drains its stalled runs only after it has launched its last job. If the stalled count reaches 12, no launcher can launch, so none ever drains. At 8:40 pm the count was 11. The next diag seed to start, from either batch, makes 12. Main's next one is `r27_42wblead_s1`, four jobs away.
- **Inside one batch:** with `--max-parallel 6`, a batch of six or more `--diag` arms stops by itself, whatever else is running.

### Fix

1. In `experiment.py`, send stderr to a file in the run folder (`stderr.txt`), not to a pipe, and print its last line when a run fails. One line changed, plus the failure message.
2. For the batches now running: whoever owns each launcher should check `tasklist` for 12 `sumo.exe` with no CPU movement. If it has stopped, stop that launcher and its own SUMO processes, apply fix 1 and relaunch. The frozen inputs make the relaunch read the same files.
3. Review 25's "reuse a baseline by hash" would have saved the five `r27_base` runs. They repeat `r26_elbow49`, and four are already known to match.

---

## 2. elbow49: what got worse

### 2a. Per seed and per hour

| | Seed 1 | Seed 2 | Seed 3 | Seed 4 | Seed 5 |
|---|---|---|---|---|---|
| Sites passing, 4 to 5 pm, base → elbow49 | 46 → 47 | 46 → 48 | 45 → 47 | 47 → 47 | 46 → 48 |
| Mean GEH, 4 to 5 pm | 7.30 → 6.97 | 7.07 → **7.26** | 7.15 → 7.02 | 7.21 → 6.88 | 7.18 → 7.00 |
| Sites passing, 3 to 4 pm (not scored) | 38 → 38 | 39 → 39 | 40 → 38 | 39 → 39 | 39 → 39 |
| Collisions | 17 → 29 | 22 → 20 | 20 → 22 | 19 → 24 | 24 → 20 |
| Emergency braking | 21 → 16 | 21 → 22 | 18 → 25 | 15 → 20 | 14 → 26 |
| Cars moved on | 103 → 119 | 99 → 110 | 112 → 95 | 111 → 96 | 119 → 101 |
| Cars not in | 1,444 → 1,379 | 1,372 → 1,399 | 1,436 → 1,413 | 1,394 → 1,369 | 1,378 → 1,377 |

- By review 25's rule: GEH<5 up 1.9 points, mean GEH down 0.16, so "neutral", as the log says. Adopted on its target.
- **The gain is in the second hour only.** ELBOW5 A from 3 to 4 pm: 954 → 960. From 4 to 5 pm: 978 → 1,092, and +110 to +120 in every seed.
- Total delay, 4 to 5 pm: 1,587 → 1,526 veh-h. The four pieces south of 50 Ave give back 31 of that.

### 2b. The real regression: the queue moved to the Elbow group's south signal

Elbow northbound from 50 Ave, 5-seed means, 4 to 5 pm:

| Piece | Cars, base → elbow49 | Change |
|---|---|---|
| Stop line at 50 Ave `1475145921#0` (ELBOW5 A) | 978 → 1,092 | +114 |
| North of 49 Ave `254243189#0` | 938 → 988 | +50 |
| `254243189#7` | 922 → 972 | +50 |
| leaving it for Crescent Boulevard `-172445683` | 25 → 60 | **+35** |
| `254243189#9` | 732 → 741 | +9 |
| Into the south signal `254243189#10` | 592 → 597 | **+5** |
| ELBOW4 B `46786911` | 940 → 958 | +18 |

- **The south signal is full.** It passed 592 before and 597 now. Review 24 (section 5) measured it at 36 s of 150 s and "full at about 600".
- **Delay on that approach is up in every seed:** 19.6, 18.3, 19.1, 18.0, 20.2 veh-h before; 20.6, 22.0, 21.3, 20.6, 21.6 after. Every seed after is above the highest seed before.
- **The Crescent Boulevard short cut gained cars in every seed:** 37, 14, 29, 22, 24 an hour before; 42, 91, 55, 40, 70 after. This is the short cut reviews 14 and 23 found carrying four to five times its count.
- **ELBOW4 B passes on the thinnest margin in the model.** The pass band starts at 945. The five seeds are 963, 954, 955, 964, 956. Before: 939 to 947, passing in one seed.

**So the log's "ELBOW4 B 1 → 5 of 5" is true and fragile.** elbow49 won two sites. One of them, 1.4 points, rests on 9 to 19 cars an hour at a signal that is at its limit.

### Fix

`elbowsouth` (48 / 33 / 57 s) is already in r27 and is the right arm. Its targets have changed since review 24 wrote them:

- **Judge it on:** ELBOW4 B's margin (expect about 1,000 to 1,020, GEH under 3), delay on `254243189#10` (expect under 15 veh-h), and cars on `-172445683` back to about 25 an hour.
- **Do not judge it on sites won.** ELBOW4 B already passes, so the rule will print "neutral". It is worth adopting on the margin alone.
- I checked the file: one signal changed, two phases, the cycle still 150 s, and the state strings fit the adopted network (17 links).

### 2c. What looks like a regression and is not

| Site or place | Change | Why it is noise |
|---|---|---|
| MACLEOD17 N | 3 → 2 seeds passing; mean 1,684 → 1,607 | The Southland queue either spreads or it does not (reviews 19 and 24). Seeds before: 1,590, 1,735, 1,452, 1,771, 1,871. After: 1,572, 1,753, 1,531, 1,445, 1,733. Over the five r26 arms it passes 13 of 25 seeds (3, 2, 4, 1, 3), with no pattern by arm. It is 5 km from the change |
| MACLEOD16 S | Seed 2: 1,763 → 1,582. Seed 4: 1,593 → 1,939 | The same queue, the other direction. It is why seed 2's mean GEH rose |
| MACLEOD13A N | 1 → 0 seeds passing | The flow did not move: 1,793 → 1,785. It is over its count, 9 to 35 cars outside the band (section 3) |
| Macleod southbound near Glenmore `1570329008` | +3.8 veh-h, up in 4 seeds | `r26_sfdrive`, which touches nothing near it, ranges from 14.8 to 28.4 on the same piece |
| BLACKF6 B, BLACKF7 B | −19 and −18 cars | Seeds 4 and 5 only (−39 to −54); seeds 1 to 3 within 11. Both fail in both arms |
| SOUTHL5 B, SOUTHL6 A, 3 to 4 pm | 1 → 0 seeds passing each | Flows within 5 cars; the hour is not scored |
| Collisions | 20.4 → 23.0 a run | One seed (17 → 29) carries it; two seeds fell. Emergency braking is up in four seeds of five (17.8 → 21.8), which is worth a second look when r27's base seed 1 has a log |

No site passes in fewer than 5 seeds where it passed in 5 before.

---

## 3. Four sites on the line

Per-seed flows in `r26_elbow49`, 4 to 5 pm, against the band of flows that give GEH under 5:

| Site | Count | Pass band | Five seeds | Margin |
|---|---|---|---|---|
| ELBOW4 B | 1,105 | 945 to 1,277 | 963, 954, 955, 964, 956 | inside by 9 to 19 |
| GLENMORE7 B | 3,587 | 3,294 to 3,892 | 3,326, 3,315, 3,312, 3,318, 3,308 | inside by 14 to 32 (0.4 to 1%) |
| MACLEOD13A N | 1,561 | 1,370 to 1,764 | 1,794, 1,782, 1,799, 1,775, 1,773 | outside by 9 to 35 |
| ELBOW5 B | 1,568 | 1,377 to 1,772 | 1,403, 1,411, 1,403, 1,401, 1,392 | inside by 15 to 34 |

- These four sites are 5.5 points of the score. Each can change sides in all five seeds on a flow change of 1 to 2%, which no arm can be said to cause or not cause.
- **Review 25's guard "no site from 5 of 5 to 0 of 5" will fire on these first.** A Glenmore flow 0.5% lower fails GLENMORE7 B in every seed. That would hold an arm that is otherwise better, for a change of 15 cars in 3,300.
- Two more miss by a little in every seed: BLACKF7 B (short by 50 to 85 of 2,260) and GLENMORE8 B (short by 52 to 124 of 4,768).

### Fix

1. In `experiment.py`, print beside each verdict the sites whose pass count changed by 3 seeds or more, with their margin to the band in cars. Then a reader can see "GLENMORE7 B, 5 → 0, by 12 cars" for what it is.
2. Change the guard to "no site from 5 of 5 to 0 of 5 **with a mean flow change over 2% of the count**".
3. When reading r27: a move of 1.4 or 2.7 points that comes from the four sites above is not an effect.
4. GLENMORE7 B and MACLEOD13A N are worth a look for their own sake. GLENMORE7 B is 7.6% under its count in every seed, and MACLEOD13A N 14% over. A small real fix at either is a safe 1.4 points.

---

## 4. The r27 arms: confounds

### 4a. `r27_base`

- Network `18c0e082f6c6`, demand `0584414be213`, signals `fab734d9eeeb`: the three locked hashes.
- Seeds 2 to 5 equal `r26_elbow49` seeds 2 to 5 in sites passing, mean GEH, trips, cars moved on, collisions and cars not in. The frozen-copy path changed nothing.

### 4b. `bestneed`: clean

- Same network and signals as the base. The demand `67ce386c79cc` differs from the base demand in `departLane` only: 115,471 cars, every route and departure time the same.
- 7,823 cars on "best", 107,648 on "free". I recomputed review 24's rule (some lane of the first edge has no connection to the second edge; motorway and trunk starts stay "free") on both the r26 and the adopted network. The file matches it for every car on both. elbow49 changed no start edge.
- **A limit of the rule, checked and harmless.** It looks one edge ahead. About 12,000 cars in the two hours start on a multi-lane edge where a lane runs out within 100 m after the first edge: Macleod north `204201284#0`, Blackfoot north `200876378#0`, Elbow south `200345622#6`, Southland Drive SW `1340646383`. All of these ran on "free" in `r23_join5` with no cars moved on and under 1 veh-h of delay, so going back to "free" there is safe.
- **It cannot move the score.** Its target, the 58 Ave double left, is not a count site. Expect "neutral". Judge it on review 24's three checks: 835 cars started at `478994853#0` in two hours, cars not in down by about 90, Elbow north still at about 363 an hour.
- **The file was made outside the repo.** `best_lanes()` on main still writes "best" at every local start. See section 5c.

### 4c. `42wblead`

The file differs from the base in one signal: the 40 s 42 Ave phase becomes a 26 s westbound lead and a 14 s shared phase. The cycle stays 150 s and Macleod keeps its green. (Review 24 proposed taking 4 s from Macleod; the arm does not, which is the safer choice.)

- **No site to win.** 42AVS2 B and 42AVS2A B pass 5 of 5 at GEH 2.8 and 2.9 on the new base. 42AVS2B B is at GEH 20 (417 against 940) and cannot pass on 60 more cars.
- **Eastbound is one lane for right, through and left** (`460895709#0`, links 14 to 16). It carries 119 to 136 an hour. 14 s of 150 s is room for about 145 to 165. So it will run at 0.8 to 0.9 of its green, on a lane where one waiting left-turner stops everyone.
- **The eastbound side is where the failing sites are:** 42AVS2 A, 42AVS2A A and 42AVS2B A are at GEH 9 to 11, all under their counts. If the eastbound queue grows, they fall further, and mean GEH with them.
- **Interaction with `elbowsouth`.** That arm lets more Elbow northbound cars through, and some of them are the Lansdowne detour that arrives here eastbound. r27 tests each arm alone against the base. The sum of two single-arm results is not the result of both.

**Judge it on:** delay on `-127619018#5` (16.5 veh-h in r25; expect under 8), the westbound left served (about 302; expect about 380), and the eastbound queue on `460895709#0` (0.6 veh-h today; over 3 is a fail). If `42wblead` and `elbowsouth` both look good, run the pair as one arm before adopting both.

---

## 5. The lock, the hash and the committed data

### 5a. What checks out

| File | Worktree from origin/main | Main's folder | Lock |
|---|---|---|---|
| `macleod.osm.xml` | `20d2b06c6acc` | `20d2b06c6acc` | same |
| `speeds.geojson` | `1cdda17968ec` | `1cdda17968ec` | same |
| `timings_estimated.add.xml` | `fab734d9eeeb` | `fab734d9eeeb` | same |
| `macleod.net.xml` | not built | `18c0e082f6c6` | same |
| `demand.rou.xml` | not built | `0584414be213` | same |

- **The committed data is the frozen input.** The raw hash of the committed OSM file, checked out on Windows, is `093b40e19e45`, which is the value the lock held from its first commit until the rewrite. The speed file's hash never changed. Main's `tmc.json` has the raw hash the old lock held.
- The OSM file's own header says `osm_base="2026-12-22T18:30:21Z"`, which agrees with the README's date. Neither committed file holds a local path. The speed file has 141 segments, all inside the network's bounds.
- The OSM file is stored with LF in git and checked out with CRLF here; `sha()` gives the same value for both, as intended.
- Every file in `runs/frozen/` hashes to its own name. `net_elbow49`, `net_r27base` and main's network are one network under three different headers. `demand_bestlocal`, `demand_r26base`, `demand_elbow49` and main's demand are one demand.
- The lock's three outputs are the files `r26_elbow49` ran on. That run predates hashes in `run.json`, so I matched them by hashing its variant files.

### 5b. `tmc.json` blocks a clean clone for nothing

- `rebuild.py` lists `data/raw/tmc.json` in `INPUTS`. Step 1 stops if it is missing, and `--check` counts it as a difference.
- Nothing in the chain reads it. `build_network.py` and `estimate_timings.py` have no reference to it; only `build_demand.py` and `tmc_turns.py` do. The rebuild starts from the committed `demand_odtp.rou.xml`.
- The file is not in the repo (no licence), so a fresh clone cannot pass step 1, though it now holds everything the three locked files are made from.
- The README says the turning counts "are used to time the signals". They are used for direction splits and turn targets when a demand is fitted.

**Fix:** take `tmc.json` out of `rebuild.py`'s `INPUTS`, and check it in `build_demand.py`, which is where it is read. Keep its hash in the lock under a separate key. Correct the README line. Then run `rebuild.py` once in a fresh worktree: that is the test of the content hash that nobody has run yet (I could not, without running netconvert).

### 5c. Smaller gaps in the rewrite

1. **Arms are frozen one at a time.** The copy is made inside the launch loop, which waits for a slot between jobs. At 8:40 pm, 50 minutes into r27, `runs/frozen/` held no copy of `timings_42wblead` (`b7e6b87482b4`) or `timings_elbowsouth` (`0153ca2c2480`). An edit to either before its arm reaches the head of the queue is what runs. **Fix:** a first pass that hashes and copies every arm's three files and prints the table, then the launch loop.
2. **The lane mix and `net_sha256` are read from the live path**, not from the frozen copy. Read the frozen copy.
3. **No second hash at scoring** (review 25, section 4, fix 2), and **run folders are still reused, not cleared** (fix 3).
4. **The entrance-site list still comes from the default network** whatever `--net` says (review 25, smaller things).
5. **`run.json` lists the live signal path under `additional`** while the run used the frozen one. The `frozen` block is right; a reader of `additional` is misled.
6. **`sha()` can loop for ever** on a file that has `<?` or `<!` with no closing mark (a truncated download). `find()` returns −1, the code adds 2 and searches again from position 1. One guard line.
7. **`bestneed` is not in the code.** If it is adopted, the rule has to be written into `best_lanes()`, and the rebuilt demand must hash to `67ce386c79cc` with 7,823 "best" and 107,648 "free". If it does not, what was tested is not what was adopted (review 25, finding 2, again).
8. **The helper will be out of step again.** Its files now get "best" at every local start from the fixed `best_lanes()`. After a `bestneed` adoption they need rebuilding, or its arms start from a different lane rule than main's baseline.
9. **The 65% is on the seeds it was chosen on.** It is the best of four arms on seeds 1 to 5. `--seed-from` exists and has not been used. Expect about 64 on seeds 6 to 10 (review 25, section 5d, item 6).

### 5d. The `best_lanes()` guard

- **Correct.** The pattern now matches `<vehicle>` and `<flow>`. The guard counts the "free" elements left after the pass, subtracts the ones kept "free" on purpose, and stops on any remainder. An element with a named route, a route distribution or a child before its `<route>` would not match the pattern, and the guard would catch it.
- **It changes nothing in main's model.** Main's built demand is all `<vehicle>` (duarouter writes the flows out). It hashes to `0584414be213` before the change (`demand_bestlocal`, built at 4:27 pm) and after (main's file, built at 7:49 pm): 77,341 "best", 38,130 "free".
- **It does change the committed flow files, as intended.** Run on them here:

  | File | Flows | To "best" | Kept "free" (motorway or trunk start) | Unmatched |
  |---|---|---|---|---|
  | `demand_odtp.rou.xml` | 6,174 | 5,551 | 623 | 0 |
  | `demand_r17e_fix43.rou.xml` | 4,878 | 4,782 | 96 | 0 |
  | `demand_ctrl.rou.xml` | 17,302 | 15,443 | 1,859 | 0 |

- **Two things it does not cover.** Neither occurs in any file today.
  - A route of one edge: the pattern reads the edge id with its closing quote, so a one-edge route that starts on a motorway would get "best". Match `[^" ]+` for the edge.
  - A `<trip>` with `departLane="free"`: the guard counts vehicles and flows only.

---

## Checked and found fine

- The scorer on r26: every per-seed figure I recomputed from the edge files matches `results.csv` and the log's table.
- `r26_base` equals `r25_bestlocal` in every seed, both hours.
- elbow49's network change is the one connection review 23 specified: `460544448#0` → `1270800555` is now lane 0 → 0, lane 1 → 1 and lane 1 → 2. The 50 Ave slip still enters lane 0 from the lower-priority road.
- No delay appears on the three short pieces north of the 50 Ave junction (0.0 veh-h, 44 to 45 km/h), so the slip merge is not a new conflict.
- The four pieces south of 50 Ave went from 7 to 13 km/h to 33 to 46 km/h.
- `requirements.txt` pins SUMO and sumolib to 1.29.0, the version in the run headers.

## The five most valuable next actions

1. **Stop the pipe stall** (section 1): stderr to a file. Check both running batches for 12 idle SUMO processes before waiting on them any longer.
2. **Read `elbowsouth` on ELBOW4 B's margin, the south-signal delay and the Crescent short cut**, not on sites won (section 2b). Adopt it on those if they move as expected.
3. **Print site margins with each verdict and loosen the 5-to-0 guard to real flow changes** (section 3). Look at GLENMORE7 B and MACLEOD13A N directly.
4. **Read `42wblead` on delay, watch the eastbound lane, and run it together with `elbowsouth` before adopting both** (section 4c).
5. **Take `tmc.json` out of the rebuild's inputs, freeze every arm before the first launch, and put the `bestneed` rule in `best_lanes()` before adopting it** (sections 5b and 5c). Then rebuild once in a fresh worktree to prove the lock.

## Not checked

- Any r27 arm's results. Only `r27_base` seeds 2 to 5 were finished.
- Whether a fresh build from the committed inputs gives `18c0e082f6c6`. That needs netconvert, which I did not run.
- Whether the stalled runs were later drained or stopped. I looked between 8:37 and 8:41 pm and touched nothing.
- The helper's slot use beyond counting its processes. Its launcher's settings and queue were not read.
- Where on the 39 Ave, Glenmore ramp or elsewhere the extra emergency braking under elbow49 falls. The r26 seed-1 logs are there; I did not split them by place.
- Why the Elbow northbound gain appears only after 4 pm (a queue that used to form by then, or rerouting).
- The pages rebuilt at `1867603`.
- The scripts for this review are in the session scratch folder `r27` (a temp folder; copy them if they should be kept).
