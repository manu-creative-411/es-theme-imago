#!/usr/bin/env python3
"""Builds the Imago system icons that are still missing: a coloured folder (same shapes and drop-shadow pipeline as the hand-made
icons) with a white glyph on top.

* Systems: the glyph is the console logo of _inc/system_logos/ recoloured white and fitted in the glyph box.
* Collections (auto-favorites, auto-allgames, ...): own simple glyphs drawn here.
* Existing icons are never overwritten (use --force to rebuild the ones this script generated, listed by their `data-glyph` marker).

After running it: python3 tools/make_folder_icons.py ; python3 tools/make_folder_shadow.py
(the folder gradients are written with their original colours in data-orig, exactly like the hand-made icons).

Usage: python3 tools/make_glyph_icons.py [--force] [--only name,name] [--sheet contact.png]
"""
import argparse
import io
import os
import re
import subprocess

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ICONS = os.path.join(ROOT, "_inc", "system_icons")
LOGOS = os.path.join(ROOT, "_inc", "system_logos")
MARK = "data-glyph"

# folder colour combos: name -> (top, bottom). The first twelve are the ones of _template.svg; sun-yellow is the brighter yellow used by new icons.
COMBOS = {
    "vivid-red": ("f23030", "b01c24"), "vivid-orange": ("ff7a0d", "cc5200"), "sun-yellow": ("fcc60a", "e69000"),
    "spring-green": ("10d455", "0c9a3c"), "azure-blue": ("0e96f5", "0e66bd"), "royal-blue": ("2058cc", "153f96"),
    "electric-violet": ("7a3cf5", "5628bd"), "neon-magenta": ("d018f5", "9a10b5"),
    "slate-gray": ("565e68", "383e46"), "dusk-blue": ("2a6486", "1b4560"), "silver": ("bdc6cf", "8b9198"), "white": ("ffffff", "d3dae2"),
}
# glyph colour per folder colour (default white) and per icon name; a dark one turns the translucent "holes" light.
COMBO_TINT = {"sun-yellow": "1f1b0d", "white": "2b3340"}
NAME_TINT = {"zelda": "fcc60a", "auto-favorites": "fcc60a", "favorites": "fcc60a"}
# glyph box inside the 135.47 frame (centre x, centre y, width, height)
GX, GY, GW, GH = 67.73, 76.5, 92.0, 60.0

# folder colour per system; anything not listed gets DEFAULT
COLOR = {
    # Commodore / Amiga / Atari / Sinclair / other home computers
    "c20": "royal-blue", "c64": "royal-blue", "c128": "royal-blue", "cplus4": "royal-blue", "pet": "royal-blue", "commanderx16": "royal-blue",
    "amiga": "vivid-red", "amiga1200": "vivid-red", "amigacd32": "vivid-red", "amigacdtv": "vivid-red", "cdi": "azure-blue",
    "atari800": "vivid-red", "xegs": "vivid-red", "atarist": "spring-green", "atarijaguarcd": "vivid-orange",
    "zx81": "sun-yellow", "zxspectrum": "sun-yellow", "amstradcpc": "vivid-orange", "gx4000": "vivid-orange",
    "apple2": "silver", "apple2gs": "silver", "coco": "slate-gray", "bbcmicro": "vivid-red", "electron": "vivid-red", "atom": "vivid-red",
    "archimedes": "vivid-red", "fm7": "dusk-blue", "fmtowns": "dusk-blue", "pc": "azure-blue", "pc60": "dusk-blue", "pc88": "dusk-blue",
    "pc98": "dusk-blue", "cplus": "royal-blue", "laser310": "slate-gray", "tutor": "slate-gray", "socrates": "slate-gray", "pdp1": "slate-gray",
    "enterprise": "vivid-orange", "hcl": "slate-gray", "lowresnx": "azure-blue", "pyxel": "azure-blue", "pygame": "spring-green",
    "uzebox": "slate-gray", "vircon32": "royal-blue", "arduboy": "royal-blue",
    # older consoles
    "3do": "vivid-orange", "adam": "royal-blue", "advision": "slate-gray", "arcadia": "royal-blue", "astrocade": "vivid-red",
    "casloopy": "neon-magenta", "channelf": "vivid-orange", "colecovision": "royal-blue", "creativision": "slate-gray",
    "gamate": "silver", "gamecom": "slate-gray", "gamepock": "slate-gray", "gmaster": "slate-gray", "gp32": "slate-gray",
    "intellivision": "sun-yellow", "megaduck": "spring-green", "pcfx": "royal-blue", "pce-cd": "vivid-red", "pcenginecd": "vivid-red",
    "supergrafx": "vivid-red", "satellaview": "spring-green", "gb2players": "slate-gray", "gbc2players": "vivid-orange",
    "vc4000": "slate-gray", "videopacplus": "royal-blue", "wonderswan": "slate-gray", "wonderswancolor": "neon-magenta", "neogeocd": "dusk-blue",
    "ps4": "royal-blue", "psvita": "azure-blue", "msu-md": "dusk-blue", "sgb-msu1": "slate-gray", "snes-msu1": "spring-green",
    "lcdgames": "slate-gray",
    # arcade boards
    "chihiro": "royal-blue", "naomi": "vivid-orange", "naomi2": "vivid-orange", "model2": "royal-blue", "model3": "royal-blue",
    "lindbergh": "slate-gray", "triforce": "electric-violet", "namco22": "vivid-red", "systemsp": "slate-gray", "teknoparrot": "vivid-red",
    "daphne": "neon-magenta", "vpinball": "dusk-blue",
    # engines, ports and fan games
    "bennugd": "azure-blue", "bstone": "vivid-red", "cannonball": "vivid-red", "castlevania": "vivid-red", "cavestory": "spring-green",
    "cdogs": "vivid-orange", "cgenius": "azure-blue", "corsixth": "azure-blue", "dxx-rebirth": "slate-gray",
    "easyrpg": "azure-blue", "ecwolf": "vivid-red", "eduke32": "vivid-orange", "fallout1-ce": "spring-green", "fallout2-ce": "spring-green",
    "flash": "vivid-red", "fury": "vivid-red", "gzdoom": "vivid-red", "ikemen": "vivid-orange",
    "iortcw": "slate-gray", "kirby": "neon-magenta", "lutro": "azure-blue", "mario": "vivid-red", "moonlight": "spring-green",
    "mrboom": "vivid-orange", "openjazz": "spring-green", "pokemon": "sun-yellow", "ports": "slate-gray", "prboom": "vivid-red",
    "quake2": "vivid-orange", "quake3": "vivid-orange", "raze": "vivid-red", "reminiscence": "dusk-blue", "rott": "slate-gray",
    "scummvm": "vivid-orange", "sdlpop": "sun-yellow", "sonic-mania": "azure-blue", "sonic3-air": "azure-blue", "sonicretro": "azure-blue",
    "superbroswar": "vivid-red", "theforceengine": "slate-gray", "thextech": "vivid-red", "tyrian": "royal-blue", "wario": "sun-yellow",
    "xrick": "vivid-orange", "zelda": "sun-yellow", "windows_installers": "azure-blue",
    # system apps
    "imageviewer": "azure-blue", "library": "white", "nowplaying": "neon-magenta", "recordings": "vivid-red",
}
DEFAULT = "dusk-blue"
# a few systems reuse the glyph of another one (theme name differs from the logo name)
ALIAS = {"pcenginecd": "pce-cd"}


def simple(body, extra=""):
    """Wrap hand-drawn glyph elements (100 x 100 box, white) so that they can be fitted like a logo."""
    return {"svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="400" height="400"><g fill="#ffffff" %s>%s</g></svg>' % (extra, body)}


def star(cx, cy, r_out, r_in):
    import math
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append("%.2f,%.2f" % (cx + r * math.cos(a), cy + r * math.sin(a)))
    return '<polygon points="%s" stroke-linejoin="round" stroke="#ffffff" stroke-width="5"/>' % " ".join(pts)


def person(cx, cy, k):
    """Head + shoulders, scaled by k."""
    return ('<circle cx="%.2f" cy="%.2f" r="%.2f"/><path d="M %.2f %.2f a %.2f %.2f 0 0 1 %.2f 0 v %.2f h %.2f z"/>'
            % (cx, cy - 11 * k, 9 * k, cx - 15 * k, cy + 22 * k, 15 * k, 15 * k, 30 * k, 4 * k, -30 * k))


def collections():
    """name -> (combo, glyph svg)."""
    out = {}
    out["auto-favorites"] = ("sun-yellow", simple(star(50, 52, 44, 19)))
    out["auto-allgames"] = ("azure-blue", simple("".join('<rect x="%d" y="%d" width="38" height="38" rx="9"/>' % (x, y) for x in (6, 56) for y in (6, 56))))
    out["auto-lastplayed"] = ("royal-blue", simple(
        '<circle cx="50" cy="50" r="40" fill="none" stroke="#ffffff" stroke-width="9"/>'
        '<path d="M 50 26 V 52 L 68 63" fill="none" stroke="#ffffff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'))
    out["auto-neverplayed"] = ("spring-green", simple(
        '<path d="M 50 4 C 54 34 66 46 96 50 C 66 54 54 66 50 96 C 46 66 34 54 4 50 C 34 46 46 34 50 4 Z"/>'
        '<path d="M 84 4 C 85 14 89 18 98 19 C 89 20 85 24 84 34 C 83 24 79 20 70 19 C 79 18 83 14 84 4 Z"/>'))
    out["auto-at2players"] = ("electric-violet", simple(person(27, 46, 1.0) + person(73, 46, 1.0)))
    out["auto-at4players"] = ("electric-violet", simple(person(14, 50, 0.72) + person(38, 50, 0.72) + person(62, 50, 0.72) + person(86, 50, 0.72)))
    out["auto-lightgun"] = ("vivid-red", simple(
        '<circle cx="50" cy="50" r="33" fill="none" stroke="#ffffff" stroke-width="8"/><circle cx="50" cy="50" r="7"/>'
        '<path d="M 50 4 V 28 M 50 72 V 96 M 4 50 H 28 M 72 50 H 96" stroke="#ffffff" stroke-width="8" stroke-linecap="round"/>'))
    out["auto-wheel"] = ("vivid-orange", simple(
        '<circle cx="50" cy="50" r="42" fill="none" stroke="#ffffff" stroke-width="10"/><circle cx="50" cy="50" r="10"/>'
        '<path d="M 10 50 H 40 M 60 50 H 90 M 50 60 V 92" stroke="#ffffff" stroke-width="9" stroke-linecap="round"/>'))
    out["auto-spinner"] = ("slate-gray", simple(
        '<circle cx="50" cy="50" r="42" fill="none" stroke="#ffffff" stroke-width="9"/><circle cx="50" cy="50" r="24"/>'
        '<path d="M 50 12 V 26" stroke="#46505a" stroke-width="7" stroke-linecap="round"/>'))
    out["auto-trackball"] = ("slate-gray", simple(
        '<circle cx="50" cy="42" r="34"/><path d="M 12 76 H 88 a 4 4 0 0 1 4 4 v 10 a 4 4 0 0 1 -4 4 H 12 a 4 4 0 0 1 -4 -4 V 80 a 4 4 0 0 1 4 -4 Z"/>'))
    out["auto-verticalarcade"] = ("neon-magenta", simple(
        '<rect x="22" y="2" width="56" height="70" rx="9"/><circle cx="50" cy="90" r="7"/><path d="M 50 86 V 74" stroke="#ffffff" stroke-width="6"/>'))
    out["auto-retroachievements"] = ("sun-yellow", simple(
        '<path d="M 26 6 H 74 V 36 C 74 52 63 62 50 62 C 37 62 26 52 26 36 Z"/>'
        '<path d="M 26 14 H 8 C 8 34 16 42 28 44 M 74 14 H 92 C 92 34 84 42 72 44" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round"/>'
        '<rect x="44" y="60" width="12" height="16"/><rect x="28" y="78" width="44" height="14" rx="4"/>'))
    out["auto-collections"] = ("dusk-blue", simple(
        '<rect x="14" y="4" width="72" height="22" rx="7" opacity="0.5"/><rect x="7" y="31" width="86" height="25" rx="7" opacity="0.75"/>'
        '<rect x="0" y="61" width="100" height="36" rx="8"/>'))
    return out


FONT = os.path.join(ROOT, "assets", "fonts", "Poppins-Bold.otf")


def text_entry(label, line_gap=1.28):
    """Label typeset with Poppins Bold as outlines (one line per \\n) -> {"inner", "box"} in font units, y down."""
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    font = TTFont(FONT)
    glyphs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    cap = font["OS/2"].sCapHeight
    lines = label.split("\n")
    widths = []
    for line in lines:
        widths.append(sum(hmtx[cmap[ord(c)]][0] for c in line))
    width = max(widths)
    paths = []
    bounds = BoundsPen(None)
    for row, line in enumerate(lines):
        x = (width - widths[row]) / 2
        y = row * cap * line_gap
        for char in line:
            name = cmap[ord(char)]
            pen = SVGPathPen(glyphs)
            glyphs[name].draw(TransformPen(pen, (1, 0, 0, -1, x, y)))
            if pen.getCommands():
                paths.append(pen.getCommands())
            glyphs[name].draw(TransformPen(bounds, (1, 0, 0, -1, x, y)))
            x += hmtx[name][0]
    return {"inner": '<path d="%s"/>' % " ".join(paths), "box": bounds.bounds}


def pictograms():
    """name -> (combo, glyph) for genre collections and a few app entries; simple white shapes in a 100 x 100 box."""
    ring = lambda cx, cy, r, w: '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#ffffff" stroke-width="%s"/>' % (cx, cy, r, w)
    cut = 'fill-rule="evenodd"'
    out = {}
    out["auto-action"] = ("sun-yellow", simple('<polygon points="60,2 16,56 45,56 36,98 84,40 55,40" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/>'))
    out["auto-adventure"] = ("spring-green", simple(
        ring(50, 50, 44, 8) + '<polygon points="50,16 62,50 50,84 38,50" transform="rotate(40 50 50)"/><circle cx="50" cy="50" r="5" fill="#000000" fill-opacity="0.38"/>'))
    out["auto-beatemup"] = ("vivid-red", simple(
        '<polygon points="50,2 58,26 80,12 74,38 98,40 78,56 96,74 70,72 70,98 54,78 40,98 36,72 10,80 26,58 4,42 30,38 20,14 42,28" stroke="#ffffff" stroke-width="3" stroke-linejoin="round"/>'))
    dots = lambda cells: "".join('<circle cx="%s" cy="%s" r="6.5"/>' % c for c in cells)
    out["auto-casino"] = ("vivid-red", simple(
        '<path %s d="M 22 4 H 78 a 18 18 0 0 1 18 18 V 78 a 18 18 0 0 1 -18 18 H 22 a 18 18 0 0 1 -18 -18 V 22 a 18 18 0 0 1 18 -18 Z '
        'M 30 22 a 7 7 0 1 0 0.01 0 Z M 70 22 a 7 7 0 1 0 0.01 0 Z M 50 43 a 7 7 0 1 0 0.01 0 Z M 30 64 a 7 7 0 1 0 0.01 0 Z M 70 64 a 7 7 0 1 0 0.01 0 Z"/>' % cut))
    out["auto-casual"] = ("sun-yellow", simple(
        '<path %s d="M 50 4 a 46 46 0 1 0 0.01 0 Z M 33 34 a 7 9 0 1 0 0.01 0 Z M 67 34 a 7 9 0 1 0 0.01 0 Z M 24 58 Q 50 90 76 58 Q 50 72 24 58 Z"/>' % cut))
    out["auto-compilation"] = ("dusk-blue", simple("".join('<rect x="%d" y="%d" width="26" height="26" rx="6"/>' % (x, y) for x in (4, 37, 70) for y in (4, 37, 70))))
    out["auto-demo"] = ("neon-magenta", simple(ring(50, 50, 44, 8) + '<polygon points="40,30 72,50 40,70" stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/>'))
    out["auto-demo-pt"] = out["auto-demo"]
    out["auto-educational"] = ("azure-blue", simple(
        '<polygon points="50,12 98,36 50,60 2,36" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/>'
        '<path d="M 22 54 V 74 Q 50 94 78 74 V 54 L 50 68 Z"/><rect x="90" y="38" width="5" height="34" rx="2.5"/>'))
    sword = ('<polygon points="50,2 58,12 58,62 42,62 42,12"/><rect x="26" y="62" width="48" height="8" rx="4"/><rect x="45" y="70" width="10" height="16" rx="3"/>'
             '<circle cx="50" cy="90" r="5"/>')
    out["auto-fight"] = ("vivid-red", simple('<g transform="rotate(45 50 50) translate(0 4)">%s</g><g transform="rotate(-45 50 50) translate(0 4)">%s</g>' % (sword, sword)))
    out["auto-huntingandfishing"] = ("azure-blue", simple(
        '<path %s d="M 4 50 C 20 22 52 14 72 34 L 96 16 V 84 L 72 66 C 52 86 20 78 4 50 Z M 26 46 a 5 5 0 1 0 0.01 0 Z"/>' % cut))
    out["auto-musicanddance"] = ("neon-magenta", simple(
        '<path d="M 34 76 V 20 L 86 8 V 62" fill="none" stroke="#ffffff" stroke-width="8" stroke-linejoin="round"/>'
        '<ellipse cx="25" cy="78" rx="15" ry="11"/><ellipse cx="77" cy="64" rx="15" ry="11"/>'))
    out["auto-pinball"] = ("electric-violet", simple(
        '<circle cx="28" cy="30" r="20" fill="none" stroke="#ffffff" stroke-width="8"/><circle cx="72" cy="30" r="20" fill="none" stroke="#ffffff" stroke-width="8"/>'
        '<circle cx="50" cy="72" r="20" fill="none" stroke="#ffffff" stroke-width="8"/><circle cx="28" cy="30" r="6"/><circle cx="72" cy="30" r="6"/><circle cx="50" cy="72" r="6"/>'))
    out["auto-platform"] = ("spring-green", simple('<polygon points="4,96 4,72 28,72 28,48 52,48 52,24 76,24 76,4 96,4 96,96" stroke="#ffffff" stroke-width="3" stroke-linejoin="round"/>'))
    out["auto-playingcards"] = ("slate-gray", simple(
        '<path d="M 50 4 C 70 30 94 40 94 62 C 94 78 80 86 66 80 C 70 90 74 94 80 96 H 20 C 26 94 30 90 34 80 C 20 86 6 78 6 62 C 6 40 30 30 50 4 Z"/>'))
    out["auto-puzzle"] = ("royal-blue", simple(
        '<rect x="6" y="22" width="68" height="72" rx="6"/><circle cx="40" cy="16" r="13"/><circle cx="82" cy="58" r="13"/>'))
    flag = "".join('<rect x="%d" y="%d" width="16" height="16"/>' % (22 + 16 * c, 6 + 16 * r) for r in range(4) for c in range(4) if (r + c) % 2 == 0)
    out["auto-racedriving"] = ("vivid-orange", simple('<rect x="8" y="2" width="9" height="96" rx="4"/>' + flag))
    out["auto-reflection"] = ("sun-yellow", simple(
        '<path d="M 50 2 C 22 2 10 22 10 38 C 10 52 20 60 28 70 V 76 H 72 V 70 C 80 60 90 52 90 38 C 90 22 78 2 50 2 Z"/>'
        '<rect x="30" y="82" width="40" height="7" rx="3.5"/><rect x="38" y="92" width="24" height="6" rx="3"/>'))
    out["auto-roleplayings"] = ("electric-violet", simple(
        '<polygon points="50,2 60,14 60,64 40,64 40,14"/><rect x="22" y="64" width="56" height="9" rx="4.5"/><rect x="44" y="73" width="12" height="18" rx="3"/>'
        '<circle cx="50" cy="94" r="5"/>'))
    out["auto-shootemup"] = ("azure-blue", simple('<polygon points="50,4 84,86 50,68 16,86" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/>'))
    out["auto-shooter"] = ("vivid-red", simple(ring(50, 50, 40, 9) + ring(50, 50, 20, 8) + '<circle cx="50" cy="50" r="6"/>'))
    teeth = " ".join("%.1f,%.1f" % ((50 + (46 if i % 2 == 0 else 36) * __import__("math").cos(i * 3.14159 / 8 - 0.2)), (50 + (46 if i % 2 == 0 else 36) * __import__("math").sin(i * 3.14159 / 8 - 0.2))) for i in range(16))
    out["auto-simulation"] = ("slate-gray", simple('<path %s d="M %s Z M 50 34 a 16 16 0 1 0 0.01 0 Z"/>' % (cut, teeth.replace(" ", " L ").replace(",", " "))))
    out["auto-sports"] = ("vivid-orange", simple(
        '<circle cx="50" cy="50" r="45"/><path d="M 5 50 H 95 M 50 5 V 95 M 17 17 Q 40 50 17 83 M 83 17 Q 60 50 83 83" fill="none" stroke="#000000" stroke-opacity="0.38" stroke-width="5"/>'))
    out["auto-sportswithanimals"] = ("vivid-orange", simple(
        '<ellipse cx="50" cy="68" rx="26" ry="22"/><ellipse cx="18" cy="42" rx="9" ry="13"/><ellipse cx="38" cy="22" rx="9" ry="13"/>'
        '<ellipse cx="62" cy="22" rx="9" ry="13"/><ellipse cx="82" cy="42" rx="9" ry="13"/>'))
    out["auto-strategy"] = ("royal-blue", simple(
        '<circle cx="50" cy="22" r="16"/><path d="M 36 40 H 64 L 72 74 H 28 Z"/><rect x="18" y="74" width="64" height="12" rx="6"/><rect x="10" y="88" width="80" height="9" rx="4"/>'))
    out["auto-various"] = ("slate-gray", simple(dots([(x, y) for x in (14, 50, 86) for y in (14, 50, 86)]).replace('r="6.5"', 'r="10"')))
    out["auto-asiaticboard"] = ("dusk-blue", simple('<circle cx="34" cy="50" r="30"/><circle cx="68" cy="50" r="27" fill="none" stroke="#ffffff" stroke-width="9"/>'))
    out["arcade"] = ("vivid-red", simple(
        '<rect x="30" y="70" width="40" height="10" rx="3"/><rect x="14" y="80" width="72" height="16" rx="4"/><rect x="47" y="28" width="6" height="44"/>'
        '<circle cx="50" cy="20" r="16"/>'))
    out["imageviewer"] = ("azure-blue", simple(
        '<path %s d="M 14 8 H 86 a 10 10 0 0 1 10 10 V 82 a 10 10 0 0 1 -10 10 H 14 a 10 10 0 0 1 -10 -10 V 18 a 10 10 0 0 1 10 -10 Z '
        'M 28 24 a 8 8 0 1 0 0.01 0 Z M 10 82 L 36 50 L 54 70 L 66 56 L 92 82 Z"/>' % cut))
    out["nowplaying"] = ("neon-magenta", simple(
        '<circle cx="50" cy="50" r="46"/><polygon points="40,30 72,50 40,70" fill="#000000" fill-opacity="0.38"/>'))
    out["internet"] = ("azure-blue", simple(
        ring(50, 50, 42, 7) + '<ellipse cx="50" cy="50" rx="18" ry="42" fill="none" stroke="#ffffff" stroke-width="6"/><path d="M 8 50 H 92 M 14 30 H 86 M 14 70 H 86" stroke="#ffffff" stroke-width="5"/>'))
    return out


# systems without a logo: label (\n = new line) and folder colour; typeset from Poppins Bold
TEXT = {
    "msx": ("MSX", "royal-blue"), "msx1": ("MSX", "royal-blue"), "msx2": ("MSX2", "royal-blue"), "msx2+": ("MSX2+", "royal-blue"),
    "msxturbor": ("MSX\nturbo R", "royal-blue"), "x68000": ("X68000", "dusk-blue"), "x1": ("X1", "dusk-blue"), "oric": ("ORIC", "vivid-red"),
    "ti99": ("TI-99", "vivid-orange"), "dragon32": ("DRAGON\n32", "spring-green"), "vic20": ("VIC-20", "royal-blue"), "c20": ("VIC-20", "royal-blue"),
    "c16": ("C16", "royal-blue"), "thomson": ("THOMSON", "slate-gray"), "tandy1k": ("TANDY\n1000", "slate-gray"), "samcoupe": ("SAM\nCOUPÉ", "vivid-red"),
    "spectravideo": ("SPECTRA\nVIDEO", "slate-gray"), "apfm1000": ("M-1000", "slate-gray"), "vg5k": ("VG 5000", "slate-gray"), "p2000t": ("P2000T", "slate-gray"),
    "camplynx": ("CAMPLYNX", "slate-gray"), "sg-1000": ("SG-1000", "royal-blue"), "sc-3000": ("SC-3000", "royal-blue"), "scv": ("SCV", "vivid-red"),
    "pv1000": ("PV-1000", "slate-gray"), "supervision": ("SUPER\nVISION", "slate-gray"), "supracan": ("SUPRA\nCAN", "vivid-orange"), "vsmile": ("V.SMILE", "spring-green"),
    "vis": ("VIS", "dusk-blue"), "plugnplay": ("PLUG\n& PLAY", "slate-gray"), "odyssey2": ("ODYSSEY\n2", "slate-gray"), "videopac": ("VIDEOPAC", "royal-blue"),
    "multivision": ("MULTI\nVISION", "slate-gray"), "ngage": ("N-GAGE", "spring-green"), "pico": ("PICO", "vivid-orange"), "pico8": ("PICO-8", "neon-magenta"),
    "tic80": ("TIC-80", "royal-blue"), "wasm4": ("WASM-4", "electric-violet"), "cps1": ("CPS-1", "vivid-red"), "cps2": ("CPS-2", "vivid-red"),
    "cps3": ("CPS-3", "vivid-red"), "hikaru": ("HIKARU", "vivid-orange"), "segastv": ("ST-V", "royal-blue"), "namco2x6": ("SYSTEM\n246 / 256", "vivid-red"),
    "zinc": ("ZiNc", "slate-gray"), "gaelco": ("GAELCO", "vivid-red"), "igs": ("IGS", "slate-gray"), "irem": ("IREM", "royal-blue"),
    "capcom": ("CAPCOM", "vivid-red"), "cave": ("CAVE", "vivid-red"), "jp": ("JP", "vivid-red"), "us": ("US", "royal-blue"), "br": ("BR", "spring-green"),
    "linux": ("LINUX", "sun-yellow"), "flatpak": ("FLATPAK", "azure-blue"), "lutris": ("LUTRIS", "vivid-orange"), "heroic": ("HEROIC", "electric-violet"),
    "gog": ("GOG", "electric-violet"), "epic": ("EPIC", "slate-gray"), "boom3": ("DOOM 3", "vivid-red"), "devilutionx": ("DEVILUTION\nX", "vivid-red"),
    "etlegacy": ("ET:\nLEGACY", "slate-gray"), "gemrb": ("GemRB", "dusk-blue"), "hurrican": ("HURRICAN", "azure-blue"), "openbor": ("OpenBOR", "vivid-orange"),
    "opengoal": ("OpenGOAL", "vivid-orange"), "openlara": ("OpenLara", "dusk-blue"), "solarus": ("SOLARUS", "sun-yellow"), "singe": ("SINGE", "neon-magenta"),
    "residualvm": ("Residual\nVM", "vivid-orange"), "tyrquake": ("TyrQuake", "vivid-orange"), "vitaquake2": ("Vita\nQuake 2", "vivid-orange"),
    "xash3d_fwgs": ("XASH3D", "vivid-orange"), "mugen": ("M.U.G.E.N", "vivid-red"), "pdark": ("PERFECT\nDARK", "slate-gray"), "dinothawr": ("DINOTHAWR", "azure-blue"),
    "pinballfx": ("PINBALL\nFX", "electric-violet"), "pinballfx2": ("PINBALL\nFX2", "electric-violet"), "pinballfx3": ("PINBALL\nFX3", "electric-violet"),
    "pinballm": ("PINBALL\nM", "electric-violet"), "fpinball": ("FUTURE\nPINBALL", "electric-violet"), "zaccariapinball": ("ZACCARIA\nPINBALL", "electric-violet"),
    "abuse": ("ABUSE", "vivid-red"), "actionmax": ("ACTION\nMAX", "vivid-orange"), 
    "hcl": ("HCL", "slate-gray"), "3do": ("3DO", "vivid-orange"), "msu-md": ("MSU-MD", "dusk-blue"), "flash": ("FLASH", "vivid-red"), "colecovision": ("COLECO\nVISION", "royal-blue"),
    "cgenius": ("COMMANDER\nGENIUS", "azure-blue"), "gamate": ("GAMATE", "silver"), "kirby": ("KIRBY", "neon-magenta"), "openjazz": ("OPENJAZZ", "spring-green"),
    "pygame": ("PYGAME", "spring-green"), "pyxel": ("PYXEL", "azure-blue"), "lcdgames": ("LCD\nGAMES", "slate-gray"), "mario": ("MARIO", "vivid-red"),
    "model2": ("MODEL 2", "royal-blue"), "model3": ("MODEL 3", "royal-blue"), "lowresnx": ("LOWRES\nNX", "azure-blue"), "scummvm": ("SCUMMVM", "vivid-orange"),
    "tyrian": ("TYRIAN", "azure-blue"), "systemsp": ("SYSTEM SP", "slate-gray"), "sgb-msu1": ("SGB\nMSU-1", "slate-gray"), "snes-msu": ("SNES\nMSU-1", "spring-green"),
    "snes-msu1": ("SNES\nMSU-1", "spring-green"), "snesmsu1": ("SNES\nMSU-1", "spring-green"),
    "wonderswan": ("WONDER\nSWAN", "slate-gray"), "odcommander": ("OD\nCOMMANDER", "slate-gray"), "retrobat": ("RETROBAT", "azure-blue"), "auto-quiz": ("?", "royal-blue"), "auto-adult": ("18+", "vivid-red"),
}


# logos that stay unreadable in one colour at icon size: the typeset label of TEXT is used instead
LABEL_FIRST = {"3do", "msu-md", "flash", "colecovision", "cgenius", "gamate", "hcl", "kirby", "openjazz", "pygame", "pyxel", "lcdgames", "mario", "model2", "model3",
               "lowresnx", "scummvm", "tyrian", "systemsp", "sgb-msu1", "snes-msu", "snes-msu1", "snesmsu1"}


def extras():
    """name -> (combo, entry): pictograms and typeset labels."""
    out = dict(pictograms())
    for name, (label, combo) in TEXT.items():
        out[name] = (combo, text_entry(label.replace("\\n", "\n")))
    return out


SONIC_TEAM_SVG = os.path.join(ROOT, "tools", "glyph_sources", "sonic-team-head.svg")        # Sonic Team isotype, eye = real hole
SNK_SVG = os.path.join(ROOT, "tools", "glyph_sources", "sonic-and-knuckles-mono.svg")      # Sonic & Knuckles logo traced to one colour


def source_glyph(path):
    """Glyph entry from a one-path source SVG (even-odd, so inner shapes stay transparent)."""
    text = open(path, encoding="utf-8").read()
    return {"svg": text.replace("<path", '<path fill="#ffffff"', 1)}


def triforce_entry():
    """Three triangles of the Triforce with the usual central gap."""
    def tri(a, b, c, shrink=0.93):
        cx, cy = (a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3
        return '<polygon points="%s" stroke="#ffffff" stroke-width="2" stroke-linejoin="round"/>' % " ".join(
            "%.2f,%.2f" % (cx + (p[0] - cx) * shrink, cy + (p[1] - cy) * shrink) for p in (a, b, c))
    top, left, right = (50, 10.2), (4, 89.9), (96, 89.9)   # equilateral: height = width * sqrt(3) / 2
    ml, mr, mb = (27, 50.05), (73, 50.05), (50, 89.9)
    return simple(tri(top, ml, mr) + tri(ml, left, mb) + tri(mr, mb, right))


SRC = os.path.join(ROOT, "tools", "glyph_sources")


def icon_set_glyph(folder, name):
    """Glyph entry from a single-colour 24 x 24 icon (Remix Icon / Simple Icons): its paths, white; the transparent 24 x 24 backdrop path is dropped."""
    text = open(os.path.join(SRC, folder, name + ".svg"), encoding="utf-8").read()
    paths = [p for p in re.findall(r"<path\b[^>]*/>", text) if 'fill="none"' not in p]
    body = "".join(re.sub(r'\s(?:fill|class|style)="[^"]*"', "", p) for p in paths)
    return {"svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="240" height="240"><g fill="#ffffff">%s</g></svg>' % body}


# name -> (folder colour, source folder, icon). Common entries and generic platforms: Remix Icon (Apache-2.0); store / Linux logos: Simple Icons (CC0).
# These replace whatever is there (hand-drawn pictograms, typeset labels, old logos), except the Windows icon, which is left as it is.
ICON_SETS = {
    "auto-favorites": ("azure-blue", "remixicon", "star-fill"),
    "auto-allgames": ("white", "custom", "controller-fill"),
    "auto-lastplayed": ("royal-blue", "remixicon", "history-fill"),
    "auto-neverplayed": ("spring-green", "remixicon", "sparkling-fill"),
    "auto-at2players": ("electric-violet", "remixicon", "group-fill"),
    "auto-at4players": ("electric-violet", "remixicon", "team-fill"),
    "auto-lightgun": ("vivid-red", "remixicon", "crosshair-2-fill"),
    "auto-wheel": ("vivid-orange", "remixicon", "steering-2-fill"),
    "auto-retroachievements": ("sun-yellow", "remixicon", "trophy-fill"),
    "auto-collections": ("white", "remixicon", "stack-fill"),
    "arcade": ("vivid-red", "remixicon", "game-fill"),
    "auto-verticalarcade": ("neon-magenta", "remixicon", "game-2-fill"),
    "imageviewer": ("azure-blue", "remixicon", "image-fill"),
    "nowplaying": ("neon-magenta", "remixicon", "play-circle-fill"),
    "internet": ("azure-blue", "remixicon", "global-fill"),
    "screenshots": ("slate-gray", "remixicon", "camera-fill"),
    "webapps": ("azure-blue", "remixicon", "window-fill"),
    "ports": ("slate-gray", "remixicon", "terminal-box-fill"),
    "linuxapps": ("sun-yellow", "simple-icons", "linux"),
    "linux": ("sun-yellow", "simple-icons", "linux"),
    "flatpak": ("azure-blue", "simple-icons", "flatpak"),
    "steam": ("dusk-blue", "simple-icons", "steam"),
    "epic": ("slate-gray", "simple-icons", "epicgames"),
    "heroic": ("electric-violet", "simple-icons", "heroicgameslauncher"),
    "lutris": ("vivid-orange", "simple-icons", "lutris"),
    "gog": ("electric-violet", "simple-icons", "gogdotcom"),
}
ICON_ALIASES = {"collections": "auto-collections", "custom-collections": "auto-collections", "favorites": "auto-favorites", "lightgun": "auto-lightgun"}


def library_icons():
    """name -> (combo, glyph entry) from the icon sets, plus the Retrobox cube for emuconfig / retrobox."""
    out = {name: (combo, icon_set_glyph(folder, icon)) for name, (combo, folder, icon) in ICON_SETS.items()}
    for alias, target in ICON_ALIASES.items():
        if target in out:
            out[alias] = out[target]
    cube = os.path.join(SRC, "retrobox-cube.svg")
    if os.path.isfile(cube):
        entry = {"svg": open(cube, encoding="utf-8").read()}
        out["emuconfig"] = ("white", entry)
        out["retrobox"] = ("white", entry)
    return out


def sonic_specials():
    """name -> (combo, glyph entry) for the Sonic family."""
    head, snk = source_glyph(SONIC_TEAM_SVG), source_glyph(SNK_SVG)
    return {"sonic": ("royal-blue", head), "sonicretro": ("azure-blue", head), "sonic-mania": ("vivid-orange", head),
            "sonic3-air": ("vivid-red", snk), "zelda": ("slate-gray", triforce_entry())}


def logo_file(name):
    """Best logo of a system for a white glyph: dark variants first (they are the light-on-dark ones), then anything."""
    base = ALIAS.get(name, name)
    cands = []
    d = os.path.join(LOGOS, base)
    if os.path.isdir(d):
        order = ["dark-eu", "dark", "dark-us", "dark-jp", "eu", "us", "jp", "light-eu", "light", "light-us", "light-jp"]
        cands += [os.path.join(d, o + ".svg") for o in order]
    cands.append(os.path.join(LOGOS, base + ".svg"))
    return next((c for c in cands if os.path.isfile(c)), None)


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


def folder_markup(combo):
    """Folder body copied from a hand-made icon (two paths, gradients linearGradient16/18_tint)."""
    src = open(os.path.join(ICONS, "snes.svg"), encoding="utf-8").read()
    group = re.search(r'<g id="g50"[^>]*>.*?</g>', src, re.S).group(0)
    top, bottom = COMBOS[combo]

    def grad(num, y1, y2, c0, c1):
        return ('<linearGradient data-orig="%s,%s" x1="%s" y1="%s" x2="%s" y2="%s" gradientUnits="userSpaceOnUse" id="linearGradient%d_tint">'
                '<stop style="stop-color:#%s;stop-opacity:1;" offset="0" /><stop style="stop-color:#%s;stop-opacity:1;" offset="1" /></linearGradient>'
                % (c0, c1, 55.033333 if num == 16 else 67.73333, y1, 55.033333 if num == 16 else 67.73333, y2, num, c0, c1))
    defs = "<defs>" + grad(16, 6.3499999, 18.520824, top, bottom) + grad(18, 18.520832, 129.11667, top, bottom) + "</defs>"
    return defs, group


def build_icon(name, combo, glyph):
    defs, folder = folder_markup(combo)
    body = re.sub(r'\s(?:sodipodi|inkscape):[\w-]+="[^"]*"', "", folder + "\n" + glyph)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 135.46666 135.46667" version="1.1">\n'
            + defs + '\n<g id="layer1">\n' + body + '\n</g>\n</svg>\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="rebuild icons made by this script")
    ap.add_argument("--only", default="", help="comma separated names")
    ap.add_argument("--sheet", default="", help="write a contact sheet PNG of the generated icons")
    args = ap.parse_args()
    only = {n for n in args.only.split(",") if n}
    jobs = {}
    for fname in sorted(os.listdir(LOGOS)):
        stem = fname[:-4] if fname.endswith(".svg") else fname
        if fname.startswith("README") or " " in stem:   # names with spaces are not ES system names
            continue
        path = logo_file(stem)
        if path:
            jobs[stem] = ("logo", path)
    for alias in ALIAS:
        jobs.setdefault(alias, ("logo", logo_file(alias)))
    for name, (combo, entry) in collections().items():
        jobs[name] = ("coll", (combo, entry))
    fallback = extras()
    if os.path.isfile(SONIC_TEAM_SVG):
        for name, value in sonic_specials().items():   # hand-made compositions beat logos and labels
            jobs[name] = ("coll", value)
    for name, value in fallback.items():
        if name not in jobs or jobs[name][0] != "logo" or name in LABEL_FIRST:   # a real logo beats a typeset label
            jobs[name] = ("coll", value)
    library = library_icons()
    for name, value in library.items():   # icon-set glyphs beat everything else
        jobs[name] = ("coll", value)
    done, skipped, failed = [], [], []
    for name, (kind, data) in sorted(jobs.items()):
        if only and name not in only:
            continue
        out = os.path.join(ICONS, name + ".svg")
        if os.path.exists(out):
            if not args.force or (MARK not in open(out, encoding="utf-8").read() and name not in library):
                skipped.append(name)
                continue
        if kind == "logo":
            combo = COLOR.get(name, DEFAULT)
            raw = open(data, encoding="utf-8").read()
            mono = best_mono(raw)
            glyph = mono and glyph_group(mono)
            if glyph is None:   # no potracer / OpenCV, or a logo that cannot be traced: keep the recoloured logo as it is
                text = best_whiten(raw)
                glyph = None if text is None else glyph_group({"svg": text, "picto": False})
        else:
            combo, entry = data
            glyph = glyph_group(entry)
        if glyph is None and kind == "logo" and name in fallback:   # unusable logo: typeset label instead
            combo, entry = fallback[name]
            glyph = glyph_group(entry)
        if glyph is not None:
            glyph = tinted(glyph, NAME_TINT.get(name) or COMBO_TINT.get(combo))
        if glyph is None:
            failed.append(name)
            if os.path.exists(out) and MARK in open(out, encoding="utf-8").read():
                os.remove(out)   # stale icon of an earlier run
            continue
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(build_icon(name, combo, glyph))
        done.append(name)
    print("built %d: %s" % (len(done), " ".join(done)))
    print("kept existing %d, no usable logo %d: %s" % (len(skipped), len(failed), " ".join(failed)))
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
