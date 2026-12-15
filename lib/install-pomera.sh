# Debian on the Japanese DM250. Keep the SD image's keyd and recovery console.
# shellcheck shell=sh
pomera_host() {
  admin apt-get update &&
    admin apt-get install -y --no-remove --no-install-recommends git vim tmux htop curl bash-completion mutt \
      greetd tuigreet libgtk-3-bin dunst libnotify-bin dbus-user-session \
      xserver-xorg-core xserver-xorg-input-libinput xinit xauth x11-xkb-utils x11-xserver-utils bspwm sxhkd xterm \
      suckless-tools jq xclip xdotool maim \
      mpv alsa-utils libgl1-mesa-dri xkb-data fonts-dejavu-mono fonts-noto-color-emoji unzip python3 adwaita-icon-theme &&
    install_iosevka "${XDG_DATA_HOME:-$HOME/.local/share}/fonts" &&
    pomera_coexistence /lib/firmware/brcm/brcmfmac43430-sdio.txt
}

# Only patch the DM250 image's original Armbian NVRAM, never a shared symlink.
pomera_coexistence() (
  nvram=$1
  if [ -L "$nvram" ] || [ ! -f "$nvram" ]; then return 0; fi
  hash=$(sha256sum "$nvram") || return
  case ${hash%% *} in
    f7ab3c146da63cd41ab3bc3b07b748704b606372b36930652eef3a1507ae8d99) ;;
    *) return 0 ;;
  esac
  tmp=$(mktemp) || return
  trap 'rm -f "$tmp"' EXIT
  cat "$nvram" > "$tmp" || return
  # https://github.com/raspberrypi/linux/issues/1402#issuecomment-413554448
  printf '\nbtc_mode=1\nbtc_params8=0x4e20\nbtc_params1=0x7530\n' >> "$tmp" || return
  put "$nvram" 644 "$tmp" || return
  log 'Reboot to apply the DM250 Wi-Fi and Bluetooth settings.'
)

pomera_login() {
  put /usr/local/bin/pomera-startx 755 etc/greetd/pomera-startx &&
    put /etc/greetd/config.toml 644 etc/greetd/pomera.toml &&
    admin systemctl enable --force greetd &&
    admin systemctl set-default graphical.target
}

pomera_desktop() (
  set -e
  # Retire only links created by the previous DM250 profile.
  for file in environment autostart; do
    path=$HOME/.config/labwc/$file
    if links_to "$path" "$HOME/dotfiles/config/pomera/$file"; then backup "$path"; fi
  done
  path=$HOME/.config/labwc/rc.xml
  if links_to "$path" "$HOME/.local/share/dotfiles/pomera/rc.xml" ||
     links_to "$path" "$HOME/dotfiles/config/labwc/rc.xml"; then backup "$path"; fi
  if links_to "$HOME/.config/foot" "$HOME/dotfiles/config/foot"; then backup "$HOME/.config/foot"; fi
  theme=$HOME/.config/dotfiles/theme
  if ! links_to "$theme" "$HOME/dotfiles/config/pomera/themes/dark"; then
    link config/pomera/themes/light "$theme"
  fi
  dunst_configs || exit 1
  link config/pomera/bspwm "$HOME/.config/bspwm"
  link config/pomera/mpv.conf "$HOME/.config/mpv/mpv.conf"
)
