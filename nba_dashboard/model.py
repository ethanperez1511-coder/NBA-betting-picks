"""Prediction model for the NBA picks dashboard.

The model is intentionally *transparent* — every number on the dashboard can
be traced back to the formulas here. It projects each game from team scoring
profiles, then compares the projection to the sportsbook's posted line to
surface an "edge".

Projection method
-----------------
Each team has an offensive rating (points scored/game, ``ortg``) and a
defensive rating (points allowed/game, ``drtg``). A team's expected points in a
matchup is the standard average of what *it* scores and what its *opponent*
allows — so defense is fully accounted for:

    home_pts = (home.ortg + away.drtg)/2 + HCA/2
    away_pts = (away.ortg + home.drtg)/2 - HCA/2

This yields a predicted **margin** and **total**. We then nudge the margin by
recent form (last-10 record) and add home-court advantage. Win probability
comes from a normal CDF on the historical std-dev of NBA game margins, and
"fair" moneyline odds follow from that probability.

NOTE: This is an analytics/entertainment tool. No model predicts sports
outcomes reliably. Bet responsibly.
"""
from __future__ import annotations

import math
from typing import Any

# --- Tunable model constants -------------------------------------------------
HOME_COURT_ADV = 2.6          # points; long-run NBA average
MARGIN_STDDEV = 12.0          # std-dev of NBA final margins (for win prob)
LEAGUE_AVG_PPG = 114.0        # fallback when a rating is missing
FORM_WEIGHT = 0.8             # points of margin per unit of (l10 win% - .5)*10


def _win_pct(record: dict[str, int]) -> float:
    games = record["w"] + record["l"]
    return record["w"] / games if games else 0.5


def _normal_cdf(x: float) -> float:
    """Standard normal CDF via the error function."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _ortg(team: dict[str, Any]) -> float:
    return team.get("ortg") or team.get("ppg") or LEAGUE_AVG_PPG


def _drtg(team: dict[str, Any]) -> float:
    # Fall back to the league average if defensive data is unavailable.
    return team.get("drtg") or LEAGUE_AVG_PPG


def _form_adj(team: dict[str, Any]) -> float:
    """Small margin nudge from last-10 form (in points)."""
    l10 = team.get("l10_wins")
    if l10 is None:
        return 0.0
    return ((l10 / 10.0) - 0.5) * 10 * FORM_WEIGHT


def _american_from_prob(p: float) -> int:
    """Convert a win probability to fair American moneyline odds."""
    p = min(max(p, 0.01), 0.99)
    if p >= 0.5:
        return -round(100 * p / (1 - p))
    return round(100 * (1 - p) / p)


def _confidence(edge: float, max_edge: float = 8.0) -> dict[str, Any]:
    """Map an edge (in points) to a 1-5 confidence score."""
    mag = min(abs(edge), max_edge)
    stars = 1 + round(4 * mag / max_edge)
    labels = {1: "Lean", 2: "Slight", 3: "Solid", 4: "Strong", 5: "Best Bet"}
    return {"stars": stars, "label": labels.get(stars, "Lean"), "pct": round(50 + 50 * mag / max_edge)}


def predict_game(game: dict[str, Any]) -> dict[str, Any]:
    """Return model predictions and betting picks for a single game."""
    home, away = game["home"], game["away"]
    odds = game.get("odds", {}) or {}

    # Expected points = average of a team's offense and the opponent's defense.
    pred_home_score = (_ortg(home) + _drtg(away)) / 2 + HOME_COURT_ADV / 2
    pred_away_score = (_ortg(away) + _drtg(home)) / 2 - HOME_COURT_ADV / 2

    # Recent-form nudge to the margin (home perspective).
    form = _form_adj(home) - _form_adj(away)

    # Predicted margin from the HOME team's perspective (positive => home wins).
    pred_margin = (pred_home_score - pred_away_score) + form
    pred_total = pred_home_score + pred_away_score

    # Power ratings (net rating) kept for display/transparency.
    home_rating = _ortg(home) - _drtg(home)
    away_rating = _ortg(away) - _drtg(away)

    home_win_prob = _normal_cdf(pred_margin / MARGIN_STDDEV)
    away_win_prob = 1 - home_win_prob

    picks: list[dict[str, Any]] = []

    # --- Spread (ATS) pick ---------------------------------------------------
    # ESPN spread is from the home team's view: -4.5 => home favored by 4.5.
    market_spread = odds.get("spread")
    spread_pick = None
    if market_spread is not None:
        # Home covers when actual margin > -spread (i.e. > the line they must beat).
        line_to_beat = -market_spread
        edge = pred_margin - line_to_beat
        side = home if edge > 0 else away
        spread_for_side = market_spread if side is home else -market_spread
        conf = _confidence(edge)
        spread_pick = {
            "type": "Spread",
            "team_abbr": side["abbr"],
            "team_name": side["name"],
            "color": side["color"],
            "selection": f"{side['abbr']} {spread_for_side:+.1f}",
            "edge": round(edge, 1),
            "model_margin": round(pred_margin, 1),
            "market_line": market_spread,
            "confidence": conf,
        }
        picks.append(spread_pick)

    # --- Total (Over/Under) pick --------------------------------------------
    market_total = odds.get("over_under")
    total_pick = None
    if market_total is not None:
        edge = pred_total - market_total
        side = "Over" if edge > 0 else "Under"
        conf = _confidence(edge, max_edge=12.0)
        total_pick = {
            "type": "Total",
            "selection": f"{side} {market_total}",
            "edge": round(edge, 1),
            "model_total": round(pred_total, 1),
            "market_line": market_total,
            "confidence": conf,
        }
        picks.append(total_pick)

    # --- Moneyline value -----------------------------------------------------
    fav = home if home_win_prob >= away_win_prob else away
    fav_prob = max(home_win_prob, away_win_prob)
    ml_pick = {
        "type": "Moneyline",
        "team_abbr": fav["abbr"],
        "team_name": fav["name"],
        "color": fav["color"],
        "selection": f"{fav['abbr']} ML",
        "win_prob": round(fav_prob * 100, 1),
        "fair_odds": _american_from_prob(fav_prob),
        "confidence": _confidence((fav_prob - 0.5) * 16),  # scale prob edge to points-ish
    }
    picks.append(ml_pick)

    return {
        **game,
        "model": {
            "home_rating": round(home_rating, 1),
            "away_rating": round(away_rating, 1),
            "pred_margin": round(pred_margin, 1),
            "pred_total": round(pred_total, 1),
            "home_win_prob": round(home_win_prob * 100, 1),
            "away_win_prob": round(away_win_prob * 100, 1),
            # Distribute the form-adjusted margin across the projected total.
            "pred_home_score": round((pred_total + pred_margin) / 2, 1),
            "pred_away_score": round((pred_total - pred_margin) / 2, 1),
        },
        "picks": picks,
        "spread_pick": spread_pick,
        "total_pick": total_pick,
        "ml_pick": ml_pick,
    }


def best_bets(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rank every spread/total pick across all games by model edge."""
    rated: list[dict[str, Any]] = []
    for g in games:
        for pick in (g.get("spread_pick"), g.get("total_pick")):
            if pick is None:
                continue
            rated.append(
                {
                    "game": g["name"],
                    "matchup": f"{g['away']['abbr']} @ {g['home']['abbr']}",
                    **pick,
                }
            )
    rated.sort(key=lambda p: abs(p["edge"]), reverse=True)
    return rated


def predict_all(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [predict_game(g) for g in games]
