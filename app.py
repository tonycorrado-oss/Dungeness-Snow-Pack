from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="2027 Snow Reservoir Condition — Dungeness River Basin", layout="wide")

now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=7)).strftime("%Y-%m-%d")
avg_35yr = 1.80

st.title("2027 Snow Reservoir Condition for the Dungeness River Basin")
st.subheader("Protect the Peninsula's Future / LWV Water Committee")
st.caption(
    f"Accessed: {query_date_str} (PT) • SNOTEL #943 (DGSW1) • "
    f"Live data fetched directly by your browser • Baseline: {avg_35yr:.2f} in. SWE (35-Yr Avg on this day)"
)

html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f1f5f9;display:flex;justify-content:center;padding:12px}}
.card{{width:100%;max-width:960px;background:#fff;border-radius:14px;box-shadow:0 8px 24px rgba(15,23,42,.12);overflow:hidden;border:1px solid #e2e8f0}}
.status{{padding:8px 16px;font-size:13px;font-weight:600;background:#e0f2fe;color:#0369a1;border-bottom:1px solid #bae6fd}}
.status.ok{{background:#dcfce7;color:#166534;border-bottom-color:#bbf7d0}}
.status.err{{background:#fef3c7;color:#92400e;border-bottom-color:#fde68a}}
svg{{display:block;width:100%;height:auto;background:#1e3a5f}}
.ctrl{{padding:16px 20px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;border-top:1px solid #e2e8f0}}
.sgrp{{flex:1;min-width:220px}}
.sgrp label{{display:flex;justify-content:space-between;font-size:14px;font-weight:600;margin-bottom:6px;color:#1e293b}}
input[type=range]{{width:100%;accent-color:#0284c7}}
button{{border:1px solid #cbd5e1;background:#f8fafc;color:#0f172a;padding:6px 12px;border-radius:8px;font-size:13px;font-weight:600;cursor:pointer}}
button.pri{{background:#0284c7;color:#fff;border-color:#0284c7}}
.snow-flake{{animation:fall linear infinite}}
@keyframes fall{{from{{transform:translateY(-20px)}}to{{transform:translateY(560px)}}}}
</style></head><body>
<div class="card">
<div id="statusBar" class="status">Fetching live hourly SNOTEL #943 (DGSW1) data directly from USDA NRCS...</div>
<svg viewBox="0 0 960 540" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#1e3a5f"/><stop offset="60%" stop-color="#4a7fa5"/><stop offset="100%" stop-color="#cfe2f3"/></linearGradient>
    <circle id="bB" cx="480" cy="405" r="88"/><circle id="bM" cx="480" cy="278" r="64"/><circle id="bH" cx="480" cy="174" r="46"/>
    <clipPath id="cB"><use href="#bB"/></clipPath><clipPath id="cM"><use href="#bM"/></clipPath><clipPath id="cH"><use href="#bH"/></clipPath>
  </defs>
  <rect width="960" height="540" fill="url(#sky)"/>
  <circle cx="770" cy="100" r="38" fill="#fef9c3" opacity=".8"/>
  <polygon points="0,380 140,240 260,310 380,180 510,270 620,160 760,265 960,210 960,460 0,460" fill="#334155"/>
  <polygon points="140,240 106,274 128,269 144,282 162,269 178,266" fill="#f8fafc"/>
  <polygon points="380,180 330,231 362,222 380,240 404,220 426,227" fill="#f8fafc"/>
  <polygon points="620,160 562,218 594,206 618,229 648,204 678,214" fill="#f8fafc"/>
  <polygon points="960,210 905,248 935,242 960,260" fill="#f8fafc"/>
  <path d="M0,435 Q240,415 480,438 T960,430 L960,540 L0,540 Z" fill="#dde8f0"/>
  <ellipse cx="480" cy="493" rx="102" ry="14" fill="#64748b" opacity=".28"/>
  <text x="480" y="34" text-anchor="middle" fill="#fff" font-size="22" font-weight="700">2027 Snow Reservoir Condition — Dungeness River Basin</text>
  <text x="480" y="56" text-anchor="middle" fill="#fde68a" font-size="15" font-weight="600">Protect the Peninsula's Future / LWV Water Committee</text>
  <text x="480" y="75" text-anchor="middle" fill="#e2e8f0" font-size="12">Accessed: {query_date_str} • SNOTEL #943 (DGSW1) • Full Height = {avg_35yr:.2f} in. SWE (35-Yr Avg on this day)</text>

  <use href="#bB" fill="#d1d5db"/><g clip-path="url(#cB)"><rect id="fB" x="360" y="493" width="240" height="0" fill="#fff"/><line id="lB" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/></g><use href="#bB" fill="none" stroke="#334155" stroke-width="3"/>
  <use href="#bM" fill="#d1d5db"/><g clip-path="url(#cM)"><rect id="fM" x="360" y="493" width="240" height="0" fill="#fff"/><line id="lM" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/></g><use href="#bM" fill="none" stroke="#334155" stroke-width="3"/>
  <g stroke="#5c4033" stroke-width="6" stroke-linecap="round">
    <line x1="418" y1="270" x2="345" y2="225"/><line x1="368" y1="239" x2="352" y2="206" stroke-width="4"/><line x1="358" y1="233" x2="334" y2="236" stroke-width="3.5"/>
    <line x1="542" y1="270" x2="615" y2="225"/><line x1="592" y1="239" x2="608" y2="206" stroke-width="4"/><line x1="602" y1="233" x2="626" y2="236" stroke-width="3.5"/>
  </g>
  <circle cx="480" cy="262" r="6" fill="#1e293b"/><circle cx="480" cy="288" r="6" fill="#1e293b"/><circle cx="480" cy="314" r="6" fill="#1e293b"/>
  <use href="#bH" fill="#d1d5db"/><g clip-path="url(#cH)"><rect id="fH" x="360" y="493" width="240" height="0" fill="#fff"/><line id="lH" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/></g><use href="#bH" fill="none" stroke="#334155" stroke-width="3"/>
  <path d="M432,213 Q480,232 528,213 L532,228 Q480,247 428,228 Z" fill="#b91c1c"/><path d="M510,224 L526,284 L502,288 L492,228 Z" fill="#dc2626"/>
  <circle cx="465" cy="162" r="4.5" fill="#0f172a"/><circle cx="495" cy="162" r="4.5" fill="#0f172a"/>
  <polygon points="480,172 522,180 480,184" fill="#f97316"/>
  <rect x="424" y="124" width="112" height="11" rx="5" fill="#1e293b"/><rect x="444" y="86" width="72" height="40" rx="3" fill="#0f172a"/><rect x="444" y="112" width="72" height="10" fill="#b91c1c"/>

  <g font-size="12" font-weight="600" fill="#fff">
    <line x1="295" y1="128" x2="295" y2="493" stroke="#e2e8f0" stroke-width="2"/>
    <line x1="286" y1="128" x2="310" y2="128" stroke="#fde68a" stroke-width="2.5"/>
    <text x="278" y="122" text-anchor="end" fill="#fde68a">100%</text>
    <text x="278" y="136" text-anchor="end" font-size="10" fill="#fde68a">35-Yr Avg (on this day)</text>
    <text x="278" y="149" text-anchor="end" font-size="10" fill="#fde68a">{avg_35yr:.2f} in. SWE</text>
    <line x1="288" y1="223" x2="302" y2="223" stroke="#e2e8f0" stroke-width="1.5"/><text x="278" y="227" text-anchor="end">75%</text>
    <line x1="286" y1="314" x2="304" y2="314" stroke="#e2e8f0" stroke-width="2"/><text x="278" y="318" text-anchor="end">50%</text>
    <line x1="288" y1="405" x2="302" y2="405" stroke="#e2e8f0" stroke-width="1.5"/><text x="278" y="409" text-anchor="end">25%</text>
    <line x1="286" y1="493" x2="304" y2="493" stroke="#e2e8f0" stroke-width="2"/><text x="278" y="497" text-anchor="end">0%</text>
  </g>
  <g transform="translate(660,285)">
    <rect width="255" height="128" rx="12" fill="rgba(15,23,42,.85)" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="16" y="24" fill="#94a3b8" font-size="11" font-weight="600">CURRENT SNOWPACK (DGSW1)</text>
    <text id="bPct" x="16" y="54" fill="#fff" font-size="28" font-weight="700">--%</text>
    <text id="bSub" x="16" y="75" fill="#7dd3fc" font-size="13">SWE: -- / {avg_35yr:.2f} in. avg</text>
    <text id="bDep" x="16" y="96" fill="#fde68a" font-size="13" font-weight="600">Snow Depth: --</text>
    <text id="bObs" x="16" y="115" fill="#cbd5e1" font-size="11">Obs: Loading...</text>
  </g>
  <text x="942" y="528" text-anchor="end" fill="#475569" font-family="Georgia,serif" font-size="12" font-style="italic">Created by Oracador — PPF / LWV Water Committee</text>
  <g id="snowLayer"></g>
</svg>
<div class="ctrl">
  <div class="sgrp"><label><span>Snowpack % of 35-Year Avg (on this day)</span><span id="sVal">0%</span></label><input id="sl" type="range" min="0" max="100" value="0"></div>
  <div style="display:flex;gap:8px;flex-wrap:wrap">
    <button id="bLive" class="pri">Refresh Live</button>
    <button onclick="setPct(30)">30%</button><button onclick="setPct(60)">60%</button><button onclick="setPct(100)">100%</button>
    <button id="bSnow">Toggle Snow</button>
  </div>
</div></div>
<script>
const FY=493, HT=128, FH=FY-HT, AVG={avg_35yr:.2f};
const API="https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data?stationTriplets=943:WA:SNTL&elements=WTEQ,SNWD&duration=HOURLY&beginDate={start_iso}&endDate={today_iso}";
const fs=['fB','fM','fH'].map(i=>document.getElementById(i)), ls=['lB','lM','lH'].map(i=>document.getElementById(i));
const sl=document.getElementById('sl'), sVal=document.getElementById('sVal'), bPct=document.getElementById('bPct'), bSub=document.getElementById('bSub'), bDep=document.getElementById('bDep'), bObs=document.getElementById('bObs'), bar=document.getElementById('statusBar'), sn=document.getElementById('snowLayer');
let snowOn=true, livePct=0;

function setPct(p){{
  const c=Math.max(0,Math.min(100,p)), h=(c/100)*FH, y=FY-h;
  fs.forEach(r=>{{r.setAttribute('y',y);r.setAttribute('height',h);}});
  ls.forEach(l=>{{l.setAttribute('y1',y);l.setAttribute('y2',y);}});
  sl.value=Math.round(c); sVal.textContent=Math.round(c)+'%'; bPct.textContent=Math.round(c)+'%';
  bSub.textContent='SWE: '+((c/100)*AVG).toFixed(2)+' in. / '+AVG.toFixed(2)+' in. avg';
}}

function drawSnow(){{
  sn.innerHTML=''; if(!snowOn)return;
  for(let i=0;i<36;i++){{
    const c=document.createElementNS('http://www.w3.org/2000/svg','circle');
    c.setAttribute('cx',(Math.random()*960).toFixed(0)); c.setAttribute('cy','-10');
    c.setAttribute('r',(Math.random()*2.2+1.2).toFixed(1)); c.setAttribute('fill','#fff'); c.setAttribute('opacity',(Math.random()*.5+.35).toFixed(2));
    c.classList.add('snow-flake'); c.style.animationDuration=(Math.random()*6+6).toFixed(1)+'s'; c.style.animationDelay=(-Math.random()*12).toFixed(1)+'s';
    sn.appendChild(c);
  }}
}}

async function loadLive(){{
  bar.className='status'; bar.textContent='Fetching live hourly SNOTEL #943 (DGSW1) data directly from USDA NRCS...';
  try{{
    const res=await fetch(API);
    if(!res.ok) throw new Error('HTTP '+res.status);
    const data=await res.json();
    let swe=null, dep=null, dt=null;
    const blocks=(data && data[0] && data[0].data) ? data[0].data : [];
    for(const b of blocks){{
      const code=(b.stationElement && b.stationElement.elementCode) || '';
      const vals=b.values || [];
      for(let i=vals.length-1;i>=0;i--){{
        if(vals[i].value!==null && vals[i].value!==undefined && vals[i].date){{
          if(code==='WTEQ' && swe===null){{ swe=parseFloat(vals[i].value); dt=vals[i].date.slice(0,16).replace('T',' '); }}
          else if(code==='SNWD' && dep===null){{ dep=parseFloat(vals[i].value); if(!dt) dt=vals[i].date.slice(0,16).replace('T',' '); }}
          break;
        }}
      }}
    }}
    if(swe===null) throw new Error('No recent SWE values returned');
    livePct=Math.max(0,Math.min(100,(swe/AVG)*100));
    setPct(livePct);
    bDep.textContent='Snow Depth: '+(dep!==null ? Math.round(dep)+' in.' : 'N/A');
    bObs.textContent='Obs: '+(dt || 'Unknown');
    bar.className='status ok';
    bar.textContent='Live USDA NRCS Hourly Data Loaded — Obs: '+dt+' • SWE: '+swe.toFixed(2)+' in. • Snow Depth: '+(dep!==null?Math.round(dep)+' in.':'N/A');
  }}catch(e){{
    bar.className='status err';
    bar.textContent='Could not fetch directly in browser ('+e.message+'). Use the slider or check https://www.nwrfc.noaa.gov/snow/snowplot.cgi?DGSW1';
    bObs.textContent='Obs: Unavailable';
  }}
}}

sl.oninput=e=>setPct(parseFloat(e.target.value));
document.getElementById('bLive').onclick=loadLive;
document.getElementById('bSnow').onclick=()=>{{snowOn=!snowOn;drawSnow();}};
drawSnow();
loadLive();
</script></body></html>"""

components.html(html, height=700, scrolling=False)
