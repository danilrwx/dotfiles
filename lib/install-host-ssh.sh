# SSH on the hosts.
# shellcheck shell=sh

# ssh_includes LINE...: these lines open ~/.ssh/config, in this order; the rest of the
# file stays yours. An Include has to stand before the first Host to apply to all.
ssh_includes() {
  ssh_config=$HOME/.ssh/config
  # shellcheck disable=SC2174 # only the last directory is private
  mkdir -p -m 700 "$HOME/.ssh" || return
  ssh_tmp=$(mktemp "$HOME/.ssh/.config.XXXXXXXX") || return
  if ! {
    printf '%s\n' "$@"
    if [ -f "$ssh_config" ]; then
      # Whatever is there, without our lines wherever they stood.
      printf '%s\n' "$@" | awk 'NR == FNR { ours[$0] = 1; next } !($0 in ours)' - "$ssh_config"
    fi
  } > "$ssh_tmp"; then
    rm -f "$ssh_tmp"
    return 1
  fi
  update_file "$ssh_tmp" "$ssh_config"
}

# Files in ~/.ssh/config.d are read as part of the configuration: a list of hosts that
# a tool writes, or that box brings to the machine, needs no line of its own.
ssh_config_d='Include ~/.ssh/config.d/*.conf'

# On a host: the key is confirmed on every use, and config.d.
ssh_confirm_config() {
  ssh_includes 'Include ~/.ssh/dotfiles-confirm.conf' "$ssh_config_d" || return
  link config/ssh/confirm.conf "$HOME/.ssh/dotfiles-confirm.conf" || return
  # shellcheck disable=SC2174
  mkdir -p -m 700 "$HOME/.ssh/config.d"
}

# In the VM: config.d alone. The key stays on the host, which asks.
ssh_vm_config() {
  ssh_includes "$ssh_config_d" || return
  # shellcheck disable=SC2174
  mkdir -p -m 700 "$HOME/.ssh/config.d"
}

# ssh_agent_alive SOCKET. ssh-add exits 1 for an empty agent, 2 for none at all.
ssh_agent_alive() {
  ssh_status=0
  SSH_AUTH_SOCK=$1 ssh-add -l >/dev/null 2>&1 || ssh_status=$?
  [ "$ssh_status" -le 1 ]
}
