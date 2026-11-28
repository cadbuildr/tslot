"""Bundle cadbuildr.frames + cadbuildr.tslot sources into ONE foundation-only
script for the Playground (which installs only foundation from PyPI).

    python scripts/bundle_for_playground.py cadbuildr/tslot/examples/showcase.py out.py

Paste ``out.py`` into a Playground file and run it. Each library module is
embedded as source and registered in ``sys.modules`` in dependency order.
"""

import pathlib
import re
import sys

import cadbuildr.frames as _frames  # installed (pip / uv) next to this repo

TSLOT = pathlib.Path(__file__).resolve().parents[1]
FRAMES = pathlib.Path(_frames.__file__).resolve().parents[2]


def _modules(pkg: str, root: pathlib.Path) -> dict[str, tuple[str, pathlib.Path]]:
    """Every module of package ``pkg`` (dir ``root``), subpackages included:
    {dotted key: (package, file)}; a package's key is its own name."""
    out = {}
    for f in sorted(root.rglob("*.py")):
        rel = f.relative_to(root).with_suffix("").parts
        if "examples" in rel or "__pycache__" in rel:
            continue
        sub = ".".join((pkg,) + rel[:-1])
        key = sub if rel[-1] == "__init__" else f"{sub}.{rel[-1]}"
        out[key] = (sub, f)
    return out


def _deps(key: str, package: str, src: str, known) -> set[str]:
    """Top-level imports of other bundled modules (relative or absolute)."""
    deps = set()
    # function-level imports count for the catalog modules (they build
    # their tables at import); elsewhere they are lazy (cycle breakers)
    pattern = r"\s*from" if ".catalogs" in key else r"from"
    for line in src.splitlines():
        m = re.match(pattern + r" (\.*)([\w.]*) import (.+)", line)
        if not m:
            continue
        dots, name, names = m.groups()
        names = names.split("#")[0].strip("() ")
        if dots:
            base = package.split(".")
            base = base[: len(base) - (len(dots) - 1)]
            target = ".".join(base + ([name] if name else []))
        else:
            target = name
        cands = [target] + [f"{target}.{n.strip()}" for n in names.split(",")]
        deps |= {c for c in cands if c in known and c != key}
    return deps


modules = {
    **_modules("cadbuildr.frames", FRAMES / "cadbuildr" / "frames"),
    **_modules("cadbuildr.tslot", TSLOT / "cadbuildr" / "tslot"),
}
sources = {k: f.read_text() for k, (_, f) in modules.items()}
graph = {k: _deps(k, modules[k][0], sources[k], modules) for k in modules}
# the built-in catalogs register themselves on first lookup (a call at import
# time in most modules): load them before any module but their own deps
_BASE = ("catalog", "section", "fastener_data", "catalogs")
for k in graph:
    tail = k[len("cadbuildr.tslot.") :]
    if k.startswith("cadbuildr.tslot.") and not tail.startswith(_BASE):
        graph[k].add("cadbuildr.tslot.catalogs")
graph["cadbuildr.tslot"].add("cadbuildr.tslot.catalogs")
# section.traced_section() reads every *_sections table when a catalog builds
_tables = {k for k in graph if k.endswith("_sections")}
for k in graph:
    if ".catalogs" in k and k not in _tables:
        graph[k] |= _tables
# lazy lookups inside functions of these two modules, not import-time needs
for k in ("cadbuildr.tslot.catalog", "cadbuildr.tslot.section"):
    graph[k] = {d for d in graph[k] if not d.startswith("cadbuildr.tslot.catalogs")}
order: list[tuple[str, str]] = []
done: set[str] = set()


def _visit(k: str, stack=()) -> None:
    if k in done or k in stack:
        return
    for d in sorted(graph[k]):
        _visit(d, stack + (k,))
    done.add(k)
    order.append((modules[k][0], k))


for k in sorted(modules):
    _visit(k)

out = [
    '"""Bundled cadbuildr.frames + cadbuildr.tslot (foundation-only playground script)."""',
    "import sys, types",
    "import cadbuildr",
    "_SRC = {}",
]
for _, key in order:
    out.append(f"_SRC[{key!r}] = {sources[key]!r}")
out.append("""
def _pkg(name):
    if name not in sys.modules:
        parent, _, child = name.rpartition(".")
        if parent:
            _pkg(parent)
        m = types.ModuleType(name); m.__path__ = []; m.__package__ = name
        sys.modules[name] = m
        if parent:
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
