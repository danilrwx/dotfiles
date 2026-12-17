# Desktop configs: Xorg on Debian, legacy Labwc links on OpenBSD.
# shellcheck shell=sh

desktop_configs_managed() {
  if [ "${platform:-}" = debian ]; then
    links_to "$HOME/.config/bspwm" "$HOME/dotfiles/config/bspwm"
    return
  fi
  labwc_dir=$HOME/.config/labwc
  [ -L "$labwc_dir/rc.xml" ] || return 1
  labwc_config=$(readlink -f "$labwc_dir/rc.xml") || return 1
  [ "$labwc_config" = "$(readlink -f "$HOME/dotfiles/config/labwc/rc.xml")" ]
}

labwc_configs() {
  labwc_dir=$HOME/.config/labwc
  for labwc_file in rc.xml autostart shutdown; do
    link "config/labwc/$labwc_file" "$labwc_dir/$labwc_file" || return
  done
  link config/labwc/environment "$labwc_dir/environment" || return
}

dunst_configs() {
  link config/dunst/dunstrc "$HOME/.config/dunst/dunstrc" &&
    link "$HOME/.config/dotfiles/theme/dunst.conf" "$HOME/.config/dunst/dunstrc.d/theme.conf"
}

desktop_configs() {
  if [ "${pomera:-0}" = 1 ]; then
    pomera_desktop
    return
  fi
  theme=light
  if [ "$platform" = debian ] && links_to "$HOME/.config/dotfiles/theme" "$HOME/dotfiles/config/themes/dark"; then
    theme=dark
  fi
  link "config/themes/$theme" "$HOME/.config/dotfiles/theme" || return

  if [ "${platform:-}" = debian ]; then
    link config/bspwm "$HOME/.config/bspwm" || return
  else
    labwc_configs || return
    link config/foot "$HOME/.config/foot" || return
    link "$HOME/.config/dotfiles/theme/labwc-themerc" "$HOME/.local/share/themes/Dotfiles/openbox-3/themerc" || return
  fi

  firefox_configs || return
  dunst_configs || return

  for g in gtk-3.0 gtk-4.0; do
    link "$HOME/.config/dotfiles/theme/gtk.css" "$HOME/.config/$g/gtk.css" || return
    link "$HOME/.config/dotfiles/theme/settings.ini" "$HOME/.config/$g/settings.ini" || return
  done
  [ "${platform:-}" = debian ] || return 0
  link config/environment.d/ssh-askpass.conf "$HOME/.config/environment.d/ssh-askpass.conf" || return

  for unit in x-battery.service x-battery.timer; do
    link "config/systemd/$unit" "$HOME/.config/systemd/user/$unit" || return
  done
}

reload_configs() {
  if [ "$1" = 1 ] && [ "${platform:-}" = debian ] &&
    [ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "${XDG_RUNTIME_DIR}/bus" ]; then
    systemctl --user daemon-reload || return
  fi

  if [ -r "$HOME/.tmux.conf" ] &&
    { [ -n "${TMUX:-}${WAYLAND_DISPLAY:-}${DISPLAY:-}" ] || [ -t 0 ]; } &&
    command -v tmux >/dev/null && tmux has-session 2>/dev/null; then
    tmux source-file "$HOME/.tmux.conf" || return
  fi

  if [ "$1" = 1 ] && [ "${XDG_CURRENT_DESKTOP:-}" = bspwm ] && [ -n "${DISPLAY:-}" ]; then
    bspc wm -r || return
    pkill -USR1 -u "$(id -u)" -x sxhkd || return
  elif [ "$1" = 1 ] && [ -n "${LABWC_PID:-}" ]; then
    labwc --reconfigure || return
  fi
}
