# Xorg and bspwm desktop and graphical login on Debian.
# shellcheck shell=sh

debian_desktop() {
  admin apt-get install -y --no-install-recommends \
    greetd tuigreet firefox-esr xserver-xorg xinit xauth x11-xkb-utils x11-xserver-utils xserver-xorg-input-libinput \
    bspwm sxhkd xterm suckless-tools xclip maim xss-lock i3lock xdg-desktop-portal-gtk xdg-utils \
    dunst libnotify-bin libgtk-3-bin libglib2.0-bin brightnessctl dbus-user-session \
    pipewire-audio pipewire-alsa pipewire-pulse wireplumber libspa-0.2-bluetooth bluez alsa-utils \
    alsa-ucm-conf upower opendoas fonts-noto-color-emoji fonts-noto-cjk || return

  install_iosevka "${XDG_DATA_HOME:-$HOME/.local/share}/fonts" || return
  put /etc/X11/xorg.conf.d/90-dotfiles-touchpad.conf 644 || return
  put /usr/local/bin/dotfiles-startx 755 etc/greetd/debian-startx || return
  put /etc/greetd/config.toml 644 etc/greetd/debian.toml || return
  admin systemctl enable --force greetd || return
  # greetd is started by the graphical target and by nothing else. A system installed
  # without a desktop boots to the multi-user one, and would stop at a console.
  admin systemctl set-default graphical.target || return

  firefox_policies_link || return
  for mime in text/html application/pdf x-scheme-handler/http x-scheme-handler/https; do
    xdg-mime default firefox-esr.desktop "$mime" || return
  done
}

# The policies Firefox reads are ours with the bookmarks added (firefox-bookmarks): a
# file of the user's own, which bin/firefox-bookmarks rewrites as they change. /etc only points
# at it.
firefox_policies_link() {
  firefox_made=${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/firefox-policies.json
  firefox_etc=/etc/firefox/policies/policies.json
  jq -e . etc/firefox/policies/policies.json >/dev/null || return
  BOOKMARKS_POLICIES=$PWD/etc/firefox/policies/policies.json bin/firefox-bookmarks || return
  jq -e . "$firefox_made" >/dev/null || return
  if [ "$(readlink "$firefox_etc" 2>/dev/null)" = "$firefox_made" ]; then return 0; fi
  if admin test -e "$firefox_etc" || admin test -L "$firefox_etc"; then backup "$firefox_etc" root || return; fi
  admin mkdir -p "${firefox_etc%/*}" || return
  admin ln -sfn "$firefox_made" "$firefox_etc"
}
