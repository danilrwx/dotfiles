# Neovim, the latest release from GitHub, on Linux: Debian's is a version behind what
# config/nvim uses. Each ./install brings the newer one when there is one; OpenBSD has
# its package instead (lib/install-base.sh).
# shellcheck shell=sh

install_nvim() (
  case $(uname -s):$(uname -m) in
    Linux:x86_64) nvim_name=nvim-linux-x86_64 ;;
    Linux:aarch64) nvim_name=nvim-linux-arm64 ;;
    *) log "nvim: no release for $(uname -s) $(uname -m)"; return 0 ;;
  esac
  nvim_opt=$HOME/.local/opt/nvim
  nvim_bin=$HOME/.local/bin/nvim

  # The release and its digests from the API. Without it a nvim already here stays.
  if ! nvim_release=$(curl -fsSL --retry 3 --retry-delay 2 https://api.github.com/repos/neovim/neovim/releases/latest); then
    [ -x "$nvim_bin" ] && { log 'nvim: GitHub did not answer, the installed one stays'; return 0; }
    log 'nvim: GitHub did not answer'
    return 1
  fi
  nvim_tag=$(printf '%s\n' "$nvim_release" | jq -r '.tag_name') || return
  nvim_sha=$(printf '%s\n' "$nvim_release" |
    jq -r --arg name "$nvim_name.tar.gz" '.assets[] | select(.name == $name) | .digest // "" | sub("^sha256:"; "")') || return
  case $nvim_tag in v[0-9]*) ;; *) log "nvim: no release tag in GitHub's answer: $nvim_tag"; return 1 ;; esac

  if [ ! -x "$nvim_opt/$nvim_tag/bin/nvim" ]; then
    log "Installing nvim $nvim_tag"
    mkdir -p "$nvim_opt" || return
    nvim_tmp=$(mktemp -d "$nvim_opt/.download.XXXXXXXX") || return
    trap 'rm -rf "$nvim_tmp"' 0
    fetch "https://github.com/neovim/neovim/releases/download/$nvim_tag/$nvim_name.tar.gz" \
      "$nvim_tmp/nvim.tar.gz" "$nvim_sha" &&
      unpack "$nvim_tmp/nvim.tar.gz" "$nvim_tmp" &&
      "$nvim_tmp/$nvim_name/bin/nvim" --version >/dev/null &&
      mv "$nvim_tmp/$nvim_name" "$nvim_opt/$nvim_tag" || return
  fi

  # The release replaced stays one round more: an nvim still open in tmux reads its
  # runtime files as it goes. Those before it go.
  nvim_was=
  if [ -L "$nvim_bin" ]; then nvim_was=$(readlink "$nvim_bin"); nvim_was=${nvim_was%/bin/nvim}; fi
  mkdir -p "$HOME/.local/bin" || return
  ln -sfn "$nvim_opt/$nvim_tag/bin/nvim" "$nvim_bin" || return
  for nvim_old in "$nvim_opt"/v*; do
    case $nvim_old in "$nvim_opt/$nvim_tag"|"$nvim_was") continue ;; esac
    [ ! -d "$nvim_old" ] || rm -rf "$nvim_old" || return
  done
)
