"""US calendar 2025 policy registry. Screening entries never authorize new calculations."""
from pathlib import Path
import json, hashlib
from decimal import Decimal as D
from taxguard.preparation import STD, LIMITS, RATES
from taxguard.v3 import TABLE
ROOT=Path(__file__).parent
def load(name): return json.loads((ROOT/name).read_text(encoding='utf8'))
def registry():
    policy=load('config/tax_rules_2025.json')
    if policy['version']!='2025.1' or policy['tax_year']!=2025: raise ValueError("Unsupported policy version")
    prior='https://www.irs.gov/pub/irs-prior/'
    rules={}
    def add(key,entity,inputs,method,limits,scope,url,checked,authority):
        rules[key]=dict(id=key,year=2025,jurisdiction='US federal',entity=entity,
            effective=['2025-01-01','2025-12-31'],inputs=inputs,method=method,limits=limits,
            eligibility=scope,authority=authority,url=url,verified=checked,
            exceptions='Outside stated scope or missing evidence: withhold or escalate. '+scope,
            unsupported='Other years, state tax and unstated elections. No final return.',
            review='Verify source amounts, eligibility, exceptions and year with a qualified reviewer.')
    for item in load('docs/tax_rule_register.json'):
        key=item['id']
        source={'R11':'i1120','R274M':'p463','R162F':'i1120','R168':'p946','R1120':'i1120'}.get(key)
        inputs={'R11':'Reconciled nonnegative federal taxable income','R168':'Basis, class life, method, service date, convention, exclusions','R274M':'Qualifying meal cost, business purpose, receipt','R162F':'Order, payment and exception analysis','RM3':'Closing assets','R172':'Loss and carryforward facts'}.get(key,'Documented ledger amount, category, date and treatment confirmation')
        add(key,'Domestic C corporation',inputs,item['treatment'],item['scope'],item['scope'],prior+source+'--2025.pdf' if source else item['url'], '2026-12-18' if key in ['R11','R274M'] else item['verified'],item['authority'])
    for k,entity,inputs,method,limit,scope,ref in [
        ('IND2025','Individual','Status, wages, ordinary dividends, interest','Max(0, ordinary AGI minus basic standard deduction)',STD,'Simple status only. Excludes spouse itemization, dependent and age adjustments.','i1040gi'),
        ('IND2025-TABLE','Individual','Taxable income and status','Choose published band by inclusive low and exclusive high',TABLE,'35 selected bands only. No interpolation.','i1040gi'),
        ('IND2025-PAYMENTS','Individual','Withholding and estimated payments','Supported tax less confirmed payments','No additional credits or taxes','Only after table and eligibility checks','i1040gi'),
        ('BRACKETS','Individual','Taxable income and filing status','Sum marginal slices. Educational estimate only.',dict(limits=LIMITS,rates=list(map(str,RATES))),'Never substitute for an unavailable tax-table row','i1040gi'),
        ('SE','Sole proprietor','Net profit and wage coverage','92.35% of supported profit, then 12.4% capped plus 2.9% uncapped',{'floor':400,'wage_cap':176100,'model_ceiling':200000},'No other wages. Additional Medicare and owner income tax excluded.','f1040sse'),
        ('C','Sole proprietor','Receipts and confirmed expenses','Receipts less expenses','No QBI or credit calculation','One business, no unresolved deduction limitations','f1040sc'),
        ('CAP-SUPPORT','Individual','Proceeds, basis and dates','Proceeds less basis per transaction','No wash sale or tax calculation','Ordinary capital assets with confirmed basis only','p544'),
        ('RENT-SUPPORT','Individual','Rent, allowed expenses and supplied depreciation','Rent less expenses and depreciation','Before passive and at-risk limitations','Full-year rental, no personal use','p527'),
        ('PART-SUPPORT','Partnership','Fixed shares and eligible items','Allocate eligible items by confirmed fixed share','No ownership changes or basis analysis','No special allocations','i1065'),
        ('S-SUPPORT','S corporation','Daily unchanged shares and items','Pro rata allocation','No owner tax or stock basis calculation','Constant ownership','i1120s')]:
        add(k,entity,inputs,method,limit,scope,prior+ref+'--2025.pdf','2026-12-18' if k in ['SE','IND2025'] else None,'IRS '+ref+' • 2025')
    return dict(version='US-FED-2025.2',policy=policy,rules=rules)
def select(year,jurisdiction):
    if str(year)!='2025' or jurisdiction!='US federal':raise ValueError('Unsupported treatment: US federal calendar 2025 only')
    return load('config/rules-us-2025.json')
def revision(p):
    return hashlib.sha256(json.dumps(p,sort_keys=True,default=str).encode()).hexdigest()[:12]
def trace(p,r):
    v=r['after']; c=r['current']; have=set(r['have'])
    valid=str(p['year'])=='2025' and p['jur']=='US federal'
    status='Unsupported treatment' if not valid else 'Needs information' if c[2] is None else 'Calculated'
    edges=[]
    def add(name,formula,result,rule,parents,requires=()):
        known=set(requires)<=have
        value=result if known else None
        edges.append(dict(name=name,formula=formula,result=value,rule=rule if valid else None,parents=parents,
            status='Unsupported treatment' if not valid else 'Needs information' if not known else 'Requires professional review' if value is None else 'Calculated'))
    add('Book income','Revenue − COGS − operations − depreciation − interest + other income − other expenses',v[22],'R1120',list(range(7)),[0,1,2])
    add('Permanent','Signed permanent differences and applicable tax entries',v[19],'R1120',[19],[19])
    add('Temporary','Signed timing differences and applicable tax entries',v[20],'R168',[20],[20])
    add('Taxable income','Book income + permanent + temporary',c[2],'R1120',['Book income','Permanent','Temporary'])
    add('Regular corporate tax','Round taxable income × 21% to cents',c[3],'R11',['Taxable income'])
    add('Estimated payments','Sum confirmed payments',v[18],'R1120',[18],[18])
    add('Due / (excess payments)','Regular corporate tax − estimated payments',c[5],'R1120',['Regular corporate tax','Estimated payments'],[18])
    add('SE estimate','Apply the limited SE schedule to net earnings',c[4],'SE',['Taxable income'])
    return dict(revision=revision(p),status=status,steps=edges)
if __name__=='__main__':
    (ROOT/'config/rules-us-2025.json').write_text(json.dumps(registry(),ensure_ascii=False,indent=2),encoding='utf8')

