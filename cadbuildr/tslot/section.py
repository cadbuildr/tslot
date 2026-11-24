"""T-slot cross-section geometry from catalog data — pure maths, no kernel.

One parametric builder for every profile: the outline is the ``width`` x
``height`` rectangle (corners rounded with the series' corner radius) with
one T-slot per cell on each face; every cell has a centre bore; between two
neighbouring cells sits an internal cavity (two slot chambers back to back,
the way multi-cell profiles are hollowed) whose width is solved so the
section area equals the catalog area — capped so a wall of at least
``MIN_WALL`` stays between it and the face slots.

Coordinates: ``u`` across (the profile width), ``v`` up (height), origin at
the bounding-box centre, millimetres.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property

from .catalog import ProfileSpec, SlotSeries

Pt = tuple[float, float]

# Segments approximating each rounded outer corner (a quarter circle).
CORNER_SEGMENTS = 3
# Thinnest wall kept between an internal cavity and a slot chamber / face,
# as a fraction of the series' lip thickness.
MIN_WALL_LIP_FRACTION = 0.5


def polygon_area(pts: list[Pt]) -> float:
    s = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s += x0 * y1 - x1 * y0
    return s / 2.0


@dataclass(frozen=True)
class Slot:
    """One T-slot: its face (``top``/``bottom``/``left``/``right``), index
    along the face, centre on the face (u, v) and outward normal."""

    face: str
    index: int
    center: Pt
    normal: Pt

    @property
    def name(self) -> str:
        return f"slot_{self.face}_{self.index}"


FACES = ("bottom", "right", "top", "left")
_NORMALS: dict[str, Pt] = {
    "bottom": (0.0, -1.0),
    "right": (1.0, 0.0),
    "top": (0.0, 1.0),
    "left": (-1.0, 0.0),
}


class TSlotSection:
    """The cross-section of ``profile`` in ``series``."""

    def __init__(self, profile: ProfileSpec, series: SlotSeries):
        self.profile = profile
        self.series = series
        p = series.pitch
        self.nu = round(profile.width / p)
        self.nv = round(profile.height / p)
        if (
            self.nu < 1
            or self.nv < 1
            or abs(self.nu * p - profile.width) > 1e-6
            or (abs(self.nv * p - profile.height) > 1e-6)
        ):
            raise ValueError(
                f"{profile.part_number}: {profile.width:g} x {profile.height:g} mm is "
                f"not a whole number of {series.series}-series cells ({p:g} mm)"
            )
        self.width = profile.width
        self.height = profile.height

    # ------------------------------------------------------------- layout
    def cell_centers(self) -> list[Pt]:
        p = self.series.pitch
        return [
            (-self.width / 2 + p * (i + 0.5), -self.height / 2 + p * (j + 0.5))
            for j in range(self.nv)
            for i in range(self.nu)
        ]

    def slots(self) -> list[Slot]:
        p = self.series.pitch
        us = [-self.width / 2 + p * (i + 0.5) for i in range(self.nu)]
        vs = [-self.height / 2 + p * (j + 0.5) for j in range(self.nv)]
        out = []
        for i, u in enumerate(us):
            out.append(Slot("top", i, (u, self.height / 2), _NORMALS["top"]))
            out.append(Slot("bottom", i, (u, -self.height / 2), _NORMALS["bottom"]))
        for j, v in enumerate(vs):
            out.append(Slot("right", j, (self.width / 2, v), _NORMALS["right"]))
            out.append(Slot("left", j, (-self.width / 2, v), _NORMALS["left"]))
        return out

    def slot(self, name: str) -> Slot:
        for s in self.slots():
            if s.name == name:
                return s
        raise ValueError(
            f"{self.profile.part_number} has no slot {name!r}; "
            f"slots: {', '.join(s.name for s in self.slots())}"
        )

    # ------------------------------------------------------------ outline
    def _slot_profile(self) -> list[Pt]:
        """The slot dip as (t across the slot, n depth from the face)
        points, from the left lip edge to the right one."""
        s = self.series
        o, w, b = s.opening / 2, s.undercut / 2, s.bottom / 2
        return [
            (-o, 0.0),
            (-o, s.lip),
            (-w, s.lip),
            (-b, s.depth),
            (b, s.depth),
            (w, s.lip),
            (o, s.lip),
            (o, 0.0),
        ]

    @cached_property
    def outline(self) -> list[Pt]:
        """Outer outline, counter-clockwise, slots included."""
        W, H = self.width / 2, self.height / 2
        r = self.series.corner_radius
        p = self.series.pitch
        dip = self._slot_profile()

        def corner(cx: float, cy: float, a0: float) -> list[Pt]:
            if r <= 0:
                return [(cx, cy)]
            # arc centre inset by r, from angle a0 for 90 degrees
            ox = cx - math.copysign(r, cx)
            oy = cy - math.copysign(r, cy)
            return [
                (
                    ox + r * math.cos(a0 + k * math.pi / 2 / CORNER_SEGMENTS),
                    oy + r * math.sin(a0 + k * math.pi / 2 / CORNER_SEGMENTS),
                )
                for k in range(CORNER_SEGMENTS + 1)
            ]

        pts: list[Pt] = []
        # bottom face, left to right (normal -v, inwards +v)
        pts += corner(-W, -H, math.pi)
        for i in range(self.nu):
            c = -W + p * (i + 0.5)
            pts += [(c + t, -H + n) for t, n in dip]
        pts += corner(W, -H, 1.5 * math.pi)
        for j in range(self.nv):
            c = -H + p * (j + 0.5)
            pts += [(W - n, c + t) for t, n in dip]
        pts += corner(W, H, 0.0)
        for i in reversed(range(self.nu)):
            c = -W + p * (i + 0.5)
            pts += [(c - t, H - n) for t, n in dip]
        pts += corner(-W, H, 0.5 * math.pi)
        for j in reversed(range(self.nv)):
            c = -H + p * (j + 0.5)
            pts += [(-W + n, c - t) for t, n in dip]
        return pts

    # ------------------------------------------------------- holes inside
    @property
    def bore_radius(self) -> float:
        return self.series.bore / 2

    def _cavity_sites(self) -> list[tuple[Pt, str]]:
        """Internal cavities: one per pair of neighbouring cells, centred on
        their shared boundary; ``"u"`` = the cavity's depth runs along u
        (cells side by side in u), ``"v"`` = along v."""
        p = self.series.pitch
        sites = []
        for j in range(self.nv):
            for i in range(self.nu - 1):
                sites.append(
                    (
                        (
                            -self.width / 2 + p * (i + 1),
                            -self.height / 2 + p * (j + 0.5),
                        ),
                        "u",
                    )
                )
        for i in range(self.nu):
            for j in range(self.nv - 1):
                sites.append(
                    (
                        (
                            -self.width / 2 + p * (i + 0.5),
                            -self.height / 2 + p * (j + 1),
                        ),
                        "v",
                    )
                )
        return sites

    def _cavity_points(self, center: Pt, along: str, top: float) -> list[Pt]:
        """Two slot chambers back to back: ``top`` wide on the cell boundary,
        tapering to the slot ``bottom`` width at the slot depth into each
        cell."""
        s = self.series
        d, b, t = s.depth, s.bottom / 2, top / 2
        local = [(-d, -b), (0.0, -t), (d, -b), (d, b), (0.0, t), (-d, b)]
        cx, cy = center
        if along == "u":
            return [(cx + x, cy + y) for x, y in local]
        return [(cx + y, cy + x) for x, y in local]

    @cached_property
    def max_cavity_width(self) -> float:
        """Widest cavity that keeps ``MIN_WALL`` to the faces (an internal
        cell boundary reaches the faces of the outer cells)."""
        s = self.series
        wall = s.lip * MIN_WALL_LIP_FRACTION
        return max(0.0, s.pitch - 2 * (s.lip + wall))

    def _area_without_cavities(self) -> float:
        n_cells = self.nu * self.nv
        return polygon_area(self.outline) - n_cells * math.pi * self.bore_radius**2

    @cached_property
    def cavity_width(self) -> float:
        """Cavity width on the cell boundary, solved from the catalog area
        (0 for one-cell profiles)."""
        sites = self._cavity_sites()
        if not sites:
            return 0.0
        s = self.series
        deficit = self._area_without_cavities() - self.profile.area
        if self.nu == 2 and self.nv == 2:
            # star area is linear in its arm width: solve from two samples
            a0 = abs(polygon_area(self._star_points(s.bottom)))
            a1 = abs(polygon_area(self._star_points(s.bottom + 1.0)))
            top = s.bottom + (deficit - a0) / (a1 - a0)
        else:
            per_site = deficit / len(sites)
            # hexagon area = (top + bottom) * depth
            top = per_site / s.depth - s.bottom
        return min(max(top, s.bottom), self.max_cavity_width)

    def _star_points(self, top: float) -> list[Pt]:
        """2 x 2 profiles: the four boundary cavities joined in the middle
        into one star-shaped hollow (the cell cores stay on the diagonals).
        Depth is shortened by a wall so neighbouring arms do not touch."""
        s = self.series
        h = s.pitch / 2
        d = s.depth - s.lip * MIN_WALL_LIP_FRACTION
        b, t = s.bottom / 2, top / 2
        pts: list[Pt] = []
        # four arms, counter-clockwise from the bottom one; each arm is the
        # outer half of a boundary cavity (pointing at a face)
        for k in range(4):
            c, sn = round(math.cos(k * math.pi / 2)), round(math.sin(k * math.pi / 2))

            def rot(x: float, y: float) -> Pt:
                # local: x across the arm, y towards the face (-v for k=0)
                return (c * x - sn * y, sn * x + c * y)

            pts += [
                rot(-d, -h + b),
                rot(-d, -h - b),
                rot(0.0, -h - t),
                rot(d, -h - b),
                rot(d, -h + b),
            ]
        return pts

    def cavities(self) -> list[list[Pt]]:
        if self.cavity_width <= 0:
            return []
        if self.nu == 2 and self.nv == 2:
            return [self._star_points(self.cavity_width)]
        return [
            self._cavity_points(c, a, self.cavity_width)
            for c, a in self._cavity_sites()
        ]

    # ------------------------------------------------------------ results
    @cached_property
    def area(self) -> float:
        """Modelled cross-section area (mm²)."""
        return self._area_without_cavities() - sum(
            abs(polygon_area(c)) for c in self.cavities()
        )

    @property
    def area_error(self) -> float:
        """Relative difference of the modelled area to the catalog area."""
        return self.area / self.profile.area - 1.0

    def support(self, du: float, dv: float) -> float:
        return max(u * du + v * dv for u, v in self.outline)
