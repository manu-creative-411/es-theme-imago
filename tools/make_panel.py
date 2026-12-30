#!/usr/bin/env python3
"""Generate assets/ui/panel-<scheme>.png, the background of the menus (nine-patch, used with cornerSize 16).

It is the look of the cards: an edge that goes from panelLip to panelShade around a body that goes from panelTop
to panelBot. The frontend multiplies the image by the colour of <menuBackground>, which is panelLip, so every
pixel is stored relative to that colour. Run it again after changing any of the four in a colour set.
"""
import re
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
COLOR_SETS = {"dark": "black.xml", "light": "light-gray.xml"}
SIZE, RADIUS, LIP = 96, 14, 1.5
SCALE = 8  # supersampling of the outline


def read_color(xml, name):
    """Return the RGB colour that a colour set gives to a variable."""
    return ImageColor.getrgb("#" + re.search(rf"<{name}>(\w{{6}})</{name}>", xml).group(1))


def gradient(top, bottom, tint):
    """Return a vertical gradient, relative to the tint."""
    image = Image.new("RGB", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    for y in range(SIZE):
        part = y / (SIZE - 1)
        color = [round((a + (b - a) * part) * 255 / t) for a, b, t in zip(top, bottom, tint)]
        draw.line((0, y, SIZE, y), fill=tuple(color))
    return image


def outline(inset):
    """Return the mask of the rounded rectangle, inset from the borders of the image."""
    mask = Image.new("L", (SIZE * SCALE, SIZE * SCALE))
    start, end = inset * SCALE, (SIZE - inset) * SCALE - 1
    ImageDraw.Draw(mask).rounded_rectangle((start, start, end, end), (RADIUS - inset) * SCALE, fill=255)
    return mask.resize((SIZE, SIZE), Image.Resampling.BOX)


def main():
    """Write one image per colour scheme."""
    for scheme, file_name in COLOR_SETS.items():
        xml = (ROOT / "_inc" / "colorsets" / file_name).read_text(encoding="utf-8")
        lip, top, bottom, shade = (read_color(xml, name) for name in ("panelLip", "panelTop", "panelBot", "panelShade"))
        image = gradient(lip, shade, lip)
        image.paste(gradient(top, bottom, lip), mask=outline(LIP))
        image.putalpha(outline(0))
        target = ROOT / "assets" / "ui" / f"panel-{scheme}.png"
        image.save(target, optimize=True)
        print("written", target.relative_to(ROOT))


if __name__ == "__main__":
    main()
