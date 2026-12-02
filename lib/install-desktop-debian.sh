# Labwc desktop and graphical login on Debian.
# shellcheck shell=sh

debian_desktop() {
  admin apt-get install -y --no-install-recommends \
    labwc foot wmenu greetd tuigreet firefox-esr xwayland swaybg swayidle swaylock wlopm \
    wl-clipboard grim slurp xdg-desktop-portal-wlr xdg-desktop-portal-gtk xdg-utils \
    dunst libnotify-bin libgtk-3-bin libglib2.0-bin brightnessctl dbus-user-session \
    pipewire-audio pipewire-alsa pipewire-pulse wireplumber libspa-0.2-bluetooth bluez alsa-utils \
    alsa-ucm-conf upower opendoas fonts-noto-color-emoji fonts-noto-cjk mpv socat || return

  install_iosevka "${XDG_DATA_HOME:-$HOME/.local/share}/fonts" || return
  put /etc/greetd/config.toml 644 etc/greetd/debian.toml || return
  admin systemctl enable --force greetd || return
  # greetd is started by the graphical target and by nothing else. A system installed
  # without a desktop boots to the multi-user one, and would stop at a console.
  admin systemctl set-default graphical.target || return

  jq -e . etc/firefox/policies/policies.json >/dev/null || return
  put /etc/firefox/policies/policies.json || return
  for mime in text/html application/pdf x-scheme-handler/http x-scheme-handler/https; do
    xdg-mime default firefox-esr.desktop "$mime" || return
  done
}
