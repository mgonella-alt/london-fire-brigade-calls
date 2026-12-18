-- Special services on 23 Feb 2017 (the busiest day in the data) vs the average day, by type
-- Techniques: CTE, conditional aggregation, COUNT(DISTINCT) for the number of days, SAFE_DIVIDE
WITH s AS (
  SELECT date_of_call, IFNULL(special_service_type, '(not a special service)') AS type
  FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
  WHERE incident_group = 'Special Service'
)
SELECT type,
  COUNTIF(date_of_call = '2017-02-23') AS on_23_feb,
  ROUND(SAFE_DIVIDE(COUNTIF(date_of_call != '2017-02-23'), (SELECT COUNT(DISTINCT date_of_call) - 1 FROM s)), 1) AS avg_other_days
FROM s
GROUP BY type
ORDER BY on_23_feb DESC;
