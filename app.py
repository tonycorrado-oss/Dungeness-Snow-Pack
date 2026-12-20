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
                parts = ln
