#!/usr/bin/env python3
"""
Prediksi 7 hari ke depan untuk tiap kecamatan, dari hari lengkap terakhir.
Keluaran: data/prediksi.json (dashboard) dan data/log/prediksi_log.csv (log kumulatif; kolom aktual terisi sendiri
setelah periodenya lewat, sebagai bukti validasi nyata/live).
"""
import json
import os

import joblib
import numpy as np
import pandas as pd

from common import DATA, MODEL_DIR, WITA, today_wita
from features import FEATS, H, load_frame
from geo import Boundary
from datetime import datetime

LOG = os.path.join(DATA, "log", "prediksi_log.csv")


def level(v, t):
    return "Tinggi" if v >= t["tinggi_min"] else ("Sedang" if v >= t["sedang_min"] else "Rendah")


def main():
    model = joblib.load(os.path.join(MODEL_DIR, "model.joblib"))
    meta = json.load(open(os.path.join(MODEL_DIR, "meta.json"), encoding="utf-8"))
    df = load_frame()
    last = df.loc[df["lengkap"], "tanggal"].max()
    if pd.isna(last) or last != pd.Timestamp(today_wita()) - pd.Timedelta(days=1):
        raise SystemExit("Cakupan kemarin belum terverifikasi")
    cur = df[df["tanggal"] == last].copy()
    if cur[FEATS].isna().any().any():
        bad = cur.loc[cur[FEATS].isna().any(axis=1), "kecamatan"].tolist()
        raise SystemExit(f"Fitur tidak lengkap untuk {last.date()} ({bad}). Biasanya cuaca hari itu belum tersedia; jalankan weather.py.")
    cur["kec"] = pd.Categorical(cur["kecamatan"], categories=meta["kecamatan"])
    cur["pred_7d"] = np.round(model.predict(cur[FEATS]), 3)
    t = meta["ambang"]
    cur["tingkat"] = cur["pred_7d"].map(lambda v: level(v, t))
    anchors = Boundary().anchors()
    cur["lat"] = cur["kecamatan"].map(lambda k: anchors[k][0])
    cur["lon"] = cur["kecamatan"].map(lambda k: anchors[k][1])

    awal, akhir = last + pd.Timedelta(days=1), last + pd.Timedelta(days=H)
    items = cur.sort_values("pred_7d", ascending=False)[["kecamatan", "lat", "lon", "pred_7d", "tingkat", "h7", "dry_days"]]
    payload = {"dibuat": datetime.now(WITA).isoformat(timespec="minutes"),
               "data_hingga": str(last.date()), "periode": [str(awal.date()), str(akhir.date())],
               "model_dilatih": meta["dilatih"], "ambang": t,
               "items": [{"kecamatan": r.kecamatan, "lat": r.lat, "lon": r.lon, "pred_7d": float(r.pred_7d),
                          "tingkat": r.tingkat, "titik_7_hari_terakhir": int(r.h7), "hari_kering": int(r.dry_days)}
                         for r in items.itertuples()]}
    with open(os.path.join(DATA, "prediksi.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # log kumulatif
    new = cur[["kecamatan", "pred_7d", "tingkat"]].assign(tanggal_data=str(last.date()),
                                                          periode_awal=str(awal.date()), periode_akhir=str(akhir.date()))
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    cols = ["tanggal_data", "periode_awal", "periode_akhir", "kecamatan", "pred_7d", "tingkat"]
    old = pd.read_csv(LOG) if os.path.exists(LOG) else pd.DataFrame(columns=cols + ["aktual_7d"])
    log = pd.concat([old[cols], new[cols]], ignore_index=True).drop_duplicates(["tanggal_data", "kecamatan"], keep="last")
    act = df[["kecamatan", "tanggal", "y7"]].assign(tanggal_data=lambda x: x["tanggal"].dt.strftime("%Y-%m-%d"))
    act = act[["kecamatan", "tanggal_data", "y7"]].rename(columns={"y7": "aktual_7d"})
    log = log.merge(act, on=["kecamatan", "tanggal_data"], how="left")
    log.to_csv(LOG, index=False)
    print(f"[predict] {last.date()} -> {awal.date()}..{akhir.date()}: {len(cur)} kecamatan; log {len(log)} baris")


if __name__ == "__main__":
    main()
