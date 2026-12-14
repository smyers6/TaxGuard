"""Narrow supporting schedules, not return-level tax determinations."""
from decimal import Decimal as D, ROUND_HALF_UP
from datetime import date
from .engine import money
from .preparation import LABEL

def _scope(s):
    if not isinstance(s,dict) or s.get('synthetic') is not True or s.get('year')!=2025 or s.get('scope_confirmed') is not True or s.get('special_issues')!=[]: raise ValueError('Confirm synthetic 2025 scope and special issue screening')

def capital_schedule(s):
    _scope(s); rows=[]; seen=set()
    for t in s['transactions']:
        if t['id'] in seen or t.get('ordinary_capital_asset_confirmed') is not True or t.get('basis_confirmed') is not True or t.get('no_adjustments_confirmed') is not True: raise ValueError('Review duplicate, basis, asset or adjustments')
        seen.add(t['id']); a=date.fromisoformat(t['acquired']); b=date.fromisoformat(t['sold'])
        if b<a or b.year!=2025 or a.month==2 and a.day==29: raise ValueError('Unsupported dates or leap anniversary')
        anniversary=a.replace(year=a.year+1); proceeds=money(t['proceeds']); basis=money(t['basis']); gain=proceeds-basis
        rows.append({'id':t['id'],'holding':'long' if b>anniversary else 'short','proceeds':str(proceeds),'basis':str(basis),'gain':str(gain)})
    return {'label':LABEL,'rows':rows,'short_net':str(sum((D(x['gain']) for x in rows if x['holding']=='short'),D(0))),'long_net':str(sum((D(x['gain']) for x in rows if x['holding']=='long'),D(0))),'status':'SUPPORTING SCHEDULE ONLY','limitation':'No loss limitations, carryforwards, preferential tax, wash sale or taxpayer-level integration.'}

def rental_schedule(s):
    _scope(s)
    if s.get('full_year_fair_rent_no_personal_use') is not True or s.get('expenses_and_depreciation_verified') is not True: raise ValueError('Rental use and expense treatment require review')
    allowed={'interest','taxes','insurance','repairs','utilities','management','depreciation'}
    if not isinstance(s['expenses'],dict) or set(s['expenses'])-allowed: raise ValueError('Unsupported expenses')
    income=money(s['income']); expense=sum((money(v) for v in s['expenses'].values()),D(0)); net=income-expense
    return {'label':LABEL,'income':str(income),'expense':str(expense),'net_before_limitations':str(net),'status':'LOSS LIMITATION REVIEW' if net<0 else 'SUPPORTING SCHEDULE ONLY','limitation':'No passive activity, at-risk or personal-use computation; not a deductible loss determination.'}

def allocate(s):
    _scope(s)
    if s.get('entity') not in ('partnership','s_corporation') or s.get('constant_verified_allocation') is not True: raise ValueError('Verified unchanged ownership/allocation required')
    if s['entity']=='partnership' and s.get('agreement_and_allocations_verified') is not True: raise ValueError('Partnership agreement review required')
    owners=s['owners']; items=s['items']
    if not isinstance(owners,dict) or not owners or any(not isinstance(k,str) or not k.startswith('FIC-') for k in owners) or not isinstance(items,dict) or set(items)-{'ordinary_income','interest_income','charitable_contributions'}: raise ValueError('Unsupported allocation')
    percentages={k:money(v) for k,v in owners.items()}
    if sum(percentages.values(),D(0))!=100 or not all(v>0 for v in percentages.values()): raise ValueError('Percentages must total 100')
    rows=[]
    for k,total in items.items():
        total=money(total,True)
        if total<0: raise ValueError('Loss allocations outside supported scope')
        values={o:(total*v/100).quantize(D('.01'),rounding=ROUND_HALF_UP) for o,v in percentages.items()}
        # Explicit cent reconciliation; deterministic largest share, then alphabetical.
        residual=total-sum(values.values(),D(0)); target=sorted(values,key=lambda o:(-percentages[o],o))[0]; values[target]+=residual
        if any(v<0 for v in values.values()): raise ValueError('Allocation rounding needs manual review')
        rows.append({'item':k,'total':str(total),'allocated':{o:str(v) for o,v in values.items()},'rounding_residual':str(residual),'rounding_recipient':target})
    return {'label':LABEL,'entity':s['entity'],'rows':rows,'status':'SUPPORTING SCHEDULE ONLY','limitation':'No completed K-1, basis, capital account, special allocation, shareholder or partner-level tax treatment.'}
