import unittest,json,tempfile,copy
from pathlib import Path
from decimal import Decimal as D
from taxguard.preparation import prepare,regular_tax,extract_text
from taxguard.prep_reporting import workbook
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
BASE=json.loads((ROOT/'data/engagements/FIC-ENG-01.json').read_text())
class PreparationTests(unittest.TestCase):
 def test_engagements(self):
  expected=json.loads((ROOT/'data/engagement_expectations.json').read_text())
  for key,x in expected.items():
   with self.subTest(key=key):
    r=prepare(json.loads((ROOT/'data/engagements'/f'{key}.json').read_text()))
    for k,v in x.items():
     if k=='issue': self.assertIn(v,[i['code'] for i in r['issues']])
     elif k=='corporate': self.assertEqual(r['calculation']['corporate_review']['status'],'READY FOR HUMAN REVIEW')
     elif k=='status': self.assertEqual(r['status'],v)
     else:self.assertEqual(r['calculation'][k],D(v))
 def test_brackets(self):
  for status,amount,expected in [('single',0,'0'),('single',11925,'1192.50'),('single',48475,'5578.50'),('joint',96950,'11157'),('head',17000,'1700'),('separate',375800,'101077.25')]:
   with self.subTest(status=status,amount=amount):self.assertEqual(regular_tax(amount,status),D(expected))
 def test_duplicate(self):
  e=copy.deepcopy(BASE);e['documents']*=2;r=prepare(e);self.assertIn('DUPLICATE',[i['code'] for i in r['issues']]);self.assertFalse(r['return_lines'])
 def test_corrected(self):
  e=copy.deepcopy(BASE);d=copy.deepcopy(e['documents'][0]);d.update(id='DOC-2',corrects='DOC-1');e['documents'].append(d);self.assertFalse(prepare(e)['return_lines'])
 def test_missing_amount(self):
  e=copy.deepcopy(BASE);del e['documents'][0]['wages'];self.assertFalse(prepare(e)['return_lines'])
 def test_bad_year(self):
  e=copy.deepcopy(BASE);e['year']=2026;self.assertFalse(prepare(e)['return_lines'])
 def test_real_rejected(self):
  e=copy.deepcopy(BASE);e['synthetic']=False
  with self.assertRaises(ValueError):prepare(e)
 def test_template(self):self.assertEqual(extract_text('type=W-2\nyear=2025\nwages=50')['wages'],'50')
 def test_template_injection(self):
  with self.assertRaises(ValueError):extract_text('run=anything')
 def test_workbook(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'test.xlsx';r=prepare(BASE);r['client_questions']=['=1+1'];workbook(r,p);w=load_workbook(p);self.assertEqual(w['Client Requests']['A3'].data_type,'s');self.assertEqual(len(w.sheetnames),9);w.close()
 def test_no_line16_below_100k(self):self.assertNotIn('16',[x['line'] for x in prepare(BASE)['return_lines']])
 def test_prior(self):self.assertEqual(prepare(BASE)['prior_comparison'][0]['change'],'5000.00')
