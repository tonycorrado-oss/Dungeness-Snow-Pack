import streamlit as st
import streamlit.components.v1 as components
import requests
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="2027 Snow Reservoir Condition — Dungeness River Basin",
    layout="wide"
)

now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
query_key = now_pt.strftime("%Y-%m-%d")

# Manual refresh button to clear cache and force a fresh USDA NRCS query
col_btn, col_status = st.columns([1, 4])
with col_btn:
    if st.button("Refresh SNOTEL Data", type="primary"):
        st.cache_data.clear()
        st.rerun()

@st.cache_data(ttl=600, show_spinner="Fetching live Dungeness SNOTEL #943 data...")
def fetch_dungeness_snotel(date_key: str):
    """Fetches latest Dungeness SNOTEL (#943) daily SWE CSV from USDA NRCS."""
    url = (
        "https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/"
        "customSingleStationReport/daily/943:WA:SNTL|id=%22%22|name/-30,0/WTEQ::value"
    )
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; DungenessSnowApp/1.0)",
        "Accept": "text/csv,text/plain,*/*",
    }
    try:
        r = requests.get(url, headers=headers, timeout=25)
        r.raise_for_status()
        lines = [ln.strip() for ln in r.text.splitlines() if ln.strip() and not ln.startswith("#")]
        for ln in reversed(lines[1:]):
            parts = ln.split(",")
            if len(parts) >= 2 and parts[1].strip():
                return parts[0].strip(), float(parts[1].strip()), None
        return None, None, "NRCS returned CSV with no numeric SWE values in the last 30 days."
    except Exception as exc:
        return None, None, str(exc)

obs_date, current_swe, fetch_err = fetch_dungeness_snotel(query_key)

with col_status:
    if fetch_err:
        st.error(f"Live NRCS fetch failed: {fetch_err} — showing fallback value.")
        obs_date = "2026-12-07 (fallback)"
        current_swe = 0.20
    else:
        st.success(f"Live reading loaded from USDA NRCS (Data Date: {obs_date})")

avg_35yr = 1.80
pct_of_avg = min(100.0, max(0.0, (current_swe / avg_35yr) * 100.0))
