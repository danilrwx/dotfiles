# Base packages on the supported command-line platforms.
# shellcheck shell=sh

debian_base() {
  admin apt-get update &&
    admin apt-get install -y --no-install-recommends git libcap2-bin openssl wget zip unzip curl file \
      procps bash bash-completion tmux gnupg2 ugrep fzf jq fd-find openssh-client pass vim age
}

openbsd_base() {
  admin pkg_add bash git vim-- fzf
}
