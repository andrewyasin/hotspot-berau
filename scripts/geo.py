"""Batas wilayah: pemberian nama kecamatan / kampung-kelurahan pada titik koordinat (cukup shapely)."""
import json
import os

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import shape

from common import BOUNDARY, DESA_BOUNDARY, norm_kecamatan


class Layer:
    """Satu lapisan poligon. name_prop = properti nama; parent_prop = properti induk (opsional)."""

    def __init__(self, path, name_prop, parent_prop=None, normalize=None):
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        with open(path, encoding="utf-8") as f:
            gj = json.load(f)
        norm = normalize or (lambda x: x)
        self.names, self.parents, self.geoms = [], [], []
        for ft in gj["features"]:
            p = ft.get("properties", {})
            self.names.append(norm(p.get(name_prop) or p.get("NAME_3") or p.get("NAME_4")))
            self.parents.append(p.get(parent_prop) if parent_prop else None)
            self.geoms.append(shape(ft["geometry"]))
        self.names = np.array(self.names, dtype=object)
        self.parents = np.array(self.parents, dtype=object)
        self.tree = STRtree(self.geoms)

    def _hits(self, lons, lats):
        pts = shapely.points(np.asarray(lons, dtype=float), np.asarray(lats, dtype=float))
        pt_idx, geom_idx = self.tree.query(pts, predicate="within")
        return len(pts), pt_idx, geom_idx

    def assign(self, lons, lats):
        """Nama untuk tiap titik; None bila di luar semua poligon."""
        n, pi, gi = self._hits(lons, lats)
        out = np.full(n, None, dtype=object)
        out[pi] = self.names[gi]
        return out

    def assign_with_parent(self, lons, lats):
        n, pi, gi = self._hits(lons, lats)
        out, par = np.full(n, None, dtype=object), np.full(n, None, dtype=object)
        out[pi], par[pi] = self.names[gi], self.parents[gi]
        return out, par

    def bbox(self, margin=0.1):
        x0, y0, x1, y1 = shapely.total_bounds(self.geoms)
        return x0 - margin, y0 - margin, x1 + margin, y1 + margin

    def anchors(self):
        """Satu titik di dalam tiap poligon (representative_point, aman untuk pulau/multipolygon)."""
        res = {}
        for n, g in zip(self.names, self.geoms):
            p = g.representative_point()
            res.setdefault(n, (round(p.y, 5), round(p.x, 5)))
        return res


class Boundary(Layer):
    """Batas kecamatan (dipakai lapisan prediksi)."""

    def __init__(self, path=BOUNDARY):
        if not os.path.exists(path):
            raise SystemExit(
                f"Berkas batas kecamatan tidak ditemukan: {path}\n"
                "Buat dengan scripts/prepare_boundary.py (lihat README).")
        super().__init__(path, "kecamatan", normalize=norm_kecamatan)


def load_desa():
    """Lapisan kampung/kelurahan, atau None bila berkasnya belum ada."""
    if not os.path.exists(DESA_BOUNDARY):
        return None
    return Layer(DESA_BOUNDARY, "desa", parent_prop="kecamatan")
