"""London Fire Brigade service calls, Jan-Apr 2017: spec for the Chart.js dashboard, built from the BigQuery exports in data/."""
from pathlib import Path
import pandas as pd, numpy as np
from helpers import *

D = str(Path(__file__).resolve().parent.parent / "data") + "/"
NAMES = {"KENSINGTON AND CHELSEA": "Kensington and Chelsea", "HAMMERSMITH AND FULHAM": "Hammersmith and Fulham",
         "BARKING AND DAGENHAM": "Barking and Dagenham", "RICHMOND UPON THAMES": "Richmond upon Thames",
         "KINGSTON UPON THAMES": "Kingston upon Thames", "CITY OF LONDON": "City of London"}
GROUPS = ["False Alarm", "Special Service", "Fire"]
GLAB = {"False Alarm": "False alarms", "Special Service": "Special services", "Fire": "Fires"}
TARGET1, TARGET2 = 360, 480          # LFB London Safety Plan: 1st pump 6 min, 2nd pump 8 min on average


def mmss(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def bname(x):
    return NAMES.get(x, x.title())


def load():
    b = pd.read_csv(D + "01_borough_summary.csv")
    mix = pd.read_csv(D + "02_incident_mix.csv")
    hw = pd.read_csv(D + "03_hour_weekday.csv")
    day = pd.read_csv(D + "04_daily.csv", parse_dates=["date_of_call"])
    att = pd.read_csv(D + "05_attendance_distribution.csv")
    ss = pd.read_csv(D + "06_special_service_types.csv")
    afa = pd.read_csv(D + "07_property_type_afa.csv")
    st = pd.read_csv(D + "08_station_ground.csv")
    mon = pd.read_csv(D + "09_month_stop_code.csv", parse_dates=["month"])
    storm = pd.read_csv(D + "10_storm_doris_day.csv")
    total = b.incidents.sum()
    # integrity checks: every query reconciles to the same 32,247 incidents
    assert total == 32247
    for x in (mix.incidents.sum(), hw.incidents.sum(), day.incidents.sum(), mon.incidents.sum()):
        assert x == total, x
    assert att[att.pump == "first"].incidents.sum() == b.with_first_time.sum()
    assert att[att.pump == "second"].incidents.sum() == b.with_second_time.sum()
    assert ss.incidents.sum() == b.special_services.sum()
    assert storm.on_23_feb.sum() == day.set_index("date_of_call").loc["2017-02-23", "special_services"]
    return b, mix, hw, day, att, ss, afa, st, mon, storm


def fire():
    b, mix, hw, day, att, ss, afa, st, mon, storm = load()
    T = int(b.incidents.sum())
    grp = mix.groupby("incident_group").incidents.sum()
    code = mix.groupby("stop_code_description")[["incidents", "pumps_total"]].sum()
    pumps = int(mix.pumps_total.sum())
    afa_n, afa_p = int(code.loc["AFA", "incidents"]), int(code.loc["AFA", "pumps_total"])
    fa_pct = grp["False Alarm"] / T * 100

    # London-wide attendance (exact means re-weighted from borough means; counts from the binned distribution)
    first_mean = (b.first_mean_s * b.with_first_time).sum() / b.with_first_time.sum()
    second_mean = (b.second_mean_s * b.with_second_time).sum() / b.with_second_time.sum()
    within6 = (b.first_within_6min_pct / 100 * b.with_first_time).sum() / b.with_first_time.sum() * 100
    within8 = (b.second_within_8min_pct / 100 * b.with_second_time).sum() / b.with_second_time.sum() * 100
    no_first = T - int(b.with_first_time.sum())

    geo = b[b.borough != "NOT GEO-CODED"].copy()
    geo["name"] = geo.borough.map(bname)
    geo = geo.set_index("name")
    geo["first_min"] = geo.first_mean_s / 60
    geo["rank_first"] = geo.first_mean_s.rank().astype(int)
    geo["rank_fa"] = geo.false_alarm_pct.rank(ascending=False).astype(int)
    geo["rank_inc"] = geo.incidents.rank(ascending=False, method="min").astype(int)
    NB = len(geo)
    by_first = geo.first_min.sort_values()
    by_fa = geo.false_alarm_pct.sort_values(ascending=False)
    over = geo[geo.first_mean_s > TARGET1].sort_values("first_mean_s", ascending=False)

    # daily
    days = day.set_index("date_of_call")
    peak = days.incidents.idxmax()
    avg_day = days.incidents.mean()
    dlabels = [d.strftime("%-d %b") for d in days.index]

    # hour of day
    hr = hw.groupby("hour_of_call")[["incidents", "fires", "special_services", "false_alarms", "afa"]].sum()
    dow = hw.groupby(["dow_num", "dow"]).incidents.sum().reset_index()
    ndays = day.groupby(day.date_of_call.dt.strftime("%a")).size()
    dow["per_day"] = dow.apply(lambda r: r.incidents / ndays[r.dow], axis=1)
    dow = dow.set_index("dow")

    # monthly per-day rates
    mp = mon.pivot_table(index="month", columns="stop_code_description", values="per_day", aggfunc="sum").fillna(0)
    mlab = [m.strftime("%b") for m in mp.index]
    sec_jan, sec_apr = mp["Secondary Fire"].iloc[0], mp["Secondary Fire"].iloc[-1]
    mtot = day.groupby(day.date_of_call.dt.month).incidents.mean()

    # AFAs by property type
    afa["label"] = afa.property_type.str.strip()
    top_afa = afa.head(10)
    sh = afa.set_index("label")
    def pt(k): return sh.loc[k]
    shelt, office, retire, prim = pt("Self contained Sheltered Housing"), pt("Purpose built office"), pt("Retirement/Old Persons Home"), pt("Infant/Primary school")

    # special services
    ss10 = ss.head(10)
    stm = storm.set_index("type")
    ms = stm.loc["Making Safe (not RTC)"]

    # stations
    fastest, slowest = st.iloc[0], st.iloc[-1]

    def mixbar(row):
        return [row.false_alarms / row.incidents * 100, row.special_services / row.incidents * 100, row.fires / row.incidents * 100]
    lon_mix = [grp["False Alarm"] / T * 100, grp["Special Service"] / T * 100, grp["Fire"] / T * 100]

    views = {}
    views["All London"] = {
        "kpis": [
            ["Incidents, Jan–Apr 2017", n(T), f"{avg_day:.0f} a day; peak {n(days.incidents.max())} on {peak:%-d %b}"],
            ["False alarms", pct(fa_pct), f"automatic alarms alone: {afa_n / T * 100:.1f}% of calls, {afa_p / pumps * 100:.0f}% of pumps sent"],
            ["Average first-pump attendance", mmss(first_mean), f"target 6:00; {within6:.1f}% of incidents within 6 min"],
            ["Average second-pump attendance", mmss(second_mean), f"target 8:00; {within8:.1f}% within 8 min"],
        ],
        "charts": [
            ch("line", "Incidents per day", "London, 1 Jan – 30 Apr 2017, by incident group", dlabels,
               [S(GLAB[g], days[c].values, slot=i) for i, (g, c) in enumerate(zip(GROUPS, ["false_alarms", "special_services", "fires"]))],
               fmt="int", span=2),
            ch("bar", "Calls by hour of day", "Incidents by hour of call, Jan–Apr 2017", [f"{h:02d}" for h in hr.index],
               [S(GLAB[g], hr[c].values, slot=i) for i, (g, c) in enumerate(zip(GROUPS, ["false_alarms", "special_services", "fires"]))],
               fmt="int", stacked=True),
            ch("bar", "What changed month to month", "Incidents per day by type and month", mlab,
               [S("Automatic fire alarms", mp["AFA"].values, slot=0), S("Special services", mp["Special Service"].values, slot=1),
                S("Primary fires", mp["Primary Fire"].values, slot=2), S("Secondary (outdoor) fires", mp["Secondary Fire"].values, slot=3)],
               fmt="dec1"),
            ch("hbar", "First-pump attendance by borough", "Average minutes from call to first pump on scene; orange = above the 6-minute target",
               list(by_first.index), [S("Minutes", by_first.values, colors=[1 if v * 60 > TARGET1 else 0 for v in by_first.values])],
               fmt="dec2", suffix=" min", tall=True),
            ch("hbar", "False-alarm share by borough", "False alarms as % of all incidents", list(by_fa.index),
               [S("False alarms", by_fa.values, slot=0)], fmt="pct", tall=True),
            ch("hbar", "Where automatic false alarms come from", "AFA false alarms by property type, top 10", list(top_afa.label),
               [S("AFA false alarms", top_afa.afa.values, slot=0)], fmt="int"),
            ch("hbar", "Special services: the non-fire work", "Special service incidents by type, top 10", list(ss10.special_service_type),
               [S("Incidents", ss10.incidents.values, slot=1)], fmt="int"),
            table("Borough league table", "Jan–Apr 2017; attendance = average time to first pump on scene (min:sec)",
                  ["Borough", "Incidents", "False alarms %", "First pump", "Within 6 min %", "Second pump", "Rank (fastest = 1)"],
                  [[i, int(r.incidents), r.false_alarm_pct, mmss(r.first_mean_s), r.first_within_6min_pct, mmss(r.second_mean_s), int(r.rank_first)]
                   for i, r in geo.sort_values("incidents", ascending=False).iterrows()],
                  colfmt=["text", "int", "dec1", "raw", "dec1", "raw", "int"], span=2),
        ],
    }

    for bor in sorted(geo.index):
        r = geo.loc[bor]
        views[bor] = {
            "kpis": [
                ["Incidents, Jan–Apr 2017", n(r.incidents), f"{r.share_of_london_pct:.1f}% of London; rank {r.rank_inc} of {NB}"],
                ["False alarms", pct(r.false_alarm_pct), f"London {fa_pct:.1f}%; {int(r.afa)} automatic alarms"],
                ["Average first-pump attendance", mmss(r.first_mean_s), f"rank {r.rank_first} of {NB} (1 = fastest); London {mmss(first_mean)}"],
                ["First pump within 6 minutes", pct(r.first_within_6min_pct), f"London {within6:.1f}%"],
            ],
            "charts": [
                ch("bar", f"Incident mix: {bor} vs London", "Share of incidents by group (%)", [GLAB[g] for g in GROUPS],
                   [S(bor, mixbar(r), slot=0), S("London", lon_mix, color="muted")], fmt="pct"),
                ch("bar", "Attendance vs London", "Average minutes to first and second pump on scene; targets 6 and 8",
                   ["First pump", "Second pump"], [S(bor, [r.first_mean_s / 60, r.second_mean_s / 60], slot=0),
                                                  S("London", [first_mean / 60, second_mean / 60], color="muted")], fmt="dec2", suffix=" min"),
                ch("hbar", "First-pump attendance by borough", f"Average minutes; {bor} highlighted", list(by_first.index),
                   [S("Minutes", by_first.values, colors=[(1 if k == bor else "muted") for k in by_first.index])], fmt="dec2", suffix=" min", tall=True),
                ch("hbar", "False-alarm share by borough", f"% of incidents; {bor} highlighted", list(by_fa.index),
                   [S("False alarms", by_fa.values, colors=[(1 if k == bor else "muted") for k in by_fa.index])], fmt="pct", tall=True),
            ],
        }

    h_peak, h_low = hr.incidents.idxmax(), hr.incidents.idxmin()
    f_peak, a_peak = hr.fires.idxmax(), hr.afa.idxmax()
    fast_b, slow_b = by_first.index[0], by_first.index[-1]
    insights = [
        f"Almost half of all calls were false alarms ({pct(fa_pct)} of {n(T)} incidents); real fires were only {grp['Fire'] / T * 100:.0f}%. Automatic fire alarms (AFAs) alone made up {n(afa_n)} calls ({afa_n / T * 100:.1f}%) and used {n(afa_p)} pump attendances, {afa_p / pumps * 100:.0f}% of all pumps sent.",
        f"Measured per real fire, AFAs are worst in managed buildings: sheltered housing generated {n(shelt.afa)} AFAs against {int(shelt.fires)} fires ({shelt.afa_per_fire:.0f} per real fire), retirement homes {retire.afa_per_fire:.0f} per fire, offices {office.afa_per_fire:.0f} and primary schools {prim.afa_per_fire:.0f}. These property types are the obvious place to start reducing unwanted alarms.",
        f"London's average first pump arrived in {mmss(first_mean)}, inside the 6-minute target, and {within6:.1f}% of incidents had a pump on scene within 6 minutes. Outer boroughs lag: {len(over)} boroughs average above 6 minutes ({', '.join(f'{k} {mmss(v)}' for k, v in over.first_mean_s.items())}), against {mmss(geo.loc[fast_b, 'first_mean_s'])} in {fast_b}. By station ground, {fastest.station} averaged {mmss(fastest.first_mean_s)} and {slowest.station} {mmss(slowest.first_mean_s)}.",
        f"Demand follows the day: the {h_peak}:00 hour is busiest ({n(hr.incidents[h_peak])} calls), {hr.incidents[h_peak] / hr.incidents[h_low]:.1f}× the {h_low:02d}:00 low. Fires peak in the evening ({f_peak}:00) while AFAs peak at {a_peak}:00, in office and school hours. Saturday is the busiest day ({dow.per_day['Sat']:.0f} incidents a day vs {dow.per_day['Mon']:.0f} on Monday).",
        f"Weather and season drive the spikes. On {peak:%-d %B} (Storm Doris) the Brigade attended {n(days.incidents.max())} incidents, nearly double the {avg_day:.0f} average, including {int(ms.on_23_feb)} 'making safe' jobs against {ms.avg_other_days:.0f} on a normal day. Outdoor (secondary) fires rose from {sec_jan:.0f} a day in January to {sec_apr:.0f} in April, making April the busiest month ({mtot[4]:.0f} incidents a day).",
    ]
    method = [
        f"Aggregated in BigQuery with 10 SQL queries in sql/ (CTEs, PIVOT, window functions incl. a 7-day rolling average, APPROX_QUANTILES, UNNEST, SAFE_DIVIDE). About 13 MB scanned in total; each query was dry-run first. Outputs reconcile to the same {n(T)} incidents.",
        "Coverage: the BigQuery public table holds 1 Jan – 30 Apr 2017 only, so 'seasonal' patterns cover four months, not a full year.",
        f"Attendance: {n(no_first)} incidents ({no_first / T * 100:.1f}%) have no first-pump time and are left out of attendance figures; second-pump figures cover the {n(b.with_second_time.sum())} incidents where a second pump arrived. Medians use APPROX_QUANTILES. The 6- and 8-minute targets are LFB's London Safety Plan averages; '% within 6 minutes' is our own measure.",
        f"{int(b.set_index('borough').loc['NOT GEO-CODED', 'incidents'])} incidents are not geo-coded to a borough and are excluded from borough comparisons (they are in all London totals). Borough names are as recorded by LFB; City of London is included.",
    ]
    return {
        "slug": "london-fire-brigade-calls", "title": "London Fire Brigade Calls: BigQuery SQL Analysis",
        "eyebrow": "Public sector · Operations · BigQuery SQL",
        "subtitle": "Where does the Brigade's time go?",
        "lede": f"Every incident the London Fire Brigade attended from January to April 2017 ({n(T)} calls), aggregated in BigQuery: what the calls were, when they came in, how fast the first pump arrived in each borough, and how much effort went on false alarms.",
        "source": "London Fire Brigade incident records via London Datastore; BigQuery public dataset bigquery-public-data.london_fire_brigade.fire_brigade_service_calls (Open Government Licence; queried 18 Dec 2026)",
        "filterLabel": "Borough", "views": views, "insights": insights, "method": method,
        "deck": {"headline": f"Half of all calls were false alarms; outer boroughs wait longest for the first pump"},
    }
