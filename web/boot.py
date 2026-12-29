"""Installs build123d inside Pyodide.  Run by worker.js in the browser and by tests/web_smoke.mjs in CI.

PINS (list of "name==version") is set by the caller from versions.json.
Packages that build123d imports but this app never uses are replaced by empty stand-ins: saves about 90 MB of downloads.
"""
import micropip
ANY = '''
class _M(type):
    def __getattr__(cls, n):
        if n.startswith("__"): raise AttributeError(n)
        return _M(n, (), {})
class Lib3MF(metaclass=_M): pass
def __getattr__(n):
    if n.startswith("__"): raise AttributeError(n)
    return _M(n, (), {})
'''
micropip.add_mock_package("lib3mf", "2.5.0", modules={"lib3mf": ANY})
micropip.add_mock_package("threejs-materials", "1.2.5", modules={"threejs_materials": ANY})
micropip.add_mock_package("ipython", "9.19.1", modules={"IPython": "", "IPython.display": ANY, "IPython.lib": "", "IPython.lib.pretty": ANY})

await micropip.install(PINS)  # noqa: F704, F821 (top-level await, provided by the caller)
