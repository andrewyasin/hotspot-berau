"""Konstanta, path, dan fungsi normalisasi yang dipakai semua skrip."""
import os
import re
from datetime import datetime, timezone, timedelta

WITA = timezone(timedelta(hours=8))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
HISTORY_DIR = os.path.join(DATA, "history")          # arsip mentah BMKG per hari (JSON)
CLEAN_DIR = os.path.join(DATA, "clean")
MART_DIR = os.path.join(DATA, "mart")
RAW_FIRMS = os.path.join(DATA, "raw", "firms")        # arsip FIRMS NOAA-20 per tahun (CSV)
RAW_WEATHER = os.path.join(DATA, "raw", "weather.csv")
BOUNDARY = os.path.join(DATA, "boundary", "kecamatan_berau.geojson")
DESA_BOUNDARY = os.path.join(DATA, "boundary", "desa_berau.geojson")
KAB_BOUNDARY = os.path.join(DATA, "boundary", "kabupaten_berau.geojson")
MODEL_DIR = os.path.join(ROOT, "models")
MODEL_OUT = os.path.join(DATA, "model")               # metrik/evaluasi untuk dashboard

START_DATE = "2019-01-01"   # awal riwayat FIRMS untuk pemodelan

# Instrumen: VIIRS 375 m vs MODIS 1 km tidak sebanding jumlahnya.
VIIRS = {"SNPP", "NOAA20", "NOAA21"}
MODIS = {"AQUA", "TERRA", "MODIS"}


def norm_kecamatan(x):
    """'Pulau Derawan ' -> 'PULAU DERAWAN'."""
    return re.sub(r"\s+", " ", str(x or "").strip()).upper() or "TIDAK DIKETAHUI"


def norm_satelit(x):
    """'NASA-SNPP' -> 'SNPP'. Awalan NASA- hanya menandai sumber, bukan sensor lain."""
    s = re.sub(r"[\s_]+", "", str(x or "").strip().upper())
    s = s.replace("NASA-", "").replace("NASA", "")
    s = s.replace("-", "")
    return s or "TIDAK DIKETAHUI"


def instrumen(sat):
    if sat in VIIRS:
        return "VIIRS"
    if sat in MODIS:
        return "MODIS"
    return "LAIN"


def norm_level(p):
    lvl = str(p.get("levelName") or p.get("level") or "").strip().capitalize()
    return lvl if lvl in ("Rendah", "Sedang", "Tinggi") else "Tidak diketahui"


def today_wita():
    """Tanggal hari ini menurut WITA (server Actions berjalan di UTC)."""
    return datetime.now(WITA).date()
