from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Olympic Basin & Dungeness #943 Snowpack — % of 1991–2020 Median", layout="wide")

OLYMPIC_STATIONS = [
    ("943:WA:SNTL", "Dungeness #943"),
    ("974:WA:SNTL", "Waterhole #974"),
    ("1107:WA:SNTL", "Buckinghorse #1107"),
    ("648:WA:SNTL", "Mt Crag #648"),
]
DUNGENESS_ID = "943:WA:SNTL"
FALLBACK_BASIN_PCT = 57.0  # Last confirmed value from NWCC iMap screenshot

now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=3)).strftime("%Y-%m-%d")


@st.cache_data(ttl=1800, show_spinner="Fetching live hourly SWE & 1991–2020 daily medians...")
def fetch_snowpack_data():
    triplets = ",".join(s[0] for s in OLYMPIC_STATIONS)
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

    # 1. Fetch 1991-2020 DAILY medians
    daily_url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets={triplets}&elements=WTEQ&duration=DAILY"
        f"&beginDate={start_iso}&endDate={today_iso}&centralTendencyType=MEDIAN"
    )
    medians = {}
    errs = []
    try:
        r_daily = requests.get(daily_url, headers=headers, timeout=(6, 18))
        r_daily.raise_for_status()
        for stn in r_daily.json():
            tid = stn.get("stationTriplet", "")
            for blk in stn.get("data", []):
                if blk.get("stationElement", {}).get("elementCode") == "WTEQ":
                    for row in reversed(blk.get("values", [])):
                        med = row.get("median")
                        if med is not None and med > 0:
                            medians[tid] = (float(med), row.get("date", "")[:10])
                            break
    except Exception as e:
        errs.append(f"Daily median: {e}")

    # 2. Fetch live HOURLY WTEQ values
    hourly_url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets={triplets}&elements=WTEQ&duration=HOURLY"
        f"&beginDate={start_iso}&endDate={today_iso}"
    )
    live = {}
    try:
        r_hourly = requests.get(hourly_url, headers=headers, timeout=(6, 18))
        r_hourly.raise_for_status()
        for stn in r_hourly.json():
            tid = stn.get("stationTriplet", "")
            for blk in stn.get("data", []):
                if blk.get("stationElement", {}).get("elementCode") == "WTEQ":
                    best = None
                    for row in blk.get("values", []):
                        if row.get("value") is not None and row.get("date"):
                            if best is None or row["date"] > best["date"]:
                                best = row
                    if best:
                        live[tid] = (float(best["value"]), best["date"][:16].replace("T", " "))
    except Exception as e:
        errs.append(f"Hourly SWE: {e}")

    total_swe = 0.0
    total_med = 0.0
    latest_dt = None
    used = 0
    dung_swe, dung_med, dung_dt = None, None, None
    station_rows = []

    for tid, label in OLYMPIC_STATIONS:
        if tid in live and tid in medians:
            swe, obs = live[tid]
            med, med_dt = medians[tid]
            pct = (swe / med) * 100.0
            total_swe += swe
            total_med += med
            used += 1
            if latest_dt is None or obs > latest_dt:
                latest_dt = obs
            if tid == DUNGENESS_ID:
                dung_swe, dung_med, dung_dt = swe, med, obs
            station_rows.append({
                "Station": label,
                "Latest Hourly Obs": obs,
                "SWE (in.)": f"{swe:.2f}",
                "1991–2020 Median (in.)": f"{med:.2f}",
                "% of Median": f"{pct:.0f}%",
            })
        else:
            station_rows.append({
                "Station": label,
                "Latest Hourly Obs": live[tid][1] if tid in live else "Missing",
                "SWE (in.)": f"{live[tid][0]:.2f}" if tid in live else "—",
                "1991–2020 Median (in.)": f"{medians[tid][0]:.2f}" if tid in medians else "—",
                "% of Median": "—",
            })

    basin_pct = (total_swe / total_med) * 100.0 if total_med > 0 and used > 0 else None
    dung_pct = (dung_swe / dung_med) * 100.0 if dung_med and dung_med > 0 else None
    err_str = " | ".join(errs) if errs else None
    return basin_pct, total_swe, total_med, latest_dt, used, dung_pct, dung_swe, dung_med, dung_dt, station_rows, err_str


if st.button("Refresh Live Data"):
    fetch_snowpack_data.clear()
    st.rerun()

(
    basin_pct, total_swe, total_med, obs_dt, n_stn,
    dung_pct, dung_swe, dung_med, dung_dt, station_rows, err
) = fetch_snowpack_data()

if basin_pct is not None:
    basin_pct = round(basin_pct, 1)
    obs_label = f"{obs_dt} ({n_stn}/4 hourly)"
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
    dung_label = "Dungeness #943: unavailable"
    dung_js_val = "0"
    show_dung_line = "false"

if err is None and n_stn > 0:
    st.success(f"Live hourly data loaded ({n_stn}/4 stations) — Olympic Basin: {basin_pct:.0f}% • {dung_label}")
else:
    st.warning(f"USDA NRCS REST API issue ({err or 'incomplete data'}). Showing fallback {basin_pct:.0f}% for Olympic Basin.")

html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f1f5f9;display:flex;justify-content:center;padding:12px}}
.card{{width:100%;max-width:960px;background:#fff;border-radius:14px;box-shadow:0 8px 24px rgba(15,23,42,.12);overflow:hidden;border:1px solid #e2e8f0}}
svg{{display:block;width:100%;height:auto;background:#1e3a5f}}
.notes{{padding:12px 18px;background:#f8fafc;border-top:1px solid #e2e8f0;color:#334155;font-size:11.5px;line-height:1.45}}
.notes p{{margin-bottom:6px}}
.notes .service{{margin-top:8px;padding-top:6px;border-top:1px solid #cbd5e1;color:#1e293b;font-weight:600}}
.ctrl{{padding:14px 20px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;border-top:1px solid #e2e8f0}}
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

    <!-- Darker gray cross-hatch pattern for empty snowman interior -->
    <pattern id="hatchDark" width="10" height="10" patternUnits="userSpaceOnUse">
      <rect width="10" height="10" fill="#6b7280"/>
      <path d="M0,10 L10,0 M-2,2 L2,-2 M8,12 L12,8" stroke="#4b5563" stroke-width="1" opacity="0.55"/>
      <path d="M0,0 L10,10 M-2,8 L2,12 M8,-2 L12,2" stroke="#4b5563" stroke-width="0.9" opacity="0.4"/>
    </pattern>

    <!-- Subtle packed-snow surface texture for white fill -->
    <pattern id="snowTex" width="28" height="28" patternUnits="userSpaceOnUse">
      <rect width="28" height="28" fill="#f8fafc"/>
      <circle cx="5" cy="7" r="1.4" fill="#e2e8f0" opacity="0.7"/>
      <circle cx="18" cy="4" r="1.1" fill="#cbd5e1" opacity="0.5"/>
      <circle cx="12" cy="17" r="1.6" fill="#e2e8f0" opacity="0.65"/>
      <circle cx="23" cy="21" r="1.3" fill="#cbd5e1" opacity="0.45"/>
      <circle cx="6" cy="23" r="1.0" fill="#e2e8f0" opacity="0.6"/>
      <path d="M2,12 Q9,10 16,13" fill="none" stroke="#e2e8f0" stroke-width="0.8" opacity="0.6"/>
      <path d="M14,25 Q20,23 26,25" fill="none" stroke="#e2e8f0" stroke-width="0.8" opacity="0.5"/>
    </pattern>

    <!-- Hand-rolled organic snowman body paths -->
    <path id="bB" d="M393,404 C391,356 426,320 479,318 C533,316 571,354 569,405 C567,458 534,494 481,495 C427,496 395,459 393,404 Z"/>
    <path id="bM" d="M417,276 C415,239 443,215 481,214 C519,213 546,240 544,277 C542,315 516,342 479,343 C442,344 419,316 417,276 Z"/>
    <path id="bH" d="M435,173 C434,146 454,128 481,128 C507,128 527,147 526,174 C525,201 505,220 479,220 C453,220 436,200 435,173 Z"/>

    <clipPath id="cB"><use href="#bB"/></clipPath>
    <clipPath id="cM"><use href="#bM"/></clipPath>
    <clipPath id="cH"><use href="#bH"/></clipPath>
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
  <text x="480" y="59" text-anchor="middle" fill="#e2e8f0" font-size="13">Source: USDA NRCS AWDB Hourly SWE vs. Daily Median (#943, #974, #1107, #648) • Accessed: {query_date_str}</text>

  <!-- Snowman Base -->
  <use href="#bB" fill="url(#hatchDark)"/>
  <g clip-path="url(#cB)">
    <rect id="fB" x="360" y="493" width="240" height="0" fill="url(#snowTex)"/>
    <line id="lB" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
  </g>
  <use href="#bB" fill="none" stroke="#1e293b" stroke-width="3"/>

  <!-- Snowman Middle -->
  <use href="#bM" fill="url(#hatchDark)"/>
  <g clip-path="url(#cM)">
    <rect id="fM" x="360" y="493" width="240" height="0" fill="url(#snowTex)"/>
    <line id="lM" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
  </g>
  <use href="#bM" fill="none" stroke="#1e293b" stroke-width="3"/>

  <!-- Twig Arms -->
  <g stroke="#5c4033" stroke-width="6" stroke-linecap="round">
    <line x1="418" y1="270" x2="345" y2="225"/><line x1="368" y1="239" x2="352" y2="206" stroke-width="4"/><line x1="358" y1="233" x2="334" y2="236" stroke-width="3.5"/>
    <line x1="542" y1="270" x2="615" y2="225"/><line x1="592" y1="239" x2="608" y2="206" stroke-width="4"/><line x1="602" y1="233" x2="626" y2="236" stroke-width="3.5"/>
  </g>
  <circle cx="480" cy="262" r="6" fill="#1e293b"/><circle cx="480" cy="288" r="6" fill="#1e293b"/><circle cx="480" cy="314" r="6" fill="#1e293b"/>

  <!-- Snowman Head -->
  <use href="#bH" fill="url(#hatchDark)"/>
  <g clip-path="url(#cH)">
    <rect id="fH" x="360" y="493" width="240" height="0" fill="url(#snowTex)"/>
    <line id="lH" x1="360" y1="493" x2="600" y2="493" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
  </g>
  <use href="#bH" fill="none" stroke="#1e293b" stroke-width="3"/>

  <path d="M432,213 Q480,232 528,213 L532,228 Q480,247 428,228 Z" fill="#b91c1c"/><path d="M510,224 L526,284 L502,288 L492,228 Z" fill="#dc2626"/>
  <circle cx="465" cy="162" r="4.5" fill="#0f172a"/><circle cx="495" cy="162" r="4.5" fill="#0f172a"/>
  <polygon points="480,172 522,180 480,184" fill="#f97316"/>
  <rect x="424" y="124" width="112" height="11" rx="5" fill="#1e293b"/><rect x="444" y="86" width="72" height="40" rx="3" fill="#0f172a"/><rect x="444" y="112" width="72" height="10" fill="#b91c1c"/>

  <!-- Dungeness #943 Blue Indicator Line kept cleanly separated from gauge text -->
  <g id="dungLineGroup" style="display:none">
    <line id="dungLine" x1="295" y1="493" x2="368" y2="493" stroke="#38bdf8" stroke-width="3.5"/>
    <circle id="dungDot" cx="295" cy="493" r="5" fill="#38bdf8" stroke="#fff" stroke-width="1.5"/>
    <rect id="dungTagBg" x="42" y="481" width="114" height="24" rx="6" fill="#0284c7" stroke="#e0f2fe" stroke-width="1.2"/>
    <text id="dungTagTxt" x="99" y="497" text-anchor="middle" fill="#fff" font-size="11.5" font-weight="700">#943: 0%</text>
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

  <!-- Dynamic Warm-to-Cool SWE Readout Badge -->
  <g transform="translate(658,278)">
    <rect id="sweBox" width="268" height="132" rx="12" fill="rgba(180,83,9,0.92)" stroke="#fef3c7" stroke-width="1.5"/>
    <text id="sweTitle" x="16" y="23" fill="#fff" font-size="11" font-weight="700" opacity="0.92">OLYMPIC BASIN SWE</text>
    <text id="bPct" x="16" y="54" fill="#fff" font-size="30" font-weight="700">{basin_pct:.0f}%</text>
    <text id="sweSub" x="16" y="75" fill="#fff" font-size="12" opacity="0.95">{swe_line}</text>
    <line id="sweDiv" x1="16" y1="86" x2="252" y2="86" stroke="rgba(255,255,255,0.35)" stroke-width="1"/>
    <text id="sweDung" x="16" y="104" fill="#e0f2fe" font-size="12" font-weight="700">● {dung_label}</text>
    <text id="sweObs" x="16" y="121" fill="rgba(255,255,255,0.88)" font-size="11">{obs_label}</text>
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
</div>

<div class="notes">
  <p>Source: Daily reporting by the National Resource Conservation Service (USDA) for four SNOTEL stations in the Olympic Mountains. The four stations are averaged to get a value for the mountain range overall.</p>
  <p>“% of Normal” is based on the NRCS 30-year hydroclimatic median for a given site on a given day from 1991-2020.</p>
  <p>SNOTEL = Snow Telemetry stations managed by NRCS. The Dungeness SNOTEL is at around 4,000’ elevation, much lower than the other three stations in the Olympic range.</p>
  <p>SWE = Snow Water Equivalent (measured in inches) I.e., how much water is in snow, based on the snow’s weight</p>
  <p class="service">Snow reporting is a public service provided by the water committee of the League of Women Voters Clallam County</p>
</div>
</div>

<script>
const FY=493, HT=128, FH=FY-HT, MAP_VAL={basin_pct:.2f};
const SHOW_DUNG={show_dung_line}, DUNG_VAL={dung_js_val};
const fs=['fB','fM','fH'].map(i=>document.getElementById(i)), ls=['lB','lM','lH'].map(i=>document.getElementById(i));
const sl=document.getElementById('sl'), sVal=document.getElementById('sVal'), bPct=document.getElementById('bPct'), sn=document.getElementById('snowLayer');
const dg=document.getElementById('dungLineGroup'), dl=document.getElementById('dungLine'), dd=document.getElementById('dungDot'), dtbg=document.getElementById('dungTagBg'), dtt=document.getElementById('dungTagTxt');
const sweBox=document.getElementById('sweBox'), sweTitle=document.getElementById('sweTitle'), sweSub=document.getElementById('sweSub'), sweDung=document.getElementById('sweDung'), sweObs=document.getElementById('sweObs'), sweDiv=document.getElementById('sweDiv');
let snowOn=true;

function getSweColors(p){{
  // Warm colors below normal, cool colors near/above normal
  if(p < 50)  return {{bg:'rgba(185,28,28,0.93)',  stroke:'#fecaca', txt:'#ffffff', dung:'#bae6fd', div:'rgba(255,255,255,0.35)'}}; // Red
  if(p < 70)  return {{bg:'rgba(234,88,12,0.93)',  stroke:'#fed7aa', txt:'#ffffff', dung:'#e0f2fe', div:'rgba(255,255,255,0.35)'}}; // Orange
  if(p < 90)  return {{bg:'rgba(234,179,8,0.95)',  stroke:'#fef08a', txt:'#1e293b', dung:'#0c4a6e', div:'rgba(30,41,59,0.28)'}};    // Yellow
  if(p < 110) return {{bg:'rgba(22,163,74,0.93)',  stroke:'#bbf7d0', txt:'#ffffff', dung:'#e0f2fe', div:'rgba(255,255,255,0.35)'}}; // Green
  if(p < 130) return {{bg:'rgba(2,132,199,0.93)',  stroke:'#bae6fd', txt:'#ffffff', dung:'#fef08a', div:'rgba(255,255,255,0.35)'}}; // Blue
  return             {{bg:'rgba(126,34,206,0.93)', stroke:'#e9d5ff', txt:'#ffffff', dung:'#bae6fd', div:'rgba(255,255,255,0.35)'}}; // Purple
}}

function setPct(p){{
  const fillPct=Math.max(0,Math.min(100,p)), h=(fillPct/100)*FH, y=FY-h;
  fs.forEach(r=>{{r.setAttribute('y',y);r.setAttribute('height',h);}});
  ls.forEach(l=>{{l.setAttribute('y1',y);l.setAttribute('y2',y);}});
  sl.value=Math.round(p); sVal.textContent=Math.round(p)+'%'; bPct.textContent=Math.round(p)+'%';
  const c=getSweColors(p);
  sweBox.setAttribute('fill',c.bg);
  sweBox.setAttribute('stroke',c.stroke);
  [sweTitle,bPct,sweSub,sweObs].forEach(el=>el.setAttribute('fill',c.txt));
  sweDung.setAttribute('fill',c.dung);
  sweDiv.setAttribute('stroke',c.div);
}}

function setDungLine(){{
  if(!SHOW_DUNG) {{ dg.style.display='none'; return; }}
  const dp=Math.max(0,Math.min(100,DUNG_VAL)), y=FY-((dp/100)*FH);
  dg.style.display='inline';
  dl.setAttribute('y1',y); dl.setAttribute('y2',y);
  dd.setAttribute('cy',y);
  dtbg.setAttribute('y',y-12);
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

components.html(html, height=820, scrolling=False)

# Per-station hourly status table directly below the graphic
st.subheader("Station-by-Station Latest Hourly Readings")
st.dataframe(station_rows, use_container_width=True, hide_index=True)
