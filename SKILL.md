---
name: cadbuildr-tslot
description: How to build aluminium T-slot frames (80/20, Bosch Rexroth, item, generic 2020) with cadbuildr.tslot — box / table / rectangle frames, TSlotFrame on a skeleton, vendor profiles and connector part numbers, feet / casters, infill panels and doors, linear bearings / slides, projects, Bosch Rexroth / item accessories (T-bolts, sliding blocks, concealed connectors, angle brackets, connector 45°, joints, hinges, strips, handles, catches, feet, base plates, castors, roller guides, cable ducts), TSlot interfaces + connect, BOM / CSV / quote, stock cut plans with kerf, problems() / check() and the errors they raise.
---

# cadbuildr-tslot

T-slot framing from catalog data on top of `cadbuildr.foundation` +
`cadbuildr.frames`. You give sizes and a profile; the library cuts the
members, places the hardware and writes the BOM. Never position extrusions,
brackets, nuts or feet by hand.

```python
from cadbuildr.foundation import show
from cadbuildr import tslot
```

## Pick the entry point

1. **A box, a table or a flat frame** — one line, OUTER dimensions in mm
   (X, Y, Z; standing on z = 0, feet not included):
   - `tslot.table(800, 500, 750, series="1010")` — 4 legs + top rails,
     corner brackets, capped feet. Options: `joints=`, `shelf_height=`,
     `top_thickness=`, `end_caps=`, `feet="leveling" | "caster"`.
   - `tslot.box(600, 400, 300, series="1515", joints="anchor")` — 12 members.
   - `tslot.rectangle_frame(500, 700, series="1010", cross_members=1)` — flat
     in XY (a base, a door, a panel frame).
   The classes `TSlotTable`, `TSlotBox`, `TSlotRectangle` take the same
   arguments (they are the library configurables the viewer edits).
2. **A whole project** — `tslot.Workbench(1500, 750, 900, series="1515")`,
   `tslot.Enclosure(500, 500, 550, series="B20-2020", door_angle=30)` (door on
   a revolute joint), `tslot.PrinterFrame(400, 400, 450, gantry_height=380)`.
   `project.bom_table()`, `project.problems()`, `project.main_frame`.
3. **Any other shape** — `tslot.TSlotFrame(skeleton, profile="1010",
   joints="corner_bracket")` with a `cadbuildr.frames` skeleton
   (`Line3D`, `rectangle`, `polyline`, `box_edges`) on the profiles' CENTRE
   LINES. Vertical members run through; others butt onto their faces.
4. **One piece** — `tslot.extrusion("1515", 600)`, `tslot.part("4119")`,
   `tslot.TNut("3382")`, `tslot.CornerBracket("B20-BRACKET-2020")`,
   `tslot.LevelingFoot("M8")`, `tslot.Caster("75", "M8")`, `tslot.Hinge("30")`,
   `tslot.DoorHandle("120")`, `tslot.Panel(600, 400, 6)`. `Hinge(size, thread,
   angle=)` is an assembly (two leaves on a revolute joint); `LevelingFoot`,
   `Caster`, `DoorHandle` are envelopes (keep-out bodies).

5. **Bosch Rexroth / item accessories** (8 / 10 mm slots) by vendor part
   number — `tslot.part(pn)` builds any of them:
   - in a slot: `tslot.TNut("3842529297", "bosch")` (swivel-in block with
     spring; sliding blocks `3842514931`, item spring nut `0.0.026.23`),
     `tslot.TBolt("3842528718")`, `tslot.ConcealedConnector("3842535458")`
     (quick connector; `"3842530235"` central bolt, item `"0.0.388.08"`
     Automatic- / `"0.0.026.92"` Universal-Fastening Set; `.machining` lists
     the holes it needs), `tslot.SlotStrip("3842555276", 600)` (mounting rim:
     `check_panel(t)`, `.allowance`; covers `3842523256`, item `0.0.452.03`;
     seal `0.0.495.06`), `tslot.CableDuct("3842532363", 1000)`;
   - brackets / joints / hinges: `tslot.CornerBracket("0.0.411.24", "item")`
     (Zn; `0.0.642.54` Al, `0.0.411.32` 80x80), `tslot.Connector45("3842554450")`,
     `tslot.SwivelJoint("3842543403", angle=45)`, `tslot.CatalogHinge("3842544531",
     angle=90)` (item `0.0.488.96`);
   - doors: `tslot.BowHandle("3842554718")`, `tslot.MagnetCatch("3842555568")`;
   - feet: `tslot.ModularFoot("3842511893")` (M12 into Bosch cores; item knuckle
     feet `0.0.265.29` M16 need `tslot.FootBase("0.0.406.33")` on an 80x40 end),
     `tslot.FloorBase("3842536581")`, `tslot.PlateCastor("0.0.667.18")`;
     `part.fit_problems(profile)` lists thread / cell / slot mismatches;
     `frame.add_feet(part_number="3842511893")` (`tslot.FitError` on mismatch);
   - motion: `tslot.CamRollerGuide(600, trolley=200, position=250)` (Bosch LF6S),
     `tslot.RollerGuide8D14(800, position=400)` (item); `bom()`, `.stroke`,
     `GuideFitError` outside the catalog limits.
   Slot parts carry `TSlotNutSeat(slot)`: an 8 mm Bosch part mates item Line 8
   and 80/20 30 / 40 series slots, a 10 mm one Bosch N10 and 80/20 45 series.

`series=` / `profile=` take a catalog PROFILE part number ("10" is a slot
series and raises a ValueError naming the profiles to use); the frame's hardware comes
from that profile's catalog:
- 80/20 (`"8020"`): `1010 1020 1030 2020` (10 series, inch), `1515 1530
  1545 3030` (15 series), `20-2020 20-2040 25-2525 30-3030 40-4040 45-4545`
  (metric). 80/20's `"2020"` is 2 x 2 INCH.
  Light / multi-cell: `1515-Lite 1530-Lite 30-3060 30-6060 40-4040-Lite
  40-4080 40-8080 40-8080-Lite 45-4545-Lite 45-4590`.
- Bosch Rexroth (`catalog="bosch"`, Bosch material numbers): `3842990720`
  30x30 N8, `3842992457` 30x60, `3842993120` 40x40L N10, `3842993130` 40x80L,
  `3842992425` 45x45L, `3842990520` 45x45, `3842992432` 45x90L, `3842990300`
  45x90, `3842992415` 90x90L. Joints: `"corner_bracket"` / `"gusset"` (Bosch
  bracket sets) or `None`.
- item (`catalog="item"`, article numbers): Line 5 `0.0.370.03` (20x20),
  `0.0.370.04` (20x40); Line 6 `0.0.419.01` (30x30), `0.0.419.06` (light),
  `0.0.419.02` (30x60); Line 8 `0.0.026.03` (40x40), `0.0.026.33` (light),
  `0.0.026.04` (40x80), `0.0.026.34` (light). Joints: `"corner_bracket"`
  (Line 6 / 8 angle bracket sets) or `"end_fastener"` (Standard-Fastening
  Sets, all lines).
- Generic 20 mm / 6 mm slot (`"b20"`, the 3D-printer / CNC "2020" world):
  `B20-2020 B20-2040 B20-2060 B20-2080 B20-4040 B20-4080`. Brackets only
  (no anchor fasteners): use `joints="corner_bracket"` or `"gusset"`.
- Pass `catalog=` with a vendor part number (`tslot.table(..., series=
  "0.0.026.03", catalog="item")`); part numbers are unique, so it is found
  either way. Multi-cell profiles work in `TSlotFrame` / `rectangle_frame`;
  in `box` / `table` their posts land between slots (ValueError).
`tslot.all_profiles()` lists them all.

`joints=`: `"anchor"` (hidden anchor fastener + counterbore machining),
`"corner_bracket"`, `"gusset"`, `"plate"` (L / T joining plates on the free
outer faces; needs a catalog plate: 10 / 15 series), `"end_fastener"`
(screw through an access hole into the tapped end; single-cell butting
profiles only), or `None`. Two end fasteners into one post at the same node
collide: `problems()` reports it, use brackets / plates there. Metric 80/20 series have no
anchor / 2-hole bracket: use `"gusset"` on 40-4040 or `None`.

## Results

```python
print(frame.bom_table())    # part numbers, qty, cut lengths, totals, weight
rows = frame.bom()          # BomRow(item, category, part_number, description, qty, cut_length, weight)
print(frame.cut_list_table())
csv_text = frame.bom_csv()  # also frame.cut_list_csv()
q = frame.quote({"1010": 12.0, "4119": 4.5}, cut_fee=1.0)  # YOUR prices; extrusions per metre
print(q.table(), q.missing)
assert frame.problems() == []  # or frame.problems(strict=True)
frame.problems(load=500)       # + "deflection" problems (N per horizontal member, or {idx: N})
frame.check()                  # foundation's check: interface issues + tslot.<kind> issues
plan = frame.stock_plan(kerf=3.0)   # nest members into the catalog's bars
print(plan.table(), plan.n_bars, plan.utilization)
tslot.nest([1200, 800, 800], stock=6000, kerf=3)   # any list of lengths
r = frame.deflection(3, 500, case="uniform")   # r.deflection, r.allowed, r.ok
tslot.deflection("1020", span=1000, load=300)  # mm; tslot.max_load(profile, span)
show(frame)
```

Call `frame.problems()` BEFORE adding the frame to another assembly
(projects do it for you and `project.problems()` returns the result).
Never override `check()` in your own parts: add a `__checks__` hook.

## Rules (the code enforces them)

- Members must be perpendicular where they meet, and a butting member must
  land on a SLOT LINE of the member it meets (1020 faces have two slots, at
  ±12.7 mm): otherwise `ValueError: ... lands between the slots of ...`.
- One-liner sizes must exceed twice the profile size.
- Unknown part numbers / sizes raise `ValueError` listing the valid ones.
- `problems()`: `length` (member too short for its counterbores /
  bracket legs), `fit` (nut / screw too big for the slot, foot stem thread
  not the profile's end tap), `interference` (hardware collisions, e.g. a
  panel on capped leg tops — use `table(top_thickness=...)`, which leaves the
  leg tops uncapped), `catalog` (no end cap listed for a profile).

## Mating your own parts: interfaces + connect

Every slot of an extrusion / frame member is a `TSlot(series, slot)`
interface (`slot` = nominal opening, mm); ends are `PlaneFace`. Connect, do
not place by coordinates:

```python
from cadbuildr.foundation import Assembly
asm = Assembly()
rail = tslot.extrusion("B20-2040", 500)
asm.ground(rail)
asm.connect(tslot.TNut("B20-TNUT-M5").interface("seat"), rail.interface("slot_right_0"), dx=120)
asm.connect(tslot.CornerBracket("B20-BRACKET-2020").interface("face_a"), rail.interface("slot_left_0"), dx=250)
asm.connect(tslot.Panel(400, 150, 4).interface("back"), rail.interface("slot_bottom_0"))
asm.check()   # only "moves" infos = OK
```

- T-nuts: `seat` (`TSlotNutSeat`, slides along the slot: `dx`) and
  `thread` (`NutSeat`). stdlib's 6 mm `TSlotNut` (`slot_seat`) fits
  `20-2020` and every `B20-*`; a nut of the wrong series raises
  `IncompatibleInterfaces`.
- Screws: `under_head` (`ScrewHead`); bracket / plate holes: `ScrewHole`
  (group `"holes"`).
- Bracket legs `face_a` / `face_b`, panel `back`, foot / caster `mount`,
  hinge `leaf_a` / `leaf_b`, handle `mount`: `PlaneFace` (planar on a slot).

## Anchors

Members carry anchors `end_a`, `end_b`, `axis` and `slot_<top|bottom|left|
right>_<i>` (+Z out of the face, +X along the extrusion).
`frame.slot_anchor(member_index, "slot_top_0", at=120)` returns an anchor
`at` mm from the member's `end_a`; `frame.slot_facing(member, (0, -1, 0))`
names the slot facing a world direction; `frame.slot_anchor_at(member,
slot, world_point)` slides it level with a point.

## Panels and feet

- `frame.add_panel("top", thickness=6.35)` — faces `top bottom front back
  left right` of the frame's bounding box (placed by an anchor + rigid
  joint); listed in the BOM.
- `frame.add_feet("leveling")` / `add_feet("caster", wheel="75")` — one per
  downward post end, threaded to the profile's end tap. With the one-liners,
  pass `feet=` (the bottom ends are then left uncapped).

## Panels in the slots, doors, linear motion

- `tslot.InfillPanel(profile, width, height, thickness=None, material=
  "polycarbonate")` — visible opening + the series' allowance (80/20: 0.5 in
  for 10 series … 24 mm for 45); a sheet thicker than the slot opening raises
  `PanelFitError`. `tslot.panel_allowance(pn)`, `tslot.max_panel_thickness(pn)`.
- `tslot.TSlotDoor(profile, width, height, material=, handle="120")` — door
  leaf of any catalog: rectangle frame + infill panel + handle.
- `tslot.LinearBearing("6425" | "6525" | "40-6825")` — 80/20 3-slot double
  flange bearing (10 / 15 / 40 series); `check_fit(profile)` raises
  `BearingFitError` for another series or a face wider than one cell.
- `tslot.LinearSlide(profile, length, position)` — rail + bearing on a
  `SliderJoint` (z = travel), limited to the rail; `slide.travel`.
