"""Compare authored expected values to observed v3 results and export packages."""
import argparse,json,time
from pathlib import Path
from decimal import Decimal as D
from taxguard.v3 import prepare_v3, export, identify,ROOT
from taxguard.io import dump

def evaluate(out=None):
    expected=json.loads((ROOT/'data/v3/expected.json').read_text()); mismatches=[]; table=partial=blocked=checks=0; results=[]; started=time.perf_counter()
    for key,x in expected.items():
        e=json.loads((ROOT/'data/v3/engagements'/f'{key}.json').read_text());r=prepare_v3(e);c=r['calculation'];actual=(c.get('taxable_income'),c.get('regular_tax_table')); target=tuple(D(x[k]) if x[k] is not None else None for k in ['taxable','table_tax']);good=actual==target and set(x['issues'])<={i['code'] for i in r['issues']} and all(a['pass'] for a in r['review_checks']);
        if not good:mismatches.append(key)
        table+=int('regular_tax_table' in c);partial+=bool(r['return_lines']);blocked+=bool(r['issues']);checks+=len(r['review_checks']);results.append({'id':key,'expected_match':good,'status':r['status'],'return_lines':len(r['return_lines'])})
        if out:export(r,Path(out)/key)
    return {'engagements':len(expected),'matches':len(expected)-len(mismatches),'partial_drafts':partial,'tax_table_drafts':table,'review_required':blocked,'structural_checks':checks,'mismatches':mismatches,'results':results,'elapsed_seconds':round(time.perf_counter()-started,3),'runtime_scope':'Includes export if requested; no manual baseline.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out');a=p.parse_args();r=evaluate(a.out);print(json.dumps(r,indent=2));raise SystemExit(bool(r['mismatches']))
