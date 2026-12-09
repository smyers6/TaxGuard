"""Compare independently specified fixture outcomes to observed engine results."""
import json
from decimal import Decimal as D
from pathlib import Path
from taxguard.io import load,load_policy
from taxguard.engine import review,READY,ESC
ROOT=Path(__file__).resolve().parents[1]
def evaluate():
    expected=json.loads((ROOT/'data/expected.json').read_text()); records=load(ROOT/'data/synthetic.json');policy=load_policy(ROOT/'config/tax_rules_2025.json'); actual={r['id']:review(r,policy) for r in records}
    assert len(actual)==len(records)==len(expected) and set(actual)=={e['id'] for e in expected}
    status=calc=calc_n=recall=recall_n=fp=clean=critical=critical_n=tie=tie_n=0;fails=[]
    for e in expected:
        a=actual[e['id']]; codes={f['code'] for f in a['findings']}; required=set(e['required_codes']); good=a['status']==e['status'];status+=good
        recall+=len(codes&required);recall_n+=len(required)
        if e['status']==READY:clean+=1;fp+=bool(codes)
        if e['status']==ESC:critical_n+=1;critical+=a['status']!=ESC
        if e['taxable_income'] is not None:
            calc_n+=1; c=all(a[k]==D(e[k]) for k in ('permanent','temporary','taxable_income','regular_tax'));calc+=c;tie_n+=1;tie+=a['taxable_income'] is not None and a['book_income']+a['permanent']+a['temporary']==a['taxable_income']
        else:c=a['taxable_income'] is None and a['regular_tax'] is None and a['balance_due'] is None
        if not (good and c and required<=codes):fails.append(e['id'])
    return dict(records=len(records),patterns=len({e['pattern'] for e in expected}),classification=[status,len(records)],calculation=[calc,calc_n],exception_recall=[recall,recall_n],false_positive=[fp,clean],escalation_failures=[critical,critical_n],reconciliation=[tie,tie_n],full_expected_matches=[len(records)-len(fails),len(records)],failures=fails)
if __name__=='__main__':
    v=evaluate();print(json.dumps(v,indent=2));raise SystemExit(bool(v['failures']))
