#!/usr/bin/env python3
"""
Sekali jalan: ekstrak batas kecamatan Kabupaten Berau dari GADM 4.1 level-3 (GeoJSON) ke
data/boundary/kecamatan_berau.geojson.

  1. Unduh gadm41_IDN_3.json.zip dari https://gadm.org/download_country.html (Indonesia, level 3), ekstrak.
  2. python scripts/prepare_boundary.py path/ke/gadm41_IDN_3.json

Catatan lisensi GADM: umumnya untuk penggunaan non-komersial; untuk dokumen resmi pemerintah, pertimbangkan batas
resmi BIG/Pemprov Kaltim dengan properti 'kecamatan'.
"""
import json
import os
import sys

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

from common import BOUNDARY, norm_kecamatan

src = sys.argv[1]
with open(src, encoding="utf-8") as f:
    gj = json.load(f)

groups = {}
for ft in gj["features"]:
    p = ft["properties"]
    if str(p.get("NAME_2", "")).strip().lower() != "berau":
        continue
    groups.setdefault(norm_kecamatan(p.get("NAME_3")), []).append(shape(ft["geometry"]))

if not groups:
    raise SystemExit("Tidak ada fitur dengan NAME_2 == 'Berau'. Cek berkas sumber.")

feats = [{"type": "Feature", "properties": {"kecamatan": n},
          "geometry": mapping(unary_union(g))} for n, g in sorted(groups.items())]
os.makedirs(os.path.dirname(BOUNDARY), exist_ok=True)
with open(BOUNDARY, "w", encoding="utf-8") as f:
    json.dump({"type": "FeatureCollection", "features": feats}, f)
print(len(feats), "kecamatan:", ", ".join(sorted(groups)))
print("Cocokkan daftar ini dengan nama di data BMKG (huruf besar, mis. 'PULAU DERAWAN').")
