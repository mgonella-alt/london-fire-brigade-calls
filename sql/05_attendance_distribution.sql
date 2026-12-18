-- Distribution of first- and second-pump attendance times in 30-second bins, by incident group
-- Techniques: CTE, UNNEST of a two-row array to stack first/second pump, integer binning, LEAST to cap the tail
WITH t AS (
  SELECT incident_group, p.pump, p.secs
  FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`,
  UNNEST([STRUCT('first' AS pump, first_pump_arriving_attendance_time AS secs),
          STRUCT('second' AS pump, second_pump_arriving_attendance_time AS secs)]) AS p
  WHERE p.secs IS NOT NULL
)
SELECT pump, incident_group,
  LEAST(DIV(secs, 30) * 30, 900) AS bin_start_s,   -- 900 = 15 minutes or more
  COUNT(*) AS incidents
FROM t
GROUP BY pump, incident_group, bin_start_s
ORDER BY pump, incident_group, bin_start_s;
