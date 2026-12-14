#!/usr/bin/env python3
"""Builds the generated Imago system icons: a coloured folder (same shapes and drop-shadow pipeline as the hand-made icons) with a one-colour glyph.

Everything is data (see tools/icons/README.md for the full documentation, colour names included):

* tools/colors.yml      folder colours (gradients) and glyph tones, with their names.
* tools/icons/glyphs/   every glyph, one SVG each; the name may carry region / variant tokens (atari2600.dark.eu.svg, snes.jp.svg ...).
* tools/icons/<name>.yml one per icon: its folder colour, its glyph tone, how the glyph is drawn, which glyph file it uses.

The script never overwrites an icon that is not marked `data-glyph` (the hand-made ones); `--force` rebuilds the marked ones.
After running it: python3 tools/make_folder_icons.py ; python3 tools/make_folder_shadow.py ; python3 tools/build_assets.py

Usage: python3 tools/make_glyph_icons.py [--force] [--handmade] [--only name,name] [--sheet contact.png] [--palette palette.png]
Needs: pip install pyyaml pillow numpy opencv-python potracer ; rsvg-convert
"""
import argparse
import io
import os
import re
import subprocess

import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ICONS = os.path.join(ROOT, "_inc", "system_icons")
SRC = os.path.join(ROOT, "tools", "icons")
GLYPHS = os.path.join(SRC, "glyphs")
COLORS = os.path.join(ROOT, "tools", "colors.yml")
MARK = "data-glyph"
# glyph box inside the 135.47 frame (centre x, centre y, width, height)
GX, GY, GW, GH = 67.73, 76.5, 92.0, 60.0
# which glyph file of a name is used when an icon has several (region / variant tokens); light-on-dark variants first
PREFER = ["dark.eu", "dark", "dark.us", "dark.jp", "eu", "us", "jp", "light.eu", "light", "light.us", "light.jp"]


def load_colors():
    """(folders, tones) of tools/colors.yml: folders name -> {top, bottom, glyph}, tones name -> hex."""
    with open(COLORS, encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data["folders"], {k: str(v) for k, v in data["tones"].items()}


def tone_hex(spec, folders, tones):
    """Hex of a glyph tone: a tone name, a folder colour name (its top colour) or a raw hex colour."""
    spec = str(spec)
    if spec in tones:
        return tones[spec]
    if spec in folders:
        return str(folders[spec]["top"])
    if re.fullmatch(r"[0-9a-fA-F]{6}", spec):
        return spec.lower()
    raise ValueError("unknown glyph tone %r" % spec)


def find_glyph(source, prefer):
    """Path of the glyph file of `source`: files are named <source>[.token...].svg; the first match of the preference list wins, then the plain name."""
    files = {}
    for fname in os.listdir(GLYPHS):
        if fname.endswith(".svg") and fname.split(".")[0] == source:
            files[frozenset(fname[:-4].split(".")[1:])] = os.path.join(GLYPHS, fname)
    for token in prefer:
        key = frozenset(token.split("."))
        if key in files:
            return files[key]
    if frozenset() in files:
        return files[frozenset()]
    return next(iter(sorted(files.values())), None)


NAMED = {"white": "ffffff", "black": "000000", "red": "ff0000", "yellow": "ffff00", "lime": "00ff00", "blue": "0000ff", "gray": "808080", "grey": "808080"}


def luminance(colour):
    """Relative brightness 0..1 of a CSS colour, or None when it is not a plain colour."""
    colour = colour.strip().lower()
    colour = NAMED.get(colour, colour)
    match = re.fullmatch(r"#?([0-9a-f]{3}|[0-9a-f]{6})", colour)
    if match:
        hexa = match.group(1)
        if len(hexa) == 3:
            hexa = "".join(c * 2 for c in hexa)
        red, green, blue = (int(hexa[i:i + 2], 16) for i in (0, 2, 4))
    else:
        match = re.fullmatch(r"rgb\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)\s*\)", colour)
        if not match:
            return None
        red, green, blue = (int(v) for v in match.groups())
    return (0.299 * red + 0.587 * green + 0.114 * blue) / 255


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


def inner_and_box(svg_text):
    """Returns (inner markup, bbox of the visible ink in viewBox units) of a whitened logo, or None."""
    m = re.search(r"<svg\b[^>]*>", svg_text)
    root = m.group(0)
    vb = re.search(r'viewBox="\s*([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)\s*"', root)
    if not vb:
        return None
    vx, vy, vw, vh = (float(v) for v in vb.groups())
    inner = svg_text[m.end():svg_text.rindex("</svg>")]
    if "<image" in inner or "<use" in inner:   # NanoSVG draws neither
        return None
    width = 800
    height = max(1, round(width * vh / vw))
    probe = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:sodipodi="x" xmlns:inkscape="y" '
             'viewBox="%s %s %s %s" width="%d" height="%d" preserveAspectRatio="none"><g fill="#ffffff">%s</g></svg>' % (vx, vy, vw, vh, width, height, inner))
    png = subprocess.run(["rsvg-convert", "-f", "png"], input=probe.encode(), capture_output=True, check=False).stdout
    if not png:
        return None
    from PIL import Image
    img = Image.open(io.BytesIO(png)).convert("RGBA")
    alpha = img.split()[3]
    bbox = alpha.point(lambda v: 255 if v > 24 else 0).getbbox()
    if not bbox:
        return None
    area = sum(alpha.point(lambda v: 1 if v > 128 else 0).histogram()[1:2])
    fill_ratio = area / max(1, (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]))
    if fill_ratio > 0.92 and (bbox[2] - bbox[0]) > 0.6 * width and "0.38" not in inner:   # a solid plate without details
        return None
    sx, sy = vw / width, vh / height
    box = (vx + bbox[0] * sx, vy + bbox[1] * sy, vx + bbox[2] * sx, vy + bbox[3] * sy)
    return {"inner": inner, "box": box}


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
    return tuple(float(v) for v in vb.groups()), svg_text[root.end():svg_text.rindex("</svg>")]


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


def best_mono(raw):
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
    ys, xs = np.nonzero(mask)
    if len(xs) < 50:
        return None
    parts = []
    for curve in potrace.Bitmap(~mask).trace(turdsize=6, turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY, alphamax=1.0, opticurve=True, opttolerance=0.5):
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


# glyph size: every glyph is scaled so that its bounding box has the same "area" (sqrt(w * h) = AREA), capped by a maximum width and height;
# logos and typeset labels use the smaller set, drawn pictograms and icon-set glyphs the bigger one
SIZE_LOGO = {"area": 66.0, "w": 94.0, "h": 64.0}
SIZE_PICTO = {"area": 76.0, "w": 94.0, "h": 76.0}


def glyph_group(entry):
    """Group of white glyph markup fitted to the glyph box."""
    if "svg" in entry:
        got = inner_and_box(entry["svg"])
        return None if got is None else _fit(got, SIZE_PICTO if entry.get("picto", True) else SIZE_LOGO)
    return _fit(entry, SIZE_LOGO)


def _fit(got, size):
    x0, y0, x1, y1 = got["box"]
    w, h = x1 - x0, y1 - y0
    k = min(size["w"] / w, size["h"] / h, size["area"] / (w * h) ** 0.5)
    tx, ty = GX - k * (x0 + x1) / 2, GY - k * (y0 + y1) / 2
    return '<g %s="1" fill="#ffffff" transform="matrix(%.5f,0,0,%.5f,%.4f,%.4f)">%s</g>' % (MARK, k, k, tx, ty, got["inner"])


def tinted(glyph, colour):
    """Recolour a white glyph (fills, strokes and inline styles); for a dark colour the translucent dark holes become light ones."""
    if colour is None:
        return glyph
    if luminance("#" + colour) < 0.3:
        glyph = re.sub(r"#000000\b", "#HOLE", glyph)
    glyph = re.sub(r"#(?:ffffff|fff)\b", "#" + colour, glyph, flags=re.I)
    return glyph.replace("#HOLE", "#ffffff")


def folder_pair(combo, folders):
    """(top, bottom) hex of a folder given as a colour name or as a [top, bottom] list of hex colours."""
    if isinstance(combo, (list, tuple)):
        return str(combo[0]), str(combo[1])
    return str(folders[combo]["top"]), str(folders[combo]["bottom"])


def folder_markup(combo, folders):
    """Folder body copied from a hand-made icon (two paths, gradients linearGradient16/18_tint)."""
    src = open(os.path.join(ICONS, "snes.svg"), encoding="utf-8").read()
    group = re.search(r'<g id="g50"[^>]*>.*?</g>', src, re.S).group(0)
    top, bottom = folder_pair(combo, folders)

    def grad(num, y1, y2, c0, c1):
        return ('<linearGradient data-orig="%s,%s" x1="%s" y1="%s" x2="%s" y2="%s" gradientUnits="userSpaceOnUse" id="linearGradient%d_tint">'
                '<stop style="stop-color:#%s;stop-opacity:1;" offset="0" /><stop style="stop-color:#%s;stop-opacity:1;" offset="1" /></linearGradient>'
                % (c0, c1, 55.033333 if num == 16 else 67.73333, y1, 55.033333 if num == 16 else 67.73333, y2, num, c0, c1))
    defs = "<defs>" + grad(16, 6.3499999, 18.520824, top, bottom) + grad(18, 18.520832, 129.11667, top, bottom) + "</defs>"
    return defs, group


def build_icon(name, combo, glyph, folders):
    defs, folder = folder_markup(combo, folders)
    extra = "".join(re.findall(r"<defs>.*?</defs>", glyph, re.S))
    glyph = re.sub(r"<defs>.*?</defs>|<defs/>", "", glyph, flags=re.S)
    if extra:
        defs = defs.replace("</defs>", re.sub(r"</?defs>", "", extra) + "</defs>")
    body = re.sub(r'\s(?:sodipodi|inkscape):[\w-]+="[^"]*"', "", folder + "\n" + glyph)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 135.46666 135.46667" version="1.1">\n'
            + defs + '\n<g id="layer1">\n' + body + '\n</g>\n</svg>\n')



def read_icon_specs(only):
    """name -> yml dict of every icon definition (tools/icons/<name>.yml)."""
    specs = {}
    for fname in sorted(os.listdir(SRC)):
        if fname.endswith(".yml"):
            name = fname[:-4]
            if only and name not in only:
                continue
            with open(os.path.join(SRC, fname), encoding="utf-8") as handle:
                specs[name] = yaml.safe_load(handle) or {}
    return specs


def glyph_of(spec, name):
    """Fitted glyph markup of an icon definition, or None."""
    prefer = [str(p) for p in spec.get("region", [])] + PREFER if spec.get("region") else PREFER
    path = find_glyph(spec.get("source", name), prefer)
    if path is None:
        return None
    raw = open(path, encoding="utf-8").read()
    if spec.get("kind") == "handmade":   # artwork drawn by hand: no fitting, no recolouring
        return re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S).group(1)
    picto = spec.get("size", "logo") == "picto"
    if spec.get("kind", "shape") == "logo":
        mono = best_mono(raw)
        glyph = mono and glyph_group(mono)
        if glyph is None:   # no potracer / OpenCV, or a logo that cannot be traced: keep the recoloured logo as it is
            text = best_whiten(raw)
            glyph = None if text is None else glyph_group({"svg": text, "picto": picto})
        return glyph
    return glyph_group({"svg": raw, "picto": picto})


def write_palette(path, folders, tones):
    """Palette image: every folder colour with its default glyph tone, then the tone chips with their names."""
    from PIL import Image, ImageDraw
    sample = find_glyph("auto-allgames", PREFER)
    glyph_svg = open(sample, encoding="utf-8").read() if sample else None
    cell = 150
    cols = 6
    rows = (len(folders) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * (cell + 26) + 16 + ((len(tones) + 6) // 7) * 56), (34, 34, 40, 255))
    draw = ImageDraw.Draw(sheet)
    for i, (name, info) in enumerate(folders.items()):
        glyph = glyph_group({"svg": glyph_svg, "picto": True}) if glyph_svg else ""
        icon = build_icon(name, name, tinted(glyph, tone_hex(info["glyph"], folders, tones)), folders)
        png = subprocess.run(["rsvg-convert", "-w", str(cell - 12), "-f", "png"], input=icon.encode(), capture_output=True, check=False).stdout
        x, y = (i % cols) * cell, (i // cols) * (cell + 26)
        sheet.alpha_composite(Image.open(io.BytesIO(png)).convert("RGBA"), (x + 6, y))
        draw.text((x + 8, y + cell - 8), name, fill=(220, 220, 220, 255))
        draw.text((x + 8, y + cell + 4), "glyph: " + info["glyph"], fill=(150, 150, 160, 255))
    top = rows * (cell + 26) + 8
    for i, (name, value) in enumerate(tones.items()):
        x, y = 8 + (i % 7) * 128, top + (i // 7) * 56
        draw.rectangle([x, y, x + 118, y + 30], fill="#" + value, outline=(90, 90, 100, 255))
        draw.text((x, y + 34), "%s %s" % (name, value), fill=(220, 220, 220, 255))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="rebuild icons made by this script")
    ap.add_argument("--only", default="", help="comma separated icon names")
    ap.add_argument("--handmade", action="store_true", help="also rebuild the hand-made icons (kind: handmade) from their glyph files")
    ap.add_argument("--sheet", default="", help="write a contact sheet PNG of the generated icons")
    ap.add_argument("--palette", default="", help="write a PNG of the folder colours and glyph tones, then exit")
    args = ap.parse_args()
    folders, tones = load_colors()
    if args.palette:
        write_palette(args.palette, folders, tones)
        return
    only = {n for n in args.only.split(",") if n}
    done, skipped, failed = [], [], []
    for name, spec in read_icon_specs(only).items():
        out = os.path.join(ICONS, name + ".svg")
        handmade = spec.get("kind") == "handmade"
        if handmade and not args.handmade:
            skipped.append(name)
            continue
        if os.path.exists(out) and not handmade and (not args.force or MARK not in open(out, encoding="utf-8").read()):
            skipped.append(name)
            continue
        glyph = glyph_of(spec, name)
        if glyph is None:
            failed.append(name)
            if os.path.exists(out) and MARK in open(out, encoding="utf-8").read():
                os.remove(out)   # stale icon of an earlier run
            continue
        folder = spec.get("folder", "white")
        if spec.get("kind") != "handmade":
            if "glyph" in spec:
                tone = spec["glyph"]
            elif isinstance(folder, str):
                tone = folders[folder]["glyph"]
            else:
                tone = "ink"
            glyph = tinted(glyph, tone_hex(tone, folders, tones))
        markup = build_icon(name, folder, glyph, folders)   # before opening: snes.svg (the folder source) may be the file being written
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(markup)
        done.append(name)
    print("built %d: %s" % (len(done), " ".join(done)))
    print("kept existing %d, no usable glyph %d: %s" % (len(skipped), len(failed), " ".join(failed)))
    if args.sheet and done:
        from PIL import Image
        cell, cols = 160, 10
        rows = (len(done) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * cell, rows * cell), (36, 38, 48, 255))
        for i, name in enumerate(done):
            png = subprocess.run(["rsvg-convert", "-w", str(cell - 8), os.path.join(ICONS, name + ".svg")], capture_output=True, check=False).stdout
            sheet.alpha_composite(Image.open(io.BytesIO(png)).convert("RGBA"), ((i % cols) * cell + 4, (i // cols) * cell + 4))
        sheet.save(args.sheet)


if __name__ == "__main__":
    main()
