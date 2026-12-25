# London Fire Brigade Calls: BigQuery SQL Analysis

*Public sector · Operations · BigQuery SQL*

**Where does the Brigade's time go?** Every incident the London Fire Brigade attended from January to April 2017 (32,247 calls), aggregated in BigQuery: what the calls were, when they came in, how fast the first pump arrived in each borough, and how much effort went on false alarms.

**[Open the interactive dashboard](https://mgonella-alt.github.io/london-fire-brigade-calls/)** · [Findings deck (PDF)](deck/london-fire-brigade-calls-findings.pdf) · [PowerPoint](deck/london-fire-brigade-calls-findings.pptx) · [SQL](sql/)

![Dashboard screenshot](images/dashboard.png)

## My approach

I wanted an operations question rather than a crime count, so I asked where the Fire Brigade’s time actually goes. The data is aggregated by ten BigQuery SQL queries, and their totals were checked against each other before anything was built. The finding I’d act on is false alarms: automatic alarms take two in five of the pumps sent, and six building types stand out as a target list for prevention work.

*Built with AI assistance (Claude). Figures checked against the source data.*

## At a glance

| Incidents, Jan–Apr 2017 | False alarms | Average first-pump attendance | Average second-pump attendance |
|---|---|---|---|
| **32,247** | **48.8%** | **5:18** | **6:39** |
| 269 a day; peak 525 on 23 Feb | automatic alarms alone: 36.6% of calls, 41% of pumps sent | target 6:00; 70.6% of incidents within 6 min | target 8:00; 78.1% within 8 min |

## Key findings

- Almost half of all calls were false alarms (48.8% of 32,247 incidents); real fires were only 20%. Automatic fire alarms (AFAs) alone made up 11,811 calls (36.6%) and used 20,031 pump attendances, 41% of all pumps sent.
- Measured per real fire, AFAs are worst in managed buildings: sheltered housing generated 1,158 AFAs against 82 fires (14 per real fire), retirement homes 26 per fire, offices 25 and primary schools 45. These property types are the obvious place to start reducing unwanted alarms.
- London's average first pump arrived in 5:18, inside the 6-minute target, and 70.6% of incidents had a pump on scene within 6 minutes. Outer boroughs lag: 3 boroughs average above 6 minutes (Hillingdon 6:13, Bromley 6:04, Enfield 6:01), against 4:25 in Kensington and Chelsea. By station ground, Whitechapel averaged 4:02 and Wennington 7:04.
- Demand follows the day: the 18:00 hour is busiest (2,187 calls), 4.5× the 04:00 low. Fires peak in the evening (19:00) while AFAs peak at 10:00, in office and school hours. Saturday is the busiest day (286 incidents a day vs 254 on Monday).
- Weather and season drive the spikes. On 23 February (Storm Doris) the Brigade attended 525 incidents, nearly double the 269 average, including 175 'making safe' jobs against 2 on a normal day. Outdoor (secondary) fires rose from 13 a day in January to 42 in April, making April the busiest month (291 incidents a day).

## What this means for an operations team

- **Unwanted fire signals are the biggest single lever.** AFAs used about two in five pump attendances. The property-type table (query 07) gives a ready-made target list: sheltered housing, care homes, offices, schools and hospitals, where alarms far outnumber real fires.
  - **Sizing it:** those six property types produced 3,645 AFAs and 6,140 pump attendances in four months, against 186 real fires. Halving their false alarms would free about **3,070 pump attendances (26 a day, 6.2% of all pumps sent)** for real emergencies, training and community safety work. Scenario computed in [`analysis/scenario.py`](analysis/scenario.py); it assumes each avoided alarm frees the pumps it actually drew.
- **Response times are a geography question.** The London-wide average meets the 6-minute target, but the borough and station-ground tables show where it does not (Hillingdon, Bromley, Enfield; Wennington, Ruislip). Those are the areas to look at for cover moves or standby pumps at peak times.
- **Plan for the evening peak and for weather.** Hourly demand rises 4.5-fold from the small hours to the early-evening peak, and a single storm day nearly doubled the workload.

## Data & method

- Aggregated in BigQuery with 10 SQL queries in sql/ (CTEs, PIVOT, window functions incl. a 7-day rolling average, APPROX_QUANTILES, UNNEST, SAFE_DIVIDE). About 13 MB scanned in total; each query was dry-run first. Outputs reconcile to the same 32,247 incidents.
- Coverage: the BigQuery public table holds 1 Jan – 30 Apr 2017 only, so 'seasonal' patterns cover four months, not a full year.
- Attendance: 1,819 incidents (5.6%) have no first-pump time and are left out of attendance figures; second-pump figures cover the 11,966 incidents where a second pump arrived. Medians use APPROX_QUANTILES. The 6- and 8-minute targets are LFB's London Safety Plan averages; '% within 6 minutes' is our own measure.
- 178 incidents are not geo-coded to a borough and are excluded from borough comparisons (they are in all London totals). Borough names are as recorded by LFB; City of London is included.

**Source:** London Fire Brigade incident records via London Datastore; BigQuery public dataset bigquery-public-data.london_fire_brigade.fire_brigade_service_calls (Open Government Licence; queried 18 Dec 2026)

## BigQuery SQL

All aggregation runs in BigQuery against the public table `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls` (32,247 incidents, 32 columns), billed to a personal Google Cloud project. Each query was dry-run first; together they scanned about 13 MB. Results are small CSVs in `data/` (one per query, same number).

| Query | What it answers | Techniques |
|---|---|---|
| [`01_borough_summary.sql`](sql/01_borough_summary.sql) | Volume, mix and attendance times by borough, with ranks | CTE, `COUNTIF`, `APPROX_QUANTILES`, `RANK() OVER`, `SUM() OVER ()`, `SAFE_DIVIDE` |
| [`02_incident_mix.sql`](sql/02_incident_mix.sql) | Incident group × stop code × property category, pumps used | Three-level `GROUP BY`, `SUM() OVER (PARTITION BY)` |
| [`03_hour_weekday.sql`](sql/03_hour_weekday.sql) | Calls by day of week and hour | `EXTRACT(DAYOFWEEK)`, `FORMAT_DATE`, conditional aggregation |
| [`04_daily.sql`](sql/04_daily.sql) | Daily incidents by group with a 7-day rolling average | `PIVOT`, `AVG() OVER (ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` |
| [`05_attendance_distribution.sql`](sql/05_attendance_distribution.sql) | First- and second-pump attendance in 30-second bins | `UNNEST` of a `STRUCT` array, `DIV` binning, `LEAST` |
| [`06_special_service_types.sql`](sql/06_special_service_types.sql) | Non-fire emergencies by type | Filter, `RANK() OVER` |
| [`07_property_type_afa.sql`](sql/07_property_type_afa.sql) | Where automatic false alarms come from, AFAs per real fire | CTE, conditional `SUM(IF(...))`, `SAFE_DIVIDE` |
| [`08_station_ground.sql`](sql/08_station_ground.sql) | Attendance by station ground; share answered by the home station | `APPROX_QUANTILES`, column-comparison `COUNTIF`, `HAVING` |
| [`09_month_stop_code.sql`](sql/09_month_stop_code.sql) | Incidents per day by month and type | CTEs, `DATE_TRUNC`, `JOIN`, `COUNT(DISTINCT)` |
| [`10_storm_doris_day.sql`](sql/10_storm_doris_day.sql) | What the Brigade did on the busiest day vs a normal day | Conditional aggregation, scalar subquery |

`analysis/p_fire.py` checks that the separate query outputs reconcile (borough, mix, hourly, daily and monthly totals all sum to the same 32,247 incidents; attendance bins match the borough counts) before building the dashboard.

## Borough view

Pick any borough in the filter to compare it with London: incident mix, first- and second-pump attendance, and where it sits among all 33 boroughs.

![Borough view: Hillingdon](images/borough_view_hillingdon.png)

## Dashboard features

- KPI cards, 7 charts, a borough league table and a **borough filter** that recomputes everything
- Hover tooltips, a table view for every chart, light/dark mode
- Colour-blind-safe palette, no dual axes, values formatted for reading

## Repository contents

```
index.html                 interactive dashboard (self-contained, Chart.js)
sql/                       the 10 BigQuery SQL queries
data/                      query results (CSV, one per query)
analysis/                  Python: checks, metrics and dashboard build
deck/                      findings deck (.pptx and .pdf)
images/                    screenshots (light, dark, borough view) and link preview
```

## Reproduce

```bash
pip install -r analysis/requirements.txt
python analysis/build.py      # rebuilds index.html from data/
```

To rerun the SQL, paste any file from `sql/` into the BigQuery console (the dataset is public; you need your own Google Cloud project for billing, and the free tier covers it).

## Tools

Google BigQuery (SQL) · Python (pandas, NumPy) · Chart.js · PowerPoint (native, editable charts) · GitHub Pages

---
Michael Gonella · Data Analytics Portfolio
