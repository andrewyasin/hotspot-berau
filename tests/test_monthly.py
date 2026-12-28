import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

from scripts.monthly import generate, summarize
from scripts.audit_monitoring import DATA


class MonthTests(unittest.TestCase):
    def test_partial_month(self):
        row = summarize("2024-02", [], {"2024-02-02"}, "2024-02-03")
        self.assertEqual(row["hari_kalender"], 29)
        self.assertEqual(row["tanggal_tanpa_arsip"], ["2024-02-01", "2024-02-03"])
        self.assertEqual(row["tanggal_arsip_nol"], ["2024-02-02"])
        self.assertTrue(row["status"].startswith("Berjalan"))

    def test_complete_month(self):
        days = {f"2026-11-{i:02}" for i in range(1, 31)}
        row = summarize("2026-11", [], days, "2026-12-01")
        self.assertEqual(row["tanggal_tanpa_arsip"], [])
        self.assertEqual(row["nilai_rekap_diperiksa"], 1560)
        self.assertEqual(row["hari_aktif"], 0)

    def test_rebuild_and_timestamp(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in ("quality.json", "latest.json", "clean/hotspot_bmkg.csv", "mart/harian_kecamatan.csv"):
                (root/path).parent.mkdir(exist_ok=True)
                copyfile(DATA/path, root/path)
            days = [r["date"] for r in json.loads((DATA/"history.json").read_text(encoding="utf8"))]
            with self.assertRaisesRegex(ValueError, "Daftar berkas"):
                generate(root, days[:-1])
            generate(root, days)
            dst = root/"evaluasi/rekap.json"
            before = dst.read_bytes()
            generate(root, days)
            self.assertEqual(dst.read_bytes(), before)
            out = json.loads(before)
            self.assertEqual(sum(m["deteksi"] for m in out["bulanan"]), out["audit"]["deteksi"])
            self.assertEqual(out["jeda_api_ke_pengambilan"]["sampel_tercatat"], 1)
            last = root/"latest.json"
            data = json.loads(last.read_text(encoding="utf8"))
            data["updatedAt"] = None
            last.write_text(json.dumps(data), encoding="utf8")
            generate(root, days)
            stats = json.loads(dst.read_bytes())["jeda_api_ke_pengambilan"]
            self.assertIsNone(stats["median_detik"])
            self.assertIsNone(stats["p95_detik"])
