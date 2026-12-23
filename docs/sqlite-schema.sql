-- DDL extracted from the verified La Liga 2017/18 warehouse.
-- Rebuild the populated database with run.ps1; this file contains no records.
PRAGMA foreign_keys = ON;

CREATE TABLE team (team_id INTEGER PRIMARY KEY, name TEXT NOT NULL);

CREATE TABLE player (player_id INTEGER PRIMARY KEY, name TEXT, birth_date TEXT,
    position_group TEXT, nationality TEXT, preferred_foot TEXT,
    metadata_available INTEGER NOT NULL CHECK(metadata_available IN (0,1)));

CREATE TABLE match (match_id INTEGER PRIMARY KEY, competition_id INTEGER NOT NULL,
    season_id INTEGER NOT NULL, match_date_utc TEXT NOT NULL, gameweek INTEGER NOT NULL);

CREATE TABLE match_team (match_id INTEGER REFERENCES match, team_id INTEGER REFERENCES team,
    side TEXT NOT NULL CHECK(side IN ('home','away')), goals INTEGER NOT NULL CHECK(goals >= 0),
    PRIMARY KEY(match_id,team_id), UNIQUE(match_id,side));

CREATE TABLE roster (match_id INTEGER, team_id INTEGER, player_id INTEGER REFERENCES player,
    starter INTEGER NOT NULL CHECK(starter IN (0,1)), red_card_minute INTEGER,
    PRIMARY KEY(match_id,team_id,player_id), UNIQUE(match_id,player_id),
    FOREIGN KEY(match_id,team_id) REFERENCES match_team);

CREATE TABLE substitution (match_id INTEGER, team_id INTEGER, player_in INTEGER, player_out INTEGER,
    minute INTEGER NOT NULL CHECK(minute >= 0), PRIMARY KEY(match_id,team_id,player_in),
    FOREIGN KEY(match_id,team_id,player_in) REFERENCES roster,
    FOREIGN KEY(match_id,team_id,player_out) REFERENCES roster);

CREATE TABLE event (event_id INTEGER PRIMARY KEY, match_id INTEGER NOT NULL, team_id INTEGER NOT NULL,
    player_id INTEGER, period TEXT NOT NULL CHECK(period IN ('1H','2H')),
    second REAL NOT NULL CHECK(second >= 0), event_type INTEGER NOT NULL, event_name TEXT NOT NULL,
    subtype INTEGER, subtype_name TEXT, start_x REAL, start_y REAL, end_x REAL, end_y REAL,
    tags_json TEXT NOT NULL,
    FOREIGN KEY(match_id,team_id) REFERENCES match_team,
    FOREIGN KEY(match_id,team_id,player_id) REFERENCES roster);

CREATE TABLE provenance (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE INDEX event_player_match ON event(player_id,match_id);

CREATE INDEX event_match_team ON event(match_id,team_id);

CREATE TABLE playing_time (
        match_id INTEGER, team_id INTEGER, player_id INTEGER, participated INTEGER,
        start_minute INTEGER, end_minute INTEGER, minutes INTEGER, dismissal_on_field INTEGER,
        valid INTEGER NOT NULL, PRIMARY KEY(match_id,team_id,player_id),
        FOREIGN KEY(match_id,team_id,player_id) REFERENCES roster);

CREATE TABLE exposure_issue (
        match_id INTEGER, team_id INTEGER, reason TEXT NOT NULL, detail TEXT NOT NULL,
        FOREIGN KEY(match_id,team_id) REFERENCES match_team);

CREATE TABLE player_match_stats (
        match_id INTEGER, team_id INTEGER, player_id INTEGER, minutes INTEGER NOT NULL,
        goals INTEGER NOT NULL CHECK(goals>=0),assists INTEGER NOT NULL CHECK(assists>=0),shots INTEGER NOT NULL CHECK(shots>=0),shots_known_outcome INTEGER NOT NULL CHECK(shots_known_outcome>=0),accurate_shots INTEGER NOT NULL CHECK(accurate_shots>=0),passes INTEGER NOT NULL CHECK(passes>=0),passes_known_outcome INTEGER NOT NULL CHECK(passes_known_outcome>=0),completed_passes INTEGER NOT NULL CHECK(completed_passes>=0),forward_passes INTEGER NOT NULL CHECK(forward_passes>=0),progressive_completed_passes INTEGER NOT NULL CHECK(progressive_completed_passes>=0),final_third_entries INTEGER NOT NULL CHECK(final_third_entries>=0),key_passes INTEGER NOT NULL CHECK(key_passes>=0),chance_creating_actions INTEGER NOT NULL CHECK(chance_creating_actions>=0),interception_tags INTEGER NOT NULL CHECK(interception_tags>=0),sliding_tackle_tags INTEGER NOT NULL CHECK(sliding_tackle_tags>=0),ground_duels INTEGER NOT NULL CHECK(ground_duels>=0),ground_duels_known_outcome INTEGER NOT NULL CHECK(ground_duels_known_outcome>=0),ground_duels_won INTEGER NOT NULL CHECK(ground_duels_won>=0),aerial_duels INTEGER NOT NULL CHECK(aerial_duels>=0),aerial_duels_known_outcome INTEGER NOT NULL CHECK(aerial_duels_known_outcome>=0),aerial_duels_won INTEGER NOT NULL CHECK(aerial_duels_won>=0),take_on_duels INTEGER NOT NULL CHECK(take_on_duels>=0),successful_take_on_duels INTEGER NOT NULL CHECK(successful_take_on_duels>=0), PRIMARY KEY(match_id,team_id,player_id),
        FOREIGN KEY(match_id,team_id,player_id) REFERENCES playing_time);

CREATE VIEW player_season_counts AS
        SELECT m.competition_id,m.season_id,s.team_id,s.player_id,COUNT(*) AS appearances,
            SUM(s.minutes) AS minutes,SUM(s.goals) AS goals,SUM(s.assists) AS assists,SUM(s.shots) AS shots,SUM(s.shots_known_outcome) AS shots_known_outcome,SUM(s.accurate_shots) AS accurate_shots,SUM(s.passes) AS passes,SUM(s.passes_known_outcome) AS passes_known_outcome,SUM(s.completed_passes) AS completed_passes,SUM(s.forward_passes) AS forward_passes,SUM(s.progressive_completed_passes) AS progressive_completed_passes,SUM(s.final_third_entries) AS final_third_entries,SUM(s.key_passes) AS key_passes,SUM(s.chance_creating_actions) AS chance_creating_actions,SUM(s.interception_tags) AS interception_tags,SUM(s.sliding_tackle_tags) AS sliding_tackle_tags,SUM(s.ground_duels) AS ground_duels,SUM(s.ground_duels_known_outcome) AS ground_duels_known_outcome,SUM(s.ground_duels_won) AS ground_duels_won,SUM(s.aerial_duels) AS aerial_duels,SUM(s.aerial_duels_known_outcome) AS aerial_duels_known_outcome,SUM(s.aerial_duels_won) AS aerial_duels_won,SUM(s.take_on_duels) AS take_on_duels,SUM(s.successful_take_on_duels) AS successful_take_on_duels
        FROM player_match_stats s JOIN match m USING(match_id)
        GROUP BY m.competition_id,m.season_id,s.team_id,s.player_id;

CREATE TABLE player_age (player_id INTEGER PRIMARY KEY REFERENCES player, age INTEGER, reference_date TEXT NOT NULL);

CREATE VIEW player_season_stats AS
        SELECT c.*,p.name AS player_name,t.name AS team_name,p.position_group,p.preferred_foot,
            a.age,a.reference_date, 90.0*c.goals/NULLIF(c.minutes,0) AS goals_90,90.0*c.assists/NULLIF(c.minutes,0) AS assists_90,90.0*c.shots/NULLIF(c.minutes,0) AS shots_90,90.0*c.passes/NULLIF(c.minutes,0) AS passes_90,90.0*c.forward_passes/NULLIF(c.minutes,0) AS forward_passes_90,90.0*c.progressive_completed_passes/NULLIF(c.minutes,0) AS progressive_completed_passes_90,90.0*c.final_third_entries/NULLIF(c.minutes,0) AS final_third_entries_90,90.0*c.key_passes/NULLIF(c.minutes,0) AS key_passes_90,90.0*c.chance_creating_actions/NULLIF(c.minutes,0) AS chance_creating_actions_90,90.0*c.interception_tags/NULLIF(c.minutes,0) AS interception_tags_90,90.0*c.sliding_tackle_tags/NULLIF(c.minutes,0) AS sliding_tackle_tags_90,90.0*c.ground_duels/NULLIF(c.minutes,0) AS ground_duels_90,90.0*c.aerial_duels/NULLIF(c.minutes,0) AS aerial_duels_90,90.0*c.successful_take_on_duels/NULLIF(c.minutes,0) AS successful_take_on_duels_90,100.0*c.accurate_shots/NULLIF(c.shots_known_outcome,0) AS shot_accuracy_pct,100.0*c.completed_passes/NULLIF(c.passes_known_outcome,0) AS pass_accuracy_pct,100.0*c.ground_duels_won/NULLIF(c.ground_duels_known_outcome,0) AS ground_duel_win_pct,100.0*c.aerial_duels_won/NULLIF(c.aerial_duels_known_outcome,0) AS aerial_duel_win_pct
        FROM player_season_counts c JOIN player p USING(player_id) JOIN team t USING(team_id)
        JOIN player_age a USING(player_id);

CREATE VIEW player_season_totals AS
        SELECT competition_id,season_id,player_id,COUNT(*) AS club_spells,
          SUM(appearances) AS appearances,SUM(minutes) AS minutes,SUM(goals) AS goals,SUM(assists) AS assists,SUM(shots) AS shots,SUM(shots_known_outcome) AS shots_known_outcome,SUM(accurate_shots) AS accurate_shots,SUM(passes) AS passes,SUM(passes_known_outcome) AS passes_known_outcome,SUM(completed_passes) AS completed_passes,SUM(forward_passes) AS forward_passes,SUM(progressive_completed_passes) AS progressive_completed_passes,SUM(final_third_entries) AS final_third_entries,SUM(key_passes) AS key_passes,SUM(chance_creating_actions) AS chance_creating_actions,SUM(interception_tags) AS interception_tags,SUM(sliding_tackle_tags) AS sliding_tackle_tags,SUM(ground_duels) AS ground_duels,SUM(ground_duels_known_outcome) AS ground_duels_known_outcome,SUM(ground_duels_won) AS ground_duels_won,SUM(aerial_duels) AS aerial_duels,SUM(aerial_duels_known_outcome) AS aerial_duels_known_outcome,SUM(aerial_duels_won) AS aerial_duels_won,SUM(take_on_duels) AS take_on_duels,SUM(successful_take_on_duels) AS successful_take_on_duels
        FROM player_season_counts GROUP BY competition_id,season_id,player_id;
