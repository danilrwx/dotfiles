# gopass, the password store of the hosts, from its release archive into ~/.local/bin.
# Secrets stay on a host; box hands them to a machine for the length of a session.
# shellcheck shell=sh

# The installed gopass's version, or nothing.
gopass_installed() { "$1" --version 2>/dev/null | awk '$1 == "gopass" { print $2; exit }'; }

install_gopass() (
  gopass_version=1.17.5
  gopass_bin=$HOME/.local/bin/gopass
  [ "$(gopass_installed "$gopass_bin")" != "$gopass_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) gopass_asset=darwin-arm64 gopass_sha=a96c8aed3d32c8768b2f2b690c3d1f0f5aeb4445fd0877e9d4c5c105adb209ce ;;
    Linux-aarch64) gopass_asset=linux-arm64 gopass_sha=b1f9951daed81847c4732ad9d878e7b0f318a32d7da4bdc46815c2b1bc02f704 ;;
    Linux-x86_64) gopass_asset=linux-amd64 gopass_sha=956a8492d154245f29df481aa3cc6439789a047e1d942aeccc2daf2a6a94daa4 ;;
    OpenBSD-amd64) gopass_asset=openbsd-amd64 gopass_sha=ac42c1a55a97ede395ca7cad1f2de98baa03ace807a6d8e751d0b3b94ecd4a76 ;;
    *) log "gopass: no release for $(uname -s) $(uname -m)"; return 1 ;;
  esac
  mkdir -p "$HOME/.local/bin" || return
  gopass_tmp=$(mktemp -d "$HOME/.local/bin/.gopass.XXXXXXXX") || return
  trap 'rm -rf "$gopass_tmp"' 0
  gopass_archive=$gopass_tmp/gopass-$gopass_version-$gopass_asset.tar.gz
  fetch "https://github.com/gopasspw/gopass/releases/download/v$gopass_version/gopass-$gopass_version-$gopass_asset.tar.gz" \
    "$gopass_archive" "$gopass_sha" &&
    unpack "$gopass_archive" "$gopass_tmp/gopass" &&
    [ "$(gopass_installed "$gopass_tmp/gopass/gopass")" = "$gopass_version" ] || return
  # A new file under the old name: macOS kills a binary that was written over.
  mv -f "$gopass_tmp/gopass/gopass" "$gopass_bin"
)
