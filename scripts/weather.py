#!/usr/bin/env python3
"""
Cuaca harian per kecamatan dari Open-Meteo (gratis, tanpa API key; wajib atribusi: https://open-meteo.com).
Satu titik per kecamatan (representative point di dalam poligon), jadi ini pendekatan kasar.
Arsip tertunda beberapa hari, sehingga hari terbaru disambung dari endpoint prakiraan (past_days).
"""
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta  # noqa: F401

import pandas as pd

from common import RAW_WEATHER, START_DATE, today_wita
from geo import Boundary

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
FORECAST = "https://api.open-meteo.com/v1/forecast"
VARS = "precipitation_sum,temperature_2m_mean,wind_speed_10m_max,et0_fao_evapotranspiration"
RENAME = {"time": "tanggal", "precipitation_sum": "rain", "temperature_2m_mean": "temp",
          "wind_speed_10m_max": "wind", "et0_fao_evapotranspiration": "et0"}


def get(url, **params):
    q = urllib.parse.urlencode(dict(daily=VARS, timezone="Asia/Makassar", **params))
    last = ""
    for i in range(5):
        try:
            with urllib.request.urlopen(f"{url}?{q}", timeout=60) as r:
                js = json.loads(r.read().decode("utf-8"))
            df = pd.DataFrame(js["daily"]).rename(columns=RENAME)
            df["tanggal"] = pd.to_datetime(df["tanggal"])
            if df.empty or df.tanggal.duplicated().any() or df[list(RENAME.values())].isna().any().any() or (df.rain<0).any():
                raise ValueError("Cuaca tidak lengkap")
            return df
        except Exception as e:
            last = repr(e)
            time.sleep(15 * (i + 1))   # batas laju Open-Meteo: tunggu lalu coba lagi
    raise RuntimeError(f"Open-Meteo gagal: {last}")


def main():
    anchors = Boundary().anchors()
    old = pd.read_csv(RAW_WEATHER, parse_dates=["tanggal"]) if os.path.exists(RAW_WEATHER) else pd.DataFrame()
    today = today_wita()
    cut = today - timedelta(days=7)
    start = (old["tanggal"].max() - pd.Timedelta(days=10)).date() if len(old) else date.fromisoformat(START_DATE)
    parts = []
    for name, (lat, lon) in anchors.items():
        a = get(ARCHIVE, latitude=lat, longitude=lon, start_date=start.isoformat(), end_date=cut.isoformat())
        f = get(FORECAST, latitude=lat, longitude=lon, past_days=10, forecast_days=1)
        f = f[(f["tanggal"] > pd.Timestamp(cut)) & (f["tanggal"] < pd.Timestamp(today))]
        d = pd.concat([a, f], ignore_index=True)
        d["kecamatan"] = name
        parts.append(d)
        time.sleep(1)
    out = pd.concat([old] + parts, ignore_index=True)
    out = out.drop_duplicates(["kecamatan", "tanggal"], keep="last").sort_values(["kecamatan", "tanggal"])
    os.makedirs(os.path.dirname(RAW_WEATHER), exist_ok=True)
    out.to_csv(RAW_WEATHER, index=False)
    print(f"[weather] {len(out)} baris, s.d. {out['tanggal'].max().date()}")


if __name__ == "__main__":
    main()
