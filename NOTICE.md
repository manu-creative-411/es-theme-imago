# Notice - licences in this package (es-theme-imago)

This theme is a **collection of separate works under different licences**. Nothing here relicenses a third-party part.
Informational only, not legal advice; check each source before redistributing.

## 1. Own work of the theme author
Layouts and options XML, colour sets, `tools/`, `assets/ui/neon-*.png`, `assets/ui/panel-*.png`, `assets/ui/button-light.png`, the wallpapers `assets/wallpapers/*.svg` (the pattern of retrostation, by the author), `assets/icons/gamepad.svg` (author's controller icon),
the console folder icons `_inc/system_icons/` (author's work: folder shapes, gradients and glyphs).

**Licence: CC0-1.0** (public domain dedication; chosen by the author: *the least restrictive of the licences present in the package*, and no attribution is required for these files).
To the extent possible under law, the author has waived all copyright and related rights to the files listed above.
https://creativecommons.org/publicdomain/zero/1.0/
Limit of the rule: it only applies to files that are really the author's own. A file that is an *adaptation* of a ShareAlike / NonCommercial work
(e.g. a layout copied from another theme) must keep that licence. The console glyphs drawn on the folder icons depict trademarks of their owners; the licence covers the author's drawing, not the trademarks.

## 2. Menu icons and text-input images - `assets/icons/menu-icon-*.svg`, `gun.svg`, `wheel.svg`, `menu-textinput*.png`
Taken from **es-theme-iconic** (author's fork https://github.com/manu-creative-411/es-theme-iconic), forked from **Delgan/iconic-es** (https://github.com/Delgan/iconic-es),
a port of **Siddy212/iconic-es-de** (https://github.com/Siddy212/iconic-es-de).
- Delgan/iconic-es: repository `LICENSE` is **CC0-1.0**; its README names the artists whose artwork the theme uses.
- Siddy212/iconic-es-de: repository `LICENSE` is **CC0-1.0**, but its README states **CC BY-NC-SA** ("not to be used for commercial purposes"). The two statements conflict.
- The authorship of these images is not documented in those repositories. Until the authors confirm otherwise, treat them conservatively as **CC BY-NC-SA** (attribution, non-commercial).
- `menu-icon-games.svg` is the die of **Remix Icon** 4.5.0 (`dice-fill`, Apache License 2.0, (c) Remix Design), made white.
- `menu-icon-update.svg` is the two arrows in a circle of **Remix Icon** 4.9.1 (`loop-right-line`, Apache License 2.0, (c) Remix Design), made white.
- They are only seen in frontends without icons of their own: in retrostation the icons are the ones of the frontend, which are not in this package.

### 3b. Loading screen artwork - `assets/splash/`
Copied from **es-theme-iconic** (`_inc/splash`, `_inc/other`; CC0-1.0, except its `_default.png`, which is not used). The distribution logos (Retrobox, Batocera, RetroBat, Knulli, Recalbox, EmuELEC) are trademarks of their owners; the licence covers only the drawing, not the marks.

## 3. Console artwork - `_inc/system_bg`, `_inc/system_logos`
Stated by the author to come from **es-theme-carbon** by fabricecaruso (https://github.com/fabricecaruso/es-theme-carbon), a fork of RetroPie/es-theme-carbon
(theme "Carbon" by **Rookervik**, based on *simple* by Nils Bonenberger).
- Licence of Carbon: **CC BY-NC-SA 4.0** (the repository README reproduces the Attribution-NonCommercial-ShareAlike text). Attribution + **non-commercial** + ShareAlike for adaptations.
- Carbon's images are in turn collected from other places (some Carbon forks credit *Viking* and *dragon57* / Launchbox *Nostalgia* for logo images), and the console logos
  are trademarks of their owners. Carbon's licence does not clear those rights.
- Some backgrounds in `_inc/system_bg/collections/` look like game artwork (e.g. *Aladdin*, *Arkanoid*) rather than Carbon console art. Confirm their origin.

## 3b. Alternative system icon sets - `_inc/icons_iisu/`, `_inc/icons_alekfull/` (option "System icon set")
The artwork in these two folders is **not the theme author's work**. It belongs to the authors of the repositories it was taken from, and those repositories state no licence.
All rights remain with them; the files are included only so the icons can be selected in the theme, with credit. If an author asks for the files to be removed, they will be removed.
- `_inc/icons_iisu/`: from **iiSU Interpreted** by VictorUnlocked (https://github.com/VictorUnlocked/iisu-interpreted-es-de), a port of the iiSU interface to ES-DE
  (`_inc/systems/artwork/*.webp`). Converted to JPEG, 400 px, renamed to Batocera system names.
- `_inc/icons_alekfull/`: from **ALEKFULL NX** by Alekfull (https://github.com/fagnerpc/Alekfull-NX) (`assets/logos/*.jpg`; the author states in that repository that the artwork was made from scratch
  and that the theme is not authorised for commercial use). Copied without changes except renaming to Batocera system names.
- Only consoles, handhelds, computers and arcade platforms were taken (list in `tools/import_icon_sets.py`). The system logos and every other asset of those repositories are not included.
- Console logos and names in the artwork are trademarks of their owners.

## 4. Fonts - `assets/fonts/`
**Poppins** (Light, Regular, Medium, SemiBold, Bold), Copyright 2014-2017 Indian Type Foundry, SIL Open Font License 1.1 (https://openfontlicense.org). Notice and licence URL are embedded in the font files and repeated in `assets/fonts/FONT-LICENSE.txt`. Unmodified.
**Nunito** (Regular, Medium, SemiBold, Bold), Copyright 2014 The Nunito Project Authors (https://github.com/googlefonts/nunito), SIL Open Font License 1.1: `assets/fonts/Nunito-OFL.txt`. Static instances of the variable font, outlines not modified.

## 5. Obligations of the third-party parts and how this package meets them
| Part | Licence | Obligations | Done here |
|---|---|---|---|
| Carbon console art (`system_bg`, `system_logos`) | CC BY-NC-SA 4.0 | same as above | credited in section 3; **if any Carbon file was altered (resized, recoloured, converted, renamed), write it here: ______** |
| Iconic menu icons / text-input images | treated as CC BY-NC-SA (authorship undocumented) | credit + non-commercial | credited in section 2 |
| Generated system icons (`_inc/system_icons`, marker `data-glyph`) | derived from the Carbon logos (CC BY-NC-SA 4.0) + Poppins outlines (OFL) | same as the Carbon row: the logo marks are adaptations (recoloured white, scaled) and stay CC BY-NC-SA 4.0; own pictograms are the theme author's | `tools/make_glyph_icons.py` |
| Remix Icon glyphs (`tools/icons/glyphs/` (Remix Icon files), used for favourites, all games, 2/4 players, arcade, webapps, ports, screenshots...) | Apache License 2.0, (c) Remix Design | keep the licence notice when redistributing | `tools/make_glyph_icons.py` |
| Game controller glyph (`tools/icons/glyphs/auto-allgames.svg`, used for `auto-allgames`) | drawn by the assistant in the style of Remix Icon for this theme; CC BY-NC-SA like the theme | none | `tools/make_glyph_icons.py` |
| Simple Icons logos (`tools/icons/glyphs/`: Steam, Epic Games, Heroic, Lutris, GOG, Flatpak, Linux) | icon shapes CC0 1.0; the brands are trademarks of their owners | trademarks: personal use / nominative use only | `tools/make_glyph_icons.py` |
| Retrobox cube (`tools/icons/glyphs/emuconfig.svg`, from `retrobox-core/share/icons/retrobox_logo.svg`) | Retrobox project logo, by the theme author | same terms as the Retrobox project | `tools/make_glyph_icons.py` |
| Sonic Team head and Sonic & Knuckles logo (`tools/icons/glyphs/sonic.svg`, `sonic3-air.svg`, used for the `sonic`, `sonicretro`, `sonic-mania` and `sonic3-air` icons) | SEGA / Sonic Team trademarks, supplied by the theme author (the S&K one traced to one colour); no licence stated | personal use only; remove these icons and the source files before redistributing the theme | `tools/make_glyph_icons.py` |
| Poké Ball glyph (`tools/icons/glyphs/pokemon.svg`, used for the `pokemon` icon) | drawn by the theme author; Nintendo / Creatures / GAME FREAK trademark | personal use only; remove the icon and the source file before redistributing the theme | `tools/make_glyph_icons.py` |
| Poppins | SIL OFL 1.1 | keep copyright + licence with the fonts; do not sell the fonts alone; no modified version named "Poppins" | `assets/fonts/FONT-LICENSE.txt`; files unmodified |
| Nunito | SIL OFL 1.1 | keep copyright + licence with the fonts; do not sell the fonts alone | `assets/fonts/Nunito-OFL.txt`, `assets/fonts/FONT-LICENSE.txt` |

Because of the NonCommercial parts, the package as a whole must not be sold or monetised. The author's own files (section 1) are CC0 and impose nothing on anyone.

## 6. Open items
- Alternative icon sets (section 3b): no licence in the upstream repositories; ask the authors for explicit permission (or an open licence) if the theme is distributed widely.
- Origin of some `system_bg/collections` images (e.g. *Aladdin*, *Arkanoid*): not Carbon console art as far as can be told. Document or remove them.
- Authorship of the Iconic menu icons and text-input images: replace them with own or clearly licensed ones to remove the uncertainty.
- Official `OFL.txt` text next to the fonts (optional; the notice is already in the font files).
