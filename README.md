# gearbox

Parametric, 3D-printable planetary gearbox, written in [build123d](https://github.com/gumyr/build123d).

Web app (change options, preview, download): https://linhtrucvo.github.io/Bico_Plantary_Gear_Pro/

This project is the successor of [Bico_Plantary_Gear](https://github.com/LinhTrucVo/Bico_Plantary_Gear), starting from commit `34f0e08`.

## Options

### Tổ hợp

Combo box xếp tổ hợp theo hiệu quả từ cao xuống thấp. Bản đã review đứng đầu.

Ưu tiên tỷ số một cấp thường gặp trên hộp NEMA17 (khoảng 3.5 đến 5), răng thẳng, vòng bi 693, và thân vừa motor. Bản 4.5:1 giữ kích thước đã review, dùng vòng bi 6908 và 693.

| File | Tổ hợp | Lý do |
|---|---|---|
| `nema17_45.json` | NEMA17, M1, 4.5:1, vòng bi 6908 và 693 | Bản đã review, thân Ø75 |
| `nema17_45_oilite.json` | NEMA17, M1, 4.5:1, bạc đồng | Bản đã review, không cần vòng bi |
| `nema17_5.json` | NEMA17, M1, 5:1, vòng bi | Tỷ số một cấp phổ biến |
| `nema17_4.json` | NEMA17, M1, 4:1, vòng bi | Tỷ số một cấp phổ biến, thân nhỏ hơn bản mặc định |
| `nema17_35.json` | NEMA17, M1, 3.5:1, vòng bi | Gần tỷ số 3.71 thường gặp |
| `nema17_1.json` | NEMA17, 1:1 | Truyền thẳng khi không cần giảm tốc |
| `nema23_45.json` | NEMA23, M1, 4.5:1, vòng bi | Motor NEMA23, thân theo mặt motor |
| `bldc_2808_m08.json` | BLDC 2808, M0.8, 4.5:1 | Hộp gọn hơn bản M1 |

### Preset mặc định

Bản mặc định: NEMA17, module 1, răng thẳng, tỷ số 4.5:1 (16/20/56 răng), thân Ø75, cao 37.9 mm từ mặt motor đến mặt nắp. Trên web đó là preset `nema17_45` (`nema17_45.json`).

Các tổ hợp trong combo box đã qua kiểm tra chạy tự động. Chỉ hai bản mặc định là đã review hình học. Chưa tổ hợp nào được test in. Cân nhắc trước khi in.

| Tổ hợp | Đã review | Đã test chạy | Đã test in |
|---|---|---|---|
| NEMA17, M1, 4.5:1, vòng bi 6908 và 693 (`nema17_45.json`) | Có | Có | Chưa |
| NEMA17, M1, 4.5:1, bạc đồng (`nema17_45_oilite.json`) | Có | Có | Chưa |
| Các tổ hợp đề xuất và kém hiệu quả khác trong `configs/` | Chưa | Có | Chưa |
| Tỷ số 15:1 | Không lắp được với 3 planet | Không | Chưa |

### Option khác

Trên trang web, chọn một tổ hợp có sẵn rồi chỉnh độ khít khi in. File trong `configs/` ghi mã option, không phải nhãn. Option không ghi thì dùng mặc định. Các kích thước còn lại được tính trong `design.py`. Tổ hợp không lắp được sẽ bị từ chối khi build.

| Option | Mặc định | Giá trị hỗ trợ |
|---|---|---|
| `preset` | `nema17_45` | các tổ hợp trong các bảng tổ hợp |
| `module` | `1` | `0.3`, `0.5`, `0.8`, `1`, `1.5` |
| `motor` | `nema17` | `nema17`, `nema23`, `bldc_1503`, `bldc_1504`, `bldc_2208`, `bldc_2804`, `bldc_2808`, `bldc_4015` |
| `tooth` | `spur` | `spur` răng thẳng, `helical` răng chéo |
| `ratio` | `4.5` | `1`, `3.5`, `4`, `4.5`, `5`, `6`, `7`, `8`, `9`, `10`, `12`, `15` |
| `output_support` | `6908` | `6908` vòng bi 6908, `bushing` bạc đồng 40x44x12 và ống lót nhựa |
| `planet_support` | `bearing` | `bearing` vòng bi 693 và chốt Ø3, `bushing` bạc đồng 8x6x10 và chốt Ø6 |
| `tooth_h` | `10` | chiều cao răng, `4` đến `20` |
| `carrier_shaft_h` | `21.8` | chiều cao từ đáy đĩa carrier đến mặt trên trục ra, `15` đến `40` |
| `out_bush_bore` | `40` | lỗ bạc trục ra, dùng khi `output_support` là `bushing` |
| `out_bush_od` | `44` | đường kính ngoài bạc trục ra, dùng khi `output_support` là `bushing` |
| `out_bush_h` | `12` | chiều cao bạc trục ra, dùng khi `output_support` là `bushing` |
| `planet_bush_od` | `8` | đường kính ngoài bạc planet, dùng khi `planet_support` là `bushing` |
| `planet_bush_bore` | `6` | lỗ bạc planet và đường kính chốt, dùng khi `planet_support` là `bushing` |
| `planet_bush_h` | `10` | chiều cao bạc planet, dùng khi `planet_support` là `bushing` |
| `out_bore` | `5.25` | `2` đến mức mép lỗ còn cách 4 lỗ kia và mép trục ít nhất 1 mm |
| `out_hole` | `5` | `2` đến `20`; lỗ in = giá trị + bù lỗ |
| `fit_hole` | `0.15` | `0.15` đến `0.3`, bước `0.05` |
| `contour_comp` | `0` | `-0.2` đến `0.1`, bước `0.05` |

### Tổ hợp kém hiệu quả

Các tổ hợp này chạy được nhưng kém hơn về kích thước, độ bền khi in, hoặc độ khó in.

| File | Tổ hợp | Lý do |
|---|---|---|
| `nema17_6.json` | NEMA17, M1, 6:1 | Thân lớn hơn mức cần cho tỷ số này |
| `nema17_45_helical.json` | NEMA17, M1, 4.5:1, răng chéo | Khó in hơn răng thẳng, cùng kích thước |
| `bldc_2808_45.json` | BLDC 2808, M1, 4.5:1 | Thân Ø75 rộng hơn motor Ø34.8 |
| `nema17_m15.json` | NEMA17, M1.5, 4.5:1 | Module lớn, thân lớn |
| `nema17_m03.json` | NEMA17, M0.3, 4.5:1 | Răng nhỏ, khó in và yếu |

### Tổ hợp không hiệu quả

Tỷ số 7 đến 12 lắp được nhưng thân rất lớn, không đưa vào combo box. Tỷ số 15:1 không lắp được với 3 planet.

### Ghi chú

Mỗi mã BLDC theo một mẫu. Hãng khác cùng mã có thể khác lỗ bắt và trục.

| Option | Mẫu dùng để lấy kích thước |
|---|---|
| NEMA17 | Mô hình đang dùng: mặt 42.3, lỗ 31, pilot Ø22x2, trục Ø5 dài 15 |
| NEMA23 | NEMA ICS 16: mặt 56.4, lỗ 47.14, pilot Ø38.1x1.6, lỗ Ø5.1, trục Ø6.35 |
| `bldc_1503` | VCI SPARK 1503: Ø19x15.4, trục Ø1.5 dài 3, 4x M2 trên vòng Ø12 |
| `bldc_1504` | iFlight XING 1504: Ø21.6, trục Ø1.5 nhô 4.0, 4x M2 bước 9x9 |
| `bldc_2208` | DFRobot FIT1035: Ø27.5, trục Ø3 nhô 1.5, 4x M3 bước 16x19 |
| `bldc_2804` | DFRobot FIT1034: Ø34.5, trục rỗng Ø12 nhô 4.5, 4x M2.5 bước 13.4 |
| `bldc_2808` | EMAX E3 2808: Ø34.8, trục Ø5 nhô 15, 4x M3 trên vòng Ø19 |
| `bldc_4015` | DFRobot FIT1036: Ø45, trục rỗng Ø10, 4x M2.5 trên vòng Ø26 |


Gear pressure angle is 20°.

## Folder structure

```
.
├── configs/            gearbox versions, one JSON file each
├── src/gearbox/        Python package: all the CAD logic
├── web/                source of the browser app
├── tests/              automated tests of the code, reviewed configs only
├── .github/workflows/  CI: test, build, publish downloads and the web app
├── pyproject.toml      dependencies and the `gearbox` command
├── preview.py          3D preview in OCP Viewer
├── uv.lock             exact library versions (generated by uv)
├── _cache/             preview cache (not committed)
├── _report/            output of `gearbox combinations` (not committed)
├── _dist/              output of `gearbox build` (not committed)
└── _site/              output of `gearbox web` / `serve` (not committed)
```

Folders starting with `_` are generated. Do not edit them: they are deleted and recreated by the commands.

### `configs/`

Each file is one gearbox version. Options that are not listed use the defaults in `src/gearbox/config.py`.

| File | Bearings |
|---|---|
| `nema17_45.json` | ball bearings (6908 output, 693 planets, Ø3 pins) |
| `nema17_45_oilite.json` | bronze bushings (40x44x12 with a printed sleeve, 8x6x10, Ø6 pins) |
| `nema17_45_oilite_example.json` | same as `nema17_45_oilite.json`, with the new size options written at their defaults |
| other preset files | same bearing or bushing choice as the preset name; see the tables above |

To add a version, add a file such as `configs/loose.json` containing `{ "fit_hole": 0.2 }`. Below 0.15 the teeth collide, so smaller values are refused. `nema17_45_oilite_example.json` is a template for the tooth height, carrier shaft height and bushing size options.

#### Stacked stages

The reviewed plate has the Ø40.3 bore, so a reviewed stage can sit on another one. A stacked stage also gets `plate_washer`; the stage on the motor does not. `shaft_key` is only needed for a shaft with a flat.

### `src/gearbox/`

Data flows `config.py` → `design.py` → `model.py` → exports and checks. Read them in that order to learn the project.

| File | Role |
|---|---|
| `config.py` | every option the user can change (`OPTIONS`) |
| `design.py` | every derived dimension, and the design rules |
| `model.py` | which parts exist, how many, where they sit |
| `parts/` | builds the 3D solid of each part |
| `gears.py`, `involute.py` | tooth outlines (FreeCAD's involute code), gear motion, collision sweep |
| `checks.py` | acceptance checks |
| `export.py`, `meshio.py` | STEP, STL and 3MF files |
| `bom.py`, `report.py`, `render.py` | bill of materials, PDF and pictures |
| `webapi.py` | functions called by the web app |
| `cli.py` | the `gearbox` command |
| `combinations.py` | on-demand experiment of option combinations |

### `web/`

The page runs the Python package inside the browser with [Pyodide](https://pyodide.org/), so no server does the CAD work.

| File | Role |
|---|---|
| `index.html`, `style.css` | page layout and styling |
| `app.js` | form, status and downloads |
| `viewer.js` | 3D preview |
| `worker.js`, `boot.py` | run Python in the background |

## Setup

Install [uv](https://docs.astral.sh/uv/) (Windows: `winget install astral-sh.uv`), then:

```
uv sync
```

## Build

```
uv run gearbox build
```

Writes STEP, STL, 3MF and BOM files to `_dist/<config>/`, and zip files to `_dist/release/`. The whole `_dist/` folder is deleted first.

Build does **not** run the checks, to save time. It still rejects invalid options and combinations.

```
uv run gearbox build configs/nema17_45_oilite.json    # one version only
uv run gearbox build --check                # check reviewed configs first (used by CI)
```

## Test

Testing is separate from building. Regular tests cover only the reviewed configs: `nema17_45.json` and `nema17_45_oilite.json`. A config joins that set after geometry review, a real test, and approval. The list is `REVIEWED_CONFIGS` in `src/gearbox/config.py`.

| Command | What it does |
|---|---|
| `uv run gearbox check` | acceptance checks for the reviewed configs |
| `uv run gearbox check --fast` | same, without the slow 3D interference check |
| `uv run gearbox check configs/nema17_5.json` | check one file, reviewed or not |
| `uv run pytest` | automated tests of the code, on the reviewed configs |

Run both `check` and `pytest` before pushing.

`tests/web_smoke.mjs` tests the web app's CAD engine. It needs Node.js and the `pyodide` package, and runs in CI.

### Thử tổ hợp (chỉ khi cần)

Tổ hợp chưa review không nằm trong pytest hay `gearbox check` mặc định. Khi thêm giá trị vào `OPTIONS`, hoặc khi muốn xem tổ hợp khác, chạy script thử nghiệm. Nó ghi `_report/report.md` và `_report/report.json`: tổ hợp lỗi hay không, kích thước, layout, và kinh phí / độ tối ưu (thân so với motor, kiểu răng, tỷ số, vòng bi hay bạc). Không có đơn giá; “tối ưu” là nhận xét layout và chi phí tương đối.

```
uv run gearbox combinations --changed motor
uv run gearbox combinations --changed ratio --option motor=nema17
uv run gearbox combinations --option module=0.5 --option motor=nema17 --solids
uv run gearbox combinations
```

`--changed` chỉ đổi một option, các option còn lại giữ mặc định. Không có `--changed` thì script duyệt tích Descartes của module, motor, kiểu răng, tỷ số và hai ổ đỡ: rất lâu, chỉ chạy khi thật sự cần. `--solids` dựng khối, cân nhựa và chạy check nhanh. `--full` thêm kiểm tra chồng chéo 3D.

Khi nhờ AI thêm giá trị option, yêu cầu chạy `gearbox combinations --changed <option>` rồi đọc `_report/report.md`. Chỉ đưa tổ hợp vào `configs/`, combo box, và `REVIEWED_CONFIGS` sau khi đã review, test.

## Web app

```
uv run gearbox serve    # build into _site/ and serve it at http://localhost:6969
uv run gearbox web      # build into _site/ only
```

## Preview

`preview.py` shows the model in the OCP CAD Viewer panel of Cursor / VS Code. Nothing needs to be exported.

Once: install the **OCP CAD Viewer** and **Jupyter** extensions, run `uv sync`, and select `.venv` as the Python interpreter.

Then:

1. Open `preview.py`. The viewer panel opens by itself.
2. Click **Run Cell** above cell 1 (setup). Do this once.
3. Click **Run Cell** above cell 2 to see the model. After changing code or a config, save and run cell 2 again (`Shift+Enter` with the cursor in it).

Python keeps running between runs, so cell 2 takes about 2 s; running the whole file takes about 5 s. Code edits in `src/` are reloaded automatically; if the view looks wrong, restart the kernel and run both cells.

The ring gear is slow to build, so the preview caches it in `_cache/` (safe to delete). Other commands do not use the cache.

- Changing any value the ring currently uses rebuilds the cache automatically.
- If you make the ring depend on a **new** value, add it to `values` in `cached_ring` (`preview.py`), otherwise later changes to it are not noticed. The same applies to a new source file, which goes in the module list of `code`.

Edit `CONFIG` in cell 2 to choose which gearbox is shown, and set `EXPLODE` to `True` for an exploded view or `False` for the assembled one. If only the OCP logo appears, the model went to another viewer: close the other viewers and run again.

## Publishing

A push to `main` runs `.github/workflows/build.yml`, which tests the code, checks the reviewed configs, builds, and publishes the downloads as the `latest-build` release. Unreviewed configs in `configs/` are built, not checked.

Publishing the web app also needs GitHub Pages: **Settings → Pages → Source → GitHub Actions**.
