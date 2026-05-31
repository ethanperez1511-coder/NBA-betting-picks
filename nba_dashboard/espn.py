"""ESPN data client for the NBA picks dashboard.

Uses only the Python standard library (``urllib``) so the project runs
anywhere with zero ``pip install`` steps. All network access goes through
:func:`_get_json`, which fails soft: if ESPN is unreachable the caller can
fall back to the bundled sample data so the dashboard always renders.

ESPN exposes a public (unofficial, undocumented) JSON API. We use two
endpoints:

* the scoreboard  -> games, records, per-team box stats, betting odds
* per-team stats  -> richer offensive/efficiency splits
"""
from __future__ import annotations

import json
import urllib.request
import urllib.error
from typing import Any, Optional

SCOREBOARD_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
)
STANDINGS_URL = "https://site.api.espn.com/apis/v2/sports/basketball/nba/standings"

_USER_AGENT = "Mozilla/5.0 (compatible; nba-picks-dashboard/1.0)"


def _get_json(url: str, timeout: int = 12) -> Optional[dict[str, Any]]:
    """Fetch and parse JSON, returning ``None`` on any failure."""
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def _stat_map(competitor: dict[str, Any]) -> dict[str, float]:
    """Flatten ESPN's ``statistics`` list into ``{name: value}`` floats."""
    out: dict[str, float] = {}
    for s in competitor.get("statistics", []) or []:
        name = s.get("name")
        raw = s.get("displayValue")
        if name is None or raw is None:
            continue
        try:
            out[name] = float(str(raw).replace(",", ""))
        except ValueError:
            continue
    return out


def _parse_record(records: list[dict[str, Any]], rec_type: str) -> tuple[int, int]:
    """Return (wins, losses) for a record summary like '62-20'."""
    for r in records or []:
        if r.get("type") == rec_type or r.get("name") == rec_type:
            summary = r.get("summary", "")
            try:
                w, l = summary.split("-")
                return int(w), int(l)
            except (ValueError, AttributeError):
                continue
    # Fall back to the first available record (usually overall).
    if records:
        try:
            w, l = records[0].get("summary", "").split("-")
            return int(w), int(l)
        except (ValueError, AttributeError):
            pass
    return 0, 0


def _competitor_to_team(c: dict[str, Any]) -> dict[str, Any]:
    team = c.get("team", {})
    stats = _stat_map(c)
    ow, ol = _parse_record(c.get("records", []), "total")
    hw, hl = _parse_record(c.get("records", []), "home")
    aw, al = _parse_record(c.get("records", []), "road")
    leaders = {}
    for ldr in c.get("leaders", []) or []:
        items = ldr.get("leaders") or []
        if items:
            athlete = items[0].get("athlete", {})
            leaders[ldr.get("name")] = {
                "name": athlete.get("shortName") or athlete.get("displayName"),
                "value": items[0].get("displayValue"),
            }
    return {
        "id": team.get("id"),
        "abbr": team.get("abbreviation"),
        "name": team.get("shortDisplayName") or team.get("displayName"),
        "full_name": team.get("displayName"),
        "color": "#" + team.get("color", "1d428a") if team.get("color") else "#1d428a",
        "logo": team.get("logo"),
        "home_away": c.get("homeAway"),
        "record": {"w": ow, "l": ol},
        "home_record": {"w": hw, "l": hl},
        "away_record": {"w": aw, "l": al},
        "ppg": stats.get("avgPoints", 0.0),
        "fg_pct": stats.get("fieldGoalPct", 0.0),
        "fg3_pct": stats.get("threePointPct", stats.get("threePointFieldGoalPct", 0.0)),
        "ft_pct": stats.get("freeThrowPct", 0.0),
        "rpg": stats.get("avgRebounds", 0.0),
        "apg": stats.get("avgAssists", 0.0),
        "leaders": leaders,
    }


def _parse_odds(competition: dict[str, Any]) -> dict[str, Any]:
    odds_list = competition.get("odds") or []
    if not odds_list:
        return {}
    o = odds_list[0]
    return {
        "provider": (o.get("provider") or {}).get("name", "Consensus"),
        "details": o.get("details"),
        "spread": o.get("spread"),
        "over_under": o.get("overUnder"),
        "home_ml": (o.get("homeTeamOdds") or {}).get("moneyLine"),
        "away_ml": (o.get("awayTeamOdds") or {}).get("moneyLine"),
    }


def _find_entries(o: Any) -> list[dict[str, Any]]:
    """Recursively collect standings ``entries`` from the standings payload."""
    found: list[dict[str, Any]] = []
    if isinstance(o, dict):
        standings = o.get("standings")
        if isinstance(standings, dict) and "entries" in standings:
            found += standings["entries"]
        for v in o.values():
            found += _find_entries(v)
    elif isinstance(o, list):
        for v in o:
            found += _find_entries(v)
    return found


def fetch_team_ratings() -> dict[str, dict[str, Any]]:
    """Return per-team scoring ratings keyed by team id.

    Includes offensive rating (points for/game), defensive rating
    (points against/game), point differential, and recent form. Empty dict on
    failure.
    """
    data = _get_json(STANDINGS_URL)
    if not data:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for entry in _find_entries(data):
        team_id = str((entry.get("team") or {}).get("id"))
        stats = {s.get("type"): s for s in entry.get("stats", [])}

        def num(key: str, default: float = 0.0) -> float:
            raw = (stats.get(key) or {}).get("displayValue")
            if raw is None:
                return default
            try:
                return float(str(raw).replace(",", "").replace("+", ""))
            except ValueError:
                return default

        last_ten = (stats.get("lasttengames") or {}).get("displayValue", "")
        l10_w = 5
        try:
            l10_w = int(last_ten.split("-")[0])
        except (ValueError, AttributeError, IndexError):
            pass
        out[team_id] = {
            "ortg": num("avgpointsfor", 114.0),
            "drtg": num("avgpointsagainst", 114.0),
            "differential": num("differential"),
            "streak": (stats.get("streak") or {}).get("displayValue", ""),
            "last_ten": last_ten,
            "l10_wins": l10_w,
        }
    return out


def fetch_games() -> list[dict[str, Any]]:
    """Return today's NBA games with team stats and betting odds.

    Returns an empty list if ESPN is unreachable (caller decides fallback).
    """
    data = _get_json(SCOREBOARD_URL)
    if not data:
        return []

    ratings = fetch_team_ratings()
    games: list[dict[str, Any]] = []
    for event in data.get("events", []):
        comp = (event.get("competitions") or [{}])[0]
        competitors = comp.get("competitors", [])
        home = next((c for c in competitors if c.get("homeAway") == "home"), None)
        away = next((c for c in competitors if c.get("homeAway") == "away"), None)
        if not home or not away:
            continue
        status = (comp.get("status") or {}).get("type", {})
        home_team = _competitor_to_team(home)
        away_team = _competitor_to_team(away)
        for t in (home_team, away_team):
            r = ratings.get(str(t["id"]))
            if r:
                t.update(r)
        games.append(
            {
                "id": event.get("id"),
                "name": event.get("name"),
                "date": event.get("date"),
                "status": status.get("description", "Scheduled"),
                "state": status.get("state", "pre"),
                "home": home_team,
                "away": away_team,
                "odds": _parse_odds(comp),
            }
        )
    return games


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    g = fetch_games()
    print(f"Fetched {len(g)} game(s)")
    for game in g:
        print(f"  {game['name']}  | odds: {game['odds'].get('details')}")
