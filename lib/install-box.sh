# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.2.0
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=30ab5bba0a5df748903aa6c5f2b21f7d05b2d212d99df18e9f5932bc0479f43b ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=3f5192f36596133e3cf625930bdeb1b74ce945c52834f9fc9e3414ecf46ba4b5 ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=c849891c0544761be0582de47ba671b6f148781e303094293a2f0baa5580595b ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=725ad0f1d1966bf077d3548e73d8fdfc7ed284dae77afa168316302dd618a205 ;;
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
