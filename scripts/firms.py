#!/usr/bin/env python3
"""
Arsip NASA FIRMS VIIRS NOAA-20 untuk Berau (lapisan prediksi). Sumber ini sengaja dipisah dari feed BMKG:
FIRMS punya riwayat panjang (musim kemarau tahun-tahun lalu) yang dibutuhkan model, dan NOAA-20 adalah satu-satunya
sensor VIIRS yang hadir utuh di seluruh periode data BMKG (SNPP hilang dan NOAA-21 muncul pada Nov 2026).

  python scripts/firms.py avail                              # cek rentang tanggal tersedia per sumber
  python scripts/firms.py live                               # ambil 5 hari terakhir (NRT)
  python scripts/firms.py backfill SP  2019-01-01 2026-06-30 # arsip standar
  python scripts/firms.py backfill NRT 2026-07-01 2026-11-10 # data near-real-time
Perlu env FIRMS_MAP_KEY (gratis: https://firms.modaps.eosdis.nasa.gov/api/map_key).
"""
import io
import os
import sys
import time
import urllib.request
from datetime import date, timedelta

import pandas as pd

from common import RAW_FIRMS
from geo import Boundary

BASE = "https://firms.modaps.eosdis.nasa.gov/api"
SOURCES = {"SP": "VIIRS_NOAA20_SP", "NRT": "VIIRS_NOAA20_NRT"}
KEEP = ["latitude", "longitude", "acq_date", "acq_time", "confidence", "frp", "daynight"]
OUT_DIR = os.path.join(RAW_FIRMS, "NOAA20")


def _get(url, tries=4):
    last = ""
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # jaringan/HTTP
            last = repr(e)
            time.sleep(5 * (i + 1))
    raise RuntimeError("FIRMS gagal setelah retry") from None


def fetch(kind, days, start=None):
    key = os.environ["FIRMS_MAP_KEY"]
    x0, y0, x1, y1 = Boundary().bbox()
    area = f"{x0:.3f},{y0:.3f},{x1:.3f},{y1:.3f}"
    url = f"{BASE}/area/csv/{key}/{SOURCES[kind]}/{area}/{days}" + (f"/{start}" if start else "")
    text = _get(url)
    if not text.startswith("latitude"):
        raise RuntimeError("Respons FIRMS tidak dikenali")
    return pd.read_csv(io.StringIO(text), dtype={"acq_time": str})


def save(df):
    """Simpan per tahun, gabung dengan isi lama, tanpa duplikat. Mengembalikan jumlah baris baru."""
    if df.empty:
        return 0
    df = df[KEEP].copy()
    pd.to_datetime(df["acq_date"],format="%Y-%m-%d",errors="raise")
    if not (df.acq_date.str.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",na=False).all() and df.latitude.between(-90,90).all() and df.longitude.between(-180,180).all()):
        raise ValueError("Data FIRMS tidak valid")
    df["acq_time"] = df["acq_time"].astype(str).str.zfill(4)
    os.makedirs(OUT_DIR, exist_ok=True)
    added = 0
    df["tahun"] = df["acq_date"].str[:4]
    for yr, g in df.groupby("tahun"):
        p = os.path.join(OUT_DIR, f"{yr}.csv")
        g = g.drop(columns="tahun")
        before = 0
        if os.path.exists(p):
            old = pd.read_csv(p, dtype={"acq_time": str})
            before = len(old)
            g = pd.concat([old, g], ignore_index=True)
        g = g.drop_duplicates(["latitude", "longitude", "acq_date", "acq_time"])
        g = g.sort_values(["acq_date", "acq_time", "latitude"])
        g.to_csv(p, index=False)
        added += len(g) - before
    return added


def backfill(kind, start, end):
    d, end = date.fromisoformat(start), date.fromisoformat(end)
    total = 0
    while d <= end:
        total += save(fetch(kind, min(5,(end-d).days+1), d.isoformat()))
        if d.day <= 5:
            print(f"  {kind} {d} ... baris baru kumulatif: {total}", flush=True)
        d += timedelta(days=5)
        time.sleep(1)
    print(f"[firms] backfill {kind} selesai, {total} baris baru")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "live":
        n = save(fetch("NRT", 5))
        print(f"[firms] live: {n} baris baru")
    elif cmd == "backfill" and len(argv) == 5:
        backfill(argv[2].upper(), argv[3], argv[4])
    elif cmd == "avail":
        for k, s in SOURCES.items():
            print(s)
            print(_get(f"{BASE}/data_availability/csv/{os.environ['FIRMS_MAP_KEY']}/{s}"))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv)
