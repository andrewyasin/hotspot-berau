"""Run from repository root with python -m unittest discover -s tests -p test_monitoring.py."""
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile

from scripts.audit_monitoring import audit, DATA


class MonitoringTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        for path in ("quality.json", "latest.json", "clean/hotspot_bmkg.csv", "mart/harian_kecamatan.csv"):
            dest = self.data / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            copyfile(DATA / path, dest)

    def test_snapshot(self):
        result = audit(self.data)
        self.assertEqual(result["sel_diperiksa"], 52 * result["periode"]["hari_berarsip"])

    def test_duplicate(self):
        path = self.data / "clean/hotspot_bmkg.csv"
        lines = path.read_text(encoding="utf8").splitlines()
        if len(lines) < 2:
            self.skipTest("Arsip belum memuat deteksi")
        path.write_text("\n".join(lines + [lines[1]]) + "\n", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Duplikat"):
            audit(self.data)

    def test_grid_gap(self):
        path = self.data / "mart/harian_kecamatan.csv"
        path.write_text("\n".join(path.read_text(encoding="utf8").splitlines()[:-1]), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Grid"):
            audit(self.data)

    def test_incorrect_high_count(self):
        path = self.data / "mart/harian_kecamatan.csv"
        lines = path.read_text(encoding="utf8").splitlines()
        lines[1] = lines[1].rsplit(",", 1)[0] + ",-1"
        path.write_text("\n".join(lines), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Selisih n_tinggi"):
            audit(self.data)
