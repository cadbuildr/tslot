# Changelog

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

## 0.1.0

- First release: 80/20 catalog, connectors, frames, BOM, checks.
