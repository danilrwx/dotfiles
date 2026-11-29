if [ "$(uname)" = Darwin ]; then
    _s=$(launchctl getenv SSH_AUTH_SOCK_FIXED) && [ -n "$_s" ] && export SSH_AUTH_SOCK=$_s
    unset _s
fi

HISTFILE=$HOME/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_DUPS
bindkey -e
PROMPT='[%F{14}host%f] [%F{11}%*%f] %F{10}%~%f %F{12}❯%f '
