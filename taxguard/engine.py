"""Deterministic, intentionally restricted 2025 federal C corporation review."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
from collections import Counter

READY='READY FOR HUMAN REVIEW'; HOLD='HOLD'; ESC='ESCALATE'
ZERO=Decimal('0.00'); CENT=Decimal('.01')
ORDINARY={'advertising','wages','rent','utilities','supplies','professional_fees','travel','insurance','repairs'}
COMPLEX={'interest','charity','capital_expenditure','research','other','inventory','related_party'}
FLAGS={'nol','credits','special_deductions','alternative_tax','foreign','consolidated','special_entity','uncertain_position'}
RULES={'ordinary':'R162','meals':'R274M','entertainment':'R274E','fine':'R162F','federal_tax':'R275','tax_exempt_interest':'R103','deferred_accrual':'R461','depreciation':'R168','income':'R61'}

def money(v, signed=False):
    if isinstance(v,bool) or not isinstance(v,(str,int,float,Decimal)): raise ValueError('Expected decimal amount')
    try: d=Decimal(str(v))
    except InvalidOperation: raise ValueError('Invalid amount') from None
    if not d.is_finite() or abs(d)>Decimal('999999999999') or (d<0 and not signed): raise ValueError('Amount outside supported range')
    if d != d.quantize(CENT): raise ValueError('More than two decimal places')
    return d.quantize(CENT)
def rnd(d): return d.quantize(CENT,rounding=ROUND_HALF_UP)
def text(v): return isinstance(v,str) and bool(v.strip())
def valid_date(v):
    if not isinstance(v,str): raise ValueError('Date must be ISO text')
    d=date.fromisoformat(v)
    if d.isoformat()!=v: raise ValueError('Date must be YYYY-MM-DD')
    return d

def review(record,policy):
    if not isinstance(record,dict): record={}
    findings=[]; rows=[]; assets=[]; tb=[]; controls=[]
    def issue(code,msg,level=HOLD,ref='POLICY',item='entity'):
        findings.append(dict(code=code,message=msg,level=level,rule=ref,item=item,owner='Tax reviewer',action='Obtain and reconcile evidence' if level==HOLD else 'Refer to qualified corporate tax professional; do not finalize'))
    def check(code,ok,msg,level=HOLD,ref='POLICY',item='entity'):
        controls.append(dict(code=code,item=item,result='PASS' if ok else 'FAIL',rule=ref,detail=msg))
        if not ok: issue(code,msg,level,ref,item)
        return ok
    def amt(v,item,signed=False):
        try: return money(v,signed)
        except (ValueError,InvalidOperation): issue('AMOUNT','Invalid or missing monetary amount',ESC,item=item); return None
    cid=record.get('id'); cid=cid if text(cid) else 'UNKNOWN'
    check('ENTITY_ID',text(record.get('id')),'Synthetic company ID required')
    check('SYNTHETIC',record.get('synthetic') is True,'Only synthetic inputs permitted',ESC)
    check('YEAR',type(record.get('year')) is int and record.get('year')==2025,'Only calendar 2025 supported',ESC)
    check('ENTITY',record.get('entity')=='domestic_c_corp','Domestic C corporations only',ESC)
    check('PERIOD',record.get('period_start')=='2025-01-01' and record.get('period_end')=='2025-12-31','Full calendar year required',ESC)
    check('METHOD',record.get('method')=='accrual','Only accrual-method cases supported',ESC)
    check('SCOPE_ATTESTATION',record.get('scope_reviewed') is True,'Reviewer must attest all special issues were screened')
    flags=record.get('special_issues')
    if not isinstance(flags,list) or any(not isinstance(f,str) for f in flags): issue('SCOPE_FLAGS','Special issues list required')
    else:
        for f in flags: issue('SPECIAL_'+(f.upper() if f in FLAGS else 'UNKNOWN'),f'Unsupported special issue: {f}',ESC,'R172' if f=='nol' else 'R1120')
    bs=record.get('balance_sheet'); bs=bs if isinstance(bs,dict) else {}
    a=amt(bs.get('assets'),'assets'); l=amt(bs.get('liabilities'),'liabilities'); e=amt(bs.get('equity'),'equity',True)
    if None not in (a,l,e):
        check('BALANCE',a==l+e,'Assets must equal liabilities plus equity')
        check('M3',a<Decimal('10000000'),'M-3 threshold reached; out of scope',ESC,'RM3')
    declared=amt(record.get('book_income'),'book_income',True)
    payments=amt(record.get('estimated_payments'),'estimated_payments')
    check('PAYMENT_EVIDENCE',record.get('payments_documented') is True,'Estimated payment evidence required')
    check('BOOK_EVIDENCE',record.get('books_reconciled') is True,'Book records must be reconciled')
    items=record.get('items'); items=items if isinstance(items,list) else []
    check('ITEMS',bool(items),'At least one income/expense line required')
    asset_records=record.get('assets'); asset_records=asset_records if isinstance(asset_records,list) else []
    check('ASSET_REGISTER',isinstance(record.get('assets'),list),'Complete asset list required')
    ids=Counter(x.get('id') for x in items if isinstance(x,dict) and text(x.get('id')))
    aid=Counter(x.get('id') for x in asset_records if isinstance(x,dict) and text(x.get('id')))
    asset_links=Counter(x.get('asset_id') for x in items if isinstance(x,dict) and x.get('category')=='depreciation' and text(x.get('asset_id')))
    asset_map={}; quarter_ok=True
    # Entire register restricted to first-year, Q1–Q3 property. This avoids unsupported mid-quarter calculations.
    for asset in asset_records:
        if not isinstance(asset,dict): issue('ASSET_FORMAT','Asset must be object',ESC); continue
        key=asset.get('id'); key=key if text(key) else 'UNKNOWN'
        if not check('ASSET_ID',key!='UNKNOWN' and aid[key]==1,'Asset identifier must be unique',ESC,item=key): continue
        cost=amt(asset.get('cost'),key); book=amt(asset.get('book_depreciation'),key)
        try: acq=valid_date(asset.get('acquired')); pis=valid_date(asset.get('placed_in_service')); dates=acq<=pis and pis.year==2025 and pis.month<=9 and acq.year==2025
        except (ValueError,TypeError): dates=False
        ok=check('ASSET_DATE',dates,'Only 2025 acquisition and Q1–Q3 placement supported',ESC,'R168',key)
        cls=asset.get('class_years'); ok=check('ASSET_CLASS',type(cls) is int and cls in (5,7) and asset.get('class_verified') is True,'Only independently classified 5/7-year GDS equipment supported',ESC,'R168',key) and ok
        ok=check('ASSET_ELECTION',asset.get('bonus_election_out_documented') is True and asset.get('section179') is False and asset.get('disposed') is False and asset.get('business_use_percent')==100 and asset.get('listed_property') is False and asset.get('prior_depreciation')=='0.00','Require documented class-wide bonus election out, no section 179, no disposal/listed property, full business use, no prior depreciation',ESC,'R168',key) and ok
        ok=check('ASSET_EVIDENCE',text(asset.get('evidence')),'Asset acquisition and election evidence required',HOLD,'R168',key) and ok
        ok=check('ASSET_LINK',asset_links[key]==1,'Exactly one linked book depreciation line required',ESC,'R168',key) and ok
        if cost is None or book is None: ok=False
        elif not check('ASSET_BASIS',cost>0 and book<=cost,'Positive basis and book depreciation no greater than basis required',ESC,'R168',key): ok=False
        tax=rnd(cost*Decimal(policy['macrs_first_year'][str(cls)])) if ok else None
        assets.append(dict(id=key,cost=cost,book=book,tax=tax,adjusted_basis=cost-tax if tax is not None else None,evidence=asset.get('evidence'),rule='R168'))
        if ok: asset_map[key]=(book,tax)
    book_total=ZERO; valid_book=True
    for i,line in enumerate(items):
        if not isinstance(line,dict): issue('ITEM_FORMAT','Line must be an object',ESC); valid_book=False; continue
        key=line.get('id'); key=key if text(key) else f'line-{i+1}'
        amount=amt(line.get('amount'),key); kind=line.get('kind'); cat=line.get('category'); evidence=line.get('evidence')
        if amount is None or kind not in ('income','expense'):
            if kind not in ('income','expense'): issue('KIND','Line kind must be income or expense',ESC,item=key)
            valid_book=False; continue
        sign=1 if kind=='income' else -1; book_total+=sign*amount
        tb.append(dict(id=key,category=str(cat),kind=kind,amount=amount,book_effect=sign*amount,evidence=evidence))
        ok=check('LINE_ID',text(line.get('id')) and ids[key]==1,'Line ID missing or duplicate',ESC,item=key)
        ok=check('EVIDENCE',text(evidence) and line.get('documented') is True,'Supporting evidence required',HOLD,item=key) and ok
        try: dt=valid_date(line.get('date')); date_ok=dt.year==2025
        except (ValueError,TypeError): date_ok=False
        ok=check('LINE_DATE',date_ok,'Valid in-period date required',ESC,item=key) and ok
        ok=check('CURRENCY',line.get('currency')=='USD','USD only',ESC,item=key) and ok
        if kind=='expense': ok=check('BUSINESS_PURPOSE',line.get('business_purpose') is True,'Documented business purpose required',HOLD,'R162',key) and ok
        rule=RULES.get(cat,'R162') if isinstance(cat,str) else 'R162'; diff='none'; adjustment=None; tax_amount=None
        if not isinstance(cat,str): issue('CATEGORY','Invalid category',ESC,item=key); ok=False
        elif kind=='income' and cat in ('income','tax_exempt_interest'):
            if cat=='tax_exempt_interest':
                ok=check('EXEMPT_VERIFIED',line.get('treatment_verified') is True,'Confirmed section 103 treatment and no allocable expense issue required',HOLD,'R103',key) and ok
                diff='permanent'; tax_amount=ZERO
            else: tax_amount=amount
        elif kind=='expense' and cat in ORDINARY:
            ok=check('ORDINARY_VERIFIED',line.get('treatment_verified') is True,'Reviewer must confirm ordinary, necessary, current deductible cost and no special limitation',HOLD,'R162',key) and ok; tax_amount=amount
        elif kind=='expense' and cat in ('meals','entertainment','fine','federal_tax','deferred_accrual','depreciation'):
            ok=check('TREATMENT_VERIFIED',line.get('treatment_verified') is True,'Rule-specific eligibility and exceptions must be reviewed',HOLD,rule,key) and ok
            if cat=='meals': tax_amount=rnd(amount*Decimal(policy['meal_fraction'])); diff='permanent'
            elif cat in ('entertainment','fine','federal_tax'): tax_amount=ZERO; diff='permanent'
            elif cat=='deferred_accrual': tax_amount=ZERO; diff='temporary'
            else:
                ref=line.get('asset_id'); match=asset_map.get(ref) if isinstance(ref,str) else None
                if not check('DEPR_TIE',match is not None and match[0]==amount,'Book depreciation must match supported asset schedule',ESC,'R168',key): ok=False
                else: tax_amount=match[1]; diff='temporary'
        else:
            issue('UNSUPPORTED_CATEGORY','Unsupported or inconsistent line category; obtain professional treatment',ESC,'R1120',key); ok=False
        if ok and tax_amount is not None: adjustment=sign*(tax_amount-amount)
        else: tax_amount=None; diff='unresolved'
        rows.append(dict(id=key,kind=kind,category=str(cat),book=amount,tax=tax_amount,adjustment=adjustment,difference=diff,rule=rule,evidence=evidence))
    tie=valid_book and declared is not None and book_total==declared
    check('BOOK_TIE',tie,'Income less expenses must equal declared after-tax book income')
    perm=sum((r['adjustment'] for r in rows if r['difference']=='permanent'),ZERO); temp=sum((r['adjustment'] for r in rows if r['difference']=='temporary'),ZERO)
    candidate=declared+perm+temp if declared is not None and tie and all(r['adjustment'] is not None for r in rows) and rows else None
    if candidate is not None and candidate<0: issue('POTENTIAL_NOL','Negative pre-NOL income; section 172 analysis required',ESC,'R172')
    status=ESC if any(f['level']==ESC for f in findings) else HOLD if findings else READY
    taxable=candidate if status==READY else None
    tax=rnd(taxable*Decimal(policy['corporate_rate'])) if taxable is not None else None
    return dict(id=cid,status=status,risk='high' if status==ESC else 'medium' if status==HOLD else 'low',book_income=declared,calculated_book_income=book_total if valid_book else None,book_tie=tie,permanent=perm,temporary=temp,taxable_income=taxable,regular_tax=tax,estimated_payments=payments,balance_due=tax-payments if tax is not None else None,findings=findings,controls=controls,lines=rows,trial_balance=tb,assets=assets,owner='Qualified corporate tax reviewer',approval_required=True,policy_version=policy['version'],skill_version='1.0.0')
