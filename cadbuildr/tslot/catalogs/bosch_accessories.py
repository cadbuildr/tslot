"""Bosch Rexroth accessories for the 8 mm / 10 mm slot strut profiles
(merged into ``catalog="bosch"``).

Every number is read from Bosch Rexroth's "Basic Mechanic Elements" main
catalog MGE 14.0, 3 842 540 392 (2019-07):
https://docs.rs-online.com/4b0e/A700000009494056.pdf — page numbers are
the catalog's own (``3-6`` = chapter 3, page 6). Values the drawing does
not print are listed per row under ``approximated`` (``Estimated: ...``).
No Bosch CAD, drawing or image ships here.

Kinds (the Part that draws each is in brackets):

- ``slide_in_tnut`` sliding block (p. 3-7), ``swivel_spring_tnut``
  swivel-in sliding block with spring (p. 3-9) [``TNut``];
- ``t_bolt`` T-bolt (p. 3-6) [``TBolt``];
- ``quick_connector`` quick connector 0° (p. 3-55), ``central_bolt``
  central bolt (p. 3-41) [``ConcealedConnector``];
- ``connector_45`` connector 45° set (p. 3-53) [``Connector45``];
- ``swivel_joint`` joint 40x40 / 45x45 (p. 4-5, 4-6) [``SwivelJoint``];
- ``leaf_hinge`` hinge, aluminum (p. 8-6) [``CatalogHinge``];
- ``cover_strip`` cover profiles (p. 2-84), ``rim_strip`` mounting rim
  profiles (p. 7-2), ``rubber_strip`` rubber profile (p. 2-87) [``SlotStrip``];
- ``bow_handle`` bow-type handle (p. 8-23) [``BowHandle``];
- ``magnet_catch`` magnet catch (p. 9-6) [``MagnetCatch``];
- ``leveling_foot`` leveling foot / modular spindle + base plate
  (p. 6-2 .. 6-5) [``ModularFoot``];
- ``floor_base`` base plate, steel (p. 6-8) [``FloorBase``];
- ``plate_castor`` roller with mounting flange (p. 6-24) [``PlateCastor``];
- ``cable_duct`` cable duct PVC (p. 11-2) [``CableDuct``].

Cam roller guide LF6S (p. 13-6 .. 13-10) is drawn by ``guides.CamRollerGuide``.
"""

from __future__ import annotations

from ..catalog import ConnectorSpec

MGE = "https://docs.rs-online.com/4b0e/A700000009494056.pdf"

_W8, _W10 = 16.5, 19.4  # twist-in T-nut widths, MGE p. 3-4
_BLOCK_W = (
    "Estimated: width across the slot not printed; drawn as the twist-in T-nut "
    "of the same slot (p. 3-4: 16.5 / 19.4 mm)"
)
_BLOCK_CH = "Estimated: lower-edge chamfer per side, as the twist-in T-nut"
_SPRING = (
    "Estimated: the spring is drawn as a thrust ball on the block's top face "
    "(the drawing shows a leaf spring, not dimensioned)"
)
_TBOLT_HEAD = (
    "Estimated: hammer head width / length / thickness not printed; drawn as "
    "the twist-in T-nut of the same slot (p. 3-4)"
)
_QC = (
    "Estimated: housing (hammer head) length / height and sleeve length not "
    "printed; housing = twist-in T-nut of the slot, sleeve = half the butting "
    "profile's pitch"
)
_CB_HEAD = (
    "Estimated: head diameter / height not printed; head fills the slot "
    "chamber (undercut - 2 mm, chamber depth - 1 mm)"
)
_C45 = (
    "Estimated: the side outline between the printed base length (square + "
    "printed offset) and the 45-degree face length is a straight chamfer; "
    "rear height = face top + 0.35 x square"
)
_JOINT = (
    "Estimated: knuckle diameter (0.7 x square) and the halves' wall; the "
    "catalog prints the square and the overall length"
)
_HINGE = (
    "Estimated: knuckle diameter (12 mm, top of knuckle at 12 mm printed) "
    "read as 12; leaf thickness 5 mm printed"
)
_STRIP = (
    "Estimated: cross-section not dimensioned; cap = slot opening + 2 mm, "
    "legs reach the lip underside"
)
_RIM = (
    "Estimated: U cross-section; the catalog prints the panel thickness range "
    "s and the insertion allowance L2 - L1"
)
_HANDLE = "Estimated: grip cross-section (14 x 26 mm rounded) not dimensioned"
_MAGNET = (
    "Estimated: housing section and magnet pocket; the catalog prints the "
    "length 48, mounting hole pitch 35, height 31 / 41 and the hole d 4"
)
_FOOT = (
    "Estimated: base plate profile (crowned top) and the hex nut on the spindle; "
    "D, M, L, V and the 18 mm base plate height are printed"
)
_BASE = (
    "Estimated: profile position on the plate (centred across, flange at the "
    "printed 35 / 32.5 mm) and the flange's slot length"
)
_CASTOR = "Estimated: tyre width (30 / 36 mm), fork and swivel housing shape"
_DUCT = (
    "Estimated: wall thickness (outer - inner) / 2, clip foot width (slot "
    "opening - 0.4) and depth (the lip)"
)


def _spec(pn, kind, series, desc, dims, page, thread=None, approx=None, weight=None):
    return ConnectorSpec(
        part_number=pn,
        kind=kind,
        series=series,
        description=desc,
        dims=dims,
        source=f"{MGE} p. {page}",
        thread=thread,
        weight=weight,
        approximated=dict(approx or {}),
    )


def _block(pn, kind, series, desc, thread, h, h1, l, page, approx):
    w = _W8 if series == "B30-N8" else _W10
    dims = {"length": l, "width": w, "thickness": h, "boss": h1, "chamfer": 2.0}
    return _spec(pn, kind, series, desc, dims, page, thread, approx)


def _accessories() -> list[ConnectorSpec]:
    out: list[ConnectorSpec] = []
    # -- sliding blocks (p. 3-7): slot 8 h 6 h1 2 l 16; slot 10 h 10.5 h1 5 l 20
    blk = {"width": _BLOCK_W, "chamfer": _BLOCK_CH}
    for pn, s, m, h, h1, l in (
        ("3842514930", "B30-N8", "M6", 6.0, 2.0, 16.0),
        ("3842514931", "B30-N8", "M8", 6.0, 2.0, 16.0),
        ("3842528738", "B45-N10", "M6", 10.5, 5.0, 20.0),
        ("3842528735", "B45-N10", "M8", 10.5, 5.0, 20.0),
    ):
        slot = s.split("-N")[1]
        out.append(
            _block(
                pn,
                "slide_in_tnut",
                s,
                f"Sliding block {slot} mm slot {m}, steel galvanized "
                "(insert from the profile end)",
                m,
                h,
                h1,
                l,
                "3-7",
                blk,
            )
        )
    # -- swivel-in sliding blocks with spring (p. 3-9)
    spr = {**blk, "spring": _SPRING}
    for pn, s, m, h, h1, l in (
        ("3842529296", "B30-N8", "M6", 4.8, 1.0, 16.0),
        ("3842529297", "B30-N8", "M8", 4.8, 1.0, 16.0),
        ("3842529299", "B45-N10", "M6", 5.3, 1.5, 20.0),
        ("3842529300", "B45-N10", "M8", 5.3, 1.5, 20.0),
    ):
        slot = s.split("-N")[1]
        out.append(
            _block(
                pn,
                "swivel_spring_tnut",
                s,
                f"Swivel-in sliding block with spring, {slot} mm slot {m}, "
                "steel galvanized",
                m,
                h,
                h1,
                l,
                "3-9",
                spr,
            )
        )
    # -- T-bolts (p. 3-6): slot, M x L, b (thread), l (shank above the head)
    for pn, s, m, L, b, l in (
        ("3842523920", "B30-N8", "M6", 16.0, 10.0, 14.0),
        ("3842523921", "B30-N8", "M6", 20.0, 14.0, 18.0),
        ("3842523922", "B30-N8", "M6", 25.0, 18.0, 23.0),
        ("3842528715", "B45-N10", "M8", 20.0, 14.0, 14.0),
        ("3842528718", "B45-N10", "M8", 25.0, 19.0, 19.0),
        ("3842528721", "B45-N10", "M8", 30.0, 24.0, 24.0),
        ("3842528724", "B45-N10", "M8", 40.0, 22.0, 34.0),
    ):
        w, hl, ht = (_W8, 8.0, 6.0) if s == "B30-N8" else (_W10, 9.8, 5.7)
        dims = {
            "length": L,
            "thread_length": b,
            "shank": l,
            "head_width": w,
            "head_length": hl,
            "head_height": ht,
            "diameter": float(m[1:]),
        }
        out.append(
            _spec(
                pn,
                "t_bolt",
                s,
                f"T-bolt {s.split('-N')[1]} mm slot {m}x{L:g}, " "steel galvanized",
                dims,
                "3-6",
                m,
                {"head": _TBOLT_HEAD},
            )
        )
    # -- quick connectors 0° (p. 3-55): P1 slot / P2 slot, sleeve D, hole
    #    axis 18 (8 mm slot) / 22.5 (10 mm slot) from the butting end
    for pn, s1, s2, D, a, m, tq in (
        ("3842535459", "B30-N8", "B30-N8", 11.0, 18.0, "M6", 12.0),
        ("3842535464", "B30-N8", "B45-N10", 11.0, 18.0, "M6", 12.0),
        ("3842535458", "B45-N10", "B45-N10", 17.0, 22.5, "M8", 25.0),
    ):
        p2 = 30.0 if s2 == "B30-N8" else 45.0
        dims = {
            "sleeve_diameter": D,
            "hole_offset": a,
            "sleeve_length": p2 / 2,
            "torque": tq,
            "diameter": float(m[1:]),
        }
        out.append(
            _spec(
                pn,
                "quick_connector",
                s1,
                f"Quick connector 0°, {s1.split('-N')[1]}/{s2.split('-N')[1]} mm "
                f"slot, D {D:g}, steel galvanized",
                dims,
                "3-55",
                m,
                {"housing": _QC, "screw thread": "Estimated: M6 / M8 per slot"},
            )
        )
    # -- central bolts (p. 3-41): self-tapping S8x25 (8 slot, access hole D7.8),
    #    M12x30 (10 slot, D9.8; core tapped M12)
    for pn, s, des, d, L, access in (
        ("3842527174", "B30-N8", "S8x25-T40", 8.0, 25.0, 7.8),
        ("3842530235", "B45-N10", "M12x30-T50", 12.0, 30.0, 9.8),
    ):
        dims = {"diameter": d, "length": L, "access_hole": access}
        out.append(
            _spec(
                pn,
                "central_bolt",
                s,
                f"Central bolt {des}, steel galvanized",
                dims,
                "3-41",
                "M8" if d == 8.0 else "M12",
                {"head": _CB_HEAD},
            )
        )
    # -- connector 45° sets (p. 3-53): square, base offset, 45° face length
    for pn, s, sq, e, f in (
        ("3842554446", "B30-N8", 30.0, 36.2, 51.2),
        ("3842554448", "B40-N10", 40.0, 57.9, 78.1),
        ("3842554450", "B45-N10", 45.0, 62.8, 85.3),
    ):
        dims = {"square": sq, "offset": e, "face": f}
        mat = "die-cast zinc" if sq == 30 else "cast aluminum"
        out.append(
            _spec(
                pn,
                "connector_45",
                s,
                f"Connector 45° {sq:g}x{sq:g} set, " f"{mat}, signal gray",
                dims,
                "3-53",
                "M6" if sq == 30 else "M8",
                {"outline": _C45},
            )
        )
    # -- joints (p. 4-5, 4-6): square, overall length; swivel range 180°
    for pn, s, sq, L, page in (
        ("3842543401", "B40-N10", 40.0, 68.0, "4-5"),
        ("3842543403", "B45-N10", 45.0, 73.0, "4-6"),
    ):
        out.append(
            _spec(
                pn,
                "swivel_joint",
                s,
                f"Joint {sq:g}x{sq:g}, die-cast aluminum, "
                "180° swivel range, 15° graduation",
                {"square": sq, "length": L, "range": 180.0},
                page,
                "M8",
                {"knuckle": _JOINT},
            )
        )
    # -- hinges, aluminum (p. 8-6): P1 = P2, A = B, a = b; 45 long, 23 hole pitch
    for pn, s, p, A, a, m in (
        ("3842544527", "B30-N8", 30.0, 28.0, 17.5, "M6"),
        ("3842544530", "B40-N10", 40.0, 37.0, 22.5, "M6"),
        ("3842544531", "B45-N10", 45.0, 40.0, 25.0, "M6"),
    ):
        dims = {
            "length": 45.0,
            "leaf": A,
            "thickness": 5.0,
            "knuckle": 12.0,
            "hole_offset": a,
            "hole_pitch": 23.0,
            "hole": 6.6,
        }
        out.append(
            _spec(
                pn,
                "leaf_hinge",
                s,
                f"Hinge, aluminum {p:g}/{p:g}, die-cast "
                "aluminum nickel-plated, DIN 7991 M6 screws",
                dims,
                "8-6",
                m,
                {"knuckle": _HINGE},
            )
        )
    # -- slot strips: cover profiles (p. 2-84), mounting rim (p. 7-2),
    #    rubber profile (p. 2-87). ``panel_min`` / ``panel_max`` for panels,
    #    ``allowance`` = L2 - L1.
    for pn, s, desc, shape, dims, page in (
        (
            "3842523256",
            "B30-N8",
            "Cover profile, 8 mm slot, aluminum anodized",
            "cover",
            {},
            "2-84",
        ),
        (
            "3842548878",
            "B30-N8",
            "Cover profile, 8 mm slot, PP signal gray",
            "cover",
            {},
            "2-84",
        ),
        (
            "3842523258",
            "B45-N10",
            "Cover profile, 10 mm slot, aluminum anodized",
            "cover",
            {},
            "2-84",
        ),
        (
            "3842555274",
            "B30-N8",
            "Mounting rim profile, 8 mm slot, PP signal gray",
            "rim",
            {"panel_min": 2.0, "panel_max": 6.0, "allowance": 14.4},
            "7-2",
        ),
        (
            "3842555276",
            "B45-N10",
            "Mounting rim profile, 10 mm slot, PP signal gray",
            "rim",
            {"panel_min": 2.0, "panel_max": 6.0, "allowance": 21.4},
            "7-2",
        ),
        (
            "3842537135",
            "B45-N10",
            "Rubber profile, 10 mm slot, EPDM",
            "rubber",
            {},
            "2-87",
        ),
    ):
        out.append(
            _spec(
                pn,
                f"{shape}_strip",
                s,
                desc,
                dict(dims),
                page,
                None,
                {"section": _RIM if shape == "rim" else _STRIP},
            )
        )
    # -- bow-type handles (p. 8-23): width x length x height, hole pitch
    for pn, W, L, H, c in (
        ("3842554718", 26.0, 133.0, 50.0, 116.0),
        ("3842554720", 26.0, 195.0, 58.0, 179.0),
    ):
        out.append(
            _spec(
                pn,
                "bow_handle",
                "B45-N10",
                f"Bow-type handle {W:g}x{L:g}x{H:g}, " "PA signal gray, 8 / 10 mm slot",
                {"width": W, "length": L, "height": H, "centers": c, "hole": 6.4},
                "8-23",
                "M6",
                {"grip": _HANDLE},
            )
        )
    # -- magnet catch 8 / 10 (p. 9-6), FC = 40 N
    out.append(
        _spec(
            "3842555568",
            "magnet_catch",
            "B45-N10",
            "Magnet catch, 8 / 10 mm slot, PA signal gray, with counterpiece "
            "(FC 40 N)",
            {
                "length": 48.0,
                "centers": 35.0,
                "width": 14.0,
                "height": 21.0,
                "hole": 4.0,
                "force": 40.0,
            },
            "9-6",
            "M4",
            {"housing": _MAGNET},
        )
    )
    # -- leveling feet (p. 6-5 assembled; p. 6-2 / 6-3 modular)
    for pn, desc, m, D, L, V, page in (
        (
            "3842511893",
            "Leveling foot M12, D58 (assembled, 5°)",
            "M12",
            58.0,
            85.0,
            30.0,
            "6-5",
        ),
        (
            "3842537222+3842538677",
            "Modular leveling foot: spindle M12x85 + base " "plate D59 die-cast zinc",
            "M12",
            59.0,
            85.0,
            30.0,
            "6-2 / 6-3",
        ),
        (
            "3842537222+3842538678",
            "Modular leveling foot: spindle M12x85 + base " "plate D79 die-cast zinc",
            "M12",
            79.0,
            85.0,
            30.0,
            "6-2 / 6-3",
        ),
    ):
        out.append(
            _spec(
                pn,
                "leveling_foot",
                "B45-N10",
                desc,
                {"pad": D, "length": L, "adjust": V, "base_height": 18.0},
                page,
                m,
                {"base": _FOOT},
            )
        )
    # -- floor-fixing base plates, steel (p. 6-8): 110 x 110 x 4, holes d13
    #    on 85, upright 75 high beside the profile
    for pn, s, sq, edge in (
        ("3842542667", "B40-N10", 40.0, 35.0),
        ("3842536581", "B45-N10", 45.0, 32.5),
    ):
        out.append(
            _spec(
                pn,
                "floor_base",
                s,
                f"Base plate, steel {sq:g}x{sq:g}, " "galvanized (floor fixing)",
                {
                    "plate": 110.0,
                    "thickness": 4.0,
                    "pitch": 85.0,
                    "hole": 13.0,
                    "upright": 75.0,
                    "upright_width": sq,
                    "edge": edge,
                    "slot_width": 8.7,
                    "square": sq,
                },
                "6-8",
                "M8",
                {"layout": _BASE},
            )
        )
    # -- rollers with mounting flange (p. 6-24): plate 100 x 85, holes d9 on
    #    80 x 60; F, D, h, a (swivel envelope) and b (36 / 40 +-2, read as
    #    the swivel trail) printed
    for pn, desc, swivel, D, h, a, b, tyre in (
        (
            "3842259790",
            "Castor wheel with lock D100, mounting flange",
            1.0,
            100.0,
            125.0,
            113.0,
            36.0,
            30.0,
        ),
        (
            "3842259791",
            "Castor wheel with lock D125, mounting flange",
            1.0,
            125.0,
            150.0,
            123.0,
            40.0,
            36.0,
        ),
        (
            "3842259792",
            "Trestle roller D100, mounting flange",
            0.0,
            100.0,
            125.0,
            0.0,
            0.0,
            30.0,
        ),
    ):
        out.append(
            _spec(
                pn,
                "plate_castor",
                "B45-N10",
                desc,
                {
                    "wheel": D,
                    "height": h,
                    "offset": b,
                    "envelope": a,
                    "tyre": tyre,
                    "plate_x": 100.0,
                    "plate_y": 85.0,
                    "plate_t": 3.0,
                    "pitch_x": 80.0,
                    "pitch_y": 60.0,
                    "hole": 9.0,
                    "swivel": swivel,
                },
                "6-24",
                "M8",
                {
                    "tyre": _CASTOR,
                    "plate_t": "Estimated: sheet steel 3 mm",
                    "offset": "printed b (36 / 40 +-2 mm) read as the swivel trail",
                },
            )
        )
    # -- cable ducts PVC (p. 11-2): outer W x H, inner w x h, clip into 10 slot
    for pn, desc, W, H, w, h in (
        (
            "3842532363",
            "Cable duct 40x40, PVC black, 10 mm slot",
            40.0,
            40.0,
            35.8,
            35.4,
        ),
        (
            "3842523014",
            "Cable duct 45x45, PVC black, 10 mm slot",
            45.0,
            44.5,
            40.6,
            41.2,
        ),
    ):
        out.append(
            _spec(
                pn,
                "cable_duct",
                "B45-N10",
                desc,
                {"width": W, "height": H, "inner_width": w, "inner_height": h},
                "11-2",
                None,
                {"wall": _DUCT},
            )
        )
    return out


ACCESSORIES = _accessories()
