# Generated system icons

The folder icons of `_inc/system_icons` that have a one-colour glyph on a coloured folder are **generated from data**:

| What | Where |
|------|-------|
| Folder colours and glyph tones (names, hex) | [`tools/colors.yml`](../colors.yml) (human version: the tables below) |
| Every glyph, one SVG each | `tools/icons/glyphs/` |
| One definition per icon | `tools/icons/<name>.yml` (as many ymls as icons) |
| The script | `tools/make_glyph_icons.py` |

Every icon has a yml, the hand-made ones too (`kind: handmade`: their glyph, drawn in Inkscape, was moved to `glyphs/` untouched; rebuilding them gives the very same image). Only these have no yml: `_folder`, `_template`, `_template_app` (templates; `_folder` is made by `make_folder_icons.py`) and `app_j2me_loader` (a copy of `j2me`).
The script never overwrites an existing icon unless `--force` is given, and then only the ones it generated itself (they carry the `data-glyph` marker); the hand-made ones are only rebuilt with `--handmade`.

## Icon definition (`tools/icons/<name>.yml`)

`<name>` is the icon name (`_inc/system_icons/<name>.svg`, i.e. the system name in ES).

```yaml
folder: royal-blue     # folder colour name (table below), or [top, bottom] hex pair  (default: white)
glyph: sun-yellow      # glyph tone: tone name | folder colour name | hex  (default: the folder's default tone)
kind: logo             # logo | shape | handmade                         (default: shape)
size: logo             # logo | picto                                    (default: logo)
source: pce-cd         # glyph file name to use when it is not <name>    (optional)
region: [jp, us]       # preferred region/variant tokens, first match wins (optional)
```

* `kind: logo`: the glyph is a multi-colour console logo. It is traced into **one single colour**: several whitening modes are tried, rasterised, scored by legibility (edge recall, extent, thin-detail loss) and the best one is traced with potrace. Falls back to simple recolouring if potracer/OpenCV are missing.
* `kind: shape`: the glyph is already one colour (a pictogram, an icon from an icon set, a typeset label); it is only fitted into the folder. Its fills should be `#ffffff` (a `#000000` fill means a translucent dark detail).
* `kind: handmade`: the glyph file is the artwork of a hand-made icon (its own colours, position and size); `size` and `glyph` are ignored. `folder:` is usually the exact `[top, bottom]` pair the icon always had; replace it with a colour name to move it to the palette.
* `size: logo` fits the glyph in a smaller box (area 66, max 94 x 64), `size: picto` in a bigger one (area 76, max 94 x 76) for compact pictograms and icon-set glyphs.
* **Defaults**: without `glyph:` the glyph takes the default tone of its folder colour (table below: a light tint of the folder hue on the dark and saturated folders, a dark shade on yellow, white and silver). Without `folder:` the icon is a `white` folder with the dark `ink` glyph. So an icon yml is normally just `folder: <name>`, and a `glyph:` line is an exception (Zelda's yellow triforce on a grey folder, the yellow star on the blue favourites folder).
* `glyph:` examples: `mist` (tone), `toasted` (tone), `sun-yellow` (folder colour: a yellow glyph on another folder, e.g. the Zelda triforce on `slate-gray`), `ffcc00` (raw hex). For dark tones the translucent holes of the glyph turn white so details remain readable.
* Several icons can share a glyph with `source:` (`linuxapps` uses `linux`, `sonic`/`sonicretro`/`sonic-mania` use the Sonic Team head, `favorites` uses `star-inset`...).

## Glyph files (`tools/icons/glyphs/`)

One folder for all of them. The file name is `<source>[.token[.token]].svg`; **region / variant tokens** are dot separated and go after the name:

| Token | Meaning |
|-------|---------|
| `dark` | logo drawn for dark backgrounds |
| `light` | logo drawn for light backgrounds |
| `eu`, `us`, `jp` | regional logo |

Examples: `atari2600.svg`, `wonderswan.dark.svg`, `wonderswan.light.svg`, `snes.us.svg`, `snes.dark.jp.svg` (token order is free).
When a name has several files the first existing one of this list is used: `dark.eu`, `dark`, `dark.us`, `dark.jp`, `eu`, `us`, `jp`, `light.eu`, `light`, `light.us`, `light.jp`, then the file without tokens. A yml `region:` list goes first (`region: [jp]` picks `snes.jp.svg`).

Typeset labels (Poppins Bold converted to paths) and pictograms are plain glyph files too, so everything that appears on an icon is a file in this folder.
`tools/make_star_inset.py` regenerates `star-inset.svg`.

## Colours

![palette](palette.png)

`python3 tools/make_glyph_icons.py --palette tools/icons/palette.png` redraws that image from `colors.yml`.

### Folder colours (gradient top to bottom)

| Name | Top | Bottom | Default glyph tone | Icons using it |
|------|-----|--------|--------------------|-------------------|
| `vivid-red` | `#f23030` | `#b01c24` | `blush` | 52 icons, e.g. `abuse`, `amiga`, `amiga1200`, `amigacd32`, `amigacdtv` |
| `vivid-orange` | `#ff7a0d` | `#cc5200` | `peach` | 34 icons, e.g. `3do`, `actionmax`, `amstradcpc`, `atarijaguarcd`, `auto-racedriving` |
| `sun-yellow` | `#fcc60a` | `#e69000` | `toasted` | 13 icons, e.g. `auto-action`, `auto-casual`, `auto-reflection`, `auto-retroachievements`, `intellivision` |
| `spring-green` | `#10d455` | `#0c9a3c` | `mint` | 19 icons, e.g. `atarist`, `auto-adventure`, `auto-neverplayed`, `auto-platform`, `br` |
| `azure-blue` | `#0e96f5` | `#0e66bd` | `sky` | 25 icons, e.g. `auto-educational`, `auto-favorites`, `auto-huntingandfishing`, `auto-shootemup`, `bennugd` |
| `royal-blue` | `#2058cc` | `#153f96` | `periwinkle` | 36 icons, e.g. `adam`, `arcadia`, `arduboy`, `auto-lastplayed`, `auto-puzzle` |
| `electric-violet` | `#7a3cf5` | `#5628bd` | `lavender` | 14 icons, e.g. `auto-at2players`, `auto-at4players`, `auto-pinball`, `auto-roleplayings`, `fpinball` |
| `neon-magenta` | `#d018f5` | `#9a10b5` | `orchid` | 10 icons, e.g. `auto-demo-pt`, `auto-demo`, `auto-musicanddance`, `auto-verticalarcade`, `casloopy` |
| `slate-gray` | `#565e68` | `#383e46` | `fog` | 48 icons, e.g. `advision`, `apfm1000`, `auto-playingcards`, `auto-simulation`, `auto-spinner` |
| `dusk-blue` | `#2a6486` | `#1b4560` | `mist` | 17 icons, e.g. `auto-asiaticboard`, `auto-compilation`, `fm7`, `fmtowns`, `gemrb` |
| `silver` | `#bdc6cf` | `#8b9198` | `steel` | 3 icons, e.g. `apple2`, `apple2gs`, `gamate` |
| `white` | `#ffffff` | `#d3dae2` | `ink` | 7 icons, e.g. `auto-allgames`, `auto-collections`, `collections`, `custom-collections`, `emuconfig` |

### Glyph tones

Every folder colour has two equivalent tones with its own hue (circular mean of the top and bottom hue): a **light tint** (lightness 0.93, saturation 0.9, 0.3 for the grey folders: almost white, with a hint of the folder colour) and a **dark shade** (lightness 0.125, saturation capped at 0.84: "the same colour, in shadow"). The light tint is the default glyph of the dark and saturated folders, the dark shade the default of the light folders (`sun-yellow`, `white`, `silver`). Both can be used on any icon (`glyph: oxblood`).

| Tone | Hex | Equivalent of folder | Notes |
|------|-----|----------------------|-------|
| `white` | `#ffffff` | none | neutral glyph, not the default of any folder |
| `blush` | `#fdddde` | `vivid-red` | default of `vivid-red` |
| `peach` | `#fdebdd` | `vivid-orange` | default of `vivid-orange` |
| `cream` | `#fdf4dd` | `sun-yellow` |  |
| `mint` | `#ddfde8` | `spring-green` | default of `spring-green` |
| `sky` | `#ddeffd` | `azure-blue` | default of `azure-blue` |
| `periwinkle` | `#dde8fd` | `royal-blue` | default of `royal-blue` |
| `lavender` | `#e7ddfd` | `electric-violet` | default of `electric-violet` |
| `orchid` | `#f8ddfd` | `neon-magenta` | default of `neon-magenta` |
| `fog` | `#e8ecf3` | `slate-gray` | default of `slate-gray` |
| `mist` | `#ddf1fd` | `dusk-blue` | default of `dusk-blue` |
| `pearl` | `#e8edf3` | `silver` |  |
| `toasted` | `#3b2a05` | `sun-yellow` | default of `sun-yellow` |
| `ink` | `#2b3340` | `white` | default of `white` |
| `oxblood` | `#360a0b` | `vivid-red` |  |
| `rust` | `#3b1c05` | `vivid-orange` |  |
| `forest` | `#083719` | `spring-green` |  |
| `deep-azure` | `#072238` | `azure-blue` |  |
| `midnight` | `#0c1934` | `royal-blue` |  |
| `aubergine` | `#180b35` | `electric-violet` |  |
| `plum` | `#300838` | `neon-magenta` |  |
| `graphite` | `#1d2023` | `slate-gray` |  |
| `deep-teal` | `#11232f` | `dusk-blue` |  |
| `steel` | `#34404c` | `silver` | default of `silver` |

Tones starting with the light tints (`blush` ... `pearl`) are listed first, then the dark shades (`toasted` ... `steel`). A glyph can also use any folder colour as its tone (`glyph: sun-yellow` gives `#fcc60a`) or a raw hex colour.
New colours: add a line under `folders:` or `tones:` of `tools/colors.yml` (hex without `#`); nothing else needs changing.

## How to...

**Add an icon**: put the glyph in `tools/icons/glyphs/<name>.svg` (a logo of any colours, or a white shape), write `tools/icons/<name>.yml` (usually just `folder: <colour>`) and run the commands below with `--only <name>`.

**Change a colour of one icon**: edit `folder:` / `glyph:` in its yml. **Change a colour everywhere**: edit `tools/colors.yml`.

**Rebuild everything**:

```sh
pip install pyyaml pillow numpy opencv-python potracer   # shapely only for make_star_inset.py; rsvg-convert is required
python3 tools/make_glyph_icons.py --force [--handmade] [--only a,b] [--sheet sheet.png]
python3 tools/make_folder_icons.py     # pastel / saturation of the folder gradients
python3 tools/make_folder_shadow.py    # folder drop shadows
python3 tools/build_assets.py          # alias copies, wallpapers
```
