if [ "$(uname)" = Darwin ]; then
    # The managed agent's fixed socket (./install), with the key loaded.
    export SSH_AUTH_SOCK=$HOME/.local/state/dotfiles/ssh-agent/agent.sock
    "$HOME/dotfiles/bin/ssh-agent-key"
fi

HISTFILE=$HOME/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_DUPS
bindkey -e
. "$HOME/dotfiles/config/shell/projects.sh"
if [ -f /etc/dotfiles/dev-vm ]; then
    PROMPT='[%F{13}dev%f] '
else
    PROMPT='[%F{14}host%f] '
fi
PROMPT+='[%F{11}%*%f] %F{10}%~%f %F{12}❯%f '
