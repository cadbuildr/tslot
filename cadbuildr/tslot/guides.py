"""Roller guides on strut profiles: the Bosch Rexroth cam roller guide LF6S
and the item Roller Guide 8 D14, each a rail Part and a carriage Part on a
``SliderJoint`` (``SlideRail`` / ``SlideCarriage`` interfaces).

Bosch LF6S (MGE 14.0 p. 13-6 .. 13-10, https://docs.rs-online.com/4b0e/A700000009494056.pdf):

- guide profile LF6S 3 842 993 966 (p. 13-8): 40 mm wide, two d 6 guide
  rods 36 mm over the rods, 21 mm to the rod tops, base 10.25 mm, A = 405
  mm²; M6 x 20 DIN 7984 screws every 100 mm into a 10 mm slot (T-nut
  3 842 530 285), first hole ``a = (L2 - n x 100) / 2`` = 40 .. 90 mm from
  the end;
- trolley profile LF6S 3 842 993 061: 90 x 26 mm, A = 814 mm²;
- guide bearing LF6 3 842 535 662 (x 4): 75 x 22 x 23.5 mm, two cam rollers
  45 mm apart; C = 3.6 kN, C0 = 2.2 kN; axis height 62.5 mm over the rail's
  base (p. 13-7); trolley length L1 150 .. 1000, rail L2 <= 3000,
  stroke LH >= L1 + 80 (p. 13-6).

item Roller Guide 8 D14 ("Guide Alternatives",
https://cdn.item24.com/product-assets/DOK_DATA_rollenfuehrung_%23SEN_%23AIN_%23V4.pdf;
installation https://cdn.item24.com/product-assets/DOK_MONT_Rollenfuehrung-8D14_%23SEN_%23AIN_%23V8.pdf):
Shaft D14 in a Shaft-Clamp Profile pressed into the top groove of a
Profile 8 40x40 (not light / E), two Bearing Units 8 D14 (one centric
0.0.294.14, one eccentric 0.0.294.15; C = 7,800 N, C0 = 4,400 N each,
product page) under a carriage plate 160 mm long and 28 mm thick, 2 mm over
the support profile; minimum stroke s + 120 mm, max. guide length 6,000 mm.

Estimated (not dimensioned): LF6S rod carrier rib (an aluminium section of
395 mm² vs. 405 printed), trolley cavities (sized to the printed 814 mm²),
guide bearing roller d 8 and pockets; item bearing unit 40 x 40 x 60 mm
block with a shaft channel, shaft centre 5 mm over the support face,
carriage plate width 40 mm.

Frames: the rail along +X from x = 0, its mounting face on z = 0, +Z up;
anchor ``rail`` (z along +X, x up) carries ``SlideRail``; the carriage's
``ride`` (same orientation) carries ``SlideCarriage``; the joint offset is
the carriage centre's distance from the rail start.
"""

from __future__ import annotations

from cadbuildr.foundation import (
    Assembly,
    BoolParameter,
    FloatParameter,
    RigidJoint,
    SliderJoint,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.gen.models.joint_limits import JointLimits
from cadbuildr.foundation.interfaces import PlaneFace, SlideCarriage, SlideRail
from cadbuildr.foundation.library import Num, assembly

from .catalog import ConnectorSpec
from .connectors import Connector
from .profile import TSlotExtrusion

MGE = "https://docs.rs-online.com/4b0e/A700000009494056.pdf"
ITEM_RG = "https://cdn.item24.com/product-assets/DOK_DATA_rollenfuehrung_%23SEN_%23AIN_%23V4.pdf"
RAIL_COLOR = "#c9ced4"
STEEL = "#8e959c"


class GuideFitError(ValueError):
    """Rail / carriage lengths or position outside the catalog's limits."""


def polygon_area(pts) -> float:
    return (
        abs(
            sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
        )
        / 2
    )


# LF6S guide profile section (y, z), symmetric; rods d 6 at (+-15, 18)
LF6S_SECTION = [
    (-20.0, 0.0),
    (20.0, 0.0),
    (20.0, 5.0),
    (5.0, 5.0),
    (5.0, 10.25),
    (15.0, 10.25),
    (15.0, 15.0),
    (-15.0, 15.0),
    (-15.0, 10.25),
    (-5.0, 10.25),
    (-5.0, 5.0),
    (-20.0, 5.0),
]
LF6S_RODS = ((-15.0, 18.0), (15.0, 18.0))
LF6S_ROD_D = 6.0
LF6S_TROLLEY = (90.0, 26.0)
LF6S_HEIGHT = 62.5
LF6S_BEARING = (75.0, 22.0, 23.5, 45.0)  # length, width, height, roller pitch


def lf6s_hole_layout(length: float) -> tuple[int, float]:
    """(n, a): n + 1 holes every 100 mm, the first ``a`` = (L2 - n x 100) / 2
    from the end with 40 <= a <= 90 (MGE p. 13-8)."""
    n = int((length - 80.0) // 100.0)
    a = (length - n * 100.0) / 2
    if n < 0 or not 40.0 - 1e-9 <= a <= 90.0 + 1e-9:
        raise GuideFitError(f"no LF6S hole layout for a {length:g} mm guide profile")
    return n, a


def _spec(pn, desc, dims, src, approx=None) -> ConnectorSpec:
    return ConnectorSpec(
        part_number=pn,
        kind="roller_guide",
        series="",
        description=desc,
        dims=dims,
        source=src,
        approximated=dict(approx or {}),
    )


class LF6SRail(Connector):
    """Guide profile LF6S cut to ``length`` with its two guide rods, M6
    counterbored screw holes on the 100 mm grid."""

    def __init__(self, length: float):
        spec = _spec(
            f"3842993966/{length:g}",
            f"Guide profile LF6S cut to {length:g} mm (aluminium, 2 x d 6 guide rods)",
            {"length": length},
            f"{MGE} p. 13-8",
            {"section": "Estimated: rod carrier rib (395 mm² vs 405 printed)"},
        )
        super().__init__(spec, "lf6s_rail")
        self.length = float(length)
        self.prism((0, 0, 0), (0, 1, 0), (1, 0, 0), LF6S_SECTION, 0.0, length)
        for y, z in LF6S_RODS:
            self.cylinder((0, y, z), (1, 0, 0), LF6S_ROD_D / 2, 0.0, length)
        n, a = lf6s_hole_layout(length)
        self.holes = [a + 100.0 * i for i in range(n + 1)]
        for i, x in enumerate(self.holes):
            self.cylinder((x, 0, 0), (0, 0, 1), 3.3, -1.0, 16.0, cut=True)
            self.cylinder((x, 0, 0), (0, 0, 1), 5.5, 5.0, 16.0, cut=True)
        self.section_area = polygon_area(LF6S_SECTION)
        self.add_anchor(
            make_anchor("rail", (0.0, 0.0, 0.0), z_axis=(1, 0, 0), x_axis=(0, 0, 1))
        )
        self.add_interface(SlideRail(profile="LF6S"), "rail")
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="guide_mount"), "mount")
        self.paint(RAIL_COLOR)


class LF6STrolley(Connector):
    """Trolley profile LF6S (``length`` along X, centred on x = 0) with four
    guide bearings LF6 under its ends, two cam rollers each running on the
    guide rods."""

    def __init__(self, length: float):
        spec = _spec(
            f"3842993061/{length:g}",
            f"Trolley LF6S: trolley profile cut to {length:g} mm + 4 x guide "
            "bearing LF6 3 842 535 662",
            {"length": length},
            f"{MGE} p. 13-7 / 13-8",
            {"cavities": "Estimated: sized to the printed area 814 mm²"},
        )
        super().__init__(spec, "lf6s_trolley")
        W, T = LF6S_TROLLEY
        z0 = LF6S_HEIGHT - T
        L = float(length)
        self.box(-L / 2, L / 2, -W / 2, W / 2, z0, LF6S_HEIGHT)
        cav = [
            (-30.0, 30.0, 4.0, 22.0),
            (32.5, 42.5, 2.0, 24.0),
            (-42.5, -32.5, 2.0, 24.0),
        ]
        for y0, y1, c0, c1 in cav:
            self.box(-L / 2 - 1, L / 2 + 1, y0, y1, z0 + c0, z0 + c1, cut=True)
        self.section_area = W * T - sum((y1 - y0) * (c1 - c0) for y0, y1, c0, c1 in cav)
        bl, bw, bh, pitch = LF6S_BEARING
        rod_y, rod_z = LF6S_RODS[1]
        ry = rod_y + LF6S_ROD_D / 2 + 4.0  # roller axis: touching the rod
        for sx in (-1, 1):
            xc = sx * (L / 2 - bl / 2)
            for sy in (-1, 1):
                y0, y1 = sorted((sy * 20.0, sy * 42.0))
                self.box(xc - bl / 2, xc + bl / 2, y0, y1, z0 - bh, z0)
                for dx in (-pitch / 2, pitch / 2):
                    x = xc + dx
                    self.box(
                        x - 6,
                        x + 6,
                        *sorted((sy * 17.0, sy * 27.0)),
                        rod_z - 4.0,
                        rod_z + 4.0,
                        cut=True,
                    )
                    self.cylinder((x, sy * ry, rod_z - 3.0), (0, 0, 1), 4.0, 0.0, 6.0)
        self.length = L
        self.add_anchor(
            make_anchor("ride", (0.0, 0.0, 0.0), z_axis=(1, 0, 0), x_axis=(0, 0, 1))
        )
        self.add_interface(SlideCarriage(profile="LF6S"), "ride")
        self.add_anchor(make_anchor("top", (0.0, 0.0, LF6S_HEIGHT)))
        self.add_interface(PlaneFace(name="carriage_top"), "top")
        self.paint(RAIL_COLOR)


def _slide(asm, rail, carriage, length, half, position):
    if not half <= position <= length - half:
        raise GuideFitError(
            f"position {position:g} mm puts the {2 * half:.0f} mm carriage off the "
            f"{length:g} mm rail (allowed {half:.1f} .. {length - half:.1f})"
        )
    asm.ground(rail)
    asm.add_joint(
        SliderJoint(
            parent_anchor=rail.anchor("rail"),
            child_anchor=carriage.anchor("ride"),
            offset=FloatParameter(value=float(position)),
            flip=BoolParameter(value=False),
            limits=JointLimits(
                min=FloatParameter(value=half),
                max=FloatParameter(value=float(length) - half),
            ),
        )
    )


@assembly(
    category="Motion/Roller guides",
    name="Cam roller guide LF6S",
    standard="Bosch Rexroth MGE 14.0 p. 13-6 .. 13-10",
    description="Bosch cam roller guide LF6S: guide profile with two d 6 rods "
    "(screwed to a 10 mm slot) and a trolley on four guide bearings, on a "
    "SliderJoint; SlideRail / SlideCarriage.",
)
class CamRollerGuide(Assembly):
    """Bosch LF6S without drive: rail ``length`` (L2, 150 .. 3000), trolley
    ``trolley`` (L1, 150 .. 1000), stroke = L2 - L1 >= 80 (p. 13-6:
    L1 + 80 <= LH), ``position`` = trolley centre from the rail start.

    Args:
        length: guide profile length L2, mm.
        trolley: trolley length L1, mm.
        position: trolley centre along the rail, mm.
    """

    def __init__(
        self,
        length: Num(min=230, max=3000, step=1, unit="mm") = 600.0,
        trolley: Num(min=150, max=1000, step=1, unit="mm") = 200.0,
        position: Num(min=0, max=3000, step=1, unit="mm") = 300.0,
    ):
        super().__init__()
        if not 150 <= trolley <= 1000:
            raise GuideFitError(
                f"LF6S trolley length {trolley:g} outside 150 .. 1000 mm"
            )
        if not trolley + 80 <= length <= 3000:
            raise GuideFitError(
                f"LF6S guide profile {length:g} mm: needs L1 + 80 = {trolley + 80:g} .. 3000 mm"
            )
        self.name = StringParameter(value=f"lf6s_{length:g}")
        self.rail = LF6SRail(length)
        self.carriage = LF6STrolley(trolley)
        _slide(self, self.rail, self.carriage, length, trolley / 2, position)
        self.stroke = float(length) - float(trolley)
        self.load_rating = {"C": 4 * 3600.0, "C0": 4 * 2200.0}

    def bom(self) -> list[tuple[str, str, int]]:
        return [
            ("3842993966", f"Guide profile LF6S, L2 = {self.rail.length:g} mm", 1),
            (
                "3842993061",
                f"Trolley profile LF6S, L1 = {self.carriage.length:g} mm",
                1,
            ),
            ("3842535662", "Guide bearing LF6", 4),
            ("3842535645", "Cover cap LF6S", 2),
            ("3842530285", "T-nut M6, 10 mm slot", len(self.rail.holes)),
        ]


ITEM_SHAFT_D = 14.0
ITEM_SHAFT_Z = 5.0
ITEM_UNIT = (60.0, 40.0, 40.0)  # bearing unit length, width, height
ITEM_PLATE = (160.0, 40.0, 28.0)  # carriage plate length, width, thickness
ITEM_GAP = 2.0


class ItemShaft(Connector):
    """Shaft-Clamp Profile 8 D14 in the support profile's top groove plus
    the Shaft D14 (x in [0, length])."""

    def __init__(self, length: float, slot: float, lip: float):
        spec = _spec(
            f"RG8D14-SHAFT/{length:g}",
            f"Shaft D14 + Shaft-Clamp Profile 8 D14, {length:g} mm",
            {"length": length},
            ITEM_RG,
            {"clamp section": "Estimated: neck-filling saddle under the shaft"},
        )
        super().__init__(spec, "rg8_shaft")
        n = slot / 2 - 0.1
        r = ITEM_SHAFT_D / 2
        saddle = [
            (-n, -lip),
            (n, -lip),
            (n, ITEM_SHAFT_Z - r * 0.6),
            (-n, ITEM_SHAFT_Z - r * 0.6),
        ]
        self.prism((0, 0, 0), (0, 1, 0), (1, 0, 0), saddle, 0.0, length)
        self.cylinder((0, 0, ITEM_SHAFT_Z), (1, 0, 0), r, 0.0, length)
        self.add_anchor(
            make_anchor("rail", (0.0, 0.0, 0.0), z_axis=(1, 0, 0), x_axis=(0, 0, 1))
        )
        self.add_interface(SlideRail(profile="8 D14"), "rail")
        self.paint(STEEL)


class ItemCarriage(Connector):
    """Carriage plate with two Bearing Units 8 D14 (centric + eccentric)
    under its ends; each unit has a shaft channel and two prismatic rollers
    touching the shaft."""

    def __init__(self):
        spec = _spec(
            "RG8D14-CARRIAGE",
            "Carriage: plate 160 x 28 + Bearing Unit 8 D14 c (0.0.294.14) + "
            "Bearing Unit 8 D14 e (0.0.294.15)",
            {},
            ITEM_RG,
            {"bearing unit": "Estimated: 40 x 40 x 60 block, plate width 40"},
        )
        super().__init__(spec, "rg8_carriage")
        ul, uw, uh = ITEM_UNIT
        pl, pw, pt = ITEM_PLATE
        z0 = ITEM_GAP
        self.box(-pl / 2, pl / 2, -pw / 2, pw / 2, z0 + uh, z0 + uh + pt)
        r = ITEM_SHAFT_D / 2
        for sx in (-1, 1):
            xc = sx * (pl / 2 - ul / 2)
            self.box(xc - ul / 2, xc + ul / 2, -uw / 2, uw / 2, z0, z0 + uh)
            # channel over the shaft (clearance 1 mm), rollers either side
            self.box(
                xc - ul / 2 - 1,
                xc + ul / 2 + 1,
                -r - 4,
                r + 4,
                z0 - 1,
                ITEM_SHAFT_Z + r + 1,
                cut=True,
            )
            for sy in (-1, 1):
                self.cylinder(
                    (xc, sy * (r + 4.0), ITEM_SHAFT_Z), (0, 0, 1), 4.0, -4.0, 4.0
                )
        self.length = pl
        self.add_anchor(
            make_anchor("ride", (0.0, 0.0, 0.0), z_axis=(1, 0, 0), x_axis=(0, 0, 1))
        )
        self.add_interface(SlideCarriage(profile="8 D14"), "ride")
        self.add_anchor(make_anchor("top", (0.0, 0.0, z0 + uh + pt)))
        self.add_interface(PlaneFace(name="carriage_top"), "top")
        self.paint(RAIL_COLOR)


@assembly(
    category="Motion/Roller guides",
    name="Roller guide 8 D14",
    standard="item Roller Guide 8 D14",
    description="item Roller Guide 8 D14: Shaft D14 in a Shaft-Clamp Profile on "
    "a Profile 8 40x40, carriage plate on two bearing units, on a SliderJoint; "
    "SlideRail / SlideCarriage.",
)
class RollerGuide8D14(Assembly):
    """item Roller Guide 8 D14 on a Profile 8 40x40 (0.0.026.03) support
    ``length`` long (<= 6000), carriage centre at ``position``.

    Args:
        length: support profile / shaft length, mm.
        position: carriage centre along the guide, mm.
    """

    def __init__(
        self,
        length: Num(min=300, max=6000, step=1, unit="mm") = 800.0,
        position: Num(min=0, max=6000, step=1, unit="mm") = 400.0,
    ):
        super().__init__()
        if not 0 < length <= 6000:
            raise GuideFitError(
                f"Roller Guide 8 D14: max. guide length 6000 mm, got {length:g}"
            )
        self.name = StringParameter(value=f"rg8d14_{length:g}")
        support = TSlotExtrusion("0.0.026.03", length)
        s = support.profile.series
        top = support.profile.spec.height / 2
        shaft = ItemShaft(length, s.opening, s.lip)
        carriage = ItemCarriage()
        if carriage.length + 120.0 > length:
            raise GuideFitError(
                f"a {length:g} mm guide leaves no stroke for the {carriage.length:g} mm "
                "carriage (minimum stroke s + 120 mm)"
            )
        # support along +X with its top face on z = 0 of the guide frame
        support.add_anchor(make_anchor("guide", (0.0, 0.0, top)))
        self.ground(support)
        shaft.add_anchor(make_anchor("base", (0.0, 0.0, 0.0)))
        self.add_joint(
            RigidJoint(
                parent_anchor=support.anchor("guide"), child_anchor=shaft.anchor("base")
            )
        )
        half = carriage.length / 2
        if not half <= position <= length - half:
            raise GuideFitError(
                f"position {position:g} mm puts the {carriage.length:.0f} mm carriage off "
                f"the {length:g} mm guide (allowed {half:.1f} .. {length - half:.1f})"
            )
        self.add_joint(
            SliderJoint(
                parent_anchor=shaft.anchor("rail"),
                child_anchor=carriage.anchor("ride"),
                offset=FloatParameter(value=float(position)),
                flip=BoolParameter(value=False),
                limits=JointLimits(
                    min=FloatParameter(value=half),
                    max=FloatParameter(value=length - half),
                ),
            )
        )
        self.support, self.shaft, self.carriage = support, shaft, carriage
        self.stroke = float(length) - carriage.length
        self.load_rating = {"C": 2 * 7800.0, "C0": 2 * 4400.0}

    def bom(self) -> list[tuple[str, str, int]]:
        L = self.support.length
        return [
            ("0.0.026.03", f"Profile 8 40x40 natural, cut to {L:g} mm", 1),
            ("Shaft D14", f"Shaft D14 + Shaft-Clamp Profile 8 D14, {L:g} mm", 1),
            ("0.0.294.14", "Bearing Unit 8 D14 c", 1),
            ("0.0.294.15", "Bearing Unit 8 D14 e", 1),
        ]


__all__ = [
    "CamRollerGuide",
    "GuideFitError",
    "LF6SRail",
    "LF6STrolley",
    "RollerGuide8D14",
    "lf6s_hole_layout",
    "polygon_area",
]
