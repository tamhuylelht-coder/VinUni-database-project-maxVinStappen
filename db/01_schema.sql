-- RLMS schema, MySQL 8.4 (InnoDB). Follows the ERD in docs/report/figures/erd.pdf.
-- BEGIN database
CREATE DATABASE rlms CHARACTER SET utf8mb4;
USE rlms;
-- END database

-- BEGIN season
CREATE TABLE season (
  season_id       INT          
                  NOT NULL AUTO_INCREMENT,
  year            SMALLINT      NOT NULL,
  start_date      DATE          NOT NULL,
  end_date        DATE          NOT NULL,
  cost_cap_amount DECIMAL(14,2) NOT NULL,
  PRIMARY KEY (season_id),
  CONSTRAINT uq_season_year UNIQUE (year),
  CONSTRAINT ck_season_dates
    CHECK (end_date >= start_date),
  CONSTRAINT ck_season_cap
    CHECK (cost_cap_amount >= 0)
) ENGINE = InnoDB;
-- END season

-- BEGIN track
CREATE TABLE track (
  track_id  INT          NOT NULL AUTO_INCREMENT,
  name      VARCHAR(32)  NOT NULL,
  country   VARCHAR(32)  NOT NULL,
  length_km DECIMAL(5,3) NOT NULL,
  laps      SMALLINT     NOT NULL,
  PRIMARY KEY (track_id),
  CONSTRAINT uq_track_name UNIQUE (name),
  CONSTRAINT ck_track_length CHECK (length_km > 0),
  CONSTRAINT ck_track_laps CHECK (laps > 0)
) ENGINE = InnoDB;
-- END track

-- BEGIN team
CREATE TABLE team (
  team_id      INT         NOT NULL AUTO_INCREMENT,
  name         VARCHAR(32) NOT NULL,
  base_country VARCHAR(32) NOT NULL,
  founded_year SMALLINT    NULL,
  PRIMARY KEY (team_id),
  CONSTRAINT uq_team_name UNIQUE (name)
) ENGINE = InnoDB;
-- END team

-- BEGIN driver
CREATE TABLE driver (
  driver_id     INT         NOT NULL AUTO_INCREMENT,
  name          VARCHAR(32) NOT NULL,
  nationality   VARCHAR(32) NOT NULL,
  date_of_birth DATE        NOT NULL,
  license_no    VARCHAR(32) NOT NULL,
  PRIMARY KEY (driver_id),
  CONSTRAINT uq_driver_license UNIQUE (license_no)
) ENGINE = InnoDB;
-- END driver

-- BEGIN points
CREATE TABLE points_scheme (
  position SMALLINT NOT NULL,
  points   SMALLINT NOT NULL,
  PRIMARY KEY (position),
  CONSTRAINT ck_scheme_position CHECK (position > 0),
  CONSTRAINT ck_scheme_points CHECK (points >= 0)
) ENGINE = InnoDB;
-- END points

-- BEGIN race
CREATE TABLE race (
  race_id   INT      NOT NULL AUTO_INCREMENT,
  season_id INT      NOT NULL,
  track_id  INT      NOT NULL,
  round_no  SMALLINT NOT NULL,
  race_date DATE     NOT NULL,
  status    ENUM('scheduled','completed','finalized')
            NOT NULL DEFAULT 'scheduled',
  PRIMARY KEY (race_id),
  CONSTRAINT uq_race_round
    UNIQUE (season_id, round_no),
  CONSTRAINT uq_race_track
    UNIQUE (season_id, track_id),
  CONSTRAINT uq_race_date
    UNIQUE (season_id, race_date),
  CONSTRAINT fk_race_season FOREIGN KEY (season_id)
    REFERENCES season (season_id) ON DELETE RESTRICT,
  CONSTRAINT fk_race_track FOREIGN KEY (track_id)
    REFERENCES track (track_id) ON DELETE RESTRICT,
  CONSTRAINT ck_race_round CHECK (round_no > 0)
) ENGINE = InnoDB;
-- END race

-- BEGIN contract
CREATE TABLE contract (
  contract_id INT           NOT NULL AUTO_INCREMENT,
  driver_id   INT           NOT NULL,
  team_id     INT           NOT NULL,
  role        ENUM('race','reserve') NOT NULL,
  salary      DECIMAL(14,2) NULL,
  start_date  DATE          NOT NULL,
  -- NULL = open-ended contract
  end_date    DATE          NULL,
  PRIMARY KEY (contract_id),
  CONSTRAINT fk_contract_driver
    FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT fk_contract_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT ck_contract_dates
    CHECK (end_date IS NULL
      OR end_date >= start_date),
  CONSTRAINT ck_contract_salary CHECK (salary >= 0)
) ENGINE = InnoDB;
-- END contract

-- BEGIN result
CREATE TABLE race_result (
  race_id        INT      NOT NULL,
  driver_id      INT      NOT NULL,
  team_id        INT      NOT NULL,
  quali_time_ms  INT      NULL,
  quali_pos      SMALLINT NULL,
  grid_pos       SMALLINT NULL,
  laps_completed SMALLINT NULL,
  total_time_ms  INT      NULL,
  status         ENUM('finished','dnf','dns')
                 NOT NULL,
  -- filled when the race is finalized
  final_pos      SMALLINT NULL,
  PRIMARY KEY (race_id, driver_id),
  CONSTRAINT uq_result_final
    UNIQUE (race_id, final_pos),
  CONSTRAINT fk_result_race FOREIGN KEY (race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT fk_result_driver FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT fk_result_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT ck_result_times
    CHECK (quali_time_ms >= 0
      AND total_time_ms >= 0),
  CONSTRAINT ck_result_laps
    CHECK (laps_completed >= 0),
  CONSTRAINT ck_result_pos
    CHECK (quali_pos > 0 AND grid_pos > 0
      AND final_pos > 0),
  CONSTRAINT ck_result_finished
    CHECK (status <> 'finished'
      OR (total_time_ms IS NOT NULL
        AND laps_completed IS NOT NULL)),
  CONSTRAINT ck_result_classified
    CHECK (final_pos IS NULL
      OR status = 'finished')
) ENGINE = InnoDB;
-- END result

-- BEGIN lap
CREATE TABLE lap (
  race_id         INT      NOT NULL,
  driver_id       INT      NOT NULL,
  lap_no          SMALLINT NOT NULL,
  lap_time_ms     INT      NOT NULL,
  -- NULL = no pit stop on this lap
  pit_duration_ms INT      NULL,
  PRIMARY KEY (race_id, driver_id, lap_no),
  CONSTRAINT fk_lap_race FOREIGN KEY (race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT fk_lap_driver FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT ck_lap_no CHECK (lap_no > 0),
  CONSTRAINT ck_lap_times
    CHECK (lap_time_ms >= 0 AND pit_duration_ms >= 0)
) ENGINE = InnoDB;
-- END lap

-- BEGIN user
CREATE TABLE app_user (
  user_id       INT          NOT NULL AUTO_INCREMENT,
  username      VARCHAR(32)  NOT NULL,
  -- bcrypt hash computed in Python
  password_hash VARCHAR(128) NOT NULL,
  role          ENUM('public','steward',
                     'manager','admin') NOT NULL,
  -- set for team managers only
  team_id       INT          NULL,
  created_at    DATETIME    
                NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  CONSTRAINT uq_user_username UNIQUE (username),
  CONSTRAINT fk_user_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT ck_user_team
    CHECK ((role = 'manager')
      = (team_id IS NOT NULL))
) ENGINE = InnoDB;
-- END user

-- BEGIN audit
CREATE TABLE audit_log (
  log_id      BIGINT       NOT NULL AUTO_INCREMENT,
  -- NULL = change made outside the application
  app_user_id INT          NULL,
  db_account  VARCHAR(128) NOT NULL,
  table_name  VARCHAR(32)  NOT NULL,
  action      VARCHAR(32)  NOT NULL,
  row_pk      VARCHAR(128) NOT NULL,
  old_values  JSON         NULL,
  new_values  JSON         NULL,
  changed_at  DATETIME    
              NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (log_id),
  CONSTRAINT fk_audit_user FOREIGN KEY (app_user_id)
    REFERENCES app_user (user_id) ON DELETE RESTRICT
) ENGINE = InnoDB;
-- END audit

-- BEGIN penalty
CREATE TABLE penalty (
  penalty_id     INT         
                 NOT NULL AUTO_INCREMENT,
  race_id        INT          NOT NULL,
  driver_id      INT          NOT NULL,
  issued_by      INT          NOT NULL,
  description    VARCHAR(255) NULL,
  time_penalty_s SMALLINT     NOT NULL DEFAULT 0,
  penalty_points TINYINT      NOT NULL DEFAULT 0,
  is_dsq         BOOLEAN      NOT NULL DEFAULT FALSE,
  issued_at      DATETIME    
                 NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (penalty_id),
  CONSTRAINT fk_penalty_race FOREIGN KEY (race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT fk_penalty_driver
    FOREIGN KEY (driver_id)
    REFERENCES driver (driver_id) ON DELETE RESTRICT,
  CONSTRAINT fk_penalty_user FOREIGN KEY (issued_by)
    REFERENCES app_user (user_id) ON DELETE RESTRICT,
  CONSTRAINT ck_penalty_time
    CHECK (time_penalty_s >= 0),
  CONSTRAINT ck_penalty_points
    CHECK (penalty_points BETWEEN 0 AND 12)
) ENGINE = InnoDB;
-- END penalty

-- BEGIN ban
CREATE TABLE driver_ban (
  ban_id         INT      NOT NULL AUTO_INCREMENT,
  penalty_id     INT      NOT NULL,
  banned_race_id INT      NOT NULL,
  status         ENUM('scheduled','served')
                 NOT NULL DEFAULT 'scheduled',
  served_on      DATETIME NULL,
  PRIMARY KEY (ban_id),
  CONSTRAINT uq_ban_penalty UNIQUE (penalty_id),
  CONSTRAINT fk_ban_penalty FOREIGN KEY (penalty_id)
    REFERENCES penalty (penalty_id)
      ON DELETE RESTRICT,
  CONSTRAINT fk_ban_race FOREIGN KEY (banned_race_id)
    REFERENCES race (race_id) ON DELETE RESTRICT,
  CONSTRAINT ck_ban_served
    CHECK ((status = 'served')
      = (served_on IS NOT NULL))
) ENGINE = InnoDB;
-- END ban

-- BEGIN expense
CREATE TABLE expense (
  expense_id   INT           NOT NULL AUTO_INCREMENT,
  team_id      INT           NOT NULL,
  season_id    INT           NOT NULL,
  category     ENUM('staff','aerodynamics',
                 'power_unit','logistics',
                 'marketing','driver_salary')
                 NOT NULL,
  amount       DECIMAL(14,2) NOT NULL,
  expense_date DATE          NOT NULL,
  description  VARCHAR(255)  NULL,
  PRIMARY KEY (expense_id),
  CONSTRAINT fk_expense_team FOREIGN KEY (team_id)
    REFERENCES team (team_id) ON DELETE RESTRICT,
  CONSTRAINT fk_expense_season
    FOREIGN KEY (season_id)
    REFERENCES season (season_id) ON DELETE RESTRICT,
  CONSTRAINT ck_expense_amount CHECK (amount >= 0)
) ENGINE = InnoDB;
-- END expense
