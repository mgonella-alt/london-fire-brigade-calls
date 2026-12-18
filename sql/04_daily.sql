-- Daily incidents by group, with a 7-day rolling average
-- Techniques: CTE, PIVOT, window frame (AVG OVER ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
WITH d AS (
  SELECT date_of_call, incident_group FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
),
wide AS (
  SELECT * FROM d
  PIVOT (COUNT(*) FOR incident_group IN ('Fire' AS fires, 'Special Service' AS special_services, 'False Alarm' AS false_alarms))
)
SELECT date_of_call, fires, special_services, false_alarms,
  fires + special_services + false_alarms AS incidents,
  ROUND(AVG(fires + special_services + false_alarms) OVER (ORDER BY date_of_call ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS incidents_7d_avg
FROM wide
ORDER BY date_of_call;
