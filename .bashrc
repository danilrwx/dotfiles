# shellcheck shell=bash
case $- in *i*) ;; *) return ;; esac

set -o emacs
HISTSIZE=1000000
HISTFILESIZE=1000000
HISTCONTROL=ignoredups:erasedups
shopt -s histappend checkwinsize
# Share history between terminals without replacing another shell's new entries.
PROMPT_COMMAND='history -a; history -n'
if [ -f /etc/dotfiles/dev-vm ]; then
  PS1='[\[\e[1;35m\]dev\[\e[0m\]] '
else
  PS1='[\[\e[1;36m\]host\[\e[0m\]] '
fi
PS1+='[\[\e[1;33m\]\t\[\e[0m\]] \[\e[1;32m\]\w\[\e[0m\] \[\e[1;34m\]>\[\e[0m\] '

[ -r /usr/share/bash-completion/bash_completion ] && . /usr/share/bash-completion/bash_completion
for f in "$HOME/.local/share/completions/"*.bash; do
  # shellcheck source=/dev/null
  [ -r "$f" ] && . "$f"
done
unset f

_dotfiles_install() {
  COMPREPLY=()
  if [ "$COMP_CWORD" = 1 ]; then
    mapfile -t COMPREPLY < <(compgen -W '--configs --private --remove-agent --help' -- "${COMP_WORDS[1]}")
  fi
}
complete -F _dotfiles_install ./install

# The local agent, not one forwarded over SSH: load the key once per agent.
if [ "${SSH_AUTH_SOCK:-}" = "$HOME/.local/state/dotfiles/ssh-agent/agent.sock" ]; then
  "$HOME/dotfiles/bin/ssh-agent-key"
fi

if command -v dircolors >/dev/null && command ls --color=auto -d . >/dev/null 2>&1; then
  eval "$(dircolors -b | sed 's/;3\([12]\):/;9\1:/g')"
  alias ls='ls --color=auto'
fi
alias ll='ls -lah'
alias so='source ~/.bashrc'
alias sp='source ~/.profile'
alias untar='tar -zxvf '
# Neovim where ./install has put it; Vim with .vimrc elsewhere.
if command -v nvim >/dev/null 2>&1; then
  alias vi=nvim vim=nvim
fi
alias k=kubectl
alias kaf='kubectl apply -f'
alias kad='kubectl delete -f'

# In the VM sudo is Lima's own tool; at the prompt it is doas.
if [ -f /etc/dotfiles/dev-vm ]; then
  sudo() { echo 'sudo is for Lima here: use doas.' >&2; return 1; }
fi

# tmux decides how to encode terminal output before reading its config.
tmux() { command tmux -u "$@"; }

# Use ANSI palette slots in both virtual consoles and graphical terminals.
codex() {
  if [[ -t 1 ]]; then
    FORCE_COLOR=1 command codex -c 'tui.theme="ansi"' "$@"
  else
    command codex "$@"
  fi
}
declare -F __start_kubectl >/dev/null && complete -o default -F __start_kubectl k

export GPG_TTY
GPG_TTY=$(tty)
# The proxy bin/vpn-vless turns on: programs started from this shell go through it, and
# stop when it is off. Looked at before each prompt, so another pane learns of a change
# with its next prompt.
_proxy_env() {
  local rc=$? now=
  [ -r "${XDG_RUNTIME_DIR:-/nonexistent}/mihomo/proxy.env" ] && now=on
  if [ "$now" != "${_proxy_env_seen-}" ]; then
    if [ -n "$now" ]; then
      # shellcheck source=/dev/null
      . "$XDG_RUNTIME_DIR/mihomo/proxy.env"
    else
      unset HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy all_proxy no_proxy
    fi
    _proxy_env_seen=$now
  fi
  return "$rc"
}
PROMPT_COMMAND="_proxy_env; $PROMPT_COMMAND"

# Over SSH the agent is reached through a link that the last login pointed at its own
# socket. When that login has left and another is still here, the link is dead: find
# the agent that is alive (bin/agent-link). A test of a file for every prompt, and the
# search only when it fails.
if [ -n "${SSH_CONNECTION:-}" ]; then
  _agent_link() {
    local rc=$?
    [ -S "$HOME/.local/state/dotfiles/ssh-agent/forwarded.sock" ] || "$HOME/dotfiles/bin/agent-link" 2>/dev/null
    return "$rc"
  }
  PROMPT_COMMAND="_agent_link; $PROMPT_COMMAND"
fi

# Variables box brings for a session (API keys): here while it is open, gone after.
if command -v box-env >/dev/null; then eval "$(box-env --hook)"; fi
# Keep successful interactive startup successful when no private config exists.
true
# Lima BEGIN
# Make sure iptables and mount.fuse3 are available
PATH="$PATH:/usr/sbin:/sbin"
export PATH
# Lima END
