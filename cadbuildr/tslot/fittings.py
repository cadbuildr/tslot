"""Vendor fittings for the 8 mm / 10 mm slot systems (Bosch Rexroth MGE
14.0, item Line 8): slot strips (cover profiles, panel mounting rim
profiles, seals, rubber profile), bow handles, magnet catches, leveling
feet, floor-fixing base plates, base plates for feet, castors with
mounting plates and cable ducts. The data rows (dimensions, sources,
``Estimated:`` notes) are in ``catalogs/bosch_accessories.py`` /
``catalogs/item_accessories.py``.

Slot fit: parts that ride in a slot (strips, the Bosch cable duct's clip,
the item D75 castor's anti-torsion key) carry ``TSlotNutSeat(slot)`` on
``seat`` — origin on the slot opening, +Z out, +X along the slot — so they
only mate with a ``TSlot`` of the same opening, whatever the vendor. Parts
fastened to a member end (feet, base plates, castors) carry ``PlaneFace``
``mount`` (+Z up into the profile) and check their thread / hole pattern
against the profile (``fit_problems``).
"""

from __future__ import annotations

import math
from typing import ClassVar

from cadbuildr.foundation import make_anchor
from cadbuildr.foundation.interfaces import PlaneFace, ScrewHole, TSlotNutSeat
from cadbuildr.foundation.library import Num, OneOf, part

from .catalog import all_connectors
from .connectors import Connector, connector_spec, rounded_rect
from .fastener_data import thread_data

STRIP_COLORS = {
    "cover": "#8f969c",
    "rim": "#7d8186",
    "rubber": "#202224",
    "seal": "#202224",
}
FOOT_COLOR = "#2f3236"
DUCT_COLOR = "#26282b"
CASTOR_COLOR = "#3a3e44"

STRIPS = all_connectors(("_strip",))
HANDLES = all_connectors(("bow_handle",))
MAGNET_CATCHES = all_connectors(("magnet_catch",))
FEET = all_connectors(("leveling_foot",))
FLOOR_BASES = all_connectors(("floor_base",))
FOOT_BASES = all_connectors(("foot_base",))
PLATE_CASTORS = all_connectors(("plate_castor",))
CABLE_DUCTS = all_connectors(("cable_duct",))


class FitError(ValueError):
    """A fitting does not suit the profile (slot, thread or hole pattern)."""


def _spec(part_number, kinds):
    spec, cat = connector_spec(str(part_number), "bosch", kinds)
    return spec, cat


def _profile(profile):
    from .profile import as_profile

    return as_profile(profile)


@part(
    category="Panels/Slot strips",
    name="Slot strip",
    standard="Bosch MGE 14.0 p. 2-84 / 2-87 / 7-2 · item Line 8",
    description="Strip pressed into a slot, cut to length: cover profiles "
    "(Bosch, item Cover Profile 8 Al), panel mounting rim profiles and "
    "double-lip seals, Bosch rubber profile; TSlotNutSeat of its slot.",
    configurations={
        "Bosch cover profile 10": {"part_number": "3842523258", "length": 500},
        "Bosch mounting rim 8": {"part_number": "3842555274", "length": 500},
        "item cover profile 8": {"part_number": "0.0.452.03", "length": 500},
    },
)
class SlotStrip(Connector):
    """A strip in a slot along +X, x in [0, length]. Cross-sections (YZ):

    - cover: a cap over the opening (top flush with the face) and two
      barbed legs that snap under the lips;
    - rim / seal (panel holders): a U channel down the neck whose floor
      sits half the insertion allowance under the face, flanges on the face;
      ``panel_min`` / ``panel_max`` thickness, ``panel_depth`` = allowance / 2;
    - rubber: a half-round bumper on the face over a barbed foot.

    Estimated: the sections (the catalogs print the slot, the panel range,
    the allowance and, for item's cover profile, 9.7 x 4 mm).

    Args:
        part_number: "3842523256" / "3842548878" (Bosch cover 8), "3842523258"
            (cover 10), "3842555274" / "3842555276" (mounting rim 8 / 10),
            "3842537135" (rubber profile), "0.0.452.03" (item cover 8 Al),
            "0.0.495.06" (item double-lip seal 8).
        length: strip length, mm.
    """

    kind: ClassVar[str] = "strip"

    def __init__(
        self,
        part_number: OneOf[STRIPS] = "3842523258",
        length: Num(min=10, max=6000, step=1, unit="mm") = 500.0,
    ):
        if length <= 0:
            raise ValueError(f"strip length must be > 0, got {length}")
        spec, cat = _spec(part_number, ("_strip",))
        super().__init__(spec)
        s = cat.slot_series(spec.series)
        self.series, self.length = s, float(length)
        shape = spec.kind.split("_")[0]
        self.shape = shape
        n = s.opening / 2 - 0.1
        lip = s.lip
        d = self.d
        if shape == "cover":
            w = d.get("width", s.opening + 2.0)
            D = d.get("depth", lip + 1.0)
            t, b = 0.8, 0.6
            pts = [
                (-w / 2, 0.0),
                (w / 2, 0.0),
                (w / 2, -0.8),
                (n, -0.8),
                (n, -D + 1.0),
                (n + b, -D),
                (n - t, -D),
                (n - t, -1.6),
                (-n + t, -1.6),
                (-n + t, -D),
                (-n - b, -D),
                (-n, -D + 1.0),
                (-n, -0.8),
                (-w / 2, -0.8),
            ]
            self.depth = D
        elif shape in ("rim", "seal"):
            pmax, allow = d["panel_max"], d["allowance"]
            floor = -min(allow / 2 + 1.0, s.depth - 0.2)
            inner = (pmax if shape == "rim" else d["panel_min"]) / 2
            a = max(min(n, inner + 1.2), inner + 0.4)
            f = a + 1.5
            pts = [
                (-f, 1.0),
                (-inner, 1.0),
                (-inner, floor + 1.0),
                (inner, floor + 1.0),
                (inner, 1.0),
                (f, 1.0),
                (f, 0.0),
                (a, 0.0),
                (a, floor),
                (-a, floor),
                (-a, 0.0),
                (-f, 0.0),
            ]
            self.panel_range = (d["panel_min"], pmax)
            self.panel_depth = -(floor + 1.0)
            self.allowance = 2 * self.panel_depth
            self.depth = -floor
        elif shape == "rubber":
            R = s.pitch * 0.2
            arc = [
                (R * math.cos(a), R * math.sin(a))
                for a in [math.pi * i / 12 for i in range(13)]
            ]
            foot = [
                (-n, 0.0),
                (-n, -lip),
                (-n - 0.6, -lip - 1.0),
                (n + 0.6, -lip - 1.0),
                (n, -lip),
                (n, 0.0),
            ]
            pts = [(R, 0.0)] + arc[1:-1] + [(-R, 0.0)] + foot
            self.depth = lip + 1.0
        else:  # pragma: no cover - catalog rows only use the shapes above
            raise ValueError(f"unknown strip shape {shape!r}")
        self.section = pts
        self.prism((0, 0, 0), (0, 1, 0), (1, 0, 0), pts, 0.0, self.length)
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
        self.add_interface(TSlotNutSeat(slot=round(s.opening, 2)), "seat")
        self.paint(STRIP_COLORS[shape])

    def check_panel(self, thickness: float) -> None:
        """Raise ``FitError`` unless a panel ``thickness`` mm thick suits this
        panel holder (rim / seal strips only)."""
        lo, hi = getattr(self, "panel_range", (None, None))
        if lo is None:
            raise FitError(
                f"{self.part_number} is a {self.shape} strip, not a panel holder"
            )
        if not lo - 1e-9 <= thickness <= hi + 1e-9:
            raise FitError(
                f"{self.part_number} holds {lo:g}..{hi:g} mm panels, not {thickness:g} mm"
            )


@part(
    category="Doors/Handles",
    name="Bow-type handle",
    standard="Bosch Rexroth MGE 14.0 p. 8-23",
    description="Bosch bow-type handle 26x133x50 / 26x195x58 (PA): an arched "
    "grip with two screw feet; PlaneFace mount, ScrewHole per foot.",
)
class BowHandle(Connector):
    """Bow-type handle: arch in XZ (length along X, height +Z), ``width``
    across Y; two feet with d 6.4 holes ``centers`` apart, counterbored for
    the M6 socket head from the top; grip 9 mm thick (printed).

    Estimated: rounded top corners (radius 0.3 x height), foot length.

    Args:
        part_number: "3842554718" (26x133x50) or "3842554720" (26x195x58).
    """

    kind: ClassVar[str] = "handle"

    def __init__(self, part_number: OneOf[HANDLES] = "3842554718"):
        spec, _ = _spec(part_number, ("bow_handle",))
        super().__init__(spec)
        W, L, H, c, hole = (
            self.d[k] for k in ("width", "length", "height", "centers", "hole")
        )
        g = 9.0
        r = 0.3 * H
        outer = [(-L / 2, 0.0), (L / 2, 0.0)]
        for i in range(7):
            a = math.radians(90 * i / 6)
            outer.append((L / 2 - r + r * math.cos(a), H - r + r * math.sin(a)))
        for i in range(7):
            a = math.radians(90 + 90 * i / 6)
            outer.append((-L / 2 + r + r * math.cos(a), H - r + r * math.sin(a)))
        self.prism((0, 0, 0), (1, 0, 0), (0, -1, 0), outer, -W / 2, W / 2)
        foot = (L - c) / 2 + 8.0  # foot length from each end
        ri = max(r - g, 1.0)
        xi, zi = L / 2 - foot, H - g
        inner = [
            (-xi, -1.0),
            (xi, -1.0),
            (xi, zi - ri),
            (xi - ri, zi),
            (-xi + ri, zi),
            (-xi, zi - ri),
        ]
        self.prism(
            (0, 0, 0), (1, 0, 0), (0, -1, 0), inner, -W / 2 - 1, W / 2 + 1, cut=True
        )
        td = thread_data("M6")
        for i, x in enumerate((-c / 2, c / 2)):
            self.cylinder((x, 0, 0), (0, 0, 1), hole / 2, -1.0, H + 1.0, cut=True)
            self.cylinder(
                (x, 0, 0), (0, 0, 1), (td.cap_head + 1) / 2, 9.0, H + 1.0, cut=True
            )
            self.add_anchor(make_anchor(f"hole_{i}", (x, 0.0, 9.0)))
            self.add_interface(
                ScrewHole(size="M6", depth=9.0), f"hole_{i}", group="holes"
            )
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="handle_mount"), "mount")
        self.paint("#80868c")


@part(
    category="Doors/Catches",
    name="Magnet catch",
    standard="Bosch MGE 14.0 p. 9-6 · item Magnetic Catch 8",
    description="Magnet catch for doors and flaps: housing screwed to a slot "
    "with the magnet face up; PlaneFace mount, ScrewHole per hole.",
)
class MagnetCatch(Connector):
    """Housing ``length`` (X) x ``width`` (Y) x ``height`` (Z) on the profile
    face (z = 0), two screw holes ``centers`` apart (one for item's single
    screw when ``centers`` < the length / 2), a round magnet recessed 0.5 mm
    in the top face. ``holding_force`` in N.

    Estimated: per row (housing section; the drawings give the outer sizes).

    Args:
        part_number: "3842555568" (Bosch, 8 / 10 mm slot) or "0.0.196.48"
            (item Magnetic Catch 8).
    """

    kind: ClassVar[str] = "magnet_catch"

    def __init__(self, part_number: OneOf[MAGNET_CATCHES] = "3842555568"):
        spec, _ = _spec(part_number, ("magnet_catch",))
        super().__init__(spec)
        L, W, H, c, hole = (
            self.d[k] for k in ("length", "width", "height", "centers", "hole")
        )
        self.holding_force = self.d["force"]
        self.prism((0, 0, 0), (1, 0, 0), (0, 0, 1), rounded_rect(L, W, 2.0), 0.0, H)
        mag = W / 2 - 1.5
        self.cylinder((0, 0, H), (0, 0, 1), mag, -0.5, 1.0, cut=True)
        self.cylinder((0, 0, H - 0.5), (0, 0, -1), mag - 0.3, 0.0, 3.0)  # magnet disc
        xs = (-c / 2, c / 2)
        for i, x in enumerate(xs):
            self.cylinder((x, 0, 0), (0, 0, 1), hole / 2, -1.0, H + 1.0, cut=True)
            self.add_anchor(make_anchor(f"hole_{i}", (x, 0.0, H)))
            self.add_interface(
                ScrewHole(size=spec.thread, depth=H), f"hole_{i}", group="holes"
            )
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="catch_mount"), "mount")
        self.paint("#9aa0a6")


def thread_engagement(thread: str) -> float:
    """Spindle length screwed into a profile end / base plate: the printed
    minimum tapped depth (Bosch MGE p. 6-4: M8 >= 20, M12 >= 30), else 2 d."""
    return {"M8": 20.0, "M12": 30.0}.get(thread, 2.0 * thread_data(thread).major)


@part(
    category="Caps & feet/Feet",
    name="Leveling foot (vendor)",
    standard="Bosch MGE 14.0 p. 6-2 .. 6-5 · item Knuckle Foot D60 / D80",
    description="Vendor leveling foot by part number: tilting base plate on a "
    "threaded spindle into the profile's tapped core or a base plate; "
    "PlaneFace mount.",
    configurations={
        "Bosch D58 M12": {"part_number": "3842511893"},
        "Bosch modular D79 M12": {"part_number": "3842537222+3842538678"},
        "item Knuckle Foot D80 M16": {"part_number": "0.0.265.29"},
    },
)
class ModularFoot(Connector):
    """Leveling foot: crowned base plate (pad ``D``, ``base_height``) with a
    ball seat, spindle (thread ``M``, length ``L``) up +Z, a DIN 934 lock
    nut under the mount. Mount (z = 0) = the profile end / base plate face;
    the spindle reaches ``engagement`` into it (``thread_engagement``).
    ``height`` = floor to mount (capped by item's printed max. height).

    Estimated: base plate crown, ball and nut shapes (see the row).

    Args:
        part_number: "3842511893" (Bosch D58 M12), "3842537222+3842538677" /
            "+3842538678" (Bosch modular D59 / D79), "0.0.439.29" (item D60
            M10), "0.0.265.29" (item D80 M16).
    """

    kind: ClassVar[str] = "foot"

    def __init__(self, part_number: OneOf[FEET] = "3842537222+3842538678"):
        spec, _ = _spec(part_number, ("leveling_foot",))
        super().__init__(spec)
        d = self.d
        D, L, bh = d["pad"], d["length"], d["base_height"]
        self.thread = spec.thread
        td = thread_data(spec.thread)
        self.engagement = min(thread_engagement(spec.thread), L / 2)
        H = L - self.engagement + bh / 2
        if "max_height" in d:
            H = min(H, d["max_height"])
            self.engagement = L - H + bh / 2
        self.height = H
        r = D / 2
        self.lathe(
            [
                (0.0, -H),
                (r, -H),
                (r, -H + 0.3 * bh),
                (0.55 * r, -H + bh),
                (0.0, -H + bh),
            ]
        )
        ball = 0.9 * td.major
        self.lathe(
            [
                (0.0, -H + bh - ball * 0.3),
                (ball / 2, -H + bh + ball * 0.2),
                (0.0, -H + bh + ball * 0.7),
            ]
        )
        self.cylinder((0, 0, 0), (0, 0, 1), td.major / 2, -H + bh, self.engagement)
        af = d.get("nut", 1.5 * td.major)
        rn = af / math.sqrt(3)
        hexa = [
            (rn * math.cos(math.radians(60 * i)), rn * math.sin(math.radians(60 * i)))
            for i in range(6)
        ]
        self.prism((0, 0, 0), (1, 0, 0), (0, 0, 1), hexa, -0.8 * td.major, 0.0)
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0)))
        self.add_anchor(make_anchor("floor", (0.0, 0.0, -H), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="foot_mount"), "mount")
        self.paint(FOOT_COLOR)

    def fit_problems(self, profile) -> list[str]:
        """Problems screwing this foot into ``profile``'s end (its series'
        core tap) — empty when the threads match."""
        prof = _profile(profile)
        tap = prof.series.thread
        if tap != self.thread:
            return [
                f"foot {self.part_number} has an {self.thread} spindle; "
                f"{prof.part_number}'s end is tapped {tap} (use a base plate)"
            ]
        return []


@part(
    category="Caps & feet/Base plates",
    name="Base plate for feet",
    standard="item Base Plate 8 80x40, M16",
    description="item Base Plate 8 80x40 M16: screwed to a profile end with two "
    "M8 screws on the Line 8 cells, takes an M16 foot or castor.",
)
class FootBase(Connector):
    """Die-cast base plate (``length`` x ``width`` x ``thickness``, corner
    radius 4) on a profile end: top face z = 0 (``mount``), the plate below;
    two counterbored holes ``pitch`` apart (screws up into the profile's core
    bores), tapped ``thread`` centre hole underneath (``foot``).

    Estimated: corner radius, counterbore depth.

    Args:
        part_number: "0.0.406.33" (80x40, M16).
    """

    kind: ClassVar[str] = "foot_base"

    def __init__(self, part_number: OneOf[FOOT_BASES] = "0.0.406.33"):
        spec, _ = _spec(part_number, ("foot_base",))
        super().__init__(spec)
        L, W, T, p = (self.d[k] for k in ("length", "width", "thickness", "pitch"))
        self.thread = spec.thread
        self.prism((0, 0, 0), (1, 0, 0), (0, 0, 1), rounded_rect(L, W, 4.0), -T, 0.0)
        td = thread_data(spec.thread)
        self.cylinder((0, 0, -T), (0, 0, 1), td.tap_drill / 2, -1.0, T + 1.0, cut=True)
        for x in (-p / 2, p / 2):
            self.cylinder(
                (x, 0, -T), (0, 0, 1), self.d["hole"] / 2, -1.0, T + 1.0, cut=True
            )
            self.cylinder(
                (x, 0, -T), (0, 0, 1), self.d["counterbore"] / 2, -1.0, 8.5, cut=True
            )
        self.pitch = p
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0)))
        self.add_interface(PlaneFace(name="foot_mount"), "mount")
        self.add_anchor(make_anchor("foot", (0.0, 0.0, -T)))
        self.paint(FOOT_COLOR)

    def fit_problems(self, profile) -> list[str]:
        """The screw holes must land on two cells' core bores of ``profile``."""
        prof = _profile(profile)
        P = prof.series.pitch
        span = max(prof.spec.width, prof.spec.height)
        if abs(self.pitch - P) > 1e-6 or span + 1e-6 < 2 * P:
            return [
                f"base plate {self.part_number} needs two {self.pitch:g} mm-pitch cells; "
                f"{prof.part_number} is {prof.spec.width:g} x {prof.spec.height:g} "
                f"({prof.series.series} series, pitch {P:g})"
            ]
        return []


@part(
    category="Caps & feet/Floor fixing",
    name="Floor base plate",
    standard="Bosch Rexroth MGE 14.0 p. 6-8",
    description="Bosch steel base plate 40x40 / 45x45 for anchoring a column to "
    "the floor: 110 x 110 plate with four d 13 holes, an upright bolted to the "
    "column's slot (T-bolt M8x20).",
)
class FloorBase(Connector):
    """Floor plate z in [0, t] centred on the column (the profile stands on
    it at the origin), four floor-dowel holes on ``pitch``; an upright
    ``upright`` high on the column's +X side with a vertical slot for the
    T-bolt. Anchors: ``column`` (top of the plate, PlaneFace), ``floor``,
    ``upright`` (inner face of the upright, PlaneFace, planar on a TSlot).

    Estimated: slot length (z 20 .. 55) and the column centred on the plate
    (35 + 40 + 35 = 110 / 32.5 + 45 + 32.5 = 110 printed).

    Args:
        part_number: "3842542667" (40x40) or "3842536581" (45x45).
    """

    kind: ClassVar[str] = "floor_base"

    def __init__(self, part_number: OneOf[FLOOR_BASES] = "3842536581"):
        spec, cat = _spec(part_number, ("floor_base",))
        super().__init__(spec)
        P, t, p, hole, Hu, Wu, sw, sq = (
            self.d[k]
            for k in (
                "plate",
                "thickness",
                "pitch",
                "hole",
                "upright",
                "upright_width",
                "slot_width",
                "square",
            )
        )
        self.series = cat.slot_series(spec.series)
        self.box(-P / 2, P / 2, -P / 2, P / 2, 0.0, t)
        for x in (-p / 2, p / 2):
            for y in (-p / 2, p / 2):
                self.cylinder((x, y, 0), (0, 0, 1), hole / 2, -1.0, t + 1.0, cut=True)
        x0 = sq / 2
        self.box(x0, x0 + t, -Wu / 2, Wu / 2, t, Hu)
        # vertical slot for the T-bolt (on the column's slot line, y = 0)
        z0, z1 = 20.0, 55.0
        slot = rounded_rect(z1 - z0, sw, sw / 2 - 0.01)
        self.prism(
            (x0 - 1, 0, (z0 + z1) / 2), (0, 0, 1), (1, 0, 0), slot, 0.0, t + 2, cut=True
        )
        self.square = sq
        self.add_anchor(make_anchor("column", (0.0, 0.0, t)))
        self.add_interface(PlaneFace(name="column_foot"), "column")
        self.add_anchor(make_anchor("floor", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_anchor(
            make_anchor(
                "upright", (x0, 0.0, (z0 + z1) / 2), z_axis=(-1, 0, 0), x_axis=(0, 0, 1)
            )
        )
        self.add_interface(PlaneFace(name="base_upright"), "upright")
        self.paint("#b5bbc2")

    def fit_problems(self, profile) -> list[str]:
        prof = _profile(profile)
        if (
            abs(prof.spec.width - self.square) > 1e-6
            or abs(prof.series.opening - 10.0) > 0.01
        ):
            return [
                f"base plate {self.part_number} is for a {self.square:g} mm column with a "
                f"10 mm slot; {prof.part_number} is {prof.spec.width:g} mm, "
                f"{prof.series.opening:g} mm slot"
            ]
        return []


@part(
    category="Caps & feet/Casters",
    name="Castor with mounting plate",
    standard="Bosch MGE 14.0 p. 6-24 · item Castors D75 / D100",
    description="Castor by part number with an integrated mounting plate: "
    "swivel (with brake) or fixed, plate holes on the slot lines; PlaneFace "
    "mount on the plate.",
    configurations={
        "Bosch D100 swivel": {"part_number": "3842259790"},
        "item D100 swivel 140x110": {"part_number": "0.0.667.18"},
        "item D75 fixed": {"part_number": "0.0.420.12"},
    },
)
class PlateCastor(Connector):
    """Mounting plate z in [-t, 0] (``plate_x`` x ``plate_y``, holes on
    ``pitch_x`` x ``pitch_y`` or one centre hole), the swivel housing / fork
    below, the wheel (``wheel`` diameter, ``tyre`` wide) touching the floor
    at z = -``height``, trailing ``offset`` along X for swivel castors. The
    item D75 fixed castor carries an anti-torsion key into the slot
    (``TSlotNutSeat`` on ``seat``).

    Estimated: per row (fork and housing shapes).

    Args:
        part_number: "3842259790" / "3842259791" (Bosch castor D100 / D125
            with lock), "3842259792" (trestle roller), "0.0.667.18" /
            "0.0.667.20" (item D100 140x110 swivel / fixed), "0.0.420.12"
            (item D75 fixed).
    """

    kind: ClassVar[str] = "caster"

    def __init__(self, part_number: OneOf[PLATE_CASTORS] = "0.0.667.18"):
        spec, cat = _spec(part_number, ("plate_castor",))
        super().__init__(spec)
        d = self.d
        self.series = cat.slot_series(spec.series)
        D, H, off, b = d["wheel"], d["height"], d["offset"], d["tyre"]
        px, py, t = d["plate_x"], d["plate_y"], d["plate_t"]
        self.height = H
        self.swivel = bool(d["swivel"])
        self.box(-px / 2, px / 2, -py / 2, py / 2, -t, 0.0)
        holes = (
            [
                (sx * d["pitch_x"] / 2, sy * d["pitch_y"] / 2)
                for sx in (-1, 1)
                for sy in (-1, 1)
            ]
            if d["pitch_x"] > 0
            else [(0.0, 0.0)]
        )
        self.holes = holes
        for i, (x, y) in enumerate(holes):
            self.cylinder((x, y, -t), (0, 0, 1), d["hole"] / 2, -1.0, t + 1.0, cut=True)
        axle_z = -H + D / 2
        top = -t
        if self.swivel:
            hr = min(px, py) * 0.3
            self.cylinder((0, 0, top), (0, 0, -1), hr, 0.0, 8.0)  # swivel race
            top -= 8.0
        fw = b + 8.0  # fork span
        for side in (-1, 1):
            y0, y1 = sorted((side * fw / 2, side * (fw / 2 - 3.0)))
            self.box(off - D * 0.2, off + D * 0.2, y0, y1, axle_z, top)
        self.box(
            off - D * 0.2 if self.swivel else -D * 0.2,
            D * 0.2 + max(off, 0),
            -fw / 2,
            fw / 2,
            top - 3.0,
            top,
        )
        self.cylinder((off, -b / 2, axle_z), (0, 1, 0), D / 2, 0.0, b)  # wheel
        self.cylinder((off, -fw / 2, axle_z), (0, 1, 0), D * 0.08, 0.0, fw)  # axle
        if "key" in d:
            k = d["key"]
            self.box(
                -px / 2 + 2, px / 2 - 2, -k / 2, k / 2, 0.0, min(self.series.lip, 4.0)
            )
            self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
            self.add_interface(TSlotNutSeat(slot=round(self.series.opening, 2)), "seat")
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0)))
        self.add_anchor(make_anchor("floor", (off, 0.0, -H), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="castor_plate"), "mount")
        self.paint(CASTOR_COLOR)

    def fit_problems(self, profile) -> list[str]:
        """Problems mounting this castor on ``profile``: a keyed plate's key
        must suit the slot (plates with four holes are screwed to the frame
        with the vendor's fastening set; their pattern is not checked)."""
        prof = _profile(profile)
        out = []
        if "key" in self.d and abs(prof.series.opening - self.series.opening) > 0.01:
            out.append(
                f"castor {self.part_number}'s key is for a {self.series.opening:g} mm slot"
            )
        return out


@part(
    category="Cable management/Cable ducts",
    name="Cable duct",
    standard="Bosch MGE 14.0 p. 11-2 · item Conduit Profile U 40x40 E",
    description="Cable duct cut to length: Bosch PVC duct clipped into a 10 mm "
    "slot (TSlotNutSeat), item aluminium U conduit with lid (PlaneFace).",
    configurations={
        "Bosch 40x40": {"part_number": "3842532363", "length": 1000},
        "item U 40x40 E": {"part_number": "0.0.452.20", "length": 1000},
    },
)
class CableDuct(Connector):
    """A hollow duct along +X, x in [0, length]: Bosch — closed rectangle
    ``width`` x ``height`` with the printed inner size, a barbed clip foot
    into the slot (origin on the slot opening, the duct on z >= 0); item —
    U conduit (``width`` x ``height``, ``wall``) plus the lid profile on top
    (origin under the conduit's floor, ``mount``).

    ``cable_area`` = free inner cross-section, mm².

    Args:
        part_number: "3842532363" (Bosch 40x40), "3842523014" (45x45),
            "0.0.452.20" (item U 40x40 E + lid D40 E).
        length: duct length, mm.
    """

    kind: ClassVar[str] = "cable_duct"

    def __init__(
        self,
        part_number: OneOf[CABLE_DUCTS] = "3842532363",
        length: Num(min=10, max=6000, step=1, unit="mm") = 1000.0,
    ):
        if length <= 0:
            raise ValueError(f"duct length must be > 0, got {length}")
        spec, cat = _spec(part_number, ("cable_duct",))
        super().__init__(spec)
        d = self.d
        self.length = float(length)
        W, H = d["width"], d["height"]
        ax = ((0, 0, 0), (0, 1, 0), (1, 0, 0))
        if "inner_width" in d:  # Bosch PVC duct, clipped in the slot
            s = cat.slot_series(spec.series)
            w, h = d["inner_width"], d["inner_height"]
            tw, tb = (W - w) / 2, (H - h) / 2
            self.prism(
                *ax,
                [(-W / 2, 0.0), (W / 2, 0.0), (W / 2, H), (-W / 2, H)],
                0.0,
                self.length,
            )
            self.prism(
                *ax,
                [(-w / 2, tb), (w / 2, tb), (w / 2, tb + h), (-w / 2, tb + h)],
                -1.0,
                self.length + 1.0,
                cut=True,
            )
            n = s.opening / 2 - 0.2
            clip = [
                (-n, 0.0),
                (-n, -s.lip),
                (-n - 0.8, -s.lip - 1.0),
                (n + 0.8, -s.lip - 1.0),
                (n, -s.lip),
                (n, 0.0),
            ]
            self.prism(*ax, clip, 0.0, self.length)
            self.cable_area = w * h
            self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
            self.add_interface(TSlotNutSeat(slot=round(s.opening, 2)), "seat")
            self.walls = (tw, tb)
        else:  # item U conduit + lid on top
            t, lid = d["wall"], d["lid"]
            u = [
                (-W / 2, 0.0),
                (W / 2, 0.0),
                (W / 2, H),
                (W / 2 - t, H),
                (W / 2 - t, t),
                (-W / 2 + t, t),
                (-W / 2 + t, H),
                (-W / 2, H),
            ]
            self.prism(*ax, u, 0.0, self.length)
            # lid: flat plate on top with two short flanges hanging into the U
            lid_pts = [
                (-W / 2, H + lid - t),
                (W / 2, H + lid - t),
                (W / 2, H + lid),
                (-W / 2, H + lid),
            ]
            self.prism(*ax, lid_pts, 0.0, self.length)
            for sx in (-1, 1):
                x0, x1 = sorted((sx * (W / 2 - t - 0.2), sx * (W / 2 - 2 * t - 0.2)))
                self.prism(
                    *ax,
                    [
                        (x0, H - 3.0),
                        (x1, H - 3.0),
                        (x1, H + lid - t),
                        (x0, H + lid - t),
                    ],
                    0.0,
                    self.length,
                )
            self.cable_area = (W - 2 * t) * (H + lid - 2 * t)
            self.walls = (t, t)
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="duct_mount"), "mount")
        self.paint(DUCT_COLOR if "inner_width" in d else "#b9bec4")


__all__ = [
    "BowHandle",
    "CableDuct",
    "FitError",
    "FloorBase",
    "FootBase",
    "MagnetCatch",
    "ModularFoot",
    "PlateCastor",
    "SlotStrip",
    "thread_engagement",
]
