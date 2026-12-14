"""Local synthetic-only demo. No network calls, user accounts or persistent storage."""
import base64, io, json, secrets, tempfile, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .v3 import ROOT, identify, prepare_v3, export, SUPPORTED_EXT
from .io import strict_json

TOKEN=secrets.token_hex(32)
MAX_BODY=8_000_000
PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TaxGuard AI | Local lab</title><style>
*{box-sizing:border-box}body{margin:0;font:15px system-ui;color:#172b3a;background:#f4f7fa}header{background:#183b56;color:white;padding:24px 5%}main{max-width:1100px;margin:24px auto;padding:0 18px}h1{margin:0;font-size:26px}h2{font-size:20px}p{line-height:1.6}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.panel{padding:20px;border:1px solid #d5e0e8;background:white;border-radius:12px;margin-bottom:16px}textarea{width:100%;min-height:330px;font:13px monospace;padding:10px;border:1px solid #bacbd8;border-radius:5px}button,select{font:inherit;padding:10px;border-radius:6px;border:1px solid #aabfcf;background:white;margin:4px}button{cursor:pointer;background:#183b56;color:white}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px monospace;max-height:640px;overflow:auto}.warn{background:#fff4db;padding:12px;border-radius:8px}.small{font-size:13px;color:#486478}label{display:block;margin:10px 0}@media(max-width:750px){.grid{grid-template-columns:1fr}}</style>
<header><h1>TaxGuard AI <small>v3.0</small></h1><p>Local educational tax preparation lab · 2025 federal scope</p></header><main><p class="warn"><b>DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING.</b> Use synthetic data only. No external processing or storage. Only verified tax-table bands and restricted corporate calculations are supported.</p><div class="panel"><h2>1. Intake and source documents</h2><label>Preloaded synthetic engagement <select id="demo"></select><button id="load">Load demo</button></label><div class="grid"><div><label for="eng">Engagement JSON (editable)</label><textarea id="eng" spellcheck="false"></textarea></div><div><label for="files">Optional synthetic source templates</label><input id="files" type="file" multiple accept=".pdf,.txt,.json,.csv,.xlsx"><p class="small">Uploaded documents replace the engagement's embedded documents. Use the documented TaxGuard template; arbitrary IRS forms and scans are not supported. Corrected documents need explicit confirmation in the engagement JSON.</p><p id="filestatus"></p><button id="run">Prepare draft</button><button id="download">Export ZIP workpapers</button><p class="small">No filing, signing, client communication, or professional approval.</p></div></div></div><div class="panel"><h2>2. Preparation status and independent checks</h2><p id="status" role="status">Load a demo, then prepare it.</p><div class="grid"><div><h3>Return lines and calculations</h3><pre id="result"></pre></div><div><h3>Document register, provenance and review</h3><pre id="review"></pre></div></div></div></main>
<script>
const token=__TOKEN__; const el=id=>document.getElementById(id); const status=s=>el('status').textContent=s;
async function demos(){const r=await fetch('/api/demos'); const d=await r.json(); for(const id of d){const o=document.createElement('option');o.value=id;o.textContent=id;el('demo').append(o)} if(d.length)await load()}
async function load(){const r=await fetch('/api/demo/'+encodeURIComponent(el('demo').value));if(!r.ok){status('Demo unavailable');return}el('eng').value=JSON.stringify(await r.json(),null,2);el('files').value='';status('Demo loaded.');el('result').textContent='';el('review').textContent=''}
async function payload(){const files=[];for(const f of el('files').files){if(f.size>2000000)throw Error('File exceeds 2 MB');const a=new Uint8Array(await f.arrayBuffer());let s='';for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));files.push({name:f.name,content:btoa(s)})}return {engagement:JSON.parse(el('eng').value),files}}
async function run(download){try{status('Processing locally…');const r=await fetch(download?'/api/export':'/api/prepare',{method:'POST',headers:{'Content-Type':'application/json','X-TaxGuard-Token':token},body:JSON.stringify(await payload())});if(!r.ok){const d=await r.json();throw Error(d.error)}if(download){const u=URL.createObjectURL(await r.blob());const a=document.createElement('a');a.href=u;a.download='taxguard-synthetic-package.zip';a.click();URL.revokeObjectURL(u);status('Export generated. Human review required.');return}const d=await r.json();status(d.status);el('result').textContent=JSON.stringify({calculation:d.calculation,return_lines:d.return_lines},null,2);el('review').textContent=JSON.stringify({documents:d.document_register,source_index:d.source_index,issues:d.issues,review_checks:d.review_checks,client_questions:d.client_questions,limitations:d.limitations},null,2)}catch(e){status('Review required: '+e.message);el('result').textContent='';el('review').textContent=''}}
el('load').onclick=load;el('run').onclick=()=>run(false);el('download').onclick=()=>run(true);demos().catch(e=>status(e.message));</script></html>'''

def demo_map():
    return {p.stem:p for p in sorted((ROOT/'data'/'v3'/'engagements').glob('FIC-*.json'))}

def calculate_payload(payload):
    if not isinstance(payload,dict) or not isinstance(payload.get('engagement'),dict) or not isinstance(payload.get('files'),list): raise ValueError('Invalid request')
    e=payload['engagement']; files=payload['files']; extracted=[]
    if len(files)>10: raise ValueError('At most 10 files per request')
    for x in files:
        name=x['name']; ext=Path(name).suffix.lower()
        if Path(name).name!=name or '/' in name or '\\' in name or ext not in SUPPORTED_EXT: raise ValueError('Unsupported file name')
        extracted.append(identify(base64.b64decode(x['content'],validate=True),ext))
    return prepare_v3(e,extracted if files else None)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass # no user data in logs
    def _host_ok(self): return self.headers.get('Host') in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
    def send_data(self,data,kind='application/json',status=200,attachment=False):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'")
        if attachment:self.send_header('Content-Disposition','attachment; filename="taxguard-synthetic-package.zip"')
        self.end_headers(); self.wfile.write(data)
    def send_json(self,value,status=200): self.send_data(json.dumps(value,default=str,allow_nan=False).encode(),status=status)
    def do_GET(self):
        if not self._host_ok(): return self.send_json({'error':'Local host only'},403)
        if self.path=='/':return self.send_data(PAGE.replace('__TOKEN__',json.dumps(TOKEN)).encode(),'text/html; charset=utf-8')
        demos=demo_map()
        if self.path=='/api/demos': return self.send_json(list(demos))
        if self.path.startswith('/api/demo/') and self.path[10:] in demos: return self.send_json(strict_json(demos[self.path[10:]].read_text()))
        return self.send_json({'error':'Not found'},404)
    def do_POST(self):
        if not self._host_ok() or not secrets.compare_digest(self.headers.get('X-TaxGuard-Token',''),TOKEN): return self.send_json({'error':'Local request token required'},403)
        if self.path not in ('/api/prepare','/api/export'): return self.send_json({'error':'Not found'},404)
        if self.headers.get('Origin') not in (None,'http://'+self.headers['Host']): return self.send_json({'error':'Cross-origin request rejected'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=MAX_BODY: raise ValueError('Request size outside limit')
            result=calculate_payload(strict_json(self.rfile.read(n).decode()))
            if self.path=='/api/prepare':return self.send_json(result)
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'package';export(result,out); buf=io.BytesIO()
                with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
                    for p in sorted(out.iterdir()):z.write(p,p.name)
                return self.send_data(buf.getvalue(),'application/zip',attachment=True)
        except Exception as ex:
            # Do not echo arbitrary document contents or tracebacks.
            return self.send_json({'error':'Input could not be processed; verify synthetic template, scope and required fields. ('+type(ex).__name__+')'},400)

def main():
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler);print('TaxGuard synthetic lab: http://127.0.0.1:8765');server.serve_forever()
if __name__=='__main__':main()
