/* Browser-local Python runtime. No visitor inputs are sent to a server. */
"use strict";
const cdn = new URL("runtime/", self.location.href).href;
let runtime;
async function start() {
  importScripts(cdn + "pyodide.js");
  const py = await loadPyodide({ indexURL: cdn });
  const bundle = await fetch("engine.zip");
  if (!bundle.ok) throw Error("Engine package unavailable");
  py.unpackArchive(await bundle.arrayBuffer(), "zip", {
    extractDir: "/taxguard-demo",
  });
  py.runPython(
    "import sys,json\nsys.path.insert(0,'/taxguard-demo')\nfrom browser_api import dispatch\ndef dispatch_json(path, raw):\n    return json.dumps(dispatch(path,raw),default=str,allow_nan=False)",
  );
  return py;
}
let queue = Promise.resolve();
self.onmessage = ({ data: m }) => {
  queue = queue.then(async () => {
    try {
      const py = await (runtime ??= start());
      py.globals.set("request_path", m.path);
      py.globals.set("request_raw", m.raw ?? null);
      if (m.path.startsWith("/api/export/")||["/lab/pdf","/lab/xlsx","/lab/star/pdf","/lab/star/xlsx"].includes(m.path)) {
        const proxy = py.runPython("dispatch(request_path, request_raw)");
        const bytes = proxy.toJs();
        proxy.destroy();
        const buffer = bytes.buffer.slice(
          bytes.byteOffset,
          bytes.byteOffset + bytes.byteLength,
        );
        self.postMessage({ id: m.id, buffer }, [buffer]);
      } else {
        const json = py.runPython("dispatch_json(request_path, request_raw)");
        self.postMessage({ id: m.id, json });
      }
    } catch (err) {
      self.postMessage({
        id: m.id,
        error: m.path.startsWith("/lab/") ? (String(err).match(/ValueError: ([^\n]+)/)?.[1]||"Cannot process this file or amount. Check the format and use a smaller, unencrypted file.") : "TaxGuard could not run this request. Check fictional inputs, required confirmations, and browser runtime availability.",
      });
      console.error(err);
    }
  });
};
