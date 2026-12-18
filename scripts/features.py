"""Pembangunan deret harian per kecamatan dan fitur model (dipakai model.py dan predict.py)."""
import glob
import os

import numpy as np
import pandas as pd

from common import RAW_FIRMS, RAW_WEATHER, START_DATE, today_wita


H = 7  # horizon prediksi (hari)
FEATS = ["h7", "h14", "h30", "rain7", "rain14", "rain30", "dry_days",
         "temp7", "et0_7", "wind7", "sin_doy", "cos_doy", "kec"]


def load_firms_daily(boundary=None):
    """Hitung titik panas NOAA-20 per (kecamatan, tanggal WITA)."""
    files = sorted(glob.glob(os.path.join(RAW_FIRMS, "NOAA20", "*.csv")))
    if not files:
        raise SystemExit("Arsip FIRMS kosong. Jalankan scripts/firms.py backfill dulu.")
    from geo import Boundary
    b = boundary or Boundary()
    d = pd.concat((pd.read_csv(f, dtype={"acq_time": str}) for f in files), ignore_index=True)
    d = d.drop_duplicates(["latitude", "longitude", "acq_date", "acq_time"])
    ts = pd.to_datetime(d["acq_date"] + " " + d["acq_time"].str.zfill(4), format="%Y-%m-%d %H%M") + pd.Timedelta(hours=8)
    d["tanggal"] = ts.dt.normalize()
    d["kecamatan"] = b.assign(d["longitude"].to_numpy(), d["latitude"].to_numpy())
    d = d[d["kecamatan"].notna()]
    n = d.groupby(["kecamatan", "tanggal"]).size().rename("n").reset_index()
    return n, sorted(b.anchors())


def dry_run(rain):
    """Jumlah hari kering berturut-turut (hujan < 1 mm). NaN bila cuaca hari itu tidak diketahui."""
    dry = rain < 1
    grp = (~dry).cumsum()
    run = dry.astype(int).groupby(grp).cumsum()
    return run.where(rain.notna())


def build_frame(n, kecs, wx):
    today = pd.Timestamp(today_wita())
    days = pd.date_range(START_DATE, today, freq="D")
    grid = pd.MultiIndex.from_product([kecs, days], names=["kecamatan", "tanggal"]).to_frame(index=False)
    df = grid.merge(n, how="left", on=["kecamatan", "tanggal"])
    # Only infer zeros on days with independently documented full WITA coverage.
    coverage = os.path.join(RAW_FIRMS,"coverage.csv")
    if not os.path.isfile(coverage):
        raise ValueError("Perlu coverage.csv berisi tanggal WITA terverifikasi")
    known = pd.read_csv(coverage,parse_dates=["tanggal"])
    valid = df.tanggal.isin(known.loc[known.complete.eq(1),"tanggal"]) & (df.tanggal<today)
    df["n"] = df["n"].fillna(0).where(valid)
    df["lengkap"] = valid          # hari berjalan belum lengkap
    df = df.merge(wx, how="left", on=["kecamatan", "tanggal"]).sort_values(["kecamatan", "tanggal"]).reset_index(drop=True)

    g = df.groupby("kecamatan")

    def roll(col, w, fn):
        return g[col].transform(lambda s: getattr(s.rolling(w, min_periods=w), fn)())

    for w in (7, 14, 30):
        df[f"h{w}"] = roll("n", w, "sum")
        df[f"rain{w}"] = roll("rain", w, "sum")
    df["temp7"] = roll("temp", 7, "mean")
    df["et0_7"] = roll("et0", 7, "sum")
    df["wind7"] = roll("wind", 7, "mean")
    df["dry_days"] = g["rain"].transform(dry_run)
    doy = df["tanggal"].dt.dayofyear
    df["sin_doy"] = np.sin(2 * np.pi * doy / 365.25)
    df["cos_doy"] = np.cos(2 * np.pi * doy / 365.25)
    df["kec"] = pd.Categorical(df["kecamatan"], categories=sorted(kecs))
    # y7 = jumlah titik pada hari t+1..t+7 (jendela 7 hari yang berakhir di t+7, digeser mundur 7)
    df["y7"] = g["n"].transform(lambda s: s.rolling(H, min_periods=H).sum().shift(-H))
    return df


def load_frame():
    n, kecs = load_firms_daily()
    if not os.path.exists(RAW_WEATHER):
        raise SystemExit("data/raw/weather.csv belum ada. Jalankan scripts/weather.py.")
    wx = pd.read_csv(RAW_WEATHER, parse_dates=["tanggal"])
    return build_frame(n, kecs, wx)
