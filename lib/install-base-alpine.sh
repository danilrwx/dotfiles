# Base packages on Alpine.
# shellcheck shell=sh

alpine_base() {
  admin apk add bash git tmux vim curl jq fzf fd ugrep python3 openssh-client "$@"
}
