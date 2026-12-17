# Labwc

Legacy configuration. New Debian desktop installations use [bspwm](../../README.md#bspwm-on-xorg).

- Set per-machine output options in `~/.config/dotfiles/outputs.sh`.
- Terminal: Foot, Iosevka at 16 pixels on 1× displays and 32 pixels on 2× displays, shared ANSI colors.
- Touchpad: natural scrolling, no tap, clickfinger, speed -0.25, scroll factor 0.3.
- Super+Return: terminal; Super+D: applications.
- Super+X: quick settings; Super+Shift+X: lock.
- Super+H/J/K/L: snap to left/bottom/top/right half.
- Super+M: maximize; Super+F: fullscreen.
- Super+Shift+F11: toggle tearing for the focused fullscreen window.
- Alt+Tab and Super+Tab: window switcher on the current workspace; Alt+Shift+Tab reverses direction.
- Super+Shift+V: pass shortcuts through to the focused VNC window. Press again to restore local shortcuts.
- Super+left/right drag: move/resize.
- Super+1…5 switches workspaces. Add Shift to move the window.
- Print or Super+Shift+S: screenshot region to clipboard.
- Super+Shift+Q: close window; Super+Shift+E: exit the session.
- Lock after 10 minutes, power off the display after 15; lock before suspend.

Screen sharing on Debian uses PipeWire and xdg-desktop-portal-wlr for a whole
output. Labwc starts Xwayland on demand for X11 apps.

## Pomera DM250 on Debian 13

Run `./install` from the dotfiles checkout on the Japanese DM250 Debian SD image. Greetd starts on VT7 and asks for a password before opening Labwc with a maximized Foot window. Closing Foot leaves Labwc running; use Menu+Shift+E to log out. `tty1` remains available for recovery.

- Menu acts as Super; Menu+Return opens another Foot window. Caps acts as Ctrl, and 変換 switches US/Russian. Hold 無変換 for the Fn layer. The working keyd map is recorded in [`config/pomera/keyd.conf`](../pomera/keyd.conf); the installer does not overwrite the image's keyd or its `pomera-backlight` helper.
- Menu+X → theme → light or dark switches Foot, wmenu, Dunst and Labwc between monochrome palettes. `x-theme toggle` switches directly. The selection survives login and `./install --configs`. The pointer is transparent. Dunst handles notifications; Menu+N dismisses one.
- `mpv` uses Wayland and ALSA. Connect USB headphones before opening `mpv`; `aplay -l` lists the available devices.
- Browser, portals, VPN, the private submodule and `anicli-ru` are not installed. Mutt's config is available, but this profile does not provision mail secrets.

Use `git pull --ff-only` and then `./install --configs` to refresh user configuration without reinstalling packages or changing Greetd.

## Debian themes

Use Super+X → theme → light or dark. In a terminal use `x-theme light`,
`x-theme dark` or `x-theme toggle`. Both palettes use the monochrome Kitty
colors, inverted for dark mode. The choice survives login and `./install --configs`.
