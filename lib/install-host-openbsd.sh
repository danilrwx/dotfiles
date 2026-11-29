# Confirm SSH agent operations in the OpenBSD Labwc session.
# shellcheck shell=sh

openbsd_host() {
  admin pkg_add zenity || return
  ssh_confirm_config || return
  log 'Reopen the Labwc session to start the agent. Load existing keys with ssh-add -c.'
}
