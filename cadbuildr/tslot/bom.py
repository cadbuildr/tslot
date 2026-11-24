"""Bill of materials for a ``TSlotFrame``: extrusions by cut length (from
the frames cut list), connectors by catalog part number, machining
operations and panels, with totals."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .catalog import INCH

if TYPE_CHECKING:  # pragma: no cover
    from .frame import TSlotFrame

FASTENER_KINDS = ("tnut", "screw", "anchor")


@dataclass(frozen=True)
class BomRow:
    """One BOM line. ``category``: ``extrusion`` | ``connector`` |
    ``machining`` | ``panel``. ``cut_length`` (mm) for extrusions,
    ``weight`` (kg, all pieces of the row) when the catalog lists it."""

    item: int
    category: str
    part_number: str | None
    description: str
    qty: int
    cut_length: float | None = None
    weight: float | None = None


def _fmt_len(mm: float, fractional: bool) -> str:
    return f"{mm:.1f} mm ({mm / INCH:.3f} in)" if fractional else f"{mm:.1f} mm"


def bom_rows(frame: "TSlotFrame") -> list[BomRow]:
    rows: list[BomRow] = []
    by_pn = {m.profile.designation: m.profile for m in frame.layout.members}
    for r in frame.cut_list():
        prof = by_pn[r.profile]
        fractional = prof.series.unit_system == "fractional"
        rows.append(
            BomRow(
                0,
                "extrusion",
                r.profile,
                f"{prof.spec.description}, cut to {_fmt_len(r.length, fractional)}",
                r.count,
                r.length,
                prof.weight_per_m * r.length / 1000.0 * r.count,
            )
        )
    groups: "OrderedDict[str, list]" = OrderedDict()
    for c in frame.hardware():
        groups.setdefault(c.part_number, []).append(c)
    for pn, items in groups.items():
        spec = items[0].spec
        w = spec.weight * len(items) if spec.weight is not None else None
        rows.append(BomRow(0, "connector", pn, spec.description, len(items), None, w))
    ops: "OrderedDict[str, int]" = OrderedDict()
    for rec in frame.joint_rule.records:
        for op in rec.machining:
            ops[op] = ops.get(op, 0) + 1
    for op, n in ops.items():
        rows.append(BomRow(0, "machining", None, op, n))
    panels: "OrderedDict[str, int]" = OrderedDict()
    for p in frame.panels:
        panels[p.description] = panels.get(p.description, 0) + 1
    for desc, n in panels.items():
        rows.append(BomRow(0, "panel", None, desc, n))
    return [
        BomRow(
            i + 1,
            r.category,
            r.part_number,
            r.description,
            r.qty,
            r.cut_length,
            r.weight,
        )
        for i, r in enumerate(rows)
    ]


def totals(frame: "TSlotFrame") -> dict:
    """Extrusion length per profile (mm), connector / fastener counts and
    the known weight (kg)."""
    rows = bom_rows(frame)
    length: "OrderedDict[str, float]" = OrderedDict()
    for r in rows:
        if r.category == "extrusion":
            length[r.part_number] = (
                length.get(r.part_number, 0.0) + r.cut_length * r.qty
            )
    fasteners = sum(1 for c in frame.hardware() if c.kind in FASTENER_KINDS)
    connectors = sum(r.qty for r in rows if r.category == "connector")
    weight = sum(r.weight for r in rows if r.weight is not None)
    return {
        "extrusion_length": dict(length),
        "connectors": connectors,
        "fasteners": fasteners,
        "weight": weight,
    }


def format_bom(frame: "TSlotFrame") -> str:
    rows = bom_rows(frame)
    header = ("Item", "Qty", "Part #", "Description")
    lines = [header] + [
        (str(r.item), str(r.qty), r.part_number or "-", r.description) for r in rows
    ]
    widths = [max(len(row[c]) for row in lines) for c in range(len(header))]
    out = [
        "  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip()
        for row in lines
    ]
    out.insert(1, "  ".join("-" * w for w in widths))
    t = totals(frame)
    out.append("")
    for pn, mm in t["extrusion_length"].items():
        out.append(f"Total {pn}: {mm:.1f} mm ({mm / 1000:.3f} m)")
    out.append(f"Connectors: {t['connectors']} pieces ({t['fasteners']} fasteners)")
    out.append(f"Weight (catalog values): {t['weight']:.2f} kg")
    return "\n".join(out)
