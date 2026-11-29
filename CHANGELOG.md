# Changelog

## 0.3.0 (unreleased)

Bosch Rexroth (MGE 14.0) and item (Line 8 data sheets) accessories for the 8 / 10 mm slots,
every row with its source page / sheet and `Estimated:` notes:

- Fasteners: Bosch sliding blocks and swivel-in sliding blocks with spring, item T-Slot Nut 8
  St M6 with thrust piece (drawn by `TNut`, spring ball for `*spring*` kinds); `TBolt` (Bosch
  T-bolts); `ConcealedConnector` (Bosch quick connector 0°, central bolt; item Automatic- and
  Universal-Fastening Sets; `.machining`).
- Brackets and joints: item Angle Bracket 8 40x40 Zn, Set 8 80x80 (`CornerBracket` takes
  `rows` for double brackets), Automatic Angle Bracket 8 40x40 Al; `Connector45` (Bosch
  connector 45° 30 / 40 / 45); `SwivelJoint` (Bosch joint 40x40 / 45x45, revolute, 180°);
  `CatalogHinge` (Bosch hinge aluminum 30 / 40 / 45, item Hinge 8 Al FP4). `HingeLeaf` takes
  `hole_offset` / `hole_pitch` / `stacked` rows.
- Panels and doors: `SlotStrip` (Bosch cover profiles, mounting rim profiles, rubber profile;
  item Cover Profile 8 Al, Double-Lip Seal 8), `BowHandle`, `MagnetCatch`;
  `panel_allowance()` uses Bosch's printed mounting-rim values (14.4 / 21.4 mm).
- Feet and castors: `ModularFoot` (Bosch D58 / modular D59 / D79 M12, item Knuckle Foot D60 /
  D80), `FootBase` (item Base Plate 8 80x40 M16), `FloorBase` (Bosch steel base plate 40 /
  45), `PlateCastor` (Bosch rollers with mounting flange, item castors D100 140x110 / D75);
  `fit_problems(profile)`; `TSlotFrame.add_feet(part_number=...)`.
- Linear motion: `CamRollerGuide` (Bosch LF6S) and `RollerGuide8D14` (item), rail + carriage on
  a `SliderJoint` with `SlideRail` / `SlideCarriage`.
- Cable management: `CableDuct` (Bosch PVC 40x40 / 45x45, item Conduit Profile U 40x40 E + lid).
- Threads M3, M10, M16 in `fastener_data`.
- Fix: `TNut` no longer emits zero-length chamfer edges in straight-walled chambers (Bosch 45
  series).

## 0.2.0 (unreleased)

Synced from the CADbuildr monorepo (Nov-27 refactor, `55ef2f4dc`).

- Library configurables: every insertable item is `@part` / `@assembly` with typed
  inputs and presets; entry point `cadbuildr.libraries: tslot`, `TOOLBAR`.
- `TSlot` / `PlaneFace` / `TSlotNutSeat` / `ScrewHead` interfaces and anchors on
  extrusions, frame members, hardware, panels; placement by joints.
- Checks moved to the `__checks__` hook.
- Profile sections traced from 80/20's published drawings (`c8020_sections.py`),
  section inertia (`structure.py`), deflection check.
- New catalog `b20` (generic 20 mm / 6 mm slot).
- New parts: `EndFastener`, `LevelingFoot`, `Caster`, `Hinge`, `DoorHandle`;
  joint types `plate` and `end_fastener`; projects `Workbench`, `Enclosure`,
  `PrinterFrame`; `bom_csv()`, `cut_list_csv()`, `quote()`.
- Examples moved to `cadbuildr/tslot/examples/`.
- Requires `cadbuildr-foundation>=0.3.0,<0.4.0`, `cadbuildr-frames>=0.3.0,<0.4.0`.
- `uv.lock` removed until foundation / frames 0.3.0 are on PyPI (regenerate with `uv lock`).

Nov-27 wave (this repo):

- Catalogs `bosch` (Bosch Rexroth 30 / 40 / 45 mm strut profiles, N8 / N10 T-nuts, bracket
  sets, DIN 7984 screws, cover caps; MGE 14.0) and `item` (Line 5 / 6 / 8 standard and light
  profiles, T-Slot Nuts, Angle Bracket Sets, Standard-Fastening Sets, caps; item data sheets),
  with vendor part numbers.
- 80/20: 1515-Lite, 1530-Lite, 30-3060, 30-6060, 40-4040-Lite, 40-4080,
  40-8080, 40-8080-Lite, 45-4545-Lite, 45-4590.
- `scripts/measure_sections.py` traces 80/20, Bosch and item drawings (replaces
  `measure_8020_sections.py`); Bosch / item slot chambers measured on the traces.
- `tslot.nest()` / `frame.stock_plan()`: kerf-aware first-fit-decreasing nesting into the
  catalogs' stock bars.
- `LinearBearing` (80/20 6425 / 6525 / 40-6825) and `LinearSlide` (SliderJoint).
- `InfillPanel` (per-series insertion allowance, slot thickness check) and `TSlotDoor`.
- Checks: `TSlotFrame.check()` / `Project.check()` renamed `problems()`; foundation's
  `check()` now gets them through `__checks__` (`tslot.<kind>` issues). `assembly_check()`
  removed (use `check()`).
- `nut_fits` checks any catalog's nut (boss / chamfer dims, 0.2 mm trace tolerance).
- Threads M4 / M12; M12 leveling foot; DIN 7984 low head cap screws.
- CI: `.github/workflows/python.yml` (Python 3.11 / 3.12).

## 0.1.0

- First release: 80/20 catalog, connectors, frames, BOM, checks.
