import time
import requests
import streamlit as st
import streamlit.components.v1 as components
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
start_iso = (now_pt - timedelta(days=21)).strftime("%Y-%m-%d")

col_btn, col_status = st.columns([1, 4])
with col_btn:
    if st.button("Refresh SNOTEL Data", type="primary"):
        st.rerun()

def fetch_dungeness_snotel_live():
    """Fetches live Dungeness SNOTEL (#943) daily SWE with retry and explicit error reporting."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json,text/csv,text/plain,*/*",
    }
    errors = []

    # 1. Primary: USDA NRCS AWDB REST API (with one retry)
    rest_url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets=943:WA:SNTL&elements=WTEQ&duration=DAILY"
        f"&beginDate={start_iso}&endDate={today_iso}"
    )
    for attempt in range(2):
        try:
            r = requests.get(rest_url, headers=headers, timeout=(6, 15))
            if r.status_code != 200:
                errors.append(f"REST HTTP {r.status_code}: {r.text[:120]}")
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

    # 2. Secondary: USDA NRCS reportGenerator CSV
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
  .
