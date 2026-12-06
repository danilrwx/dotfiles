# Iosevka for graphical terminals on Debian and macOS.
# shellcheck shell=sh

# install_iosevka FONTS_DIRECTORY: the styles the terminals use. Bold is drawn ExtraBold
# (config/kitty/kitty.conf, config/foot/foot.ini): Bold beside Regular hardly shows
# in black on white.
install_iosevka() {
  font_version=34.2.1
  font_dir=$1/Dotfiles-Iosevka
  if [ "$(cat "$font_dir/.version" 2>/dev/null)" = "$font_version" ] &&
    [ -r "$font_dir/Iosevka-Regular.ttf" ] && [ -r "$font_dir/Iosevka-ExtraBold.ttf" ]; then return 0; fi

  mkdir -p "$1" || return
  font_tmp=$(mktemp -d "$1/.iosevka.XXXXXXXX") || return
  if fetch "https://github.com/be5invis/Iosevka/releases/download/v$font_version/PkgTTF-Iosevka-$font_version.zip" \
    "$font_tmp/iosevka.zip" 71b43d41859b5a039ba605f7a9eb305b3da6dc2d64fc886cb1bb556293b33f97 &&
    mkdir "$font_tmp/fonts" &&
    unzip -q -j "$font_tmp/iosevka.zip" '*Iosevka-Regular.ttf' '*Iosevka-Italic.ttf' '*Iosevka-Bold.ttf' \
      '*Iosevka-BoldItalic.ttf' '*Iosevka-Medium.ttf' '*Iosevka-ExtraBold.ttf' '*Iosevka-ExtraBoldItalic.ttf' \
      -d "$font_tmp/fonts" &&
    printf '%s\n' "$font_version" > "$font_tmp/fonts/.version" &&
    backup_existing "$font_dir" &&
    mv "$font_tmp/fonts" "$font_dir"; then
    rm -rf "$font_tmp"
    return 0
  fi
  rm -rf "$font_tmp"
  log 'Could not install Iosevka.'
  return 1
}
