#!/usr/bin/env python3
"""Puts glyph files into the canonical form every glyph of tools/icons/glyphs/ must have, and traces multi-colour logos into one colour.

Canonical form: an SVG whose viewBox is 0 0 256 256 (marker attribute data-canvas="256"), the glyph drawn in white, centred on the canvas
(its ink bounding box is centred on 128,128) and at most 240 units wide or tall. Inside that canvas a glyph may be as big as it likes;
what matters is that it is centred. make_glyph_icons.py scales it to the icon's size class and puts the centre of the canvas on the centre
of the glyph box of the folder, so a glyph never drifts when the icons are rebuilt (and a hand-made offset inside the canvas is kept).

Usage:
  python3 tools/normalize_glyphs.py [--trace] [--force] [--simplify N] name_or_file [name_or_file ...]     (no names: every glyph)

  --trace      the file is a multi-colour logo: it is recoloured, rasterised and traced into a single simplified white path (several recolouring
               modes are tried and the one that keeps the logo most legible is kept)
  --recolour   same, but the logo keeps its own shapes (recoloured to white) instead of a traced mask; for logos whose tracing loses details
  --force      also redo files that are already canonical
  --simplify   0..3 (default 2): how much the traced outline is smoothed and reduced (0 = faithful, 3 = very simple)

Needs: pillow numpy opencv-python potracer (--trace only) and rsvg-convert.
"""
import argparse
import io
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_glyph_icons import GLYPHS, inner_and_box, luminance  # noqa: E402  pylint: disable=wrong-import-position

CANVAS = 256.0
BOX = 240.0
MARKER = 'data-canvas="256"'


def inline_css(text):
    """NanoSVG ignores <style>: copy the class rules into style attributes of the elements that use them."""
    rules = {}
    for block in re.findall(r"<style[^>]*>(.*?)</style>", text, flags=re.S):
        for names, body in re.findall(r"([^{}]+)\{([^}]*)\}", re.sub(r"/\*.*?\*/", "", block, flags=re.S)):
            for name in re.findall(r"\.([\w-]+)", names):
                rules[name] = rules.get(name, "") + body.strip().rstrip(";") + ";"
    if not rules:
        return text
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.S)

    def swap(match):
        tag = match.group(0)
        classes = re.search(r'\sclass="([^"]*)"', tag)
        if not classes:
            return tag
        css = "".join(rules.get(c, "") for c in classes.group(1).split())
        tag = tag.replace(classes.group(0), "")
        style = re.search(r'\sstyle="([^"]*)"', tag)
        if style:
            return tag.replace(style.group(0), ' style="%s;%s"' % (css, style.group(1)))
        return tag[:-2] + ' style="%s"/>' % css if tag.endswith("/>") else tag[:-1] + ' style="%s">' % css
    return re.sub(r"<[a-zA-Z][^>]*>", swap, text)


def whiten(text, mode="A"):
    """Recolour a logo SVG for a white glyph: light fills become white, dark fills become a translucent dark "hole" (so details survive);
    when the logo has no light fill at all, everything becomes white. Gradients and metadata are dropped."""
    text = re.sub(r"<\?xml[^>]*\?>", "", text)
    text = re.sub(r"<sodipodi:namedview.*?(?:/>|</sodipodi:namedview>)", "", text, flags=re.S)
    text = re.sub(r"<metadata.*?</metadata>", "", text, flags=re.S)
    # gradient fills -> the first stop colour (so that dark / light parts can still be told apart)
    first = {}
    for gid, body in re.findall(r'<(?:linear|radial)Gradient\b[^>]*?\bid="([^"]+)"[^>]*>(.*?)</(?:linear|radial)Gradient>', text, flags=re.S):
        stop = re.search(r"stop-color\s*[:=]\s*\"?(#[0-9a-fA-F]{3,6})", body)
        if stop:
            first[gid] = stop.group(1)
    text = re.sub(r"url\(#([^)]+)\)", lambda m: first.get(m.group(1), "#ffffff"), text)
    text = re.sub(r"<(?:linearGradient|radialGradient|filter|mask|pattern)\b[^>]*/>", "", text)
    text = re.sub(r"<(linearGradient|radialGradient|filter|mask|pattern)\b.*?</\1>", "", text, flags=re.S)
    text = inline_css(text)
    values = [m.group(2) for m in re.finditer(r'(fill|stroke)\s*(?:=\s*"|:\s*)([^";}]+)', text)]
    lums = [luminance(v) for v in values if v.strip() != "none" and not v.strip().startswith("url")]
    lums = [v for v in lums if v is not None]
    # the fills used by most elements are the "ink" (white); the other kind becomes the translucent dark detail
    light = sum(1 for v in lums if v >= 0.5)
    has_light = light > 0 and mode != "C"
    invert = mode == "B"
    cut = 0.3 if mode == "D" else 0.5

    def recolour(attr, value, as_attr):
        value = value.strip()
        if value == "none":
            return None
        lum = luminance(value)
        dark = has_light and lum is not None and ((lum < cut) != invert)
        colour = "#000000" if dark else "#ffffff"
        extra = (attr + "-opacity", "0.38") if dark else None
        if as_attr:
            return '%s="%s"%s' % (attr, colour, (' %s="%s"' % extra) if extra else "")
        return "%s:%s%s" % (attr, colour, (";%s:%s" % extra) if extra else "")
    text = re.sub(r'\b(fill|stroke)\s*=\s*"([^"]*)"', lambda m: recolour(m.group(1), m.group(2), True) or m.group(0), text)
    text = re.sub(r"\b(fill|stroke)\s*:\s*([^;\"}]+)", lambda m: recolour(m.group(1), m.group(2), False) or m.group(0), text)
    text = re.sub(r"(stop-color|flood-color)\s*:\s*[^;\"}]+;?", "", text)
    return text



def white_fraction(svg_text):
    """Share of the ink bounding box that is solid white (a readable glyph is mostly neither empty nor a plate)."""
    got = inner_and_box(svg_text)
    if got is None:
        return None
    x0, y0, x1, y1 = got["box"]
    probe = svg_text
    m = re.search(r"<svg\b[^>]*>", probe)
    vb = re.search(r'viewBox="\s*([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)\s*"', m.group(0))
    vx, vy, vw, vh = (float(v) for v in vb.groups())
    width = 400
    height = max(1, round(width * vh / vw))
    doc = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:sodipodi="x" xmlns:inkscape="y" viewBox="%s %s %s %s" '
           'width="%d" height="%d" preserveAspectRatio="none"><rect x="%s" y="%s" width="%s" height="%s" fill="#000000"/><g fill="#ffffff">%s</g></svg>'
           % (vx, vy, vw, vh, width, height, vx, vy, vw, vh, got["inner"]))
    png = subprocess.run(["rsvg-convert", "-f", "png"], input=doc.encode(), capture_output=True, check=False).stdout
    from PIL import Image
    img = Image.open(io.BytesIO(png)).convert("L")
    sx, sy = width / vw, height / vh
    crop = img.crop((int((x0 - vx) * sx), int((y0 - vy) * sy), max(int((x1 - vx) * sx) + 1, int((x0 - vx) * sx) + 2), max(int((y1 - vy) * sy) + 1, int((y0 - vy) * sy) + 2)))
    hist = crop.histogram()
    return sum(hist[200:]) / max(1, crop.width * crop.height)


def best_whiten(raw):
    """Tries the recolouring modes and keeps the one whose white ink covers about a third of the glyph box."""
    best, best_score = None, 9.0
    for mode in "ABCD":
        text = whiten(raw, mode)
        frac = white_fraction(text)
        if frac is None:
            continue
        score = abs(frac - 0.34) + (0.0 if mode == "A" else 0.02)
        if score < best_score:
            best, best_score = text, score
    return best


TRACE_WIDTH = 1100   # px of the raster that is vectorised
SCORE_WIDTH = 500    # px of the rasters that are compared when choosing the recolouring mode


def _view(svg_text):
    """(viewBox tuple, inner markup) of an SVG, or None when it has no viewBox or draws images / <use>."""
    root = re.search(r"<svg\b[^>]*>", svg_text)
    vb = re.search(r'viewBox="\s*([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)\s*"', root.group(0)) if root else None
    if not vb or "<image" in svg_text or "<use" in svg_text:
        return None
    inner = svg_text[root.end():svg_text.rindex("</svg>")]
    return tuple(float(v) for v in vb.groups()), re.sub(r"<metadata\b.*?</metadata>", "", inner, flags=re.S)   # metadata uses prefixes the probes do not declare


def _raster(view, width, background, ink=None):
    """Gray (ink given: white ink on black) or RGB (no ink: the logo as it is) numpy array of a logo drawn at the given width."""
    import numpy as np
    from PIL import Image
    (vx, vy, vw, vh), inner = view
    width = width if vw >= vh else max(200, round(width * vw / vh))
    height = max(1, round(width * vh / vw))
    probe = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:sodipodi="x" xmlns:inkscape="y" '
             'viewBox="%s %s %s %s" width="%d" height="%d" preserveAspectRatio="none"><rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
             '<g %s>%s</g></svg>' % (vx, vy, vw, vh, width, height, vx - vw, vy - vh, 3 * vw, 3 * vh, background, 'fill="#ffffff"' if ink else "", inner))
    png = subprocess.run(["rsvg-convert", "-f", "png"], input=probe.encode(), capture_output=True, check=False).stdout
    if not png:
        return None
    return np.array(Image.open(io.BytesIO(png)).convert("L" if ink else "RGB"))


def edge_recall(original, mask):
    """Share of the colour edges of the original logo that survive as an edge of the one-colour mask: a mode that fuses letters or drops outlines scores low."""
    import cv2
    import numpy as np
    edges = np.zeros(mask.shape, bool)
    for picture in original:   # the logo on white and on black, so that white-only logos have edges too
        for channel in range(3):
            edges |= cv2.Canny(picture[:, :, channel], 60, 160) > 0
    if edges.sum() < 20:
        return 0.0
    m8 = mask.astype(np.uint8) * 255
    boundary = cv2.morphologyEx(m8, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    near = cv2.dilate(boundary.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return float((edges & near).sum()) / float(edges.sum())


def extent_ratio(original, mask):
    """Size of the mask's bounding box against the box of everything the original draws (a mode that drops part of the logo scores low)."""
    import numpy as np
    drawn = (original[0].astype(int) < 235).any(axis=2) | (original[1].astype(int) > 20).any(axis=2)
    if not drawn.any() or not mask.any():
        return 0.0
    def area(m):
        ys, xs = np.nonzero(m)
        return float((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1))
    return min(1.0, area(mask) / area(drawn))


def thin_loss(mask):
    """Share of the ink that is thinner than about 1.4 % of the logo width (it would vanish at icon size)."""
    import cv2
    import numpy as np
    k = max(3, int(mask.shape[1] * 0.014) | 1)
    opened = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    return 1.0 - float(opened.sum()) / max(1.0, float(mask.sum()))


def best_mono(raw, simplify=2):
    """One-colour glyph of a logo: of the recolouring modes, the one whose white-on-black mask keeps most of the logo's edges while covering a sensible
    share of its box; its mask is traced into a single even-odd path, so the dark parts are real transparent holes. {"inner", "box"} or None."""
    try:
        import numpy as np
        import potrace
    except ImportError:
        return None
    original_view = _view(raw)
    if original_view is None:
        return None
    original = [_raster(original_view, SCORE_WIDTH, "#ffffff"), _raster(original_view, SCORE_WIDTH, "#000000")]
    best, best_score = None, -9.0
    for mode in "ABCD":
        text = whiten(raw, mode)
        view = _view(text)
        small = None if view is None or white_fraction(text) is None else _raster(view, SCORE_WIDTH, "#000000", ink=True)
        if small is None or original[0] is None or original[1] is None or small.shape[:2] != original[0].shape[:2]:
            continue
        mask = small > 128
        ys, xs = np.nonzero(mask)
        if len(xs) < 30:
            continue
        cover = mask.sum() / float((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1))
        score = edge_recall(original, mask) + 0.6 * extent_ratio(original, mask) - 0.8 * abs(cover - 0.4) - 1.2 * thin_loss(mask)
        if score > best_score:
            best, best_score = (text, view), score
    if best is None:
        return None
    text, view = best
    mask = _raster(view, TRACE_WIDTH, "#000000", ink=True) > 128
    if simplify:   # round the jaggies of the raster; the bigger the level the more small details are lost
        import cv2
        kernel = (0, 5, 9, 13)[simplify]
        mask = cv2.medianBlur(mask.astype(np.uint8) * 255, kernel) > 127
    ys, xs = np.nonzero(mask)
    if len(xs) < 50:
        return None
    parts = []
    for curve in potrace.Bitmap(~mask).trace(turdsize=(6, 12, 24, 48)[simplify], turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY, alphamax=(1.0, 1.1, 1.2, 1.3)[simplify], opticurve=True, opttolerance=(0.5, 0.8, 1.2, 2.0)[simplify]):
        start = curve.start_point
        seg = ["M%.1f %.1f" % (start.x, start.y)]
        for piece in curve.segments:
            if piece.is_corner:
                seg.append("L%.1f %.1f L%.1f %.1f" % (piece.c.x, piece.c.y, piece.end_point.x, piece.end_point.y))
            else:
                seg.append("C%.1f %.1f %.1f %.1f %.1f %.1f" % (piece.c1.x, piece.c1.y, piece.c2.x, piece.c2.y, piece.end_point.x, piece.end_point.y))
        parts.append(" ".join(seg) + " Z")
    box = (float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1))
    return {"inner": '<path fill-rule="evenodd" d="%s"/>' % " ".join(parts), "box": box}


def is_canonical(text):
    """True for a file already in canonical form."""
    return MARKER in text[:600]


def _flat_path(inner, k, tx, ty):
    """Apply scale k and offset to an absolute-coordinate path made of M / L / C pairs (our own traced paths)."""
    def pair(m):
        return "%.2f %.2f" % (float(m.group(1)) * k + tx, float(m.group(2)) * k + ty)
    return re.sub(r"(-?\d+\.?\d*) (-?\d+\.?\d*)", pair, inner)


def canonical_svg(body):
    """Wrap glyph markup in the canvas."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" %s>%s</svg>\n' % (MARKER, body))


def normalize_shape(raw):
    """Canonical text of a single-colour glyph file (content kept as it is, wrapped in a transform), or None."""
    got = inner_and_box(raw)
    if got is None:
        return None
    x0, y0, x1, y1 = got["box"]
    width, height = x1 - x0, y1 - y0
    k = min(BOX / width, BOX / height)
    tx, ty = CANVAS / 2 - k * (x0 + x1) / 2, CANVAS / 2 - k * (y0 + y1) / 2
    inner = got["inner"]
    inner = re.sub(r"<(sodipodi|inkscape):[^>]*?/>|<(sodipodi|inkscape):[^>]*>.*?</(sodipodi|inkscape):[^>]*>", "", inner, flags=re.S)
    inner = re.sub(r"\s(?:sodipodi|inkscape):[\w-]+=\"[^\"]*\"", "", inner)
    if "url(#" not in inner:   # unused gradients left by Inkscape
        inner = re.sub(r"<defs\b[^>]*?/>|<defs\b[^>]*>.*?</defs>", "", inner, flags=re.S)
    inner = inner.strip()
    return canonical_svg('<g fill="#ffffff" transform="matrix(%.5f,0,0,%.5f,%.4f,%.4f)">%s</g>' % (k, k, tx, ty, inner))


def normalize_logo(raw, simplify, trace=True):
    """Canonical text of a multi-colour logo traced into one white path (trace=False: recoloured, its shapes kept as they are), or None."""
    raw = re.sub(r"<image\b[^>]*?/>|<image\b[^>]*>.*?</image>", "", raw, flags=re.S)   # embedded bitmaps cannot be drawn by NanoSVG
    mono = best_mono(raw, simplify) if trace else None
    if mono is None:   # not traceable (no potracer / OpenCV, or an odd logo): keep the recoloured logo as vector shapes
        text = best_whiten(raw)
        return None if text is None else normalize_shape(text)
    x0, y0, x1, y1 = mono["box"]
    width, height = x1 - x0, y1 - y0
    k = min(BOX / width, BOX / height)
    tx, ty = CANVAS / 2 - k * (x0 + x1) / 2, CANVAS / 2 - k * (y0 + y1) / 2
    path = re.search(r'd="([^"]*)"', mono["inner"]).group(1)
    return canonical_svg('<path fill="#ffffff" fill-rule="evenodd" d="%s"/>' % _flat_path(path, k, tx, ty))


def main_files(files, trace=False, recolour=False, force=False, simplify=2):
    """Normalize the given glyph files in place; returns the names that failed."""
    failed = []
    for path in files:
        raw = open(path, encoding="utf-8").read()
        if is_canonical(raw) and not force:
            continue
        text = normalize_logo(raw, simplify, not recolour) if trace or recolour else normalize_shape(raw)
        if text is None:
            failed.append(os.path.basename(path))
            continue
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    return failed


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="glyph names (tools/icons/glyphs/<name>.svg, every region variant) or file paths; none: all")
    ap.add_argument("--trace", action="store_true", help="the files are multi-colour logos to trace into one colour")
    ap.add_argument("--recolour", action="store_true", help="like --trace, but keep the logo's own shapes (recoloured) instead of tracing a mask")
    ap.add_argument("--force", action="store_true", help="redo files that are already canonical")
    ap.add_argument("--simplify", type=int, default=2, choices=range(4), help="0 faithful .. 3 very simple (traced logos only)")
    args = ap.parse_args()
    files = []
    for name in args.names or [""]:
        if os.path.isfile(name):
            files.append(name)
            continue
        for fname in sorted(os.listdir(GLYPHS)):
            if fname.endswith(".svg") and (not name or fname.split(".")[0] == name):
                files.append(os.path.join(GLYPHS, fname))
    failed = main_files(files, args.trace, args.recolour, args.force, args.simplify)
    print("normalized %d files%s" % (len(files) - len(failed), ("; failed: " + " ".join(failed)) if failed else ""))


if __name__ == "__main__":
    main()
