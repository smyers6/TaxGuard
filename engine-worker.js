/* Browser-local Python runtime. No visitor inputs are sent to a server. */
'use strict';
const cdn='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';
let runtime;
async function start(){
 importScripts(cdn+'pyodide.js');
 const py=await loadPyodide({indexURL:cdn});
 await py.loadPackage('micropip');
 await py.runPythonAsync("import micropip\nawait micropip.install(['openpyxl==3.1.5','XlsxWriter==3.2.9','pypdf==5.9.0','et-xmlfile==2.0.0'])");
 const manifest=await fetch(new URL('runtime-files.json',self.location.href));if(!manifest.ok)throw Error('Runtime manifest unavailable');
 const files=await manifest.json();
 await Promise.all(files.map(async p=>{const r=await fetch(new URL(p,self.location.href));if(!r.ok)throw Error('Missing engine asset: '+p);const data=new Uint8Array(await r.arrayBuffer());const dir=p.slice(0,p.lastIndexOf('/'));if(dir)py.FS.mkdirTree('/taxguard-demo/'+dir);else py.FS.mkdirTree('/taxguard-demo');py.FS.writeFile('/taxguard-demo/'+p,data)}));
 py.runPython("import sys,json\nsys.path.insert(0,'/taxguard-demo')\nfrom browser_api import dispatch\ndef dispatch_json(path, raw):\n    return json.dumps(dispatch(path,raw),default=str,allow_nan=False)");
 return py;
}
let queue=Promise.resolve();
self.onmessage=({data:m})=>{queue=queue.then(async()=>{try{const py=await(runtime??=start());py.globals.set('request_path',m.path);py.globals.set('request_raw',m.raw??null);if(m.path.startsWith('/api/export/')){const proxy=py.runPython('dispatch(request_path, request_raw)');const bytes=proxy.toJs();proxy.destroy();const buffer=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);self.postMessage({id:m.id,buffer},[buffer]);}else{const json=py.runPython('dispatch_json(request_path, request_raw)');self.postMessage({id:m.id,json});}}catch(err){self.postMessage({id:m.id,error:'TaxGuard could not run this request. Check fictional inputs, required confirmations, and browser runtime availability.'});console.error(err)}})};
