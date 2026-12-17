# Debian on the Japanese DM250. Keep the SD image's keyd and recovery console.
pomera_host() {
  admin apt-get update &&
    admin apt-get install -y --no-remove --no-install-recommends git vim tmux htop curl bash-completion mutt \
      greetd tuigreet labwc foot wmenu libgtk-3-bin dunst libnotify-bin dbus-user-session wl-clipboard \
      mpv alsa-utils libgl1-mesa-dri xkb-data fonts-dejavu-mono fonts-noto-color-emoji unzip python3 adwaita-icon-theme &&
    install_iosevka "${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
}

pomera_login() {
  put /etc/greetd/config.toml 644 etc/greetd/debian.toml &&
    admin systemctl enable --force greetd &&
    admin systemctl set-default graphical.target
}

pomera_desktop() (
  set -e
  python3 config/pomera/desktop.py
  link config/pomera/environment "$HOME/.config/labwc/environment"
  link config/pomera/autostart "$HOME/.config/labwc/autostart"
  link "$HOME/.local/share/dotfiles/pomera/rc.xml" "$HOME/.config/labwc/rc.xml"
  theme=light
  if links_to "$HOME/.config/dotfiles/theme" "$HOME/dotfiles/config/pomera/themes/dark"; then theme=dark; fi
  link "config/pomera/themes/$theme" "$HOME/.config/dotfiles/theme"
  link "$HOME/.config/dotfiles/theme/labwc-themerc" "$HOME/.local/share/themes/Dotfiles/openbox-3/themerc"
  dunst_configs || exit 1
  link config/foot "$HOME/.config/foot"
  link config/pomera/mpv.conf "$HOME/.config/mpv/mpv.conf"
)
