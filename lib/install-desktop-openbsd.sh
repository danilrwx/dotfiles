# Labwc desktop and graphical login on OpenBSD.
# shellcheck shell=sh

openbsd_desktop() {
  admin pkg_add dbus greetd cage regreet python%3 \
    labwc foot firefox wmenu dunst libnotify swaybg swayidle swaylock wl-clipboard \
    grim slurp wlr-randr wlopm seatd xwayland iosevka mpv || return
  desktop_user=$(id -un)
  id -Gn "$desktop_user" | grep -qw _seatd || admin user mod -G _seatd "$desktop_user" || return
  admin rcctl enable seatd || return
  admin rcctl check seatd || admin rcctl start seatd || return

  put /usr/local/libexec/dotfiles-labwc-session 755 bin/start-labwc || return
  put /etc/greetd/wayland-sessions/labwc.desktop 644 etc/greetd/labwc.desktop || return
  put /etc/greetd/config.toml 644 etc/greetd/openbsd.toml || return

  id -Gn _greetd | grep -qw _seatd || admin user mod -G _seatd _greetd || return
  if admin rcctl ls on | grep -qx xenodm; then admin rcctl disable xenodm || return; fi
  admin rcctl enable greetd || return
  admin rcctl order seatd greetd
}
