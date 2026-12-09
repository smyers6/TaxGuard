"""Local reports, with inert user strings and cached independent formula results."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import csv
import xlsxwriter
from .io import dump, strict_json

SHEETS = {
    'Executive Summary': ['Company','Status','Book income','Known permanent','Known temporary','Preliminary taxable income','Regular tax','Estimated payments','Balance due (negative = overpayment)','Exceptions','Reviewer','Policy','Skill'],
    'Trial Balance': ['Company','Line ID','Category','Kind','Amount','Signed book effect','Evidence'],
    'Book-to-Tax Reconciliation': ['Company','Book income','Known permanent','Known temporary','Preliminary taxable income','Reconciliation check','Book tie','Status'],
    'Deduction Analysis': ['Company','Line ID','Kind','Category','Book amount','Supported tax amount','Adjustment','Difference','Rule','Evidence'],
    'Fixed Assets': ['Company','Asset ID','Cost','Book depreciation','Tax depreciation','Adjusted tax basis','Evidence','Rule'],
    'Federal Tax Calculation': ['Company','Taxable income','Regular rate','Regular tax','Estimated payments','Balance due','Status','Limitation'],
    'Exception Register': ['Company','Exception code','Item','Risk','Rule','Finding','Action','Owner'],
    'Tax Rule References': ['Rule','Authority','Year','URL','Treatment','Scope / evidence','Verified'],
    'Review Checklist': ['Company','Control','Item','Result','Rule','Detail','Human approval required'],
}
MONEY={'Executive Summary':{2,3,4,5,6,7,8},'Trial Balance':{4,5},'Book-to-Tax Reconciliation':{1,2,3,4,5},'Deduction Analysis':{4,5,6},'Fixed Assets':{2,3,4,5},'Federal Tax Calculation':{1,3,4,5}}

def safe_csv(v):
    if v is None:return ''
    if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')):return "'"+v
    return v

def tables(results,refs):
    t={name:[] for name in SHEETS}
    for r in results:
        i=r['id']; s=r['status']; b=r['book_income']; p=r['permanent']; q=r['temporary']; x=r['taxable_income']; tax=r['regular_tax']; pay=r['estimated_payments']; due=r['balance_due']
        t['Executive Summary'].append([i,s,b,p,q,x,tax,pay,due,len(r['findings']),r['owner'],r['policy_version'],r['skill_version']])
        t['Book-to-Tax Reconciliation'].append([i,b,p,q,x, x-b-p-q if x is not None else None,r['book_tie'],s])
        t['Federal Tax Calculation'].append([i,x,Decimal('.21'),tax,pay,due,s,'Regular tax only; not a return' if x is not None else 'Withheld pending resolution'])
        for a in r['trial_balance']:t['Trial Balance'].append([i]+[a[k] for k in ['id','category','kind','amount','book_effect','evidence']])
        for a in r['lines']:t['Deduction Analysis'].append([i]+[a[k] for k in ['id','kind','category','book','tax','adjustment','difference','rule','evidence']])
        for a in r['assets']:t['Fixed Assets'].append([i]+[a[k] for k in ['id','cost','book','tax','adjusted_basis','evidence','rule']])
        for a in r['findings']:t['Exception Register'].append([i,a['code'],a['item'],a['level'],a['rule'],a['message'],a['action'],a['owner']])
        for a in r['controls']:t['Review Checklist'].append([i]+[a[k] for k in ['code','item','result','rule','detail']]+[True])
    t['Tax Rule References']=[[a[k] for k in ['id','authority','year','url','treatment','scope','verified']] for a in refs]
    return t

def reports(results,out,refs):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError('Output directory must be empty; preserve existing reports')
    dump(results,out/'review.json'); t=tables(results,refs)
    with xlsxwriter.Workbook(out/'tax_workpapers.xlsx',{'strings_to_formulas':False,'strings_to_urls':False}) as wb:
        wb.set_properties({'title':'TaxGuard AI | Synthetic tax review','author':'TaxGuard AI','comments':'Educational prototype; no filing approval'})
        header=wb.add_format({'bold':True,'bg_color':'#18334C','font_color':'#FFFFFF','text_wrap':True,'valign':'vcenter','bottom':1})
        cash=wb.add_format({'num_format':'#,##0.00;[Red](#,##0.00);–','valign':'top'})
        normal=wb.add_format({'valign':'top'}); wrap=wb.add_format({'text_wrap':True,'valign':'top'}); rate=wb.add_format({'num_format':'0%'})
        for name,columns in SHEETS.items():
            ws=wb.add_worksheet(name); ws.hide_gridlines(2); ws.freeze_panes(1,1); ws.set_row(0,32)
            ws.write_row(0,0,columns,header); rows=t[name]
            for j,col in enumerate(columns):ws.set_column(j,j,min(50,max(16,len(col)+2,38 if col in ('Finding','Action','Detail','Scope / evidence','Treatment','Evidence','URL','Limitation') else 0)))
            for n,row in enumerate(rows,1):
                for j,v in enumerate(row):
                    fmt=cash if j in MONEY.get(name,set()) else rate if name=='Federal Tax Calculation' and j==2 else wrap if columns[j] in ('Finding','Action','Detail','Scope / evidence','Treatment','Evidence','URL','Limitation') else normal
                    if v is None:ws.write_blank(n,j,None,fmt)
                    elif isinstance(v,bool):ws.write_boolean(n,j,v,fmt)
                    elif isinstance(v,(Decimal,int)):ws.write_number(n,j,float(v),fmt)
                    else:ws.write_string(n,j,str(v)[:32767],fmt)
                # Formulas generated only by the application, never user strings. Cache verified Decimal result.
                if name=='Book-to-Tax Reconciliation' and row[4] is not None:
                    k=n+1; ws.write_formula(n,5,f'=ROUND(E{k}-SUM(B{k}:D{k}),2)',cash,float(row[5]))
                if name=='Federal Tax Calculation' and row[3] is not None:
                    k=n+1; ws.write_formula(n,3,f'=ROUND(B{k}*C{k},2)',cash,float(row[3])); ws.write_formula(n,5,f'=ROUND(D{k}-E{k},2)',cash,float(row[5]))
                if name in ('Exception Register','Tax Rule References','Review Checklist'):ws.set_row(n,45)
            ws.autofilter(0,0,max(1,len(rows)),len(columns)-1)
            if name=='Executive Summary':
                for value,color in [('ESCALATE','#FCE0DD'),('HOLD','#FFF0CB'),('READY FOR HUMAN REVIEW','#DBEFE6')]:
                    ws.conditional_format(1,1,max(1,len(rows)),1,{'type':'text','criteria':'containing','value':value,'format':wb.add_format({'bg_color':color})})
    for name in ('Executive Summary','Exception Register','Deduction Analysis'):
        with (out/(name.lower().replace(' ','_')+'.csv')).open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(SHEETS[name]);w.writerows([[safe_csv(v) for v in row] for row in t[name]])
    counts=Counter(r['status'] for r in results); codes=Counter(f['code'] for r in results for f in r['findings'])
    # No untrusted prose in management output.
    (out/'management_summary.md').write_text('# Synthetic corporate tax review\n\nNot a tax return or final liability. All records require human review. Known adjustments may be incomplete for held/escalated cases. No aggregate tax liability across unrelated companies.\n\n'+f'Companies reviewed: {len(results)}\n\n'+'\n'.join(f'- {k}: {v}' for k,v in sorted(counts.items()))+'\n\n## Findings by code\n\n'+'\n'.join(f'- {k}: {v}' for k,v in sorted(codes.items()))+'\n',encoding='utf-8')
