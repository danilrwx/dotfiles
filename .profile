# sh login profile: shared by greetd and .bash_profile (terminals, tmux, SSH).
# Non-login terminals inherit PATH and the rest from their graphical session.
# Keep the first occurrence, including when the inherited PATH already has duplicates.
# The sbin directories last: Debian leaves them out for users, and tools such as iptables,
# mount.fuse3 and setcap live there (Lima appends them itself when they are missing).
PATH=$(printf '%s' "$HOME/dotfiles/bin:$HOME/.local/bin:$HOME/.local/opt/npm/bin:$HOME/.local/opt/lima/bin:$HOME/bin:$HOME/go/bin:$PATH:/usr/sbin:/sbin" |
  awk -v RS=: 'length($0) && !seen[$0]++ {printf "%s%s", separator, $0; separator=":"}')
export PATH

export XDG_CONFIG_HOME="$HOME/.config"
# Neovim where ./install has put it (config/nvim), Vim elsewhere (.vimrc).
if command -v nvim >/dev/null 2>&1; then EDITOR=nvim; else EDITOR=vim; fi
VISUAL=$EDITOR
export EDITOR VISUAL
if [ -z "${LANG:-}${LC_ALL:-}${LC_CTYPE:-}" ]; then
  export LANG=C.UTF-8
fi

# OpenBSD wscons starts in VT220 mode. Enable UTF-8 on local display consoles.
if [ -t 0 ] && [ -t 1 ] && [ "${TERM:-}" = vt220 ]; then
  case $(tty) in
    /dev/ttyC[0-9ab])
      export LC_CTYPE="${LC_CTYPE:-C.UTF-8}"
      printf '\033%%G'
      ;;
  esac
fi

# Keep the current line readable with ANSI colors and a small console font repertoire.
FZF_DEFAULT_OPTS="--height 40% --prompt='> ' --pointer='>' --marker='>' --info=inline-right --bind ctrl-f:page-down,ctrl-b:page-up --color=fg:-1,fg+:15,bg:-1,bg+:0,hl:10,hl+:15:underline,info:8,marker:13,prompt:-1,spinner:8,pointer:15,header:8,border:8,gutter:-1"
# fzf rejects every invocation over one unknown option; Debian's fzf predates --gutter.
if FZF_DEFAULT_OPTS= fzf --gutter=' ' --version >/dev/null 2>&1; then
  FZF_DEFAULT_OPTS="$FZF_DEFAULT_OPTS --gutter=' '"
fi
if [ "${XDG_SESSION_TYPE:-}" != tty ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  FZF_DEFAULT_OPTS="$FZF_DEFAULT_OPTS --input-border=sharp --list-border=sharp --preview-border=sharp"
else
  FZF_DEFAULT_OPTS="$FZF_DEFAULT_OPTS --no-unicode --preview-border=none"
fi
export FZF_DEFAULT_OPTS
# Previews use standard file tools.
export FZF_CTRL_T_OPTS="--preview 'if [ -d {} ]; then ls -1 {}; else dd bs=16384 count=1 2>/dev/null < {} | head -n 100; fi'"
export FZF_ALT_C_OPTS="--preview 'ls -1 {}'"

# Over SSH (the development VM included) the forwarded agent socket changes with the
# connection: every login points a stable link at the live one, so older shells and
# tmux panes keep a working agent. Local logins may start outside the systemd user
# environment.
agent_dir=$HOME/.local/state/dotfiles/ssh-agent
if [ -n "${SSH_CONNECTION:-}" ]; then
  if [ -S "${SSH_AUTH_SOCK:-}" ] && [ "$SSH_AUTH_SOCK" != "$agent_dir/forwarded.sock" ]; then
    mkdir -p -m 700 "$agent_dir" && ln -sfn "$SSH_AUTH_SOCK" "$agent_dir/forwarded.sock"
  fi
  [ ! -S "$agent_dir/forwarded.sock" ] || export SSH_AUTH_SOCK="$agent_dir/forwarded.sock"
elif [ -S "$agent_dir/agent.sock" ]; then
  export SSH_AUTH_SOCK="$agent_dir/agent.sock"
elif [ -z "${SSH_AUTH_SOCK:-}" ] && [ -S "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/openssh_agent" ]; then
  export SSH_AUTH_SOCK="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/openssh_agent"
fi
unset agent_dir
if [ -e "$HOME/.config/environment.d/ssh-askpass.conf" ]; then
  # shellcheck source=/dev/null
  . "$HOME/dotfiles/config/environment.d/ssh-askpass.conf"
  export SSH_ASKPASS SSH_ASKPASS_REQUIRE
fi

# The private submodule's own: its scripts on PATH and the tools it activates. Shared with all login shells, so
# greetd's /bin/sh gets them too and the whole session inherits them. Keys and tokens are not there: they live in
# the password store on the host, and box brings them to a machine for the length of a session.
[ -f "$HOME/dotfiles/private/.profile" ] && . "$HOME/dotfiles/private/.profile"
