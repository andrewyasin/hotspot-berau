"""Audit the published Berau tables. Run with Python 3.11+, no external dependencies."""
import csv
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
DISTRICTS = set("BATU PUTIH|BIATAN|BIDUK-BIDUK|GUNUNG TABUR|KELAY|MARATUA|PULAU DERAWAN|SAMBALIUNG|SEGAH|TABALAR|TALISAYAN|TANJUNG REDEB|TELUK BAYUR".split("|"))


def audit(data=DATA):
    def rows(path):
        with (data / path).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def read(name):
        return json.loads((data / name).read_text(encoding="utf-8"))

    detail = rows("clean/hotspot_bmkg.csv")
    mart = rows("mart/harian_kecamatan.csv")
    quality = read("quality.json")
    latest = read("latest.json")
    period = quality["periode"]
    first, last = (date.fromisoformat(period[k]) for k in ("mulai", "akhir"))
    days = {(first + timedelta(days=i)).isoformat() for i in range((last-first).days+1)}
    missing = set(quality["tanpa_arsip"])
    if not days or not missing <= days or len(days - missing) != period["hari_berarsip"]:
        raise ValueError("Periode dan jumlah arsip tidak konsisten")
    dates = days - missing
    expected = {(k, t) for k in DISTRICTS for t in dates}
    grid = {(r["kecamatan"], r["tanggal"]) for r in mart}
    if grid != expected or len(grid) != len(mart):
        raise ValueError("Grid kecamatan dan tanggal tidak lengkap, berlebih atau ganda")
    groups = defaultdict(Counter)
    keys, levels, active = set(), Counter(), Counter()
    for row, r in enumerate(detail, 2):
        k, t = r["kecamatan"], r["tanggal"]
        x, y = float(r["lon"]), float(r["lat"])
        sensor, level = r["satelit"].strip(), r["level"]
        time = datetime.strptime(r["waktu"], "%H:%M").time()
        key = (x, y, t, time, sensor)
        if key in keys:
            raise ValueError(f"Duplikat baris {row}")
        if not (115 <= x <= 120 and -1 <= y <= 4 and (k, t) in grid and sensor
                and level in {"Tinggi", "Sedang", "Rendah"}):
            raise ValueError(f"Nilai inti tidak valid di baris {row}")
        keys.add(key)
        levels[level] += 1
        active[t] += 1
        groups[k, t].update(n_all=1, n_tinggi=int(level == "Tinggi"),
                            n_viirs=int(r["instrumen"] == "VIIRS"), n_noaa20=int(sensor == "NOAA20"))
    for r in mart:
        key = r["kecamatan"], r["tanggal"]
        for col in ("n_all", "n_tinggi", "n_viirs", "n_noaa20"):
            if int(r[col]) != groups[key][col]:
                raise ValueError(f"Selisih {col} pada {key}")
    empty = sorted(dates - active.keys())
    if set(empty) != set(quality["hari_kosong"]) or quality["baris"]["setelah_dedup"] != len(detail):
        raise ValueError("Ringkasan kualitas berbeda dari detail")
    fetched = datetime.fromisoformat(latest["scrapedAt"])
    if fetched.utcoffset() is None:
        raise ValueError("Zona waktu pengambilan tidak tersedia")
    lag = None
    if latest.get("updatedAt"):
        updated = datetime.fromisoformat(latest["updatedAt"])
        if updated.utcoffset() is not None:
            lag = round((fetched - updated).total_seconds(), 1)
    outside = sum(not r["desa"].strip() for r in detail)
    mismatch = sum(bool(r["kecamatan_peta"]) and r["kecamatan_peta"] != r["kecamatan"] for r in detail)
    warnings = []
    if missing or empty:
        warnings.append("Verifikasi tanggal kosong dan kelengkapan arsip")
    if outside or mismatch:
        warnings.append("Tinjau perbedaan spasial bersama pengampu peta")
    if lag is None or lag < 0 or lag > 6 * 3600 or latest["sourceDate"] != last.isoformat():
        warnings.append("Periksa waktu sumber dan pengambilan")
    return dict(periode=period, deteksi=len(detail), level=dict(levels), hari_aktif=len(active),
                hari_kosong=empty, tanpa_arsip=sorted(missing), sel_diperiksa=len(grid)*4,
                kecamatan_aktif=len({r["kecamatan"] for r in detail}),
                tanpa_kampung=outside, beda_kecamatan_terpetakan=mismatch,
                tanggal_sumber=latest["sourceDate"], updatedAt=latest.get("updatedAt"),
                scrapedAt=latest["scrapedAt"], jeda_detik=lag, catatan=warnings)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, ensure_ascii=False))
