"""Connector Parts drawn from catalog rows: T-nuts, button-head screws,
anchor fasteners, inside-corner and gusseted brackets, joining plates and
end caps. Each carries its ``part_number``, ``kind`` and catalog ``spec``
(for the BOM) and anchors that mate onto the extrusion's slot anchors.

Local frames (mm):

- ``TNut``: origin at the slot opening on the extrusion face, +Z outward
  (the slot anchor's frame), +X along the slot; the body sits under the
  lips. Anchor ``seat`` = that frame — place a nut by putting ``seat`` on a
  slot anchor.
- ``Screw``: origin at the head's underside on the axis, +Z out of the
  clamped plate (head side), shank along -Z. Anchor ``seat``.
- ``CornerBracket``: origin at the bracket's outer corner; leg A on the
  through member's face along +X (plate z in [0, t]); leg B on the butting
  member's face along +Z (plate x in [0, t]); +Y across. Anchors
  ``face_a`` / ``face_b`` and ``hole_a_N`` / ``hole_b_N``.
- ``AnchorFastener``: origin on the butting member's axis at its end face,
  +X into the butting member, +Z towards its counterbored face.
- ``EndCap``: origin at the end-face centre, +X outward, profile u / v along
  +Y / +Z.
- Joining plates: lying in XY on z in [0, t], holes on the slot lines.
"""

from __future__ import annotations

from typing import ClassVar, Sequence

import numpy as np
from cadbuildr.foundation import (
    BoolParameter,
    Circle,
    Extrusion,
    Frame,
    Part,
    Plane,
    Point,
    Rectangle,
    Sketch,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.math_utils import rotation_matrix_to_quaternion

from .catalog import ConnectorSpec, SlotSeries

ZINC_BLACK = "#2b2e33"
BRACKET_COLOR = "#aeb4bb"
CAP_COLOR = "#1d1f22"

# T-nut / thread major diameters (mm) for the threads in the catalog.
THREAD_DIAMETER = {
    "1/4-20": 6.35,
    "5/16-18": 7.9375,
    "10-32": 4.826,
    "M5": 5.0,
    "M6": 6.0,
    "M8": 8.0,
}


def _unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


class _Solid(Part):
    """Part with small helpers to draw boxes / cylinders / prisms in its
    own coordinates."""

    def _plane(self, origin, x, z) -> Plane:
        x, z = _unit(x), _unit(z)
        y = np.cross(z, x)
        rot = np.array([x, y, z]).T
        self.n_planes = getattr(self, "n_planes", 0) + 1
        frame = Frame(
            top_frame=self.frame,
            name=StringParameter(value=f"p{self.n_planes}"),
            display=BoolParameter(value=False),
            position=[float(c) for c in origin],
            quaternion=[float(c) for c in rotation_matrix_to_quaternion(rot)],
        )
        return Plane(
            frame=frame,
            name=StringParameter(value=f"p{self.n_planes}"),
            display=BoolParameter(value=False),
        )

    def box(self, x0, x1, y0, y1, z0, z1, cut=False) -> None:
        sk = Sketch(self.xy())
        rect = Rectangle.from_center_and_sides(
            Point(sk, (x0 + x1) / 2, (y0 + y1) / 2), x1 - x0, y1 - y0
        )
        self.add_operation(Extrusion(rect, z1, start=z0, cut=cut))

    def cylinder(self, center, axis, radius, h0, h1, cut=False) -> None:
        """Cylinder of ``radius`` along ``axis`` from ``h0`` to ``h1``
        measured from ``center``."""
        axis = _unit(axis)
        trial = (
            np.array([1.0, 0.0, 0.0])
            if abs(axis[0]) < 0.9
            else np.array([0.0, 1.0, 0.0])
        )
        x = trial - axis * float(np.dot(trial, axis))
        sk = Sketch(self._plane(center, x, axis))
        self.add_operation(
            Extrusion(Circle(Point(sk, 0.0, 0.0), radius), h1, start=h0, cut=cut)
        )

    def prism(self, origin, x, z, pts: Sequence[tuple[float, float]], h0, h1) -> None:
        sk = Sketch(self._plane(origin, x, z))
        pencil = sk.pencil
        pencil.move_to(*pts[0])
        for p in pts[1:]:
            pencil.line_to(*p)
        self.add_operation(Extrusion(pencil.close(), h1, start=h0))


class Connector(_Solid):
    """Base: a catalog connector Part."""

    kind: ClassVar[str] = "connector"

    def __init__(self, spec: ConnectorSpec, name: str | None = None):
        super().__init__()
        self.spec = spec
        self.part_number = spec.part_number
        self.description = spec.description
        self.name = StringParameter(value=name or f"{spec.kind}_{spec.part_number}")

    @property
    def d(self):
        return self.spec.dims


def thread_diameter(thread: str | None) -> float:
    if thread not in THREAD_DIAMETER:
        raise ValueError(f"unknown thread {thread!r}")
    return THREAD_DIAMETER[thread]


class TNut(Connector):
    """Economy / standard / roll-in / drop-in T-nut sitting under the lips
    of a ``series`` slot."""

    kind: ClassVar[str] = "tnut"

    def __init__(
        self, spec: ConnectorSpec, series: SlotSeries, name: str | None = None
    ):
        super().__init__(spec, name)
        L, W, T = self.d["length"], self.d["width"], self.d["thickness"]
        lip = series.lip
        self.box(-L / 2, L / 2, -W / 2, W / 2, -lip - T, -lip)
        self.cylinder(
            (0, 0, 0),
            (0, 0, 1),
            thread_diameter(spec.thread) / 2,
            -lip - T - 1,
            -lip + 1,
            cut=True,
        )
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
        self.paint(ZINC_BLACK)


class Screw(Connector):
    """Button head socket cap screw."""

    kind: ClassVar[str] = "screw"

    def __init__(self, spec: ConnectorSpec, name: str | None = None):
        super().__init__(spec, name)
        hd, hh, L, dia = (
            self.d[k] for k in ("head_diameter", "head_height", "length", "diameter")
        )
        self.cylinder((0, 0, 0), (0, 0, 1), hd / 2, 0.0, hh)
        self.cylinder((0, 0, 0), (0, 0, 1), dia / 2 * 0.98, -L, 0.0)
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
        self.paint(ZINC_BLACK)


class CornerBracket(Connector):
    """Inside corner bracket (``gusset=True``: gusseted, two side webs)."""

    kind: ClassVar[str] = "bracket"

    def __init__(
        self, spec: ConnectorSpec, gusset: bool = False, name: str | None = None
    ):
        super().__init__(spec, name)
        leg, W, t, hole = (self.d[k] for k in ("leg", "width", "thickness", "hole"))
        self.box(0.0, leg, -W / 2, W / 2, 0.0, t)  # leg A
        self.box(0.0, t, -W / 2, W / 2, t, leg)  # leg B
        self.holes = tuple(self.d["holes"])
        for i, h in enumerate(self.holes):
            self.cylinder((h, 0, 0), (0, 0, 1), hole / 2, -1.0, t + 1.0, cut=True)
            self.cylinder((0, 0, h), (1, 0, 0), hole / 2, -1.0, t + 1.0, cut=True)
            self.add_anchor(make_anchor(f"hole_a_{i}", (h, 0.0, t)))
            self.add_anchor(
                make_anchor(
                    f"hole_b_{i}", (t, 0.0, h), z_axis=(1, 0, 0), x_axis=(0, 0, 1)
                )
            )
        if gusset:
            web = 0.8 * leg
            for side in (-1, 1):
                y0 = side * (W / 2 - t / 2)
                self.prism(
                    (0, y0, 0),
                    (1, 0, 0),
                    (0, -1, 0),
                    [(t, t), (web, t), (t, web)],
                    -t / 2,
                    t / 2,
                )
        self.add_anchor(make_anchor("face_a", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_anchor(make_anchor("face_b", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.paint(BRACKET_COLOR)


class AnchorFastener(Connector):
    """Anchor fastener assembly: the cam in the butting member's counterbore,
    the screw along that member's slot and out of its end, the slide-in
    T-nut in the through member's slot. ``screw_offset``: the screw line's
    distance from the butting member's axis (towards +Z); ``lip``: the
    through member's slot lip."""

    kind: ClassVar[str] = "anchor"

    def __init__(
        self,
        spec: ConnectorSpec,
        face: float,
        screw_offset: float,
        lip: float,
        name: str | None = None,
    ):
        super().__init__(spec, name)
        d = self.d
        a = d["from_end"]
        cam_r = d["cam_diameter"] / 2 * 0.96
        self.cylinder((a, 0, face), (0, 0, -1), cam_r, 0.0, d["cam_height"])
        nut_t, nut_l, nut_w = d["nut_thickness"], d["nut_length"], d["nut_width"]
        tip = -(lip + nut_t)
        self.cylinder(
            (tip, 0, screw_offset), (1, 0, 0), d["screw_diameter"] / 2, 0.0, a - tip
        )
        self.box(
            tip,
            -lip,
            -nut_w / 2,
            nut_w / 2,
            screw_offset - nut_l / 2,
            screw_offset + nut_l / 2,
        )
        self.screw_offset = screw_offset
        self.add_anchor(make_anchor("end", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.add_anchor(
            make_anchor(
                "nut", (0.0, 0.0, screw_offset), z_axis=(1, 0, 0), x_axis=(0, 0, 1)
            )
        )
        self.paint(ZINC_BLACK)


class EndCap(Connector):
    """Push-in end cap covering the profile's end face."""

    kind: ClassVar[str] = "end_cap"

    def __init__(self, spec: ConnectorSpec, name: str | None = None):
        super().__init__(spec, name)
        W, H, t = self.d["width"], self.d["height"], self.d["thickness"]
        sk = Sketch(self.yz())
        rect = Rectangle.from_center_and_sides(Point(sk, 0.0, 0.0), W, H)
        self.add_operation(Extrusion(rect, t))
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.paint(CAP_COLOR)


class JoiningPlate(Connector):
    """Straight strip, 90 degree "L" or "T" joining plate, in XY with the
    plate on z in [0, t]; holes on a ``pitch`` grid along each arm's
    centre line (the slot lines). Origin: the strip's first end / the L's
    outer corner / the T's crossing."""

    kind: ClassVar[str] = "plate"

    def __init__(self, spec: ConnectorSpec, name: str | None = None):
        super().__init__(spec, name)
        L, W, t, hole, p = (
            self.d[k] for k in ("length", "width", "thickness", "hole", "pitch")
        )
        shape = spec.kind
        holes: list[tuple[float, float]] = []
        if shape == "straight_plate":
            self.box(0.0, L, -W / 2, W / 2, 0.0, t)
            n = int(round(L / p))
            holes = [(p * (i + 0.5), 0.0) for i in range(n)]
        elif shape == "l_plate":
            self.box(0.0, L, 0.0, W, 0.0, t)
            self.box(0.0, W, W, L, 0.0, t)
            n = int(round(L / p))
            holes = [(p * (i + 0.5), W / 2) for i in range(n)]
            holes += [(W / 2, p * (i + 0.5)) for i in range(1, n)]
        elif shape == "t_plate":
            self.box(-L / 2, L / 2, -W / 2, W / 2, 0.0, t)
            self.box(-W / 2, W / 2, W / 2, L - W / 2, 0.0, t)
            n = int(round(L / p))
            holes = [(p * (i + 0.5) - L / 2, 0.0) for i in range(n)]
            holes += [(0.0, p * i) for i in range(1, int(round((L - W / 2) / p)) + 0)]
        else:
            raise ValueError(f"{spec.part_number} is not a joining plate ({shape})")
        self.hole_positions = holes
        for i, (x, y) in enumerate(holes):
            self.cylinder((x, y, 0), (0, 0, 1), hole / 2, -1.0, t + 1.0, cut=True)
            self.add_anchor(make_anchor(f"hole_{i}", (x, y, t)))
        self.add_anchor(make_anchor("face", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.paint(BRACKET_COLOR)


def nut_fits(nut: ConnectorSpec, series: SlotSeries) -> list[str]:
    """Problems with a T-nut in a slot (empty when it fits)."""
    problems = []
    W, T = nut.dims["width"], nut.dims["thickness"]
    chamber = series.depth - series.lip
    if W > series.undercut + 1e-6:
        problems.append(
            f"T-nut {nut.part_number} is {W:.2f} mm wide; the {series.series}-series "
            f"slot undercut is {series.undercut:.2f} mm"
        )
    if T > chamber + 1e-6:
        problems.append(
            f"T-nut {nut.part_number} is {T:.2f} mm thick; the {series.series}-series "
            f"slot chamber is {chamber:.2f} mm deep"
        )
    else:
        # nut edges are chamfered: check the tapered chamber at mid-thickness
        frac = T / 2 / chamber
        width_at = series.undercut - (series.undercut - series.bottom) * frac
        if W > width_at + 1e-6:
            problems.append(
                f"T-nut {nut.part_number} ({W:.2f} mm) does not clear the tapered "
                f"chamber ({width_at:.2f} mm at its mid-thickness)"
            )
    return problems


def screw_fits(screw_diameter: float, series: SlotSeries) -> list[str]:
    if screw_diameter > series.opening + 1e-6:
        return [
            f"a {screw_diameter:.2f} mm screw does not pass the {series.series}-series "
            f"slot opening ({series.opening:.2f} mm)"
        ]
    return []


__all__ = [
    "AnchorFastener",
    "Connector",
    "CornerBracket",
    "EndCap",
    "JoiningPlate",
    "Screw",
    "TNut",
    "nut_fits",
    "screw_fits",
    "thread_diameter",
]
