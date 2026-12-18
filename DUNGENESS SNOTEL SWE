import streamlit as st
import streamlit.components.v1 as components
import requests
from datetime import datetime

st.set_page_config(page_title="2027 Snow Reservoir Condition", layout="wide")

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
        lines = [ln for ln in r.text.splitlines() if ln and not ln.startswith("#")]
        if len(lines) >= 2:
            latest_date, latest_swe = lines[-1].split(",")[:2]
            return latest_date.strip(), float(latest_swe)
    except Exception:
        pass
    # Fallback to latest known NOAA/NRCS reading (12/07/2026)
    return "2026-12-07", 0.20

obs_date, current_swe = fetch_dungeness_snotel()
avg_30yr = 1.80  # 1991-2020 30-yr mid-Dec average (NOAA/NRCS)
pct_of_avg = min(100.0, max(0.0, (current_swe / avg_30yr) * 100))

st.title("2027 Snow Reservoir Condition for the Dungeness River Basin")
st.caption(
    f"SNOTEL Station #943 (DGSW1) • Reading Date: {obs_date} • "
    f"SWE: {current_swe:.2f} in. ({pct_of_avg:.0f}% of 30-yr avg {avg_30yr:.2f} in.)"
)

# Load your exported index.html and inject live values
with open("index.html", "r", encoding="utf-8") as f:
    html_code = f.read()

html_code = html_code.replace("0.20", f"{current_swe:.2f}")
components.html(html_code, height=820, scrolling=True)
