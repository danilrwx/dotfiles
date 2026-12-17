# Base packages, and doas on Debian.
# shellcheck shell=sh

debian_base() {
  admin apt-get update &&
    admin apt-get install -y --no-install-recommends git libcap2-bin wget zip unzip curl file \
      procps bash bash-completion tmux gnupg2 fzf jq openssh-client pass vim mutt
}

openbsd_base() {
  if [ "$(uname -m)" = armv7 ]; then
    # The DM250 kernel reports -beta, so pkg_add would use incompatible snapshots.
    admin env "PKG_PATH=https://cdn.openbsd.org/pub/OpenBSD/$(uname -r)/packages/arm/" pkg_add bash git vim-- fzy mutt-- curl iosevka mlterm neofetch
  else
    admin pkg_add bash git vim-- fzf mutt--
  fi
}

# debian_doas persist|nopass [vpn]: write /etc/doas.conf. persist asks for the password
# once per terminal; vpn (the desktop) also lets the menu run the OpenVPN units without
# one. nopass is for the VM, which vm/lima.yaml already gave this very file.
debian_doas() {
  doas_user=$(id -un) || return
  doas_tmp=$(mktemp) || return
  if ! {
    printf '# Written by ~/dotfiles/install (debian_doas).\n' &&
      printf 'permit %s %s\n' "$1" "$doas_user" &&
      { [ "${2:-}" != vpn ] || doas_openvpn_rules "$doas_user"; }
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

# doas matches arguments exactly, hence a start and a stop rule per profile.
doas_openvpn_rules() {
  for doas_ovpn in "${XDG_CONFIG_HOME:-$HOME/.config}"/dotfiles/vpn/openvpn/*.ovpn; do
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
