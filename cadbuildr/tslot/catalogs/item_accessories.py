"""item Industrietechnik accessories for Line 8 (merged into ``catalog="item"``).

Every number is read from item's product data sheets,
``https://cdn.item24.com/product-assets/DOK_PROD_<id>_%23SEN_%23AIN_%23V1.pdf``
(``<id>`` = the last five digits of the article number; a few sheets exist
only in German, ``%23SDE``), or, where item publishes no sheet, from the
product page's "Technical Data" (``https://www.item24.com/en-gb/...-<id>``),
and the Roller Guide documents (``DOK_DATA_rollenfuehrung`` "Guide
Alternatives", ``DOK_MONT_Rollenfuehrung-8D14``). Values a sheet does not
print are listed per row under ``approximated``. No item CAD, drawing or
image ships here.

Kinds as in ``bosch_accessories`` plus ``automatic_fastener`` /
``universal_fastener`` [``ConcealedConnector``], ``spring_tnut`` [``TNut``],
``foot_base`` [``FootBase``].
"""

from __future__ import annotations

from ..catalog import ConnectorSpec

SHEET = "https://cdn.item24.com/product-assets/DOK_PROD_{id}_%23{lang}_%23AIN_%23V1.pdf"
PAGE = "https://www.item24.com/en-gb/{slug}-{id}"
RG_DATA = "https://cdn.item24.com/product-assets/DOK_DATA_rollenfuehrung_%23SEN_%23AIN_%23V4.pdf"


def sheet(article: str, lang: str = "SEN") -> str:
    a = article.split(".")
    return SHEET.format(id=str(int(a[2] + a[3])), lang=lang)


_BRACKET_T = (
    "Estimated: die-cast wall thickness (4.5 mm) and heel fillet; the sheet "
    "gives the outer size and the hole positions"
)
_AUTO = (
    "Estimated: fastener body is a 12 mm threaded sleeve 31 mm long (both "
    "printed) drawn without its thread; head fills the groove neck"
)
_UNIV = (
    "Estimated: the fastener's clamp tongue (8 mm printed) is drawn as a "
    "plain block under the lips"
)
_HINGE = (
    "Estimated: leaf width from the pin (14.5 printed), knuckle d 7.5 "
    "(printed), leaves stacked along the pin (42 + 40 of 85 printed, 3 mm gap)"
)
_SEAL = (
    "Estimated: lip section not dimensioned (TPE, 50 g/m); the insertion "
    "allowance per side = groove depth - 1 mm (12.25 - 1)"
)
_MAGNET = (
    "Estimated: the housing is drawn at its smallest X / Y / Z (14 x 20 x 15 "
    "of the 14..22 x 20..40 x 15..27.5 adjustable range on the product page)"
)
_FOOT = (
    "Estimated: foot plate profile (crowned), the hinge ball; D, M, spindle "
    "length, nut A/F and the max. height are printed"
)
_CASTOR = "Estimated: fork and swivel housing shape"
_DUCT = "Estimated: lip snap beads on the U-profile legs not drawn"


def _spec(pn, kind, desc, dims, thread=None, approx=None, weight=None, src=None):
    return ConnectorSpec(
        part_number=pn,
        kind=kind,
        series="L8",
        description=desc,
        dims=dims,
        source=src or sheet(pn),
        thread=thread,
        weight=weight,
        approximated=dict(approx or {}),
    )


def _accessories() -> list[ConnectorSpec]:
    out = [
        # -- T-Slot Nut 8 St M6 with spring-mounted thrust piece (0.0.026.23)
        _spec(
            "0.0.026.23",
            "spring_tnut",
            "T-Slot Nut 8 St M6, bright zinc-plated (spring-mounted thrust piece)",
            {"length": 23.0, "width": 13.8, "thickness": 7.3, "boss": 1.0},
            "M6",
            {"boss": "Estimated: domed top riding in the groove neck"},
            0.010,
        ),
        # -- fastening sets
        _spec(
            "0.0.388.08",
            "automatic_fastener",
            "Automatic-Fastening Set 8, bright zinc-plated (Automatic Fastener 8, "
            "DIN 912 M6x40, T-Slot Nut V 8 St M6)",
            {
                "body_diameter": 12.0,
                "body_length": 31.0,
                "diameter": 6.0,
                "length": 40.0,
                "torque": 14.0,
            },
            "M6",
            {"body": _AUTO},
            0.035,
        ),
        _spec(
            "0.0.026.92",
            "universal_fastener",
            "Universal-Fastening Set 8, bright zinc-plated (Universal Fastener 8 "
            "die-cast zinc, ISO 7380 M8x30, T-Slot Nut 8 St M8)",
            {
                "body_diameter": 20.0,
                "body_length": 33.5,
                "body_width": 16.0,
                "tongue": 8.0,
                "diameter": 8.0,
                "length": 30.0,
                "torque": 25.0,
                "access_hole": 20.0,
            },
            "M8",
            {"tongue": _UNIV},
            0.041,
        ),
        # -- angle brackets Zn (0.0.411.24, 0.0.411.32 set) and Al (0.0.642.54)
        _spec(
            "0.0.411.24",
            "gusset_bracket",
            "Angle Bracket 8 40x40 Zn, white aluminium (RAL 9006)",
            {
                "leg": 40.0,
                "width": 40.0,
                "thickness": 4.5,
                "hole": 8.2,
                "holes": (20.0,),
            },
            "M8",
            {"thickness": _BRACKET_T},
            0.119,
            sheet("0.0.411.24", "SDE"),
        ),
        _spec(
            "0.0.411.32",
            "gusset_bracket",
            "Angle Bracket Set 8 80x80 (die-cast zinc, 4 x ISO 7380 M8x18, "
            "washers, T-Slot Nuts)",
            {
                "leg": 80.0,
                "width": 80.0,
                "thickness": 6.0,
                "hole": 9.0,
                "holes": (40.0,),
                "rows": (-20.0, 20.0),
            },
            "M8",
            {
                "thickness": _BRACKET_T,
                "holes": "drawing dims 20 / 40 read as "
                "hole rows at +-20 across, 40 along the leg",
            },
            0.391,
        ),
        _spec(
            "0.0.642.54",
            "gusset_bracket",
            "Automatic Angle Bracket Set 8 40x40 Al (die-cast Al, 2 automatic "
            "T-slot screws M8x11)",
            {
                "leg": 40.0,
                "width": 40.0,
                "thickness": 4.0,
                "hole": 8.0,
                "holes": (20.0,),
            },
            "M8",
            {"thickness": _BRACKET_T},
            0.087,
        ),
        # -- Hinge 8 Al FP4, light duty (0.0.488.96)
        _spec(
            "0.0.488.96",
            "leaf_hinge",
            "Hinge 8 Al FP4, light duty (2 leaves Al anodized, T-Slot Nut V 8 "
            "St M6, DIN 7991 M6x14)",
            {
                "length": 85.0,
                "leaf": 14.5,
                "thickness": 3.8,
                "knuckle": 7.5,
                "hole_offset": 14.5,
                "hole_pitch": 0.0,
                "hole": 6.6,
                "stacked": 1.0,
            },
            "M6",
            {"leaf": _HINGE},
            0.096,
        ),
        # -- cover profile Al (0.0.452.03) and double-lip seal (0.0.495.06)
        _spec(
            "0.0.452.03",
            "cover_strip",
            "Cover Profile 8 Al, natural",
            {"width": 9.7, "depth": 4.0},
            None,
            {},
            0.032,
        ),
        _spec(
            "0.0.495.06",
            "seal_strip",
            "Double-Lip Seal 8 4-6mm, black TPE (panel elements in the groove)",
            {"panel_min": 4.0, "panel_max": 6.0, "allowance": 22.5},
            None,
            {"section": _SEAL},
            0.050,
            PAGE.format(slug="double-lip-seal-8-4-6mm-black", id="49506"),
        ),
        # -- Magnetic Catch 8 (0.0.196.48): F1 30 N / F2 45 N
        _spec(
            "0.0.196.48",
            "magnet_catch",
            "Magnetic Catch 8, black (F 30 / 45 N)",
            {
                "length": 40.0,
                "width": 14.0,
                "height": 15.0,
                "centers": 20.0,
                "hole": 6.4,
                "force": 45.0,
            },
            "M6",
            {"housing": _MAGNET},
            0.034,
            PAGE.format(slug="magnetic-catch-8-black", id="19648"),
        ),
        # -- knuckle feet (0.0.439.29 D60 M10x75, 0.0.265.29 D80 M16x100)
        _spec(
            "0.0.439.29",
            "leveling_foot",
            "Knuckle Foot D60, M10x75, black",
            {
                "pad": 57.0,
                "length": 75.0,
                "adjust": 52.0,
                "base_height": 15.0,
                "nut": 17.0,
                "max_height": 55.0,
            },
            "M10",
            {"base": _FOOT, "base_height": "Estimated: plate height 15 mm"},
            0.140,
        ),
        _spec(
            "0.0.265.29",
            "leveling_foot",
            "Knuckle Foot D80, M16x100, black",
            {
                "pad": 76.0,
                "length": 100.0,
                "adjust": 72.0,
                "base_height": 20.0,
                "nut": 24.0,
                "max_height": 80.0,
            },
            "M16",
            {"base": _FOOT, "base_height": "Estimated: plate height 20 mm"},
            0.366,
        ),
        # -- Base Plate 8 80x40, M16 (0.0.406.33): 2 counterbored holes d 15/9
        _spec(
            "0.0.406.33",
            "foot_base",
            "Base Plate 8 80x40, M16, black (die-cast zinc)",
            {
                "length": 80.0,
                "width": 40.0,
                "thickness": 16.0,
                "pitch": 40.0,
                "hole": 9.0,
                "counterbore": 15.0,
            },
            "M16",
            {"counterbore depth": "Estimated: 8.5 mm (head of DIN 912 M8)"},
            0.241,
        ),
        # -- castors with mounting plate (0.0.667.18 / .20 140x110, 0.0.420.12 D75)
        _spec(
            "0.0.667.18",
            "plate_castor",
            "Castor D100 swivel with double-brake 140x110 (TPU, 200 kg)",
            {
                "wheel": 100.0,
                "height": 130.0,
                "offset": 35.0,
                "tyre": 32.0,
                "plate_x": 140.0,
                "plate_y": 110.0,
                "plate_t": 3.5,
                "pitch_x": 105.0,
                "pitch_y": 80.0,
                "hole": 11.0,
                "swivel": 1.0,
            },
            "M10",
            {"housing": _CASTOR},
            1.4,
        ),
        _spec(
            "0.0.667.20",
            "plate_castor",
            "Castor D100 fixed 140x110 (TPU, 200 kg)",
            {
                "wheel": 100.0,
                "height": 130.0,
                "offset": 0.0,
                "tyre": 32.0,
                "plate_x": 140.0,
                "plate_y": 110.0,
                "plate_t": 2.5,
                "pitch_x": 105.0,
                "pitch_y": 80.0,
                "hole": 11.0,
                "swivel": 0.0,
            },
            "M10",
            {"housing": _CASTOR},
            0.8,
        ),
        _spec(
            "0.0.420.12",
            "plate_castor",
            "Castor D75 fixed (narrow screw-on plate with anti-torsion block)",
            {
                "wheel": 75.0,
                "height": 97.0,
                "offset": 0.0,
                "tyre": 23.5,
                "plate_x": 50.0,
                "plate_y": 40.0,
                "plate_t": 5.0,
                "pitch_x": 0.0,
                "pitch_y": 0.0,
                "hole": 10.5,
                "swivel": 0.0,
                "key": 8.0,
            },
            "M8",
            {"housing": _CASTOR, "plate_t": "printed 5 read as plate thickness"},
            0.26,
        ),
        # -- conduit (cable duct) U 40x40 E + lid D40 E (0.0.452.20, 0.0.452.09)
        _spec(
            "0.0.452.20",
            "cable_duct",
            "Conduit Profile U 40x40 E + Lid Profile D40 E (0.0.452.09), natural",
            {
                "width": 40.0,
                "height": 37.0,
                "wall": 1.5,
                "lid": 9.5,
                "inner_bottom": 28.0,
            },
            None,
            {"lips": _DUCT},
            0.45,
        ),
    ]
    return out


ACCESSORIES = _accessories()
