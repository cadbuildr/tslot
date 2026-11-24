---
name: cadbuildr-tslot
description: How to build aluminium T-slot (80/20) frames with cadbuildr.tslot — one-liner box / table, TSlotFrame on a skeleton, catalog profiles and connector part numbers, BOM, check() and the errors it raises.
---

# cadbuildr-tslot

T-slot framing from catalog data (80/20 first) on top of
`cadbuildr.foundation` + `cadbuildr.frames`. You give sizes and a profile;
the library cuts the members, places the hardware and writes the BOM. Never
position extrusions, brackets or nuts by hand.

```python
from cadbuildr.foundation import show
from cadbuildr import tslot
```

## Pick the entry point

1. **A box or a table** — one line, OUTER dimensions in mm (X, Y, Z;
   standing on z = 0):
   - `tslot.table(800, 500, 750, series="1010")` — 4 legs + top rails,
     corner brackets, capped feet. Options: `joints=`, `shelf_height=`,
     `top_thickness=`, `end_caps=`.
   - `tslot.box(600, 400, 300, series="1515", joints="anchor")` — 12 members.
2. **Any other shape** — `tslot.TSlotFrame(skeleton, profile="1010",
   joints="corner_bracket")` with a `cadbuildr.frames` skeleton
   (`Line3D`, `rectangle`, `polyline`, `box_edges`) on the profiles' CENTRE
   LINES. Vertical members run through; others butt onto their faces.
3. **One piece** — `tslot.extrusion("1515", 600)`, `tslot.part("4119")`.

`series=` / `profile=` take a catalog part number: `1010 1020 1030 2020`
(10 series, inch), `1515 1530 1545 3030` (15 series), `20-2020 20-2040
25-2525 30-3030 40-4040 45-4545` (metric). `tslot.profiles()` lists them.

`joints=`: `"anchor"` (hidden anchor fastener + counterbore machining),
`"corner_bracket"`, `"gusset"`, or `None`. Metric series have no anchor /
2-hole bracket in the catalog: use `"gusset"` on 40-4040 or `None`.

## Results

```python
print(frame.bom_table())   # part numbers, qty, cut lengths, totals, weight
rows = frame.bom()         # BomRow(item, category, part_number, description, qty, cut_length, weight)
print(frame.cut_list_table())
assert frame.check() == []  # or frame.check(strict=True)
show(frame)
```

## Rules (the code enforces them)

- Members must be perpendicular where they meet, and a butting member must
  land on a SLOT LINE of the member it meets (1020 faces have two slots, at
  ±12.7 mm): otherwise `ValueError: ... lands between the slots of ...`.
- One-liner sizes must exceed twice the profile size.
- `check()` problems: `length` (member too short for its counterbores /
  bracket legs), `fit` (nut / screw too big for the slot), `interference`
  (hardware collisions, e.g. a panel on capped leg tops — use
  `table(top_thickness=...)`, which leaves the leg tops uncapped),
  `catalog` (no end cap listed for a profile).

## Mating your own parts

Members carry anchors `end_a`, `end_b`, `axis` and `slot_<top|bottom|left|
right>_<i>` (+Z out of the face, +X along the extrusion).
`frame.slot_anchor(member_index, "slot_top_0", at=120)` returns an anchor
`at` mm from the member's `end_a`.

## Panels

`frame.add_panel("top", thickness=6.35)` — faces `top bottom front back
left right` of the frame's bounding box; listed in the BOM.
