#!/usr/bin/env python3
"""
Bangun lapisan bersih dan mart dari arsip mentah BMKG (data/history/*.json).

Keluaran (semuanya dapat dibangun ulang dari arsip mentah, jadi aman dijalankan berulang):
  data/clean/hotspot_bmkg.csv        titik panas bersih (nama seragam, tanpa duplikat)
  data/mart/harian_kecamatan.csv     grid lengkap kecamatan x tanggal (hari tanpa titik = 0)
  data/mart/harian_satelit.csv       jumlah per tanggal x satelit (untuk memantau perubahan konstelasi)
  data/history.json                  ringkasan harian untuk grafik tren dashboard
  data/quality.json                  laporan kualitas data yang ditampilkan di dashboard
"""
import glob
import json
import os

import pandas as pd

from common import (CLEAN_DIR, DATA, HISTORY_DIR, MART_DIR, instrumen,
                    norm_kecamatan, norm_level, norm_satelit)

try:                       # lapisan kampung/kelurahan bersifat opsional
    from geo import load_desa
    DESA = load_desa()
except ImportError:        # shapely belum terpasang
    from polygon import Villages
    DESA = Villages()

COLS = ["tanggal", "waktu", "kecamatan", "desa", "kecamatan_peta", "lat", "lon", "satelit", "instrumen",
        "sumber", "level", "confidence"]


def load_raw():
    rows = []
    for f in sorted(glob.glob(os.path.join(HISTORY_DIR, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            pts = json.load(fh)
        tgl_file = os.path.basename(f)[:-5]
        for p in pts:
            rows.append({
                "tanggal": p.get("tanggal") or tgl_file,
                "waktu": p.get("waktu", ""),
                "kecamatan_raw": p.get("kecamatan"),
                "lat": p.get("lat"), "lon": p.get("lon"),
                "satelit_raw": p.get("satelit"),
                "level": norm_level(p),
                "confidence": p.get("confidence"),
                "kabupaten": str(p.get("kabupaten", "")).strip().upper(),
                "tgl_file": tgl_file,
            })
    return pd.DataFrame(rows), sorted(
        os.path.basename(f)[:-5] for f in glob.glob(os.path.join(HISTORY_DIR, "*.json")))


def clean(raw):
    d = raw.copy()
    d["kecamatan"] = d["kecamatan_raw"].map(norm_kecamatan)
    d["satelit"] = d["satelit_raw"].map(norm_satelit)
    d["instrumen"] = d["satelit"].map(instrumen)
    d["sumber"] = d["satelit_raw"].astype(str).str.upper().str.startswith("NASA").map(
        {True: "NASA", False: "BMKG"})
    n0 = len(d)
    d = d.drop_duplicates(["lat", "lon", "tanggal", "waktu", "satelit"])
    stats = {
        "mentah": int(n0),
        "setelah_dedup": int(len(d)),
        "kecamatan_diseragamkan": int((raw["kecamatan_raw"].astype(str) != raw["kecamatan_raw"].map(norm_kecamatan)).sum()),
        "satelit_diseragamkan": int((raw["satelit_raw"].astype(str) != raw["satelit_raw"].map(norm_satelit)).sum()),
    }
    if DESA is not None:
        d["desa"], d["kecamatan_peta"] = DESA.assign_with_parent(d["lon"].to_numpy(), d["lat"].to_numpy())
    else:
        d["desa"], d["kecamatan_peta"] = None, None
    d = d.sort_values(["tanggal", "waktu", "kecamatan"]).reset_index(drop=True)
    return d[COLS], stats


def make_marts(d, dates):
    all_days = pd.date_range(dates[0], dates[-1], freq="D").strftime("%Y-%m-%d")
    with open(os.path.join(DATA,"boundary","kecamatan_berau.geojson"), encoding="utf8") as f:
        kecs = sorted(set(d["kecamatan"]) | {norm_kecamatan(x["properties"]["kecamatan"]) for x in json.load(f)["features"]})

    g = d.groupby(["kecamatan", "tanggal"]).agg(
        n_all=("lat", "size"),
        n_viirs=("instrumen", lambda s: int((s == "VIIRS").sum())),
        n_noaa20=("satelit", lambda s: int((s == "NOAA20").sum())),
        n_tinggi=("level", lambda s: int((s == "Tinggi").sum())),
    ).reset_index()
    grid = pd.MultiIndex.from_product([kecs, dates], names=["kecamatan", "tanggal"]).to_frame(index=False)
    m = grid.merge(g, how="left", on=["kecamatan", "tanggal"])
    for c in ["n_all", "n_viirs", "n_noaa20", "n_tinggi"]:
        m[c] = m[c].fillna(0).astype(int)

    s = d.groupby(["tanggal", "satelit"]).size().rename("n").reset_index()
    return m, s, list(all_days)


def make_ringkas_desa(d):
    x = d[d["desa"].notna()]
    if x.empty:
        return pd.DataFrame(columns=["kecamatan_peta", "desa", "titik", "hari_aktif", "pertama", "terakhir", "titik_tinggi"])
    r = x.groupby(["kecamatan_peta", "desa"]).agg(
        titik=("lat", "size"), hari_aktif=("tanggal", "nunique"), pertama=("tanggal", "min"),
        terakhir=("tanggal", "max"), titik_tinggi=("level", lambda s: int((s == "Tinggi").sum()))).reset_index()
    return r.sort_values("titik", ascending=False)


def make_history(d, all_days):
    out = []
    by_day = {k: v for k, v in d.groupby("tanggal")}
    for tgl in all_days:
        g = by_day.get(tgl)
        if g is None:
            out.append({"date": tgl, "total": 0, "by_kecamatan": {}, "by_level": {}, "by_satelit": {}})
            continue
        out.append({
            "date": tgl,
            "total": int(len(g)),
            "by_kecamatan": {k: int(v) for k, v in g["kecamatan"].value_counts().items()},
            "by_level": {k: int(v) for k, v in g["level"].value_counts().items()},
            "by_satelit": {k: int(v) for k, v in g["satelit"].value_counts().items()},
        })
    return out


def make_quality(d, dates, all_days, stats, hist):
    first_day, last_day = all_days[0], all_days[-1]
    sat = {}
    notes = []
    for name, g in d.groupby("satelit"):
        sat[name] = {"instrumen": instrumen(name), "titik": int(len(g)),
                     "hari_aktif": int(g["tanggal"].nunique()),
                     "pertama": g["tanggal"].min(), "terakhir": g["tanggal"].max()}
    ld = pd.Timestamp(last_day)
    fd = pd.Timestamp(first_day)
    for name, info in sat.items():
        if info["instrumen"] != "VIIRS":
            continue
        if (ld - pd.Timestamp(info["terakhir"])).days >= 3:
            notes.append(f"{name} tidak muncul lagi sejak {info['terakhir']}; jumlah harian sebelum dan sesudah tanggal ini tidak sebanding.")
        if (pd.Timestamp(info["pertama"]) - fd).days >= 3:
            notes.append(f"{name} baru muncul sejak {info['pertama']}.")
    kosong = [h["date"] for h in hist if h["total"] == 0]
    if kosong:
        notes.append("Hari dengan 0 titik (perlu diverifikasi, bisa berupa celah sumber data): " + ", ".join(kosong) + ".")
    nasa_days = sorted(d.loc[d["sumber"] == "NASA", "tanggal"].unique())
    if nasa_days:
        notes.append(f"Pada {', '.join(nasa_days)} sumber data bertukar ke format NASA (skala confidence berbeda); tingkat kepercayaan memakai kolom level.")
    batas = None
    if DESA is not None:
        in_poly = d["desa"].notna()
        cmp_ = d[in_poly]
        cocok = float((cmp_["kecamatan"] == cmp_["kecamatan_peta"]).mean()) if len(cmp_) else float("nan")
        batas = {"kampung_kelurahan": int(len(DESA.names)), "titik_dalam_batas": int(in_poly.sum()),
                 "titik_luar_batas": int((~in_poly).sum()), "kecamatan_cocok_persen": round(cocok * 100, 1)}
        notes.append(f"Batas wilayah (GADM, disederhanakan) tidak identik dengan batas yang dipakai BMKG: {batas['kecamatan_cocok_persen']}% "
                     "titik punya label kecamatan yang sama dengan peta, selisih terutama di tepi kecamatan. "
                     "Kampung/kelurahan pada peta adalah perkiraan.")
        if batas["titik_luar_batas"]:
            notes.append(f"{batas['titik_luar_batas']} titik jatuh di luar batas peta (umumnya garis pantai).")
    return {
        "batas": batas,
        "periode": {"mulai": first_day, "akhir": last_day, "hari": len(all_days), "hari_berarsip": len(dates)},
        "baris": stats,
        "satelit": sat,
        "hari_kosong": kosong,
        "catatan": notes,
    }


def main():
    raw, dates = load_raw()
    if raw.empty:
        raise SystemExit("Arsip data/history kosong")
    # Hanya Kabupaten Berau (scraper sudah menyaring; ini sekadar pengaman).
    raw = raw[raw["kabupaten"].isin(["BERAU"])]
    d, stats = clean(raw)
    m, sat, all_days = make_marts(d, dates)
    hist = make_history(d, dates)
    quality = make_quality(d, dates, all_days, stats, hist)
    quality["tanpa_arsip"] = sorted(set(all_days)-set(dates))

    os.makedirs(CLEAN_DIR, exist_ok=True)
    os.makedirs(MART_DIR, exist_ok=True)
    d.to_csv(os.path.join(CLEAN_DIR, "hotspot_bmkg.csv"), index=False)
    m.to_csv(os.path.join(MART_DIR, "harian_kecamatan.csv"), index=False)
    sat.to_csv(os.path.join(MART_DIR, "harian_satelit.csv"), index=False)
    make_ringkas_desa(d).to_csv(os.path.join(MART_DIR, "ringkas_desa.csv"), index=False)
    with open(os.path.join(DATA, "history.json"), "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA, "quality.json"), "w", encoding="utf-8") as f:
        json.dump(quality, f, ensure_ascii=False, indent=2)
    print(f"[build] {len(d)} titik, {m.kecamatan.nunique()} kecamatan, {len(all_days)} hari "
          f"({all_days[0]}..{all_days[-1]}); kecamatan diseragamkan: {stats['kecamatan_diseragamkan']}, "
          f"satelit diseragamkan: {stats['satelit_diseragamkan']}")


if __name__ == "__main__":
    main()
