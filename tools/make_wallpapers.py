#!/usr/bin/env python3
"""Generate assets/wallpapers/<name>.svg: the grid of squares of retrostation's Home, 1920x1080, one per colour set.

Same drawing as squares() in retrostation (es-app/src/views/WallpaperPatterns.cpp): one square in the middle of the
screen and the others growing towards the edges, which cut the last ones. The page is the <bg> of the colour set; the
colour of the squares and their opacity (middle and sides of the screen) are the ones of its Palette.h.
"""
import math
import re
from itertools import accumulate, product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 1920, 1080
SCALE = HEIGHT / 720
PITCH = 88 * SCALE
SMALLEST, LARGEST = 34, 81  # side of the squares, for a screen of 720 lines
GROWTH = list(accumulate((1, 1, 2, 3, 5, 8, 13, 21, 34)))  # Fibonacci: what a square has grown at each step
STOPS = 16  # of the horizontal gradient, that follows a curve

WALLPAPERS = {  # name: (colour set, squares, opacity in the middle, opacity at the sides)
    "dark": ("black.xml", "#7c9cd8", 0x20, 0x12),
    "light-gray": ("light-gray.xml", "#5c7cb0", 0x10, 0x1C),
}


def side_at(distance):
    """Return the side of a square by its distance to the middle, counted in squares."""
    step = int(distance)
    if step + 1 >= len(GROWTH):
        return LARGEST * SCALE
    before = GROWTH[step - 1] if step else 0
    return min(LARGEST, SMALLEST + before + (GROWTH[step] - before) * (distance - step)) * SCALE


def squares():
    """Return the path with every square."""
    columns, rows = int(WIDTH / 2 / PITCH) + 1, int(HEIGHT / 2 / PITCH) + 1
    path = []
    for row, column in product(range(-rows, rows + 1), range(-columns, columns + 1)):
        side = side_at(math.hypot(row, column))
        x, y = (WIDTH - side) / 2 + column * PITCH, (HEIGHT - side) / 2 + row * PITCH
        path.append(f"M{x:.2f} {y:.2f}h{side:.2f}v{side:.2f}h{-side:.2f}z")
    return "".join(path)


def gradient(color, middle, sides):
    """Return the stops of the gradient that goes across the screen."""
    stops = []
    for index in range(STOPS + 1):
        offset = index / STOPS
        opacity = middle + (sides - middle) * (2 * offset - 1) ** 2
        stops.append(f'<stop offset="{offset:g}" stop-color="{color}" stop-opacity="{opacity / 255:.4f}"/>')
    return "".join(stops)


def main():
    """Write the wallpapers."""
    path = squares()
    for name, (file_name, color, middle, sides) in WALLPAPERS.items():
        xml = (ROOT / "_inc" / "colorsets" / file_name).read_text(encoding="utf-8")
        page = re.search(r"<bg>(\w{6})</bg>", xml).group(1).lower()
        target = ROOT / "assets" / "wallpapers" / f"{name}.svg"
        target.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">\n'
            f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{WIDTH}" y2="0">'
            f"{gradient(color, middle, sides)}</linearGradient></defs>\n"
            f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#{page}"/>\n<path fill="url(#g)" d="{path}"/>\n</svg>\n',
            encoding="utf-8",
        )
        print("written", target.relative_to(ROOT))


if __name__ == "__main__":
    main()
