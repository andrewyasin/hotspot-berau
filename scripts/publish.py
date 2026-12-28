"""Build a portable dashboard snapshot after checks.py."""
import csv, json, os
from pathlib import Path
from datetime import date, timedelta, datetime
from common import DATA, WITA
D=Path(DATA)
def read(path):
    return json.loads((D/path).read_text(encoding='utf8'))

def benchmark(days,rows,areas):
    # Non-overlapping seven-day targets, assessed only on nonempty archives.
    from collections import Counter
    counts=Counter((r[0],r[2]) for r in rows)
    present={r[0] for r in rows}
    errors=[]
    start=date.fromisoformat(days[0])
    for i in range(0,(date.fromisoformat(days[-1])-start).days-13,7):
        window=[(start+timedelta(days=i+j)).isoformat() for j in range(14)]
        if not present.issuperset(window):
            continue
        for k in areas:
            a,b=[sum(counts[t,k] for t in week) for week in (window[:7],window[7:])]
            errors.append((b,abs(b-a)))
    return dict(n=len(errors),mae=[round(sum(c)/len(errors),3) for c in zip(*errors)])

def main():
    latest=read('latest.json')
    days=sorted(f.stem for f in (D/'history').glob('*.json'))
    if days[-1]!=latest['sourceDate']:
        raise ValueError('Snapshot dan arsip berbeda tanggal')
    with (D/'clean/hotspot_bmkg.csv').open(encoding='utf8') as f:
        rows=[list(r.values()) for r in csv.DictReader(f)]
    quality=read('quality.json')
    if len(rows)!=quality['baris']['setelah_dedup'] or not quality.get('batas'):
        raise ValueError('Periksa jumlah atau batas')
    boundaries=[read('boundary/'+name+'_berau.geojson')['features'] for name in ('kecamatan','desa')]
    areas=sorted(ft['properties']['kecamatan'] for ft in boundaries[0])
    if any(r[0] not in days or r[2] not in areas or r[10] not in ('Sedang','Tinggi','Rendah') for r in rows):
        raise ValueError('Periksa dimensi')
    result=dict(rows=rows,days=days,bounds=boundaries,areas=areas,q=quality,
                updated=latest['scrapedAt'],source=latest['updatedAt'],bench=benchmark(days,rows,areas))
    from monthly import generate
    generate(D, days)
    tmp=D/'snapshot.tmp'
    tmp.write_text('window.BERAU='+json.dumps(result,separators=(',',':'),allow_nan=False)+';\n',encoding='utf8')
    os.replace(tmp,D/'snapshot.js')
    print('Validasi selesai',days[-1],len(rows),result['bench'])
if __name__=='__main__':
    main()
