import unittest
from scripts.thermal import match


class TestThermal(unittest.TestCase):
    row = dict(satelit='NOAA20', tanggal='2026-12-29', waktu='23:54',
               lat='1.2532', lon='118.1487', desa='Tunggal Bumi')
    header = 'latitude,longitude,acq_date,acq_time,satellite,bright_ti4,frp,version\n'
    # Fixture for boundary conditions only.
    pixel = '1.25321,118.14871,2026-12-29,1654,N20,300,2,2.0NRT\n'

    def pair(self, rows, pixels):
        return match(rows, {'N20': self.header + pixels})[0]

    def test_midnight_and_duplicates(self):
        data = self.pair([self.row], self.pixel * 2)
        self.assertEqual(len(data), 1)
        row = next(iter(data.values()))
        self.assertEqual((row['tanggal_wita'], row['jam_wita'], row['suhu_kecerahan_c']),
                         ('2026-12-30','00:54','26.85'))

    def test_ambiguous(self):
        second = dict(self.row, tanggal='2026-12-30', waktu='00:54')
        self.assertFalse(self.pair([self.row, second], self.pixel))
        self.assertFalse(self.pair([self.row], self.pixel + self.pixel.replace('300','310')))

    def test_invalid(self):
        for a,b in [('N20','N21'),('1654','1655'),('1.25321','1.25331'),
                    ('300','367'),('300','NaN'),('300','-999'),('300','')]:
            self.assertFalse(self.pair([self.row], self.pixel.replace(a,b)))
