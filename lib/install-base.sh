# Base packages on the supported command-line platforms.
# shellcheck shell=sh

alpine_base() {
  admin apk add bash git tmux vim curl jq fzf fd ugrep python3 openssh-client "$@"
}

debian_base() {
  case $(dpkg --print-architecture) in
    amd64|arm64) ;;
    *) log 'Supported Debian architectures: amd64 and arm64.'; return 1 ;;
  esac
  admin apt-get update &&
    admin apt-get install -y --no-install-recommends git libcap2-bin openssl wget zip unzip curl file \
      procps bash bash-completion tmux gnupg2 ugrep fzf jq fd-find openssh-client pass vim age python3
}

openbsd_base() {
  set -- bash git vim-- curl jq fzf ugrep
  case $(arch -s) in
    amd64|aarch64|riscv64) set -- "$@" fd ;;
  esac
  admin pkg_add "$@"
}
