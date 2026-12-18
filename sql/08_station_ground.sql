-- Station grounds: volume and first-pump attendance, with share attended by the home station
-- Techniques: CTE, APPROX_QUANTILES, COUNTIF on a column comparison, RANK() OVER, HAVING
WITH s AS (
  SELECT incident_station_ground AS station, first_pump_arriving_attendance_time AS first_s,
         first_pump_arriving_deployed_from_station AS from_station
  FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
)
SELECT station,
  COUNT(*) AS incidents,
  COUNT(first_s) AS with_first_time,
  ROUND(AVG(first_s), 1) AS first_mean_s,
  APPROX_QUANTILES(first_s, 100)[OFFSET(50)] AS first_median_s,
  ROUND(SAFE_DIVIDE(COUNTIF(first_s <= 360), COUNT(first_s)) * 100, 1) AS first_within_6min_pct,
  ROUND(SAFE_DIVIDE(COUNTIF(from_station = station), COUNT(from_station)) * 100, 1) AS home_station_first_pct,
  RANK() OVER (ORDER BY AVG(first_s)) AS rank_fastest
FROM s
GROUP BY station
HAVING COUNT(first_s) >= 50
ORDER BY first_mean_s;
