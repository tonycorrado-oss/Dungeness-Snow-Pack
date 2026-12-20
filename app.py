import streamlit as st
import streamlit.components.v1 as components
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="2027 Snow Reservoir Condition — Dungeness River Basin",
    layout="wide"
)

# Current access date/time in Pacific Time (recomputed on every open)
now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=14)).strftime("%Y-%m-%d")

col_btn, col_status = st.columns([1, 4])
with col_btn:
    if st.button("Refresh SNOTEL Data", type="primary"):
        st.rerun()

def fetch_dungeness_snotel_live():
    """Fetches uncached live Dungeness SNOTEL (#943) daily SWE from two USDA NRCS endpoints."""
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; DungenessSnowApp/1.0)",
        "Accept": "application/json,text/csv,text/plain,*/*",
    }
    errors = []

    # Primary: USDA NRCS AWDB REST API (fast, reliable JSON)
    rest_url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets=943:WA:SNTL&elements=WTEQ&duration=DAILY"
        f"&beginDate={start_iso}&endDate={today_iso}"
    )
    try:
        r = requests.get(rest_url, headers=headers, timeout=(4, 8))
        r.raise_for_status()
        payload = r.json()
        if payload and isinstance(payload, list):
            data_blocks = payload[0].get("data", [])
            if data_blocks:
                values = data_blocks[0].get("values", [])
                for row in reversed(values):
                    val = row.get("value")
                    dt = row.get("date")
                    if val is not None and dt:
                        return dt[:10], float(val), "AWDB REST API", None
    except Exception as exc:
        errors.append(f"REST API: {exc}")

    # Secondary: USDA NRCS reportGenerator CSV
    csv_url = (
        "https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/"
        "customSingleStationReport/daily/943:WA:SNTL%7Cid=%22%22%7Cname/-14,0/WTEQ::value"
    )
    try:
        r = requests.get(csv_url, headers=headers, timeout=(4, 8))
        r.raise_for_status()
        lines = [ln.strip() for ln in r.text.splitlines() if ln.strip() and not ln.startswith("#")]
        for ln in reversed(lines[1:]):
            parts = ln.split(",")
            if len(parts) >= 2 and parts[1].strip():
                return parts[0].strip(), float(parts[1].strip()), "NRCS CSV", None
    except Exception as exc:
        errors.append(f"CSV: {exc}")

    return None, None, None, " | ".join(errors)

obs_date, current_swe, source_name, fetch_err = fetch_dungeness_snotel_live()

with col_status:
    if fetch_err or current_swe is None:
        st.error(f"Could not reach live USDA NRCS servers ({fetch_err}).")
        obs_date = f"Unavailable ({today_iso})"
        current_swe = 0.0
    else:
        st.success(f"Live data loaded via {source_name} — Data Date: {obs_date}")

avg_35yr = 1.80
pct_of_avg = min(100.0, max(0.0, (current_swe / avg_35yr) * 100.0))

st.title("2027 Snow Reservoir Condition for the Dungeness River Basin")
st.subheader("Protect the Peninsula's Future")
st.caption(
    f"Accessed: {query_date_str} (PT) • SNOTEL #943 (DGSW1) Data Date: {obs_date} • "
    f"Current SWE: {current_swe:.2f} in. ({pct_of_avg:.0f}% of {avg_35yr:.2f} in. baseline)"
)

html_template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>2027 Snow Reservoir Condition</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: #f1f5f9;
    color: #0f172a;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 16px;
  }
  .card {
    width: 100%;
    max-width: 980px;
    background: #ffffff;
    border-radius: 16px;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.12);
    overflow: hidden;
    border: 1px solid #e2e8f0;
  }
  .graphic-wrap {
    position: relative;
    width: 100%;
    background: #0f172a;
  }
  svg {
    display: block;
    width: 100%;
    height: auto;
  }
  .controls {
    padding: 18px 24px 22px;
    background: #ffffff;
    display: grid;
    grid-template-columns: 1.5fr 1fr;
    gap: 18px;
    align-items: center;
    border-top: 1px solid #e2e8f0;
  }
  @media (max-width: 720px) {
    .controls { grid-template-columns: 1fr; }
  }
  .slider-group label {
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 8px;
    color: #1e293b;
  }
  input[type="range"] {
    width: 100%;
    accent-color: #0284c7;
    cursor: pointer;
  }
  .preset-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: flex-end;
  }
  button {
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    padding: 7px 12px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s;
  }
  button:hover {
    background: #e0f2fe;
    border-color: #38bdf8;
  }
  button.primary {
    background: #0284c7;
    color: #ffffff;
    border-color: #0284c7;
  }
  button.primary:hover {
    background: #0369a1;
  }
  .snow-flake {
    animation: fall linear infinite;
  }
  @keyframes fall {
    from { transform: translateY(-20px); }
    to { transform: translateY(580px); }
  }
</style>
</head>
<body>
  <div class="card">
    <div class="graphic-wrap">
      <svg id="scene" viewBox="0 0 960 560" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#1e3a5f"/>
            <stop offset="55%" stop-color="#4a7fa5"/>
            <stop offset="100%" stop-color="#cfe2f3"/>
          </linearGradient>
          <linearGradient id="groundGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#dde8f0"/>
            <stop offset="100%" stop-color="#b6cad8"/>
          </linearGradient>
          <path id="ballBottom" d="M 480,324 C 522,322 556,342 567,378 C 577,406 575,442 558,468 C 541,493 513,505 480,505 C 446,506 416,492 400,466 C 384,440 383,404 394,376 C 406,343 438,325 480,324 Z"/>
          <path id="ballMiddle" d="M 480,217 C 514,216 540,234 547,261 C 553,286 547,315 531,334 C 516,350 499,353 480,353 C 459,353 441,347 427,331 C 412,312 408,284 415,259 C 422,233 448,218 480,217 Z"/>
          <path id="ballHead" d="M 480,127 C 505,126 525,141 528,164 C 531,185 524,206 508,217 C 498,223 490,224 480,224 C 468,224 457,221 448,214 C 433,203 428,182 433,162 C 437,141 456,128 480,127 Z"/>

          <clipPath id="snowmanClip">
            <use href="#ballBottom"/>
            <use href="#ballMiddle"/>
            <use href="#ballHead"/>
          </clipPath>
        </defs>

        <rect x="0" y="0" width="960" height="560" fill="url(#skyGrad)"/>
        <circle cx="770" cy="105" r="56" fill="#fef3c7" opacity="0.25"/>
        <circle cx="770" cy="105" r="34" fill="#fef9c3" opacity="0.85"/>

        <polygon points="0,390 120,250 220,315 350,185 450,275 590,155 710,270 840,195 960,295 960,460 0,460"
                 fill="#334155"/>
        <polygon points="120,250 86,290 112,284 128,298 148,284 166,280" fill="#f8fafc"/>
        <polygon points="350,185 298,238 332,228 352,248 378,225 404,234" fill="#f8fafc"/>
        <polygon points="590,155 530,218 564,205 588,232 618,204 652,216" fill="#f8fafc"/>
        <polygon points="840,195 788,244 820,235 840,256 866,232 894,242" fill="#f8fafc"/>

        <polygon points="0,420 140,350 280,395 440,340 620,390 790,345 960,400 960,490 0,490"
                 fill="#1e3a3a" opacity="0.88"/>
        <path d="M0,445 Q240,425 480,448 T960,440 L960,560 L0,560 Z" fill="url(#groundGrad)"/>
        <ellipse cx="480" cy="508" rx="108" ry="16" fill="#64748b" opacity="0.28"/>

        <text x="480" y="34" text-anchor="middle" fill="#ffffff" font-size="24" font-weight="700"
              style="text-shadow: 0 2px 6px rgba(0,0,0,0.35);">
          2027 Snow Reservoir Condition — Dungeness River Basin
        </text>
        <text x="480" y="57" text-anchor="middle" fill="#fde68a" font-size="16" font-weight="600"
              style="text-shadow: 0 1px 4px rgba(0,0,0,0.35);">
          Protect the Peninsula's Future
        </text>
        <text x="480" y="77" text-anchor="middle" fill="#e2e8f0" font-size="13" font-weight="500">
          Accessed: __QUERY_DATE__ • SNOTEL #943 (DGSW1) Data Date: __OBS_DATE__ • Full Height = 35-Yr Avg
        </text>

        <g clip-path="url(#snowmanClip)">
          <rect x="360" y="120" width="240" height="390" fill="#d1d5db"/>
          <rect id="snowFillRect" x="360" y="505" width="240" height="0" fill="#ffffff"/>
          <path d="M 412,452 Q 445,482 492,486" fill="none" stroke="#94a3b8" stroke-width="2" opacity="0.28" stroke-linecap="round"/>
          <path d="M 526,386 Q 554,414 544,448" fill="none" stroke="#94a3b8" stroke-width="1.8" opacity="0.25" stroke-linecap="round"/>
          <path d="M 429,308 Q 456,334 494,337" fill="none" stroke="#94a3b8" stroke-width="1.8" opacity="0.26" stroke-linecap="round"/>
          <path d="M 516,258 Q 533,279 525,305" fill="none" stroke="#94a3b8" stroke-width="1.6" opacity="0.24" stroke-linecap="round"/>
          <path d="M 446,196 Q 464,212 490,213" fill="none" stroke="#94a3b8" stroke-width="1.5" opacity="0.25" stroke-linecap="round"/>
          <line id="fillLine" x1="360" y1="505" x2="600" y2="505" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
        </g>

        <g fill="none" stroke="#334155" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round">
          <use href="#ballBottom"/>
          <use href="#ballMiddle"/>
          <use href="#ballHead"/>
        </g>

        <g stroke="#5c4033" stroke-width="6" stroke-linecap="round">
          <line x1="414" y1="278" x2="342" y2="232"/>
          <line x1="366" y1="248" x2="352" y2="215" stroke-width="4"/>
          <line x1="546" y1="278" x2="618" y2="232"/>
          <line x1="594" y1="248" x2="608" y2="215" stroke-width="4"/>
        </g>

        <path d="M432,216 Q480,236 528,216 L532,232 Q480,252 428,232 Z" fill="#b91c1c"/>
        <path d="M510,228 L526,292 L502,296 L492,232 Z" fill="#dc2626"/>

        <circle cx="480" cy="268" r="6.5" fill="#1e293b"/>
        <circle cx="480" cy="296" r="6.5" fill="#1e293b"/>
        <circle cx="480" cy="324" r="6.5" fill="#1e293b"/>

        <circle cx="464" cy="164" r="5" fill="#0f172a"/>
        <circle cx="496" cy="164" r="5" fill="#0f172a"/>
        <circle cx="462" cy="193" r="3" fill="#0f172a"/>
        <circle cx="471" cy="199" r="3" fill="#0f172a"/>
        <circle cx="480" cy="201" r="3" fill="#0f172a"/>
        <circle cx="489" cy="199" r="3" fill="#0f172a"/>
        <circle cx="498" cy="193" r="3" fill="#0f172a"/>

        <polygon points="480,174 524,183 480,187" fill="#f97316" stroke="#c2410c" stroke-width="1.2"/>

        <rect x="424" y="128" width="112" height="12" rx="5" fill="#1e293b"/>
        <rect x="444" y="88" width="72" height="42" rx="3" fill="#0f172a"/>
        <rect x="444" y="116" width="72" height="10" fill="#b91c1c"/>

        <g id="gauge" font-size="12" font-weight="600" fill="#ffffff">
          <line x1="295" y1="127" x2="295" y2="505" stroke="#e2e8f0" stroke-width="2" opacity="0.8"/>
          <line x1="286" y1="127" x2="304" y2="127" stroke="#e2e8f0" stroke-width="2"/>
          <text x="278" y="131" text-anchor="end">100%</text>
          <line x1="288" y1="221.5" x2="302" y2="221.5" stroke="#e2e8f0" stroke-width="1.5"/>
          <text x="278" y="225.5" text-anchor="end">75%</text>
          <line x1="286" y1="316" x2="304" y2="316" stroke="#e2e8f0" stroke-width="2"/>
          <text x="278" y="320" text-anchor="end">50%</text>
          <line x1="288" y1="410.5" x2="302" y2="410.5" stroke="#e2e8f0" stroke-width="1.5"/>
          <text x="278" y="414.5" text-anchor="end">25%</text>
          <line x1="286" y1="505" x2="304" y2="505" stroke="#e2e8f0" stroke-width="2"/>
          <text x="278" y="509" text-anchor="end">0%</text>
        </g>

        <g transform="translate(665, 305)">
          <rect x="0" y="0" width="245" height="114" rx="12" fill="rgba(15, 23, 42, 0.80)" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="18" y="26" fill="#94a3b8" font-size="11" font-weight="600">CURRENT SNOWPACK</text>
          <text id="badgePct" x="18" y="58" fill="#ffffff" font-size="30" font-weight="700">__PCT_INT__%</text>
          <text id="badgeSub" x="18" y="80" fill="#7dd3fc" font-size="13" font-weight="500">__CURRENT_SWE__ in. / __AVG_SWE__ in. avg</text>
          <text x="18" y="100" fill="#cbd5e1" font-size="11" font-weight="500">Data Date: __OBS_DATE__</text>
        </g>

        <text x="942" y="544" text-anchor="end" fill="#475569" opacity="0.82"
              font-family="Georgia, 'Brush Script MT', cursive, serif"
              font-size="13" font-style="italic" font-weight="400">
          Created by Oracador
        </text>

        <g id="snowLayer"></g>
      </svg>
    </div>

    <div class="controls">
      <div class="slider-group">
        <label for="pctSlider">
          <span>Snowpack % of 35-Year Average</span>
          <span id="sliderVal">__PCT_INT__%</span>
        </label>
        <input id="pctSlider" type="range" min="0" max="100" step="1" value="__PCT_INT__" />
      </div>
      <div class="preset-row">
        <button id="btnLive" class="primary">Live (__PCT_INT__%)</button>
        <button data-pct="30">30%</button>
        <button data-pct="60">60%</button>
        <button data-pct="100">100%</button>
        <button id="btnSnow">Toggle Snow</button>
      </div>
    </div>
  </div>

<script>
  const FEET_Y = 505;
  const HEAD_TOP_Y = 127;
  const FULL_HEIGHT = FEET_Y - HEAD_TOP_Y;
  const AVG_SWE = __AVG_SWE__;
  const LIVE_PCT = __LIVE_PCT__;

  const snowFillRect = document.getElementById("snowFillRect");
  const fillLine = document.getElementById("fillLine");
  const pctSlider = document.getElementById("pctSlider");
  const sliderVal = document.getElementById("sliderVal");
  const badgePct = document.getElementById("badgePct");
  const badgeSub = document.getElementById("badgeSub");
  const snowLayer = document.getElementById("snowLayer");

  function updateSnowman(pct) {
    const clamped = Math.max(0, Math.min(100, Number(pct)));
    const fillHeight = (clamped / 100) * FULL_HEIGHT;
    const fillY = FEET_Y - fillHeight;
    snowFillRect.setAttribute("y", fillY.toFixed(1));
    snowFillRect.setAttribute("height", fillHeight.toFixed(1));
    fillLine.setAttribute("y1", fillY.toFixed(1));
    fillLine.setAttribute("y2", fillY.toFixed(1));
    sliderVal.textContent = Math.round(clamped) + "%";
    badgePct.textContent = Math.round(clamped) + "%";
    const swe = (clamped / 100) * AVG_SWE;
    badgeSub.textContent = swe.toFixed(2) + " in. / " + AVG_SWE.toFixed(2) + " in. avg";
    pctSlider.value = Math.round(clamped);
  }

  pctSlider.addEventListener("input", (e) => updateSnowman(e.target.value));
  document.getElementById("btnLive").addEventListener("click", () => updateSnowman(LIVE_PCT));
  document.querySelectorAll("button[data-pct]").forEach((btn) => {
    btn.addEventListener("click", () => updateSnowman(btn.getAttribute("data-pct")));
  });

  let snowOn = true;
  function buildSnow() {
    snowLayer.innerHTML = "";
    if (!snowOn) return;
    for (let i = 0; i < 36; i++) {
      const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
      c.setAttribute("cx", (Math.random() * 960).toFixed(1));
      c.setAttribute("cy", (Math.random() * 540).toFixed(1));
      c.setAttribute("r", (1.2 + Math.random() * 2.4).toFixed(1));
      c.setAttribute("fill", "#ffffff");
      c.setAttribute("opacity", (0.35 + Math.random() * 0.5).toFixed(2));
      c.classList.add("snow-flake");
      c.style.animationDuration = (6 + Math.random() * 8).toFixed(1) + "s";
      c.style.animationDelay = (-Math.random() * 10).toFixed(1) + "s";
      snowLayer.appendChild(c);
    }
  }

  document.getElementById("btnSnow").addEventListener("click", () => {
    snowOn = !snowOn;
    buildSnow();
  });

  updateSnowman(LIVE_PCT);
  buildSnow();
</script>
</body>
</html>
"""

html_code = (
    html_template
    .replace("__QUERY_DATE__", query_date_str)
    .replace("__OBS_DATE__", obs_date)
    .replace("__PCT_INT__", f"{pct_of_avg:.0f}")
    .replace("__LIVE_PCT__", f"{pct_of_avg:.2f}")
    .replace("__CURRENT_SWE__", f"{current_swe:.2f}")
    .replace("__AVG_SWE__", f"{avg_35yr:.2f}")
)

components.html(html_code, height=690, scrolling=False)
