# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.2.2
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=f4765ff3a5c2c71bc5373ce9841856f11b40ae05888045d25066620cb67cae6d ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=f20a66ac6b95811a97bc0d5d6fbb6dd501bd6d2ba4096eb5bb173452869f13c1 ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=456f9385c10f60c42b7d71fbdbbf23c360126d5774c745a81e8f07c0f56b2f26 ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=3b303131d99328036b468e60ade64f1edd1efac9bbf88cbcb808bcae68ad2d6d ;;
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
