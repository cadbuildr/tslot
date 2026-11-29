"""Vendor connection hardware for the 8 mm / 10 mm slot systems (Bosch
Rexroth MGE 14.0, item Line 8): T-bolts, concealed profile connectors
(Bosch quick connector / central bolt, item Automatic- / Universal-
Fastening Sets), the Bosch connector 45° (angle kit), swivel joints and
catalog hinges. The data rows (dimensions, sources, ``Estimated:`` notes)
are in ``catalogs/bosch_accessories.py`` / ``catalogs/item_accessories.py``;
sliding blocks, spring T-nuts and angle brackets are catalog rows drawn by
``TNut`` / ``CornerBracket``.

Local frames (mm):

- ``TBolt`` / ``ConcealedConnector``: origin on the through member's slot
  opening, +Z out of the slot (towards the butting member or the clamped
  part), +X along the slot — the T-nut ``seat`` frame. ``seat`` carries a
  ``TSlotNutSeat(slot)`` so the part only mates with a ``TSlot`` of the
  same opening, whatever the vendor (an 8 mm Bosch block in an item Line 8
  or 80/20 40-series groove).
- ``ConcealedConnector``: the butting member's end face lies on z = 0, its
  axis along +Z; anchor ``butt`` (``PlaneFace``) there.
- ``Connector45``: base face on z = 0 along +X, the 45-degree face rising
  towards -X; ``face_a`` / ``face_b`` (``PlaneFace``).
- ``SwivelJoint``: half A on z in [0, L/2], half B above, pivot along +Y at
  z = L/2; ``end_a`` / ``end_b`` (``PlaneFace``) on the profile ends.
"""

from __future__ import annotations

import math
from typing import ClassVar

from cadbuildr.foundation import (
    Assembly,
    BoolParameter,
    FloatParameter,
    RevoluteJoint,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.interfaces import PlaneFace, ScrewHole, TSlotNutSeat
from cadbuildr.foundation.library import Num, OneOf, assembly, part

from .accessories import HingeLeaf
from .catalog import all_connectors
from .connectors import (
    ZINC_BLACK,
    Connector,
    _Solid,
    connector_spec,
)
from .fastener_data import thread_data

CAST_COLOR = "#c4c9cf"

T_BOLTS = all_connectors(("t_bolt",))
CONCEALED = all_connectors(
    ("quick_connector", "central_bolt", "automatic_fastener", "universal_fastener")
)
CONNECTORS_45 = all_connectors(("connector_45",))
SWIVEL_JOINTS = all_connectors(("swivel_joint",))
LEAF_HINGES = all_connectors(("leaf_hinge",))


def _series(part_number: str, kinds: tuple[str, ...]):
    spec, cat = connector_spec(part_number, "bosch", kinds)
    return spec, cat.slot_series(spec.series)


def _hammer(part: _Solid, series, L: float, W: float, T: float) -> None:
    """A T-nut-like hammer head under the lips of ``series``' slot: body
    ``W`` x ``T`` with chamfered lower edges, a neck rising into the
    opening (0.2 mm clearance), extruded ``L`` along X."""
    lip = series.lip
    c = min(T / 3, W / 6)
    n = series.opening / 2 - 0.2
    top, bot = -lip, -lip - T
    pts = [
        (-W / 2, top),
        (-W / 2, bot + c),
        (-W / 2 + c, bot),
        (W / 2 - c, bot),
        (W / 2, bot + c),
        (W / 2, top),
        (n, top),
        (n, -0.2),
        (-n, -0.2),
        (-n, top),
    ]
    part.prism((-L / 2, 0, 0), (0, 1, 0), (1, 0, 0), pts, 0.0, L)


def _seat(part: Connector, series) -> None:
    part.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
    part.add_interface(TSlotNutSeat(slot=round(series.opening, 2)), "seat")


@part(
    category="Fasteners/T-bolts",
    name="T-bolt",
    standard="Bosch Rexroth MGE 14.0 p. 3-6",
    description="Bosch T-bolt for the 8 / 10 mm slot: hammer head twisted in "
    "under the lips, threaded shank out of the slot; TSlotNutSeat.",
)
class TBolt(Connector):
    """T-bolt (twist-in hammer head, threaded shank). The shank is drawn at
    the major diameter (cosmetic thread), ``l`` above the head with a tip
    chamfer, the thread length ``b`` marked by the ``thread_start`` anchor.

    Estimated: hammer head size (the catalog prints M, L, b and l only).

    Args:
        part_number: Bosch material number ("3842523921" M6x20 8 mm slot,
            "3842528718" M8x25 10 mm slot...).
    """

    kind: ClassVar[str] = "t_bolt"

    def __init__(self, part_number: OneOf[T_BOLTS] = "3842528718"):
        spec, s = _series(str(part_number), ("t_bolt",))
        super().__init__(spec)
        d = self.d
        self.series = s
        _hammer(self, s, d["head_length"], d["head_width"], d["head_height"])
        r = d["diameter"] / 2
        top = d["shank"] - s.lip
        ch = min(0.1 * d["diameter"] + 0.1, d["shank"] / 4)
        self.lathe(
            [(0.0, -s.lip), (r, -s.lip), (r, top - ch), (r - ch, top), (0.0, top)]
        )
        self.length = d["shank"] + d["head_height"]
        _seat(self, s)
        self.add_anchor(make_anchor("tip", (0.0, 0.0, top)))
        self.add_anchor(
            make_anchor("thread_start", (0.0, 0.0, top - d["thread_length"]))
        )
        self.paint(ZINC_BLACK)


@part(
    category="Fasteners/Concealed connectors",
    name="Concealed profile connector",
    standard="Bosch MGE 14.0 p. 3-41 / 3-55 · item Line 8",
    description="Right-angle butt connectors hidden inside the profiles: Bosch "
    "quick connector 0° and central bolt, item Automatic- and Universal-"
    "Fastening Sets; TSlotNutSeat in the through member's slot, PlaneFace "
    "on the butting member's end.",
)
class ConcealedConnector(Connector):
    """A concealed right-angle profile connector (see the module docstring
    for the frame). ``machining`` lists what the butting / through member
    needs (cross hole, access hole, core thread) — none for the item
    Automatic-Fastening Set.

    - ``quick_connector`` (Bosch p. 3-55): hammer housing in the through
      slot, screw along +Z, connector sleeve D across the butting member at
      18 / 22.5 mm from its end.
    - ``central_bolt`` (Bosch p. 3-41): head in the through slot chamber,
      shank into the butting member's core; access hole D for the Torx key.
    - ``automatic_fastener`` (item 0.0.388.08): 12 x 31 mm fastener body in
      the butting member's groove, DIN 912 M6x40 into a T-Slot Nut V.
    - ``universal_fastener`` (item 0.0.026.92): 20 mm fastener body in a
      20 mm bore across the butting member, ISO 7380 M8x30 into a T-nut.

    Estimated: per row (housing / head / tongue shapes not dimensioned).

    Args:
        part_number: "3842535458" (quick connector 10/10), "3842535459"
            (8/8), "3842530235" (central bolt M12), "0.0.388.08",
            "0.0.026.92"...
    """

    kind: ClassVar[str] = "concealed_connector"

    def __init__(self, part_number: OneOf[CONCEALED] = "3842535458"):
        spec, cat = connector_spec(str(part_number), "bosch", tuple(_CONCEALED_KINDS))
        super().__init__(spec)
        s = cat.slot_series(spec.series)
        self.series = s
        d = self.d
        td = thread_data(spec.thread)
        lip, chamber = s.lip, s.depth - s.lip
        nut_t = min(chamber - 0.5, 6.0)
        k = spec.kind
        self.machining: dict[str, float] = {}
        offset = 0.0  # screw axis offset across (Y) in the butting member
        if k == "quick_connector":
            W = s.undercut - 1.0
            _hammer(self, s, 1.6 * d["sleeve_diameter"], W, nut_t)
            a, D = d["hole_offset"], d["sleeve_diameter"]
            self.cylinder(
                (0, 0, -lip - nut_t), (0, 0, 1), td.major / 2, 0.0, a + lip + nut_t
            )
            self.cylinder(
                (0, 0, a),
                (0, 1, 0),
                D / 2,
                -d["sleeve_length"],
                d["sleeve_length"] * 0.2,
            )
            self.cylinder(
                (0, 0, a),
                (0, 1, 0),
                td.major / 2 + 0.2,
                -d["sleeve_length"] - 1,
                1.0,
                cut=True,
            )
            self.machining = {"cross_hole": D, "hole_offset": a}
        elif k == "central_bolt":
            hd = s.undercut - 2.0
            hh = chamber - 1.0
            self.cylinder((0, 0, -lip - hh), (0, 0, 1), hd / 2, 0.0, hh)
            self.cylinder(
                (0, 0, -lip), (0, 0, 1), d["diameter"] / 2, 0.0, d["length"] - hh
            )
            self.hex_socket(-lip - hh, td.cap_key, td.cap_key_depth, down=False)
            self.machining = {
                "access_hole": d["access_hole"],
                "core_thread": d["diameter"],
            }
        elif k == "automatic_fastener":
            offset = s.pitch / 2 - (s.lip + s.depth) / 2
            _hammer(self, s, 2 * nut_t + 6.0, s.undercut - 2.0, nut_t)
            self.cylinder(
                (0, offset, 0), (0, 0, 1), d["body_diameter"] / 2, 0.0, d["body_length"]
            )
            self.cylinder(
                (0, offset, 0),
                (0, 0, 1),
                td.tap_drill / 2,
                -1.0,
                d["body_length"] + 1,
                cut=True,
            )
            self.cylinder(
                (0, 0, -lip - nut_t), (0, 0, 1), td.major / 2, 0.0, lip + nut_t + 1.0
            )
        elif k == "universal_fastener":
            zc = s.pitch / 2
            _hammer(self, s, 23.0 if s.pitch >= 40 else 17.0, s.undercut - 2.0, nut_t)
            self.cylinder(
                (0, -d["body_width"] / 2, zc),
                (0, 1, 0),
                d["body_diameter"] / 2,
                0.0,
                d["body_width"],
            )
            self.box(
                -d["tongue"] / 2,
                d["tongue"] / 2,
                -d["tongue"] / 2,
                d["tongue"] / 2,
                -lip,
                zc,
            )
            self.cylinder(
                (0, 0, -lip - nut_t), (0, 0, 1), td.major / 2, 0.0, zc + lip + nut_t
            )
            self.machining = {"cross_bore": d["access_hole"], "bore_offset": zc}
        self.screw_offset = offset
        _seat(self, s)
        self.add_anchor(make_anchor("butt", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="butt_end"), "butt")
        self.paint(ZINC_BLACK)


_CONCEALED_KINDS = (
    "quick_connector",
    "central_bolt",
    "automatic_fastener",
    "universal_fastener",
)


def connector_45_outline(s: float, e: float, f: float) -> list[tuple[float, float]]:
    """(x, z) side outline of a Bosch connector 45°: base ``s + e`` on
    z = 0, the 45-degree face (length ``f``) rising from its end towards -X,
    a short top and the vertical back at x = 0 (rear height Estimated)."""
    bx = s + e
    cx, cz = bx - f / math.sqrt(2), f / math.sqrt(2)
    back = cz + 0.35 * s
    return [
        (0.0, 0.0),
        (bx, 0.0),
        (cx, cz),
        (max(cx - 0.35 * s, 0.0), back),
        (0.0, back),
    ]


@part(
    category="Brackets/Angle connectors",
    name="Connector 45°",
    standard="Bosch Rexroth MGE 14.0 p. 3-53",
    description="Bosch connector 45° set (30x30, 40x40, 45x45): cast block "
    "joining a strut at 45 degrees; PlaneFace on its base and 45° face, "
    "ScrewHole each.",
)
class Connector45(Connector):
    """Connector 45° (the "angle kit"): side outline from the printed square,
    base offset and 45-degree face length, die-cast with a pocket open on one
    side (closed by the set's cover cap), one screw hole through the base
    and one through the 45-degree face.

    Estimated: outline between the printed lengths, wall (3 mm), hole
    positions (mid-face).

    Args:
        part_number: "3842554446" (30x30, 8 mm slot), "3842554448" (40x40),
            "3842554450" (45x45, 10 mm slot).
    """

    kind: ClassVar[str] = "connector_45"

    def __init__(self, part_number: OneOf[CONNECTORS_45] = "3842554450"):
        spec, _ = connector_spec(str(part_number), "bosch", ("connector_45",))
        super().__init__(spec)
        sq, e, f = self.d["square"], self.d["offset"], self.d["face"]
        W, wall = sq - 2.0, 3.0
        pts = connector_45_outline(sq, e, f)
        self.outline = pts
        self.prism((0, 0, 0), (1, 0, 0), (0, -1, 0), pts, -W / 2, W / 2)
        # pocket open on one side (the cover cap's), walls ``wall`` thick
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        inner = [(cx + (x - cx) * 0.62, cz + (z - cz) * 0.62) for x, z in pts]
        self.prism(
            (0, 0, 0),
            (1, 0, 0),
            (0, -1, 0),
            inner,
            -W / 2 + wall,
            W / 2 + 1.0,
            cut=True,
        )
        td = thread_data(spec.thread)
        hole = td.major + 0.6
        bx = pts[1][0]
        xa = bx * 0.7
        self.cylinder((xa, 0, 0), (0, 0, 1), hole / 2, -1.0, wall + 2.0, cut=True)
        mid = ((pts[1][0] + pts[2][0]) / 2, (pts[1][1] + pts[2][1]) / 2)
        n = (math.sqrt(0.5), 0.0, math.sqrt(0.5))  # outward normal of the 45° face
        self.cylinder(
            (mid[0], 0, mid[1]), (-n[0], 0, -n[2]), hole / 2, -1.0, wall + 2.0, cut=True
        )
        self.holes = [(xa, 0.0), mid]
        self.add_anchor(make_anchor("face_a", (xa, 0.0, 0.0), z_axis=(0, 0, -1)))
        fb = dict(z_axis=n, x_axis=(-n[2], 0, n[0]))
        self.add_anchor(make_anchor("face_b", (mid[0], 0.0, mid[1]), **fb))
        self.add_interface(PlaneFace(name="bracket_leg"), "face_a")
        self.add_interface(PlaneFace(name="bracket_leg"), "face_b")
        # screw holes: anchors on the inner (pocket) side of each wall
        self.add_anchor(make_anchor("hole_a", (xa, 0.0, wall)))
        inner_b = (mid[0] - n[0] * wall, 0.0, mid[1] - n[2] * wall)
        self.add_anchor(
            make_anchor(
                "hole_b", inner_b, z_axis=(-n[0], 0, -n[2]), x_axis=(-n[2], 0, n[0])
            )
        )
        for a in ("hole_a", "hole_b"):
            self.add_interface(
                ScrewHole(size=spec.thread, depth=wall), a, group="holes"
            )
        self.paint(CAST_COLOR)


class JointHalf(Connector):
    """One cast half of a ``SwivelJoint`` (not inserted on its own)."""

    kind: ClassVar[str] = "swivel_joint"

    def __init__(self, spec, side: str):
        super().__init__(spec, f"joint_half_{side}")
        s, L = spec.dims["square"], spec.dims["length"]
        k = 0.7 * s
        h = L / 2
        sgn = 1.0 if side == "a" else -1.0
        z0 = 0.0 if side == "a" else L
        body_end = h
        # square block from the profile end to the knuckle, hollow core
        lo, hi = sorted((z0, h - sgn * k / 2))
        self.box(-s / 2, s / 2, -s / 2, s / 2, lo, hi)
        self.cylinder((0, 0, lo), (0, 0, 1), 6.6, -1.0, hi - lo + 1.0, cut=True)
        # knuckle lugs: A the two outer thirds, B the middle third (0.3 gap)
        third = s / 3
        lugs = (
            ((-s / 2, -s / 2 + third - 0.15), (s / 2 - third + 0.15, s / 2))
            if side == "a"
            else ((-s / 2 + third + 0.15, s / 2 - third - 0.15),)
        )
        for y0, y1 in lugs:
            self.cylinder((0, y0, body_end), (0, 1, 0), k / 2, 0.0, y1 - y0)
            wl, wh = sorted((h, h - sgn * k / 2))
            self.box(-k / 2, k / 2, y0, y1, wl, wh)
        self.cylinder((0, -s / 2 - 1, h), (0, 1, 0), 4.1, 0.0, s + 2, cut=True)
        self.add_anchor(
            make_anchor("pivot", (0.0, 0.0, h), z_axis=(0, 1, 0), x_axis=(0, 0, 1))
        )
        if side == "a":
            self.add_anchor(make_anchor("end_a", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
            self.add_interface(PlaneFace(name="joint_end"), "end_a")
        else:
            self.add_anchor(make_anchor("end_b", (0.0, 0.0, L)))
            self.add_interface(PlaneFace(name="joint_end"), "end_b")
        self.paint(CAST_COLOR)


@assembly(
    category="Brackets/Joints",
    name="Swivel joint",
    standard="Bosch Rexroth MGE 14.0 p. 4-5 / 4-6",
    description="Bosch joint 40x40 / 45x45: two die-cast halves on a pivot, "
    "180 degree swivel range (revolute joint), PlaneFace on each profile end.",
)
class SwivelJoint(Assembly):
    """Joint 40x40 / 45x45: half A grounded, half B on a revolute joint
    about +Y at mid-length; ``angle`` 0 = both profiles in line, +-90 the
    ends of the 180-degree range.

    Estimated: knuckle diameter (0.7 x square), hollow core d 13.2, pivot
    pin d 8.2; the catalog prints the square and the overall length.

    Args:
        part_number: "3842543401" (40x40) or "3842543403" (45x45).
        angle: swivel angle, degrees (-90 .. 90).
    """

    def __init__(
        self,
        part_number: OneOf[SWIVEL_JOINTS] = "3842543403",
        angle: Num(min=-90, max=90, step=15, unit="deg") = 0.0,
    ):
        spec, _ = connector_spec(str(part_number), "bosch", ("swivel_joint",))
        rng = spec.dims["range"] / 2
        if not -rng <= float(angle) <= rng:
            raise ValueError(
                f"angle {angle} outside the joint's +-{rng:g} degree range"
            )
        self.spec = spec
        self.part_number = spec.part_number
        self.description = spec.description
        self.name = StringParameter(value=f"joint_{spec.part_number}")
        self.half_a = JointHalf(spec, "a")
        self.half_b = JointHalf(spec, "b")
        self.ground(self.half_a)
        self.add_joint(
            RevoluteJoint(
                parent_anchor=self.half_a.anchor("pivot"),
                child_anchor=self.half_b.anchor("pivot"),
                flip=BoolParameter(value=False),
                angle=FloatParameter(value=math.radians(float(angle))),
            )
        )
        self.add_anchor(make_anchor("end_a", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="joint_end"), "end_a")

    def bom(self) -> list[tuple[str, str, int]]:
        return [(self.part_number, self.description, 1)]


@assembly(
    category="Doors/Hinges",
    name="Catalog hinge",
    standard="Bosch MGE 14.0 p. 8-6 · item Hinge 8 Al",
    description="Vendor hinge by part number (Bosch hinge aluminum 30/40/45, "
    "item Hinge 8 Al FP4): two leaves on a revolute joint; leaf faces are "
    "PlaneFace (planar on a TSlot).",
)
class CatalogHinge(Assembly):
    """A catalog hinge: leaf A grounded, leaf B on a revolute joint about the
    pin (+Y), ``angle`` degrees from flat. Bosch hinges interleave five
    knuckles, item's light-duty hinge stacks its two leaves along the pin.

    Args:
        part_number: "3842544530" (Bosch 40/40), "3842544531" (45/45),
            "3842544527" (30/30), "0.0.488.96" (item Hinge 8 Al FP4).
        angle: opening angle of leaf B, degrees.
    """

    kind: ClassVar[str] = "hinge"

    def __init__(
        self,
        part_number: OneOf[LEAF_HINGES] = "3842544531",
        angle: Num(min=-180, max=180, step=5, unit="deg") = 0.0,
    ):
        spec, cat = connector_spec(str(part_number), "bosch", ("leaf_hinge",))
        self.spec = spec
        self.part_number = spec.part_number
        self.description = spec.description
        self.series = cat.slot_series(spec.series)
        self.name = StringParameter(value=f"hinge_{spec.part_number}")
        self.leaf_a = HingeLeaf(spec, "a")
        self.leaf_b = HingeLeaf(spec, "b")
        self.ground(self.leaf_a)
        self.add_joint(
            RevoluteJoint(
                parent_anchor=self.leaf_a.anchor("pivot"),
                child_anchor=self.leaf_b.anchor("pivot"),
                flip=BoolParameter(value=False),
                angle=FloatParameter(value=math.radians(float(angle))),
            )
        )
        hx = self.leaf_a.hole_positions[0][0]
        self.add_anchor(
            make_anchor("leaf_a", (hx, 0.0, 0.0), z_axis=(0, 0, -1), x_axis=(0, 1, 0))
        )
        self.add_interface(PlaneFace(name="hinge_leaf"), "leaf_a")

    def bom(self) -> list[tuple[str, str, int]]:
        return [(self.part_number, self.description, 1)]


__all__ = [
    "CatalogHinge",
    "ConcealedConnector",
    "Connector45",
    "JointHalf",
    "SwivelJoint",
    "TBolt",
    "connector_45_outline",
]
