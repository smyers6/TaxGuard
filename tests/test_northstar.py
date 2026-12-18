import io, json, base64, unittest
from itertools import product
from decimal import Decimal
import openpyxl
from pypdf import PdfReader
import northstar as n
import lab, intake

def report(ext):
    return n.dispatch('/lab/star/'+ext,json.dumps(dict(values=n.BASE,flags=[True]*3,plans=[[890000]+n.BASE[1:]])))

class NorthstarTests(unittest.TestCase):
    def test_bridge(self):
        x=n.model(n.BASE,[True]*3)
        self.assertEqual([x[k] for k in ['book','expenses','perm','temp','net','income','tax','due','delta']],[140000,740000,13000,-8000,5000,145000,30450,6450,1050])
        self.assertEqual(x['effects'],[630,2100,-1680])
    def test_switches(self):
        for flags in product((False,True),repeat=3):
            x=n.model(n.BASE,flags)
            self.assertEqual(x['tax'],29400+sum(v*f for v,f in zip([630,2100,-1680],flags)))
    def test_invalid(self):
        for values in [n.BASE[:-1],[None]*7,[0]+n.BASE[1:],[-1]*7]:
            with self.assertRaises(ValueError): n.model(values,[True]*3)
    def test_wb(self):
        b=report('xlsx')
        w=openpyxl.load_workbook(io.BytesIO(b),data_only=True)
        self.assertEqual(len(w.sheetnames),12)
        self.assertEqual([w['Summary']['B'+str(i)].value for i in range(4,9)],[145000,30450,6450,0,1050])
        self.assertEqual(w['Planning']['C6'].value,32550)
        self.assertEqual(openpyxl.load_workbook(io.BytesIO(b))['Bridge']['B7'].value,'=SUM(B3:B6)')
    def test_pdf(self):
        doc=PdfReader(io.BytesIO(report('pdf')))
        text=' '.join(page.extract_text() for page in doc.pages)
        for phrase in ['30,450.00','6,450.00','DRAFT','PLANNING','REVIEW','32,550.00']:
            self.assertIn(phrase,text)
    def test_register(self):
        for k,v in enumerate(['3000.00','6000.00','-22000.00']):
            self.assertEqual(lab.route('/lab/treatment',json.dumps(dict(kind=k,book='6000',tax='28000')))['value'],v)
    def test_intake(self):
        b=io.BytesIO()
        w=openpyxl.Workbook()
        w.active.append(['Account','2025','2024'])
        w.active.append(['Revenue',880000,850000])
        w.create_sheet('Costs').append(['Operating expenses',704000])
        w.save(b)
        for ext,data in [('xlsx',b.getvalue()),('csv',b'Account,2025\nRevenue,880000\nOperating expenses,704000\n'),('pdf',lab.pdf({'Statement':[['Revenue',Decimal('880000')],['Operating expenses',Decimal('704000')]]}))]:
            result=intake.extract({'bytes':base64.b64encode(data),'file':'test.'+ext})
            self.assertTrue(result['rows'],ext)
            self.assertTrue(all(not r['accepted'] for r in result['rows']))

