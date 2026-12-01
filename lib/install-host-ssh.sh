# SSH on the hosts.
# shellcheck shell=sh

# Our settings are one Include at the top of ~/.ssh/config; the rest stays yours.
ssh_confirm_config() {
  ssh_config=$HOME/.ssh/config
  ssh_include='Include ~/.ssh/dotfiles-confirm.conf'
  # shellcheck disable=SC2174 # only the last directory is private
  mkdir -p -m 700 "$HOME/.ssh" || return
  link config/ssh/confirm.conf "$HOME/.ssh/dotfiles-confirm.conf" || return
  if [ "$(sed -n '1p' "$ssh_config" 2>/dev/null)" = "$ssh_include" ]; then return 0; fi

  ssh_tmp=$(mktemp "$HOME/.ssh/.config.XXXXXXXX") || return
  if ! {
    printf '%s\n' "$ssh_include"
    if [ -f "$ssh_config" ]; then awk -v line="$ssh_include" '$0 != line' "$ssh_config"; fi
  } > "$ssh_tmp"; then
    rm -f "$ssh_tmp"
    return 1
  fi
  replace_file "$ssh_tmp" "$ssh_config"
}

# ssh_agent_alive SOCKET. ssh-add exits 1 for an empty agent, 2 for none at all.
ssh_agent_alive() {
  ssh_status=0
  SSH_AUTH_SOCK=$1 ssh-add -l >/dev/null 2>&1 || ssh_status=$?
  [ "$ssh_status" -le 1 ]
}
