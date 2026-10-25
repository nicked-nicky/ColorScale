#!/usr/bin/env python3
"""
ColorScale - a tiny zero-dependency TUI that expands a single color into a
full 50..950 scale (Tailwind-style) and exports it as CSS :root variables,
hex / rgb / hsl arrays.

Usage:
    colorscale                 # interactive loop
    colorscale "#3b82f6"       # one-shot with default export set
    colorscale --list          # show available export formats
"""

import argparse
import colorsys
import os
import re
import sys

APP_NAME = "ColorScale"
APP_VERSION = "1.0.0"

GRADES = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950]

# Lightness anchor for every grade (0..1). The input color is mapped onto the
# nearest anchor and the whole scale is generated around that position.
GRADE_L = {
    50:  0.965,
    100: 0.935,
    200: 0.885,
    300: 0.815,
    400: 0.715,
    500: 0.600,
    600: 0.500,
    700: 0.415,
    800: 0.330,
    900: 0.255,
    950: 0.165,
}

# Relative saturation shaping so light/dark steps stay vivid but not neon.
GRADE_S_SHAPE = {
    50:  0.55, 100: 0.68, 200: 0.78, 300: 0.86, 400: 0.93, 500: 1.00,
    600: 1.00, 700: 0.97, 800: 0.92, 900: 0.86, 950: 0.78,
}

EXPORTS = ["css", "hex", "rgb", "hsl", "hsb", "json", "scss", "tailwind"]

CSS_VAR_PREFIX = "color"


# --------------------------------------------------------------------------
# Color parsing
# --------------------------------------------------------------------------

class ColorError(ValueError):
    pass


_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_FUNC_RE = re.compile(
    r"^(rgba?|hsla?|hsba?|hsva?)\s*\(\s*([^)]+)\)$", re.IGNORECASE
)


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def parse_color(text):
    """Parse any common color notation and return (r, g, b) floats in 0..1."""
    if text is None:
        raise ColorError("empty color")
    s = text.strip().lower().replace("_", "")
    if not s:
        raise ColorError("empty color")

    # Named colors (small built-in set + whatever Python knows about CSS4-ish)
    named = _named_color(s)
    if named is not None:
        return named

    m = _HEX_RE.match(s)
    if m:
        h = m.group(1)
        if len(h) == 3 or len(h) == 4:
            h = "".join(c * 2 for c in h[:3])
        elif len(h) == 8:
            h = h[:6]
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
        return (r, g, b)

    m = _FUNC_RE.match(s)
    if m:
        fn = m.group(1).lower()
        if fn.endswith("a"):  # rgba / hsla / hsba / hsva -> ignore alpha
            fn = fn[:-1]
        parts = [p.strip() for p in re.split(r"[,\s/]+", m.group(2)) if p.strip()]
        try:
            if fn == "rgb":
                if len(parts) < 3:
                    raise ColorError("rgb() needs 3 components")
                vals = []
                for p in parts[:3]:
                    if p.endswith("%"):
                        vals.append(float(p[:-1]) / 100.0)
                    else:
                        vals.append(float(p) / 255.0)
                return tuple(_clamp(v, 0.0, 1.0) for v in vals)
            if len(parts) < 3:
                raise ColorError("hsl()/hsb() needs 3 components")
            hue = _parse_hue(parts[0])
            sat = _parse_percent(parts[1])
            third = _parse_percent(parts[2])
            if fn == "hsl":
                return hsl_to_rgb((hue, sat, third))
            return hsb_to_rgb((hue, sat, third))  # hsb / hsv
        except ValueError as exc:
            raise ColorError("bad component in %r: %s" % (text, exc))
    raise ColorError("unrecognized color format: %r" % text)


def _parse_hue(p):
    p = p.strip()
    if p.endswith("deg"):
        return float(p[:-3]) % 360.0
    if p.endswith("rad"):
        return (float(p[:-3]) * 180.0 / 3.141592653589793) % 360.0
    if p.endswith("turn"):
        return (float(p[:-4]) * 360.0) % 360.0
    return float(p) % 360.0


def _parse_percent(p):
    p = p.strip()
    if p.endswith("%"):
        return float(p[:-1]) / 100.0
    v = float(p)
    return v / 255.0 if v > 1.0 else v


_NAMED = {
    "black": (0, 0, 0), "white": (1, 1, 1), "red": (1, 0, 0),
    "green": (0, 0.5, 0), "lime": (0, 1, 0), "blue": (0, 0, 1),
    "yellow": (1, 1, 0), "cyan": (0, 1, 1), "aqua": (0, 1, 1),
    "magenta": (1, 0, 1), "fuchsia": (1, 0, 1), "silver": (0.75,)*3,
    "gray": (0.5,)*3, "grey": (0.5,)*3, "orange": (1, 0.647, 0),
    "purple": (0.5, 0, 0.5), "pink": (1, 0.753, 0.796),
    "brown": (0.647, 0.165, 0.165), "navy": (0, 0, 0.5),
    "teal": (0, 0.5, 0.5), "olive": (0.5, 0.5, 0), "maroon": (0.5, 0, 0),
    "indigo": (0.294, 0, 0.51), "violet": (0.937, 0.510, 0.937),
    "coral": (1, 0.498, 0.314), "gold": (1, 0.843, 0),
    "crimson": (0.863, 0.078, 0.235), "salmon": (0.984, 0.502, 0.447),
    "tomato": (1, 0.388, 0.278), "orchid": (0.855, 0.361, 0.855),
    "skyblue": (0.529, 0.808, 0.922), "seagreen": (0.180, 0.545, 0.341),
    "slateblue": (0.416, 0.353, 0.804), "rebeccapurple": (0.4, 0.2, 0.6),
}


def _named_color(name):
    return _NAMED.get(name)


# --------------------------------------------------------------------------
# Color space helpers (all values: r,g,b in 0..1; h in 0..360; s,l,v in 0..1)
# --------------------------------------------------------------------------

def rgb_to_hsl(rgb):
    h, l, s = colorsys.rgb_to_hls(*rgb)
    return (h * 360.0, s, l)


def hsl_to_rgb(hsl):
    h, s, l = hsl
    return colorsys.hls_to_rgb((h % 360.0) / 360.0, l, s)


def rgb_to_hsb(rgb):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    return (h * 360.0, s, v)


def hsb_to_rgb(hsb):
    h, s, v = hsb
    return colorsys.hsv_to_rgb((h % 360.0) / 360.0, s, v)


def to_hex(rgb):
    return "#%02x%02x%02x" % tuple(int(round(_clamp(c, 0, 1) * 255)) for c in rgb)


def to_rgb_tuple(rgb):
    return tuple(int(round(_clamp(c, 0, 1) * 255)) for c in rgb)


# --------------------------------------------------------------------------
# Scale generation
# --------------------------------------------------------------------------

def detect_grade(rgb):
    """Return the grade whose lightness anchor is closest to the color."""
    _, _, l = rgb_to_hsl(rgb)
    return min(GRADES, key=lambda g: abs(GRADE_L[g] - l))


def generate_scale(rgb):
    """Expand one color into the full 50..950 scale anchored at its grade."""
    base_grade = detect_grade(rgb)
    h, s, l = rgb_to_hsl(rgb)
    base_l = GRADE_L[base_grade]
    # Preserve how far the color sits off its anchor so e.g. a pastel 500
    # stays pastel instead of being snapped to the median look.
    l_offset = _clamp(l - base_l, -0.06, 0.06)
    scale = {}
    for g in GRADES:
        if g == base_grade:
            gl = _clamp(l, 0.02, 0.99)
            gs = s
        else:
            gl = _clamp(GRADE_L[g] + l_offset, 0.02, 0.99)
            gs = _clamp(s * GRADE_S_SHAPE[g], 0.0, 1.0)
            # Near-black/near-white tones lose perceptible saturation; keep
            # a floor so hues remain recognizable.
            if gl < 0.25 or gl > 0.9:
                gs = min(gs, 0.85)
        scale[g] = hsl_to_rgb((h, gs, gl))
    return base_grade, scale


# --------------------------------------------------------------------------
# Exporters
# --------------------------------------------------------------------------

def fmt_css(scale, name):
    lines = [":root {"]
    for g in GRADES:
        lines.append("  --%s-%d: %s;" % (name, g, to_hex(scale[g])))
    lines.append("}")
    return "\n".join(lines)


def fmt_hex(scale, name):
    return "[" + ", ".join('"%s"' % to_hex(scale[g]) for g in GRADES) + "]"


def fmt_rgb(scale, name):
    return "[" + ", ".join(
        "rgb%s" % (to_rgb_tuple(scale[g]),) for g in GRADES
    ) + "]"


def fmt_hsl(scale, name):
    out = []
    for g in GRADES:
        h, s, l = rgb_to_hsl(scale[g])
        out.append("hsl(%d, %d%%, %d%%)" % (round(h), round(s * 100), round(l * 100)))
    return "[" + ", ".join(out) + "]"


def fmt_hsb(scale, name):
    out = []
    for g in GRADES:
        h, s, v = rgb_to_hsb(scale[g])
        out.append("hsb(%d, %d%%, %d%%)" % (round(h), round(s * 100), round(v * 100)))
    return "[" + ", ".join(out) + "]"


def fmt_json(scale, name):
    entries = []
    for g in GRADES:
        h, s, l = rgb_to_hsl(scale[g])
        entries.append(
            '    "%d": { "hex": "%s", "rgb": [%s], "hsl": [%d, %d, %d] }'
            % (g, to_hex(scale[g]), ", ".join(map(str, to_rgb_tuple(scale[g]))),
               round(h), round(s * 100), round(l * 100))
        )
    return "{\n  \"%s\": {\n%s\n  }\n}" % (name, ",\n".join(entries))


def fmt_scss(scale, name):
    lines = []
    for g in GRADES:
        lines.append("$%s-%d: %s;" % (name, g, to_hex(scale[g])))
    lines.append("")
    lines.append("$%s: (" % name)
    lines.append(",\n".join('  "%d": %s' % (g, to_hex(scale[g])) for g in GRADES))
    lines.append(");")
    return "\n".join(lines)


def fmt_tailwind(scale, name):
    lines = ["colors: {", "  %s: {" % name]
    for g in GRADES:
        lines.append('    "%d": "%s",' % (g, to_hex(scale[g])))
    lines[-1] = lines[-1].rstrip(",")  # drop trailing comma on last entry
    lines.append("  }")
    lines.append("}")
    return "\n".join(lines)


EXPORTERS = {
    "css": fmt_css,
    "hex": fmt_hex,
    "rgb": fmt_rgb,
    "hsl": fmt_hsl,
    "hsb": fmt_hsb,
    "json": fmt_json,
    "scss": fmt_scss,
    "tailwind": fmt_tailwind,
}


def slugify_var(text):
    t = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return t or "color"


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def render_swatches(scale):
    """ANSI truecolor swatch strip (falls back to plain text on dumb terms)."""
    use_ansi = sys.stdout.isatty() and os.environ.get("TERM", "") != "dumb"
    out = []
    for g in GRADES:
        hexv = to_hex(scale[g])
        label = str(g)
        if use_ansi:
            r, gg, b = to_rgb_tuple(scale[g])
            lum = 0.2126 * r + 0.7152 * gg + 0.0722 * b
            fg = "\033[38;2;0;0;0m" if lum > 140 else "\033[97m"
            out.append("\033[48;2;%d;%d;%dm %-*s \033[0m" % (r, gg, b, 4, label))
        else:
            out.append("%-4s %s" % (label, hexv))
    return " ".join(out) if use_ansi else "\n".join(out)


# --------------------------------------------------------------------------
# Interactive loop
# --------------------------------------------------------------------------

BANNER = r"""
  ___      _                         ___                      _
 / __|___ | |___ _ _ ___ _  _ ___   / __|__ _ ___ _ _ _  _ __| |_
 \__ / _ \| / -_) '_/ -_) || (_-|  | (__/ _` / -_) '_| || / _| ' \
 |___\___/|_\___|_| \___|\_, /__/   \___\__,_\___|_|  \_,_\__|_||_|
                        |__/   v%s  - color scale generator
""".strip("\n") % APP_VERSION


def print_splash():
    print(BANNER)
    print("Press Ctrl+C to exit.")
    print("-" * 60)


def ask_formats():
    print("Select output formats (comma separated, 'all', or empty for css+hex):")
    print("  " + " | ".join(EXPORTS))
    raw = input("Formats -> ").strip().lower()
    if not raw:
        return ["css", "hex"]
    if raw in ("all", "*"):
        return list(EXPORTS)
    picks = []
    for tok in re.split(r"[,\s]+", raw):
        if not tok:
            continue
        if tok not in EXPORTERS:
            print("  ! unknown format %r, skipped" % tok)
            continue
        if tok not in picks:
            picks.append(tok)
    return picks or ["css", "hex"]


def emit(scale, picks, var_name, base_grade):
    print("\nDetected grade: %d   (base %s)\n" % (base_grade, to_hex(scale[base_grade])))
    print(render_swatches(scale))
    for p in picks:
        body = EXPORTERS[p](scale, var_name)
        head = "=" * 12 + " %s " % p.upper() + "=" * 12
        print("\n%s\n%s" % (head, body))
    print()


def interactive(default_color=None, default_picks=None, var_name="brand"):
    print_splash()
    while True:
        try:
            raw = input("Enter a color code -> ").strip()
            if not raw:
                print("Empty input, try again (Ctrl+C to exit).")
                continue
            rgb = parse_color(raw)
        except KeyboardInterrupt:
            print("\nBye!")
            return 0
        except (EOFError, ValueError, ColorError) as exc:
            if isinstance(exc, (KeyboardInterrupt, EOFError)):
                print("\nBye!")
                return 0
            print("Invalid color: %s" % exc)
            print("Accepted: #hex, rgb(), hsl(), hsb()/hsv(), names like 'tomato'.")
            continue

        try:
            if default_picks:
                picks = default_picks
            else:
                picks = ask_formats()
            base_grade, scale = generate_scale(rgb)
            emit(scale, picks, slugify_var(var_name), base_grade)
        except KeyboardInterrupt:
            print("\nBye!")
            return 0
        except EOFError:
            print("\nBye!")
            return 0


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="colorscale",
        description="Generate a 50..950 color scale from a single color.",
    )
    ap.add_argument("color", nargs="?", help="color to expand (hex/rgb/hsl/hsb/name)")
    ap.add_argument("-f", "--format", action="append", dest="formats",
                    choices=EXPORTS + ["all"], help="export format(s)")
    ap.add_argument("-n", "--name", default="brand", help="css variable name")
    ap.add_argument("--list", action="store_true", help="list formats and exit")
    args = ap.parse_args(argv)

    if args.list:
        print("Available export formats:")
        for f in EXPORTS:
            print("  - " + f)
        return 0

    picks = None
    if args.formats:
        picks = EXPORTS[:] if "all" in args.formats else args.formats

    if args.color:
        try:
            rgb = parse_color(args.color)
        except ColorError as exc:
            print("Invalid color: %s" % exc, file=sys.stderr)
            return 1
        base_grade, scale = generate_scale(rgb)
        emit(scale, picks or ["css", "hex"], slugify_var(args.name), base_grade)
        return 0

    try:
        return interactive(default_picks=picks, var_name=args.name)
    except KeyboardInterrupt:
        print("\nBye!")
        return 0


if __name__ == "__main__":
    sys.exit(main())
