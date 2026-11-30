# Kitty, the macOS terminal, from its release disk image into ~/Applications.
# shellcheck shell=sh

install_kitty() (
  if pgrep -x kitty >/dev/null; then log 'Restart kitty (⌘Q) to apply its config.'; fi
  if [ -x "$HOME/Applications/kitty.app/Contents/MacOS/kitty" ] ||
     [ -x /Applications/kitty.app/Contents/MacOS/kitty ]; then
    return 0
  fi
  kitty_version=0.51.1
  kitty_sha=7a1c492103d7e5ff825351bdda1833bdf6f95d33da9e1ae22e52f61cc5ec013e
  kitty_apps=$HOME/Applications
  mkdir -p "$kitty_apps" || return
  kitty_tmp=$(mktemp -d "$kitty_apps/.kitty.XXXXXXXX") || return
  kitty_mount=$kitty_tmp/volume
  kitty_mounted=0
  trap '
    if [ "$kitty_mounted" = 0 ] || hdiutil detach "$kitty_mount" >/dev/null 2>&1; then
      rm -rf "$kitty_tmp"
    fi
  ' 0

  fetch "https://github.com/kovidgoyal/kitty/releases/download/v$kitty_version/kitty-$kitty_version.dmg" \
    "$kitty_tmp/kitty.dmg" "$kitty_sha" || return
  # hdiutil warns on stderr even when it succeeds: show its output only when it fails.
  mkdir "$kitty_mount" || return
  kitty_out=$(hdiutil attach "$kitty_tmp/kitty.dmg" -readonly -nobrowse -mountpoint "$kitty_mount" 2>&1) ||
    { log "$kitty_out"; return 1; }
  kitty_mounted=1
  ditto "$kitty_mount/kitty.app" "$kitty_tmp/kitty.app" || return
  kitty_out=$(hdiutil detach "$kitty_mount" 2>&1) || { log "$kitty_out"; return 1; }
  kitty_mounted=0
  mv -n "$kitty_tmp/kitty.app" "$kitty_apps/" &&
    test -x "$kitty_apps/kitty.app/Contents/MacOS/kitty"
)
