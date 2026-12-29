// Runs the Python package `gearbox` (the same code as the desktop build) in the browser with Pyodide.
// No server is involved: everything stays on the user's computer.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const say = (text, progress) => postMessage({ type: "status", text, progress });

async function boot() {
  say("Đang tải Python...", 5);
  const py = await loadPyodide();
  say("Đang tải thư viện toán...", 20);
  await py.loadPackage(["micropip", "numpy", "scipy", "fonttools", "requests", "pillow"], { messageCallback: () => {} });
  say("Đang tải lõi CAD (khoảng 30 MB, lần sau nhanh hơn)...", 40);
  const pins = await (await fetch("versions.json")).json();
  py.globals.set("PINS", py.toPy(Object.entries(pins).map(([n, v]) => `${n}==${v}`)));
  await py.runPythonAsync(await (await fetch("boot.py")).text());
  say("Đang khởi động lõi CAD...", 80);
  py.unpackArchive(await (await fetch("gearbox.zip")).arrayBuffer(), "zip");
  await py.runPythonAsync("import json, gearbox.webapi as api");
  say("Sẵn sàng", 100);
  return py;
}

const ready = boot();
ready.then(() => postMessage({ type: "ready" }), (e) => postMessage({ type: "fatal", text: String(e.message || e).slice(-600) }));

onmessage = async ({ data }) => {
  const { id, cmd, config, kinds } = data;
  try {
    const py = await ready;
    py.globals.set("CONFIG", config);
    if (cmd === "preview") {
      postMessage({ type: "reply", id, result: JSON.parse(py.runPython("json.dumps(api.preview(CONFIG))")) });
    } else if (cmd === "download") {
      py.globals.set("KINDS", JSON.stringify(kinds));
      const proxy = py.runPython("api.download(CONFIG, KINDS)");
      const bytes = proxy.toJs();
      proxy.destroy();
      postMessage({ type: "reply", id, result: bytes }, [bytes.buffer]);
    }
  } catch (e) {
    postMessage({ type: "reply", id, error: String(e.message || e).trim().split("\n").pop() });
  }
};
