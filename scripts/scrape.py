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
    from polygon import Villages
    DESA = Villages()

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
    import time
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (OSError, ValueError) as e:
            print("BMKG", attempt+1, type(e).__name__)
            if attempt==3:
                raise
            time.sleep(3 * 2**attempt)

def validate(raw,now):
    import re
    points = raw.get("points")
    if raw.get("ok") is False or not isinstance(points,list) or raw.get("total",len(points))!=len(points):
        raise ValueError("Respons BMKG tidak lengkap")
    day = datetime.fromisoformat(str(raw["sourceDate"])).date()
    if day>now.date() or any(not str(p.get("kabupaten") or "").strip() for p in points):
        raise ValueError("Tanggal atau kabupaten tidak valid")
    if (now.date()-day).days>1:
        print("::warning::Tanggal sumber BMKG tertinggal")
    for p in filter_berau(raw):
        if (p.get("tanggal") != day.isoformat() or not -1<=p["lat"]<=4 or not 115<=p["lon"]<=120
            or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",p.get("waktu",""))
            or not p.get("satelit") or not p.get("kecamatan") or norm_level(p)=="Tidak diketahui"):
            raise ValueError("Deteksi Berau tidak valid")
    return day.isoformat()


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
    tanggal = validate(raw, now_wita)
    if os.path.exists(LATEST_PATH):
        with open(LATEST_PATH,encoding="utf8") as f:
            if tanggal < json.load(f)["sourceDate"]:
                raise ValueError("Tanggal sumber mundur")
    berau_points = merge_points([],berau_points)
    latest_payload = {
        "updatedAt": raw.get("updatedAt"),
        "scrapedAt": now_wita.isoformat(),
        "sourceDate": tanggal,
        "totalKaltim": raw.get("total", len(raw.get("points", []))),
        "totalBerau": len(berau_points),
        "points": enrich_desa([display_point(p) for p in berau_points]),
    }


    day_path = os.path.join(HISTORY_DIR, f"{tanggal}.json")
    old = []
    if os.path.exists(day_path):
        with open(day_path, "r", encoding="utf-8") as f:
            old = json.load(f)
    merged = merge_points(old, berau_points)
    for path, payload in [(day_path,merged),(LATEST_PATH,latest_payload)]:
        with open(path+".tmp","w",encoding="utf8") as f:
            json.dump(payload,f,ensure_ascii=False,indent=2,allow_nan=False)
        os.replace(path+".tmp",path)

    print(f"[OK] {tanggal}: {len(berau_points)} titik dari API, arsip hari ini {len(merged)} titik "
          f"(sebelumnya {len(old)}), se-Kaltim {latest_payload['totalKaltim']}")


if __name__ == "__main__":
    main()
