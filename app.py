import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="2027 Snow Reservoir Condition — Dungeness River Basin", layout="wide")

CACHE_FILE = Path(__file__).parent / "snotel_cache.json"
MAX_CACHE_AGE = timedelta(days=1)
now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=14)).strftime("%Y-%m-%d")

if st.button("Refresh Live Data"):
    if CACHE_FILE.exists():
        try:
            CACHE_FILE.unlink()
        except Exception:
            pass
    st.rerun()

def save_cache(obs_date, swe, snow_depth, source):
    try:
        CACHE_FILE.write_text(json.dumps({
            "obs_date": obs_date, "swe": swe, "snow_depth": snow_depth,
            "source": source, "fetched_at": now_pt.isoformat()
        }), encoding="utf-8")
    except Exception:
        pass

def load_fresh_cache():
    try:
        if not CACHE_FILE.exists():
            return None
        p = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        ft = datetime.fromisoformat(p["fetched_at"])
        if now_pt - ft <= MAX_CACHE_AGE:
            return (
                p["obs_date"], float(p["swe"]),
                float(p["snow_depth"]) if p.get("snow_depth") is not None else None,
                p.get("source", "cache"), ft.strftime("%b %d, %I:%M %p PT")
            )
    except Exception:
        return None
    return None

def fetch_nwrfc(headers):
    url = "https://www.nwrfc.noaa.gov/snow/snowplot.cgi?DGSW1"
    r = requests.get(url, headers=headers, timeout=(6, 15))
    r.raise_for_status()
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))
    swe, depth, obs_dt = None, None, today_iso
    matches = re.findall(r"(\d{4}-\d{2}-\d{2})\s+\d{2}:\d{2}\s+(-?\d+\.\d+)", text)
    for dt, val in reversed(matches):
        v = float(val)
        if v >= 0 and v != 9999:
            obs_dt, swe = dt, v
            break
    dm = re.search(r"Snow\s*Depth[^0-9\-]*(-?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if dm and float(dm.group(1)) >= 0 and float(dm.group(1)) != 9999:
        depth = float(dm.group(1))
    if swe is None:
        m = re.search(r"SWE[^0-9\-]*(-?\d+\.\d+)", text, re.IGNORECASE)
        if m and float(m.group(1)) >= 0:
            swe = float(m.group(1))
    if swe is not None:
        return obs_dt, swe, depth, "NOAA NWRFC (DGSW1)", None
    raise ValueError("No valid SWE row found on NWRFC page")

def fetch_snotel():
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36", "Accept": "application/json,text/csv,text/html,*/*"}
    errs = []
    # 1. USDA NRCS AWDB REST API — HOURLY (WTEQ + SNWD)
    rest_url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets=943:WA:SNTL&elements=WTEQ,SNWD&duration=HOURLY"
        f"&beginDate={start_iso}&endDate={today_iso}"
    )
    for attempt in range(2):
        try:
            r = requests.get(rest_url, headers=headers, timeout=(6, 15))
            if r.status_code != 200:
                errs.append(f"REST HTTP {r.status_code}")
                break
            payload = r.json()
            swe_val, depth_val, obs_dt = None, None, None
            if payload and isinstance(payload, list):
                for blk in payload[0].get("data", []):
                    el = blk.get("stationElement", {}).get("elementCode", "")
                    for row in reversed(blk.get("values", [])):
                        if row.get("value") is not None and row.get("date"):
                            if el == "WTEQ" and swe_val is None:
                                swe_val, obs_dt = float(row["value"]), row["date"][:16].replace("T", " ")
                            elif el == "SNWD" and depth_val is None:
                                depth_val = float(row["value"])
                                if not obs_dt:
                                    obs_dt = row["date"][:16].replace("T", " ")
                            break
            if swe_val is not None:
                return obs_dt, swe_val, depth_val, "AWDB Hourly REST API", None
            break
        except Exception as e:
            if attempt == 0:
                time.sleep(1)
