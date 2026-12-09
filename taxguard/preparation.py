"""Synthetic calendar-2025 intake and partial return worksheets. No filing."""
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from collections import Counter
import argparse, json, re
from .engine import money, review, READY
from .io import strict_json, load_policy, dump
ROOT=Path(__file__).resolve().parents[1]
LABEL='DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING'
STD={'single':15750,'joint':31500,'separate':15750,'head':23625}
LIMITS={'single':[11925,48475,103350,197300,250525,626350], 'joint':[23850,96950,206700,394600,501050,751600], 'separate':[11925,48475,103350,197300,250525,375800], 'head':[17000,64850,103350,197300,250500,626350]}
RATES=list(map(D,['.10','.12','.22','.24','.32','.35','.37']))
FIELDS={'W-2':('wages','withholding','social_security_wages'),'1099-INT':('interest','withholding'),'1099-DIV':('ordinary_dividends','qualified_dividends','withholding'),'1099-NEC':('receipts',),'expense-summary':('expenses',),'estimated-payments':('payments',)}
RECOGNIZED=set(FIELDS)|{'1099-MISC','1099-B','1099-R','1099-G','1099-K','SSA-1099','1098','1098-T','1095-A','K-1','prior-return','trial-balance','balance-sheet','general-ledger','fixed-assets','payroll','bank-statement','ownership','deduction-support'}
SOURCE='https://www.irs.gov/instructions/i1040gi'

def q(x): return x.quantize(D('.01'),rounding=ROUND_HALF_UP)
def regular_tax(taxable,status):
    """Marginal bracket estimate, NOT IRS tax-table lookup."""
    taxable=money(taxable); lo=D(0); total=D(0)
    for hi,rate in zip([*LIMITS[status],D('Infinity')],RATES):
        total+=max(D(0),min(taxable,D(hi))-lo)*rate
        if taxable<=hi: break
        lo=D(hi)
    return q(total)

def extract_text(text):
    """Only explicit synthetic key=value template, not arbitrary IRS PDF layout."""
    obj={}; allowed={'id','type','year','corrects',*{f for fs in FIELDS.values() for f in fs}}
    for line in text.splitlines():
        if not line.strip(): continue
        if '=' not in line: raise ValueError('Unsupported template line')
        k,v=line.split('=',1); k=k.strip(); v=v.strip()
        if k not in allowed or k in obj: raise ValueError('Unknown or duplicate field')
        obj[k]=int(v) if k=='year' else v
    return obj

def prepare(e):
    if not isinstance(e,dict) or e.get('synthetic') is not True: raise ValueError('Synthetic engagements only')
    cid=e.get('id');
    if not isinstance(cid,str) or not re.fullmatch(r'FIC-[A-Z0-9-]{1,40}',cid): raise ValueError('Use a synthetic FIC identifier')
    issues=[]; reg=[]; trace=[]; totals={}; lines=[]; calc={}; comparisons=[]
    def issue(code,detail): issues.append({'code':code,'detail':detail})
    def line(form,n,value,refs,rule): lines.append({'form':form,'line':n,'amount':str(value),'source':refs,'rule':rule,'status':'pending human review'})
    def add(key,val,ref): totals[key]=totals.get(key,D(0))+val; trace.append({'field':key,'amount':str(val),'document':ref,'location':key,'method':'structured input'})
    if type(e.get('year')) is not int or e['year']!=2025: issue('YEAR','Only calendar 2025 supported')
    kind=e.get('entity'); status=e.get('filing_status'); docs=e.get('documents',[])
    if not isinstance(docs,list): raise ValueError('documents must be a list')
    if e.get('scope_reviewed') is not True: issue('SCOPE','Reviewer must confirm scope and absence of other tax issues')
    if e.get('special_issues')!=[]: issue('SPECIAL','Professional research required for listed or unspecified special issues')
    valid=[d for d in docs if isinstance(d,dict)]; ids=Counter(str(d.get('id')) for d in valid); replaced=set()
    for d in valid:
        if d.get('corrects') is not None:
            issue('CORRECTED','Reconcile original and corrected document manually'); replaced.add(str(d.get('corrects')))
    seen_types=set()
    for d in docs:
        if not isinstance(d,dict): issue('DOCUMENT','Invalid document'); continue
        ref=d.get('id'); typ=d.get('type'); row={'id':ref,'type':typ,'year':d.get('year'),'status':'review pending'}; reg.append(row)
        if not isinstance(ref,str) or not re.fullmatch(r'DOC-[A-Z0-9-]{1,40}',ref) or ids[str(ref)]!=1: issue('DUPLICATE','Missing, invalid or repeated document ID'); continue
        if type(d.get('year')) is not int or d.get('year')!=2025: issue('DOC_YEAR','Document year mismatch'); continue
        if not isinstance(typ,str) or typ not in RECOGNIZED: issue('UNKNOWN_DOC','Unknown document type'); continue
        seen_types.add(typ)
        if typ not in FIELDS: issue('UNSUPPORTED_DOC',f'{typ} requires reviewer interpretation'); continue
        if ref in replaced or d.get('corrects') is not None: continue
        try: amounts={k:money(d[k]) for k in FIELDS[typ]}
        except (ValueError,KeyError,ArithmeticError): issue('MISSING_FIELD',f'{ref}: missing or invalid amount'); continue
        if typ=='W-2' and amounts['social_security_wages']>D(176100): issue('WAGE_CAP','Review reported Social Security wages'); continue
        if typ=='1099-DIV' and amounts['qualified_dividends']!=0: issue('PREFERENTIAL','Qualified dividend tax calculation unsupported')
        if typ=='expense-summary' and d.get('deductibility_confirmed') is not True: issue('EXPENSE_REVIEW','Confirm current deductible expenses, no limitations or capital items')
        for k,v in amounts.items(): add(k,v,ref)
        row['status']='structured fields extracted'
    required=e.get('expected_documents')
    if not isinstance(required,list) or any(not isinstance(t,str) for t in required): issue('CHECKLIST','Explicit expected document list required'); required=[]
    for t in sorted(set(required)-seen_types): issue('MISSING_DOCUMENT',f'Obtain {t}')
    if kind=='individual':
        if not isinstance(status,str) or status not in STD: issue('STATUS','Confirm filing status')
        if status=='separate': issue('MFS','Spouse itemization and other special rules require review')
        if e.get('standard_deduction_eligible') is not True: issue('DEDUCTION','Confirm basic standard deduction eligibility, no age/blindness/dependent adjustments')
        if e.get('no_other_taxes_or_credits') is not True: issue('CREDITS','Screen credits, additional taxes and Schedule 1-A deductions')
        if not (seen_types & {'W-2','1099-NEC','1099-INT','1099-DIV'}): issue('INCOME','Confirm income completeness')
        if '1099-NEC' in seen_types:
            if status!='single' or e.get('schedule_c_confirmed') is not True or 'expense-summary' not in seen_types: issue('BUSINESS','Only confirmed single-owner cash-method service activity with expense summary supported')
            # QBI is not calculated; never present a final liability for business income.
            issue('QBI','Review QBI, other business deductions and additional taxes before determining total liability')
        if 'expense-summary' in seen_types and '1099-NEC' not in seen_types: issue('BUSINESS','Expense summary without business receipts')
        if '1099-NEC' in seen_types and 'expense-summary' in seen_types and status=='single' and e.get('schedule_c_confirmed') is True and not any(i['code']!='QBI' for i in issues):
            profit=totals['receipts']-totals['expenses']; net=q(max(D(0),profit)*D('.9235')); ss=min(net,max(D(0),D(176100)-totals.get('social_security_wages',D(0))))
            if profit<0 or net+totals.get('wages',D(0))>200000: issue('SE_SCOPE','Loss or additional Medicare tax review required')
            else:
                se=q(ss*D('.124')+net*D('.029')) if net>=400 else D(0); calc={'schedule_c_profit':profit,'se_tax':se,'half_se_deduction':q(se/2)}
        if not issues:
            wages=totals.get('wages',D(0)); interest=totals.get('interest',D(0)); div=totals.get('ordinary_dividends',D(0)); agi=wages+interest+div; deduction=D(STD[status]); taxable=max(D(0),agi-deduction); tax=regular_tax(taxable,status); paid=totals.get('withholding',D(0))+totals.get('payments',D(0)); calc=dict(agi=agi,standard_deduction=deduction,taxable_income=taxable,regular_tax_estimate=tax,payments=paid,estimated_balance=tax-paid)
            refs=[r['document'] for r in trace];
            for n,val in [('1a',wages),('2b',interest),('3b',div),('9',agi),('11a',agi),('11b',agi),('12e',deduction),('15',taxable)]: line('1040',n,val,refs,'IND2025')
            # Line 16 intentionally omitted: official tax-table and rounding workflow not implemented.
            # Tax table lookup intentionally absent for taxable income below $100k.
    elif kind=='domestic_c_corp':
        corporate=e.get('corporate_record')
        if not isinstance(corporate,dict) or corporate.get('id')!=cid: issue('CORP_RECORD','Matching synthetic corporate record required')
        elif not issues:
            r=review(corporate,load_policy(ROOT/'config/tax_rules_2025.json')); calc['corporate_review']=r
            if r['status']!=READY: issue('CORP_REVIEW','Original corporate engine requires review')
            else:
                for n,k in [('30','taxable_income')]: line('1120',n,r[k],['corporate_record'],'R1120')
                line('1120 Schedule J','1a',r['regular_tax'],['corporate_record'],'R1120')
    else: issue('ENTITY_SCOPE','Entity classification, allocations and return preparation require professional research')
    for k,v in e.get('prior_year',{}).items() if isinstance(e.get('prior_year'),dict) else []:
        if k in totals:
            try: old=money(v); comparisons.append({'field':k,'prior':str(old),'current':str(totals[k]),'change':str(totals[k]-old),'percent':str(q((totals[k]-old)/old*100)) if old else None})
            except ValueError: issue('PRIOR','Invalid prior-year amount')
    # No return lines when any issue remains; partial calculations explicitly provisional.
    if issues:
        lines=[]
        if 'regular_tax_estimate' in calc: calc={}
    return {'label':LABEL,'id':cid,'year':e.get('year'),'entity':kind,'status':'REVIEW REQUIRED' if issues else 'PARTIAL DRAFT FOR HUMAN REVIEW','document_register':reg,'source_index':trace,'required_documents':required,'issues':issues,'calculation':calc,'return_lines':lines,'prior_comparison':comparisons,'client_questions':[i['detail'] for i in issues],'limitations':['No filing or approval','Bracket estimate is not IRS tax table; no full individual liability calculation','Only supported fields mapped; verify all omitted schedules, credits and taxes'],'reviewer':'Qualified tax reviewer'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('--out',required=True); a=p.parse_args(); src=Path(a.input); out=Path(a.out)
    if src.stat().st_size>2_000_000: raise ValueError('Input too large')
    result=prepare(strict_json(src.read_text(encoding='utf-8'))); out.mkdir(parents=True,exist_ok=False); dump(result,out/'engagement.json')
    from .prep_reporting import workbook
    workbook(result,out/'workpapers.xlsx')
    (out/'client-questions.txt').write_text(LABEL+'\nDraft — do not send\n'+'\n'.join(result['client_questions'] or ['Confirm completeness and review the draft.']),encoding='utf-8')
    print(result['status'])
if __name__=='__main__': main()
