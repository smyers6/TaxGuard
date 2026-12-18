import unittest,json,base64,io,copy
from pathlib import Path
from decimal import Decimal as D
import openpyxl
from pypdf import PdfReader
import lab, exchange, release_rules
from browser_api import prepare
from taxguard.v3 import table_tax

class Release(unittest.TestCase):
    def setUp(self):
        self.package=exchange.package()
        self.project=exchange.transfer(self.package,[True]*3)
    def test_period(self):
        for y,j in [(2026,'US federal'),('2024','US federal'),('2025','State only')]:
            with self.assertRaises(ValueError):release_rules.select(y,j)
            r=lab.run(dict(self.project,year=y,jur=j))
            self.assertIsNone(r['current'][3])
            self.assertEqual(r['trace']['status'],'Unsupported treatment')
    def test_snapshot(self):
        self.assertEqual(release_rules.select(2025,'US federal'),json.loads(json.dumps(release_rules.registry())))
    def test_exchange(self):
        result=lab.route('/lab/secure-run',json.dumps(self.project))
        self.assertEqual(result['current'][1:6],[7000,7000,1470,None,470])
        self.assertEqual(result['gap'],0)
    def test_signed_approval(self):
        for i in range(3):
            flags=[True]*3; flags[i]=False
            with self.assertRaises(ValueError):exchange.transfer(self.package,flags)
    def test_tamper(self):
        for field in ['assets','liabilities','pretax_income','revenue','operating_expenses']:
            q=copy.deepcopy(self.package);q['report']['after'][field]='12'
            with self.assertRaises(ValueError):exchange.validate(q)
    def test_workpapers(self):
        b=lab.report(self.project,'xlsx')
        for cached in (True,False):
            wb=openpyxl.load_workbook(io.BytesIO(b),data_only=cached)
            self.assertEqual(wb['Adjustments']['B5'].value,7000 if cached else '=SUM(B2:B4)')
            self.assertEqual(wb['Version']['B2'].value,lab.run(self.project)['trace']['revision'])
            self.assertEqual(wb['Draft 1120']['B3'].value,1470)
            self.assertIn('Imported TB',wb.sheetnames)
        pages=PdfReader(io.BytesIO(lab.report(self.project,'pdf'))).pages
        self.assertTrue(all('NOT FOR FILING' in page.extract_text() for page in pages))
    def test_missing(self):
        self.project['rows']=[r for r in self.project['rows'] if r['cat']!=18]
        result=lab.run(self.project)
        self.assertIsNone(result['current'][5])
        self.assertIsNone(result['trace']['steps'][5]['result'])
    def test_simple_table(self):
        result=prepare(dict(id='FIC-V3-01',confirm=True))
        self.assertEqual(result['calculation']['taxable_income'],44250)
        lines={l['line']:D(l['amount']) for l in result['return_lines']}
        self.assertEqual(lines['16'],5075)
        self.assertEqual(lines['34'],925)
    def test_scenario(self):
        self.project['plans']=[dict(name='Test',entity='C corporation',diff=[1000,200,0,-100])]
        r=lab.run(self.project)
        self.assertEqual(r['plans'][0][4],1617)
        self.assertEqual(r['current'][3],1470)
    def test_intake(self):
        data=Path('data/v3/documents/synthetic-w2.json').read_bytes()
        p=dict(mode='tax',synthetic=True,file='FIC-exercise.json',bytes=base64.b64encode(data))
        rec=exchange.ingest(p)
        self.assertEqual(rec['tax']['document']['wages'],'60000.00')
        with self.assertRaises(ValueError):exchange.ingest(dict(p,seen=[rec['digest']]))
        with self.assertRaises(ValueError):exchange.ingest(dict(p,synthetic=False))
    def test_temporary(self):
        self.assertNotIn('localStorage.setItem(key',Path('app.js').read_text(encoding='utf8'))
        self.assertIn('localStorage.removeItem(key)',Path('studio.js').read_text(encoding='utf8'))

