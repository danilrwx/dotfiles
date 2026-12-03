# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.2.3
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=6af8fc0bc6d291c4966eec7df5c020be04c1d898ac037c2db64f45abb5e44f1d ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=a8964fa38310e18e11ea2a079b9a9874e15693bc581de7a3ea16d56d7cab9de2 ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=838ef9f5745cca7580589fb3bf369d5dca7cb455908805519baf646c952231a2 ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=71e29b308add0481b318767ddb166ca7a61c88c2ef0b6f0b033a3f8eb4c66e20 ;;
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
