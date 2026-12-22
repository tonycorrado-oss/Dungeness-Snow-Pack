from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Olympic Basin & Dungeness #943 Snowpack — % of 1991–2020 Median", layout="wide")

OLYMPIC_STATIONS = ["943:WA:SNTL", "974:WA:SNTL", "1107:WA:SNTL", "648:WA:SNTL"]
DUNGENESS_ID = "943:WA:SNTL"
FALLBACK_BASIN_PCT = 57.0  # Last confirmed value from NWCC iMap screenshot

now_pt = datetime.now(ZoneInfo("America/Los_Angeles"))
query_date_str = now_pt.strftime("%B %d, %Y")
today_iso = now_pt.strftime("%Y-%m-%d")
start_iso = (now_pt - timedelta(days=3)).strftime("%Y-%m-%d")

@st.cache_data(ttl=1800, show_spinner="Fetching live Olympic Basin & Dungeness #943 SNOTEL data...")
def fetch_snowpack_data():
    triplets = ",".join(OLYMPIC_STATIONS)
    url = (
        "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
        f"?stationTriplets={triplets}&elements=WTEQ&duration=DAILY"
        f"&beginDate={start_iso}&endDate={today_iso}&centralTendencyType=MEDIAN"
    )
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    try:
        r = requests.get(url, headers=headers, timeout=(6, 18))
        r.raise_for_status()
        payload = r.json()

        total_swe = 0.0
        total_med = 0.0
        latest_dt = None
        used = 0

        dung_swe = None
        dung_med = None
        dung_dt = None

        for stn in payload:
            st_id = stn.get("stationTriplet", "")
            for blk in stn.get("data", []):
                if blk.get("stationElement", {}).get("elementCode") != "WTEQ":
                    continue
                for row in reversed(blk.get("values", [])):
                    val = row.get("value")
                    med = row.get("median")
                    if val is not None and med is not None and med > 0:
                        v = float(val)
                        m = float(med)
                        dt = row.get("date", "")[:10]
                        total_swe += v
                        total_med += m
                        if dt and (latest_dt is None or dt > latest_dt):
                            latest_dt = dt
                        used += 1
                        if st_id == DUNGENESS_ID:
                            dung_swe = v
                            dung_med = m
                            dung_dt = dt
                        break

        basin_pct = (total_swe / total_med) * 100.0 if total_med > 0 and used > 0 else None
        dung_pct = (dung_swe / dung_med) * 100.0 if dung_med and dung_med > 0 else None
        return basin_pct, total_swe, total_med, latest_dt, used, dung_pct, dung_swe, dung_med, dung_dt, None
    except Exception as e:
        return None, None, None, None, 0, None, None, None, None, str(e)

if st.button("Refresh Live Data"):
    fetch_snowpack_data.clear()
    st.rerun()

basin_pct, total_swe, total_med, obs_dt, n_stn, dung_pct, dung_swe, dung_med, dung_dt, err = fetch_snowpack_data()

if basin_pct is not None:
    basin_pct = round(basin_pct, 1)
    obs_label = f"{obs_dt} ({n_stn}/4 SNOTEL sites)"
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
    dung_pct_val = None
    dung_label = "Dungeness #943: unavailable"
    dung_js_val = "0"
    show_dung_line = "false"

if err is None:
    st.success(f"Live data loaded ({n_stn}/4 stations) — Olympic Basin: {basin_pct:.0f}% • {dung_label}")
else:
    st.warning(f"USDA NRCS REST API timed out ({err}). Showing fallback {basin_pct:.0f}% for Olympic Basin.")

html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f1f5f9;display:flex;justify-content:center;padding:12px}}
.card{{width:100%;max-width:960px;background:#fff;border-radius:14px;box-shadow:0 8px 24px rgba(15,23,42,.12);overflow:hidden;border:1px solid #e2e8f0}}
svg{{display:block;width:100%;height:auto;background:#1e3a5f}}
.ctrl{{padding:16px 20px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;border-top:1px solid #e2e8f0}}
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
