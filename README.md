# Calgary Signals: a traffic simulator for Calgary

Find Calgary's traffic hotspots, then test traffic-light timing changes to see if they help. Light timing is much easier to propose to a city than new lanes.

**Pages:** the homepage, with the slowest spots, the latest changes and a map with layers to switch on and off, is at <https://jaimewongly.github.io/calgary-traffic/>. The lab notebook, with every change and the full score, is at <https://jaimewongly.github.io/calgary-traffic/model/>.

**Where it stands.** The model covers south Calgary (Macleod Trail, Blackfoot, Glenmore, Elbow and Heritage), 3–5 pm on a weekday, and is being calibrated against the City's counts; the progress page has the current score. Delay, A–F grades and the "What if" panel come after calibration.

- **Homepage:** `docs/index.html` (GitHub Pages) reads `docs/data/home.json`, which `scripts/build_home.py <arm>` writes from an arm's runs. The "Latest" cards and the traced causes are written by hand at the top of that script.
- **Counts and crashes map:** `docs/counts.html`. Zoomed out, hex cells; zoomed in, roads coloured by cars per hour; closest, the signals. A time slider walks through an average weekday. The rest of Calgary is greyed out as "coming soon".
- **What the City publishes, and whether signal timings exist:** [plan/data-sources.md](plan/data-sources.md). Short answer: volumes and signal locations yes, timings no.
- **Build plan:** [plan/build-plan.md](plan/build-plan.md), including later corridors (16 Ave N, Crowchild, Deerfoot, Stoney)
- **Safety:** [plan/safety.md](plan/safety.md): collision data, an incident-hotspot layer and safety what-ifs

## Run it on the PC

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\fetch_data.py      # City of Calgary open data -> docs/data/
.venv\Scripts\python scripts\build_network.py   # OpenStreetMap -> SUMO network, checks signals
.venv\Scripts\python scripts\smoke_test.py      # 30 min of random cars, to prove it runs
python -m http.server 8000 --directory docs     # then open http://localhost:8000
```

SUMO comes from the `eclipse-sumo` pip package, so there's no separate install.

## Data and credits

- **Roads:** © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, available under the [Open Database Licence (ODbL)](https://opendatacommons.org/licenses/odbl/).
  - `sim/macleod/macleod.osm.xml` is an unchanged OpenStreetMap extract taken on 2026-12-22 with the Overpass API. It is redistributed under the ODbL.
  - The SUMO network built from it is a derived database under the same licence.
- **City of Calgary data:** from [Open Calgary](https://data.calgary.ca), under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa). It contains information licensed under the Open Government Licence – City of Calgary. The datasets used:
  - Traffic Volumes for 2019, 2022, 2023 and 2024;
  - Traffic Counts at Permanent stations;
  - Traffic Signals;
  - Traffic Incidents;
  - Speed Limits. `data/raw/speeds.geojson` is a copy of this one, as downloaded for the model.
- **Turning-movement counts:** from the City's CalTRACS site (trafficcounts.calgary.ca). These are used to split two-way daily counts by direction. They do not time the signals: the signal timings are estimated (see below). The site states no licence, so the download (`data/raw/tmc.json`) is not in this repository. `scripts/fetch_tmc.py` fetches it.

To check that a checkout holds exactly the locked model, run `.venv\Scripts\python scripts\rebuild.py --check`. To rebuild it, run `rebuild.py`.
- Simulator: [Eclipse SUMO](https://eclipse.dev/sumo/).
- Basemap: Esri World Gray Canvas.

Signal timings are **estimates** until real ones are obtained. Results are for exploring ideas, not engineering advice.
