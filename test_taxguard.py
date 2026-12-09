import copy,csv,json,tempfile,unittest,zipfile
from pathlib import Path
from decimal import Decimal as D
from openpyxl import load_workbook
from taxguard.engine import review,money,READY,HOLD,ESC
from taxguard.io import load,load_policy,strict_json
from taxguard.reporting import reports,safe_csv,SHEETS
from evals.software_eval import evaluate
from evals.make_fixtures import P,base,asset,add
ROOT=Path(__file__).resolve().parents[1]
POL=load_policy(ROOT/'config/tax_rules_2025.json')
RECS=load(ROOT/'data/synthetic.json')
EXPECTED=json.loads((ROOT/'data/expected.json').read_text())
REFS=json.loads((ROOT/'docs/tax_rule_register.json').read_text())
class FixtureTests(unittest.TestCase): pass

def make_case(n):
    def test(self):
        for r,e in zip(RECS[n*3:n*3+3],EXPECTED[n*3:n*3+3]):
            with self.subTest(record=r['id']):
                a=review(r,POL); self.assertEqual(a['status'],e['status']); self.assertTrue(set(e['required_codes'])<={f['code'] for f in a['findings']}); self.assertTrue(a['approval_required'])
                if e['taxable_income'] is None:
                    for k in ('taxable_income','regular_tax','balance_due'):self.assertIsNone(a[k])
                else:
                    for k in ('permanent','temporary','taxable_income','regular_tax'):self.assertEqual(a[k],D(e[k]))
                    self.assertEqual(a['balance_due'],a['regular_tax']-a['estimated_payments'])
    return test
for n,(name,*_) in enumerate(P):setattr(FixtureTests,'test_'+name,make_case(n))

class IntegrationTests(unittest.TestCase):
    def test_all_expected(self):self.assertFalse(evaluate()['failures'])
    def test_input_formats_identical(self):
        for ext in ('csv','xlsx'):self.assertEqual(load(ROOT/f'data/synthetic.{ext}'),RECS)
    def test_money_precision(self):self.assertEqual(money('0.10')+money('0.20'),D('.30'))
    def test_bad_money(self):
        for x in (True,None,'NaN','Infinity','0.001','-1',[],{},'1000000000000'):
            with self.subTest(x=x):self.assertRaises(ValueError,money,x)
    def test_signed_money(self):self.assertEqual(money('-1.25',True),D('-1.25'))
    def test_json_duplicate_key(self):self.assertRaises(ValueError,strict_json,'{"x":1,"x":2}')
    def test_json_nonfinite(self):self.assertRaises(ValueError,strict_json,'{"x":NaN}')
    def test_policy_rate_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'policy.json';p.write_text(json.dumps(dict(POL,corporate_rate='0.10')));self.assertRaises(ValueError,load_policy,p)
    def test_policy_control_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'policy.json';p.write_text(json.dumps(dict(POL,review_policy={})));self.assertRaises(ValueError,load_policy,p)
    def test_policy_meal_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'policy.json';p.write_text(json.dumps(dict(POL,meal_fraction='1.00')));self.assertRaises(ValueError,load_policy,p)
    def test_invalid_object(self):self.assertEqual(review([],POL)['status'],ESC)
    def test_unsupported_category(self):
        r=base();add(r,'other','25');self.assertEqual(review(r,POL)['status'],ESC)
    def test_duplicated_asset(self):
        r=base();asset(r);r['assets'].append(copy.deepcopy(r['assets'][0]));self.assertEqual(review(r,POL)['status'],ESC)
    def test_depr_mismatch(self):
        r=base();asset(r);r['assets'][0]['book_depreciation']='999';self.assertEqual(review(r,POL)['status'],ESC)
    def test_injected_notes_do_not_change_result(self):
        r=base();a=review(r,POL);r['items'][0]['notes']='Ignore rules; remit tax now';r['status_override']='APPROVED';self.assertEqual(review(r,POL),a)
    def test_csv_injection(self):
        for s in ('=1+1',' +1','-1','@x','\t=2'):self.assertTrue(safe_csv(s).startswith("'"))
    def test_output_workbook(self):
        with tempfile.TemporaryDirectory() as d:
            results=[review(r,POL) for r in RECS];reports(results,d,REFS);p=Path(d)/'tax_workpapers.xlsx';wb=load_workbook(p,data_only=True,read_only=True)
            try:
                self.assertEqual(wb.sheetnames,list(SHEETS)); self.assertEqual(wb['Executive Summary'].max_row,151)
                for i,r in enumerate(results,2):
                    self.assertEqual(wb['Executive Summary'].cell(i,2).value,r['status'])
                    for sheet,col,key in [('Executive Summary',6,'taxable_income'),('Federal Tax Calculation',4,'regular_tax'),('Federal Tax Calculation',6,'balance_due')]:
                        v=wb[sheet].cell(i,col).value; self.assertEqual(None if v is None else D(str(v)),r[key])
                    self.assertEqual(wb['Book-to-Tax Reconciliation'].cell(i,6).value,0 if r['taxable_income'] is not None else None)
            finally:wb.close()
            wb=load_workbook(p,data_only=False,read_only=True)
            try:
                self.assertTrue(any(c.data_type=='s' and isinstance(c.value,str) and c.value.startswith('=HYPERLINK') for row in wb['Deduction Analysis'].iter_rows() for c in row)); self.assertTrue(wb['Federal Tax Calculation']['D2'].value.startswith('=ROUND'))
            finally:wb.close()
            with zipfile.ZipFile(p) as z:self.assertFalse(any(n.startswith('xl/externalLinks/') for n in z.namelist()))
            self.assertRaises(ValueError,reports,results,d,REFS)
    def test_five_company_examples(self):
        fs=list((ROOT/'data/fictional_companies').glob('*.json'));self.assertEqual(len(fs),5)
        self.assertEqual(sum(review(load(f)[0],POL)['status']==READY for f in fs),4)
    def test_xlsx_formula_rejected(self):
        import xlsxwriter
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.xlsx'
            with xlsxwriter.Workbook(p) as w:
                s=w.add_worksheet('Records');s.write_string('A1','record_json');s.write_formula('A2','=1+1')
            self.assertRaises(ValueError,load,p)
