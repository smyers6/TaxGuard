"""Constrained browser boundary for fictional educational records."""
import base64, hashlib, json, re
from decimal import Decimal as D
from taxguard.io import strict_json
from taxguard.engine import money, READY
from taxguard.interchange import import_review
from taxguard.v3 import identify
from release_rules import load
from intake import extract

def package():
    return dict(schema='TG-AG/1',synthetic=True,report=load('data/v3/auditguard-report.json'),
        confirmation=load('data/v3/auditguard-confirmation.json'),assumptions=['Calendar 2025 accrual domestic C corporation','No other tax items or adjustments','Fictional subscription revenue and current rent'])
def check_private(obj):
    text=json.dumps(obj)
    if re.search(r'(?i)\b(ssn|social security number|itin|taxpayer id|ein)\b|(?<!\d)\d{3}[ -]\d{2}[ -]\d{4}(?!\d)|(?<!\d)\d{2}-\d{7}(?!\d)|"\d{9}"|[\w.+-]+@[\w.-]+\.',text):
        raise ValueError('Possible personal identifier. Use fictional training records without identifiers.')
def validate(q):
    if not isinstance(q,dict) or q.get('schema')!='TG-AG/1' or q.get('synthetic') is not True or not q.get('assumptions'):
        raise ValueError('Requires TG-AG/1 synthetic accounting package and assumptions.')
    report=q['report']; conf=q['confirmation']
    if not report.get('company') or not conf['entity_id'].startswith('FIC-') or not report.get('ledger'):
        raise ValueError('Missing fictional company or source records.')
    check_private([report['company'],conf['tax_account_mapping'],q['assumptions']])
    if not all(a.get('finding_id') for a in report['adjustments']): raise ValueError('Missing adjustment evidence')
    for tb,key in [('unadjusted_tb','before'),('adjusted_tb','after')]:
        balances=report[tb]; st=report[key]
        if not balances or any(x['account'] not in report['chart_of_accounts'] for x in balances): raise ValueError('Incomplete trial balance')
        def total(*kinds):return sum((money(x['signed_balance'],True) for x in balances if x['classification'] in kinds),D(0))
        rev=-total('revenue'); cost=total('cogs'); expense=total('expense'); other=-total('other_income','other_expense')
        profit=rev-cost-expense+other
        assets=total('current_asset','noncurrent_asset'); liabilities=-total('current_liability','noncurrent_liability')
        equity=-total('equity')+profit-total('tax')
        for k,v in dict(revenue=rev,cogs=cost,operating_expenses=expense,pretax_income=profit,assets=assets,liabilities=liabilities,equity_including_recorded_income=equity).items():
            if money(st[k],True)!=v: raise ValueError(key+' statement mismatch: '+k)
        if assets!=liabilities+equity: raise ValueError('Unbalanced accounting equation')
    result=import_review(report,conf)
    if result['status']!=READY: raise ValueError('Corporate review required before transfer.')
    return result
def transfer(q,approvals):
    if approvals!=[True,True,True] or not all(a is True for a in approvals):raise ValueError('Confirm adjustments, independent tax classifications and scope separately.')
    result=validate(q); t=result['tax_review']; record=result['record']; report=q['report']
    if any(x['classification'] in ('tax','cogs','other_income','other_expense') and D(x['signed_balance']) for x in report['adjusted_tb']):raise ValueError('Only simple operating income and expenses supported.')
    rows=[]
    def add(k,label,v,ref):
        rows.append(dict(cat=k,label=label,value=str(v),raw=str(v),year='2025',accepted=True,ref=ref))
    for x in report['adjusted_tb']:
        k={'revenue':0,'expense':2,'current_asset':8,'noncurrent_asset':9,'current_liability':10,'noncurrent_liability':11,'equity':12}.get(x['classification'])
        if k is not None:
            add(k,x['account'],D(x['signed_balance'])*(-1 if k in [0,10,11,12] else 1),'Adjusted TB / '+x['account'])
    for k,l,v in [(1,'COGS',0),(13,'Current earnings',t['book_income']),(18,'Estimated payments',record['estimated_payments']),(19,'Permanent',t['permanent']),(20,'Temporary',t['temporary'])]:
        add(k,l,v,'Confirmed AuditGuard bridge / '+l)
    proj=dict(name=report['company'],year='2025',jur='US federal',entity='C corporation',method='Accrual',notes=' • '.join(q['assumptions']),rows=rows,log=['Accepted '+', '.join(result['accepted_adjustment_ids'])],entries=[],plans=[],review=[],confirm=True,sourceNotes=[x['evidence'] for x in t['lines']],audit=q)
    from lab import run
    calc=run(proj)['current']
    if calc[2]!=D(t['taxable_income']) or calc[3]!=D(t['regular_tax']):raise ValueError('Engine tie failed')
    return proj
def ingest(payload):
    if payload.get('synthetic') is not True:raise ValueError('Confirm synthetic records first.')
    name=payload['file']
    if not re.fullmatch(r'FIC-[a-zA-Z0-9_.-]{1,80}',name):raise ValueError('Use a fictional FIC- filename.')
    check_private(name)
    raw=base64.b64decode(payload['bytes'],validate=True)
    if len(raw)>3000000:raise ValueError('3 MB maximum')
    digest=hashlib.sha256(raw).hexdigest()
    if digest in payload.get('seen',[]):raise ValueError('Duplicate file. Review the existing source.')
    ext='.'+name.rsplit('.',1)[-1].lower()
    if payload.get('mode')=='tax':
        obj=identify(raw,ext)
        check_private(obj['document'])
        return dict(tax=obj,digest=digest)
    if ext=='.json':
        obj=strict_json(raw.decode())
        check_private(obj)
        if obj.get('schema')=='TG-BACKUP/1' and obj.get('synthetic') is True:
            project=obj['project']
            if project.get('year')!='2025' or project.get('jur')!='US federal' or len(project['rows'])>450:raise ValueError('Unsupported backup')
            project.pop('id',None)
            project['confirm']=False
            if project.get('audit'):validate(project['audit'])
            from lab import run
            run(project)
            return dict(backup=project)
        if obj.get('schema')=='TG-AG/1':
            validate(obj)
            return dict(audit=obj,digest=digest)
        if obj.get('synthetic') is not True or obj.get('schema')!='TG-LEDGER/1' or obj.get('year')!=2025:raise ValueError('Use a 2025 synthetic TG-LEDGER/1 file.')
        rows=[]; ids=set()
        for v in obj['rows']:
            if not v['id'] or v['id'] in ids or not v['label'] or type(v['cat'])!=int or v['cat'] not in range(21):raise ValueError('Duplicate identifier or invalid category')
            ids.add(v['id'])
            rows.append(dict(cat=v['cat'],label=v['label'],value=str(money(v['value'],True)),ref=v['id'],year='2025',accepted=False,raw=str(v['value'])))
        if not 1<=len(rows)<=450:raise ValueError('Use 1 to 450 items.')
        out=dict(rows=rows,notes=[])
    else:out=extract(payload)
    check_private(out)
    return dict(out,digest=digest)


