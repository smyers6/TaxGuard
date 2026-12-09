import json,csv
from pathlib import Path
from openpyxl import load_workbook
from decimal import Decimal

def dump(obj,path):
    Path(path).write_text(json.dumps(obj,indent=2,default=str,allow_nan=False)+'\n',encoding='utf-8')
def strict_json(s):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d: raise ValueError('Duplicate JSON key: '+k)
            d[k]=v
        return d
    def bad(s): raise ValueError('Non-finite JSON value: '+s)
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad,parse_float=Decimal)
def load(path):
    p=Path(path)
    if p.stat().st_size>20_000_000: raise ValueError('Input too large')
    if p.suffix.lower()=='.json':
        data=strict_json(p.read_text(encoding='utf-8-sig')); data=data if isinstance(data,list) else [data]
    elif p.suffix.lower()=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=['record_json']: raise ValueError('CSV requires one record_json column')
            data=[strict_json(r['record_json']) for r in reader]
    elif p.suffix.lower()=='.xlsx':
        wb=load_workbook(p,read_only=True,data_only=False,keep_links=False)
        try:
            ws=wb['Records']; rows=ws.iter_rows(); first=next(rows,None)
            if not first or [c.value for c in first]!=['record_json']: raise ValueError('Records sheet must have record_json header')
            data=[]
            for row in rows:
                if len(row)!=1 or row[0].data_type=='f' or not isinstance(row[0].value,str): raise ValueError('Only JSON text cells allowed; formulas rejected')
                data.append(strict_json(row[0].value))
        finally: wb.close()
    else: raise ValueError('Use JSON, CSV or XLSX')
    if not data or len(data)>2000: raise ValueError('Require 1–2000 records')
    return data

def load_policy(path):
    p=strict_json(Path(path).read_text())
    if p.get('tax_year')!=2025 or p.get('corporate_rate')!='0.21' or p.get('meal_fraction')!='0.50' or p.get('macrs_first_year')!={'5':'0.20','7':'0.1429'} or p.get('review_policy')!={'require_documentation':True,'unsupported_action':'ESCALATE'}: raise ValueError('Unsupported policy alteration; verified statutory rates and safeguards are locked')
    if p.get('version')!='2025.1': raise ValueError('Unknown policy version')
    return p
