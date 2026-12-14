"""Read-only integration with AuditGuard v2 financial report structure."""
from decimal import Decimal as D
from .engine import money, review, READY
from .io import load_policy
from .preparation import ROOT
from collections import defaultdict


def import_review(report, confirmation):
    if report.get('version')!='2.0.0' or report.get('synthetic') is not True or report.get('period')!=['2025-01-01','2025-12-31'] or report.get('unresolved_count')!=0:
        raise ValueError('Requires resolved synthetic calendar-2025 AuditGuard v2 report')
    if confirmation.get('schema_version')!='1.0.0' or confirmation.get('confirmed') is not True or confirmation.get('synthetic') is not True:
        raise ValueError('Explicit confirmation required')
    # Reconstruct from unadjusted balances, not from blindly trusted proposed totals.
    coa=report['chart_of_accounts']; base={}; proposed={}; groups=defaultdict(lambda:D(0))
    def rows(items):
        d={}
        for x in items:
            a=x['account']; v=money(x['signed_balance'],True)
            if a in d or a not in coa or coa[a]!=x['classification'] or money(x['debit'])-money(x['credit'])!=v: raise ValueError('Invalid trial balance row')
            d[a]=v
        if sum(d.values(),D(0))!=0: raise ValueError('Trial balance does not balance')
        return d
    base=rows(report['unadjusted_tb']); proposed=rows(report['adjusted_tb']); applied=defaultdict(lambda:D(0),base); ids=set()
    for x in report['adjustments']:
        a=x['account']; k=x['id']; debit=money(x['debit']); credit=money(x['credit']);
        if a not in coa or (debit>0)==(credit>0): raise ValueError('Invalid adjustment line')
        v=debit-credit; applied[a]+=v; groups[k]+=v; ids.add(k)
    accepted=confirmation.get('accepted_adjustment_ids')
    if not isinstance(accepted,list) or len(accepted)!=len(set(accepted)) or set(accepted)!=ids or any(groups.values()): raise ValueError('Every proposed adjustment must be explicitly confirmed and balanced; partial acceptance unsupported')
    if any(applied[k]!=proposed.get(k,D(0)) for k in set(applied)|set(proposed)): raise ValueError('Confirmed balances disagree with exported adjusted trial balance')
    # Only explicit, separately verified simple tax account mappings; no GAAP-to-tax equivalence assumption.
    mapping=confirmation.get('tax_account_mapping',{}); items=[]; assets=liabs=equity=D(0)
    for a,v in sorted(proposed.items()):
        if not v: continue
        kind=coa[a]
        if kind in ('current_asset','noncurrent_asset'): assets+=v; continue
        if kind in ('current_liability','noncurrent_liability'): liabs-=v; continue
        if kind=='equity': equity-=v; continue
        if kind=='distribution': raise ValueError('Distribution review required')
        if kind not in ('revenue','other_income','expense','other_expense','tax','cogs'): raise ValueError('Unknown classification')
        m=mapping.get(a)
        if not isinstance(m,dict) or m.get('tax_treatment_verified') is not True or not isinstance(m.get('evidence'),str) or not m['evidence'].strip(): raise ValueError('Separate tax mapping/evidence required for '+a)
        income=kind in ('revenue','other_income')
        if (income and v>0) or (not income and v<0): raise ValueError('Contra account requires separate review')
        items.append({'id':'AG-'+str(len(items)+1),'category':m['category'],'kind':'income' if income else 'expense','amount':str(abs(v)),'date':'2025-12-31','currency':'USD','documented':True,'business_purpose':True,'treatment_verified':True,'evidence':m['evidence']})
    book=sum((D(x['amount'])*(1 if x['kind']=='income' else -1) for x in items),D(0)); equity+=book
    if assets!=liabs+equity: raise ValueError('Accounting equation failed')
    if confirmation.get('tax_scope_reviewed') is not True or confirmation.get('payments_documented') is not True: raise ValueError('Separate tax scope and payment confirmation required')
    record={'id':confirmation['entity_id'],'synthetic':True,'year':2025,'entity':'domestic_c_corp','period_start':'2025-01-01','period_end':'2025-12-31','method':'accrual','scope_reviewed':True,'special_issues':confirmation['special_issues'],'balance_sheet':{'assets':str(assets),'liabilities':str(liabs),'equity':str(equity)},'book_income':str(book),'estimated_payments':str(money(confirmation['estimated_payments'])),'payments_documented':True,'books_reconciled':True,'items':items,'assets':[]}
    result=review(record,load_policy(ROOT/'config/tax_rules_2025.json'))
    return {'schema_version':'1.0.0','accepted_adjustment_ids':sorted(ids),'confirmed_adjusted_trial_balance':report['adjusted_tb'],'source_period':report['period'],'record':record,'tax_review':result,'status':result['status'],'limitations':['Fictional confirmation supplied by fixture or human; not an actual approval.','Separate current-tax treatment attestations required. No depreciation/COGS or unsupported category assumptions.']}
