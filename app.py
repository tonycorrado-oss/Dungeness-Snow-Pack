from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Olympic Basin & Dungeness #943 Snowpack — % of 1991–2020 Median", layout="wide")

OLYMPIC_STATIONS = ["943:WA:SNTL", "974:WA:SNTL", "1107:WA:SNTL", "648:WA:SNTL"]
DUNGENESS_ID = "943:WA:SNTL"
FALLBACK_BASIN_PCT = 57.0  # Last confirmed value from NWCC iMap screenshot
FALLBACK_DUNG_PCT = None

now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=3)).strftime("%Y-%m-%d")

@st.cache_data(ttl=1800, show_spinner="Fetching live Olympic Basin & Dungeness #943 SNOTEL data...")
def fetch_snowpack_data():
    triplets = ",".join(OLYMPIC_STATIONS)
    url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets={triplets}&elements=WTEQ&duration=DAILY"
        f"&beginDate={start_iso}&endDate={today_iso}&centralTendencyType=MEDIAN"
    )
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    try:
        r = requests.get(url, headers=headers, timeout=(6, 18))
        r.raise_for_status()
        payload = r.json()

        total_swe = 0.0
        total_med = 0.0
        latest_dt = None
        used = 0

        dung_swe = None
        dung_med = None
        dung_dt = None

        for stn in payload:
            st_id = stn.get("stationTriplet", "")
            for blk in stn.get("data", []):
                if blk.get("stationElement", {}).get("elementCode") != "WTEQ":
                    continue
                for row in reversed(blk.get("values", [])):
                    val = row.get("value")
                    med = row.get("median")
                    if val is not None and med is not None and med > 0:
                        v = float(val)
                        m = float(med)
                        dt = row.get("date", "")[:10]
                        total_swe += v
                        total_med += m
                        if dt and (latest_dt is None or dt > latest_dt):
                            latest_dt = dt
                        used += 1
                        if st_id == DUNGENESS_ID:
                            dung_swe = v
                            dung_med = m
                            dung_dt = dt
                        break

        basin_pct = (total_swe / total_med) * 100.0 if total_med > 0 and used > 0 else None
        dung_pct = (dung_swe / dung_med) * 100.0 if dung_med and dung_med > 0 else None
        return basin_pct, total_swe, total_med, latest_dt, used, dung_pct, dung_swe, dung_med, dung_dt, None
    except Exception as e:
        return None, None, None, None, 0, None, None, None, None, str(e)

if st.button("Refresh Live Data"):
    fetch_snowpack_data.clear()
    st.rerun()

basin_pct, total_swe, total_med, obs_dt, n_stn, dung_pct, dung_swe, dung_med, dung_dt, err = fetch_snowpack_data()

if basin_pct is not None:
    basin_pct = round(basin_pct, 1)
    obs_label = f"{obs_dt} ({n_stn}/4 SNOTEL sites)"
    swe_line = f"SWE: {total_swe:.1f} / {total_med:.1f} in. med"
else:
    basin_pct = FALLBACK_BASIN_PCT
    obs_label = "Dec 20, 2026 (iMap fallback)"
    swe_line = "of 1991–2020 Median"

if dung_pct is not None:
    dung_pct_val = round(dung_pct, 1)
    dung_label = f"Dungeness #943: {dung_pct_val:.0f}% ({dung_swe:.1f}/{dung_med:.1f} in.)"
    dung_js_val = f"{dung_pct_val:.2f}"
    show_dung_line = "true"
else:
    dung_pct_val = None
    dung_label = "Dungeness #943: unavailable"
    dung_js_val = "0"
    show_dung_line = "false"

if err is None:
    st.success(f"Live data loaded ({n_stn}/4 stations) — Olympic Basin: {basin_pct:.0f}% • {dung_label}")
else:
    st.warning(f"USDA NRCS REST API timed out ({err}). Showing fallback {basin_pct:.0f}% for Olympic Basin.")

html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f1f5f9;display:flex;justify-content:center;padding:12px}}
.card{{width:100%;max-width:960px;background:#fff;border-radius:14px;box-shadow:0 8px 24px rgba(15,23,42,.12);overflow:hidden;border:1px solid #e2e8f0}}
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
<svg viewBox="0 0 960 540" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#1e3a5f"/><stop offset="60%" stop-color="#4a7fa5"/><stop offset="100%" stop-color="#cfe2f3"/></linearGradient>
    <circle id="bB" cx="480" cy="405" r="88"/><circle id="bM" cx="480" cy="278" r="64"/><circle id="bH" cx="480" cy="174" r="46"/>
    <clipPath id="cB"><use href="#bB"/></clipPath><clipPath id="cM"><use href="#bM"/></clipPath><clipPath id="cH"><use href="#bH"/></clipPath>
  </defs>
  <rect width="960" height="540" fill="url(#sky)"/>
  <circle cx="770" cy="100" r="38" fill="#fef9c3" opacity=".8"/>
  <rect x="0" y="380" width="960" height="160" fill="#334155"/>
  <polygon points="0,380 140,240 260,310 380,180 510,270 620,160 760,265 960,210 960,380 0,380" fill="#334155"/>
  <polygon points="140,240 106,274 128,269 144,282 162,269 178,266" fill="#f8fafc"/>
  <polygon points="380,180 330,231 362,222 380,240 404,220 426,227" fill="#f8fafc"/>
  <polygon points="620,160 562,218 594,206 618,229 648,204 678,214" fill="#f8fafc"/>
  <polygon points="960,210 905,248 935,242 960,260" fill="#f8fafc"/>
  <ellipse cx="480" cy="495" rx="112" ry="14" fill="#0f172a" opacity=".45"/>

  <text x="480" y="36" text-anchor="middle" fill="#fff" font-size="22" font-weight="700">Olympic Peninsula Snowpack — % of 1991–2020 Median</text>
  <text x="480" y="59" text-anchor="middle" fill="#e2e8f0" font-size="13">Source: USDA NRCS AWDB (SNOTEL #943, #974, #1107, #648) • Accessed: {query_date_str}</text>

  <use href="#bB" fill="#d1d5db"/><g clip-path="url(#cB)"><rect id="fB" x="360" y="493" width="240" height="0" fill="#fff"/><line id="lB" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/></g><use href="#bB" fill="none" stroke="#1e293b" stroke-width="3"/>
  <use href="#bM" fill="#d1d5db"/><g clip-path="url(#cM)"><rect id="fM" x="360" y="493" width="240" height="0" fill="#fff"/><line id="lM" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/></g><use href="#bM" fill="none" stroke="#1e293b" stroke-width="3"/>
  <g stroke="#5c4033" stroke-width="6" stroke-linecap="round">
    <line x1="418" y1="270" x2="345" y2="225"/><line x1="368" y1="239" x2="352" y2="206" stroke-width="4"/><line x1="358" y1="233" x2="334" y2="236" stroke-width="3.5"/>
    <line x1="542" y1="270" x2="615" y2="225"/><line x1="592" y1="239" x2="608" y2="206" stroke-width="4"/><line x1="602" y1="233" x2="626" y2="236" stroke-width="3.5"/>
  </g>
  <circle cx="480" cy="262" r="6" fill="#1e293b"/><circle cx="480" cy="288" r="6" fill="#1e293b"/><circle cx="480" cy="314" r="6" fill="#1e293b"/>
  <use href="#bH" fill="#d1d5db"/><g clip-path="url(#cH)"><rect id="fH" x="360" y="493" width="240" height="0" fill="#fff"/><line id="lH" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/></g><use href="#bH" fill="none" stroke="#1e293b" stroke-width="3"/>
  <path d="M432,213 Q480,232 528,213 L532,228 Q480,247 428,228 Z" fill="#b91c1c"/><path d="M510,224 L526,284 L502,288 L492,228 Z" fill="#dc2626"/>
  <circle cx="465" cy="162" r="4.5" fill="#0f172a"/><circle cx="495" cy="162" r="4.5" fill="#0f172a"/>
  <polygon points="480,172 522,180 480,184" fill="#f97316"/>
  <rect x="424" y="124" width="112" height="11" rx="5" fill="#1e293b"/><rect x="444" y="86" width="72" height="40" rx="3" fill="#0f172a"/><rect x="444" y="112" width="72" height="10" fill="#b91c1c"/>

  <!-- Dungeness #943 Blue Indicator Line across Gauge & Snowman -->
  <g id="dungLineGroup" style="display:none">
    <line id="dungLine" x1="295" y1="493" x2="615" y2="493" stroke="#38bdf8" stroke-width="3.5"/>
    <circle id="dungDot" cx="295" cy="493" r="5" fill="#38bdf8" stroke="#fff" stroke-width="1.5"/>
    <rect id="dungTagBg" x="598" y="481" width="108" height="22" rx="6" fill="#0284c7" stroke="#e0f2fe" stroke-width="1"/>
    <text id="dungTagTxt" x="652" y="496" text-anchor="middle" fill="#fff" font-size="11" font-weight="700">#943: 0%</text>
  </g>

  <g font-size="12" font-weight="600" fill="#fff">
    <line x1="295" y1="128" x2="295" y2="493" stroke="#e2e8f0" stroke-width="2"/>
    <line x1="286" y1="128" x2="310" y2="128" stroke="#fde68a" stroke-width="2.5"/>
    <text x="278" y="122" text-anchor="end" fill="#fde68a">100%</text>
    <text x="278" y="136" text-anchor="end" font-size="10" fill="#fde68a">1991–2020 Median</text>
    <line x1="288" y1="223" x2="302" y2="223" stroke="#e2e8f0" stroke-width="1.5"/><text x="278" y="227" text-anchor="end">75%</text>
    <line x1="286" y1="314" x2="304" y2="314" stroke="#e2e8f0" stroke-width="2"/><text x="278" y="318" text-anchor="end">50%</text>
    <line x1="288" y1="405" x2="302" y2="405" stroke="#e2e8f0" stroke-width="1.5"/><text x="278" y="409" text-anchor="end">25%</text>
    <line x1="286" y1="493" x2="304" y2="493" stroke="#e2e8f0" stroke-width="2"/><text x="278" y="497" text-anchor="end">0%</text>
  </g>

  <g transform="translate(660,278)">
    <rect width="265" height="132" rx="12" fill="rgba(15,23,42,.88)" stroke="#38bdf8" stroke-width="1.5"/>
    <text x="16" y="23" fill="#94a3b8" font-size="11" font-weight="600">OLYMPIC BASIN SWE</text>
    <text id="bPct" x="16" y="54" fill="#fff" font-size="30" font-weight="700">{basin_pct:.0f}%</text>
    <text x="16" y="75" fill="#e2e8f0" font-size="12">{swe_line}</text>
    <line x1="16" y1="86" x2="249" y2="86" stroke="#334155" stroke-width="1"/>
    <text x="16" y="104" fill="#38bdf8" font-size="12" font-weight="700">● {dung_label}</text>
    <text x="16" y="121" fill="#94a3b8" font-size="11">{obs_label}</text>
  </g>
  <g id="snowLayer"></g>
</svg>
<div class="ctrl">
  <div class="sgrp"><label><span>Olympic Basin % of 1991–2020 Median</span><span id="sVal">{basin_pct:.0f}%</span></label><input id="sl" type="range" min="0" max="150" value="{basin_pct:.0f}"></div>
  <div style="display:flex;gap:8px;flex-wrap:wrap">
    <button id="bLive" class="pri">Live ({basin_pct:.0f}%)</button>
    <button onclick="setPct(50)">50%</button><button onclick="setPct(75)">75%</button><button onclick="setPct(100)">100%</button>
    <button id="bSnow">Toggle Snow</button>
  </div>
</div></div>
<script>
const FY=493, HT=128, FH=FY-HT, MAP_VAL={basin_pct:.2f};
const SHOW_DUNG={show_dung_line}, DUNG_VAL={dung_js_val};
const fs=['fB','fM','fH'].map(i=>document.getElementById(i)), ls=['lB','lM','lH'].map(i=>document.getElementById(i));
const sl=document.getElementById('sl'), sVal=document.getElementById('sVal'), bPct=document.getElementById('bPct'), sn=document.getElementById('snowLayer');
const dg=document.getElementById('dungLineGroup'), dl=document.getElementById('dungLine'), dd=document.getElementById('dungDot'), dtbg=document.getElementById('dungTagBg'), dtt=document.getElementById('dungTagTxt');
let snowOn=true;
function setPct(p){{
  const fillPct=Math.max(0,Math.min(100,p)), h=(fillPct/100)*FH, y=FY-h;
  fs.forEach(r=>{{r.setAttribute('y',y);r.setAttribute('height',h);}});
  ls.forEach(l=>{{l.setAttribute('y1',y);l.setAttribute('y2',y);}});
  sl.value=Math.round(p); sVal.textContent=Math.round(p)+'%'; bPct.textContent=Math.round(p)+'%';
}}
function setDungLine(){{
  if(!SHOW_DUNG) {{ dg.style.display='none'; return; }}
  const dp=Math.max(0,Math.min(100,DUNG_VAL)), y=FY-((dp/100)*FH);
  dg.style.display='inline';
  dl.setAttribute('y1',y); dl.setAttribute('y2',y);
  dd.setAttribute('cy',y);
  dtbg.setAttribute('y',y-11);
  dtt.setAttribute('y',y+4);
  dtt.textContent='#943: '+Math.round(DUNG_VAL)+'%';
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
sl.oninput=e=>setPct(parseFloat(e.target.value));
document.getElementById('bLive').onclick=()=>setPct(MAP_VAL);
document.getElementById('bSnow').onclick=()=>{{snowOn=!snowOn;drawSnow();}};
setPct(MAP_VAL); setDungLine(); drawSnow();
</script></body></html>"""

components.html(html, height=660, scrolling=False)
