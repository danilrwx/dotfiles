# OpenSSH agent on Debian.
# shellcheck shell=sh

debian_host() {
  admin apt-get install -y --no-install-recommends dbus-user-session ssh-askpass-gnome || return
  ssh_confirm_config || return

  link config/systemd/ssh-agent-askpass.conf "$HOME/.config/systemd/user/ssh-agent.service.d/askpass.conf" || return
  link config/systemd/ssh-agent-socket.conf "$HOME/.config/systemd/user/ssh-agent.socket.d/dotfiles.conf" || return
  # shellcheck disable=SC2174 # only the last directory is private
  mkdir -p -m 700 "$HOME/.local/state/dotfiles/ssh-agent" || return

  user_systemctl daemon-reload || return
  debian_socket=$HOME/.local/state/dotfiles/ssh-agent/agent.sock
  if [ ! -S "$debian_socket" ]; then
    user_systemctl stop ssh-agent.service ssh-agent.socket || return
  fi
  user_systemctl enable --now ssh-agent.socket || return
  if ! ssh_agent_alive "$debian_socket"; then
    log "The SSH agent is unavailable at $debian_socket."
    return 1
  fi
  log 'Open a new login shell for the new agent. Load existing keys with ssh-add -c.'
}
