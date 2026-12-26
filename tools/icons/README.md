# Generated system icons

The folder icons of `_inc/system_icons` that have a one-colour glyph on a coloured folder are **generated from data**:

| What | Where |
|------|-------|
| Folder colours and glyph tones (names, hex) | [`tools/colors.yml`](../colors.yml) (human version: the tables below) |
| Every glyph, one SVG each | `tools/icons/glyphs/` |
| One definition per icon | `tools/icons/<name>.yml` (as many ymls as icons) |
| The script | `tools/make_glyph_icons.py` |

Every system icon has a yml, whoever drew its glyph; all of them are treated the same way. Only `_folder`, `_template`, `_template_app` (templates; `_folder` is made by `make_folder_icons.py`) and `app_j2me_loader` (a copy of `j2me`) have none.
An existing icon is only overwritten with `--force`; to edit one by hand, change its glyph file or its yml and rebuild it with `--only <name> --force`.

## Icon definition (`tools/icons/<name>.yml`)

`<name>` is the icon name (`_inc/system_icons/<name>.svg`, i.e. the system name in ES).

```yaml
folder: royal-blue     # folder colour name (table below), or [top, bottom] hex pair  (default: white)
glyph: sun-yellow      # glyph tone: tone name | folder colour name | hex  (default: the folder's default tone)
size: logo             # logo | picto                                    (default: logo)
source: pce-cd         # glyph file name to use when it is not <name>    (optional)
region: [jp, us]       # preferred region/variant tokens, first match wins (optional)
```

* `size: logo` fits the glyph in a smaller box (area 72, max 100 x 70), `size: picto` in a bigger one (area 82, max 100 x 82) for compact pictograms and icon-set glyphs.
* **Defaults**: without `glyph:` the glyph takes the default tone of its folder colour (table below: a light tint of the folder hue on the dark and saturated folders, a dark shade on yellow, light blue, white and silver). Without `folder:` the icon is a `white` folder with the dark `ink` glyph. So an icon yml is normally just `folder: <name>`, and a `glyph:` line is an exception (Zelda's yellow triforce on a grey folder, the orange star on the white favourites folder, the light Sonic head on light blue).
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

### The 256 x 256 canvas

Every glyph file has the same form: `viewBox="0 0 256 256"`, the glyph in **white**, **one colour**, and **centred on the canvas** (marker attribute `data-canvas="256"`). Inside the canvas it can be as big as it likes (the tool leaves a 8 unit margin: at most 240 wide or tall).
The generator scales a glyph to the size class of its icon (`size:`) from the size of its ink, and then puts the **centre of the canvas** on the centre of the glyph box of the folder. So glyphs never drift when the icons are rebuilt, and if you move a glyph inside its canvas (an optical correction for a play triangle, say) the offset is kept.

Typeset labels, pictograms, icon-set glyphs and traced logos are all plain glyph files in this form.
`tools/make_star_inset.py` regenerates `star-inset.svg` and `burst-inset.svg` (the shape with an inset outline).

### `tools/normalize_glyphs.py`: bring any SVG into that form

```sh
python3 tools/normalize_glyphs.py myglyph.svg ...        # a single-colour SVG (any size / viewBox): wrapped and centred on the canvas
python3 tools/normalize_glyphs.py --trace  somelogo      # a multi-colour logo: whitened, traced into ONE simplified white path, centred
python3 tools/normalize_glyphs.py --recolour somelogo    # same, but keeping the logo's own shapes (when tracing loses details)
python3 tools/normalize_glyphs.py --simplify 0..3 ...    # tracing detail: 0 faithful ... 3 very simple (default 2)
python3 tools/normalize_glyphs.py                        # every glyph that is not canonical yet
```

Names are `tools/icons/glyphs/<name>.svg` (all region variants of it) or file paths. The tracing tries several recolouring modes and keeps the one that keeps the logo most legible (edges kept, size kept, thin details not lost); embedded bitmaps are dropped. Files already canonical are skipped unless `--force`.

## Colours

![palette](palette.png)

`python3 tools/make_glyph_icons.py --palette tools/icons/palette.png` redraws that image from `colors.yml`.

### Folder colours (gradient top to bottom)

| Name | Top | Bottom | Default glyph tone | Icons using it |
|------|-----|--------|--------------------|-------------------|
| `vivid-red` | `#f23030` | `#b01c24` | `blush` | 63 icons, e.g. `3ds`, `3dsen`, `abuse`, `amiga`, `amiga1200` |
| `vivid-orange` | `#ff7a0d` | `#cc5200` | `peach` | 46 icons, e.g. `3do`, `actionmax`, `amstradcpc`, `atarijaguar`, `atarijaguarcd` |
| `sun-yellow` | `#fcc60a` | `#e69000` | `toasted` | 19 icons, e.g. `atarilynx`, `auto-action`, `auto-casual`, `auto-reflection`, `auto-retroachievements` |
| `spring-green` | `#10d455` | `#0c9a3c` | `mint` | 24 icons, e.g. `android`, `androidapps`, `atarist`, `auto-adventure`, `auto-neverplayed` |
| `aquamarine` | `#10c4a4` | `#08806c` | `foam` | 12 icons, e.g. `atomiswave`, `auto-educational`, `auto-huntingandfishing`, `dinothawr`, `hurrican` |
| `azure-blue` | `#1cc2f8` | `#0e90cf` | `deep-azure` | 19 icons, e.g. `atari5200`, `auto-shootemup`, `bennugd`, `cdi`, `cgenius` |
| `royal-blue` | `#1b4fb8` | `#12378a` | `periwinkle` | 46 icons, e.g. `64dd`, `adam`, `arcadia`, `arduboy`, `auto-lastplayed` |
| `electric-violet` | `#7a3cf5` | `#5628bd` | `lavender` | 26 icons, e.g. `auto-at2players`, `auto-at4players`, `auto-pinball`, `auto-roleplayings`, `fpinball` |
| `neon-magenta` | `#d018f5` | `#9a10b5` | `orchid` | 12 icons, e.g. `auto-demo-pt`, `auto-demo`, `auto-musicanddance`, `auto-verticalarcade`, `casloopy` |
| `slate-gray` | `#565e68` | `#383e46` | `fog` | 57 icons, e.g. `advision`, `apfm1000`, `auto-playingcards`, `auto-simulation`, `auto-spinner` |
| `dusk-blue` | `#2a6486` | `#1b4560` | `mist` | 18 icons, e.g. `auto-asiaticboard`, `auto-compilation`, `dos`, `fm7`, `fmtowns` |
| `silver` | `#bdc6cf` | `#8b9198` | `steel` | 7 icons, e.g. `apple2`, `apple2gs`, `atari7800`, `gamate`, `nds` |
| `white` | `#ffffff` | `#d3dae2` | `ink` | 9 icons, e.g. `auto-allgames`, `auto-collections`, `auto-favorites`, `collections`, `custom-collections` |

### Glyph tones

Every folder colour has two equivalent tones with its own hue (circular mean of the top and bottom hue): a **light tint** (lightness 0.93, saturation 0.9, 0.3 for the grey folders: almost white, with a hint of the folder colour) and a **dark shade** (lightness 0.125, saturation capped at 0.84: "the same colour, in shadow"). The light tint is the default glyph of the dark and saturated folders, the dark shade the default of the light folders (`sun-yellow`, `white`, `silver`). Both can be used on any icon (`glyph: oxblood`).

| Tone | Hex | Equivalent of folder | Notes |
|------|-----|----------------------|-------|
| `white` | `#ffffff` | none | neutral glyph, not the default of any folder |
| `blush` | `#fdddde` | `vivid-red` | default of `vivid-red` |
| `peach` | `#fdebdd` | `vivid-orange` | default of `vivid-orange` |
| `cream` | `#fdf4dd` | `sun-yellow` |  |
| `mint` | `#ddfde8` | `spring-green` | default of `spring-green` |
| `foam` | `#ddfdf7` | `aquamarine` | default of `aquamarine` |
| `sky` | `#ddf4fd` | `azure-blue` |  |
| `periwinkle` | `#dde7fd` | `royal-blue` | default of `royal-blue` |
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
| `lagoon` | `#053b30` | `aquamarine` |  |
| `deep-azure` | `#052b3b` | `azure-blue` | default of `azure-blue` |
| `midnight` | `#05163b` | `royal-blue` |  |
| `aubergine` | `#180b35` | `electric-violet` |  |
| `plum` | `#300838` | `neon-magenta` |  |
| `graphite` | `#1d2023` | `slate-gray` |  |
| `deep-teal` | `#11232f` | `dusk-blue` |  |
| `steel` | `#34404c` | `silver` | default of `silver` |

Tones starting with the light tints (`blush` ... `pearl`) are listed first, then the dark shades (`toasted` ... `steel`). A glyph can also use any folder colour as its tone (`glyph: sun-yellow` gives `#fcc60a`) or a raw hex colour.
New colours: add a line under `folders:` or `tones:` of `tools/colors.yml` (hex without `#`); nothing else needs changing.

## How to...

**Add an icon**: put the glyph in `tools/icons/glyphs/<name>.svg`, run `python3 tools/normalize_glyphs.py [--trace] <name>` on it (`--trace` for a multi-colour logo), write `tools/icons/<name>.yml` (usually just `folder: <colour>`) and run the commands below with `--only <name>`.

**Change a colour of one icon**: edit `folder:` / `glyph:` in its yml. **Change a colour everywhere**: edit `tools/colors.yml`.

**Rebuild everything**:

```sh
pip install pyyaml pillow numpy opencv-python potracer   # potracer / opencv only to trace logos (normalize_glyphs.py --trace); shapely only for make_star_inset.py; rsvg-convert is required
python3 tools/make_glyph_icons.py --force [--only a,b] [--sheet sheet.png]
python3 tools/make_folder_icons.py     # pastel / saturation of the folder gradients
python3 tools/make_folder_shadow.py    # folder drop shadows
python3 tools/build_assets.py          # alias copies, wallpapers
```
