#!/usr/bin/env python3
"""Builds tools/icons/glyphs/star-inset.svg and burst-inset.svg: a shape (five-point star, comic impact burst) with an inset outline inside.

The glyph is an outer ring, a transparent gap of the same width and a smaller solid copy of the shape inside it (even-odd path). Needs shapely.
"""
import math
import os
import sys

from shapely.geometry import Polygon

GLYPHS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons", "glyphs")
# impact burst of the beat'em up icon, as points in a 100 x 100 box
BURST = "50,2 58,26 80,12 74,38 98,40 78,56 96,74 70,72 70,98 54,78 40,98 36,72 10,80 26,58 4,42 30,38 20,14 42,28"
RADIUS = 11.6      # circumradius of the outer star, in a 24 x 24 box
RATIO = 0.5        # inner / outer radius of the star polygon
STEP = 1.2         # width of the ring and of the gap
ROUND = 0.6        # corner rounding of the outer star


def star():
    """Regular five-point star polygon centred in the 24 x 24 box (a bit lower, so that it looks centred)."""
    points = []
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        radius = RADIUS if i % 2 == 0 else RADIUS * RATIO
        points.append((12 + radius * math.cos(angle), 12.6 + radius * math.sin(angle)))
    return Polygon(points)


def path_of(geom):
    """SVG path data of a (multi)polygon, holes included."""
    polygons = geom.geoms if hasattr(geom, "geoms") else [geom]
    parts = []
    for poly in polygons:
        for ring in [poly.exterior, *poly.interiors]:
            coords = list(ring.coords)
            parts.append("M" + " L".join("%.3f %.3f" % c for c in coords[:-1]) + "Z")
    return " ".join(parts)


def burst():
    """The impact burst scaled into the 24 x 24 box, centred on its bounding box."""
    pairs = [tuple(float(v) for v in item.split(",")) for item in BURST.split()]
    poly = Polygon(pairs)
    x0, y0, x1, y1 = poly.bounds
    scale = 23.2 / max(x1 - x0, y1 - y0)
    return Polygon([(12 + (x - (x0 + x1) / 2) * scale, 12 + (y - (y0 + y1) / 2) * scale) for x, y in pairs])


def build(shape_in, name):
    """Write GLYPHS/<name>.svg for a polygon."""
    outer = shape_in.buffer(-ROUND).buffer(ROUND, quad_segs=12)
    gap_in = outer.buffer(-STEP, join_style=2)
    inner = gap_in.buffer(-STEP, join_style=2).buffer(-0.3).buffer(0.3, quad_segs=12)
    shape = outer.difference(gap_in.difference(inner))
    out = os.path.join(GLYPHS, name + ".svg")
    with open(out, "w", encoding="utf-8") as handle:
        handle.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill-rule="evenodd" d="%s"/></svg>\n' % path_of(shape))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import normalize_glyphs   # pylint: disable=import-outside-toplevel
    normalize_glyphs.main_files([out], force=True)
    print("wrote", out)


def main():
    build(star(), "star-inset")
    build(burst(), "burst-inset")


if __name__ == "__main__":
    main()
