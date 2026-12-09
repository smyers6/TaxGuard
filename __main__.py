import argparse,sys
from pathlib import Path
from collections import Counter
from .io import load,load_policy,strict_json
from .engine import review,ESC
from .reporting import reports
ROOT=Path(__file__).resolve().parents[1]
def main(argv=None):
    ap=argparse.ArgumentParser(description='Synthetic 2025 federal C corporation review; no filing');ap.add_argument('input');ap.add_argument('--out',required=True);ap.add_argument('--policy',default=str(ROOT/'config/tax_rules_2025.json'));a=ap.parse_args(argv)
    try:
        records=load(a.input);policy=load_policy(a.policy); results=[review(r,policy) for r in records]
        if len({r['id'] for r in results})!=len(results):raise ValueError('Duplicate company identifiers in batch; reconcile input before review')
        reports(results,a.out,strict_json((ROOT/'docs/tax_rule_register.json').read_text(encoding='utf-8')))
        print(f'Reviewed {len(results)} synthetic cases: {dict(Counter(r["status"] for r in results))}. Human review required.');return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print('Input/report error:',str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
