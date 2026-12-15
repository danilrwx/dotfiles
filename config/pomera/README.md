# Pomera DM250 on Debian 13

Run `./install` from the dotfiles checkout on the Japanese DM250 Debian SD image. Greetd starts bspwm on Xorg after login on VT7. `tty1` remains available for recovery.

- Menu acts as Super. Menu+Return opens xterm, Menu+H/J/K/L focuses a neighbour, Menu+Shift+Q closes a window and Menu+Shift+E logs out.
- Caps acts as Ctrl, and 変換 switches US/Russian. Hold 無変換 for the Fn layer. The [keyd map](keyd.conf) is for reference; the installer preserves the image's keyd and `pomera-backlight` helper.
- Menu+D opens the launcher, Menu+X opens settings, Menu+I shows status. Menu+Up/Down adjusts volume. Menu+Shift+S copies the screen to the clipboard.
- Menu+Shift+T or `theme` in settings toggles monochrome light/dark mode. The choice survives login and `./install --configs`. xterm uses Iosevka. Xorg hides the pointer. Dunst handles notifications.
- `mpv` selects the display backend automatically and uses ALSA. Connect USB headphones before opening `mpv`; `aplay -l` lists the available devices.
- Browser, portals, VPN, the private submodule and `anicli-ru` are not installed. Mutt's config is available, but this profile does not provision mail secrets.

Use `git pull --ff-only` and then `./install --configs` to refresh user configuration without reinstalling packages or changing Greetd.

## Bluetooth audio

On a full install, `./install` adds [Cypress coexistence settings](https://github.com/raspberrypi/linux/issues/1402#issuecomment-413554448) to the original DM250 `/lib/firmware/brcm/brcmfmac43430-sdio.txt`. This reduced A2DP stutter in our test. Wi-Fi throughput can decrease during playback. Reboot to apply the settings.

The installer skips missing files, symlinks and files with a different SHA-256 hash. `./install --configs` does not change firmware settings. To undo the change, restore the original file from the backup path the installer prints. Then reboot.
