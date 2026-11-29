# User SSH configuration shared by the thin hosts.
# shellcheck shell=sh

ssh_confirm_config() {
  ssh_config=$HOME/.ssh/config
  ssh_include='Include ~/.ssh/dotfiles-confirm.conf'
  mkdir -p -m 700 "$HOME/.ssh" || return
  link config/ssh/confirm.conf "$HOME/.ssh/dotfiles-confirm.conf" || return

  if [ "$(sed -n '1p' "$ssh_config" 2>/dev/null)" = "$ssh_include" ]; then return 0; fi
  ssh_tmp=$(mktemp "$HOME/.ssh/.config.XXXXXXXX") || return
  if {
    printf '%s\n' "$ssh_include"
    if [ -f "$ssh_config" ]; then awk -v line="$ssh_include" '$0 != line' "$ssh_config"; fi
  } > "$ssh_tmp" &&
    { { [ ! -e "$ssh_config" ] && [ ! -L "$ssh_config" ]; } || backup "$ssh_config"; } &&
    mv "$ssh_tmp" "$ssh_config"; then return 0; fi
  rm -f "$ssh_tmp"
  return 1
}

ssh_agent_alive() {
  ssh_status=0
  SSH_AUTH_SOCK=$1 ssh-add -l >/dev/null 2>&1 || ssh_status=$?
  [ "$ssh_status" -le 1 ]
}
