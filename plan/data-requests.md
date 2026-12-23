# Data the City doesn't publish, and how to ask for it

Checked 2026-12-22.

## Signal timing plans: not public

- The City's open data portal (data.calgary.ca) has signal **locations** only. Its [Traffic Signals](https://data.calgary.ca/d/qr97-4jvx) dataset carries no cycle lengths, splits, offsets or phase sequences.
- Searching the catalog for "signal timing" turns up no timing dataset. The nearest are [Traffic Signal Signs](https://data.calgary.ca/d/83ga-sdh2) and the accessible-signal list.
- The City does sell a per-intersection **Traffic Signal Operation Report** describing "the operational status of a given traffic signal on a particular date and time":
  - Price: $330.90 standard, $397.05 rushed. Standard takes 6–8 weeks.
  - Order through the online form at <https://calgary-cwiprod.motorolasolutions.com/cwi/direct/RDTIMERP>.
  - Payment is by cheque to Traffic Engineering (#4009), Mobility, The City of Calgary, P.O. Box 2100, Station M, Calgary AB T2P 2M5.
  - Source: [Intersection reports and plans](https://www.calgary.ca/roads/conditions/intersection-reports-plans.html).

Three routes, cheapest first:
1. **311**: a free service request asking whether the timing plans can be shared. Use the draft below, by phone or at <https://calgary-cwiprod.motorolasolutions.com>.
2. **Access to information request**, for the timing plans of the corridor's signals. Since June 2025 this falls under Alberta's *Access to Information Act*, which replaced FOIP.
   - Fee: $25 to start a general request, possibly more for processing (you get an estimate first).
   - Submit at <https://accessandprivacy.calgary.ca/>, by the PDF form CC 0739, or by email to AccessandPrivacy@calgary.ca. Phone (403) 268-5861, option 2.
   - That office is the only one that may receive these requests.
   - Source: [Access to information requests](https://www.calgary.ca/info-requests/foip-request.html).
3. **One paid Signal Operation Report** (Macleod & Heritage is a good pick), to check our estimated timings at one key signal.

### Draft request (311 or the access-to-information portal)

> Subject: Request for traffic signal timing plans, Macleod Trail S (42 Av S to Southland Dr)
>
> Hello,
>
> I'm building a non-commercial traffic simulation of Macleod Trail S between 42 Avenue S and Southland Drive. I use the City's open data (traffic volumes, permanent count stations, signal locations), and I share the results publicly on GitHub.
>
> Could the City share the current weekday signal timing plans for the signals on this stretch, and on the cross streets within about one block of Macleod? I'm after the PM peak plan (roughly 3–6 pm) in particular. The useful parts are:
> - cycle length, phase sequence and splits (or the green, yellow and all-red times),
> - offsets and the coordination reference, and
> - which phases are actuated, with their minimum and maximum greens.
>
> Any format is fine, such as controller printouts, timing sheets or a spreadsheet. I don't need anything for a specific date or incident. A standard current plan is perfect. If there's a simpler or cheaper way to get this, or a contact in Traffic Engineering who handles such requests, I'd be grateful for a pointer.
>
> Thank you very much,
> Jaime

(Send it yourself. Nothing has been submitted.)

## Turning-movement counts: public, via CalTRACS (this corrects `data-sources.md`)

`data-sources.md` says there are no public turning-movement counts. **There are.** They aren't on the open data portal; they're in **CalTRACS**, the Calgary Traffic Count System, at <https://trafficcounts.calgary.ca/>.

- **Coverage.** The City describes it as 40+ years of counts, "free to access under The City's Open Government License".
- **What a count holds.** Intersection counts give left, through and right movements from each approach, plus pedestrians, bikes and trucks. Manual counts run April–October, usually in 6-hour blocks.
- **Downloads.** Quick View summaries, or PDF and Excel reports.
- **Source:** [Calgary Traffic Counts System](https://www.calgary.ca/planning/transportation/traffic-counts.html) and the CalTRACS FAQ.

Its map layer "Traffic Counts at Intersection" lists **331 count locations inside our network box**. The latest study at each of those below is 2022 or newer:

| Intersection | Latest study |
|---|---|
| Glenmore Tr / Macleod Tr | 2026-11-23 |
| Blackfoot Tr / Heritage Dr | 2026-07-23 |
| 36 Av SE / Macleod Tr | 2025-02-06 |
| Macleod Tr / Southland Dr | 2024-08-15 |
| Macleod Tr / Willow Park Dr | 2024-08-15 |
| Macleod Tr / 46 Av SW | 2024-08-19 |
| Macleod Tr / 90 Av SE | 2024-06-03 |
| 39 Av SE / Macleod Tr | 2024-08-02 |
| 86 Av SE / Macleod Tr | 2023-10-17 |
| Macleod Tr / Heritage Dr | 2022-10-04 |
| Macleod Tr / 42 Av | 2022-08-23 |
| Macleod Tr / 50 Av SW | 2022-08-25 |
| 58 Av SW / Macleod Tr | 2022-10-17 |
| Glenmore Tr / Elbow Dr (both ramps) | 2022-08-31 |
| Blackfoot Tr / 42 Av SE | 2022-06-27 |
| Blackfoot Tr / 58 Av SE | 2025-09-25 |
| Heritage Dr / Fairmount Dr | 2024-09-10 |

These are the targets the demand work is missing: left turns, ramp terminals, Chinook access. They could also become hold-out checks for `validate.py` (turning shares at intersections we don't calibrate on).

How to get them:
- Easy way: in a browser, search an intersection on CalTRACS and download the Excel report.
- Scripted way: the site reads an ArcGIS MapServer through its own proxy (`/proxy/proxy.ashx?https://GISSERVERNAME/arcgis/rest/services/ext_TrafficCounts/TCDynamicMap/MapServer/1/query?...`). That is how the list above was made. The per-study counts come from another endpoint that I haven't mapped yet.

Questions about CalTRACS go to 311, or the transportation-data service request at <https://calgary-cwiprod.motorolasolutions.com/cwi/direct/TPDATAST>.
