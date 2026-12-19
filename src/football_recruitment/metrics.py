"""Documented Wyscout event counts and player-match / season-spell aggregates."""

from collections import Counter, defaultdict
from datetime import date
import json
import sqlite3


COUNTS = (
    "goals", "assists", "shots", "shots_known_outcome", "accurate_shots",
    "passes", "passes_known_outcome", "completed_passes", "forward_passes",
    "progressive_completed_passes", "final_third_entries", "key_passes",
    "chance_creating_actions", "interception_tags", "sliding_tackle_tags",
    "ground_duels", "ground_duels_known_outcome", "ground_duels_won",
    "aerial_duels", "aerial_duels_known_outcome", "aerial_duels_won",
    "take_on_duels", "successful_take_on_duels",
)
RATE_COUNTS = (
    "goals", "assists", "shots", "passes", "forward_passes", "progressive_completed_passes",
    "final_third_entries", "key_passes", "chance_creating_actions", "interception_tags",
    "sliding_tackle_tags", "ground_duels", "aerial_duels", "successful_take_on_duels",
)
RATIOS = {
    "shot_accuracy_pct": ("accurate_shots", "shots_known_outcome"),
    "pass_accuracy_pct": ("completed_passes", "passes_known_outcome"),
    "ground_duel_win_pct": ("ground_duels_won", "ground_duels_known_outcome"),
    "aerial_duel_win_pct": ("aerial_duels_won", "aerial_duels_known_outcome"),
}
FEATURES = tuple(f"{name}_90" for name in RATE_COUNTS) + tuple(RATIOS)


def event_counts(event_type: int, subtype: int | None, tags: set[int], start_x: float, end_x: float | None) -> Counter:
    """Count tagged actions once per event. Coordinates are normalized attacking direction."""
    counts = Counter()
    accurate = 1801 in tags and 1802 not in tags
    known = (1801 in tags) != (1802 in tags)
    if event_type in (3, 10) and 101 in tags and 102 not in tags:
        counts["goals"] += 1
    if event_type == 10 or (event_type == 3 and subtype in (33, 35)):
        counts["shots"] += 1
        counts["shots_known_outcome"] += known
        counts["accurate_shots"] += accurate
    if event_type == 8:
        counts["passes"] += 1
        counts["passes_known_outcome"] += known
        counts["completed_passes"] += accurate
        if end_x is not None:
            counts["forward_passes"] += end_x > start_x
            counts["progressive_completed_passes"] += accurate and end_x - start_x >= 10
            counts["final_third_entries"] += accurate and start_x < 200/3 <= end_x
    if event_type != 9:  # Save attempts may carry the opponent shot outcome.
        counts["assists"] += 301 in tags
        counts["key_passes"] += 302 in tags
        counts["chance_creating_actions"] += bool(tags & {301, 302})
        counts["interception_tags"] += 1401 in tags
        counts["sliding_tackle_tags"] += 1601 in tags
    if event_type == 1 and subtype in (10, 11, 12, 13):
        duel = "aerial" if subtype == 10 else "ground"
        outcomes = tags & {701, 702, 703}
        counts[f"{duel}_duels"] += 1
        counts[f"{duel}_duels_known_outcome"] += len(outcomes) == 1
        counts[f"{duel}_duels_won"] += outcomes == {703}
        if subtype == 11 and tags & {503, 504}:
            counts["take_on_duels"] += 1
            counts["successful_take_on_duels"] += accurate
    return counts


def age_on(birth_date: str | None, reference_date: date) -> int | None:
    try:
        born = date.fromisoformat(birth_date)
    except (TypeError, ValueError):
        return None
    age = reference_date.year - born.year - ((reference_date.month, reference_date.day) < (born.month, born.day))
    return age if 14 <= age <= 60 else None


def build_metrics(connection: sqlite3.Connection, reference_date: str) -> dict:
    """Aggregate eligible actions; retain zero-exposure appearances for season counts."""
    reference = date.fromisoformat(reference_date)
    counts = defaultdict(Counter)
    for match, team, player, kind, subtype, tags, start, end in connection.execute("""
        SELECT e.match_id,e.team_id,e.player_id,event_type,subtype,tags_json,start_x,end_x
        FROM event e JOIN playing_time p USING(match_id,team_id,player_id)
        WHERE p.valid=1 AND p.participated=1
    """):
        counts[match, team, player].update(event_counts(kind, subtype, set(json.loads(tags)), start, end))
    fields = ",".join(f"{name} INTEGER NOT NULL CHECK({name}>=0)" for name in COUNTS)
    connection.execute(f"""CREATE TABLE player_match_stats (
        match_id INTEGER, team_id INTEGER, player_id INTEGER, minutes INTEGER NOT NULL,
        {fields}, PRIMARY KEY(match_id,team_id,player_id),
        FOREIGN KEY(match_id,team_id,player_id) REFERENCES playing_time)""")
    rows = [(match, team, player, minutes, *(counts[match, team, player][name] for name in COUNTS))
            for match, team, player, minutes in connection.execute("""
                SELECT match_id,team_id,player_id,minutes FROM playing_time WHERE valid=1 AND participated=1
                ORDER BY match_id,team_id,player_id""")]
    connection.executemany(f"INSERT INTO player_match_stats VALUES ({','.join('?' for _ in range(4+len(COUNTS)))})", rows)

    sums = ",".join(f"SUM(s.{name}) AS {name}" for name in COUNTS)
    connection.execute(f"""CREATE VIEW player_season_counts AS
        SELECT m.competition_id,m.season_id,s.team_id,s.player_id,COUNT(*) AS appearances,
            SUM(s.minutes) AS minutes,{sums}
        FROM player_match_stats s JOIN match m USING(match_id)
        GROUP BY m.competition_id,m.season_id,s.team_id,s.player_id""")
    connection.execute("CREATE TABLE player_age (player_id INTEGER PRIMARY KEY REFERENCES player, age INTEGER, reference_date TEXT NOT NULL)")
    connection.executemany("INSERT INTO player_age VALUES (?,?,?)", [
        (player, age_on(birth, reference), reference.isoformat()) for player,birth in connection.execute("SELECT player_id,birth_date FROM player")])
    rates = [f"90.0*c.{field}/NULLIF(c.minutes,0) AS {field}_90" for field in RATE_COUNTS]
    ratios = [f"100.0*c.{num}/NULLIF(c.{den},0) AS {field}" for field,(num,den) in RATIOS.items()]
    connection.execute(f"""CREATE VIEW player_season_stats AS
        SELECT c.*,p.name AS player_name,t.name AS team_name,p.position_group,p.preferred_foot,
            a.age,a.reference_date, {','.join(rates+ratios)}
        FROM player_season_counts c JOIN player p USING(player_id) JOIN team t USING(team_id)
        JOIN player_age a USING(player_id)""")
    # Separate competition-wide totals from club spells; avoid averaging rates.
    totals = ",".join(f"SUM({field}) AS {field}" for field in COUNTS)
    connection.execute(f"""CREATE VIEW player_season_totals AS
        SELECT competition_id,season_id,player_id,COUNT(*) AS club_spells,
          SUM(appearances) AS appearances,SUM(minutes) AS minutes,{totals}
        FROM player_season_counts GROUP BY competition_id,season_id,player_id""")
    for numerator, denominator in RATIOS.values():
        if connection.execute(f"SELECT COUNT(*) FROM player_season_counts WHERE {numerator}>{denominator}").fetchone()[0]:
            raise ValueError(f"Invalid metric ratio: {numerator}")
    if sum(row[3] for row in rows) != connection.execute("SELECT SUM(minutes) FROM playing_time WHERE valid=1").fetchone()[0]:
        raise ValueError("Metric table exposure mismatch")
    # Score reconciliation uses all raw matches and goals, including own goals for the opponent.
    mismatch = connection.execute("""
      WITH tagged AS (
        SELECT e.match_id,e.team_id,
         SUM(CASE WHEN event_type IN (3,10) AND EXISTS(SELECT 1 FROM json_each(tags_json) WHERE value=101)
             AND NOT EXISTS(SELECT 1 FROM json_each(tags_json) WHERE value=102) THEN 1 ELSE 0 END) AS goals,
         SUM(CASE WHEN EXISTS(SELECT 1 FROM json_each(tags_json) WHERE value=102) THEN 1 ELSE 0 END) AS own_goals
        FROM event e GROUP BY e.match_id,e.team_id
      ) SELECT m.match_id,m.team_id,m.goals,coalesce(t.goals,0)+coalesce(o.own_goals,0) AS event_goals
        FROM match_team m LEFT JOIN tagged t USING(match_id,team_id)
        LEFT JOIN tagged o ON o.match_id=m.match_id AND o.team_id<>m.team_id
        WHERE m.goals<>coalesce(t.goals,0)+coalesce(o.own_goals,0)
    """).fetchall()
    return {"player_match_rows": len(rows),
        "player_season_spells": connection.execute("SELECT COUNT(*) FROM player_season_counts").fetchone()[0],
        "players_with_multiple_club_spells": connection.execute("SELECT COUNT(*) FROM player_season_totals WHERE club_spells>1").fetchone()[0],
        "invalid_or_missing_age_spells": connection.execute("SELECT COUNT(*) FROM player_season_stats WHERE age IS NULL").fetchone()[0],
        "team_score_discrepancies": [list(row) for row in mismatch],
        "age_reference_date": reference.isoformat()}
