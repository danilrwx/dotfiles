# Base packages on the supported command-line platforms.
# shellcheck shell=sh

debian_base() {
  admin apt-get update &&
    admin apt-get install -y --no-install-recommends git libcap2-bin openssl wget zip unzip curl file \
      procps bash bash-completion tmux gnupg2 ugrep fzf jq fd-find openssh-client pass vim age
}

openbsd_base() {
  admin pkg_add bash git vim-- fzf
}

# debian_doas persist|nopass: /etc/doas.conf for this user, in place of sudo. persist, on the
# host, asks for the password once per terminal and adds the OpenVPN units of bin/vpn-openvpn,
# which the menu starts and stops without one; nopass, in the development VM, is what Lima's
# sudo already allows there.
debian_doas() {
  doas_user=$(id -un) || return
  doas_tmp=$(mktemp) || return
  if ! {
    printf '# Written by ~/dotfiles/install (debian_doas).\n' &&
      printf 'permit %s %s\n' "$1" "$doas_user" &&
      { [ "$1" = nopass ] || doas_openvpn_rules "$doas_user"; }
  } > "$doas_tmp" || ! doas -C "$doas_tmp"; then
    rm -f "$doas_tmp"
    log 'Could not write a valid doas.conf.'
    return 1
  fi
  doas_status=0
  put /etc/doas.conf 644 "$doas_tmp" || doas_status=$?
  rm -f "$doas_tmp"
  return "$doas_status"
}

# doas matches arguments exactly: one start and one stop rule per profile.
doas_openvpn_rules() {
  for doas_ovpn in private/config/openvpn/*.ovpn; do
    [ -f "$doas_ovpn" ] || continue
    doas_name=${doas_ovpn##*/}
    doas_name=${doas_name%.ovpn}
    case $doas_name in ''|*[!A-Za-z0-9_.-]*) continue ;; esac
    for doas_verb in start stop; do
      printf 'permit nopass %s cmd /usr/bin/systemctl args %s openvpn-client@%s.service\n' \
        "$1" "$doas_verb" "$doas_name" || return
    done
  done
}
