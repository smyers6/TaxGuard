"""Checks for the static Python worker boundary, separate from FastAPI."""
import io
import unittest
import zipfile
from decimal import Decimal
from openpyxl import load_workbook
from browser_api import catalog, prepare, make_export

class StaticDemo(unittest.TestCase):
    def test_all_fixtures(self):
        self.assertEqual(len(catalog()),27)
        for entry in catalog():
            with self.subTest(case=entry['id']):
                result=prepare({'id':entry['id'],'confirm':True})
                self.assertTrue(result['status'])

    def test_correction_isolation(self):
        for fmt in ['csv','xlsx','pdf','txt','json']:
            payload={'id':'FIC-V3-01','format':fmt}
            r=prepare(dict(payload,edits={'0.wages':'60010'}))
            self.assertEqual(r['calculation']['taxable_income'],Decimal(44260))
            self.assertEqual(prepare(payload)['calculation']['taxable_income'],Decimal(44250))

    def test_reject_formula_and_unknown_fields(self):
        for edit in [{'0.wages':'=1+2'},{'0.wages':'-5'},{'file':'100'},{'0.wages':'100.002'}]:
            with self.assertRaises(ValueError):
                prepare({'id':'FIC-V3-01','edits':edit})

    def test_mapping_confirmation(self):
        with self.assertRaises(ValueError):
            prepare({'id':'FIC-AG-01'})
        self.assertIn('integration',prepare({'id':'FIC-AG-01','confirm':True}))

    def test_bridge(self):
        c=prepare({'id':'FIC-ENG-19'})['calculation']['corporate_review']
        self.assertEqual(c['book_income']+c['permanent']+c['temporary'],c['taxable_income'])
        self.assertEqual(c['regular_tax'],Decimal('16499.91'))

    def test_exports(self):
        for key in ['FIC-ENG-19','FIC-V3-01','FIC-AG-01','FIC-V3-19']:
            p={'id':key,'confirm':True}
            with zipfile.ZipFile(io.BytesIO(make_export(p,'zip'))) as archive:
                self.assertIsNone(archive.testzip())
                wb=load_workbook(io.BytesIO(archive.read('workpapers.xlsx')))
                self.assertFalse(wb._external_links)
                self.assertIn('Source Index',wb.sheetnames)
                self.assertFalse(any(cell.data_type=='f' for sheet in wb for row in sheet for cell in row))
