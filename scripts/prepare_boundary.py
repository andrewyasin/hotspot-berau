#!/usr/bin/env python3
"""
Buat tiga lapisan batas Berau dari berkas desa/kelurahan format GADM (properti NAME_2/NAME_3/NAME_4):

  data/boundary/desa_berau.geojson       kampung/kelurahan   (properti: desa, kecamatan)
  data/boundary/kecamatan_berau.geojson  kecamatan           (gabungan poligon desa; properti: kecamatan, jumlah_desa)
  data/boundary/kabupaten_berau.geojson  kabupaten           (gabungan semua desa)

Kecamatan dan kabupaten sengaja digabung dari poligon desa supaya ketiga tingkat bersarang rapi (tidak ada celah/tumpang-tindih
antartingkat saat digambar bersamaan).

Pemakaian:  python scripts/prepare_boundary.py Indonesia_villages.geojson
Sumber yang dipakai saat repo ini dibuat: https://github.com/fahadh4ilyas/indonesia-geojson-archive (Indonesia_villages.zip),
turunan GADM (https://gadm.org). Berkas GADM resmi 'gadm41_IDN_4.json' memakai nama properti yang sama.

PENTING: batas GADM adalah generalisasi (sekitar 25 titik per desa) dan bukan batas administrasi resmi. Cocok untuk orientasi
visual dan perkiraan, tidak untuk sengketa batas. Untuk dokumen resmi, ganti dengan batas dari BIG/Bappeda/Pemprov Kaltim
dengan properti yang sama, lalu jalankan ulang build.py. Lisensi GADM: penggunaan non-komersial dengan atribusi.
"""
import json
import os
import sys

import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

from common import BOUNDARY, DESA_BOUNDARY, KAB_BOUNDARY, norm_kecamatan

FIX = {"BIDUK BIDUK": "BIDUK-BIDUK"}   # samakan dengan penulisan di data BMKG


def kec_name(x):
    n = norm_kecamatan(x)
    return FIX.get(n, n)


def label_point(g):
    """Titik label di dalam bagian poligon terbesar (aman untuk kepulauan)."""
    part = max(g.geoms, key=lambda x: x.area) if g.geom_type == "MultiPolygon" else g
    pt = part.representative_point()
    return {"lat": round(pt.y, 5), "lon": round(pt.x, 5)}


def rounded(geom, nd=5):
    return json.loads(json.dumps(mapping(shapely.set_precision(geom, 10 ** -nd))))


def write(path, feats):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, ensure_ascii=False, separators=(",", ":"))


def main(src):
    with open(src, encoding="utf-8") as f:
        gj = json.load(f)
    rows = []
    for ft in gj["features"]:
        p = ft["properties"]
        if str(p.get("NAME_2", "")).strip().lower() != "berau":
            continue
        g = shape(ft["geometry"])
        if not g.is_valid:
            g = g.buffer(0)
        rows.append((str(p["NAME_4"]).strip(), kec_name(p["NAME_3"]), g))
    if not rows:
        raise SystemExit("Tidak ada fitur NAME_2 == 'Berau'. Cek berkas sumber.")

    desa = [{"type": "Feature", "properties": {"desa": d, "kecamatan": k, **label_point(g)}, "geometry": rounded(g)}
            for d, k, g in sorted(rows, key=lambda r: (r[1], r[0]))]
    by = {}
    for d, k, g in rows:
        by.setdefault(k, []).append(g)
    kec = [{"type": "Feature", "properties": {"kecamatan": k, "jumlah_desa": len(gs), **label_point(unary_union(gs))},
            "geometry": rounded(unary_union(gs))} for k, gs in sorted(by.items())]
    kab = [{"type": "Feature", "properties": {"kabupaten": "BERAU", "jumlah_kecamatan": len(by), "jumlah_desa": len(rows)},
            "geometry": rounded(unary_union([g for _, _, g in rows]))}]
    write(DESA_BOUNDARY, desa)
    write(BOUNDARY, kec)
    write(KAB_BOUNDARY, kab)
    print(f"{len(desa)} kampung/kelurahan, {len(kec)} kecamatan, 1 kabupaten")
    print("Kecamatan:", ", ".join(sorted(by)))


if __name__ == "__main__":
    main(sys.argv[1])
