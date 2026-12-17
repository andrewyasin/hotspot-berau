#!/usr/bin/env python3
"""Validasi kualitas data. Gagal (exit 1) jika ada pelanggaran, supaya Actions tidak mempublikasikan data rusak."""
import json
import os
import sys

import pandas as pd

from common import CLEAN_DIR, DATA, MART_DIR

errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


d = pd.read_csv(os.path.join(CLEAN_DIR, "hotspot_bmkg.csv"))
m = pd.read_csv(os.path.join(MART_DIR, "harian_kecamatan.csv"))
hist = json.load(open(os.path.join(DATA, "history.json"), encoding="utf-8"))

check(not d.duplicated(["lat", "lon", "tanggal", "waktu", "satelit"]).any(), "duplikat di data bersih")
check(not m.duplicated(["kecamatan", "tanggal"]).any(), "duplikat di mart")
check(m.groupby("kecamatan").tanggal.nunique().nunique() == 1, "panjang tanggal antar-kecamatan berbeda (grid tidak lengkap)")
check(int(m.n_all.sum()) == len(d), "total mart tidak sama dengan jumlah titik bersih")
check(sum(h["total"] for h in hist) == len(d), "total history.json tidak sama dengan jumlah titik bersih")
check((m.n_all >= m.n_viirs).all() and (m.n_viirs >= m.n_noaa20).all(), "urutan n_all >= n_viirs >= n_noaa20 dilanggar")
check(d.lat.between(-1, 4).all() and d.lon.between(115, 120).all(), "koordinat di luar rentang wajar Berau")
check(d.kecamatan.eq(d.kecamatan.str.upper().str.strip()).all(), "nama kecamatan belum seragam")
check(not d.satelit.str.contains("NASA", na=False).any(), "nama satelit masih memuat awalan NASA")
check(d.tanggal.is_monotonic_increasing, "data bersih tidak terurut menurut tanggal")
if d["desa"].notna().any():
    check(d["desa"].notna().mean() > 0.97, "kurang dari 97% titik berada di dalam batas desa peta (periksa berkas batas)")

if errors:
    print("[checks] GAGAL:\n - " + "\n - ".join(errors))
    sys.exit(1)
print(f"[checks] OK: {len(d)} titik, {m.kecamatan.nunique()} kecamatan, {m.tanggal.nunique()} hari")
