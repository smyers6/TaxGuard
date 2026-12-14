import io, json, unittest, zipfile
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from website.server import app, prepare, catalog

class PublicWebsiteTests(unittest.TestCase):
    def setUp(self): self.c=TestClient(app)
    def post(self, **kwargs): return self.c.post('/api/prepare',json={'id':'FIC-V3-01', 'format':'pdf', **kwargs})
    def test_home_assets(self):
        for path in ('/','/app.js','/style.css','/favicon.svg','/api/health','/api/methodology/rules'):
            r=self.c.get(path);self.assertEqual(r.status_code,200);self.assertIn('Content-Security-Policy',r.headers)
    def test_all_catalog_cases(self):
        self.assertEqual(len(catalog()),27)
        for item in catalog():
            with self.subTest(id=item['id']):
                r=self.c.get('/api/demo/'+item['id']);self.assertEqual(r.status_code,200)
                r=self.c.post('/api/prepare',json={'id':item['id'],'confirm':True});self.assertEqual(r.status_code,200);self.assertIn('status',r.json())
    def test_default_exact_tax_table(self):
        r=self.post().json();self.assertEqual(r['calculation']['regular_tax_table'],'5075');self.assertEqual(r['calculation']['table_overpayment'],'925.00')
    def test_all_five_file_formats(self):
        for fmt in ('pdf','txt','csv','json','xlsx'):
            with self.subTest(fmt=fmt):
                r=self.post(format=fmt,edits={'0.wages':'60050'});self.assertEqual(r.status_code,200);d=r.json();self.assertEqual(d['calculation']['regular_tax_table'],'5081');self.assertEqual(d['demo_edits'][0]['original'],'60000')
    def test_unsupported_band(self):
        d=self.post(edits={'0.wages':'50000'}).json();self.assertNotIn('regular_tax_table',d['calculation']);self.assertNotIn('16',[r['line'] for r in d['return_lines']])
    def test_concurrent_isolation(self):
        def run(w):return prepare({'id':'FIC-V3-01','format':'pdf','edits':{'0.wages':w}})['calculation']['regular_tax_table']
        with ThreadPoolExecutor(max_workers=4) as pool: self.assertEqual(list(pool.map(run,['60000','60050','60000','60050'])),[Decimal('5075'),Decimal('5081'),Decimal('5075'),Decimal('5081')])
        self.assertEqual(self.post().json()['calculation']['regular_tax_table'],'5075')
    def test_missing_document(self):
        d=self.post(id='FIC-V3-19',format='structured').json();self.assertEqual(d['status'],'REVIEW REQUIRED');self.assertFalse(d['return_lines']);self.assertIn('MISSING_DOCUMENT',[i['code'] for i in d['issues']])
    def test_corporate_bridge(self):
        d=self.post(id='FIC-ENG-19',format='structured').json()['calculation']['corporate_review'];self.assertEqual(Decimal(d['book_income'])+Decimal(d['permanent'])+Decimal(d['temporary']),Decimal('78571'))
    def test_auditguard_requires_confirmation(self):
        r=self.post(id='FIC-AG-01',format='structured');self.assertEqual(r.status_code,400)
        d=self.post(id='FIC-AG-01',format='structured',confirm=True).json();self.assertEqual(d['calculation']['corporate_review']['regular_tax'],'1470.00');self.assertEqual(len(d['integration']['accepted_adjustment_ids']),2)
    def test_reject_non_numeric_and_unknown_fields(self):
        for edits in ({'0.wages':'=1+1'},{'0.wages':'-5'},{'0.wages':'10000000000'},{'0.wages':'NaN'},{'ssn':'1234'},{'0.wages':60000}):
            self.assertEqual(self.post(edits=edits).status_code,400)
        self.assertEqual(self.post(private_document='blocked').status_code,400)
    def test_cross_origin(self):
        r=self.c.post('/api/prepare',headers={'Origin':'https://other.invalid'},json={'id':'FIC-V3-01'});self.assertEqual(r.status_code,403)
    def test_request_limit_and_unknown_path(self):
        self.assertEqual(self.c.post('/api/prepare',json={'a':'x'*20000}).status_code,413);self.assertEqual(self.c.get('/requirements.txt').status_code,404);self.assertEqual(self.c.get('/api/demo/UNKNOWN').status_code,404)
    def test_dynamic_xlsx(self):
        for wages,expected in [('60000','5075'),('60050','5081')]:
            r=self.c.post('/api/export/xlsx',json={'id':'FIC-V3-01','format':'pdf','edits':{'0.wages':wages}});self.assertEqual(r.status_code,200);w=load_workbook(io.BytesIO(r.content),read_only=True,data_only=False);rows=list(w['Draft Return Lines'].values);self.assertTrue(any(str(a[1])=='16' and str(a[2])==expected for a in rows));self.assertFalse(w._external_links);self.assertTrue(all(cell.data_type!='f' for ws in w for row in ws for cell in row));w.close()
    def test_zip_package(self):
        r=self.c.post('/api/export/zip',json={'id':'FIC-V3-01','format':'pdf'});self.assertEqual(r.status_code,200)
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            self.assertEqual(set(z.namelist()),{'workpapers.xlsx','return-lines.csv','client-questions.txt','engagement.json','handoff.md'});self.assertIn(b'NOT FOR FILING',z.read('return-lines.csv'))
