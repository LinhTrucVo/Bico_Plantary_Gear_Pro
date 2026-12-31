# AGENTS.md

Developed on Windows (PowerShell).

Project overview, folder structure, file roles and commands are in [README.md](README.md). Read it before working on code, and do not repeat its content here.

## Save tokens

- Do not read or search `.venv/`, `_dist/`, `_site/`, `uv.lock` or `__pycache__/`.
- Do not scan the whole repo. Find the file in the README tables, then search for the symbol.

## Verify your change

Do not run tests, `gearbox check`, `pytest`, `gearbox build` or `gearbox web` unless the user asks.

Commands are described in the README.

- Docs only: nothing to run.
- `config.py`, `design.py`, `gears.py`, `parts/`, `model.py`: `gearbox check`, then `pytest` (about 5 min).
- Export, BOM, report: `pytest`, then `gearbox build`.
- `web/`, `webapi.py`: `gearbox web`.

`gearbox serve` runs until stopped: start it in the background.

## Rules

- Do not change a dimension unless the user asks. No test compares part shapes with reference values.
- Keep `build` free of checks by default. Testing is a separate command. CI uses `build --check`; keep that.
- Never edit or commit the generated `_` folders.
- Add an option only in `OPTIONS`, then use it in `design.py` or `parts/`. The web form is generated: do not hardcode options in `web/app.js`.
- Compute each dimension once, in `design.py`. Other modules only read it.
- Option values are the first item of each `choices` pair, not the label (`"bearing"`, not `"693"`).
- Do not change `configs/*.json` unless asked.
- User-facing text (labels, errors, BOM) is Vietnamese. Code and comments are English.
- `build123d` is pinned because the browser installs the same version. Do not upgrade it unless asked.
- If you change folders, commands or workflow, update `README.md`.
- Commit or push only when asked.
- Reply in the user's language (Vietnamese or English), briefly.
