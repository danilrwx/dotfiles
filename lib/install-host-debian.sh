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

# Type (gigatype.app): dictation in Russian, recognised on this machine. Its package
# lets whoever is logged in read the keyboards, for the push-to-talk key, and types
# through ydotool.
debian_type() (
  type_version=4.0.0
  if [ "$(dpkg --print-architecture)" != amd64 ]; then
    log 'Type has no build for this architecture, skipped.'
    return 0
  fi
  if [ "$(dpkg-query -W -f '${Version}' gigatype 2>/dev/null)" = "$type_version" ]; then return 0; fi

  log 'Installing Type'
  type_tmp=$(mktemp -d) || return
  trap 'rm -rf "$type_tmp"' 0
  # The file still says 3.1.1; the package inside is 4.0.0.
  fetch "https://obs.ru-moscow-1.hc.sbercloud.ru/d-ssdev-crowd/function_descriptions/gigatype-electron/prod/Type-3.1.1-linux-amd64.deb" "$type_tmp/gigatype.deb" \
    670eab86b14de6413c6845a844165ab7c3b8b82c7ad740932557261a962191c9 || return
  # apt reads the package as its own user.
  chmod 755 "$type_tmp" || return
  admin apt-get install -y --no-install-recommends "$type_tmp/gigatype.deb"
)
