-- Race 3 order and points stored by the database
SELECT rr.final_pos, d.name, COALESCE(ps.points,0) AS points
FROM race_result rr
JOIN driver d USING (driver_id)
LEFT JOIN points_scheme ps ON ps.position = rr.final_pos
WHERE rr.race_id = 3 AND rr.final_pos IS NOT NULL
ORDER BY rr.final_pos;
