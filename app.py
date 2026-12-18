import streamlit as st
import streamlit.components.v1 as components
import requests

st.set_page_config(
    page_title="2027 Snow Reservoir Condition — Dungeness River Basin",
    layout="wide"
)

@st.cache_data(ttl=3600)
def fetch_dungeness_snotel():
    """Fetches latest Dungeness SNOTEL (#943) daily SWE CSV from USDA NRCS."""
    url = (
        "https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/customSingleStationReport/"
        "daily/943:WA:SNTL%7Cid=%22%22%7Cname/-7,0/WTEQ::value"
    )
    try:
        r = requests.get(url, headers={"User-Agent": "DungenessSnowApp/1.0"}, timeout=10)
        r.raise_for_status()
        lines = [ln.strip() for ln in r.text.splitlines() if ln.strip() and not ln.startswith("#")]
        # Walk backward to find the most recent non-empty numeric SWE reading
        for ln in reversed(lines[1:]):
            parts = ln.split(",")
            if len(parts) >= 2 and parts[1].strip():
                return parts[0].strip(), float(parts[1].strip())
    except Exception:
        pass
    # Fallback reading if NRCS endpoint is temporarily unreachable
    return "2026-12-07 (fallback)", 0.20

obs_date, current_swe = fetch_dungeness_snotel()
avg_35yr = 1.80  # Mid-December historical baseline (inches SWE)
pct_of_avg = min(100.0, max(0.0, (current_swe / avg_35yr) * 100.0))

st.title("2027 Snow Reservoir Condition for the Dungeness River Basin")
st.caption(
    f"SNOTEL Station #943 (DGSW1) • Reading Date: {obs_date} • "
    f"Current SWE: {current_swe:.2f} in. ({pct_of_avg:.0f}% of {avg_35yr:.2f} in. baseline)"
)

html_code = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>2027 Snow Reservoir Condition</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: #f1f5f9;
    color: #0f172a;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 16px;
  }}
  .card {{
    width: 100%;
    max-width: 980px;
    background: #ffffff;
    border-radius: 16px;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.12);
    overflow: hidden;
    border: 1px solid #e2e8f0;
  }}
  .graphic-wrap {{
    position: relative;
    width: 100%;
    background: #0f172a;
  }}
  svg {{
    display: block;
    width: 100%;
    height: auto;
  }}
  .controls {{
    padding: 18px 24px 22px;
    background: #ffffff;
    display: grid;
    grid-template-columns: 1.5fr 1fr;
    gap: 18px;
    align-items: center;
    border-top: 1px solid #e2e8f0;
  }}
  @media (max-width: 720px) {{
    .controls {{ grid-template-columns: 1fr; }}
  }}
  .slider-group label {{
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 8px;
    color: #1e293b;
  }}
  input[type="range"] {{
    width: 100%;
    accent-color: #0284c7;
    cursor: pointer;
  }}
  .preset-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: flex-end;
  }}
  button {{
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    color: #0f172a;
    padding: 7px 12px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s;
  }}
  button:hover {{
    background: #e0f2fe;
    border-color: #38bdf8;
  }}
  button.primary {{
    background: #0284c7;
    color: #ffffff;
    border-color: #0284c7;
  }}
  button.primary:hover {{
    background: #0369a1;
  }}
  .snow-flake {{
    animation: fall linear infinite;
  }}
  @keyframes fall {{
    from {{ transform: translateY(-20px); }}
    to {{ transform: translateY(580px); }}
  }}
</style>
</head>
<body>
  <div class="card">
    <div class="graphic-wrap">
      <svg id="scene" viewBox="0 0 960 560" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <!-- Sky gradient -->
          <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#1e3a5f"/>
            <stop offset="55%" stop-color="#4a7fa5"/>
            <stop offset="100%" stop-color="#cfe2f3"/>
          </linearGradient>

          <!-- Foreground meadow snow -->
          <linearGradient id="groundGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#dde8f0"/>
            <stop offset="100%" stop-color="#b6cad8"/>
          </linearGradient>

          <!-- Clip path defining the snowman body silhouette from feet (y=505) to head top (y=125) -->
          <clipPath id="snowmanClip">
            <!-- Bottom snowball -->
            <circle cx="480" cy="415" r="90"/>
            <!-- Middle snowball -->
            <circle cx="480" cy="285" r="68"/>
            <!-- Head snowball -->
            <circle cx="480" cy="175" r="48"/>
          </clipPath>
        </defs>

        <!-- Sky -->
        <rect x="0" y="0" width="960" height="560" fill="url(#skyGrad)"/>

        <!-- Subtle winter sun glow -->
        <circle cx="770" cy="105" r="56" fill="#fef3c7" opacity="0.25"/>
        <circle cx="770" cy="105" r="34" fill="#fef9c3" opacity="0.85"/>

        <!-- Distant Olympic Mountains range -->
        <polygon points="0,390 120,250 220,315 350,185 450,275 590,155 710,270 840,195 960,295 960,460 0,460"
                 fill="#334155"/>
        <!-- Snow-capped peaks -->
        <polygon points="120,250 86,290 112,284 128,298 148,284 166,280" fill="#f8fafc"/>
        <polygon points="350,185 298,238 332,228 352,248 378,225 404,234" fill="#f8fafc"/>
        <polygon points="590,155 530,218 564,205 588,232 618,204 652,216" fill="#f8fafc"/>
        <polygon points="840,195 788,244 820,235 840,256 866,232 894,242" fill="#f8fafc"/>

        <!-- Midground forested foothills -->
        <polygon points="0,420 140,350 280,395 440,340 620,390 790,345 960,400 960,490 0,490"
                 fill="#1e3a3a" opacity="0.88"/>

        <!-- Valley floor -->
        <path d="M0,445 Q240,425 480,448 T960,440 L960,560 L0,560 Z" fill="url(#groundGrad)"/>

        <!-- Snowman ground shadow -->
        <ellipse cx="480" cy="508" rx="108" ry="16" fill="#64748b" opacity="0.28"/>

        <!-- Title banner -->
        <text x="480" y="42" text-anchor="middle" fill="#ffffff" font-size="26" font-weight="700"
              style="text-shadow: 0 2px 6px rgba(0,0,0,0.35);">
          2027 Snow Reservoir Condition — Dungeness River Basin
        </text>
        <text x="480" y="68" text-anchor="middle" fill="#e2e8f0" font-size="14" font-weight="500">
          Dungeness SNOTEL #943 (DGSW1) • As of {obs_date} • Full Height = 35-Year Average Snowpack
        </text>

        <!-- Dominant Snowman: 1. Light gray base (represents empty portion of 35-yr avg) -->
        <g clip-path="url(#snowmanClip)">
          <rect x="360" y="120" width="240" height="390" fill="#d1d5db"/>
          <!-- 2. Bright white fill rising from feet (y=505) to head top (y=127) -->
          <rect id="snowFillRect" x="360" y="505" width="240" height="0" fill="#ffffff"/>
          <!-- Subtle fill level line -->
          <line id="fillLine" x1="360" y1="505" x2="600" y2="505" stroke="#0284c7" stroke-width="2.5" stroke-dasharray="6,4"/>
        </g>

        <!-- Crisp Snowman Outline -->
        <g fill="none" stroke="#334155" stroke-width="3.5">
          <circle cx="480" cy="415" r="90"/>
          <circle cx="480" cy="285" r="68"/>
          <circle cx="480" cy="175" r="48"/>
        </g>

        <!-- Twig Arms -->
        <g stroke="#5c4033" stroke-width="6" stroke-linecap="round">
          <line x1="414" y1="278" x2="342" y2="232"/>
          <line x1="366" y1="248" x2="352" y2="215" stroke-width="4"/>
          <line x1="546" y1="278" x2="618" y2="232"/>
          <line x1="594" y1="248" x2="608" y2="215" stroke-width="4"/>
        </g>

        <!-- Scarf -->
        <path d="M432,216 Q480,236 528,216 L532,232 Q480,252 428,232 Z" fill="#b91c1c"/>
        <path d="M510,228 L526,292 L502,296 L492,232 Z" fill="#dc2626"/>

        <!-- Buttons -->
        <circle cx="480" cy="268" r="6.5" fill="#1e293b"/>
        <circle cx="480" cy="296" r="6.5" fill="#1e293b"/>
        <circle cx="480" cy="324" r="6.5" fill="#1e293b"/>

        <!-- Eyes & Smile -->
        <circle cx="464" cy="164" r="5" fill="#0f172a"/>
        <circle cx="496" cy="164" r="5" fill="#0f172a"/>
        <circle cx="462" cy="193" r="3" fill="#0f172a"/>
        <circle cx="471" cy="199" r="3" fill="#0f172a"/>
        <circle cx="480" cy="201" r="3" fill="#0f172a"/>
        <circle cx="489" cy="199" r="3" fill="#0f172a"/>
        <circle cx="498" cy="193" r="3" fill="#0f172a"/>

        <!-- Carrot Nose -->
        <polygon points="480,174 524,183 480,187" fill="#f97316" stroke="#c2410c" stroke-width="1.2"/>

        <!-- Top Hat -->
        <rect x="424" y="128" width="112" height="12" rx="5" fill="#1e293b"/>
        <rect x="444" y="80" width="72" height="50" rx="3" fill="#0f172a"/>
        <rect x="444" y="116" width="72" height="10" fill="#b91c1c"/>

        <!-- Percentage Scale Gauge on the left of the snowman -->
        <g
