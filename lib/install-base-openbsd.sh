# Base packages on OpenBSD. The base system includes tmux and OpenSSH.
# shellcheck shell=sh

openbsd_base() {
  set -- bash git vim-- curl jq fzf ugrep
  case $(arch -s) in
    amd64|aarch64|riscv64) set -- "$@" fd ;;
  esac
  admin pkg_add "$@"
}
