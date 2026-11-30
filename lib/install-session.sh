# User configuration shared by Labwc sessions. Platform login and packages are below.
# shellcheck shell=sh

desktop_configs_managed() {
  labwc_dir=$HOME/.config/labwc
  [ -L "$labwc_dir" ] || [ -L "$labwc_dir/rc.xml" ] || return 1
  labwc_config=$(readlink -f "$labwc_dir/rc.xml") || return 1
  [ "$labwc_config" = "$(readlink -f "$HOME/dotfiles/config/labwc/rc.xml")" ]
}

foot_configs() {
  foot_dir=$HOME/.config/foot
  if ! foot --check-config --config /dev/null --override=initial-color-theme=dark >/dev/null 2>&1; then
    link config/foot "$foot_dir"
    return
  fi

  # Foot 1.27+ loads both palettes so running windows can switch by signal.
  foot_settings=$(
    sed 's@/theme/foot\.ini$@/theme/foot-modern.ini@' config/foot/foot.ini &&
    sed 's/^\[colors\]$/[colors-dark]/' config/foot/pastel.ini &&
    sed 's/^\[colors\]$/[colors-light]/' config/themes/light/foot.ini
  ) || return
  if [ -L "$foot_dir" ]; then backup "$foot_dir" || return; fi
  mkdir -p "$foot_dir" || return
  foot_config=$foot_dir/foot.ini
  if [ -L "$foot_config" ] || ! printf '%s\n' "$foot_settings" | cmp -s - "$foot_config"; then
    foot_tmp=$(mktemp "$foot_dir/.foot.XXXXXXXX") || return
    printf '%s\n' "$foot_settings" > "$foot_tmp" || { rm -f "$foot_tmp"; return 1; }
    if [ -e "$foot_config" ] || [ -L "$foot_config" ]; then
      backup "$foot_config" || { rm -f "$foot_tmp"; return 1; }
    fi
    mv "$foot_tmp" "$foot_config" || { rm -f "$foot_tmp"; return 1; }
  fi
  retire_link .config/foot/terminus.ini config/foot/terminus.ini
}

labwc_configs() {
  labwc_dir=$HOME/.config/labwc
  if [ -L "$labwc_dir" ]; then backup "$labwc_dir" || return; fi
  retire_link .config/labwc/kanshi.conf config/labwc/kanshi.conf || return
  for labwc_file in rc.xml autostart shutdown; do
    link "config/labwc/$labwc_file" "$labwc_dir/$labwc_file" || return
  done
  link config/labwc/environment "$labwc_dir/environment" || return
  retire_link .cwmrc config/cwm/cwmrc || return
  retire_link .xinitrc config/cwm/session || return
  retire_link .xsession config/cwm/session || return
}

desktop_configs() {
  if [ ! -e "$HOME/.config/dotfiles/theme" ]; then
    link config/themes/dark "$HOME/.config/dotfiles/theme" || return
  fi

  labwc_configs || return
  foot_configs || return

  for profile in "$HOME"/.config/mozilla/firefox/* "$HOME"/.mozilla/firefox/*; do
    [ -f "$profile/prefs.js" ] || continue
    link config/firefox/user.js "$profile/user.js" || return
    link config/firefox/chrome/userChrome.css "$profile/chrome/userChrome.css" || return
    link config/firefox/chrome/userContent.css "$profile/chrome/userContent.css" || return
  done

  retire_link .config/dunst config/dunst || return
  retire_link .local/share/applications/info.desktop config/applications/info.desktop || return
  retire_link .local/share/applications/yad-icon-browser.desktop config/applications/yad-icon-browser.desktop || return
  link config/dunst/dunstrc "$HOME/.config/dunst/dunstrc" || return
  link "$HOME/.config/dotfiles/theme/dunst.conf" "$HOME/.config/dunst/dunstrc.d/theme.conf" || return
  link "$HOME/.config/dotfiles/theme/labwc-themerc" "$HOME/.local/share/themes/Dotfiles/openbox-3/themerc" || return

  for g in gtk-3.0 gtk-4.0; do
    link "$HOME/.config/dotfiles/theme/gtk.css" "$HOME/.config/$g/gtk.css" || return
    link "$HOME/.config/dotfiles/theme/settings.ini" "$HOME/.config/$g/settings.ini" || return
  done
  link config/fontconfig/fonts.conf "$HOME/.config/fontconfig/fonts.conf" || return

  retire_link .config/environment.d/hidpi.conf config/environment.d/hidpi.conf || return
  retire_link .config/environment.d/no-at-bridge.conf config/environment.d/no-at-bridge.conf || return
  [ "$platform" = debian ] || return 0
  link config/xdg-desktop-portal/labwc-portals.conf "$HOME/.config/xdg-desktop-portal/labwc-portals.conf" || return
  link config/environment.d/ssh-askpass.conf "$HOME/.config/environment.d/ssh-askpass.conf" || return

  for unit in x-battery.service x-battery.timer clip-watch.service; do
    link "config/systemd/$unit" "$HOME/.config/systemd/user/$unit" || return
  done
}

reload_configs() {
  if [ "$1" = 1 ] && [ "$platform" = debian ] &&
    [ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "${XDG_RUNTIME_DIR}/bus" ]; then
    systemctl --user daemon-reload || return
  fi

  if [ -r "$HOME/.tmux.conf" ] &&
    { [ -n "${TMUX:-}${WAYLAND_DISPLAY:-}${DISPLAY:-}" ] || [ -t 0 ]; } &&
    command -v tmux >/dev/null && tmux has-session 2>/dev/null; then
    tmux source-file "$HOME/.tmux.conf" || return
  fi

  if [ "$1" = 1 ] && [ -n "${LABWC_PID:-}" ]; then
    labwc --reconfigure || return
  fi
}
