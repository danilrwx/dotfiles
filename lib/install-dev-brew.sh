# Native development tools on macOS and Debian.
# shellcheck shell=sh

brew_dev() (
  brew_platform=$1
  if [ "$(id -u)" -eq 0 ]; then
    log 'Run ./install --dev as your user. Homebrew cannot run as root.'
    return 1
  fi

  case $brew_platform in
    macos) brew_default=/opt/homebrew/bin/brew ;;
    debian) brew_default=/home/linuxbrew/.linuxbrew/bin/brew ;;
  esac
  brew_bin=$(command -v brew) || brew_bin=$brew_default
  if [ ! -x "$brew_bin" ]; then
    if [ "$brew_platform" = debian ]; then
      admin apt-get update &&
        admin apt-get install -y --no-install-recommends build-essential procps curl file git || return
    fi
    brew_installer=$(mktemp) || return
    trap 'rm -f "$brew_installer"' 0
    fetch https://raw.githubusercontent.com/Homebrew/install/e09ddecb4d4f4a3e776c00c62e010276133d1eed/install.sh \
      "$brew_installer" 34090c61925f5d5c4caca7f1f7089efac33056b1603b4d62b4671d8d22f28fb3 &&
      /bin/bash "$brew_installer" || return
    brew_bin=$brew_default
  fi
  "$brew_bin" bundle install --file=Brewfile --no-upgrade
)

dev_private() {
  if ! ssh-add -l >/dev/null 2>&1 &&
    ! find "$HOME/.ssh" -maxdepth 1 -type f -name 'id_*' ! -name '*.pub' 2>/dev/null | grep -q .; then
    log 'No loaded SSH agent keys or private key files. Could not initialize the private submodule.'
    return 1
  fi

  git submodule update --init --recursive --merge || return
  if ! git -C private symbolic-ref -q HEAD >/dev/null; then
    git -C private checkout -q master || return
  fi
}
