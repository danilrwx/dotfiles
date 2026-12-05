# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.2.6
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=f146700e543ce37b7e93079ec79bb31ce395c68ff02d5a734f9382b0a7bb4e71 ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=be81923a7ffa17238dd667d1854741a02b9c7be10535d5c36c99d9b3b9f6d4a2 ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=794c2431c937b79edb336399ba1fd27e53d4b84772dfaa7b0e728428daaad2d6 ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=8cf798e67b059f9bd743fd72912339d434d23d2e7b08daefb24926c1c28b67b7 ;;
    *) log "box: no release for $(uname -s) $(uname -m)"; return 1 ;;
  esac
  mkdir -p "$HOME/.local/bin" || return
  box_tmp=$(mktemp -d "$HOME/.local/bin/.box.XXXXXXXX") || return
  trap 'rm -rf "$box_tmp"' 0
  box_archive=$box_tmp/box_$box_asset.tar.gz
  fetch "https://github.com/danilrwx/box/releases/download/v$box_version/box_$box_asset.tar.gz" \
    "$box_archive" "$box_sha" &&
    unpack "$box_archive" "$box_tmp/box" &&
    [ "$("$box_tmp/box/box" version)" = "box v$box_version" ] || return
  # A new file under the old name: macOS kills a binary that was written over.
  mv -f "$box_tmp/box/box" "$box_bin"
)
