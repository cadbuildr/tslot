"""T-slot profiles: a ``cadbuildr.frames`` Profile drawn from catalog data,
and a standalone cut-length extrusion Part.

Anchors (same convention as ``cadbuildr.stdlib``'s ``AluExtrusion``, so
stdlib's ``TSlotNut`` mates too): ``end_a`` / ``end_b`` on the cut ends
(+Z = outward), ``axis`` on the centre line (+Z along the extrusion), and
one anchor per T-slot at its opening on the outer face, at the start of the
material (``slot_top_0``, ``slot_right_1``…: +Z = outward face normal, +X
= along the extrusion). ``slot_anchor(part, slot, at)`` slides one along.

Extrusion local coordinates (also frame members'): +X along the
extrusion, the profile's u (width) along +Y, v (height) along +Z.
"""

from __future__ import annotations

from typing import Any

from cadbuildr.foundation import (
    Circle,
    Extrusion,
    Part,
    Point,
    Sketch,
    StringParameter,
    make_anchor,
)
from cadbuildr.frames.profiles import Profile

from .catalog import Catalog, ProfileSpec, SlotSeries, get_catalog
from .section import Slot, TSlotSection

ALUMINIUM_COLOR = "#c3c8ce"  # clear anodised


def _polygon(sketch: Sketch, pts) -> Any:
    pencil = sketch.pencil
    pencil.move_to(*pts[0])
    for p in pts[1:]:
        pencil.line_to(*p)
    return pencil.close()


class TSlotProfile(Profile):
    """A catalog T-slot cross-section, usable as a ``cadbuildr.frames``
    profile. ``TSlotProfile("1010")``, ``TSlotProfile("40-4040")``.

    The outer outline (with the slots) is the frames ``outer``; the centre
    bores and internal hollows are cut by :func:`cut_holes` (``TSlotFrame``
    and ``TSlotExtrusion`` do it for you)."""

    def __init__(self, part_number: str = "1010", catalog: str | Catalog = "8020"):
        cat = get_catalog(catalog) if isinstance(catalog, str) else catalog
        self.catalog = cat
        self.spec: ProfileSpec = cat.profile(part_number)
        self.series: SlotSeries = cat.slot_series(self.spec.series)
        self.section = TSlotSection(self.spec, self.series)

    # frames Profile API ------------------------------------------------
    @property
    def designation(self) -> str:  # type: ignore[override]
        return self.spec.part_number

    @property
    def part_number(self) -> str:
        return self.spec.part_number

    def outer(self, sketch: Sketch) -> Any:
        return _polygon(sketch, self.section.outline)

    def inner(self, sketch: Sketch) -> Any | None:
        return None  # bores / hollows: cut_holes()

    def support(self, du: float, dv: float) -> float:
        return self.section.support(du, dv)

    # holes --------------------------------------------------------------
    def holes(self, sketch_factory) -> list[Any]:
        """Bores and internal hollows, each drawn on a fresh sketch from
        ``sketch_factory()`` (in the section's u / v)."""
        out = []
        for u, v in self.section.cell_centers():
            out.append(Circle(Point(sketch_factory(), u, v), self.section.bore_radius))
        for cavity in self.section.cavities():
            out.append(_polygon(sketch_factory(), cavity))
        return out

    # data ---------------------------------------------------------------
    @property
    def slots(self) -> list[Slot]:
        return self.section.slots()

    def slot(self, name: str) -> Slot:
        return self.section.slot(name)

    @property
    def weight_per_m(self) -> float:
        """Catalog weight, kg/m."""
        return self.spec.weight

    def __repr__(self) -> str:
        return f"TSlotProfile({self.part_number!r})"


def as_profile(
    profile: str | TSlotProfile, catalog: str | Catalog = "8020"
) -> TSlotProfile:
    if isinstance(profile, TSlotProfile):
        return profile
    return TSlotProfile(str(profile), catalog)


def cut_holes(part: Part, profile: TSlotProfile, x0: float, x1: float) -> None:
    """Cut the profile's bores and hollows through ``part`` from local x0 to
    x1 (+ 1 mm each side), sketched on the part's YZ plane (u -> y, v -> z)."""
    for shape in profile.holes(lambda: Sketch(part.yz())):
        part.add_operation(Extrusion(shape, x1 + 1.0, start=x0 - 1.0, cut=True))


def add_tslot_anchors(part: Part, profile: TSlotProfile, x0: float, x1: float) -> None:
    """End, axis and per-slot anchors on a part built along +X from x0 to x1."""
    part.add_anchor(make_anchor("end_a", (x0, 0.0, 0.0), z_axis=(-1.0, 0.0, 0.0)))
    part.add_anchor(make_anchor("end_b", (x1, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0)))
    part.add_anchor(make_anchor("axis", (x0, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0)))
    for s in profile.slots:
        (u, v), (nu, nv) = s.center, s.normal
        part.add_anchor(
            make_anchor(
                s.name, (x0, u, v), z_axis=(0.0, nu, nv), x_axis=(1.0, 0.0, 0.0)
            )
        )
    part.tslot_profile = profile  # type: ignore[attr-defined]
    part.slot_names = [s.name for s in profile.slots]  # type: ignore[attr-defined]


def slot_anchor(part: Part, slot: str, at: float, name: str | None = None):
    """Anchor on T-slot ``slot`` of an extrusion / frame member ``at`` mm
    along it from ``end_a`` (same orientation as the slot anchor)."""
    names = getattr(part, "slot_names", None)
    if names is None:
        raise ValueError(f"{part!r} has no T-slot anchors")
    if slot not in names:
        raise ValueError(f"unknown slot {slot!r} (choose from {names})")
    return part.anchor(slot).offset(
        [float(at), 0.0, 0.0], name=name or f"{slot}_at_{at:g}"
    )


class TSlotExtrusion(Part):
    """A cut length of a catalog T-slot profile, along +X from 0 to
    ``length`` (mm). ``TSlotExtrusion("1010", 300)``."""

    def __init__(
        self,
        profile: str | TSlotProfile = "1010",
        length: float = 300.0,
        catalog: str | Catalog = "8020",
        color: str | None = ALUMINIUM_COLOR,
    ):
        super().__init__()
        if not length > 0:
            raise ValueError(f"length must be > 0, got {length}")
        prof = as_profile(profile, catalog)
        self.profile = prof
        self.length = float(length)
        self.part_number = prof.part_number
        self.name = StringParameter(value=f"{prof.part_number}_{length:g}")
        self.add_operation(Extrusion(prof.outer(Sketch(self.yz())), self.length))
        cut_holes(self, prof, 0.0, self.length)
        add_tslot_anchors(self, prof, 0.0, self.length)
        if color is not None:
            self.paint(color)

    def slot_anchor(self, slot: str, at: float, name: str | None = None):
        return slot_anchor(self, slot, at, name)


def extrusion(profile: str = "1010", length: float = 300.0, catalog: str = "8020"):
    """A cut length of catalog extrusion: ``tslot.extrusion("1515", 600)``."""
    return TSlotExtrusion(profile, length, catalog)


class TSlot2020(TSlotExtrusion):
    """Metric 20 x 20 mm T-slot (80/20 ``20-2020``) of ``length`` mm. (80/20's
    own ``"2020"`` is the 2 x 2 in profile: ``TSlotExtrusion("2020", L)``.)"""

    def __init__(self, length: float = 300.0):
        super().__init__("20-2020", length)
