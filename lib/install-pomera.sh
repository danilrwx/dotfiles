# Debian on the Japanese DM250. Keep the SD image's keyd and recovery console.
pomera_host() {
  admin apt-get update &&
    admin apt-get install -y --no-remove --no-install-recommends git vim tmux htop curl bash-completion mutt \
      greetd tuigreet labwc foot wmenu libgtk-3-bin dunst libnotify-bin dbus-user-session wl-clipboard \
      xserver-xorg-core xserver-xorg-input-libinput xinit xauth x11-xkb-utils x11-xserver-utils bspwm sxhkd xterm \
      mpv alsa-utils libgl1-mesa-dri xkb-data fonts-dejavu-mono fonts-noto-color-emoji unzip python3 adwaita-icon-theme &&
    install_iosevka "${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
}

pomera_login() {
  put /usr/local/bin/pomera-startx 755 etc/greetd/pomera-startx &&
    put /etc/greetd/config.toml 644 etc/greetd/pomera.toml &&
    admin systemctl enable --force greetd &&
    admin systemctl set-default graphical.target
}

pomera_desktop() (
  set -e
  python3 config/pomera/desktop.py
  link config/pomera/environment "$HOME/.config/labwc/environment"
  link config/pomera/autostart "$HOME/.config/labwc/autostart"
  link "$HOME/.local/share/dotfiles/pomera/rc.xml" "$HOME/.config/labwc/rc.xml"
  link config/themes/light "$HOME/.config/dotfiles/theme"
  dunst_configs || exit 1
  link config/pomera/bspwm "$HOME/.config/bspwm"
  link config/foot "$HOME/.config/foot"
  link config/pomera/mpv.conf "$HOME/.config/mpv/mpv.conf"
)
