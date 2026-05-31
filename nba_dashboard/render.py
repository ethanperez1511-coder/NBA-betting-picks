"""Render the predicted slate into a self-contained HTML dashboard.

The output is a single ``dashboard.html`` file with the data embedded as JSON
and charts drawn client-side via Chart.js (loaded from a CDN). No web server
is required — open the file in any browser.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any


def render_dashboard(
    games: list[dict[str, Any]],
    best: list[dict[str, Any]],
    *,
    live: bool,
    generated_at: str,
) -> str:
    payload = json.dumps(
        {"games": games, "best": best, "live": live, "generated_at": generated_at},
        separators=(",", ":"),
    )
    source_label = (
        "Live data — ESPN" if live else "Sample data (ESPN unreachable at build time)"
    )
    return _TEMPLATE.replace("/*__DATA__*/", payload).replace(
        "__SOURCE__", source_label
    ).replace("__GENERATED__", generated_at)


def build_html(live_first: bool = True) -> tuple[str, bool]:
    """Fetch (or sample), predict, and return (html, is_live)."""
    from . import espn, model, sample_data

    games_raw = espn.fetch_games() if live_first else []
    live = bool(games_raw)
    if not games_raw:
        games_raw = sample_data.sample_games()

    predicted = model.predict_all(games_raw)
    best = model.best_bets(predicted)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return render_dashboard(predicted, best, live=live, generated_at=now), live


_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>NBA Betting Picks — Nightly Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root{
    --bg:#0b1020; --panel:#141b30; --panel2:#1b2440; --line:#27314f;
    --txt:#e8edff; --muted:#8a97bd; --accent:#ffb000; --green:#2ecc71;
    --red:#ff5b6e; --blue:#4d8dff;
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    background:radial-gradient(1200px 600px at 80% -10%,#1a2b52,#0b1020 55%),var(--bg);
    color:var(--txt);-webkit-font-smoothing:antialiased}
  a{color:var(--blue)}
  .wrap{max-width:1180px;margin:0 auto;padding:28px 18px 60px}
  header.top{display:flex;flex-wrap:wrap;align-items:center;gap:14px;
    justify-content:space-between;margin-bottom:8px}
  .brand{display:flex;align-items:center;gap:14px}
  .ball{width:42px;height:42px;border-radius:50%;
    background:radial-gradient(circle at 35% 30%,#ff9a3c,#e8590c);
    box-shadow:inset 0 0 0 2px rgba(0,0,0,.25),0 4px 18px rgba(232,89,12,.45);position:relative}
  .ball:before,.ball:after{content:"";position:absolute;background:rgba(0,0,0,.35)}
  .ball:before{left:50%;top:2px;width:2px;height:38px;transform:translateX(-50%)}
  .ball:after{top:50%;left:2px;height:2px;width:38px;transform:translateY(-50%)}
  h1{font-size:23px;margin:0;letter-spacing:.3px}
  .sub{color:var(--muted);font-size:13px;margin-top:2px}
  .pill{font-size:12px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);
    background:var(--panel);color:var(--muted)}
  .pill.live{color:var(--green);border-color:rgba(46,204,113,.4)}
  .pill.sample{color:var(--accent);border-color:rgba(255,176,0,.4)}
  h2{font-size:16px;text-transform:uppercase;letter-spacing:1.5px;color:var(--muted);
    margin:34px 0 14px;border-left:3px solid var(--accent);padding-left:10px}
  /* Best bets */
  .bestgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
  .bet{background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);
    border-radius:14px;padding:16px;position:relative;overflow:hidden}
  .bet .rank{position:absolute;top:-8px;right:-8px;font-size:54px;font-weight:800;
    color:rgba(255,255,255,.05)}
  .bet .tag{font-size:11px;letter-spacing:1px;text-transform:uppercase;color:var(--muted)}
  .bet .sel{font-size:22px;font-weight:800;margin:6px 0 2px}
  .bet .mu{color:var(--muted);font-size:12px}
  .bet .edge{margin-top:10px;font-size:13px}
  .edge .num{font-weight:800;color:var(--green)}
  .stars{color:var(--accent);letter-spacing:2px;margin-top:8px;font-size:14px}
  .stars .off{color:#39456b}
  .conflabel{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:1px}
  /* Stat strip */
  .strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px}
  .stat{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
  .stat .v{font-size:24px;font-weight:800}
  .stat .k{color:var(--muted);font-size:12px;margin-top:2px}
  /* Game cards */
  .game{background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);
    border-radius:16px;padding:18px;margin-bottom:18px}
  .ghead{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}
  .teams{display:flex;align-items:center;gap:14px}
  .tlogo{width:40px;height:40px;object-fit:contain}
  .vs{color:var(--muted);font-weight:700}
  .matchup-title{font-size:18px;font-weight:800}
  .tip{color:var(--muted);font-size:12px}
  .gbody{display:grid;grid-template-columns:1.1fr 1fr;gap:18px;margin-top:16px}
  @media(max-width:760px){.gbody{grid-template-columns:1fr}}
  .col{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:14px}
  .col h3{margin:0 0 10px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:1px}
  .scorepred{display:flex;justify-content:space-around;text-align:center;margin:6px 0 14px}
  .scorepred .s{font-size:30px;font-weight:800}
  .scorepred .lab{font-size:12px;color:var(--muted)}
  .picks{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
  .badge{border:1px solid var(--line);border-radius:10px;padding:8px 11px;background:var(--panel)}
  .badge .t{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:1px}
  .badge .s{font-weight:800;font-size:15px}
  .badge .e{font-size:11px;color:var(--green)}
  canvas{max-height:240px}
  .chartrow{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:16px}
  @media(max-width:760px){.chartrow{grid-template-columns:1fr}}
  footer{margin-top:40px;color:var(--muted);font-size:12px;line-height:1.6;
    border-top:1px solid var(--line);padding-top:18px}
  .disclaimer{background:rgba(255,91,110,.08);border:1px solid rgba(255,91,110,.3);
    border-radius:10px;padding:12px 14px;color:#ffc2c9;font-size:12px;margin-top:14px}
</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div class="brand">
      <div class="ball"></div>
      <div>
        <h1>NBA Betting Picks</h1>
        <div class="sub">Nightly model-driven edges &amp; analytics</div>
      </div>
    </div>
    <div style="text-align:right">
      <span id="srcpill" class="pill">__SOURCE__</span>
      <div class="sub" style="margin-top:6px">Generated __GENERATED__</div>
    </div>
  </header>

  <h2>🔥 Best Bets Tonight</h2>
  <div id="bestgrid" class="bestgrid"></div>

  <h2>Slate Overview</h2>
  <div id="strip" class="strip"></div>

  <h2>Game Breakdowns</h2>
  <div id="games"></div>

  <div class="disclaimer">
    ⚠️ <b>For entertainment &amp; analytics only.</b> These are model estimates, not guarantees.
    No system reliably predicts sports outcomes. Never bet more than you can afford to lose.
    If gambling is a problem, call 1-800-GAMBLER.
  </div>
  <footer>
    Model blends season win% (overall + home/road splits), offensive rating, and home-court
    advantage into a predicted margin &amp; total, then compares to the posted market line to find
    an edge. Data: ESPN public API. Built with Python (stdlib) + Chart.js.
  </footer>
</div>

<script>
const DATA = /*__DATA__*/;
const C = {txt:'#e8edff',muted:'#8a97bd',accent:'#ffb000',green:'#2ecc71',red:'#ff5b6e',blue:'#4d8dff',grid:'rgba(255,255,255,.08)'};
Chart.defaults.color = C.muted;
Chart.defaults.font.family = 'Segoe UI, Roboto, sans-serif';
Chart.defaults.borderColor = C.grid;

function stars(n){let s='';for(let i=1;i<=5;i++){s+=i<=n?'★':'<span style="color:#39456b">★</span>';}return s;}
function fmtOdds(o){return o>0?('+'+o):(''+o);}

// ---- Best bets ----
const bg=document.getElementById('bestgrid');
DATA.best.slice(0,6).forEach((b,i)=>{
  const c=b.confidence;
  const el=document.createElement('div');el.className='bet';
  el.innerHTML=`<div class="rank">#${i+1}</div>
    <div class="tag">${b.type} · ${b.matchup}</div>
    <div class="sel" style="color:${b.color||C.txt}">${b.selection}</div>
    <div class="mu">${b.type==='Total'?('Model total '+b.model_total+' vs '+b.market_line):('Model margin '+(b.model_margin??'')+' vs line '+b.market_line)}</div>
    <div class="edge">Edge <span class="num">${b.edge>0?'+':''}${b.edge} pts</span></div>
    <div class="stars">${stars(c.stars)}</div>
    <div class="conflabel">${c.label} · ${c.pct}% confidence</div>`;
  bg.appendChild(el);
});
if(DATA.best.length===0){bg.innerHTML='<div class="bet"><div class="mu">No market lines posted yet for tonight\'s slate.</div></div>';}

// ---- Slate overview strip ----
const totalGames=DATA.games.length;
const avgTotal=DATA.games.reduce((a,g)=>a+(g.model.pred_total||0),0)/(totalGames||1);
const strongBets=DATA.best.filter(b=>b.confidence.stars>=4).length;
const topEdge=DATA.best.length?Math.abs(DATA.best[0].edge):0;
const strip=document.getElementById('strip');
[['Games Tonight',totalGames],['Avg Proj. Total',avgTotal.toFixed(1)],
 ['Strong+ Bets',strongBets],['Top Edge',topEdge.toFixed(1)+' pts']].forEach(([k,v])=>{
  const s=document.createElement('div');s.className='stat';
  s.innerHTML=`<div class="v">${v}</div><div class="k">${k}</div>`;strip.appendChild(s);
});

// ---- Game cards ----
const gc=document.getElementById('games');
DATA.games.forEach((g,gi)=>{
  const m=g.model, h=g.home, a=g.away;
  const card=document.createElement('div');card.className='game';
  const odds=g.odds||{};
  card.innerHTML=`
    <div class="ghead">
      <div class="teams">
        ${a.logo?`<img class="tlogo" src="${a.logo}" alt="">`:''}
        <div class="matchup-title">${a.name} <span class="vs">@</span> ${h.name}</div>
        ${h.logo?`<img class="tlogo" src="${h.logo}" alt="">`:''}
      </div>
      <div class="tip">${g.status} · ${odds.provider||''} ${odds.details?('· '+odds.details):''}</div>
    </div>
    <div class="gbody">
      <div class="col">
        <h3>Win Probability &amp; Projected Score</h3>
        <div class="scorepred">
          <div><div class="lab">${a.abbr}</div><div class="s">${m.pred_away_score}</div></div>
          <div><div class="lab">Proj. Final</div><div class="s" style="color:${C.muted}">—</div></div>
          <div><div class="lab">${h.abbr}</div><div class="s">${m.pred_home_score}</div></div>
        </div>
        <canvas id="wp_${gi}"></canvas>
        <div class="picks" id="picks_${gi}"></div>
      </div>
      <div class="col">
        <h3>Team Comparison</h3>
        <canvas id="radar_${gi}"></canvas>
      </div>
    </div>
    <div class="chartrow">
      <div class="col"><h3>Model vs Market — Spread</h3><canvas id="spread_${gi}"></canvas></div>
      <div class="col"><h3>Model vs Market — Total</h3><canvas id="total_${gi}"></canvas></div>
    </div>`;
  gc.appendChild(card);

  // picks badges
  const pb=document.getElementById('picks_'+gi);
  g.picks.forEach(p=>{
    const d=document.createElement('div');d.className='badge';
    let extra = p.type==='Moneyline' ? (p.win_prob+'% · fair '+fmtOdds(p.fair_odds)) :
      ((p.edge>0?'+':'')+p.edge+' pts edge');
    d.innerHTML=`<div class="t">${p.type}</div><div class="s" style="color:${p.color||C.txt}">${p.selection}</div><div class="e">${extra}</div>`;
    pb.appendChild(d);
  });

  // win probability doughnut
  new Chart(document.getElementById('wp_'+gi),{type:'doughnut',
    data:{labels:[a.abbr+' '+m.away_win_prob+'%',h.abbr+' '+m.home_win_prob+'%'],
      datasets:[{data:[m.away_win_prob,m.home_win_prob],
        backgroundColor:[a.color,h.color],borderColor:'#0b1020',borderWidth:3}]},
    options:{cutout:'62%',plugins:{legend:{position:'bottom',labels:{boxWidth:12}}}}});

  // radar
  const labels=['PPG','FG%','3P%','REB','AST','FT%'];
  const norm=(v,lo,hi)=>Math.max(0,Math.min(100,(v-lo)/(hi-lo)*100));
  const rv=t=>[norm(t.ppg,100,125),norm(t.fg_pct,42,52),norm(t.fg3_pct,32,40),
               norm(t.rpg,40,50),norm(t.apg,22,32),norm(t.ft_pct,72,84)];
  new Chart(document.getElementById('radar_'+gi),{type:'radar',
    data:{labels,datasets:[
      {label:a.abbr,data:rv(a),borderColor:a.color,backgroundColor:a.color+'33',pointBackgroundColor:a.color},
      {label:h.abbr,data:rv(h),borderColor:h.color,backgroundColor:h.color+'33',pointBackgroundColor:h.color}]},
    options:{scales:{r:{min:0,max:100,ticks:{display:false},grid:{color:C.grid},
      angleLines:{color:C.grid},pointLabels:{color:C.txt}}},plugins:{legend:{position:'bottom'}}}});

  // model vs market spread (home perspective)
  const mline = odds.spread!=null ? -odds.spread : null;
  new Chart(document.getElementById('spread_'+gi),{type:'bar',
    data:{labels:['Model margin','Market line'],
      datasets:[{label:h.abbr+' margin',data:[m.pred_margin, mline],
        backgroundColor:[C.blue, C.muted],borderRadius:6}]},
    options:{indexAxis:'y',plugins:{legend:{display:false},
      tooltip:{callbacks:{label:c=>c.parsed.x==null?'n/a':(h.abbr+' '+(c.parsed.x>0?'+':'')+c.parsed.x)}}},
      scales:{x:{grid:{color:C.grid},title:{display:true,text:h.abbr+' margin (pts)'}}}}});

  // model vs market total
  new Chart(document.getElementById('total_'+gi),{type:'bar',
    data:{labels:['Model total','Market O/U'],
      datasets:[{data:[m.pred_total, odds.over_under??null],
        backgroundColor:[C.accent,C.muted],borderRadius:6}]},
    options:{plugins:{legend:{display:false}},
      scales:{y:{grid:{color:C.grid},suggestedMin:200,title:{display:true,text:'points'}}}}});
});
</script>
</body>
</html>
"""
