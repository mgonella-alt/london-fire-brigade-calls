-- When do calls come in? Incidents by day of week, hour of call and incident group
-- Techniques: EXTRACT(DAYOFWEEK), FORMAT_DATE, conditional aggregation
SELECT EXTRACT(DAYOFWEEK FROM date_of_call) AS dow_num,       -- 1 = Sunday
       FORMAT_DATE('%a', date_of_call)       AS dow,
       hour_of_call,
       COUNT(*)                                AS incidents,
       COUNTIF(incident_group = 'Fire')            AS fires,
       COUNTIF(incident_group = 'Special Service') AS special_services,
       COUNTIF(incident_group = 'False Alarm')     AS false_alarms,
       COUNTIF(stop_code_description = 'AFA')     AS afa
FROM `bigquery-public-data.london_fire_brigade.fire_brigade_service_calls`
GROUP BY dow_num, dow, hour_of_call
ORDER BY dow_num, hour_of_call;
