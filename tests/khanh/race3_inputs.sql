-- Race 3 raw data, without the answer
SELECT d.name, rr.status, rr.laps_completed, rr.total_time_ms,
	COALESCE(SUM(p.time_penalty_s),0) AS penalty_s,
	COALESCE(MAX(p.is_dsq),0) AS dsq
FROM race_result rr
JOIN driver d USING (driver_id)
LEFT JOIN penalty p USING (race_id, driver_id)
WHERE rr.race_id = 3
GROUP BY d.name, rr.status, rr.laps_completed, rr.total_time_ms
ORDER BY rr.total_time_ms;
