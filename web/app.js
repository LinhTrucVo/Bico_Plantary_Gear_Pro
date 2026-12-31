// Form, status and downloads.  The form is generated from schema.json (src/gearbox/config.py): do not add options here.
import { Viewer } from "./viewer.js";

const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};
const json = async (url) => (await fetch(url)).json();

const [{ options, defaults, presets }, first, build] = await Promise.all([json("schema.json"), json("default.json"), json("build.json")]);
const values = { ...defaults, ...fromHash() };
if (presets && presets[values.preset]) Object.assign(values, presets[values.preset], fromHash());
const viewer = new Viewer($("view"));
let ready = false, busy = false, dirty = false, valid = true;

// ---------------------------------------------------------------- form
function fromHash() {
  const out = {};
  for (const [k, v] of new URLSearchParams(location.hash.slice(1))) {
    const o = options.find((x) => x.key === k);
    if (!o) continue;
    if (o.choices) {
      const hit = o.choices.find(([c]) => String(c) === v);
      if (hit) out[k] = hit[0];
    } else if (v !== "" && Number.isFinite(+v)) out[k] = +v;
  }
  return out;
}

function changed() {
  return Object.fromEntries(options.filter((o) => values[o.key] !== o.default).map((o) => [o.key, values[o.key]]));
}

function buildForm() {
  const form = $("form");
  form.replaceChildren();
  const groups = Map.groupBy ? Map.groupBy(options, (o) => o.group) : options.reduce((m, o) => m.set(o.group, [...(m.get(o.group) || []), o]), new Map());
  let open = true;
  const hideDetail = options.some((o) => o.role === "preset");
  for (const [name, list] of groups) {
    const shown = list.filter((o) => !(hideDetail && o.role === "detail"));
    if (!shown.length) continue;
    const box = el("details", { open }, el("summary", { textContent: name }));
    open = false;
    for (const o of shown) {
      const id = "opt-" + o.key;
      let input;
      if (o.choices) {
        input = el("select", { id }, ...o.choices.map(([v, label]) => el("option", { value: v, textContent: label })));
        input.value = values[o.key];
      } else {
        input = el("input", { id, type: "number", min: o.min, max: o.max, step: o.step, value: values[o.key] });
      }
      input.addEventListener("change", () => {
        if (o.choices) values[o.key] = o.choices.find(([v]) => String(v) === input.value)[0];
        else if (input.value === "") input.value = values[o.key];
        else values[o.key] = +input.value;
        if (o.role === "preset" && presets && presets[values[o.key]]) Object.assign(values, presets[values[o.key]]);
        onChange();
      });
      const field = el("div", { className: "field" }, el("label", { htmlFor: id, textContent: o.label }),
        el("span", { className: "control" }, input, ...(o.choices ? [] : [el("span", { className: "unit", textContent: o.unit })])));
      if (o.help) {
        input.setAttribute("aria-describedby", id + "-help");
        field.append(el("small", { id: id + "-help", textContent: o.help + (o.choices ? "" : ` (${o.min} đến ${o.max})`) }));
      }
      box.append(field);
    }
    form.append(box);
  }
}

function onChange() {
  history.replaceState(null, "", "#" + new URLSearchParams(changed()));
  dirty = true;
  refresh();
}

// ---------------------------------------------------------------- worker
const worker = new Worker("worker.js", { type: "module" });
const waiting = new Map();
let nextId = 1;

function ask(message) {
  return new Promise((resolve, reject) => {
    waiting.set(nextId, { resolve, reject });
    worker.postMessage({ id: nextId++, ...message });
  });
}

worker.onmessage = ({ data }) => {
  if (data.type === "status") status(data.text, data.progress);
  else if (data.type === "fatal") status("Không khởi động được lõi CAD: " + data.text, null, true);
  else if (data.type === "ready") { ready = true; dirty ? refresh() : idle(); }
  else {
    const { resolve, reject } = waiting.get(data.id);
    waiting.delete(data.id);
    data.error ? reject(new Error(data.error)) : resolve(data.result);
  }
};
worker.onerror = (e) => status("Trình duyệt không chạy được lõi CAD. Hãy thử Chrome hoặc Edge bản mới. " + (e.message || ""), null, true);

function status(text, progress = null, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
  $("bar").hidden = progress === null || progress >= 100;
  if (progress !== null) $("bar").value = progress;
}

function idle() {
  status(valid ? "Mô hình đã cập nhật theo thông số bên trái." : "Thông số chưa hợp lệ, hình đang là bản trước đó.", null, !valid);
  buttons();
}

function buttons() {
  for (const b of document.querySelectorAll("[data-kinds]")) b.disabled = !ready || busy || !valid || dirty;
}

async function refresh() {
  buttons();
  if (!ready || busy) return;
  busy = true;
  while (dirty) {
    dirty = false;
    status("Đang dựng mô hình...");
    try {
      show(await ask({ cmd: "preview", config: JSON.stringify(values) }));
    } catch (e) {
      valid = false;
      problems([e.message]);
    }
  }
  busy = false;
  idle();
}

// ---------------------------------------------------------------- results
function problems(list) {
  $("problems").hidden = !list.length;
  $("problem-list").replaceChildren(...list.map((t) => el("li", { textContent: t })));
}

function show(result) {
  if (result.problems) {
    valid = false;
    problems(result.problems);
    return;
  }
  const failed = result.checks.filter((c) => !c.ok);
  valid = !failed.length;
  problems(failed.map((c) => `${c.name}: ${c.detail}`));
  $("checks-title").textContent = `Kiểm tra tự động: ${result.checks.length - failed.length}/${result.checks.length} đạt`;
  $("checks").replaceChildren(...result.checks.map((c) => el("li", { className: c.ok ? "ok" : "bad", textContent: `${c.name}: ${c.detail}` })));
  $("summary").replaceChildren(...Object.entries(result.summary).flatMap(([k, v]) => [el("dt", { textContent: k }), el("dd", { textContent: v })]));
  $("bom").replaceChildren(...result.bom.map((r) => el("tr", {}, ...[r.name, r.qty, r.source, r.note].map((t) => el("td", { textContent: t })))));
  partList(result.parts);
  viewer.setParts(result.parts);
}

function partList(parts) {
  const all = el("option", { value: "", textContent: "Cả hộp số" });
  const keep = viewer.focus && parts.some((p) => p.id === viewer.focus) ? viewer.focus : "";
  $("part").replaceChildren(all, ...parts.map((p) => el("option", { value: p.id, textContent: p.name })));
  $("part").value = keep;
  viewer.focus = keep || null;
}

function save(data, name, type) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  el("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

for (const b of document.querySelectorAll("[data-kinds]")) {
  b.addEventListener("click", async () => {
    busy = true;
    buttons();
    status("Đang tạo file, có thể mất đến một phút...");
    try {
      const bytes = await ask({ cmd: "download", config: JSON.stringify(values), kinds: b.dataset.kinds.split(",") });
      save(bytes, `gearbox-${values.output_support}-${b.dataset.name}.zip`, "application/zip");
      busy = false;
      idle();
    } catch (e) {
      busy = false;
      status("Không tạo được file: " + e.message, null, true);
      buttons();
    }
    if (dirty) refresh();
  });
}

$("save-config").addEventListener("click", () => save(JSON.stringify(values, null, 2) + "\n", "config.json", "application/json"));
$("share").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    status("Đã chép link. Người mở link sẽ thấy đúng thông số này.");
  } catch {
    prompt("Chép link này:", location.href);
  }
});
$("load-config").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    for (const o of options) if (o.key in data) values[o.key] = data[o.key];
    if (data.preset && presets && presets[data.preset]) Object.assign(values, presets[data.preset], data);
    buildForm();
    onChange();
  } catch {
    status("File này không phải config.json hợp lệ.", null, true);
  }
});
$("reset").addEventListener("click", () => {
  Object.assign(values, defaults);
  buildForm();
  onChange();
});
$("explode").addEventListener("input", (e) => { viewer.explode = +e.target.value; viewer.update(); });
$("explode").addEventListener("change", () => viewer.frame());
$("cut").addEventListener("change", (e) => { viewer.cut = e.target.checked; viewer.update(); });
$("part").addEventListener("change", (e) => { viewer.focus = e.target.value || null; viewer.update(); viewer.frame(); });

if (build.repo) {
  $("release").href = `https://github.com/${build.repo}/releases/latest`;
  $("source").href = `https://github.com/${build.repo}/tree/${build.commit}`;
  $("source").textContent = `Mã nguồn (${build.commit.slice(0, 7)})`;
} else $("links").hidden = true;

buildForm();
show(first);
dirty = Object.keys(changed()).length > 0;
buttons();
