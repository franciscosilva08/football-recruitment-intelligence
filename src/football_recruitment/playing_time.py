"""Reconstruct nominal regulation-minute exposure from Wyscout formations."""

from collections import defaultdict
from dataclasses import dataclass
import sqlite3


@dataclass(frozen=True)
class Appearance:
    player_id: int
    participated: bool
    start_minute: int | None
    end_minute: int | None
    dismissal_on_field: bool

    @property
    def minutes(self) -> int:
        return self.end_minute - self.start_minute if self.participated else 0


def reconstruct(roster: list[tuple], substitutions: list[tuple]) -> list[Appearance]:
    """Use recorded integer minutes, capped at 90; process simultaneous changes together."""
    starters = {player for player, starter, _ in roster if starter}
    players = {player for player, _, _ in roster}
    if len(starters) != 11 or len(players) != len(roster):
        raise ValueError("Invalid starting lineup or duplicate roster identity")
    active = set(starters)
    starts = {player: 0 for player in starters}
    ends = {}
    dismissed = set()
    carded = set()
    changes = defaultdict(list)
    cards = defaultdict(list)
    for player_in, player_out, minute in substitutions:
        if not isinstance(minute, int) or minute < 0 or player_in not in players or player_out not in players:
            raise ValueError("Invalid substitution")
        changes[minute].append((player_in, player_out))
    for player, _, minute in roster:
        if minute is not None:
            if not isinstance(minute, int) or minute < 0:
                raise ValueError("Invalid dismissal minute")
            cards[minute].append(player)
    for minute in sorted(set(changes) | set(cards)):
        # A player already off the pitch (or still on the bench) cannot reduce exposure.
        for player in cards[minute]:
            carded.add(player)
            if player in active:
                active.remove(player)
                ends[player] = minute
                dismissed.add(player)
        outgoing = [out for _, out in changes[minute]]
        incoming = [inc for inc, _ in changes[minute]]
        if (len(set(outgoing)) != len(outgoing) or len(set(incoming)) != len(incoming)
                or not set(outgoing) <= active or set(incoming) & starts.keys()
                or set(incoming) & carded):
            raise ValueError("Inconsistent substitution sequence")
        for player in outgoing:
            active.remove(player)
            ends[player] = minute
        for player in incoming:
            active.add(player)
            starts[player] = minute
    for player in active:
        ends[player] = 90
    result = []
    for player in sorted(players):
        if player not in starts:
            result.append(Appearance(player, False, None, None, False))
        else:
            start = min(starts[player], 90)
            end = min(ends[player], 90)
            if end < start:
                raise ValueError("Negative playing time")
            result.append(Appearance(player, True, start, end, player in dismissed))
    expected = 990 - sum(90 - row.end_minute for row in result if row.dismissal_on_field)
    if sum(row.minutes for row in result) != expected:
        raise ValueError("Team exposure does not reconcile with dismissals")
    return result


def build_playing_time(connection: sqlite3.Connection, source_issues=()) -> dict:
    """Keep every roster row and quarantine inconsistent team-match exposures."""
    connection.execute("""CREATE TABLE playing_time (
        match_id INTEGER, team_id INTEGER, player_id INTEGER, participated INTEGER,
        start_minute INTEGER, end_minute INTEGER, minutes INTEGER, dismissal_on_field INTEGER,
        valid INTEGER NOT NULL, PRIMARY KEY(match_id,team_id,player_id),
        FOREIGN KEY(match_id,team_id,player_id) REFERENCES roster)""")
    connection.execute("""CREATE TABLE exposure_issue (
        match_id INTEGER, team_id INTEGER, reason TEXT NOT NULL, detail TEXT NOT NULL,
        FOREIGN KEY(match_id,team_id) REFERENCES match_team)""")
    connection.executemany("INSERT INTO exposure_issue VALUES (?,?,?,?)", source_issues)
    rosters, substitutions = defaultdict(list), defaultdict(list)
    first_half_stoppage_cards = set(connection.execute("""
        SELECT DISTINCT r.match_id,r.team_id,r.player_id FROM roster r JOIN event e USING(match_id,team_id,player_id)
        WHERE r.red_card_minute>45 AND e.period='1H' AND e.second>=2700
          AND EXISTS (SELECT 1 FROM json_each(e.tags_json) WHERE value IN (1701,1703))
    """).fetchall())
    for match, team, player, starter, card in connection.execute("SELECT * FROM roster"):
        if (match, team, player) in first_half_stoppage_cards:
            card = 45
        rosters[match, team].append((player, starter, card))
    for match, team, inc, out, minute in connection.execute("SELECT * FROM substitution"):
        substitutions[match, team].append((inc, out, minute))
    for (match, team), roster in sorted(rosters.items()):
        try:
            appearances = reconstruct(roster, substitutions[match, team])
            rows = [(match, team, a.player_id, int(a.participated), a.start_minute, a.end_minute,
                     a.minutes, int(a.dismissal_on_field), 1) for a in appearances]
        except ValueError as error:
            connection.execute("INSERT INTO exposure_issue VALUES (?,?,?,?)", (match, team, "formation_sequence", str(error)))
            rows = [(match, team, player, None, None, None, None, None, 0) for player, _, _ in roster]
        connection.executemany("INSERT INTO playing_time VALUES (?,?,?,?,?,?,?,?,?)", rows)

    # Card/administrative events can legitimately refer to people outside play.
    # Check all other attributed actions against the clamped nominal interval.
    anomalies = connection.execute("""
        WITH timed AS (
            SELECT e.*, CASE period WHEN '1H' THEN min(45,second/60.0)
                ELSE min(90,45+second/60.0) END AS minute
            FROM event e WHERE player_id IS NOT NULL AND event_type NOT IN (2,5)
        )
        SELECT e.match_id,e.team_id,e.player_id,COUNT(*),
          ROUND(MIN(e.minute),2),ROUND(MAX(e.minute),2)
        FROM timed e JOIN playing_time p USING(match_id,team_id,player_id)
        WHERE p.valid=1 AND (p.participated=0 OR e.minute<p.start_minute-2 OR e.minute>p.end_minute+2)
        GROUP BY e.match_id,e.team_id,e.player_id ORDER BY 1,2,3
    """).fetchall()
    connection.executemany("INSERT INTO exposure_issue VALUES (?,?,?,?)", [
        (match, team, "event_outside_interval", f"player={player}; actions={count}; minutes={first}-{last}")
        for match, team, player, count, first, last in anomalies])
    connection.execute("""UPDATE playing_time SET valid=0, minutes=NULL
        WHERE EXISTS (SELECT 1 FROM exposure_issue i WHERE i.match_id=playing_time.match_id
            AND i.team_id=playing_time.team_id)""")
    return {
        "team_matches_valid": connection.execute("SELECT COUNT(*) FROM (SELECT DISTINCT match_id,team_id FROM playing_time WHERE valid=1)").fetchone()[0],
        "team_matches_quarantined": connection.execute("SELECT COUNT(*) FROM (SELECT DISTINCT match_id,team_id FROM exposure_issue)").fetchone()[0],
        "quarantined_roster_rows": connection.execute("SELECT COUNT(*) FROM playing_time WHERE valid=0").fetchone()[0],
        "valid_appearances": connection.execute("SELECT COUNT(*) FROM playing_time WHERE valid=1 AND participated=1").fetchone()[0],
        "unused_roster_rows": connection.execute("SELECT COUNT(*) FROM playing_time WHERE valid=1 AND participated=0").fetchone()[0],
        "zero_nominal_minute_appearances": connection.execute("SELECT COUNT(*) FROM playing_time WHERE valid=1 AND participated=1 AND minutes=0").fetchone()[0],
        "valid_nominal_minutes": connection.execute("SELECT SUM(minutes) FROM playing_time WHERE valid=1").fetchone()[0],
        "on_field_dismissals": connection.execute("SELECT COUNT(*) FROM playing_time WHERE valid=1 AND dismissal_on_field=1").fetchone()[0],
        "first_half_stoppage_dismissals_normalized": len(first_half_stoppage_cards),
    }
