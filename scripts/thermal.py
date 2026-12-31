"""BT dan FRP NASA FIRMS untuk pasangan unik BMKG Berau. Python 3.11+."""
import csv
import io
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

PRODUCTS = {
    'N20': 'noaa-20-viirs-c2/csv/J1_VIIRS_C2',
    'N21': 'noaa-21-viirs-c2/csv/J2_VIIRS_C2',
    'MODIS': 'modis-c6.1/csv/MODIS_C6_1',
}
SAT = {'N20': 'NOAA20', 'N21': 'NOAA21', 'A': 'AQUA', 'T': 'TERRA'}
FIELDS = 'tanggal,waktu,kecamatan,kampung,lat,lon,satelit,instrumen,tanggal_wita,jam_wita,suhu_kecerahan_c,frp_mw,kanal,versi_firms'.split(',')
ROOT = Path(__file__).resolve().parents[1]


def read_product(product, folder=None):
    path = PRODUCTS[product] + '_SouthEast_Asia_7d.csv'
    if folder:
        return (folder / Path(path).name).read_text(encoding='utf-8-sig')
    for i in range(3):
        try:
            with urllib.request.urlopen('https://firms.modaps.eosdis.nasa.gov/data/active_fire/' + path, timeout=40) as response:
                return response.read().decode('utf-8-sig')
        except OSError:
            if i == 2:
                raise
            time.sleep(2 ** i)


def key(row):
    return (row['satelit'], row['tanggal'], row['waktu'],
            Decimal(row['lat']), Decimal(row['lon']))


def match(rows, feeds):
    index = defaultdict(list)
    for row in rows:
        index[key(row)[:3]].append(row)
    candidates = defaultdict(dict)
    for product, text in feeds.items():
        field = 'brightness' if product == 'MODIS' else 'bright_ti4'
        reader = csv.DictReader(io.StringIO(text))
        if not {'latitude','longitude','satellite','acq_date','acq_time','version',field,'frp'} <= set(reader.fieldnames or []):
            raise ValueError('Skema FIRMS berubah')
        for p in reader:
            lat, lon = Decimal(p['latitude']), Decimal(p['longitude'])
            if not (0 < lat < 4 and 115 < lon < 121):
                continue
            code = p['satellite']
            if code not in (('A','T') if product == 'MODIS' else (product,)):
                continue
            utc = datetime.strptime(p['acq_date'] + ' ' + p['acq_time'].zfill(4), '%Y-%m-%d %H%M')
            local = utc + timedelta(hours=8)
            # Uji dua konvensi jam sumber. Tolak jika ada lebih dari satu calon.
            hits = []
            for offset in (7, 8):
                t = utc + timedelta(hours=offset)
                for row in index[SAT[code], str(t.date()), t.strftime('%H:%M')]:
                    a, b = key(row)[3:]
                    if max(abs(a-lat), abs(b-lon)) <= Decimal('0.00005'):
                        hits.append(row)
            for row in hits:
                result = None
                if len(hits) == 1 and p[field] and p['frp'] and p['version']:
                    temp, power = Decimal(p[field]), Decimal(p['frp'])
                    if (temp.is_finite() and power.is_finite() and 200 <= temp <= 550
                            and power >= 0 and not (field == 'bright_ti4' and temp >= 367)):
                        result = dict(row, kampung=row['desa'] or 'Belum terpetakan',
                                      tanggal_wita=str(local.date()), jam_wita=local.strftime('%H:%M'),
                                      suhu_kecerahan_c=str(temp - Decimal('273.15')), frp_mw=str(power),
                                      kanal=field, versi_firms=p['version'])
                candidates[key(row)][tuple(p.values())] = result
    return {k: next(iter(v.values())) for k,v in candidates.items() if len(v)==1 and all(v.values())}, set(candidates)


def run(root=ROOT, folder=None):
    out = root / 'data/clean/suhu_firms.csv'
    with (out.parent / 'hotspot_bmkg.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    previous = {}
    if out.exists():
        with out.open(encoding='utf-8-sig') as f:
            previous = {key(r): r for r in csv.DictReader(f)}
    feeds = {}
    for product in PRODUCTS:
        try:
            feeds[product] = read_product(product, folder)
        except OSError:
            print(f'::warning::FIRMS {product} gagal diunduh, arsip dipertahankan')
    if not feeds:
        return
    fresh, seen = match(rows, feeds)
    merged = {k:r for k,r in previous.items() if k not in seen}
    merged.update(fresh)
    if not merged and not seen:
        return
    tmp = root / 'suhu_firms.tmp'
    with tmp.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, FIELDS, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        for k in sorted(merged, key=lambda k:(k[1],k[2],k[0],*k[3:])):
            writer.writerow(merged[k])
    tmp.replace(out)
    print(f'FIRMS 7d: {len(fresh)} cocok, {len(seen)-len(fresh)} ditolak, {len(merged)} total')


if __name__ == '__main__':
    run(folder=Path(sys.argv[1]) if len(sys.argv)>1 else None)
