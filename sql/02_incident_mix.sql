-- Incident mix: group, stop code and property category, with attendance and resources
-- Techniques: three-level GROUP BY, AVG, SUM, SUM OVER (PARTITION BY) for within-group shares
SELECT incident_group, stop_code_description, property_category,
  COUNT(*) AS incidents,
  ROUND(AVG(first_pump_arriving_attendance_time), 1) AS first_mean_s,
  ROUND(AVG(num_pumps_attending), 2)                 AS pumps_mean,
  SUM(num_pumps_attending)                           AS pumps_total,
  ROUND(COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY incident_group) * 100, 2) AS share_of_group_pct
FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
GROUP BY incident_group, stop_code_description, property_category
ORDER BY incident_group, incidents DESC;
