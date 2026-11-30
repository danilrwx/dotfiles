# Lima, the development VM runner (vm/vm), from its release archive into ~/.local/opt/lima.
# shellcheck shell=sh

install_lima() (
  lima_version=2.3.0
  lima_dir=$HOME/.local/opt/lima
  [ "$(cat "$lima_dir/.version" 2>/dev/null)" != "$lima_version" ] || return 0

  case $(uname -s)-$(uname -m) in
    Darwin-arm64) lima_asset=Darwin-arm64 lima_sha=b7af444bd8f91d3c307477e562f2cf3bd7595d62b9429185e4fa841563578cfc ;;
    Linux-aarch64) lima_asset=Linux-aarch64 lima_sha=7e295d243d9b9439fa05628500daff4371a6861cc7e995ac4af4a0781f736cc6 ;;
    Linux-x86_64) lima_asset=Linux-x86_64 lima_sha=cc8ba97f1c801b899f7c9eda9919dfc4ce4fa2c140c53e5add15aa2d0a1936f9 ;;
    *) log "Lima: no release for $(uname -s) $(uname -m)"; return 1 ;;
  esac
  mkdir -p "$HOME/.local/opt" || return
  lima_tmp=$(mktemp -d "$HOME/.local/opt/.lima.XXXXXXXX") || return
  trap 'rm -rf "$lima_tmp"' 0
  lima_archive=$lima_tmp/lima-$lima_version-$lima_asset.tar.gz
  fetch "https://github.com/lima-vm/lima/releases/download/v$lima_version/lima-$lima_version-$lima_asset.tar.gz" \
    "$lima_archive" "$lima_sha" &&
    unpack "$lima_archive" "$lima_tmp/lima" &&
    "$lima_tmp/lima/bin/limactl" --version >/dev/null &&
    printf '%s\n' "$lima_version" > "$lima_tmp/lima/.version" || return
  if [ -e "$lima_dir" ]; then mv "$lima_dir" "$lima_tmp/old" || return; fi
  mv "$lima_tmp/lima" "$lima_dir"
)

# Lima on a Debian host runs the VM with QEMU and KVM: the emulator for this architecture,
# its firmware, and the kvm group (it applies from the next login).
debian_lima() {
  case $(dpkg --print-architecture) in
    amd64) lima_qemu='qemu-system-x86' ;;
    arm64) lima_qemu='qemu-system-arm qemu-efi-aarch64' ;;
    *) log 'Lima: QEMU for this architecture is not set up.'; return 1 ;;
  esac
  # shellcheck disable=SC2086 # one or two package names
  admin apt-get install -y --no-install-recommends $lima_qemu qemu-utils || return
  lima_user=$(id -un) || return
  if ! id -nG "$lima_user" | tr ' ' '\n' | grep -qx kvm; then
    admin usermod -a -G kvm "$lima_user" || return
    log 'Added you to the kvm group for the development VM. Log out and back in.'
  fi
  install_lima
}
