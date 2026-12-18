-- Automatic fire alarm (AFA) false alarms by property type: where do the false alarms come from?
-- Techniques: CTE, conditional aggregation, SAFE_DIVIDE, pumps sent to AFAs, top 30 with ORDER BY / LIMIT
WITH p AS (
  SELECT property_category, property_type,
    COUNT(*) AS incidents,
    COUNTIF(stop_code_description = 'AFA') AS afa,
    COUNTIF(incident_group = 'Fire') AS fires,
    SUM(IF(stop_code_description = 'AFA', num_pumps_attending, 0)) AS afa_pumps
  FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
  GROUP BY property_category, property_type
)
SELECT property_category, property_type, incidents, afa, fires, afa_pumps,
  ROUND(SAFE_DIVIDE(afa, incidents) * 100, 1) AS afa_pct_of_calls,
  ROUND(SAFE_DIVIDE(afa, fires), 2)           AS afa_per_fire
FROM p
WHERE afa > 0
ORDER BY afa DESC
LIMIT 30;
