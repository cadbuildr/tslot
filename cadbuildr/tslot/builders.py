"""One-liners: a ready T-slot frame from overall dimensions.

All dimensions are OUTER sizes in mm (what you measure on the finished
frame): ``box(600, 400, 300)`` is 600 wide (X), 400 deep (Y), 300 tall (Z),
standing on z = 0, centred on X / Y. Posts / legs run the full height; the
horizontal rails are cut to fit between them.
"""

from __future__ import annotations

from typing import Optional

from cadbuildr.frames import Line3D, box_edges, rectangle

from .frame import TSlotFrame
from .joints import JointType
from .profile import TSlotProfile, as_profile


def _insets(prof: TSlotProfile) -> tuple[float, float, float]:
    """Half-extents of a post along X / Y and of a rail along Z: posts are
    parallel to ``up`` so frames turns their profile v towards +X; rails
    keep v up."""
    w, h = prof.section.width, prof.section.height
    return h / 2, w / 2, h / 2


def _check_dims(prof: TSlotProfile, **dims: float) -> None:
    w, h = prof.section.width, prof.section.height
    for name, value in dims.items():
        if not value > 2 * max(w, h):
            raise ValueError(
                f"{name}={value:g} mm is too small for {prof.part_number} "
                f"({w:g} x {h:g} mm): it must exceed {2 * max(w, h):g} mm"
            )


def box(
    width: float,
    depth: float,
    height: float,
    series: str = "1010",
    joints: Optional[JointType] = "anchor",
    end_caps: bool = True,
    catalog: str = "8020",
    profile: str | TSlotProfile | None = None,
) -> TSlotFrame:
    """A box frame (12 members): 4 posts the full ``height``, 4 bottom and 4
    top rails between them. ``series``: the profile part number
    (``"1010"``, ``"1515"``, ``"40-4040"``…; ``profile=`` is the same)."""
    prof = as_profile(profile or series, catalog)
    _check_dims(prof, width=width, depth=depth, height=height)
    ix, iy, iz = _insets(prof)
    skeleton = box_edges(
        width - 2 * ix, depth - 2 * iy, height - 2 * iz, center=(0.0, 0.0, iz)
    )
    return TSlotFrame(skeleton, prof, joints=joints, end_caps=end_caps, catalog=catalog)


def table(
    width: float,
    depth: float,
    height: float,
    series: str = "1010",
    joints: Optional[JointType] = "corner_bracket",
    shelf_height: Optional[float] = None,
    top_thickness: Optional[float] = None,
    end_caps: bool = True,
    catalog: str = "8020",
    profile: str | TSlotProfile | None = None,
) -> TSlotFrame:
    """A table frame: 4 legs the full ``height`` and a top rectangle of rails
    between them (top flush with the legs). ``shelf_height``: a second rail
    rectangle with its top at that height (T-joints onto the legs).
    ``top_thickness``: a table-top panel of that thickness on top (the leg
    tops are then left uncapped). Leg feet get end caps."""
    prof = as_profile(profile or series, catalog)
    _check_dims(prof, width=width, depth=depth, height=height)
    ix, iy, iz = _insets(prof)
    w, d = width - 2 * ix, depth - 2 * iy
    top_z = height - iz
    top = rectangle(w, d, (0.0, 0.0, top_z))
    legs = [Line3D(seg.start, (seg.start[0], seg.start[1], 0.0)) for seg in top]
    skeleton = top + legs
    if shelf_height is not None:
        if not 2 * iz < shelf_height < height - 4 * iz:
            raise ValueError(
                f"shelf_height={shelf_height:g} mm must be between {2 * iz:g} and "
                f"{height - 4 * iz:g} mm"
            )
        skeleton += rectangle(w, d, (0.0, 0.0, shelf_height - iz))
    frame = TSlotFrame(
        skeleton,
        prof,
        joints=joints,
        end_caps=end_caps,
        catalog=catalog,
        _skip_caps_at=("top",) if top_thickness else (),
    )
    if top_thickness:
        frame.add_panel("top", top_thickness)
    return frame
