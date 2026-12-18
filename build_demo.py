"""Build a self-contained static demo. Only explicitly listed files are shipped."""

import json, shutil, sys, subprocess, zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "dist"
out.mkdir(exist_ok=True)
for name in [
    "index.html",
    "social.png",
    "icon.png",
    "favicon.svg",
    "style.css",
    "app.js",
    "engine-worker.js",
]:
    shutil.copy(root / name, out / name)
shutil.copytree(root / "fonts", out / "fonts", dirs_exist_ok=True)
runtime = out / "runtime"
runtime.mkdir(exist_ok=True)
for name in [
    "pyodide.js",
    "pyodide.asm.js",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
]:
    shutil.copy(root / "node_modules/pyodide" / name, runtime / name)
wheels = root / ".wheels"
import os
seed=os.environ.get('TG_OFFLINE_SEED')
if not seed and not list(wheels.glob("*.whl")):
    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "pip",
            "download",
            "--only-binary=:all:",
            "--no-deps",
            "-r",
            str(root / "requirements.txt"),
            "-d",
            str(wheels),
        ]
    )
with zipfile.ZipFile(out / "engine.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
    for f in json.loads((root / "runtime-files.json").read_text()):
        bundle.write(root / f, f)
    if seed:
        with zipfile.ZipFile(seed) as z:
            for name in z.namelist():
                if name.split('/')[0].lower().startswith(('pypdf','openpyxl','et_xmlfile','et-xmlfile','xlsxwriter')):
                    bundle.writestr(name,z.read(name))
    for req in ([] if seed else (root / "requirements.txt").read_text().splitlines()):
        if not req:
            continue
        pkg, version = req.lower().replace("-", "_").split("==")
        (wheel,) = [
            p
            for p in wheels.glob("*.whl")
            if p.name.lower().startswith(f"{pkg}-{version}-")
            and p.name.endswith("none-any.whl")
        ]
        with zipfile.ZipFile(wheel) as z:
            for name in z.namelist():
                bundle.writestr(name, z.read(name))
for target, extra in [("app.js", "studio.js"), ("style.css", "studio.css")]:
    with (out / target).open("a",encoding="utf8") as f:
        f.write("\n" + (root / extra).read_text(encoding="utf8"))

import northstar, gzip
def append(name,data):
    with (out/name).open('a',encoding='utf8') as fp:fp.write(data)
append('style.css',(root/'release.css').read_text(encoding='utf8'))
js=out/'app.js'
js.write_text(js.read_text(encoding='utf8').replace('DATA_HERE',json.dumps(northstar.model(northstar.BASE,[True]*3),default=float)),encoding='utf8')
for path in out.rglob('*'):
    if path.suffix in ('.js','.css','.html','.wasm','.json'):
        path.with_suffix(path.suffix+'.gz').write_bytes(gzip.compress(path.read_bytes(),mtime=0))
