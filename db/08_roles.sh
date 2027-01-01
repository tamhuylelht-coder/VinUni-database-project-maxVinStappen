#!/bin/bash
# MySQL accounts, least privilege. Run after 01 to 07.
# Passwords come from the environment (.env), never from this file.
# Views, procedures and triggers run with the rights of their owner, so an
# account needs no access to the tables behind them.
set -e

for name in AUTH PUBLIC STEWARD MANAGER ADMIN; do
	variable="RLMS_${name}_PASSWORD"
	if [[ ! "${!variable}" =~ ^[A-Za-z0-9_-]{12,}$ ]]; then
		echo "$variable must have at least 12 letters, digits, - or _" >&2
		exit 1
	fi
done

MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot rlms <<SQL
-- Penalties become public when the race is finalized
CREATE OR REPLACE VIEW v_final_penalties AS
SELECT p.penalty_id, p.race_id, p.driver_id, d.name AS driver_name,
       p.description, p.time_penalty_s, p.penalty_points, p.is_dsq
FROM penalty p
JOIN driver d ON d.driver_id = p.driver_id
JOIN race r ON r.race_id = p.race_id AND r.status = 'finalized';

-- Drivers under contract on race day, without their salaries
CREATE OR REPLACE VIEW v_race_entries AS
SELECT r.race_id, c.driver_id, c.team_id, c.role
FROM race r
JOIN contract c ON r.race_date BETWEEN c.start_date
     AND COALESCE(c.end_date, '9999-12-31');

DROP USER IF EXISTS rlms_auth, rlms_public, rlms_steward, rlms_manager, rlms_admin;
CREATE USER rlms_auth    IDENTIFIED BY '$RLMS_AUTH_PASSWORD';
CREATE USER rlms_public  IDENTIFIED BY '$RLMS_PUBLIC_PASSWORD';
CREATE USER rlms_steward IDENTIFIED BY '$RLMS_STEWARD_PASSWORD';
CREATE USER rlms_manager IDENTIFIED BY '$RLMS_MANAGER_PASSWORD';
CREATE USER rlms_admin   IDENTIFIED BY '$RLMS_ADMIN_PASSWORD';

-- Login: the only non-admin account that can read password hashes
GRANT SELECT (user_id, username, password_hash, role, team_id) ON app_user TO rlms_auth;

-- Public pages, which every signed-in role can also open
GRANT SELECT ON season                  TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON track                   TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON race                    TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON team                    TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON driver                  TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON race_result             TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON points_scheme           TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON v_race_classification   TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON v_driver_standings      TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON v_constructor_standings TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON v_fastest_laps          TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON v_avg_pit_stop_by_team  TO rlms_public, rlms_steward, rlms_manager;
GRANT SELECT ON v_final_penalties       TO rlms_public, rlms_steward, rlms_manager;

-- Steward: enters results; penalties and finalization only through procedures
GRANT SELECT ON penalty                TO rlms_steward;
GRANT SELECT ON driver_ban             TO rlms_steward;
GRANT SELECT ON v_cost_cap_status      TO rlms_steward;
GRANT SELECT ON v_driver_active_points TO rlms_steward;
GRANT SELECT ON v_race_entries         TO rlms_steward;
-- final_pos is left out: only sp_finalize_race may set it
GRANT INSERT (race_id, driver_id, team_id, status, grid_pos, laps_completed,
              total_time_ms, quali_time_ms, quali_pos),
      UPDATE (team_id, status, grid_pos, laps_completed,
              total_time_ms, quali_time_ms, quali_pos)
      ON race_result TO rlms_steward;
-- Known gap: this also allows status = 'finalized' without sp_finalize_race.
-- Replace it with a procedure that only marks a race as completed.
GRANT UPDATE (status) ON race TO rlms_steward;
GRANT EXECUTE ON PROCEDURE sp_record_penalty TO rlms_steward;
GRANT EXECUTE ON PROCEDURE sp_finalize_race  TO rlms_steward;

-- Manager: read only. The application limits the rows to one team.
GRANT SELECT ON expense           TO rlms_manager;
GRANT SELECT ON contract          TO rlms_manager;
GRANT SELECT ON lap               TO rlms_manager;
GRANT SELECT ON v_cost_cap_status TO rlms_manager;
GRANT SELECT ON v_team_daily_expense   TO rlms_manager;
GRANT SELECT ON v_team_monthly_expense TO rlms_manager;
GRANT SELECT ON v_team_annual_expense  TO rlms_manager;

-- Admin: reads everything and edits records, but cannot change the audit log,
-- results or penalties, and cannot set the status of a race
GRANT SELECT ON rlms.* TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON season   TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON track    TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON team     TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON driver   TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON contract TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON expense  TO rlms_admin;
GRANT INSERT, UPDATE, DELETE ON app_user TO rlms_admin;
GRANT UPDATE (season_id, track_id, round_no, race_date), DELETE ON race TO rlms_admin;
GRANT EXECUTE ON PROCEDURE sp_schedule_race TO rlms_admin;
SQL
echo "RLMS accounts created."
