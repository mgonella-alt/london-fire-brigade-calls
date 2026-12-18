-- Incidents per day by month and stop code (fire type / false-alarm type)
-- Techniques: CTEs, DATE_TRUNC, COUNT(DISTINCT) for days in each month, JOIN, SAFE_DIVIDE for a per-day rate
WITH c AS (
  SELECT DATE_TRUNC(date_of_call, MONTH) AS month, date_of_call, stop_code_description FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
),
days AS (
  SELECT month, COUNT(DISTINCT date_of_call) AS n_days FROM c GROUP BY month
)
SELECT c.month, c.stop_code_description,
  COUNT(*) AS incidents,
  ROUND(SAFE_DIVIDE(COUNT(*), ANY_VALUE(d.n_days)), 2) AS per_day
FROM c JOIN days d USING (month)
GROUP BY c.month, c.stop_code_description
ORDER BY c.month, incidents DESC;
