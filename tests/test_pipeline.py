from pathlib import Path
import json, sys, tempfile, unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
import pandas as pd
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import scrape, features, publish
from common import WITA

class Pipeline(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((root/'scripts/sample_response.json').read_text())
        self.raw['total']=len(self.raw['points'])
        self.now=datetime(2026,9,5,tzinfo=WITA)

    def test_date(self):
        for value in ['20260904','2026-09-04']:
            self.raw['sourceDate']=value
            self.assertEqual(scrape.validate(self.raw,self.now),'2026-09-04')

    def test_bad_input(self):
        for bad in [dict(ok=False),dict(total=500),dict(sourceDate='20260909'),dict(points=None)]:
            with self.assertRaises(ValueError):
                scrape.validate(self.raw|bad,self.now)
        for k,v in [('lat',99),('waktu','25:00'),('tanggal','2026-09-05'),('levelName','?')]:
            r=json.loads(json.dumps(self.raw))
            r['points'][0][k]=v
            with self.assertRaises(ValueError):
                scrape.validate(r,self.now)

    def test_merge(self):
        old=scrape.filter_berau(self.raw)
        self.assertEqual(len(old),11)
        self.assertEqual(len(scrape.merge_points(old,[old[0]|{'satelit':'NASA-SNPP'}])),11)

    def test_retry(self):
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps(self.raw).encode()
        with patch('time.sleep'),patch('urllib.request.urlopen',side_effect=[TimeoutError(),response]) as req:
            self.assertEqual(scrape.fetch_data(),self.raw)
            self.assertEqual(req.call_count,2)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            src=folder/'input.json'
            dest=folder/'latest.json'
            with patch.object(scrape,'LATEST_PATH',str(dest)),patch.object(scrape,'HISTORY_DIR',str(folder)),patch.object(sys,'argv',['scrape',str(src)]):
                for size in (12,2):
                    src.write_text(json.dumps(self.raw|dict(total=size,points=self.raw['points'][:size])))
                    scrape.main()
                self.assertEqual(len(json.loads((folder/'2026-09-04.json').read_text())),11)
                self.assertEqual(json.loads(dest.read_text())['totalBerau'],2)

    def test_missing_coverage(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(features,'RAW_FIRMS',tmp),patch.object(features,'START_DATE','2026-09-01'),patch.object(features,'today_wita',return_value=self.now.date()):
            n=pd.DataFrame(dict(tanggal=[pd.Timestamp('2026-09-01')],kecamatan=['A'],n=[1]))
            wx=n.drop(columns="n").assign(rain=1,temp=25,wind=5,et0=1)
            with self.assertRaises(ValueError):
                features.build_frame(n,['A'],wx)
            (Path(tmp)/'coverage.csv').write_text('tanggal,complete\n2026-09-01,1\n2026-09-02,1\n')
            frame=features.build_frame(n,['A'],wx)
            self.assertEqual(frame.n[:2].tolist(),[1,0])
            self.assertTrue(frame.n[2:].isna().all())

    def test_totals(self):
        data=json.loads((root/'data/snapshot.js').read_text(encoding='utf8').strip()[13:-1])
        self.assertEqual(len(data['rows']),sum(d['total'] for d in publish.read('history.json')))
        self.assertEqual(len(data['areas']),13)
        self.assertEqual(data['days'][-1],publish.read('latest.json')['sourceDate'])
if __name__=='__main__':
    unittest.main()
