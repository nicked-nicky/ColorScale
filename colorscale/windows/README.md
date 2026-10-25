# ColorScale — Windows "desktop" entry

Windows has no native `.desktop` files, so this folder ships the closest equivalents:

| File | Purpose |
|------|---------|
| `colorscale.bat`  | Double-click launcher — opens the TUI in a new console window |
| `ColorScale.json` | Modern Windows **Start Menu app manifest** (tile / jump-list info) |
| `../colorscale.desktop` | A literal `.desktop` file for parity/portability with Linux tooling |

`install.bat` automatically:

1. copies `colorscale.py` to `%LOCALAPPDATA%\ColorScale`,
2. creates a `colorscale.cmd` launcher and adds that folder to your **user PATH**
   (so you can type `colorscale` in any terminal),
3. generates a Start-Menu shortcut (`ColorScale.lnk`) via PowerShell,
4. registers the app under `HKCU\...\App Paths` (appears in *Settings → Apps*),
5. writes `colorscale.desktop` into the install folder.

## Manual alternative

If you prefer not to run the installer, keep `colorscale.bat` somewhere on PATH,
or right-click it → *More → Pin to Start*.

## Uninstall

Delete `%LOCALAPPDATA%\ColorScale`, remove its entry from *Environment Variables
→ User PATH*, delete the Start-Menu shortcut, and run:

```bat
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\App Paths\colorscale.exe" /f
```
