# Base packages on Debian.
# shellcheck shell=sh

debian_base() {
  case $(dpkg --print-architecture) in
    amd64|arm64) ;;
    *) log 'Supported Debian architectures: amd64 and arm64.'; return 1 ;;
  esac
  admin apt-get update &&
    admin apt-get install -y --no-install-recommends git libcap2-bin openssl wget zip unzip curl file \
      procps bash bash-completion tmux gnupg2 ugrep fzf jq fd-find openssh-client pass vim age python3
}
