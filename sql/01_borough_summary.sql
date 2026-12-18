-- London Fire Brigade incidents by borough, Jan-Apr 2017: volume, mix, attendance times
-- Source: bigquery-public-data.london_fire_brigade.fire_brigade_service_calls (London Fire Brigade via London Datastore)
-- Techniques: CTE, conditional aggregation (COUNTIF), APPROX_QUANTILES, window functions (RANK, SUM OVER), SAFE_DIVIDE
-- LFB's London Safety Plan targets: first appliance on scene within 6 minutes on average, second within 8.
WITH calls AS (
  SELECT TRIM(borough_name) AS borough, incident_group, stop_code_description,
         first_pump_arriving_attendance_time AS first_s, second_pump_arriving_attendance_time AS second_s
  FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
)
SELECT borough,
  COUNT(*)                                              AS incidents,
  COUNTIF(incident_group = 'Fire')                      AS fires,
  COUNTIF(incident_group = 'Special Service')           AS special_services,
  COUNTIF(incident_group = 'False Alarm')               AS false_alarms,
  COUNTIF(stop_code_description = 'AFA')                AS afa,
  COUNTIF(stop_code_description = 'False alarm - Malicious') AS malicious,
  ROUND(SAFE_DIVIDE(COUNTIF(incident_group = 'False Alarm'), COUNT(*)) * 100, 2) AS false_alarm_pct,
  COUNT(first_s)                                        AS with_first_time,
  ROUND(AVG(first_s), 1)                                AS first_mean_s,
  APPROX_QUANTILES(first_s, 100)[OFFSET(50)]            AS first_median_s,
  APPROX_QUANTILES(first_s, 100)[OFFSET(90)]            AS first_p90_s,
  ROUND(SAFE_DIVIDE(COUNTIF(first_s <= 360), COUNT(first_s)) * 100, 2) AS first_within_6min_pct,
  COUNT(second_s)                                       AS with_second_time,
  ROUND(AVG(second_s), 1)                               AS second_mean_s,
  ROUND(SAFE_DIVIDE(COUNTIF(second_s <= 480), COUNT(second_s)) * 100, 2) AS second_within_8min_pct,
  RANK() OVER (ORDER BY COUNT(*) DESC)                  AS rank_incidents,
  RANK() OVER (ORDER BY AVG(first_s))                   AS rank_fastest_first,
  ROUND(COUNT(*) / SUM(COUNT(*)) OVER () * 100, 2)      AS share_of_london_pct
FROM calls
GROUP BY borough
ORDER BY incidents DESC;
