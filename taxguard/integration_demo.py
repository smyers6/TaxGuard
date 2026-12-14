import argparse,json
from pathlib import Path
from .interchange import import_review
from .io import strict_json
from .preparation import ROOT

def main():
 p=argparse.ArgumentParser();p.add_argument('--report',default=str(ROOT/'data/v3/auditguard-report.json'));p.add_argument('--confirmation',default=str(ROOT/'data/v3/auditguard-confirmation.json'));a=p.parse_args();r=import_review(strict_json(Path(a.report).read_text()),strict_json(Path(a.confirmation).read_text()));print(json.dumps(r,indent=2,default=str))
if __name__=='__main__':main()
