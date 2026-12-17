#!/usr/bin/env python3
"""
Scraper titik panas BMKG Kaltim -> filter Kabupaten Berau.

Sumber data: https://kaltim.bmkg.go.id/api/koordinat-hotspot
Keluaran:
  data/latest.json            snapshot terbaru (titik panas Berau saat ini, nama sudah diseragamkan)
  data/history/<tanggal>.json arsip mentah per hari. DIGABUNG (bukan ditimpa) dengan arsip yang sudah ada,
                              sehingga titik yang sempat terekam tidak hilang bila API kemudian mengirim daftar lebih pendek.
Setelah itu build.py dijalankan (lewat workflow) untuk membangun ulang history.json, data bersih, dan mart.

Dijalankan berkala oleh GitHub Actions (lihat .github/workflows/scrape.yml).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime

from common import (DATA, HISTORY_DIR, WITA, norm_kecamatan, norm_level,
                    norm_satelit)

try:                       # nama kampung/kelurahan dari batas peta; opsional
    from geo import load_desa
    DESA = load_desa()
except ImportError:
    DESA = None

API_URL = "https://kaltim.bmkg.go.id/api/koordinat-hotspot"
KABUPATEN_TARGET = "BERAU"
LATEST_PATH = os.path.join(DATA, "latest.json")


def fetch_data(source_path=None):
    """Ambil data dari API BMKG. source_path dipakai untuk uji offline."""
    if source_path:
        with open(source_path, "r", encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(
        API_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; hotspot-berau-bot/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def filter_berau(raw):
    return [p for p in raw.get("points", [])
            if str(p.get("kabupaten", "")).strip().upper() == KABUPATEN_TARGET]


def point_key(p):
    return (p.get("lat"), p.get("lon"), p.get("tanggal"), p.get("waktu"), norm_satelit(p.get("satelit")))


def merge_points(old, new):
    """Gabungkan dua daftar titik tanpa duplikat. Titik lama tidak pernah dibuang."""
    seen = {point_key(p): p for p in old}
    for p in new:
        seen.setdefault(point_key(p), p)
    return sorted(seen.values(), key=lambda p: (str(p.get("waktu")), str(p.get("kecamatan")), p.get("lat")))


def display_point(p):
    """Versi seragam untuk dashboard (arsip mentah tetap apa adanya)."""
    q = dict(p)
    q["kecamatan"] = norm_kecamatan(p.get("kecamatan"))
    q["satelit"] = norm_satelit(p.get("satelit"))
    q["levelName"] = norm_level(p)
    q["kabupaten"] = KABUPATEN_TARGET
    return q


def enrich_desa(points):
    """Tambahkan 'desa' (kampung/kelurahan menurut batas peta) dan 'kecamatan_peta' pada titik tampilan."""
    if DESA is None or not points:
        return points
    desa, kec = DESA.assign_with_parent([p["lon"] for p in points], [p["lat"] for p in points])
    for p, d, k in zip(points, desa, kec):
        p["desa"], p["kecamatan_peta"] = d, k
    return points


def main():
    source_path = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(HISTORY_DIR, exist_ok=True)

    raw = fetch_data(source_path)
    berau_points = filter_berau(raw)

    now_wita = datetime.now(WITA)
    tanggal = raw.get("sourceDate")
    if tanggal and len(tanggal) == 8:
        tanggal = f"{tanggal[0:4]}-{tanggal[4:6]}-{tanggal[6:8]}"
    else:
        tanggal = now_wita.strftime("%Y-%m-%d")

    latest_payload = {
        "updatedAt": raw.get("updatedAt"),
        "scrapedAt": now_wita.isoformat(),
        "sourceDate": tanggal,
        "totalKaltim": raw.get("total", len(raw.get("points", []))),
        "totalBerau": len(berau_points),
        "points": enrich_desa([display_point(p) for p in berau_points]),
    }
    with open(LATEST_PATH, "w", encoding="utf-8") as f:
        json.dump(latest_payload, f, ensure_ascii=False, indent=2)

    day_path = os.path.join(HISTORY_DIR, f"{tanggal}.json")
    old = []
    if os.path.exists(day_path):
        with open(day_path, "r", encoding="utf-8") as f:
            old = json.load(f)
    merged = merge_points(old, berau_points)
    with open(day_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    print(f"[OK] {tanggal}: {len(berau_points)} titik dari API, arsip hari ini {len(merged)} titik "
          f"(sebelumnya {len(old)}), se-Kaltim {latest_payload['totalKaltim']}")


if __name__ == "__main__":
    main()
