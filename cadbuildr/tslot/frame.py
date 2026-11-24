"""``TSlotFrame``: a ``cadbuildr.frames`` frame of T-slot extrusions with
butt joints, catalog connectors, end caps, a bill of materials and checks."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import Optional, Sequence

from cadbuildr.foundation import Extrusion, Point, Rectangle, Sketch, StringParameter
from cadbuildr.frames import Frame
from cadbuildr.frames.geometry import Segment

from .bom import BomRow, bom_rows, format_bom
from .catalog import Catalog, get_catalog
from .connectors import Connector, _Solid, nut_fits, screw_fits, thread_diameter
from .joints import JointType, TSlotJoints
from .profile import ALUMINIUM_COLOR, TSlotProfile, as_profile, slot_anchor

PANEL_COLOR = "#e9ecef"
# Default panel: 1/4 in (6.35 mm) sheet.
DEFAULT_PANEL_THICKNESS = 6.35
PANEL_FACES = ("top", "bottom", "front", "back", "left", "right")


@dataclass(frozen=True)
class Problem:
    """One finding of ``TSlotFrame.check()``."""

    kind: str  # length | fit | interference | catalog
    message: str

    def __str__(self) -> str:
        return f"[{self.kind}] {self.message}"


class FrameCheckError(ValueError):
    def __init__(self, problems: Sequence[Problem]):
        self.problems = list(problems)
        super().__init__("\n".join(str(p) for p in self.problems))


class Panel(_Solid):
    """A rectangular sheet (``width`` x ``depth`` x ``thickness``), cut to
    size; local XY plane, z in [0, thickness]."""

    def __init__(self, width: float, depth: float, thickness: float, name: str):
        super().__init__()
        self.name = StringParameter(value=name)
        self.size = (width, depth, thickness)
        self.part_number = None
        self.description = (
            f"panel {width:.1f} x {depth:.1f} x {thickness:.2f} mm, cut to size"
        )
        sk = Sketch(self.xy())
        rect = Rectangle.from_center_and_sides(Point(sk, 0.0, 0.0), width, depth)
        self.add_operation(Extrusion(rect, thickness))
        self.paint(PANEL_COLOR)


class TSlotFrame(Frame):
    """A T-slot frame on any skeleton.

    ``TSlotFrame(skeleton, profile="1010", joints="anchor")``

    - ``skeleton``: ``cadbuildr.frames`` segments (``box_edges``,
      ``rectangle``, ``polyline``, ``Line3D``…), on the profiles' centre
      lines. Straight members only.
    - ``profile``: catalog part number (``"1010"``, ``"1515"``,
      ``"40-4040"``…), a ``TSlotProfile``, or one per segment.
    - ``joints``: ``"anchor"`` (default), ``"corner_bracket"``, ``"gusset"``
      or ``None``. Members are cut square (butt joints): vertical members run
      through, the others are trimmed to their faces.
    - ``end_caps``: catalog end caps on every exposed profile end.

    ``frame.bom()`` / ``bom_table()`` list what to order; ``frame.check()``
    reports members too short for their connectors, nuts that do not fit
    their slots and colliding hardware.
    """

    def __init__(
        self,
        skeleton: Sequence[Segment],
        profile: str | TSlotProfile | Sequence[str | TSlotProfile] = "1010",
        joints: Optional[JointType] = "anchor",
        end_caps: bool = True,
        catalog: str | Catalog = "8020",
        up: Sequence[float] | None = None,
        _skip_caps_at: Sequence[str] = (),
    ):
        cat = get_catalog(catalog) if isinstance(catalog, str) else catalog
        segments = list(skeleton)
        if isinstance(profile, (list, tuple)):
            profiles = [as_profile(p, cat) for p in profile]
        else:
            profiles = as_profile(profile, cat)
        rule = TSlotJoints(joints, end_caps, cat, skip_caps_at=_skip_caps_at)
        super().__init__(
            segments,
            profiles,
            corner="butt",
            up=up,
            connector=rule,
            color=ALUMINIUM_COLOR,
        )
        self.catalog = cat
        self.joint_rule = rule
        self.joint_type = joints
        self.panels: list[Panel] = []

    # ---------------------------------------------------------------- API
    def slot_anchor(self, member, slot: str, at: float, name: str | None = None):
        """Anchor on ``slot`` of ``member`` (a FrameMember or its index) ``at``
        mm from its ``end_a``."""
        part = self.members[member] if isinstance(member, int) else member
        return slot_anchor(part, slot, at, name)

    def bounds(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """World bounding box of the extrusions (mm)."""
        lo = [float("inf")] * 3
        hi = [float("-inf")] * 3
        for m in self.layout.members:
            x, y, z = m.basis
            w, h = m.profile.size
            x0, x1 = -m.start.extension, m.centerline_length + m.end.extension
            for a in (x0, x1):
                for su in (-1, 1):
                    for sv in (-1, 1):
                        p = [
                            m.origin[i]
                            + x[i] * a
                            + y[i] * su * w / 2
                            + z[i] * sv * h / 2
                            for i in range(3)
                        ]
                        lo = [min(lo[i], p[i]) for i in range(3)]
                        hi = [max(hi[i], p[i]) for i in range(3)]
        return tuple(lo), tuple(hi)  # type: ignore[return-value]

    def add_panel(
        self, face: str = "top", thickness: float = DEFAULT_PANEL_THICKNESS
    ) -> Panel:
        """A sheet panel covering one outer face of the frame's bounding box
        (``top``, ``bottom``, ``front`` (-Y), ``back`` (+Y), ``left`` (-X),
        ``right`` (+X)), sitting on the outside of the extrusions."""
        if face not in PANEL_FACES:
            raise ValueError(f"face must be one of {PANEL_FACES}, got {face!r}")
        (x0, y0, z0), (x1, y1, z1) = self.bounds()
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        specs = {
            "top": (x1 - x0, y1 - y0, (cx, cy, z1), X, Y, Z),
            "bottom": (x1 - x0, y1 - y0, (cx, cy, z0), X, (0, -1, 0), (0, 0, -1)),
            "front": (x1 - x0, z1 - z0, (cx, y0, cz), X, Z, (0, -1, 0)),
            "back": (x1 - x0, z1 - z0, (cx, y1, cz), (-1, 0, 0), Z, Y),
            "left": (y1 - y0, z1 - z0, (x0, cy, cz), (0, -1, 0), Z, (-1, 0, 0)),
            "right": (y1 - y0, z1 - z0, (x1, cy, cz), Y, Z, X),
        }
        w, d, origin, ax, ay, az = specs[face]
        panel = Panel(w, d, thickness, f"panel_{face}")
        tf = [
            [ax[0], ay[0], az[0], origin[0]],
            [ax[1], ay[1], az[1], origin[1]],
            [ax[2], ay[2], az[2], origin[2]],
            [0.0, 0.0, 0.0, 1.0],
        ]
        self.panels.append(panel)
        self.add_component(panel, tf=tf)
        return panel

    # ---------------------------------------------------------------- BOM
    def hardware(self) -> list[Connector]:
        return [c for c in self.connectors if isinstance(c, Connector)]

    def bom(self) -> list[BomRow]:
        """Bill of materials: extrusions (cut lengths), connectors by part
        number, machining operations, panels."""
        return bom_rows(self)

    def bom_table(self) -> str:
        """The BOM as a plain-text table with totals."""
        return format_bom(self)

    # -------------------------------------------------------------- check
    def check(self, exact: bool = False, strict: bool = False) -> list[Problem]:
        """Validate the frame:

        - members too short for their connectors (counterbores / bracket legs
          from both ends overlapping, a bracket leg longer than the member);
        - T-nuts / screws that do not fit the slot series they sit in;
        - colliding hardware: ``foundation.check_interference`` on the
          frame (bounding boxes, ``exact=True``: real solids via the kernel)
          with each joint's own parts allowed to touch;
        - catalog gaps (e.g. no end cap listed for a profile).

        Returns the problems (empty = OK); ``strict=True`` raises
        ``FrameCheckError`` instead.
        """
        problems: list[Problem] = []
        rule = self.joint_rule
        needs: dict[int, list[tuple[float, str]]] = {}
        for rec in rule.records:
            for idx, length, why in rec.needs:
                needs.setdefault(idx, []).append((length, why))
        for idx, items in needs.items():
            m = self.layout.members[idx]
            for length, why in items:
                if length < 0:
                    problems.append(Problem("length", why))
            total = sum(length for length, _ in items if length > 0)
            if total > m.cut_length + 1e-6:
                problems.append(
                    Problem(
                        "length",
                        f"{m.name} ({m.profile.designation}, {m.cut_length:.1f} mm) is too "
                        f"short for its connectors: they need {total:.1f} mm "
                        f"({'; '.join(w for _, w in items)})",
                    )
                )
        seen = set()
        for c in self.hardware():
            if c.part_number in seen or c.kind not in ("tnut", "screw"):
                continue
            seen.add(c.part_number)
            series = self.catalog.slot_series(c.spec.series)
            if c.kind == "tnut":
                msgs = nut_fits(c.spec, series)
            else:
                msgs = screw_fits(thread_diameter(c.spec.thread), series)
            problems += [Problem("fit", msg) for msg in msgs]
        problems += self._interference(exact)
        problems += [Problem("catalog", n) for n in rule.notes]
        # de-duplicate, keep order
        unique = list(OrderedDict((str(p), p) for p in problems).values())
        if strict and unique:
            raise FrameCheckError(unique)
        return unique

    def _interference(self, exact: bool) -> list[Problem]:
        from cadbuildr.foundation.interference import check_interference

        rule = self.joint_rule
        allow: list = []
        # every connector may touch the members it joins (it sits in their
        # slots / counterbores) and the other parts of its own joint
        for rec in rule.records:
            members = [
                self.members[i] for i in (rec.through, rec.butting) if i is not None
            ]
            for c in rec.components:
                allow += [(c, m) for m in members]
            for i, a in enumerate(rec.components):
                for b in rec.components[i + 1 :]:
                    allow.append((a, b))
        # members meet at butt joints (touching faces) and T-slot hardware
        # always sits inside a member's bounding box, so in box mode only
        # hardware-vs-hardware and panel overlaps are meaningful
        if not exact:
            for i, a in enumerate(self.members):
                for b in self.members[i + 1 :]:
                    allow.append((a, b))
                for c in self.hardware():
                    allow.append((a, c))
        found = check_interference(
            self, allow=allow, exact=exact, include_unknown=False
        )
        out = []
        for r in found:
            out.append(Problem("interference", str(r)))
        return out
