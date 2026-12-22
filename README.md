# Calgary Signals: a traffic simulator for Calgary

Find Calgary's traffic hotspots, then test traffic-light timing changes to see if they help. Light timing is much easier to propose to a city than new lanes.

**First draft.** The map shows real City of Calgary counts on the first corridor, Macleod Trail (42 Av S to Southland Dr). The SUMO road network for that stretch builds and runs. Delay, A–F grades and the "What if" panel come after calibration.

- **Map:** `docs/index.html` (GitHub Pages). Zoomed out, hex cells; zoomed in, roads coloured by cars per hour; closest, the signals. A time slider walks through an average weekday. The rest of Calgary is greyed out as "coming soon".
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

- Traffic volumes, count stations and signal locations: [City of Calgary Open Data](https://data.calgary.ca), under the Open Government Licence – City of Calgary.
- Roads: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL).
- Simulator: [Eclipse SUMO](https://eclipse.dev/sumo/).
- Basemap: Esri World Gray Canvas.

Signal timings are **estimates** until real ones are obtained. Results are for exploring ideas, not engineering advice.
