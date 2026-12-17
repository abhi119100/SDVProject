CREATE SCHEMA IF NOT EXISTS sdv_phase1;

CREATE TABLE IF NOT EXISTS sdv_phase1.seasons (
    season integer PRIMARY KEY,
    salary_cap_usd bigint NOT NULL CHECK (salary_cap_usd > 0)
);

CREATE TABLE IF NOT EXISTS sdv_phase1.players (
    player_id text PRIMARY KEY,
    player_name text NOT NULL
);

CREATE TABLE IF NOT EXISTS sdv_phase1.teams (
    team_id bigint PRIMARY KEY,
    team_code text NOT NULL UNIQUE,
    team_name text NOT NULL
);

CREATE TABLE IF NOT EXISTS sdv_phase1.player_seasons (
    season integer REFERENCES sdv_phase1.seasons,
    player_id text REFERENCES sdv_phase1.players,
    pos text,
    g integer NOT NULL CHECK (g > 0),
    gs double precision,
    mp double precision,
    pts integer NOT NULL,
    trb double precision,
    ast integer NOT NULL,
    per double precision,
    ts_percent double precision CHECK (ts_percent >= 0),
    usg_percent double precision CHECK (usg_percent BETWEEN 0 AND 100),
    bpm double precision,
    dbpm double precision,
    ws double precision,
    team_count integer NOT NULL CHECK (team_count >= 1),
    stint_teams text NOT NULL,
    scheduled_games integer NOT NULL CHECK (scheduled_games > 0),
    availability double precision NOT NULL CHECK (availability BETWEEN 0 AND 1),
    salary_usd bigint CHECK (salary_usd > 0),
    salary_source text,
    salary_cap_pct double precision,
    minutes_per_game double precision,
    points_per_game double precision,
    start_rate double precision CHECK (start_rate BETWEEN 0 AND 1),
    eligible boolean NOT NULL,
    exclusion_reasons text,
    playoff_g double precision,
    playoff_points_per_game double precision,
    playoff_ts_pct double precision,
    playoff_ts_change_pp double precision,
    PRIMARY KEY (season, player_id),
    CHECK (eligible = (g * 5 >= scheduled_games * 3 AND salary_usd IS NOT NULL
                       AND per IS NOT NULL AND usg_percent IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS sdv_phase1.team_seasons (
    season integer REFERENCES sdv_phase1.seasons,
    team_id bigint REFERENCES sdv_phase1.teams,
    gp integer NOT NULL,
    w integer NOT NULL,
    l integer NOT NULL,
    off_rating double precision NOT NULL,
    def_rating double precision NOT NULL,
    net_rating double precision NOT NULL,
    payroll_usd bigint NOT NULL CHECK (payroll_usd > 0),
    payroll_measure text NOT NULL,
    playoff_games integer NOT NULL,
    playoff_wins integer NOT NULL,
    win_pct double precision NOT NULL CHECK (win_pct BETWEEN 0 AND 1),
    payroll_cap_ratio double precision NOT NULL,
    payroll_per_win double precision NOT NULL,
    players_used integer NOT NULL,
    top_three_minutes_share double precision NOT NULL CHECK (top_three_minutes_share BETWEEN 0 AND 1),
    PRIMARY KEY (season, team_id),
    CHECK (w + l = gp AND playoff_wins <= playoff_games)
);

CREATE TABLE IF NOT EXISTS sdv_phase1.team_stints (
    season integer NOT NULL,
    player_id text NOT NULL,
    team_code text REFERENCES sdv_phase1.teams(team_code),
    g integer NOT NULL CHECK (g > 0),
    mp double precision,
    pts integer NOT NULL,
    per double precision,
    ts_percent double precision,
    usg_percent double precision,
    PRIMARY KEY (season, player_id, team_code),
    FOREIGN KEY (season, player_id) REFERENCES sdv_phase1.player_seasons
);

ALTER TABLE sdv_phase1.player_seasons ADD COLUMN IF NOT EXISTS nba_player_id bigint;
CREATE UNIQUE INDEX IF NOT EXISTS phase1_nba_player_season
ON sdv_phase1.player_seasons (season, nba_player_id);

CREATE TABLE IF NOT EXISTS sdv_phase1.playoff_players (
    season integer REFERENCES sdv_phase1.seasons,
    nba_player_id bigint NOT NULL,
    player_id text,
    player_name text NOT NULL,
    team_code text REFERENCES sdv_phase1.teams(team_code),
    g integer NOT NULL CHECK (g > 0),
    mp double precision NOT NULL,
    pts integer NOT NULL,
    trb double precision NOT NULL,
    ast integer NOT NULL,
    fga double precision NOT NULL,
    fta double precision NOT NULL,
    tov double precision NOT NULL,
    PRIMARY KEY (season, nba_player_id),
    FOREIGN KEY (season, player_id) REFERENCES sdv_phase1.player_seasons
);

CREATE OR REPLACE VIEW sdv_phase1.valuation_cohort AS
SELECT p.player_name, s.*
FROM sdv_phase1.player_seasons s JOIN sdv_phase1.players p USING (player_id)
WHERE s.eligible;
