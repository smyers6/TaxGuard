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
if not list(wheels.glob("*.whl")):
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
    for req in (root / "requirements.txt").read_text().splitlines():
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
    with (out / target).open("a") as f:
        f.write("\n" + (root / extra).read_text())
