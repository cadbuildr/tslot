"""T-slot joint hardware on a ``cadbuildr.frames`` frame: the connector rule
``TSlotJoints`` plugged into ``Frame(connector=...)``.

Every butt joint (one member's square-cut end against another member's
face) gets, by ``joints``:

- ``"anchor"``: an anchor fastener inside the butting member's end (cam in
  a counterbore machined into its face, screw along its slot, T-nut in the
  through member's slot) — invisible from outside, the 80/20 classic.
- ``"corner_bracket"``: an inside corner bracket in each inner corner, with
  button-head screws and T-nuts in both members' slots.
- ``"gusset"``: the gusseted version of the corner bracket.
- ``None``: no hardware (bare cut members).

Exposed profile ends (free ends, and the ends of members running through
a corner) get catalog end caps when ``end_caps=True``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional, Sequence

import numpy as np
from cadbuildr.foundation import Circle, Extrusion, Point, Sketch
from cadbuildr.frames import Connection, ConnectorRule, Junction, JunctionEnd, Placed

from .catalog import Catalog, ConnectorSpec, get_catalog
from .connectors import AnchorFastener, CornerBracket, EndCap, Screw, TNut
from .profile import TSlotProfile, add_tslot_anchors, cut_holes

JointType = Literal["anchor", "corner_bracket", "gusset"]
JOINT_TYPES = ("anchor", "corner_bracket", "gusset", None)

# Members within this angle of world +Z count as vertical (posts / legs),
# and run through every node they meet by default.
VERTICAL_TOLERANCE = 1e-6
WORLD_UP = (0.0, 0.0, 1.0)
# Slot / axis alignment tolerance (mm, and unit-vector components).
ALIGN_TOL = 1e-6


def _v(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


def _tf(origin, X, Y, Z) -> list[list[float]]:
    o = _v(origin)
    X, Y, Z = _v(X), _v(Y), _v(Z)
    return [
        [X[0], Y[0], Z[0], o[0]],
        [X[1], Y[1], Z[1], o[1]],
        [X[2], Y[2], Z[2], o[2]],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _profile(end: JunctionEnd) -> TSlotProfile:
    prof = end.profile
    if not isinstance(prof, TSlotProfile):
        raise TypeError(f"{end.member.name} is not a T-slot profile ({prof})")
    return prof


def _which(end: JunctionEnd) -> str:
    return end.which or "start"


def _support(end: JunctionEnd, direction) -> float:
    return end.member.support(_which(end), tuple(float(c) for c in direction))


def find_slot(end: JunctionEnd, normal, point):
    """The slot of ``end``'s member on the face with world outward
    ``normal`` whose centre line passes through world ``point`` (a point on
    that face, or on the member axis level with it). ``None`` if none."""
    _, y, z = (_v(a) for a in end.basis)
    n = _v(normal)
    ln = (float(n @ y), float(n @ z))
    rel = _v(point) - _v(end.member.node(end.which) if end.which else end.member.origin)
    pu, pv = float(rel @ y), float(rel @ z)
    for s in _profile(end).slots:
        if abs(s.normal[0] - ln[0]) > ALIGN_TOL or abs(s.normal[1] - ln[1]) > ALIGN_TOL:
            continue
        # compare the coordinate across the face (along the face tangent)
        if abs(s.normal[0]) > 0.5:
            if abs(s.center[1] - pv) < 1e-3:
                return s
        elif abs(s.center[0] - pu) < 1e-3:
            return s
    return None


@dataclass
class JointRecord:
    """What was put at one butt joint / end (for the BOM and check())."""

    junction: int
    kind: str  # anchor | corner_bracket | gusset | end_cap
    through: int | None
    butting: int | None
    components: list = field(default_factory=list)
    machining: list[str] = field(default_factory=list)
    # (member index, length needed from this end, reason)
    needs: list[tuple[int, float, str]] = field(default_factory=list)


class TSlotJoints(ConnectorRule):
    """Connector rule for T-slot frames (see module docstring)."""

    def __init__(
        self,
        joints: Optional[JointType] = "anchor",
        end_caps: bool = True,
        catalog: str | Catalog = "8020",
        verticals_through: bool = True,
        skip_caps_at: Sequence[str] = (),
    ):
        if joints not in JOINT_TYPES:
            raise ValueError(f"joints must be one of {JOINT_TYPES}, got {joints!r}")
        self.joints = joints
        self.end_caps = end_caps
        self.catalog = get_catalog(catalog) if isinstance(catalog, str) else catalog
        self.verticals_through = verticals_through
        # "top" / "bottom": leave the exposed ends facing world +Z / -Z uncapped
        # (e.g. under a table top panel)
        self.skip_caps_at = tuple(skip_caps_at)
        self.records: list[JointRecord] = []
        self.notes: list[str] = []
        self._n = 0

    # ------------------------------------------------------------ hooks
    def choose_through(self, node, ends):
        if not self.verticals_through:
            return None
        for i, e in enumerate(ends):
            if abs(abs(e.into[2]) - 1.0) < VERTICAL_TOLERANCE:
                return i
        return None

    def prepare_member(self, part) -> None:
        prof = part.member_layout.profile
        if not isinstance(prof, TSlotProfile):
            return
        x0, x1 = part.length_range
        cut_holes(part, prof, x0, x1)
        add_tslot_anchors(part, prof, x0, x1)
        part.part_number = prof.part_number

    def connect(self, junction: Junction, layout) -> Optional[Connection]:
        comps: list[Placed] = []
        mach: list = []
        if junction.kind == "free":
            self._cap(junction, junction.butting[0], comps)
        elif junction.through is not None:
            t = junction.through
            if t.which is not None:
                self._cap(junction, t, comps)
            if self.joints is not None:
                for b in junction.butting:
                    self._joint(junction, t, b, comps, mach)
        if not comps and not mach:
            return None
        return Connection(components=comps, machining=mach)

    # ---------------------------------------------------------- helpers
    def _name(self, stem: str) -> str:
        self._n += 1
        return f"{stem}_{self._n}"

    def _default(self, kind: str, key: str) -> ConnectorSpec:
        return self.catalog.default(kind, key)

    def _cap(self, junction: Junction, end: JunctionEnd, comps: list) -> None:
        if not self.end_caps:
            return
        out = -_v(end.into)
        if ("top" in self.skip_caps_at and out[2] > 1 - 1e-9) or (
            "bottom" in self.skip_caps_at and out[2] < -1 + 1e-9
        ):
            return
        pn = _profile(end).part_number
        if ("end_cap", pn) not in self.catalog.defaults:
            note = f"no {self.catalog.vendor} end cap listed for {pn}; ends left open"
            if note not in self.notes:
                self.notes.append(note)
            return
        spec = self._default("end_cap", pn)
        ext = end.cut.extension if end.cut is not None else 0.0
        origin = _v(junction.node) + out * ext
        _, y, z = (_v(a) for a in end.basis)
        Y = y if end.which == "end" else -y
        cap = EndCap(spec, name=self._name("end_cap"))
        comps.append(Placed(cap, _tf(origin, out, Y, z)))
        self.records.append(
            JointRecord(junction.index, "end_cap", None, end.member.index, [cap])
        )

    def _joint(self, junction, t: JunctionEnd, b: JunctionEnd, comps, mach) -> None:
        node = _v(junction.node)
        dB = _v(b.into)
        aT = _v(t.basis[0])
        if abs(float(dB @ aT)) > ALIGN_TOL:
            raise ValueError(
                f"{b.member.name} meets {t.member.name} at an angle; T-slot connectors "
                "need perpendicular members"
            )
        m = dB
        P = node + m * _support(t, m)
        if find_slot(t, m, P) is None:
            raise ValueError(
                f"{b.member.name} lands between the slots of {t.member.name} "
                f"({_profile(t).part_number}): move it onto a slot line"
            )
        dirs = [_v(t.into)] if t.which else [aT, -aT]
        if self.joints == "anchor":
            self._anchor(junction, t, b, P, dirs[0], comps, mach)
        else:
            for dT in dirs:
                self._bracket(junction, t, b, P, dT, comps)

    def _anchor(self, junction, t, b, P, dT, comps, mach) -> None:
        tprof, bprof = _profile(t), _profile(b)
        series = bprof.series.series
        spec = self._default("anchor", series)
        node = _v(junction.node)
        z_dir = None
        for cand in (dT, -dT):
            face_pt = node + cand * _support(b, cand)
            if find_slot(b, cand, face_pt) is not None:
                z_dir = cand
                break
        if z_dir is None:
            raise ValueError(
                f"{b.member.name} has no slot facing along {t.member.name}; an anchor "
                "fastener needs one (use joints='corner_bracket')"
            )
        dB = _v(b.into)
        face = _support(b, z_dir)
        s = bprof.series
        screw_offset = face - (s.lip + s.depth) / 2
        X, Z = dB, z_dir
        Y = np.cross(Z, X)
        fast = AnchorFastener(
            spec, face, screw_offset, tprof.series.lip, name=self._name("anchor")
        )
        comps.append(Placed(fast, _tf(P, X, Y, Z)))
        a, cb, depth = (
            spec.dims["from_end"],
            spec.dims["counterbore"],
            spec.dims["cam_height"],
        )
        end = b

        def counterbore(part, end=end, z_dir=z_dir, face=face):
            m = end.member
            if end.which == "start":
                x_c = -m.start.extension + a
            else:
                x_c = m.centerline_length + m.end.extension - a
            n = part.local_dir(tuple(z_dir))
            origin = (x_c, n[1] * face, n[2] * face)
            plane = part.plane(origin, (1.0, 0.0, 0.0), tuple(-c for c in n))
            part.add_operation(
                Extrusion(
                    Circle(Point(Sketch(plane), 0.0, 0.0), cb / 2),
                    depth,
                    start=-1.0,
                    cut=True,
                )
            )

        mach.append((b, counterbore))
        self.records.append(
            JointRecord(
                junction.index,
                "anchor",
                t.member.index,
                b.member.index,
                [fast],
                [
                    f"counterbore {cb:.2f} mm for {spec.part_number}, {a:.1f} mm from the end"
                ],
                [
                    (
                        b.member.index,
                        a + cb / 2,
                        f"anchor {spec.part_number} counterbore",
                    )
                ],
            )
        )

    def _bracket(self, junction, t, b, P, dT, comps) -> None:
        bprof = _profile(b)
        series = bprof.series.series
        kind = "gusset_bracket" if self.joints == "gusset" else "corner_bracket"
        spec = self._default(kind, series)
        screw = self._default("screw", series)
        nut = self._default("tnut", series)
        node = _v(junction.node)
        sup_b = _support(b, dT)
        if find_slot(b, dT, node + dT * sup_b) is None:
            raise ValueError(
                f"{b.member.name} has no slot facing along {t.member.name} for a "
                "corner bracket"
            )
        O = P + dT * sup_b
        X, Z = dT, _v(b.into)
        Y = np.cross(Z, X)
        th = spec.dims["thickness"]
        br = CornerBracket(spec, gusset=self.joints == "gusset", name=self._name(kind))
        parts = [br]
        comps.append(Placed(br, _tf(O, X, Y, Z)))
        tser, bser = _profile(t).series, bprof.series
        for h in spec.dims["holes"]:
            for origin, ax, az, ser in (
                (O + X * h, X, Z, tser),  # leg A, nut in the through member
                (O + Z * h, Z, X, bser),  # leg B, nut in the butting member
            ):
                ay = np.cross(az, ax)
                n = TNut(nut, ser, name=self._name("tnut"))
                sc = Screw(screw, name=self._name("screw"))
                comps.append(Placed(n, _tf(origin, ax, ay, az)))
                comps.append(Placed(sc, _tf(origin + az * th, ax, ay, az)))
                parts += [n, sc]
        leg = spec.dims["leg"]
        t_avail = None
        if t.which is not None:
            t_avail = t.member.cut_length - t.cut.extension - sup_b
        rec = JointRecord(
            junction.index,
            kind,
            t.member.index,
            b.member.index,
            parts,
            [],
            [(b.member.index, leg, f"{spec.part_number} leg")],
        )
        if t_avail is not None and t_avail < leg:
            rec.needs.append(
                (
                    t.member.index,
                    -1.0,
                    f"{spec.part_number} leg {leg:.1f} mm "
                    f"is longer than the {t_avail:.1f} mm of {t.member.name} "
                    "beyond the joint",
                )
            )
        self.records.append(rec)
