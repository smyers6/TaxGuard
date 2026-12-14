"""TaxGuard v3: narrowly supported synthetic 2025 document-to-draft workflow.
No external services, filing, or automated approval. All calculations are Decimal.
"""
from collections import Counter, defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import csv, hashlib, io, json, re, argparse, copy, zipfile
from .io import strict_json, dump
from .engine import money
from .preparation import prepare, regular_tax, STD, LABEL, ROOT

IRS='https://www.irs.gov/instructions/i1040gi'
# Transcribed selected published 2025 rows: [lower, upper, single, joint, separate, head].
TABLE=[(0,5,0,0,0,0),(5,15,1,1,1,1),(15,25,2,2,2,2),(25,50,4,4,4,4),(50,75,6,6,6,6),
(25000,25050,2765,2526,2765,2663),(25050,25100,2771,2532,2771,2669),(25100,25150,2777,2538,2777,2675),(25150,25200,2783,2544,2783,2681),(25200,25250,2789,2550,2789,2687),(25250,25300,2795,2556,2795,2693),(25300,25350,2801,2562,2801,2699),(25350,25400,2807,2568,2807,2705),(25400,25450,2813,2574,2813,2711),(25450,25500,2819,2580,2819,2717),(25500,25550,2825,2586,2825,2723),(25550,25600,2831,2592,2831,2729),(25600,25650,2837,2598,2837,2735),
(44000,44050,5045,4806,5045,4943),(44050,44100,5051,4812,5051,4949),(44100,44150,5057,4818,5057,4955),(44150,44200,5063,4824,5063,4961),(44200,44250,5069,4830,5069,4967),(44250,44300,5075,4836,5075,4973),(44300,44350,5081,4842,5081,4979),
(67750,67800,9825,7656,9825,8086),(67800,67850,9836,7662,9836,8097),(67850,67900,9847,7668,9847,8108),(67900,67950,9858,7674,9858,8119),(67950,68000,9869,7680,9869,8130),(68000,68050,9880,7686,9880,8141),(68050,68100,9891,7692,9891,8152),(68100,68150,9902,7698,9902,8163),(68150,68200,9913,7704,9913,8174),
(99950,100000,16909,11823,16909,15170)]
COL={'single':2,'joint':3,'separate':4,'head':5}
FIELDS={'W-2':{'1':'wages','2':'withholding','3':'social_security_wages'},'1099-INT':{'1':'interest','4':'withholding'},'1099-DIV':{'1a':'ordinary_dividends','1b':'qualified_dividends','4':'withholding'},'1099-NEC':{'1':'receipts'},'expense-summary':{'expenses':'expenses'},'estimated-payments':{'payments':'payments'}}
SAFE_ID=re.compile(r'(?:DOC|FIC)-[A-Z0-9-]{1,40}\Z')
SUPPORTED_EXT={'.pdf','.txt','.json','.csv','.xlsx'}
def whole(x): return D(x).quantize(D('1'),rounding=ROUND_HALF_UP)
def table_tax(amount,status):
    """Exact lookup only for transcribed, source-checked bands; no interpolation."""
    amount=money(amount)
    if status not in COL: raise ValueError('Filing status unsupported')
    if amount!=whole(amount): raise ValueError('Whole dollar worksheet required')
    for row in TABLE:
        if row[0]<=amount<row[1]: return D(row[COL[status]])
    return None

def identify(raw,ext):
    """Read only explicitly marked synthetic templates; no OCR, arbitrary form inference or macros."""
    if len(raw)>2_000_000: raise ValueError('Document exceeds 2 MB')
    if ext=='.pdf':
        from pypdf import PdfReader
        p=PdfReader(io.BytesIO(raw),strict=True)
        if p.is_encrypted or len(p.pages)!=1: raise ValueError('Only unencrypted one-page synthetic template PDFs')
        if p.get_fields(): raise ValueError('Arbitrary interactive forms not supported')
        text=p.pages[0].extract_text() or ''; method='PDF text page 1'
    elif ext=='.txt': text=raw.decode('utf-8'); method='text template'
    elif ext=='.json':
        obj=strict_json(raw.decode()); method='JSON template'; text=None
    elif ext=='.csv':
        reader=csv.reader(io.StringIO(raw.decode('utf-8-sig'))); rows=list(reader)
        if not rows or rows[0]!=['field','value'] or any(len(r)!=2 for r in rows[1:]): raise ValueError('Expected field,value template')
        text='\n'.join(f'{k}={v}' for k,v in rows[1:]); method='CSV field/value'
    elif ext=='.xlsx':
        from openpyxl import load_workbook
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>10_000_000: raise ValueError('Expanded workbook too large')
        w=load_workbook(io.BytesIO(raw),read_only=True,data_only=False,keep_links=False)
        try:
            if w.sheetnames!=['Document']: raise ValueError('Expected Document worksheet only')
            rows=[]
            for row in w['Document'].iter_rows():
                if len(rows)>100 or len(row)!=2 or any(c.data_type=='f' or c.value is None for c in row): raise ValueError('Only two-column literal template cells')
                rows.append([str(c.value) for c in row])
            if not rows or rows[0]!=['field','value']: raise ValueError('Expected field,value header')
            text='\n'.join(f'{k}={v}' for k,v in rows[1:]); method='XLSX Document field/value'
        finally: w.close()
    else: raise ValueError('Unsupported format')
    if text is not None:
        obj={}
        for line in text.splitlines():
            if not line.strip(): continue
            if '=' not in line: raise ValueError('Unrecognized synthetic document line')
            k,v=(x.strip() for x in line.split('=',1))
            if k in obj: raise ValueError('Duplicate field')
            obj[k]=v
    if not isinstance(obj,dict) or not (obj.get('synthetic') is True or obj.get('synthetic')=='true'): raise ValueError('Explicit synthetic marker required')
    if str(obj.get('year'))!='2025': raise ValueError('Only tax year 2025 supported')
    for k,prefix in [('id','DOC-'),('client','FIC-')]:
        if not isinstance(obj.get(k),str) or not obj[k].startswith(prefix) or not SAFE_ID.fullmatch(obj[k]): raise ValueError('Invalid synthetic identifier')
    typ=obj.get('type'); fields=FIELDS.get(typ,{}) if isinstance(typ,str) else {}
    allowed={'synthetic','id','client','type','year','corrects','deductibility_confirmed'}|{f'box.{k}' for k in fields}
    if not fields or set(obj)-allowed: raise ValueError('Unsupported type or fields; manual review')
    doc={'id':obj['id'],'type':typ,'year':2025}; provenance=[]
    for box,key in fields.items():
        k='box.'+box
        if k not in obj: raise ValueError('Missing field '+k)
        if isinstance(obj[k],str) and not re.fullmatch(r'\d{1,12}(?:\.\d{1,2})?',obj[k]): raise ValueError('Invalid amount '+k)
        v=money(obj[k]); doc[key]=str(v); provenance.append({'document':obj['id'],'field':key,'box':box,'original':str(obj[k]),'amount':str(v),'method':method,'location':('page 1 / ' if ext=='.pdf' else '')+k})
    if 'corrects' in obj:
        if not isinstance(obj['corrects'],str) or not obj['corrects'].startswith('DOC-') or not SAFE_ID.fullmatch(obj['corrects']): raise ValueError('Invalid corrected-document reference')
        doc['corrects']=obj['corrects']
    if typ=='expense-summary': doc['deductibility_confirmed']=obj.get('deductibility_confirmed') in (True,'true')
    return {'client':obj['client'],'document':doc,'provenance':provenance,'sha256':hashlib.sha256(raw).hexdigest(),'method':method}

def intake(e,extracted):
    """Retain all versions; only explicitly confirmed correction replaces original."""
    if not isinstance(e,dict) or e.get('synthetic') is not True or not isinstance(e.get('id'),str) or not e['id'].startswith('FIC-') or not SAFE_ID.fullmatch(e['id']): raise ValueError('Synthetic engagement required')
    if not isinstance(extracted,list) or len(extracted)>100: raise ValueError('Document list limit')
    issues=[]; register=[]; docs={}; seen_hash=set(); trace=[]
    def issue(code,detail): issues.append({'code':code,'detail':detail})
    for x in extracted:
        d=x['document']; k=d['id']; row={'id':k,'type':d['type'],'year':d['year'],'sha256':x['sha256'],'status':'active candidate','method':x['method']}; register.append(row)
        if x['client']!=e['id']: issue('CLIENT_MISMATCH','Document belongs to another synthetic engagement'); row['status']='blocked'; continue
        if x['sha256'] in seen_hash: row['status']='exact duplicate excluded'; continue
        seen_hash.add(x['sha256'])
        if k in docs: issue('CONFLICT','Conflicting document ID '+k); row['status']='blocked'; continue
        docs[k]=x
    replaced=set(); resolved=set(); corrections=defaultdict(list)
    for k,x in docs.items():
        if 'corrects' in x['document']: corrections[x['document']['corrects']].append(k)
    confirmations=e.get('confirmed_corrections',{})
    if not isinstance(confirmations,dict): raise ValueError('Invalid correction confirmations')
    for old,ids in corrections.items():
        new=ids[0]; d=docs[new]['document']
        if len(ids)!=1 or old not in docs or old==new or old in {i for a in corrections.values() for i in a} or docs[old]['document']['type']!=d['type'] or confirmations.get(old)!=new:
            issue('CORRECTED','Confirm one valid replacement for '+old); continue
        replaced.add(old); resolved.add(new)
    active=[]
    for k,x in docs.items():
        if k in replaced: continue
        d=copy.deepcopy(x['document'])
        if 'corrects' in d and k not in resolved: continue
        d.pop('corrects',None); active.append(d); trace+=x['provenance']
    for row in register:
        if row['status']=='active candidate': row['status']='superseded' if row['id'] in replaced else 'active' if row['id'] in {d['id'] for d in active} else 'unresolved correction'
    expected=e.get('expected_documents')
    if not isinstance(expected,list) or any(not isinstance(t,str) for t in expected): raise ValueError('Expected document checklist required')
    required=Counter(expected); declared=e.get('income_sources',[])
    if not isinstance(declared,list) or any(not isinstance(t,str) for t in declared): raise ValueError('Invalid income sources')
    for t in declared: required[t]=max(1,required[t])
    if required['1099-NEC']: required['expense-summary']=max(1,required['expense-summary'])
    actual=Counter(d['type'] for d in active)
    for t,n in (required-actual).items(): issue('MISSING_DOCUMENT',f'Obtain {n} additional {t} document(s)')
    return active,register,trace,issues,list(required.elements())

def prepare_v3(e,extracted=None):
    if not isinstance(e,dict) or e.get('synthetic') is not True: raise ValueError('Synthetic engagement required')
    e=copy.deepcopy(e); register=[]; source=[]; issues=[]
    if extracted is not None:
        active,register,source,issues,required=intake(e,extracted); e['documents']=active; e['expected_documents']=required
    if extracted is None and isinstance(e.get('expected_documents'),list) and isinstance(e.get('documents'),list):
        required=Counter(e['expected_documents']); declared=e.get('income_sources',[])
        if not isinstance(declared,list) or any(not isinstance(t,str) for t in declared): raise ValueError('Invalid income sources')
        for t in declared: required[t]=max(1,required[t])
        if required['1099-NEC']: required['expense-summary']=max(1,required['expense-summary'])
        actual=Counter(d.get('type') for d in e['documents'] if isinstance(d,dict) and isinstance(d.get('type'),str))
        for t,n in (required-actual).items(): issues.append({'code':'MISSING_DOCUMENT','detail':f'Obtain {n} additional {t} document(s)'})
        e['expected_documents']=list(required.elements())
    r=prepare(e); r['version']='3.0.0'; r['document_register']=register or r['document_register']; r['source_index']=source or r['source_index']; r['issues']+=issues
    if issues: r['return_lines']=[]; r['calculation']={}; r['status']='REVIEW REQUIRED'
    # Preserve the v2 engine; extend only confirmed simple ordinary-income cases.
    if not r['issues'] and e.get('entity')=='individual':
        c=r['calculation']; lines={x['line']:x for x in r['return_lines']}
        if e.get('whole_dollar_confirmed') is True and all(money(x['amount'])==whole(money(x['amount'])) for x in r['source_index']):
            tax=table_tax(c['taxable_income'],e['filing_status'])
            if tax is not None:
                doc=e['documents']; wa=sum((money(x['withholding']) for x in doc if x['type']=='W-2'),D(0)); other=sum((money(x['withholding']) for x in doc if x['type'] in ('1099-INT','1099-DIV')),D(0)); est=sum((money(x['payments']) for x in doc if x['type']=='estimated-payments'),D(0)); paid=wa+other+est
                vals={'16':tax,'24':tax,'25a':wa,'25b':other,'25d':wa+other,'26':est,'33':paid,'34':max(D(0),paid-tax),'37':max(D(0),tax-paid)}
                for n,v in vals.items(): r['return_lines'].append({'form':'1040','line':n,'amount':str(v),'source':[x['id'] for x in doc],'rule':'IND2025-TABLE' if n in ('16','24','34','37') else 'IND2025-PAYMENTS','status':'pending human review'})
                c.pop('estimated_balance',None); c.update(regular_tax_table=tax,table_overpayment=max(D(0),paid-tax),table_balance_due=max(D(0),tax-paid)); r['status']='PARTIAL DRAFT — VERIFIED TAX TABLE BAND'; r['limitations'].append('Line 16 uses selected verified IRS tax-table band; remaining return eligibility and all omitted fields require human review.')
        if 'regular_tax_table' not in c: r['limitations'].append('No verified tax-table row or whole-dollar confirmation; line 16 omitted.')
    # Explicit dependencies on original evidence and prior calculation lines.
    dependencies={'1a':['wages'],'2b':['interest'],'3b':['ordinary_dividends'],'9':['1040:1a','1040:2b','1040:3b'],'11a':['1040:9'],'11b':['1040:11a'],'12e':['confirmed filing status','standard deduction eligibility'],'15':['1040:11b','1040:12e'],'16':['1040:15','verified tax table band','filing status'],'24':['1040:16','confirmed no additional taxes or credits'],'25a':['W-2 withholding'],'25b':['1099 withholding'],'25d':['1040:25a','1040:25b'],'26':['estimated payments'],'33':['1040:25d','1040:26'],'34':['1040:33','1040:24'],'37':['1040:24','1040:33']}
    for x in r['return_lines']:
        x.update(tax_year=e['year'],calculation_id=x['form']+':'+x['line'],workpaper='Draft Return Lines',authority=IRS if x['form']=='1040' else 'https://www.irs.gov/instructions/i1120',dependencies=dependencies.get(x['line'],['corporate_review']) if x['form']=='1040' else ['corporate_review'])
    r['review_checks']=review_result(r,e)
    if any(not x['pass'] for x in r['review_checks']): r['status']='REVIEW REQUIRED'; r['return_lines']=[]; r['calculation']={}; r['issues'].append({'code':'INDEPENDENT_REVIEW','detail':'Independent consistency check failed'})
    r['client_questions']=[i['detail'] for i in r['issues']]; r['input_fingerprint']=hashlib.sha256(json.dumps(e,sort_keys=True,default=str).encode()).hexdigest(); r['reviewer_notes']=[{'id':'NOTE-'+str(i+1),'code':x['code'],'status':'open','detail':x['detail']} for i,x in enumerate(r['issues'])]; return r

def review_result(r,e):
    """Independent arithmetic and provenance checks; not an independent professional tax opinion."""
    checks=[]
    def ck(name,ok): checks.append({'check':name,'pass':bool(ok)})
    rows=r['return_lines']; keys=[(x['form'],x['line']) for x in rows]; ck('unique return lines',len(keys)==len(set(keys))); ck('blocked return lines absent',not(r['issues'] and rows));
    if not rows: return checks
    if e['entity']=='individual':
        values={x['line']:money(x['amount']) for x in rows}; by=defaultdict(lambda:D(0))
        for x in e['documents']:
            for k in ('wages','interest','ordinary_dividends','withholding','payments'):
                if k in x: by[k]+=money(x[k])
        ck('income source tie',values['1a']==by['wages'] and values['2b']==by['interest'] and values['3b']==by['ordinary_dividends']); ck('AGI tie',values['9']==values['11a']==values['11b']==sum((by[k] for k in ('wages','interest','ordinary_dividends')),D(0))); ck('standard deduction tie',values['12e']==STD[e['filing_status']]); ck('taxable income tie',values['15']==max(D(0),values['11b']-values['12e'])); ck('source identifiers exist',all(set(x['source'])<={d['id'] for d in e['documents']} for x in rows))
        if '16' in values:
            ck('tax table range',any(a<=values['15']<b and values['16']==row[COL[e['filing_status']]] for row in TABLE for a,b in [row[:2]])); ck('payment tie',values['33']==by['withholding']+by['payments']==values['25d']+values['26']); ck('balance tie',values['34']-values['37']==values['33']-values['24'] and not(values['34'] and values['37'])); ck('total tax tie',values['24']==values['16'])
    elif e['entity']=='domestic_c_corp':
        c=r['calculation']['corporate_review']; ck('corporate reconciliation',D(c['book_income'])+D(c['permanent'])+D(c['temporary'])==D(c['taxable_income'])); ck('corporate regular tax',D(c['regular_tax'])==(D(c['taxable_income'])*D('.21')).quantize(D('.01'),rounding=ROUND_HALF_UP))
    return checks

def rollforward(prior,current_year=2025):
    if current_year!=2025 or not isinstance(prior,list): raise ValueError('Only verified year 2025')
    result=[]; seen=set()
    for x in prior:
        if x.get('year')!=2024 or x.get('id') in seen or not isinstance(x.get('id'),str): raise ValueError('Invalid prior-year record')
        seen.add(x['id']); result.append({'id':x['id'],'category':x.get('category'),'prior_year':2024,'prior_closing':str(money(x['closing'],True)),'current_year':2025,'proposed_opening':str(money(x['closing'],True)),'confirmed_opening':None,'status':'reconfirm before use'})
    return result

def compare_deduction(wages,itemized,status,confirmed=False):
    if confirmed is not True: raise ValueError('Confirm itemized amount and eligibility independently')
    wages=money(wages); itemized=money(itemized)
    if status not in STD: raise ValueError('Invalid status')
    out=[]
    for kind,amount in [('standard',D(STD[status])),('itemized',itemized)]:
        taxable=max(D(0),wages-amount); out.append({'scenario':kind,'deduction':str(amount),'taxable':str(taxable),'regular_bracket_estimate':str(regular_tax(taxable,status)),'limitation':'Illustrative only, not IRS tax table; no other tax issues evaluated'})
    return out

def load_documents(directory):
    p=Path(directory); out=[]
    for f in sorted(p.iterdir()):
        if f.is_symlink() or not f.is_file() or f.suffix.lower() not in SUPPORTED_EXT or f.stat().st_size>2_000_000: raise ValueError('Unsupported or unsafe source file')
        out.append(identify(f.read_bytes(),f.suffix.lower()))
    return out

def export(r,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=False); dump(r,out/'engagement.json')
    from .prep_reporting import workbook
    workbook(r,out/'workpapers.xlsx')
    (out/'client-questions.txt').write_text(LABEL+'\nDraft — do not send\n'+'\n'.join(r['client_questions'] or ['Confirm completeness and review all omitted fields.']),encoding='utf-8')
    with (out/'return-lines.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f); writer.writerow([LABEL]); writer.writerow(['form','line','amount','source','rule']); writer.writerows([x['form'],x['line'],x['amount'],','.join(x['source']),x['rule']] for x in r['return_lines'])
    (out/'handoff.md').write_text('# '+LABEL+'\n\nStatus: '+r['status']+'\n\nAll review approvals pending.\n\n'+ '\n'.join('- '+x['check']+': '+('PASS' if x['pass'] else 'FAIL') for x in r['review_checks']),encoding='utf-8')

def main():
    p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('--documents'); p.add_argument('--out',required=True); a=p.parse_args(); src=Path(a.input)
    if src.stat().st_size>2_000_000: raise ValueError('Engagement too large')
    e=strict_json(src.read_text(encoding='utf-8')); r=prepare_v3(e,load_documents(a.documents) if a.documents else None); export(r,a.out); print(r['status'])
if __name__=='__main__': main()
