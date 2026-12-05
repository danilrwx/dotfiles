# box (github.com/danilrwx/box), which leads to the machines we develop on, from its
# release archive into ~/.local/bin.
# shellcheck shell=sh

install_box() (
  box_version=0.2.4
  box_bin=$HOME/.local/bin/box
  [ "$("$box_bin" version 2>/dev/null)" != "box v$box_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) box_asset=darwin_arm64 box_sha=6789d9364917cc66cf5b971ad64b0d65ef2a27dffd8cc42a922daa0009d6a84c ;;
    Linux-aarch64) box_asset=linux_arm64 box_sha=ab2b66d05078a01cc5f564ae65ae3a156a9619bc67f39f20f5733c36b6b0d38f ;;
    Linux-x86_64) box_asset=linux_amd64 box_sha=c8c98ab49eb068a054ae9fcb633e4928323110b34dc32df4a93fbbb97fb8639f ;;
    OpenBSD-amd64) box_asset=openbsd_amd64 box_sha=a39ed44588f69e67088879bf4966a64da1803d02bc93075eb65572504bea8c25 ;;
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
