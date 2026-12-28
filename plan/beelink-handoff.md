# Moving the traffic work to the Beelink

The Beelink (Windows 11, set up 2026-12-25) is now the home of this project, so the arcade PC stays free. Everything here is meant to be run by Claude on the Beelink. Jaime only does the first part (installs and sign-ins).

## Part 1: Jaime's installs (about 15 minutes)

1. **Turn off sleep:** Settings → System → Power → Screen and sleep → set every "sleep" to **Never**. This keeps long simulations running.
2. **Install Git:** https://git-scm.com/download/win → run the installer and click Next through every screen (the defaults are fine).
3. **Install Python 3.13:** https://www.python.org/downloads/ → on the FIRST screen of the installer, **tick "Add python.exe to PATH"**, then "Install Now".
4. **Install the GitHub CLI:** https://cli.github.com → download and install.
5. **Restart the Claude app** so it sees the new programs.
6. In Claude on the Beelink, open a new Code session in a folder like `C:\Users\<you>\code` and paste in this message:

   > Please set up the Calgary traffic project from https://github.com/jaimewongly/calgary-traffic and follow plan/beelink-handoff.md, Part 2.

7. Claude runs `gh auth login` in the terminal. Choose **GitHub.com → HTTPS → Yes (authenticate Git) → Login with a web browser**. Copy the one-time code it shows, then sign in to GitHub in the browser window and paste the code. (Claude never needs your password.)

## Part 2: for Claude on the Beelink

1. **Git identity:** commits are Jaime's: `git config --global user.name "Jaime"`. For the email, ask Jaime or use her GitHub noreply address. Do not use anyone else's identity.
2. **Clone:** `gh repo clone jaimewongly/calgary-traffic` (HTTPS, using gh's login). Then `cd calgary-traffic`.
3. **Python environment** (from README "Run it on the PC"):
   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
   SUMO 1.29.0 comes from the `eclipse-sumo` pip package. It is pinned because the lock hashes depend on that build.
4. **Data that isn't in the repo** (git-ignored):
   - `.venv\Scripts\python scripts\fetch_data.py` for the City of Calgary open data.
   - `.venv\Scripts\python scripts\fetch_tmc.py` for `data/raw/tmc.json` (CalTRACS turning counts; it states no licence, so it's never committed).
   - `sim/macleod/macleod.osm.xml` and `data/raw/speeds.geojson` are in the repo (pinned).
5. **Check the model:** `.venv\Scripts\python scripts\rebuild.py --check`. Then `rebuild.py` to build it.
   - **tmc.json is pinned by hash in `data/inputs.lock.json`.** If a fresh download doesn't match the hash, don't update the lock. Ask the hub (the arcade PC) to copy over the original file. It's 176 KB, on the arcade PC at `C:\Users\justi\code\calgary-traffic\data\raw\tmc.json`. Jaime can carry it over on her USB stick or by OneDrive.
6. **Smoke test:** `.venv\Scripts\python scripts\smoke_test.py`.
7. **The Beelink can run things in parallel.** The old PC's "one process at a time" rule was because of CPU sharing. Check the core count (`(Get-CimInstance Win32_Processor).NumberOfLogicalProcessors`) and use `--max-parallel` of about cores minus 1. Keep the machine responsive enough for Remote Control.
8. **Turn on Remote Control** for the session, so Jaime can talk to it from her phone.

## Where the work stands (paused 2026-12-24)

Read `plan/calibration-log.md` (the end section "Paused") first. In short:

- **Update, Dec 27:** the main model is now p40both, 96% (95–99). See the p40 entry in the calibration log. The rest of this section is from Dec 24.
- **Model:** main at r38_loopAB, scoring 68% (66–70) on seeds 6–10, with a mean GEH of 6.06. The pages at https://jaimewongly.github.io/calgary-traffic/model/ show it.
- **Unmerged code:** branch **`review-38-wip`** (pushed for this move) has the review 38 `build_demand` and `tmc_turns` work: `--turn-cap`, `--source-targets`, `--tmc-diverge-targets` and the Glenmore ramp-cap default.
- **The run outputs from the old PC are not carried over** (git-ignored, about 75 MB each). Rebuild them on the Beelink.
- **p38drop (half done):** main's committed demand (`variants/demand_odtp.rou.xml`) with the excess Glenmore & Macleod NB-right trips (464635537#2 → 40253550, 3–6 pm) dropped. That's 1,727 trips. Score it and r38ref on seeds 6–10. Report GEH<5, GLENMORE7 B, MACLEOD15/16/17 N and not-in against r38ref. The question it answers: is the NB-right excess made of extra trips (dropping them helps) or misplaced ones (dropping them hurts)?
- **Queued next:**
  1. p38t plus the NB-left target: the main recipe `--od-pool --entrance-targets --two-pass --tmc-diverge-targets 150` plus `--turn-target 460544434#0 314490064#0 294`, on net_net_g. Run sampler seeds 42 plus 2 more, and score seeds 6–10 against r38ref.
  2. `--turn-cap 460544411 -4450423#11 35` on sampler seed 2.
- **Ideas still open:**
  - review 33's rail gates;
  - the other diverge-matched counts (Macleod & Heritage, Macleod & Southland);
  - review 35's remaining guards;
  - the long-detour repair list.

## How Jaime likes to work (short version)

- She dictates by voice, so expect speech-to-text mix-ups. She works hands-off from her phone through Remote Control.
- She likes plain-English updates and numbered plans, with pictures where they help.
- Results are estimates for exploring ideas, not engineering advice (the README says so).
- The arcade PC's Claude is the "hub". It runs the games. This Beelink session owns the traffic project.
