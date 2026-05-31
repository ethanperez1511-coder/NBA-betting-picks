"""Bundled sample slate used when ESPN is unreachable at build time.

Keeps the same shape as :func:`nba_dashboard.espn.fetch_games` so the model
and renderer don't need to know whether data is live or sampled.
"""
from __future__ import annotations

from typing import Any


def _team(abbr, name, color, ow, ol, hw, hl, aw, al, ppg, drtg, fg, fg3, ft,
          rpg, apg, l10w, streak, star):
    return {
        "id": abbr,
        "abbr": abbr,
        "name": name,
        "full_name": name,
        "color": color,
        "logo": f"https://a.espncdn.com/i/teamlogos/nba/500/{abbr.lower()}.png",
        "home_away": None,
        "record": {"w": ow, "l": ol},
        "home_record": {"w": hw, "l": hl},
        "away_record": {"w": aw, "l": al},
        "ppg": ppg,
        "ortg": ppg,
        "drtg": drtg,
        "differential": round(ppg - drtg, 1),
        "fg_pct": fg,
        "fg3_pct": fg3,
        "ft_pct": ft,
        "rpg": rpg,
        "apg": apg,
        "l10_wins": l10w,
        "last_ten": f"{l10w}-{10 - l10w}",
        "streak": streak,
        "leaders": {"pointsPerGame": {"name": star, "value": "—"}},
    }


def sample_games() -> list[dict[str, Any]]:
    return [
        {
            "id": "sample-1",
            "name": "Boston Celtics at Denver Nuggets",
            "date": "2026-05-31T02:00Z",
            "status": "Scheduled",
            "state": "pre",
            "away": _team("BOS", "Celtics", "#007a33", 58, 24, 30, 11, 28, 13,
                          120.6, 110.8, 48.1, 38.8, 82.5, 46.3, 26.9, 7, "W2", "J. Tatum"),
            "home": _team("DEN", "Nuggets", "#0e2240", 56, 26, 33, 8, 23, 18,
                          118.9, 112.4, 50.2, 37.1, 78.9, 44.8, 29.6, 6, "L1", "N. Jokic"),
            "odds": {"provider": "DraftKings", "details": "DEN -3.5",
                     "spread": -3.5, "over_under": 228.5, "home_ml": -160, "away_ml": 135},
        },
        {
            "id": "sample-2",
            "name": "Los Angeles Lakers at Oklahoma City Thunder",
            "date": "2026-05-31T01:30Z",
            "status": "Scheduled",
            "state": "pre",
            "away": _team("LAL", "Lakers", "#552583", 49, 33, 27, 14, 22, 19,
                          115.2, 113.9, 49.4, 36.0, 77.8, 43.9, 27.1, 5, "L1", "L. James"),
            "home": _team("OKC", "Thunder", "#007ac1", 64, 18, 35, 6, 29, 12,
                          121.4, 107.6, 49.0, 37.6, 81.2, 44.1, 26.7, 9, "W5", "S. Gilgeous-Alexander"),
            "odds": {"provider": "DraftKings", "details": "OKC -8.5",
                     "spread": -8.5, "over_under": 224.5, "home_ml": -360, "away_ml": 290},
        },
        {
            "id": "sample-3",
            "name": "New York Knicks at Indiana Pacers",
            "date": "2026-05-31T00:00Z",
            "status": "Scheduled",
            "state": "pre",
            "away": _team("NY", "Knicks", "#006bb6", 53, 29, 30, 10, 23, 19,
                          116.5, 110.1, 47.8, 37.3, 79.2, 45.6, 27.4, 6, "L1", "J. Brunson"),
            "home": _team("IND", "Pacers", "#fdbb30", 50, 32, 29, 12, 21, 20,
                          117.4, 113.8, 48.3, 37.0, 78.1, 42.0, 29.1, 6, "W1", "T. Haliburton"),
            "odds": {"provider": "DraftKings", "details": "IND -1.5",
                     "spread": -1.5, "over_under": 226.5, "home_ml": -120, "away_ml": 100},
        },
    ]
