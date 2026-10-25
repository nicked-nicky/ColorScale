#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# ColorScale installer (Linux / macOS)
# Installs the `colorscale` command user-wide so it is callable from any
# terminal. No root / sudo required.
#
#   ./install.sh            -> installs into $HOME/.local (added to PATH)
#   PREFIX=/opt ./install.sh
# ---------------------------------------------------------------------------
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${SCRIPT_DIR}/colorscale.py"

if [ ! -f "$SRC" ]; then
    echo "error: colorscale.py not found next to install.sh (looked in: $SCRIPT_DIR)" >&2
    exit 1
fi

# Pick a python interpreter
PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then
    echo "error: no python3/python interpreter found on this system." >&2
    exit 1
fi

PREFIX="${PREFIX:-$HOME/.local}"
BIN_DIR="$PREFIX/bin"
SHARE_DIR="$PREFIX/share/colorscale"
APPS_DIR="$HOME/.local/share/applications"

mkdir -p "$BIN_DIR" "$SHARE_DIR"

# 1) Install the script itself
install -m 0755 "$SRC" "$SHARE_DIR/colorscale.py"

# 2) Create the launcher on PATH
cat > "$BIN_DIR/colorscale" <<EOF
#!/usr/bin/env bash
exec "$PY" "$SHARE_DIR/colorscale.py" "\$@"
EOF
chmod +x "$BIN_DIR/colorscale"

# 3) .desktop entry (Linux). On macOS this is simply skipped.
case "$(uname -s)" in
    Linux)
        mkdir -p "$APPS_DIR"
        ICON_LINE=""
        if [ -f "${SCRIPT_DIR}/colorscale.png" ]; then
            cp "${SCRIPT_DIR}/colorscale.png" "$SHARE_DIR/colorscale.png"
            ICON_LINE="Icon=${SHARE_DIR}/colorscale.png"
        else
            ICON_LINE="Icon=applications-graphics"
        fi
        # Terminal app entry: launches the interactive TUI in the default term
        cat > "$APPS_DIR/colorscale.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=ColorScale
GenericName=Color scale generator
Comment=Generate a 50-950 color scale from one color (CSS/hex/rgb/hsl exports)
Exec=sh -c 'colorscale'
TryExec=colorscale
Terminal=true
Categories=Development;Graphics;Utility;
${ICON_LINE}
StartupNotify=false
EOF
        chmod +x "$APPS_DIR/colorscale.desktop" 2>/dev/null || true
        command -v update-desktop-database >/dev/null 2>&1 && \
            update-desktop-database "$APPS_DIR" 2>/dev/null || true
        echo "  desktop file : $APPS_DIR/colorscale.desktop"
        ;;
    Darwin)
        echo "  (macOS detected: .desktop files are not used; see colorscale.mac.md)"
        ;;
esac

# 4) Make sure ~/.local/bin is on PATH for future shells
PATH_LINE='export PATH="$HOME/.local/bin:$PATH"'
for RC in "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ -f "$RC" ] || [ "$RC" = "$HOME/.bashrc" ]; then
        if ! grep -qsF '.local/bin' "$RC"; then
            printf '\n# added by ColorScale installer\n%s\n' "$PATH_LINE" >> "$RC"
            echo "  PATH updated in $RC"
        fi
    fi
done

echo
echo "ColorScale installed successfully!"
echo "  command      : $BIN_DIR/colorscale"
echo "  script       : $SHARE_DIR/colorscale.py"
echo
echo "Open a new terminal (or run:  export PATH=\"\$HOME/.local/bin:\$PATH\") and type:"
echo "    colorscale"
