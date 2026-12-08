# The macOS apps, from their release disk images into ~/Applications.
# shellcheck shell=sh

# macos_app NAME URL SHA256: copy NAME.app out of the disk image. One that is already
# there is left alone.
macos_app() (
  app=$1.app
  apps=$HOME/Applications
  if [ -d "$apps/$app" ] || [ -d "/Applications/$app" ]; then return 0; fi

  log "Installing $1"
  mkdir -p "$apps" || return
  app_tmp=$(mktemp -d "$apps/.$1.XXXXXXXX") || return
  app_mount=$app_tmp/volume
  app_mounted=0
  trap '
    if [ "$app_mounted" = 0 ] || hdiutil detach "$app_mount" >/dev/null 2>&1; then
      rm -rf "$app_tmp"
    fi
  ' 0

  fetch "$2" "$app_tmp/image.dmg" "$3" || return
  # hdiutil grumbles even on success: show its output only when it fails.
  mkdir "$app_mount" || return
  app_out=$(hdiutil attach "$app_tmp/image.dmg" -readonly -nobrowse -mountpoint "$app_mount" 2>&1) ||
    { log "$app_out"; return 1; }
  app_mounted=1
  ditto "$app_mount/$app" "$app_tmp/$app" || return
  app_out=$(hdiutil detach "$app_mount" 2>&1) || { log "$app_out"; return 1; }
  app_mounted=0
  mv -n "$app_tmp/$app" "$apps/" && test -d "$apps/$app"
)

install_kitty() {
  if pgrep -x kitty >/dev/null; then log 'Restart kitty (⌘Q) to apply its config.'; fi
  kitty_version=0.51.1
  macos_app kitty "https://github.com/kovidgoyal/kitty/releases/download/v$kitty_version/kitty-$kitty_version.dmg" \
    7a1c492103d7e5ff825351bdda1833bdf6f95d33da9e1ae22e52f61cc5ec013e
}

# Type (gigatype.app): dictation in Russian, recognised on this machine.
install_type() {
  macos_app Type "https://obs.ru-moscow-1.hc.sbercloud.ru/d-ssdev-crowd/function_descriptions/gigatype-electron/prod/type4.0.dmg" \
    d6ca36520354981763ea84b04bed8d4b148aae16d1aeb9f0b3adaf91596e1c7d
}

# Firefox ESR, as on Debian. It updates itself from here on.
install_firefox() {
  firefox_version=153.8.0esr
  macos_app Firefox "https://ftp.mozilla.org/pub/firefox/releases/$firefox_version/mac/en-US/Firefox%20$firefox_version.dmg" \
    697d584970b54874ee42b27a112c995362430c4119eb1c469dd692ece92cd132 || return
  firefox_policies || return
  firefox_configs || return
  if ! firefox_profiles | grep -q .; then
    log 'Open Firefox once, then run ./install --configs: its profile gets our settings.'
  fi
}

# The policies live inside the app, so every run checks they are still there. They are
# ours with the bookmarks added, which bin/firefox-bookmarks keeps up as they change.
firefox_policies() {
  for firefox_app in "$HOME/Applications/Firefox.app" /Applications/Firefox.app; do
    [ -d "$firefox_app" ] || continue
    BOOKMARKS_POLICIES=$PWD/etc/firefox/policies/policies.json \
      BOOKMARKS_FIREFOX=$firefox_app/Contents/Resources/distribution/policies.json bin/firefox-bookmarks
    return
  done
}
