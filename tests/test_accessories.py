"""Bosch Rexroth (MGE 14.0) and item Line 8 accessories: every row builds and
cites its source, key dimensions against the catalog drawings, same-slot
cross-vendor fit, joints, feet / base plates, roller guides. Representative
sizes only (the suite's time budget)."""

import math

import numpy as np
import pytest
from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import IncompatibleInterfaces

from cadbuildr import tslot
from cadbuildr.tslot.catalog import get_catalog
from cadbuildr.tslot.connectors import nut_fits
from cadbuildr.tslot.guides import (
    LF6S_HEIGHT,
    GuideFitError,
    lf6s_hole_layout,
)
from cadbuildr.tslot.hardware import connector_45_outline

BOSCH, ITEM = get_catalog("bosch"), get_catalog("item")
NEW_KINDS = (
    "slide_in_tnut",
    "swivel_spring_tnut",
    "spring_tnut",
    "t_bolt",
    "quick_connector",
    "central_bolt",
    "automatic_fastener",
    "universal_fastener",
    "connector_45",
    "swivel_joint",
    "leaf_hinge",
    "cover_strip",
    "rim_strip",
    "rubber_strip",
    "seal_strip",
    "bow_handle",
    "magnet_catch",
    "leveling_foot",
    "floor_base",
    "foot_base",
    "plate_castor",
    "cable_duct",
)
NEW_ROWS = [
    spec
    for cat in (BOSCH, ITEM)
    for spec in cat.connectors.values()
    if spec.kind in NEW_KINDS
    or spec.part_number in ("0.0.411.24", "0.0.411.32", "0.0.642.54")
]


def _bounds(part):
    from cadbuildr.foundation.interference import estimate_part_extents

    ext = estimate_part_extents(part)
    assert not ext.unknown, ext.unknown
    pts = [
        np.asarray(b.center) + np.asarray(b.axes) @ (np.asarray(b.half) * [sx, sy, sz])
        for b in ext.boxes
        for sx in (-1, 1)
        for sy in (-1, 1)
        for sz in (-1, 1)
    ]
    pts = np.array(pts)
    return pts.min(0), pts.max(0)


def _bar(pn, length=200.0):
    asm = Assembly()
    bar = tslot.extrusion(pn, length)
    asm.ground(bar)
    return asm, bar


def test_every_accessory_row_builds_and_cites_its_source():
    assert len(NEW_ROWS) >= 60
    for spec in NEW_ROWS:
        assert spec.source.startswith("https://"), spec.part_number
        assert spec.description
        for k, v in spec.approximated.items():
            assert isinstance(v, str) and v, (spec.part_number, k)
        obj = tslot.part(spec.part_number)
        assert obj.part_number == spec.part_number


# ------------------------------------------------------------- fasteners


def test_sliding_blocks_fit_every_same_slot_chamber_across_vendors():
    eight = ("B30-N8", "L8", "40", "30")
    blocks = {"3842514931": eight, "3842529297": eight, "0.0.026.23": eight}
    cats = {
        "B30-N8": BOSCH,
        "L8": ITEM,
        "40": get_catalog("8020"),
        "30": get_catalog("8020"),
    }
    for pn, series in blocks.items():
        spec = tslot.find_catalog(pn).connector(pn)
        for s in series:
            assert nut_fits(spec, cats[s].slot_series(s)) == [], (pn, s)
    ten = BOSCH.connector("3842528735")  # 10 mm sliding block, h 10.5 / h1 5
    for s in ("B40-N10", "B45-N10"):
        assert nut_fits(ten, BOSCH.slot_series(s)) == []
    assert nut_fits(ten, BOSCH.slot_series("B30-N8"))  # too wide for 8 mm


def test_bosch_8mm_block_mates_item_and_8020_slots_not_10mm():
    for pn in ("0.0.026.03", "40-4040", "3842990720"):
        asm, bar = _bar(pn)
        nut = tslot.TNut("3842529297", "bosch")  # swivel-in block with spring
        asm.connect(nut.interface("seat"), bar.interface("slot_top_0"), dx=50.0)
        assert type(asm.joints[0]).__name__ == "PlanarJoint"
    asm, bar = _bar("3842990520")  # 45x45, 10 mm slot
    with pytest.raises(IncompatibleInterfaces):
        asm.connect(
            tslot.TNut("3842529297", "bosch").interface("seat"),
            bar.interface("slot_top_0"),
        )
    nut = tslot.TNut("3842529297", "bosch")
    assert "Sphere" in [type(o).__name__ for o in nut.operations]  # spring


def test_t_bolt_shank_and_head():
    b = tslot.TBolt("3842528718")  # M8x25, 10 mm slot: b 19, l 19
    s = BOSCH.slot_series("B45-N10")
    lo, hi = _bounds(b)
    assert hi[2] == pytest.approx(19.0 - s.lip, abs=1e-6)  # shank l above the head
    assert lo[2] == pytest.approx(-s.lip - 5.7, abs=1e-6)
    assert hi[1] - lo[1] == pytest.approx(19.4, abs=1e-6)  # head across the slot
    asm, bar = _bar("45-4545")  # 80/20 45 series: same 10 mm slot
    asm.connect(b.interface("seat"), bar.interface("slot_top_0"), dx=40.0)


def test_concealed_connectors():
    qc = tslot.ConcealedConnector("3842535458")  # 10/10, sleeve D17 at 22.5
    lo, hi = _bounds(qc)
    assert hi[2] == pytest.approx(22.5 + 17 / 2, abs=1e-6)
    assert qc.machining == {"cross_hole": 17.0, "hole_offset": 22.5}
    cb = tslot.ConcealedConnector("3842530235")  # central bolt M12x30
    assert cb.machining["access_hole"] == 9.8
    auto = tslot.ConcealedConnector("0.0.388.08")  # item automatic set: no machining
    assert auto.machining == {}
    assert _bounds(auto)[1][2] == pytest.approx(31.0, abs=1e-6)
    uni = tslot.ConcealedConnector("0.0.026.92")
    assert uni.machining["cross_bore"] == 20.0
    # the item set sits in any 8 mm slot, e.g. a Bosch 30 series member
    asm, bar = _bar("3842990720")
    asm.connect(uni.interface("seat"), bar.interface("slot_top_0"), dx=60.0)


# ------------------------------------------------------ brackets / joints


def test_connector_45_outline_matches_the_printed_lengths():
    for pn, sq, e, f in (
        ("3842554446", 30, 36.2, 51.2),
        ("3842554450", 45, 62.8, 85.3),
    ):
        c = tslot.Connector45(pn)
        (x0, z0), (x1, z1), (x2, z2) = c.outline[:3]
        assert x1 - x0 == pytest.approx(sq + e)
        assert math.hypot(x2 - x1, z2 - z1) == pytest.approx(f)
        assert math.degrees(math.atan2(z2 - z1, x1 - x2)) == pytest.approx(45.0)
    assert connector_45_outline(30, 36.2, 51.2)[2] == pytest.approx(
        (30.0, 36.2), abs=0.05
    )


def test_angle_brackets_zn_al_and_double():
    zn = tslot.CornerBracket("0.0.411.24", "item")
    lo, hi = _bounds(zn)
    assert (hi - lo) == pytest.approx([40, 40, 40], abs=1e-6)
    double = tslot.CornerBracket("0.0.411.32", "item")
    assert double.rows == (-20.0, 20.0)
    assert (_bounds(double)[1] - _bounds(double)[0])[1] == pytest.approx(80.0)
    al = tslot.part("0.0.642.54")
    assert al.spec.weight == pytest.approx(0.087)


def test_swivel_joint_turns_within_its_range():
    j = tslot.SwivelJoint("3842543403", angle=45)
    assert [type(x).__name__ for x in j.joints] == ["RevoluteJoint"]
    assert j.joints[0].angle.value == pytest.approx(math.pi / 4)
    lo, hi = _bounds(j.half_a)
    lo_b, hi_b = _bounds(j.half_b)
    assert hi_b[2] - lo[2] == pytest.approx(73.0)  # printed overall length
    assert hi[0] - lo[0] == pytest.approx(45.0)
    with pytest.raises(ValueError, match="range"):
        tslot.SwivelJoint("3842543403", angle=120)


def test_catalog_hinges():
    h = tslot.CatalogHinge("3842544531", angle=90)  # Bosch 45/45: a = 25, pitch 23
    assert h.leaf_a.hole_positions == [(-25.0, -11.5), (-25.0, 11.5)]
    assert h.joints[0].angle.value == pytest.approx(math.pi / 2)
    lo, hi = _bounds(h.leaf_a)
    assert hi[1] - lo[1] == pytest.approx(45.0)
    item = tslot.CatalogHinge("0.0.488.96")  # stacked leaves
    a, b = _bounds(item.leaf_a), _bounds(item.leaf_b)
    assert b[0][1] > 0  # leaf B on the upper half of the pin
    assert a[0][1] == pytest.approx(-42.5) and a[1][1] == pytest.approx(42.5)  # pin


# ---------------------------------------------------- panels and doors


def test_strips_and_the_bosch_panel_allowance():
    rim = tslot.SlotStrip("3842555276", 300)  # 10 mm slot: L2 = L1 + 21.4
    assert rim.allowance == pytest.approx(21.4)
    assert tslot.panel_allowance("3842990520") == pytest.approx(21.4)
    assert tslot.panel_allowance("3842990720") == pytest.approx(14.4)
    s = BOSCH.slot_series("B45-N10")
    assert 2 * (s.depth - 1.5) == pytest.approx(21.4, abs=0.6)  # the estimate
    rim.check_panel(6)
    with pytest.raises(tslot.FitError, match="2..6 mm"):
        rim.check_panel(8)
    cover = tslot.SlotStrip("0.0.452.03", 300)
    lo, hi = _bounds(cover)
    assert hi[2] == pytest.approx(0.0) and lo[2] == pytest.approx(-4.0)  # flush, 4 deep
    assert hi[1] - lo[1] == pytest.approx(9.7)
    # same-slot cross-vendor: Bosch 8 mm cover in an item Line 8 groove
    asm, bar = _bar("0.0.026.03")
    asm.connect(
        tslot.SlotStrip("3842523256", 200).interface("seat"),
        bar.interface("slot_top_0"),
    )
    asm, bar = _bar("0.0.419.01")  # item Line 6 (6.2 mm groove)
    with pytest.raises(IncompatibleInterfaces):
        asm.connect(cover.interface("seat"), bar.interface("slot_top_0"))


def test_handle_and_magnet_catch():
    h = tslot.BowHandle("3842554720")  # 26x195x58, holes 179 apart
    lo, hi = _bounds(h)
    assert (hi - lo) == pytest.approx([195, 26, 58], abs=1e-6)
    x0, x1 = (h.anchor(f"hole_{i}").frame.position[0] for i in (0, 1))
    assert x1 - x0 == pytest.approx(179.0)
    m = tslot.MagnetCatch("3842555568")
    assert m.holding_force == 40.0
    lo, hi = _bounds(m)
    assert hi[0] - lo[0] == pytest.approx(48.0)


# --------------------------------------------------- feet and castors


def test_feet_base_plates_and_floor_fixing():
    f = tslot.ModularFoot("3842537222+3842538678")  # spindle M12x85 + base D79
    lo, hi = _bounds(f)
    assert hi[0] - lo[0] == pytest.approx(79.0)
    assert f.engagement == 30.0  # printed min. tap depth for M12
    assert f.fit_problems("3842990520") == []  # Bosch 45x45 core tapped M12
    knuckle = tslot.ModularFoot("0.0.265.29")  # item D80 M16x100
    assert knuckle.height <= 80.0  # printed max. height
    assert "use a base plate" in knuckle.fit_problems("0.0.026.03")[0]
    base = tslot.FootBase("0.0.406.33")
    assert base.thread == knuckle.thread == "M16"
    assert base.fit_problems("0.0.026.04") == []  # 80x40: two Line 8 cells
    assert base.fit_problems("0.0.026.03")  # 40x40: one cell
    fb = tslot.FloorBase("3842536581")
    lo, hi = _bounds(fb)
    assert (hi - lo) == pytest.approx([110, 110, 75], abs=1e-6)
    assert fb.fit_problems("3842990520") == []
    assert fb.fit_problems("3842993120")  # 40 mm column


def test_castors_with_mounting_plates():
    c = tslot.PlateCastor("0.0.667.18")  # D100 swivel 140x110, h 130
    lo, hi = _bounds(c)
    assert hi[2] - lo[2] == pytest.approx(130.0)
    assert len(c.holes) == 4 and c.swivel
    key = tslot.PlateCastor("0.0.420.12")  # D75 fixed, key in the groove
    assert key.fit_problems("0.0.026.03") == []
    assert key.fit_problems("3842990520")  # 10 mm slot
    asm, bar = _bar("40-4040")
    asm.connect(key.interface("seat"), bar.interface("slot_bottom_0"), dx=20.0)
    bosch = tslot.PlateCastor("3842259790")
    assert _bounds(bosch)[0][2] == pytest.approx(-125.0)


# ------------------------------------------------------- cable ducts


def test_cable_ducts():
    d = tslot.CableDuct("3842532363", 500)
    assert d.cable_area == pytest.approx(35.8 * 35.4)
    lo, hi = _bounds(d)
    assert hi[1] - lo[1] == pytest.approx(40.0) and hi[2] == pytest.approx(40.0)
    asm, bar = _bar("45-4545")  # 80/20 10 mm slot takes the Bosch clip
    asm.connect(d.interface("seat"), bar.interface("slot_top_0"))
    asm, bar = _bar("0.0.026.03")
    with pytest.raises(IncompatibleInterfaces):
        asm.connect(
            tslot.CableDuct("3842532363", 300).interface("seat"),
            bar.interface("slot_top_0"),
        )
    u = tslot.CableDuct("0.0.452.20", 500)
    assert _bounds(u)[1][2] == pytest.approx(37.0 + 9.5)


# ------------------------------------------------------- roller guides


def test_bosch_cam_roller_guide_lf6s():
    assert lf6s_hole_layout(600) == (5, 50.0)
    with pytest.raises(GuideFitError):
        tslot.CamRollerGuide(250, 200, 125)  # stroke < 80
    g = tslot.CamRollerGuide(600, 200, 250)
    assert g.rail.section_area == pytest.approx(405, rel=0.03)  # printed A
    assert g.carriage.section_area == pytest.approx(814, rel=0.01)
    assert _bounds(g.rail)[1][2] == pytest.approx(21.0)  # rod tops
    assert _bounds(g.carriage)[1][2] == pytest.approx(LF6S_HEIGHT)
    slider = g.joints[0]
    assert type(slider).__name__ == "SliderJoint" and slider.offset.value == 250.0
    assert slider.limits.max.value == pytest.approx(500.0)
    assert g.stroke == 400.0
    assert ("3842535662", "Guide bearing LF6", 4) in g.bom()


def test_item_roller_guide_8_d14():
    g = tslot.RollerGuide8D14(800, 400)
    assert g.stroke == pytest.approx(640.0)
    assert [type(j).__name__ for j in g.joints] == ["RigidJoint", "SliderJoint"]
    assert {r[0] for r in g.bom()} >= {"0.0.026.03", "0.0.294.14", "0.0.294.15"}
    with pytest.raises(GuideFitError, match="off"):
        tslot.RollerGuide8D14(800, 50)
