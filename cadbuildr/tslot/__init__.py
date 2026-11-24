"""T-slot aluminium framing on CADbuildr foundation + frames.

Catalog-driven (``catalog="8020"``: 80/20 Inc. fractional 10 / 15 series and
metric 20-45 series): real T-slot sections, connectors with part numbers,
butt-jointed frames with anchor fasteners or corner brackets, end caps, a
bill of materials and checks.

    from cadbuildr import tslot
    frame = tslot.table(800, 500, 750, series="1010")
    print(frame.bom_table())
"""

from .bom import BomRow, totals
from .builders import box, table
from .catalog import (
    Catalog,
    ConnectorSpec,
    ProfileSpec,
    SlotSeries,
    get_catalog,
    register_catalog,
)
from .connectors import (
    AnchorFastener,
    Connector,
    CornerBracket,
    EndCap,
    JoiningPlate,
    Screw,
    TNut,
)
from .frame import FrameCheckError, Panel, Problem, TSlotFrame
from .joints import JOINT_TYPES, TSlotJoints, find_slot
from .profile import (
    TSlot2020,
    TSlotExtrusion,
    TSlotProfile,
    extrusion,
    slot_anchor,
)
from .section import TSlotSection


def profiles(catalog: str = "8020") -> list[str]:
    """Part numbers of the catalog's profiles."""
    return list(get_catalog(catalog).profiles)


def part(part_number: str, catalog: str = "8020"):
    """A standalone connector Part by catalog part number:
    ``tslot.part("4119")`` (bracket), ``tslot.part("3382")`` (T-nut)…"""
    cat = get_catalog(catalog)
    spec = cat.connector(part_number)
    kind = spec.kind
    if kind.endswith("tnut"):
        return TNut(spec, cat.slot_series(spec.series))
    if kind == "screw":
        return Screw(spec)
    if kind.startswith("corner_bracket"):
        return CornerBracket(spec)
    if kind.startswith("gusset_bracket"):
        return CornerBracket(spec, gusset=True)
    if kind.endswith("_plate"):
        return JoiningPlate(spec)
    if kind == "end_cap":
        return EndCap(spec)
    if kind == "anchor":
        s = cat.slot_series(spec.series)
        face = s.pitch / 2
        return AnchorFastener(spec, face, face - (s.lip + s.depth) / 2, s.lip)
    raise ValueError(f"no Part builder for {part_number} ({kind})")


__all__ = [
    "AnchorFastener",
    "BomRow",
    "Catalog",
    "ConnectorSpec",
    "Connector",
    "CornerBracket",
    "EndCap",
    "FrameCheckError",
    "JOINT_TYPES",
    "JoiningPlate",
    "Panel",
    "Problem",
    "ProfileSpec",
    "Screw",
    "SlotSeries",
    "TNut",
    "TSlot2020",
    "TSlotExtrusion",
    "TSlotFrame",
    "TSlotJoints",
    "TSlotProfile",
    "TSlotSection",
    "box",
    "extrusion",
    "find_slot",
    "get_catalog",
    "part",
    "profiles",
    "register_catalog",
    "slot_anchor",
    "table",
    "totals",
]
