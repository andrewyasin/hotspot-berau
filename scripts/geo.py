"""Batas kecamatan: pemberian nama kecamatan pada titik koordinat (tanpa geopandas, cukup shapely)."""
import json
import os

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import shape

from common import BOUNDARY, norm_kecamatan


class Boundary:
    def __init__(self, path=BOUNDARY):
        if not os.path.exists(path):
            raise SystemExit(
                f"Berkas batas kecamatan tidak ditemukan: {path}\n"
                "Buat dulu dengan scripts/prepare_boundary.py (lihat README, bagian 'Lapisan prediksi').")
        with open(path, encoding="utf-8") as f:
            gj = json.load(f)
        self.names, self.geoms = [], []
        for ft in gj["features"]:
            props = ft.get("properties", {})
            self.names.append(norm_kecamatan(props.get("kecamatan") or props.get("NAME_3")))
            self.geoms.append(shape(ft["geometry"]))
        self.names = np.array(self.names, dtype=object)
        self.tree = STRtree(self.geoms)

    def bbox(self, margin=0.1):
        x0, y0, x1, y1 = shapely.total_bounds(self.geoms)
        return x0 - margin, y0 - margin, x1 + margin, y1 + margin

    def assign(self, lons, lats):
        """Nama kecamatan untuk tiap titik; None bila di luar Berau."""
        pts = shapely.points(np.asarray(lons, dtype=float), np.asarray(lats, dtype=float))
        pt_idx, geom_idx = self.tree.query(pts, predicate="within")
        out = np.full(len(pts), None, dtype=object)
        out[pt_idx] = self.names[geom_idx]
        return out

    def anchors(self):
        """Satu titik di dalam tiap kecamatan (representative_point, aman untuk pulau/multipolygon)."""
        res = {}
        for n, g in zip(self.names, self.geoms):
            p = g.representative_point()
            res.setdefault(n, (round(p.y, 5), round(p.x, 5)))
        return res
