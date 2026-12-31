"""Command line:  gearbox check | build | combinations | web | serve"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB_PACKAGES = ("build123d", "nanocct", "ocpsvg", "ocp-gordon", "bd-materials", "svgpathtools", "svgelements", "ezdxf",
                "anytree", "trianglesolver", "webcolors")


def _configs(paths):
    return [Path(p) for p in paths] or sorted((ROOT / "configs").glob("*.json"))


def _reviewed_configs(paths):
    from .config import REVIEWED_CONFIGS
    return [Path(p) for p in paths] or [ROOT / "configs" / name for name in REVIEWED_CONFIGS]


def _report(checks):
    failed = [c for c in checks if not c.ok]
    for c in failed:
        print(f"   FAIL  {c.name}: {c.detail}")
    print(f"   {len(checks) - len(failed)}/{len(checks)} checks passed")
    return not failed


def cmd_check(args):
    from . import checks
    from .config import load_config
    from .model import build_model
    ok = True
    for path in _reviewed_configs(args.config):
        print(f"== {path.name}")
        ok &= _report(checks.run_all(build_model(load_config(path)), full=not args.fast))
    return ok


def cmd_build(args):
    """_dist/<config>/...  plus the zip files for the release in _dist/release."""
    import matplotlib.image

    from . import bom, checks, export, report
    from .config import REVIEWED_CONFIGS, load_config
    from .model import build_model
    out = Path(args.out)
    shutil.rmtree(out, ignore_errors=True)
    release = out / "release"
    release.mkdir(parents=True)
    ok, notes = True, []
    reviewed = set(REVIEWED_CONFIGS)
    for path in _configs(args.config):
        name, t0 = path.stem, time.time()
        print(f"== {name}")
        model = build_model(load_config(path))
        run_checks = args.check and path.name in reviewed
        results = checks.run_all(model) if run_checks else []
        if run_checks and not _report(results):
            ok = False
            continue
        folder = out / name
        export.write_files(model, folder)
        images = report.pictures(model)
        for key, img in images.items():
            matplotlib.image.imsave(folder / "bom" / f"{key}.png", img.clip(0, 1))
        report.write_pdf(model, folder / "bom" / "BOM.pdf", images)
        if run_checks:
            (folder / "checks.json").write_text(json.dumps([vars(c) for c in results], ensure_ascii=False, indent=1), encoding="utf-8")
        for kind in ("step", "stl", "3mf", "bom"):
            shutil.make_archive(str(release / f"gearbox-{name}-{kind}"), "zip", folder / kind)
        shutil.make_archive(str(release / f"gearbox-{name}-all"), "zip", folder)
        shutil.copy(folder / "bom" / "BOM.pdf", release / f"gearbox-{name}-BOM.pdf")
        status = f"{len(results)} kiểm tra đều đạt." if run_checks else "Chưa chạy kiểm tra."
        notes.append(f"### {name}\n\n{status}\n\n{bom.to_markdown(model)}")
        print(f"   done in {time.time() - t0:.0f} s")
    (out / "summary.md").write_text("\n".join(notes), encoding="utf-8")
    print("BUILD OK" if ok else "BUILD FAILED")
    return ok


def cmd_combinations(args):
    from .combinations import parse_filters, run
    filters = parse_filters(args.option)
    return run(changed=args.changed, filters=filters, solids=args.solids, full=args.full, out=args.out)


def cmd_web(args):
    """Static web app: web/* + the Python package + the option list + a ready-made default model."""
    from . import webapi
    out = Path(args.out)
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "web", out)
    package = out / "_pkg" / "gearbox"
    shutil.copytree(ROOT / "src" / "gearbox", package, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.make_archive(str(out / "gearbox"), "zip", out / "_pkg")
    shutil.rmtree(out / "_pkg")
    # the browser installs exactly the versions this computer (or CI) has just tested
    from importlib.metadata import version
    pins = {n: version(n) for n in WEB_PACKAGES}
    (out / "versions.json").write_text(json.dumps(pins), encoding="utf-8")
    info = {"repo": os.environ.get("GITHUB_REPOSITORY", ""), "commit": os.environ.get("GITHUB_SHA", "")}
    (out / "build.json").write_text(json.dumps(info), encoding="utf-8")
    (out / "schema.json").write_text(json.dumps(webapi.form(), ensure_ascii=False), encoding="utf-8")
    (out / "default.json").write_text(json.dumps(webapi.preview("{}"), ensure_ascii=False), encoding="utf-8")
    print(f"web app -> {out}")
    return True


def cmd_serve(args):
    import functools
    import http.server
    cmd_web(args)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=args.out)
    print(f"http://localhost:{args.port}")
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler).serve_forever()


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="gearbox")
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("check", help="run every acceptance check")
    p.add_argument("config", nargs="*", help="config files (default: reviewed configs only)")
    p.add_argument("--fast", action="store_true", help="skip the 3D interference check")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("build", help="write STEP / STL / 3MF / BOM")
    p.add_argument("config", nargs="*")
    p.add_argument("--check", action="store_true", help="run every acceptance check first; skip a config that fails")
    p.add_argument("--out", default="_dist")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("combinations", help="on-demand experiment of option combinations")
    p.add_argument("--changed", help="vary this option; keep the others at defaults or --option")
    p.add_argument("--option", action="append", default=[], help="pin one option, e.g. motor=nema17")
    p.add_argument("--solids", action="store_true", help="also build solids, weigh PLA, run fast checks")
    p.add_argument("--full", action="store_true", help="also run the slow 3D interference check")
    p.add_argument("--out", default="_report")
    p.set_defaults(fn=cmd_combinations)
    p = sub.add_parser("web", help="assemble the static web app")
    p.add_argument("--out", default="_site")
    p.set_defaults(fn=cmd_web)
    p = sub.add_parser("serve", help="web app on this computer")
    p.add_argument("--out", default="_site")
    p.add_argument("--port", type=int, default=6969)
    p.set_defaults(fn=cmd_serve)
    args = ap.parse_args(argv)
    from .config import ConfigError
    try:
        sys.exit(0 if args.fn(args) else 1)
    except ConfigError as e:
        sys.exit("CONFIG ERROR\n" + str(e))


if __name__ == "__main__":
    main()
