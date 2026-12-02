# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.2.1
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=935124d273f42efeb59ba951033d9079dd232e85c1d05e71a22ea3149ec4bc00 ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=801cf35720c2ce654f20072e49aedb1e440c44b9ddc905a7a20ba6525b730190 ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=245b5d43a25d61acfafccc13a50234e92bc5a66e681c46b042e21acf41b68ba9 ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=27baba32ab67046e2a1f83713c59c5cd0b9f687a7d3ea8b6e7d7a874adfcdd18 ;;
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
