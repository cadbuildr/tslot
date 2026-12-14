# cadbuildr-tslot (moved)

T-slot aluminium framing now lives in [`cadbuildr-frames`](https://pypi.org/project/cadbuildr-frames/)
as `cadbuildr.frames.tslot`. This last release of `cadbuildr-tslot` has no code
of its own: it installs `cadbuildr-frames` 0.4, so existing installs keep working.

## Install

```bash
pip install cadbuildr-frames
```

## Use

```python
from cadbuildr.foundation import show
from cadbuildr.frames import tslot

frame = tslot.table(800, 500, 750, series="1010")
print(frame.bom_table())
show(frame)
```

`from cadbuildr import tslot` still works in `cadbuildr-frames` 0.4 and raises a
`DeprecationWarning`; it goes away in the next `cadbuildr-frames` release.
Change your imports to `cadbuildr.frames.tslot`.

Docs: [T-slot frames](https://documentation.cadbuildr.com/foundation/libraries/tslot).

Versions 0.1.0 and 0.2.0 stay installable for projects pinned to Foundation 0.3.
