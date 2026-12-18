-- Special services (non-fire emergencies) by type: volume, attendance, pumps, share of property category
-- Techniques: WHERE filter, AVG, RANK() OVER, SAFE_DIVIDE
SELECT special_service_type,
  COUNT(*) AS incidents,
  COUNTIF(property_category = 'Dwelling') AS in_dwellings,
  ROUND(AVG(first_pump_arriving_attendance_time), 1) AS first_mean_s,
  ROUND(AVG(num_pumps_attending), 2) AS pumps_mean,
  RANK() OVER (ORDER BY COUNT(*) DESC) AS rank_volume
FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
WHERE incident_group = 'Special Service'
GROUP BY special_service_type
ORDER BY incidents DESC;
