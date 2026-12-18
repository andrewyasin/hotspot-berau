#!/usr/bin/env python3
"""
Latih dan evaluasi model prediksi jumlah titik panas 7 hari ke depan per kecamatan.

Rancangan (lihat README):
  - target  : jumlah titik panas NOAA-20 pada hari t+1..t+7 di tiap kecamatan
  - fitur   : hanya informasi sampai hari t (tanpa kebocoran): riwayat titik panas, curah hujan, hari kering berturut-turut, dst.
  - model   : LightGBM objektif Poisson (data cacah, banyak nol)
  - validasi: berdasarkan waktu (latih sebelum --split, uji sesudahnya; jeda 7 hari agar label tidak tumpang tindih)
  - pembanding wajib: nol, persistensi (7 hari terakhir), klimatologi (rata-rata minggu-ke-n pada data latih)
Keluaran: models/model.joblib, models/meta.json, data/model/metrics.json
"""
import json
import os
import sys
from datetime import datetime

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, mean_absolute_error,
                             mean_poisson_deviance, mean_squared_error,
                             precision_score, recall_score)

from common import MODEL_DIR, MODEL_OUT, WITA
from features import FEATS, H, load_frame

DEFAULT_SPLIT = "2025-01-01"
PARAMS = dict(objective="poisson", n_estimators=400, learning_rate=0.03, num_leaves=15,
              min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
              random_state=42, verbose=-1)


def evaluate(y, p, name):
    y = np.asarray(y, dtype=float)
    p = np.clip(np.asarray(p, dtype=float), 1e-6, None)
    pos = (y > 0).astype(int)
    pred = (p >= 0.5).astype(int)
    ap = float(average_precision_score(pos, p)) if pos.sum() > 0 else float("nan")
    return {"model": name,
            "MAE": float(mean_absolute_error(y, p)),
            "RMSE": float(mean_squared_error(y, p) ** 0.5),
            "PoissonDeviance": float(mean_poisson_deviance(y, p)),
            "PR_AUC": ap,
            "Precision": float(precision_score(pos, pred, zero_division=0)),
            "Recall": float(recall_score(pos, pred, zero_division=0)),
            "prevalensi_positif": float(pos.mean())}


def week_of_year(s):
    return s.dt.isocalendar().week.astype(int)


def main(split_arg=None):
    df = load_frame()
    lab = df[df["lengkap"]].dropna(subset=FEATS + ["y7"]).copy()
    if lab.empty:
        raise SystemExit("Tidak ada baris berlabel. Cek arsip FIRMS dan cuaca.")

    tmin, tmax = lab["tanggal"].min(), lab["tanggal"].max()
    split = pd.Timestamp(split_arg or DEFAULT_SPLIT)
    auto = tmin + (tmax - tmin) * 0.75
    if not (tmin + (tmax - tmin) * 0.3 < split < tmax - (tmax - tmin) * 0.1):
        print(f"[model] split {split.date()} tidak cocok dengan rentang data; memakai {auto.date()} (75% waktu)")
        split = auto.normalize()

    tr = lab[lab["tanggal"] < split - pd.Timedelta(days=H)]
    te = lab[lab["tanggal"] >= split].copy()
    if tr.tanggal.nunique()<365 or te.tanggal.nunique()<90 or te.y7.nunique()<2:
        raise ValueError("Riwayat latih atau uji belum memadai")
    print(f"[model] latih {tr['tanggal'].min().date()}..{tr['tanggal'].max().date()} ({len(tr)} baris); "
          f"uji {te['tanggal'].min().date()}..{te['tanggal'].max().date()} ({len(te)} baris)")

    # klimatologi: rata-rata y7 per (kecamatan, minggu-ke-n) dari data latih
    tr_w = tr.assign(woy=week_of_year(tr["tanggal"]))
    clim = tr_w.groupby(["kecamatan", "woy"], observed=True)["y7"].mean().rename("clim").reset_index()
    kec_mean = tr.groupby("kecamatan", observed=True)["y7"].mean().rename("kec_mean").reset_index()
    te_w = te.assign(woy=week_of_year(te["tanggal"])).merge(clim, on=["kecamatan", "woy"], how="left") \
             .merge(kec_mean, on="kecamatan", how="left")
    te_w["clim"] = te_w["clim"].fillna(te_w["kec_mean"]).fillna(float(tr["y7"].mean()))
    te = te.reset_index(drop=True)
    te["clim"] = te_w["clim"].to_numpy()

    model = lgb.LGBMRegressor(**PARAMS).fit(tr[FEATS], tr["y7"])
    te["pred"] = model.predict(te[FEATS])

    metrics = [evaluate(te["y7"], np.zeros(len(te)), "Baseline nol"),
               evaluate(te["y7"], te["h7"], "Baseline persistensi (7 hari terakhir)"),
               evaluate(te["y7"], te["clim"], "Baseline klimatologi (minggu yang sama)"),
               evaluate(te["y7"], te["pred"], "LightGBM Poisson")]
    for m in metrics:
        print(f"  {m['model']:<42} MAE={m['MAE']:.3f} RMSE={m['RMSE']:.3f} PoisDev={m['PoissonDeviance']:.3f} PR-AUC={m['PR_AUC']:.3f}")

    # model final: seluruh data berlabel
    final = lgb.LGBMRegressor(**PARAMS).fit(lab[FEATS], lab["y7"])
    pos = lab.loc[lab["y7"] > 0, "y7"]
    thresholds = {"sedang_min": 1.0, "tinggi_min": float(np.quantile(pos, 0.9)) if len(pos) else 3.0}

    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs(MODEL_OUT, exist_ok=True)
    joblib.dump(final, os.path.join(MODEL_DIR, "model.joblib"))
    now = datetime.now(WITA).isoformat(timespec="minutes")
    meta = {"dilatih": now, "fitur": FEATS, "horizon_hari": H, "ambang": thresholds,
            "kecamatan": list(df["kec"].cat.categories)}
    with open(os.path.join(MODEL_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    daily = te.groupby("tanggal")[["y7", "pred", "h7", "clim"]].sum().round(2)
    gain = final.booster_.feature_importance("gain")
    imp = sorted(zip(FEATS, (gain / gain.sum()).round(4)), key=lambda kv: -kv[1])
    out = {
        "dilatih": now, "horizon_hari": H, "sumber": "NASA FIRMS VIIRS NOAA-20 (SP+NRT); cuaca Open-Meteo",
        "latih": {"mulai": str(tr["tanggal"].min().date()), "akhir": str(tr["tanggal"].max().date()), "baris": int(len(tr))},
        "uji": {"mulai": str(te["tanggal"].min().date()), "akhir": str(te["tanggal"].max().date()), "baris": int(len(te))},
        "metrik": metrics,
        "ambang_risiko": thresholds,
        "kepentingan_fitur": [{"fitur": k, "gain": float(v)} for k, v in imp],
        "seri_uji": {"tanggal": [str(i.date()) for i in daily.index],
                     "aktual": daily["y7"].tolist(), "model": daily["pred"].tolist(),
                     "persistensi": daily["h7"].tolist(), "klimatologi": daily["clim"].tolist()},
    }
    with open(os.path.join(MODEL_OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"[model] tersimpan; ambang risiko {thresholds}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
