#!/usr/bin/env python3
"""Builds tools/glyph_sources/custom/star-inset.svg: a five-point star whose inside is an inset outline star.

The glyph is an outer star ring, a transparent gap of the same width and a smaller solid star inside it (even-odd path). Needs shapely.
"""
import math
import os

from shapely.geometry import Polygon

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "glyph_sources", "custom", "star-inset.svg")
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


def main():
    outer = star().buffer(-ROUND).buffer(ROUND, quad_segs=12)
    gap_in = outer.buffer(-STEP, join_style=2)
    inner = gap_in.buffer(-STEP, join_style=2).buffer(-0.3).buffer(0.3, quad_segs=12)
    shape = outer.difference(gap_in.difference(inner))
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill-rule="evenodd" d="%s"/></svg>\n' % path_of(shape))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
