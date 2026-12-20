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
          <path id="ballBottom" d="M 480,326 C 503,322 527,329 544,344 C 559,3
