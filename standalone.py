"""Package build_demo.py output as a single portable educational demo."""

from pathlib import Path
import json, base64

root = Path(__file__).parent / "dist"


def enc(f):
    return base64.b64encode(f.read_bytes()).decode()


assets = {p.name: enc(p) for p in (root / "runtime").iterdir()}
assets["engine.zip"] = enc(root / "engine.zip")
script = """const files=ASSETS;
function asset(path){
 const name=String(path).split('/').pop();
 if(!Object.hasOwn(files,name))throw Error('Missing local resource');
 const type=name.endsWith('.js')?'text/javascript':name.endsWith('.wasm')?'application/wasm':'application/octet-stream';
 return new Blob([Uint8Array.from(atob(files[name]),c=>c.charCodeAt(0))],{type});
}
self.fetch=async path=>new Response(asset(path));
const load=self.importScripts.bind(self);
self.importScripts=(...paths)=>load(...paths.map(p=>URL.createObjectURL(asset(p))));
""".replace("ASSETS", json.dumps(assets))
script += (
    (root / "engine-worker.js")
    .read_text()
    .replace(
        'new URL("runtime/", self.location.href).href',
        "'https://local.invalid/runtime/'",
    )
)
app = (root / "app.js").read_text()
a = app.index("new Worker(")
b = app.index(";", a)
app = (
    app[:a]
    + "new Worker(URL.createObjectURL(new Blob(["
    + json.dumps(script)
    + "],{type:'text/javascript'})))"
    + app[b:]
)
css = (root / "style.css").read_text()
for p in (root / "fonts").glob("*.woff2"):
    css = css.replace("fonts/" + p.name, "data:font/woff2;base64," + enc(p))
html = (
    (root / "index.html")
    .read_text()
    .replace("favicon.svg", "data:image/svg+xml;base64," + enc(root / "favicon.svg"))
)
html=html.replace('<meta property="og:image" content="social.png">','')
for img in ["icon.png"]:
    html = html.replace(img, "data:image/png;base64," + enc(root / img))
html = html.replace(
    '<link rel="stylesheet" href="style.css" />', "<style>" + css + "</style>"
).replace('<script defer src="app.js"></script>', "")
license_text = (
    "TaxGuard • MIT\n"
    + Path("LICENSE").read_text()
    + "\nPyodide 0.27.7 (MPL 2.0) source: https://github.com/pyodide/pyodide/tree/0.27.7\n"
    + "".join(p.read_text() for p in (root / "fonts").glob("*.txt"))
)
html = html.replace(
    "</body>",
    "<!-- "
    + license_text.replace("--", "- -")
    + " --><script>"
    + app.replace("</script", "<\\/script")
    + "</script></body>",
)
Path("TaxGuard-Demo.html").write_text(html)
