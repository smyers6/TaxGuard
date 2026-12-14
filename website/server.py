"""Public demo boundary: only fixed fictional fixtures and bounded numeric edits.
No arbitrary documents, identity inputs, shared session state, or persistent writes.
"""
import copy, io, json, re, tempfile, zipfile
from pathlib import Path
from decimal import Decimal
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, Response, FileResponse
from taxguard.local_app import demo_map
from taxguard.v3 import ROOT, FIELDS, identify, prepare_v3, export
from taxguard.interchange import import_review
from taxguard.io import strict_json

ASSETS = Path(__file__).parent / 'static'
DATA = ROOT / 'data'
FIXTURES = {**demo_map(), **{f'FIC-ENG-{i:02}': DATA / 'engagements' / f'FIC-ENG-{i:02}.json' for i in (6,8,13,15,16,19)}}
EXTRA = {'FIC-ENG-06':'Contractor — provisional Schedule C and SE','FIC-ENG-08':'Rental — review limitations','FIC-ENG-13':'Partnership — screening','FIC-ENG-15':'S corporation — screening','FIC-ENG-16':'Service corporation — regular corporate tax','FIC-ENG-19':'Equipment business — depreciation reconciliation','FIC-AG-01':'AuditGuard — confirmed adjusted trial balance'}
app = FastAPI(title='TaxGuard educational demo', docs_url=None, redoc_url=None, openapi_url=None)

def read(p): return strict_json(p.read_text())
def fixture(key):
    if key not in FIXTURES: raise ValueError('Unknown demonstration')
    return read(FIXTURES[key])
def catalog():
    return [{'id':k,'description':e.get('scenario_description',EXTRA.get(k,k)), 'entity':e['entity'],'year':e['year']} for k,p in FIXTURES.items() for e in [read(p)]] + [{'id':'FIC-AG-01','description':EXTRA['FIC-AG-01'],'entity':'domestic_c_corp','year':2025}]
def amount(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{1,7}(?:\.\d{1,2})?',v): raise ValueError('Use nonnegative fictional amounts up to 9,999,999.99')
    return v

def get_demo(key):
    if key=='FIC-AG-01':
        r=read(DATA/'v3/auditguard-report.json'); c=read(DATA/'v3/auditguard-confirmation.json')
        return {'id':key,'year':2025,'entity':'domestic_c_corp','scenario_description':EXTRA[key],'documents':[], 'adjustments':r['adjustments'],'original_tb':r['unadjusted_tb'],'proposed_tb':r['adjusted_tb'],'tax_mapping':c['tax_account_mapping'],'estimated_payments':c['estimated_payments']}
    e=fixture(key); e['scenario_description']=e.get('scenario_description',EXTRA.get(key,key));return e

def prepare(payload):
    if not isinstance(payload,dict) or set(payload)-{'id','edits','correction','confirm','format'}:raise ValueError('Unsupported input fields')
    key=payload.get('id'); edits=payload.get('edits',{}); fmt=payload.get('format','structured')
    if not isinstance(key,str) or not isinstance(edits,dict) or len(edits)>40:raise ValueError('Invalid demo selection')
    if fmt not in ('structured','pdf','txt','json','csv','xlsx'):raise ValueError('Invalid source template format')
    if key=='FIC-AG-01':
        if payload.get('confirm') is not True:raise ValueError('Confirm all fictional accounting adjustments and separately stipulated tax treatment first')
        if set(edits)-{'estimated_payments'}:raise ValueError('Only estimated payments editable in this exercise')
        r=read(DATA/'v3/auditguard-report.json'); c=read(DATA/'v3/auditguard-confirmation.json')
        if 'estimated_payments' in edits:c['estimated_payments']=amount(edits['estimated_payments'])
        imported=import_review(r,c)
        e={'id':key,'year':2025,'entity':'domestic_c_corp','synthetic':True,'scope_reviewed':True,'special_issues':[],'documents':[],'expected_documents':[],'corporate_record':imported['record']}
        result=prepare_v3(e);result['integration']={'accepted_adjustment_ids':imported['accepted_adjustment_ids'],'confirmed_adjusted_trial_balance':imported['confirmed_adjusted_trial_balance'],'limitations':imported['limitations']};return result
    e=fixture(key); original=copy.deepcopy(e.get('documents',[])); allowed={}
    for i,d in enumerate(e.get('documents',[])):
        for k in FIELDS.get(d.get('type'),{}).values():
            if k in d: allowed[f'{i}.{k}']=(d,k)
    if 'corporate_record' in e:allowed['estimated_payments']=(e['corporate_record'],'estimated_payments')
    for k,v in edits.items():
        if k not in allowed:raise ValueError('Unsupported edit')
        target,field=allowed[k];target[field]=amount(v)
    # For the bundled W-2 example, run the real parser on all supported formats.
    # Edits are a separate synthetic correction to extracted source values.
    if key=='FIC-V3-01' and fmt!='structured':
        x=identify((DATA/'v3/documents'/f'synthetic-w2.{fmt}').read_bytes(),'.'+fmt)
        for p in x['provenance']:
            field=p['field']; edit='0.'+field
            if edit in edits and edits[edit]!=p['original']:
                p['original_extracted']=p['original'];p['original']=edits[edit];p['amount']=str(Decimal(edits[edit]).quantize(Decimal('.01')));p['method']+=' / confirmed fictional correction';x['document'][field]=p['amount']
        result=prepare_v3(e,[x])
    elif fmt!='structured':raise ValueError('Bundled file templates are available for the single W-2 demonstration only')
    else:result=prepare_v3(e)
    result['demo_edits']=[{'field':k,'new':v,'original':str(original[int(k.split('.')[0])][k.split('.')[1]]) if '.' in k else str(fixture(key)['corporate_record']['estimated_payments'])} for k,v in edits.items()]
    return result

@app.middleware('http')
async def headers(request,call_next):
    response=await call_next(request)
    response.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",'Cache-Control':'no-store'})
    return response
@app.get('/')
def home(): return FileResponse(ASSETS/'index.html')
@app.get('/{name}')
def static(name:str):
    if name not in ('app.js','style.css','favicon.svg'):raise HTTPException(404)
    return FileResponse(ASSETS/name)
@app.get('/api/health')
def health():return {'status':'ok','engine':'3.0.0','mode':'synthetic-only'}
@app.get('/api/demos')
def demos():return catalog()
@app.get('/api/demo/{key}')
def demo(key:str):
    try:return get_demo(key)
    except ValueError:raise HTTPException(404,'Unknown demonstration')
@app.get('/api/methodology/rules')
def methodology():return {'authority':(ROOT/'docs/v3/authority-register.md').read_text(),'scope':(ROOT/'docs/v3/support-matrix.md').read_text()}
async def body(request):
    if request.headers.get('content-type','').split(';')[0]!='application/json':raise HTTPException(415,'JSON required')
    origin=request.headers.get('origin')
    if origin and origin not in ('http://'+request.headers.get('host',''),'https://'+request.headers.get('host','')):raise HTTPException(403,'Cross-origin request rejected')
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>16000:raise HTTPException(413,'Request too large')
    try:return strict_json(data.decode())
    except Exception:raise HTTPException(400,'Invalid JSON')
from starlette.concurrency import run_in_threadpool
@app.post('/api/prepare')
async def calculate(request:Request):
    p=await body(request)
    try:r=await run_in_threadpool(prepare,p);return JSONResponse(json.loads(json.dumps(r,default=str,allow_nan=False)))
    except (ValueError,KeyError,TypeError):raise HTTPException(400,'Check selected fictional demo, amount limits and confirmations')

def make_export(p,kind):
    r=prepare(p)
    with tempfile.TemporaryDirectory() as t:
        out=Path(t)/'package';export(r,out)
        if kind=='xlsx':return (out/'workpapers.xlsx').read_bytes()
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.iterdir()):z.write(f,f.name)
        return b.getvalue()
@app.post('/api/export/{kind}')
async def download(kind:str,request:Request):
    if kind not in ('xlsx','zip'):raise HTTPException(404)
    p=await body(request)
    try:data=await run_in_threadpool(make_export,p,kind)
    except (ValueError,KeyError,TypeError):raise HTTPException(400,'Check fictional inputs and confirmations')
    return Response(data,media_type='application/zip' if kind=='zip' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename="taxguard-educational.{kind}"'})
