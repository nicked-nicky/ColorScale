# ColorScale 🎨

A tiny, **zero-dependency** Python CLI/TUI that expands a single color into a
graded scale and exports it in whatever format you need.

Two step modes (chosen per run in the TUI, or via `-m`):

| mode | grades                                 | shades |
|------|----------------------------------------|--------|
| `10` | 0, 100, 200, … 800, 900                | 10     |
| `20` | 0, 50, 100, 150, … 900, 950            | 20     |

The scale is **inverted**: grade `0` is the *brightest* shade (near white) and
the top grade (`900` / `950`) is the *darkest* (near black).

```
Enter a color code -> #3b82f6
Scale mode: 1) 10 shades - 0-900 step 100   2) 20 shades - 0-950 step 50
Mode [1] -> 1
Detected grade: 400   (base #3b82f6)

0    #fcfdfe   100  #cddefa   ...   900  #030a15
```

## Features

- **Grade detection** — figures out where your color sits on the ladder
  (by HSL lightness) and generates the whole ramp *around* that position; the
  detected grade is always **exactly your input color**, so extreme colors
  like `#000000` / `#ffffff` are never lost or snapped.
- **Any input format** — `#hex` (3/4/6/8-digit), `rgb()/rgba()` (comma or space
  syntax, `%` values), `hsl()/hsla()`, `hsb()/hsv()` (with `deg/rad/turn` hues),
  and ~30 named colors (`tomato`, `rebeccapurple`, …). Everything is translated
  internally to every other space.
- **Selectable exports** — pick one or many per run:
  | format | output |
  |--------|--------|
  | `css`      | `:root { --brand-500: …; }` custom properties |
  | `hex`      | array of hex strings |
  | `rgb`      | array of `rgb(r, g, b)` |
  | `hsl`      | array of `hsl(h, s%, l%)` |
  | `hsb`      | array of `hsb(h, s%, v%)` |
  | `json`     | `{ grade: {hex, rgb, hsl} }` object |
  | `scss`     | `$name-500` variables + SCSS map |
  | `tailwind` | ready-to-paste `theme.extend.colors` block |
- **Simple TUI loop** — splash banner → "Press Ctrl+C to exit" → color prompt →
  step-mode picker → format picker → colored ANSI swatches + output → repeats.
  No screen clearing, handles `Ctrl+C` / EOF gracefully, no console cleaning
  needed.
- **One-shot mode** too, for scripting.

## Interactive use

```bash
python3 colorscale.py
```

Each round asks for a color, then the step mode (`Enter` = 10 shades 0-900,
`2` = 20 shades 0-950), then which export formats you want.

```
 ___      _                         ___                      _
/ __|___ | |___ _ _ ___ _  _ ___   / __|__ _ ___ _ _ _  _ __| |_   Press Ctrl+C to exit.
...
------------------------------------------------------------
Enter a color code -> hsl(217, 91%, 60%)
Select output formats (comma separated, 'all', or empty for css+hex):
  css | hex | rgb | hsl | hsb | json | scss | tailwind
Formats -> css, tailwind
```

Invalid colors are reported and simply re-prompted — the loop never crashes.

## One-shot / flags

```bash
colorscale "#8b5cf6"                 # default: css + hex
colorscale rgb\(139,92,246\) -f json -f hsl
colorscale tomato -f all -n brand    # all formats, CSS var name = --brand-*
colorscale "#3b82f6" -m 20          # fine-grained step-50 mode (0..950, 20 shades)
colorscale --list                    # show formats & modes
colorscale -h                        # help
```

## Install user-wide

### Linux / macOS

```bash
cd colorscale
chmod +x install.sh
./install.sh
```

Installs to `~/.local` (no sudo):

- `~/.local/bin/colorscale` — launcher (auto-added to `PATH` via `.bashrc`/`.zshrc`)
- `~/.local/share/colorscale/colorscale.py`
- `~/.local/share/applications/colorscale.desktop` — menu entry (terminal app)

Override destination with `PREFIX=/some/path ./install.sh`.
The standalone `colorscale.desktop` file is also shipped in this repo if you
want to copy it elsewhere manually (`desktop-file-install` / drag onto desktop).

### Windows

```bat
cd colorscale
install.bat
```

Installs to `%LOCALAPPDATA%\ColorScale`:

- `colorscale.cmd` launcher + folder added to your **user PATH** → type
  `colorscale` in any terminal
- Start-Menu shortcut (`ColorScale.lnk`) + App Paths registration
- `colorscale.desktop` written for parity

Windows equivalents of a `.desktop` file live in [`windows/`](windows/README.md):
a double-click `colorscale.bat` launcher and a Start-menu `ColorScale.json`
manifest.

## Requirements

Python ≥ 3.7, standard library only (`argparse`, `colorsys`, `re`). Nothing else.

## Layout

```
colorscale/
├── colorscale.py        # the whole app (single file)
├── install.sh           # Linux/macOS user-wide installer
├── install.bat          # Windows user-wide installer
├── colorscale.desktop   # freedesktop entry (used by install.sh, shipped here too)
└── windows/             # Windows ".desktop"-style entries
    ├── colorscale.bat
    ├── ColorScale.json
    └── README.md
```
