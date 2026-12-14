#!/usr/bin/env python3
"""Builds the generated Imago system icons: a coloured folder with a one-colour glyph.

Everything is data (see tools/icons/README.md for the full documentation, colour names included):

* tools/colors.yml      folder colours (gradients) and glyph tones, with their names.
* tools/icons/glyphs/   every glyph, one SVG each; the name may carry region / variant tokens (atari2600.dark.eu.svg, snes.jp.svg ...).
* tools/icons/<name>.yml one per icon: its folder colour, its glyph tone, how the glyph is drawn, which glyph file it uses.

An existing icon is only overwritten with `--force`.
After running it: python3 tools/make_folder_icons.py ; python3 tools/make_folder_shadow.py ; python3 tools/build_assets.py

Glyph files must be in the 256 x 256 canvas form of tools/normalize_glyphs.py.
Usage: python3 tools/make_glyph_icons.py [--force] [--only name,name] [--sheet contact.png] [--palette palette.png]
Needs: pip install pyyaml pillow ; rsvg-convert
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
CANVAS_MARK = 'data-canvas="256"'   # glyph files are normalized to a 256 x 256 canvas (tools/normalize_glyphs.py)
MARK = "data-glyph"   # attribute written on the fitted glyph group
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


def inner_and_box(svg_text):
    """Returns {"inner" markup, "box" bbox of the visible ink in viewBox units, "centre" of the canvas for canonical files} of a glyph, or None."""
    m = re.search(r"<svg\b[^>]*>", svg_text)
    root = m.group(0)
    vb = re.search(r'viewBox="\s*([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)[ ,]+([-\d.eE+]+)\s*"', root)
    if not vb:
        return None
    vx, vy, vw, vh = (float(v) for v in vb.groups())
    inner = re.sub(r"<metadata\b.*?</metadata>", "", svg_text[m.end():svg_text.rindex("</svg>")], flags=re.S)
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
    centre = (vx + vw / 2, vy + vh / 2) if CANVAS_MARK in root else None
    return {"inner": inner, "box": box, "centre": centre}


# glyph size: every glyph is scaled so that its bounding box has the same "area" (sqrt(w * h) = AREA), capped by a maximum width and height;
# logos and typeset labels use the smaller set, drawn pictograms and icon-set glyphs the bigger one
SIZE_LOGO = {"area": 72.0, "w": 100.0, "h": 70.0}
SIZE_PICTO = {"area": 82.0, "w": 100.0, "h": 82.0}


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
    cx, cy = got.get("centre") or ((x0 + x1) / 2, (y0 + y1) / 2)   # the canvas centre is the glyph's anchor, so a glyph never drifts
    tx, ty = GX - k * cx, GY - k * cy
    return '<g %s="1" fill="#ffffff" transform="matrix(%.5f,0,0,%.5f,%.4f,%.4f)">%s</g>' % (MARK, k, k, tx, ty, got["inner"])


def _is_white(hexcolour):
    """True for white and the off-whites drawn in some logos (every channel from 0xe8 up)."""
    digits = hexcolour[1:]
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    return all(int(digits[i:i + 2], 16) >= 0xE8 for i in (0, 2, 4))


def tinted(glyph, colour):
    """Recolour a white glyph (fills, strokes and inline styles); for a dark colour the translucent dark holes become light ones."""
    if colour is None:
        return glyph
    if luminance("#" + colour) < 0.3:
        glyph = re.sub(r"#000000\b", "#HOLE", glyph)
    glyph = re.sub(r"#(?:[0-9a-f]{6}|[0-9a-f]{3})\b", lambda m: "#" + colour if _is_white(m.group(0)) else m.group(0), glyph, flags=re.I)
    return glyph.replace("#HOLE", "#ffffff")


def folder_pair(combo, folders):
    """(top, bottom) hex of a folder given as a colour name or as a [top, bottom] list of hex colours."""
    if isinstance(combo, (list, tuple)):
        return str(combo[0]), str(combo[1])
    return str(folders[combo]["top"]), str(folders[combo]["bottom"])


def folder_markup(combo, folders):
    """Folder body copied from snes.svg (two paths, gradients linearGradient16/18_tint)."""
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
    picto = spec.get("size", "logo") == "picto"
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
    ap.add_argument("--force", action="store_true", help="overwrite icons that already exist")
    ap.add_argument("--only", default="", help="comma separated icon names")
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
        if os.path.exists(out) and not args.force:
            skipped.append(name)
            continue
        glyph = glyph_of(spec, name)
        if glyph is None:
            failed.append(name)
            continue
        folder = spec.get("folder", "white")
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
