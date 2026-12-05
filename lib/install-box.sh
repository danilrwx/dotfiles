# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.3.0
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=e6b0dc34c4521d8b747a01c49e0b94aff0545c9eff840c2e8a4c2f6f513c0376 ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=6b9157a2efe8ba424d594d12e681e263ed855fa42031cf3ed86ffe3284a7edd5 ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=9d04d2ad915a1a6e00642a929b538d4aa0671dfd83a2db127d5f1f1e4ce3817b ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=489676be6f8b7940cbf3a35bee79d6b6f0e5250cbf723ea40a0c12744a2fc5b1 ;;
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
