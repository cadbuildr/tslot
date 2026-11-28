"""Trace vendor profile drawings and write the section data modules.

    python scripts/measure_sections.py 8020  <catalog.pdf> cadbuildr/tslot/catalogs/c8020_sections.py
    python scripts/measure_sections.py bosch <mge.pdf>     cadbuildr/tslot/catalogs/bosch_sections.py
    python scripts/measure_sections.py item  <pdf folder>  cadbuildr/tslot/catalogs/item_sections.py

Sources (vector PDFs published by the vendors; never committed here):

- ``8020``: 80/20's full product catalog
  https://downloads.8020.net/downloads/misc/download/id/374 (Aug 2024).
- ``bosch``: Bosch Rexroth "Basic Mechanic Elements" MGE 14.0 catalog,
  3 842 540 392 (2019-07), hosted by RS at
  https://docs.rs-online.com/4b0e/A700000009494056.pdf.
- ``item``: item Industrietechnik product data sheets,
  ``https://cdn.item24.com/product-assets/DOK_PROD_<id>_%23SEN_%23AIN_%23V1.pdf``
  (``<id>`` = the article number's last five digits, e.g. 2633 for
  0.0.026.33), saved in the folder as ``prod<id>.pdf``.

Each drawing's path segments are chained end to end into closed loops
(whatever their order in the file), scaled so the outline's bounding box is
exactly the nominal width x height, simplified (Douglas-Peucker, 0.1 mm)
and written in mm, CCW, origin at the centre. The script prints the traced
area / Ix / Iy against the published values; the tests check them again.
Requires ``pymupdf`` (not a library dependency).
"""

import os
import sys

import numpy as np
import pymupdf

IN = 25.4

SOURCES = {
    "8020": "https://downloads.8020.net/downloads/misc/download/id/374",
    "bosch": "https://docs.rs-online.com/4b0e/A700000009494056.pdf",
    "item": "https://cdn.item24.com/product-assets/DOK_PROD_<id>_%23SEN_%23AIN_%23V1.pdf",
}

# key: (page | item sheet id, selector, width, height, unit, area, Ix, Iy)
#   selector: "top" / "bottom" / None — 80/20 stroke drawings by position;
#             "fill" — the filled drawing whose traced area best matches.
#   units: in / in2 / in4, or mm / cm2 / cm4. Ix is about the u (width)
#   axis of the profile standing as width x height (portrait); a landscape
#   drawing is turned a quarter turn first.
PROFILES = {
    "8020": {
        "1010": (47, "bottom", 1, 1, "in", 0.435, 0.0442, 0.0442),
        "1020": (56, None, 1, 2, "in", 0.787, 0.3078, 0.0833),
        "1030": (58, None, 1, 3, "in", 1.140, 0.9711, 0.1238),
        "2020": (60, None, 2, 2, "in", 1.228, 0.5509, 0.5509),
        "1515": (65, "bottom", 1.5, 1.5, "in", 1.152, 0.2542, 0.2542),
        "1530": (80, None, 1.5, 3, "in", 2.077, 1.8042, 0.4824),
        "1545": (83, None, 1.5, 4.5, "in", 3.002, 5.6929, 0.7097),
        "3030": (87, None, 3, 3, "in", 3.212, 3.4133, 3.4133),
        "20-2020": (89, None, 20, 20, "mm", 1.591, 0.6826, 0.6826),
        "20-2040": (90, None, 20, 40, "mm", 2.750, 4.5357, 1.2133),
        "20-4040": (91, None, 40, 40, "mm", 4.227, 7.8219, 7.8219),
        "25-2525": (92, "top", 25, 25, "mm", 2.746, 1.7726, 1.7726),
        "30-3030": (101, "top", 30, 30, "mm", 3.144, 2.7221, 2.7221),
        "40-4040": (107, "top", 40, 40, "mm", 8.742, 13.7870, 13.7870),
        "45-4545": (129, "bottom", 45, 45, "mm", 7.587, 13.9604, 13.9604),
        # Nov-27 wave: light and multi-cell profiles. 80/20 prints 30-3060's
        # IX / IY about the other axes; listed here with Ix about u.
        # 40-4080-Lite (p. 116) and 45-9090 (p. 131) do not trace cleanly
        # (paths overlap): left out of the catalog until they do.
        "1515-Lite": (64, "bottom", 1.5, 1.5, "in", 0.896, 0.1853, 0.1853),
        "1530-Lite": (78, None, 1.5, 3, "in", 1.722, 1.3847, 0.3935),
        "30-3060": (104, None, 30, 60, "mm", 5.928, 19.6933, 5.4332),
        "30-6060": (105, None, 60, 60, "mm", 9.299, 36.3307, 36.3307),
        "40-4040-Lite": (106, "bottom", 40, 40, "mm", 6.608, 9.3983, 9.3983),
        "40-4080": (117, None, 40, 80, "mm", 15.332, 97.6617, 25.2917),
        "40-8080": (123, None, 80, 80, "mm", 23.573, 171.6341, 171.6341),
        "40-8080-Lite": (124, None, 80, 80, "mm", 20.260, 137.7456, 137.7456),
        "45-4545-Lite": (129, "top", 45, 45, "mm", 5.167, 9.2029, 9.2029),
        "45-4590": (130, None, 45, 90, "mm", 12.615, 104.2072, 25.2637),
    },
    # MGE 14.0 technical data table, catalog p. 2-3 to 2-5 (A, Ix, Iy to
    # 2-3 significant digits); drawing on PDF page = catalog page 2-N + 16.
    # (80x80L p. 2-32 does not trace cleanly: left out.)
    "bosch": {
        "3842990720": (32, "fill", 30, 30, "mm", 3.1, 2.8, 2.8),
        "3842992457": (35, "fill", 30, 60, "mm", 5.5, 19.6, 5.1),
        "3842993120": (41, "fill", 40, 40, "mm", 5.6, 9.1, 9.1),
        "3842993130": (45, "fill", 40, 80, "mm", 9.9, 63.4, 17.3),
        "3842992425": (51, "fill", 45, 45, "mm", 6.0, 11.7, 11.7),
        "3842990520": (55, "fill", 45, 45, "mm", 7.5, 13.8, 13.8),
        "3842992432": (57, "fill", 45, 90, "mm", 11.3, 82.0, 23.6),
        "3842990300": (59, "fill", 45, 90, "mm", 15.4, 124.6, 32.8),
        "3842992415": (61, "fill", 90, 90, "mm", 24.1, 211.1, 211.1),
    },
    # item product data sheets, "Properties" (Ix / Iy swapped to Ix about u)
    # (Profile 8 80x80, sheet 2627, does not trace cleanly: left out.)
    "item": {
        "0.0.370.03": (37003, "fill", 20, 20, "mm", 1.80, 0.72, 0.72),
        "0.0.370.04": (37004, "fill", 20, 40, "mm", 3.32, 5.14, 1.41),
        "0.0.419.01": (41901, "fill", 30, 30, "mm", 4.67, 4.15, 4.15),
        "0.0.419.06": (41906, "fill", 30, 30, "mm", 3.43, 2.90, 2.90),
        "0.0.419.02": (41902, "fill", 30, 60, "mm", 8.47, 29.30, 7.92),
        "0.0.026.03": (2603, "fill", 40, 40, "mm", 9.16, 13.96, 13.96),
        "0.0.026.33": (2633, "fill", 40, 40, "mm", 6.46, 9.00, 9.00),
        "0.0.026.04": (2604, "fill", 40, 80, "mm", 16.76, 101.19, 26.87),
        "0.0.026.34": (2634, "fill", 40, 80, "mm", 11.38, 69.54, 16.60),
    },
}


def segments(items):
    """Every drawing item as a polyline (lines, cubic Beziers, rectangles)."""
    out = []
    for it in items:
        if it[0] == "l":
            out.append([np.array([it[1].x, it[1].y]), np.array([it[2].x, it[2].y])])
        elif it[0] == "c":
            p0, p1, p2, p3 = (np.array([q.x, q.y]) for q in it[1:5])
            t = np.linspace(0, 1, 9)[:, None]
            curve = (
                (1 - t) ** 3 * p0
                + 3 * (1 - t) ** 2 * t * p1
                + 3 * (1 - t) * t**2 * p2
                + t**3 * p3
            )
            out.append(list(curve))
        elif it[0] == "re":
            r = it[1]
            corners = ((r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1))
            pts = [np.array(p, dtype=float) for p in corners]
            out.append(pts + [pts[0]])
    return out


def chain(segs, tol=0.02):
    """Join polylines end to end into closed loops, whatever their order."""
    used = [False] * len(segs)
    loops = []
    for i, s in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        cur = list(s)
        while np.linalg.norm(cur[0] - cur[-1]) > tol:
            best, bd, rev = None, tol * 5, False
            for j, q in enumerate(segs):
                if used[j]:
                    continue
                for d, r in (
                    (np.linalg.norm(q[0] - cur[-1]), False),
                    (np.linalg.norm(q[-1] - cur[-1]), True),
                ):
                    if d < bd:
                        best, bd, rev = j, d, r
            if best is None:
                break
            used[best] = True
            q = segs[best][::-1] if rev else segs[best]
            cur.extend(q[1:])
        if np.linalg.norm(cur[0] - cur[-1]) <= tol * 5 and len(cur) > 3:
            loops.append(np.array(cur[:-1]))
    return loops


def in_order(segs, tol=1e-4):
    """Loops as the path lists them: a new loop starts at every jump."""
    loops, cur = [], []
    for seg in segs:
        if cur and np.linalg.norm(cur[-1] - seg[0]) > tol:
            loops.append(cur)
            cur = []
        cur.extend(seg if not cur else seg[1:])
    if cur:
        loops.append(cur)
    out = []
    for lp in loops:
        a = np.array(lp)
        if len(a) > 3:
            if np.linalg.norm(a[0] - a[-1]) < 1e-3:
                a = a[:-1]
            out.append(a)
    return out


def dp(pts, tol):
    """Douglas-Peucker on a closed loop."""

    def rec(p):
        if len(p) < 3:
            return list(p)
        a, b = p[0], p[-1]
        ab = b - a
        n = np.linalg.norm(ab)
        if n < 1e-12:
            d = np.linalg.norm(p - a, axis=1)
        else:
            q = p - a
            d = np.abs(ab[0] * q[:, 1] - ab[1] * q[:, 0]) / n
        i = int(np.argmax(d))
        if d[i] > tol:
            return rec(p[: i + 1])[:-1] + rec(p[i:])
        return [a, b]

    i = int(np.argmax(np.linalg.norm(pts - pts[0], axis=1)))
    half1 = rec(np.vstack([pts[: i + 1]]))
    half2 = rec(np.vstack([pts[i:], pts[:1]]))
    return np.array(half1[:-1] + half2[:-1])


def props(pts):
    """(area, Ix, Iy) of a closed polygon about the origin (signed)."""
    x, y = pts[:, 0], pts[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    c = x * y1 - x1 * y
    return (
        c.sum() / 2,
        ((y * y + y * y1 + y1 * y1) * c).sum() / 12,
        ((x * x + x * x1 + x1 * x1) * c).sum() / 12,
    )


def section(paths, W, H, rotate=False, method=chain):
    """Outer loop + holes (mm, CCW, centred) from a drawing's paths:
    ``method`` (:func:`in_order` or :func:`chain`) turns segments into loops."""
    loops = [lp for d in paths for lp in method(segments(d["items"]))]
    loops = [np.column_stack([lp[:, 0], -lp[:, 1]]) for lp in loops]  # y up
    if rotate:
        loops = [np.column_stack([-lp[:, 1], lp[:, 0]]) for lp in loops]
    oi = int(np.argmax([abs(props(lp)[0]) for lp in loops]))
    lo, hi = loops[oi].min(0), loops[oi].max(0)
    mid, scale = (lo + hi) / 2, np.array([W, H]) / (hi - lo)
    loops = [dp((lp - mid) * scale, 0.1) for lp in loops]
    loops = [lp[::-1] if props(lp)[0] < 0 else lp for lp in loops]
    outer = loops[oi]
    # drop repeats (a fill and a stroke of the same loop) and specks
    holes, seen = [], []
    for i, lp in enumerate(loops):
        a = props(lp)[0]
        if i == oi or a < 0.05:
            continue
        c = lp.mean(0)
        if any(
            abs(a - sa) < 0.02 * a and np.linalg.norm(c - sc) < 0.1 for sa, sc in seen
        ):
            continue
        seen.append((a, c))
        holes.append(lp)
    a_, ix_, iy_ = props(outer)
    for h in holes:
        ha, hx, hy = props(h)
        a_, ix_, iy_ = a_ - ha, ix_ - hx, iy_ - hy
    return outer, holes, (a_, ix_, iy_)


def groups_8020(pg, which):
    big = [
        d for d in pg.get_drawings() if len(d["items"]) > 40 and d["rect"].width > 50
    ]
    big.sort(key=lambda d: d["rect"].y0)
    if which == "bottom":
        big = [d for d in big if d["rect"].y0 > 380]
    elif which == "top":
        big = [d for d in big if d["rect"].y0 < 380]
    r0 = big[0]["rect"]
    # the drawing may be split in several paths at the same place
    group = [d for d in big if abs(d["rect"].y0 - r0.y0) < 30]
    box = pymupdf.Rect(group[0]["rect"])
    for d in group[1:]:
        box |= d["rect"]
    # ... and inner cavities can be paths of their own (same pen)
    inner = [
        d
        for d in pg.get_drawings()
        if d not in group
        and len(d["items"]) > 8
        and box.contains(d["rect"])
        and d.get("color") == group[0].get("color")
    ]
    return [group, group + inner]


def groups_filled(pg):
    """Each grey-filled drawing, with the grey paths inside its box."""
    ds = [d for d in pg.get_drawings() if d.get("fill") and d["rect"].width > 15]
    ds = [
        d
        for d in ds
        if max(d["fill"]) - min(d["fill"]) < 0.03 and 0.7 < d["fill"][0] < 0.95
    ]
    ds.sort(key=lambda d: -d["rect"].width * d["rect"].height)
    groups = []
    for d in ds:
        for g in groups:
            if g[0]["rect"].contains(d["rect"]):
                g.append(d)
                break
        else:
            groups.append([d])
    return groups


def fmt(lp):
    return "(" + ", ".join(f"({x:.3f}, {y:.3f})" for x, y in lp) + ",)"


def main(vendor, src, out):
    lines = [
        f'"""{vendor} profile cross-sections traced from the vendor\'s published',
        "drawings by ``scripts/measure_sections.py`` (the PDFs are not stored here).",
        "",
        "Each entry: ``outer`` loop and ``holes`` (bores, core and web cavities),",
        "CCW, in mm, origin at the profile centre, u (width) along x, v (height)",
        "along y; ``page`` of the source; ``area`` / ``ix`` / ``iy`` as traced",
        '(mm², mm⁴), checked against the published values in the tests."""',
        "",
        f"SOURCE = {SOURCES[vendor]!r}",
        "",
        "# fmt: off",
        "SECTIONS = {",
    ]
    doc = None if vendor == "item" else pymupdf.open(src)
    for key, (page, sel, W, H, unit, A, Ix, Iy) in PROFILES[vendor].items():
        if vendor == "item":
            pg = pymupdf.open(os.path.join(src, f"prod{page}.pdf"))[0]
        else:
            pg = doc[page - 1]
        k = IN if unit == "in" else 1.0
        groups = groups_8020(pg, sel) if vendor == "8020" else groups_filled(pg)
        pa = A * (IN**2 if unit == "in" else 100.0) if A else None
        best = None
        for g in groups:
            r = pymupdf.Rect(g[0]["rect"])
            for d in g[1:]:
                r |= d["rect"]
            ratio = r.width / r.height
            if abs(ratio - W / H) < 0.1 * W / H:
                rotate = False
            elif abs(1 / ratio - W / H) < 0.1 * W / H:
                rotate = True
            else:
                continue
            for method in (in_order, chain):
                res = section(g, W * k, H * k, rotate, method)
                err = abs(res[2][0] / pa - 1) if pa else 0.0
                if best is None or err < best[0]:
                    best = (err, res)
        if best is None:
            raise SystemExit(f"{key}: no {W} x {H} drawing on page {page}")
        outer, holes, (a_, ix_, iy_) = best[1]
        if pa:
            pix = Ix * (IN**4 if unit == "in" else 1e4)
            piy = Iy * (IN**4 if unit == "in" else 1e4)
            print(
                f"{key}: A {a_:.1f}/{pa:.1f} ({a_ / pa - 1:+.1%}) "
                f"Ix {ix_ / pix - 1:+.1%} Iy {iy_ / piy - 1:+.1%} "
                f"pts {len(outer)}+{sum(len(h) for h in holes)}"
            )
        else:
            print(f"{key}: A {a_:.1f} Ix {ix_:.0f} Iy {iy_:.0f} (not published)")
        lines += [
            f"    {key!r}: {{",
            f'        "page": {page},',
            f'        "area": {a_:.2f},',
            f'        "ix": {ix_:.1f},',
            f'        "iy": {iy_:.1f},',
            f'        "outer": {fmt(outer)},',
            '        "holes": (',
        ]
        lines += [f"            {fmt(h)}," for h in holes]
        lines += ["        ),", "    },"]
    lines.append("}")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
