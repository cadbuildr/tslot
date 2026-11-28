"""Bundle cadbuildr.frames + cadbuildr.tslot sources into ONE foundation-only
script for the Playground (which installs only foundation from PyPI).

    python scripts/bundle_for_playground.py cadbuildr/tslot/examples/showcase.py out.py

Paste ``out.py`` into a Playground file and run it. Each library module is
embedded as source and registered in ``sys.modules`` in dependency order.
"""

import pathlib
import sys

import cadbuildr.frames as _frames  # installed (pip / uv) next to this repo

TSLOT = pathlib.Path(__file__).resolve().parents[1]
FRAMES = pathlib.Path(_frames.__file__).resolve().parents[2]
roots = {"frames": FRAMES, "tslot": TSLOT}
mods = [
    (
        "cadbuildr.frames",
        None,
        "frames/cadbuildr/frames",
        [
            "geometry",
            "profiles",
            "layout",
            "connectors",
            "cut_list",
            "frame",
            "__init__",
        ],
    ),
    ("cadbuildr.tslot", None, "tslot/cadbuildr/tslot", ["catalog", "section"]),
    (
        "cadbuildr.tslot.catalogs",
        None,
        "tslot/cadbuildr/tslot/catalogs",
        ["c8020", "__init__"],
    ),
    (
        "cadbuildr.tslot",
        None,
        "tslot/cadbuildr/tslot",
        ["profile", "connectors", "joints", "bom", "frame", "builders", "__init__"],
    ),
]
out = [
    '"""Bundled cadbuildr.frames + cadbuildr.tslot (foundation-only playground script)."""',
    "import sys, types",
    "import cadbuildr",
    "_SRC = {}",
]
order = []
for pkg, _, d, names in mods:
    for n in names:
        top, _, rest = d.partition("/")
        src = (roots[top] / rest / f"{n}.py").read_text()
        key = pkg if n == "__init__" else f"{pkg}.{n}"
        out.append(f"_SRC[{key!r}] = {src!r}")
        order.append((pkg, key))
out.append("""
def _pkg(name):
    if name not in sys.modules:
        m = types.ModuleType(name); m.__path__ = []; m.__package__ = name
        sys.modules[name] = m
        parent, _, child = name.rpartition(".")
        setattr(sys.modules[parent], child, m)
    return sys.modules[name]

for _pkgname, _key in ORDER:
    _pkg(_pkgname)
    if _key == _pkgname:
        _m = sys.modules[_key]
    else:
        _m = types.ModuleType(_key); _m.__package__ = _pkgname
        sys.modules[_key] = _m
        setattr(sys.modules[_pkgname], _key.rpartition(".")[2], _m)
    exec(compile(_SRC[_key], _key, "exec"), _m.__dict__)
""")
out[-1] = out[-1].replace("ORDER", repr(order))
scene = pathlib.Path(sys.argv[1]).read_text()
pathlib.Path(sys.argv[2]).write_text("\n".join(out) + "\n\n# ---- scene ----\n" + scene)
