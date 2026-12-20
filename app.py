import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="2027 Snow Reservoir Condition — Dungeness River Basin",
    layout="wide"
)

CACHE_FILE = Path(__file__).parent / "snotel_cache.json"
MAX_CACHE_AGE = timedelta(days=1)

now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=21)).strftime("%Y-%m-%d")

def save_cache(obs_date: str, swe: float, source: str):
    payload = {
        "obs_date": obs_date,
        "swe": swe,
        "source": source,
        "fetched_at": now_pt.isoformat(),
    }
    try:
        CACHE_FILE.write_text(json.dumps(payload), encoding="utf-8")
    except Exception:
        pass

def load_fresh_cache():
    """Returns cached reading if it is not more than 1 day old."""
    try:
        if not CACHE_FILE.exists():
            return None
        payload = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        fetched_at = datetime.fromisoformat(payload["fetched_at"])
        if now_pt - fetched_at <= MAX_CACHE_AGE:
            return (
                payload["obs_date"],
                float(payload["swe"]),
                payload.get("source", "cache"),
                fetched_at.strftime("%b %d, %I:%M %p PT"),
            )
    except Exception:
        return None
    return None

def fetch_dungeness_snotel_live():
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json,text/csv,text/plain,*/*",
    }
    errors = []

    rest_url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets=943:WA:SNTL&elements=WTEQ&duration=DAILY"
        f"&beginDate={start_iso}&endDate={today_iso}"
    )
    for attempt in range(2):
        try:
            r = requests.get(rest_url, headers=headers, timeout=(6, 15))
            if r.status_code != 200:
                errors.append(f"REST HTTP {r.status_code}")
                break
            payload = r.json()
            if payload and isinstance(payload, list):
                data_blocks = payload[0].get("data", [])
                if data_blocks:
                    for row in reversed(data_blocks[0].get("values", [])):
                        val = row.get("value")
                        dt = row.get("date")
                        if val is not None and dt:
                            return dt[:10], float(val), "AWDB REST API", None
            errors.append("REST returned 200 but no recent WTEQ values.")
            break
        except Exception as exc:
            if attempt == 0:
                time.sleep(1)
                continue
            errors.append(f"REST error: {exc}")

    csv_url = (
        "https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/"
        "customSingleStationReport/daily/943:WA:SNTL%7Cid=%22%22%7Cname/-21,0/WTEQ::value"
    )
    try:
        r = requests.get(csv_url, headers=headers, timeout=(6, 15))
        if r.status_code != 200:
            errors.append(f"CSV HTTP {r.status_code}")
        else:
            lines = [ln.strip() for ln in r.text.splitlines() if ln.strip() and not ln.startswith("#")]
            for ln in reversed(lines[1:]):
                parts = ln.split(",")
                if len(parts) >= 2 and parts[1].strip():
                    return parts[0].strip(), float(parts[1].strip()), "NRCS CSV", None
            errors.append("CSV returned 200 but no numeric rows.")
    except Exception as exc:
        errors.append(f"CSV error: {exc}")

    return None, None, None, " | ".join(errors)

obs_date, current_swe, source_name, fetch_err = fetch_dungeness_snotel_live()

if not fetch_err and current_swe is not None:
    save_cache(obs_date, current_swe, source_name)
    st.success(f"Live data loaded via {source_name} — Data Date: {obs_date}")
else:
    cached = load_fresh_cache()
    if cached:
        obs_date, current_swe, c_src, c_time = cached
        st.warning(
            f"NRCS servers timed out ({fetch_err}). "
            f"Using cached {c_src} reading from {c_time} (Data Date: {obs_date})."
        )
        obs_date = f"{obs_date} (cached)"
    else:
        st.error(
            f"Could not reach live USDA NRCS servers ({fetch_err}) "
            "and no cached reading ≤ 1 day old is available."
        )
        obs_date = f"Unavailable ({today_iso})"
        current_swe = 0.0

avg_35yr = 1.80
pct_of_avg = min(100.0, max(0.0, (current_swe / avg_35yr) * 100.0))

st.title("2027 Snow Reservoir Condition for the Dungeness River Basin")
st.subheader("Protect the Peninsula's Future / LWV Water committee")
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
  .graphic-wrap { position: relative; width: 100%; background: #0f172a; }
  svg { display: block; width: 100%; height: auto; }
  .controls {
    padding: 18px 24px 22px;
    background: #ffffff;
    display: grid;
    grid-template-columns: 1.5fr 1fr;
    gap: 18px;
    align-items: center;
    border-top: 1px solid #e2e8f0;
  }
  @media (max-width: 720px) { .controls { grid-template-columns: 1fr; } }
  .slider-group label {
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 8px;
    color: #1e293b;
  }
  input[type="range"] { width: 100%; accent-color: #0284c7; cursor: pointer; }
  .preset-row { display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end; }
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
  button:hover { background: #e0f2fe; border-color: #38bdf8; }
  button.primary { background: #0284c7; color: #ffffff; border-color: #0284c7; }
  button.primary:hover { background: #0369a1; }
  .snow-flake { animation: fall linear infinite; }
  @keyframes fall { from { transform: translateY(-20px); } to { transform: translateY(580px); } }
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

          <!-- Hand-rolled, bumpy snowball paths -->
          <path id="ballBottom" d="M 480,326 C 503,322 527,329 544,344 C 559,357 568,376 572,398 C 577,424 574,451 560,472 C 546,492 524,503 498,505 C 483,506 468,505 452,503 C 425,499 404,486 392,464 C 381,443 380,418 386,392 C 392,368 407,347 427,336 C 443,327 461,328 480,326 Z"/>
          <path id="ballMiddle" d="M 480,220 C 499,217 518,224 531,237 C 543,249 550,268 549,289 C 548,308 539,327 524,339 C 510,349 494,352 476,351 C 457,350 439,344 426,331 C 414,319 408,299 411,278 C 414,257 424,239 440,229 C 452,221 466,222 480,220 Z"/>
          <path id="ballHead" d="M 480,129 C 495,127 511,134 520,147 C 529,159 531,176 526,192 C 521,206 510,217 495,221 C 483,224 470,224 457,219 C 442,213 432,199 430,183 C 428,166 435,149 447,139 C 456,131 468,131 480,129 Z"/>

          <!-- Individual clips so each solid ball occludes the one behind it -->
          <clipPath id="clipBottom"><use href="#ballBottom"/></clipPath>
          <clipPath id="clipMiddle"><use href="#ballMiddle"/></clipPath>
          <clipPath id="clipHead"><use href="#ballHead"/></clipPath>
        </defs>

        <!-- Sky & Sun -->
        <rect x="0" y="0" width="960" height="560" fill="url(#skyGrad)"/>
        <circle cx="770" cy="105" r="56" fill="#fef3c7" opacity="0.25"/>
        <circle cx="770" cy="105" r="34" fill="#fef9c3" opacity="0.85"/>

        <!-- Olympic Mountains -->
        <polygon points="0,390 120,250 220,315 350,185 450,275 590,155 710,270 840,195 960,295 960,460 0,460" fill="#334155"/>
        <polygon points="120,250 86,290 112,284 128,298 148,284 166,280" fill="#f8fafc"/>
        <polygon points="350,185 298,238 332,228 352,248 378,225 404,234" fill="#f8fafc"/>
        <polygon points="590,155 530,218 564,205 588,232 618,204 652,216" fill="#f8fafc"/>
        <polygon points="840,195 788,244 820,235 840,256 866,232 894,242" fill="#f8fafc"/>

        <!-- Foothills & Valley Floor -->
        <polygon points="0,420 140,350 280,395 440,340 620,390 790,345 960,400 960,490 0,490" fill="#1e3a3a" opacity="0.88"/>
        <path d="M0,445 Q240,425 480,448 T960,440 L960,560 L0,560 Z" fill="url(#groundGrad)"/>
        <ellipse cx="480" cy="508" rx="108" ry="16" fill="#64748b" opacity="0.28"/>

        <!-- Title & Dates -->
        <text x="480" y="34" text-anchor="middle" fill="#ffffff" font-size="24" font-weight="700" style="text-shadow: 0 2px 6px rgba(0,0,0,0.35);">2027 Snow Reservoir Condition — Dungeness River Basin</text>
        <text x="480" y="57" text-anchor="middle" fill="#fde68a" font-size="16" font-weight="600" style="text-shadow: 0 1px 4px rgba(0,0,0,0.35);">Protect the Peninsula's Future / LWV Water committee</text>
        <text x="480" y="77" text-anchor="middle" fill="#e2e8f0" font-size="13" font-weight="500">Accessed: __QUERY_DATE__ • SNOTEL #943 (DGSW1) Data Date: __OBS_DATE__ • Full Height = 35-Yr Avg</text>

        <!-- LAYER 1: Bottom Snowball (Solid, opaque, occludes background) -->
        <use href="#ballBottom" fill="#d1d5db"/>
        <g clip-path="url(#clipBottom)">
          <rect id="snowFillBottom" x="360" y="505" width="240" height="0" fill="#ffffff"/>
          <path d="M 406,446 Q 438,478 488,486" fill="none" stroke="#94a3b8" stroke-width="2.5" opacity="0.35" stroke-linecap="round"/>
          <path d="M 530,382 Q 558,412 544,454" fill="none" stroke="#94a3b8" stroke-width="2.2" opacity="0.32" stroke-linecap="round"/>
          <line id="fillLineBottom" x1="360" y1="505" x2="600" y2="505" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
        </g>
        <use href="#ballBottom" fill="none" stroke="#334155" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>

        <!-- LAYER 2: Middle Snowball (Solid, opaque, cleanly covers top of bottom ball) -->
        <use href="#ballMiddle" fill="#d1d5db"/>
        <g clip-path="url(#clipMiddle)">
          <rect id="snowFillMiddle" x="360" y="505" width="240" height="0" fill="#ffffff"/>
          <path d="M 424,304 Q 454,332 496,336" fill="none" stroke="#94a3b8" stroke-width="2.2" opacity="0.34" stroke-linecap="round"/>
          <path d="M 518,252 Q 536,278 524,309" fill="none" stroke="#94a3b8" stroke-width="2" opacity="0.30" stroke-linecap="round"/>
          <line id="fillLineMiddle" x1="360" y1="505" x2="600" y2="505" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
        </g>
        <use href="#ballMiddle" fill="none" stroke="#334155" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>

        <!-- Twig Arms & Buttons -->
        <g stroke="#5c4033" stroke-width="6" stroke-linecap="round">
          <line x1="414" y1="278" x2="342" y2="232"/>
          <line x1="366" y1="248" x2="352" y2="215" stroke-width="4"/>
          <line x1="546" y1="278" x2="618" y2="232"/>
          <line x1="594" y1="248" x2="608" y2="215" stroke-width="4"/>
        </g>
        <circle cx="480" cy="268" r="6.5" fill="#1e293b"/>
        <circle cx="480" cy="296" r="6.5" fill="#1e293b"/>
        <circle cx="480" cy="324" r="6.5" fill="#1e293b"/>

        <!-- LAYER 3: Head Snowball (Solid, opaque, cleanly covers top of middle ball) -->
        <use href="#ballHead" fill="#d1d5db"/>
        <g clip-path="url(#clipHead)">
          <rect id="snowFillHead" x="360" y="505" width="240" height="0" fill="#ffffff"/>
          <path d="M 442,192 Q 464,212 494,214" fill="none" stroke="#94a3b8" stroke-width="1.8" opacity="0.32" stroke-linecap="round"/>
          <line id="fillLineHead" x1="360" y1="505" x2="600" y2="505" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
        </g>
        <use href="#ballHead" fill="none" stroke="#334155" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>

        <!-- Scarf (sits neatly across neck seam) -->
        <path d="M432,216 Q480,236 528,216 L532,232 Q480,252 428,232 Z" fill="#b91c1c"/>
        <path d="M510,228 L526,292 L502,296 L492,232 Z" fill="#dc2626"/>

        <!-- Eyes, Smile, Carrot Nose & Top Hat -->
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

        <!-- Percentage Scale Gauge -->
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

        <!-- Readout Badge -->
        <g transform="translate(665, 305)">
          <rect x="0" y="0" width="245" height="114" rx="12" fill="rgba(15, 23, 42, 0.80)" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="18" y="26" fill="#94a3b8" font-size="11" font-weight="600">CURRENT SNOWPACK</text>
          <text id="badgePct" x="18" y="58" fill="#ffffff" font-size="30" font-weight="700">__PCT_INT__%</text>
          <text id="badgeSub" x="18" y="80" fill="#7dd3fc" font-size="13" font-weight="500">__CURRENT_SWE__ in. / __AVG_SWE__ in. avg</text>
          <text x="18" y="100" fill="#cbd5e1" font-size="11" font-weight="500">Data Date: __OBS_DATE__</text>
        </g>

        <text x="942" y="544" text-anchor="end" fill="#475569" opacity="0.82" font-family="Georgia, 'Brush Script MT', cursive, serif" font-size="13" font-style="italic" font-weight="400">Created by Oracador — PPF / LWV Water committee</text>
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

  const fillRects = [
    document.getElementById("snowFillBottom"),
    document.getElementById("snowFillMiddle"),
    document.getElementById("snowFillHead"),
  ];
  const fillLines = [
    document.getElementById("fillLineBottom"),
    document.getElementById("fillLineMiddle"),
    document.getElementById("fillLineHead"),
  ];
  const pctSlider = document.getElementById("pctSlider");
  const sliderVal = document.getElementById("sliderVal");
  const badgePct = document.getElementById("badgePct");
  const badgeSub = document.getElementById("badgeSub");
  const snowLayer = document.getElementById("snowLayer");
  const btnLive = document.getElementById("btnLive");
  const btnSnow = document.getElementById("btnSnow");

  let snowEnabled = true;

  function renderSnowflakes() {
    snowLayer.innerHTML = "";
    if (!snowEnabled) return;
    const ns = "http://www.w3.org/2000/svg";
    for (let i = 0; i < 42; i++) {
      const c = document.createElementNS(ns, "circle");
      const r = (Math.random() * 2.5 + 1.2).toFixed(1);
      const cx = (Math.random() * 960).toFixed(1);
      const dur = (Math.random() * 6 + 6).toFixed(1);
      const delay = (-Math.random() * 12).toFixed(1);
      c.setAttribute("cx", cx);
      c.setAttribute("cy", "-10");
      c.setAttribute("r", r);
      c.setAttribute("fill", "#ffffff");
      c.setAttribute("opacity", (Math.random() * 0.55 + 0.35).toFixed(2));
      c.classList.add("snow-flake");
      c.style.animationDuration = dur + "s";
      c.style.animationDelay = delay + "s";
      snowLayer.appendChild(c);
    }
  }

  function updateDisplay(pct) {
    const clamped = Math.max(0, Math.min(100, pct));
    const fillH = (clamped / 100) * FULL_HEIGHT;
    const fillY = FEET_Y - fillH;

    fillRects.forEach((rect) => {
      rect.setAttribute("y", fillY.toFixed(1));
      rect.setAttribute("height", fillH.toFixed(1));
    });
    fillLines.forEach((line) => {
      line.setAttribute("y1", fillY.toFixed(1));
      line.setAttribute("y2", fillY.toFixed(1));
    });

    const sweVal = (clamped / 100) * AVG_SWE;
    const pctRound = Math.round(clamped);
    pctSlider.value = pctRound;
    sliderVal.textContent = pctRound + "%";
    badgePct.textContent = pctRound + "%";
    badgeSub.textContent = sweVal.toFixed(2) + " in. / " + AVG_SWE.toFixed(2) + " in. avg";
  }

  pctSlider.addEventListener("input", (e) => {
    updateDisplay(parseFloat(e.target.value));
  });

  btnLive.addEventListener("click", () => updateDisplay(LIVE_PCT));

  document.querySelectorAll("button[data-pct]").forEach((btn) => {
    btn.addEventListener("click", () => updateDisplay(parseFloat(btn.dataset.pct)));
  });

  btnSnow.addEventListener("click", () => {
    snowEnabled = !snowEnabled;
    renderSnowflakes();
  });

  updateDisplay(LIVE_PCT);
  renderSnowflakes();
</script>
</body>
</html>
"""

html_output = (
    html_template
    .replace("__QUERY_DATE__", query_date_str)
    .replace("__OBS_DATE__", obs_date)
    .replace("__PCT_INT__", f"{pct_of_avg:.0f}")
    .replace("__CURRENT_SWE__", f"{current_swe:.2f}")
    .replace("__AVG_SWE__", f"{avg_35yr:.2f}")
    .replace("__LIVE_PCT__", f"{pct_of_avg:.2f}")
)

components.html(html_output, height=700,
