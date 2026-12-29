// Runs the published web app's Python side in Node: same Pyodide, same boot.py, same gearbox.zip as the browser.
// Usage: gearbox web && npm install --no-save pyodide@<version in web/worker.js> && node tests/web_smoke.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import { loadPyodide } from "pyodide";

const site = process.argv[2] ?? "_site";
const read = (name) => fs.readFileSync(`${site}/${name}`);

const py = await loadPyodide();
assert.ok(read("worker.js").includes(`/v${py.version}/`), `worker.js does not use Pyodide ${py.version}`);
await py.loadPackage(["micropip", "numpy", "scipy", "fonttools", "requests", "pillow"], { messageCallback: () => {} });
py.globals.set("PINS", py.toPy(Object.entries(JSON.parse(read("versions.json"))).map(([n, v]) => `${n}==${v}`)));
await py.runPythonAsync(read("boot.py").toString());
py.unpackArchive(new Uint8Array(read("gearbox.zip")).buffer, "zip");
await py.runPythonAsync("import json, gearbox.webapi as api");

const preview = (config) => {
  py.globals.set("CONFIG", JSON.stringify(config));
  return JSON.parse(py.runPython("json.dumps(api.preview(CONFIG))"));
};

const here = preview({});
const desktop = JSON.parse(read("default.json"));
assert.deepEqual(here.summary, desktop.summary, "browser and desktop must compute the same gearbox");
assert.deepEqual(here.bom, desktop.bom);
assert.ok(here.checks.every((c) => c.ok), JSON.stringify(here.checks.filter((c) => !c.ok)));
assert.ok(preview({ ratio: "6:1", output_support: "bushing" }).checks.every((c) => c.ok));
assert.ok(preview({ output_hole_d: 8, output_hole_pcd: 28 }).problems.length > 0, "impossible values must be refused");

const zip = py.runPython('api.download("{}", \'["step", "stl", "3mf", "bom"]\')').toJs();
const text = Buffer.from(zip).toString("latin1");
for (const f of ["step/gearbox_assembly.step", "stl/sun.stl", "3mf/print_all.3mf", "bom/BOM.csv", "config.json"]) assert.ok(text.includes(f), f);
console.log(`web app OK (${(zip.length / 1e6).toFixed(1)} MB download)`);
