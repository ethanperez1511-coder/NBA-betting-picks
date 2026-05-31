# 🏀 NBA Betting Picks Dashboard

A nightly, model-driven dashboard that pulls the live NBA slate, projects every
game from team scoring profiles, compares the projection to the sportsbook line,
and surfaces the **best bets of the night** with confidence ratings and charts.

![type: analytics](https://img.shields.io/badge/type-analytics-blue) ![deps: none](https://img.shields.io/badge/python%20deps-stdlib%20only-brightgreen)

> ⚠️ **For entertainment & analytics only.** These are model estimates, not
> guarantees. No system reliably predicts sports outcomes. Bet responsibly —
> if gambling is a problem, call **1‑800‑GAMBLER**.

## Quick start

No installation needed — the project uses **only the Python standard library**.

```bash
python build.py            # fetch tonight's slate (live), write dashboard.html
python build.py --open     # ...and open it in your browser
python build.py --sample   # use the bundled demo slate (works offline)
```

Then open `dashboard.html` in any browser. It's a single self‑contained file
(data embedded, charts drawn with [Chart.js](https://www.chartjs.org/) via CDN).

## What you get

- **🔥 Best Bets Tonight** — every spread/total pick across the slate, ranked by
  the model's edge, with a 1–5 confidence rating (Lean → Best Bet).
- **Slate overview** — games tonight, average projected total, count of strong
  bets, and the night's biggest edge.
- **Per-game breakdowns**, each with:
  - **Win probability** doughnut + projected final score
  - **Team comparison radar** (PPG, FG%, 3P%, REB, AST, FT%)
  - **Model vs. Market** bars for the spread and the total
  - Spread / Total / Moneyline pick badges with the edge

## How the model works

Every number on the dashboard traces back to [`nba_dashboard/model.py`](nba_dashboard/model.py).

Each team has an **offensive rating** (points scored / game) and a **defensive
rating** (points allowed / game) from the live standings. A team's expected
points in a matchup is the average of what *it* scores and what its *opponent*
allows — so defense is fully accounted for:

```
home_pts = (home.ortg + away.drtg) / 2 + HCA/2
away_pts = (away.ortg + home.drtg) / 2 − HCA/2
```

That yields a projected **margin** and **total**. The margin is then nudged by
recent form (last‑10 record) plus home‑court advantage. Win probability comes
from a normal CDF on the historical std‑dev of NBA final margins, and "fair"
moneyline odds follow from that probability.

A **pick** is made wherever the model disagrees with the market:

- **Spread:** projected margin vs. the posted line → side + points of edge
- **Total:** projected total vs. the posted O/U → Over/Under + edge
- **Moneyline:** model win probability vs. fair odds

The bigger the disagreement, the higher the confidence rating.

## Data source

Live data comes from ESPN's public NBA API (scoreboard + standings). If ESPN is
unreachable at build time, the dashboard automatically falls back to a bundled
sample slate so it always renders.

## Project layout

```
build.py                     # CLI entrypoint — fetch, predict, write HTML
nba_dashboard/
  espn.py                    # ESPN data client (stdlib urllib, fails soft)
  model.py                   # transparent projection + edge/confidence model
  render.py                  # builds the self-contained HTML dashboard
  sample_data.py             # offline fallback slate
tests/
  test_model.py              # model sanity checks
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Refreshing

Lines and rosters move during the day — just re-run `python build.py` before
tip-off to pull the latest odds and stats.
