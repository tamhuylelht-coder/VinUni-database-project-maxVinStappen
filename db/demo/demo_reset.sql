-- Restores the starting data; run as root from the db folder
USE rlms;

-- Empty every table; TRUNCATE skips the lock and audit triggers
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE driver_ban;
TRUNCATE TABLE penalty;
TRUNCATE TABLE lap;
TRUNCATE TABLE race_result;
TRUNCATE TABLE expense;
TRUNCATE TABLE contract;
TRUNCATE TABLE race;
TRUNCATE TABLE audit_log;
TRUNCATE TABLE app_user;
TRUNCATE TABLE points_scheme;
TRUNCATE TABLE driver;
TRUNCATE TABLE team;
TRUNCATE TABLE track;
TRUNCATE TABLE season;
SET FOREIGN_KEY_CHECKS = 1;

-- Reload the demo data, then start with an empty log
source 06_seed.sql
TRUNCATE TABLE audit_log;

SELECT 'Demo data reset' AS result;
