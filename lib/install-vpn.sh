# VPN clients on the Debian host: mihomo (bin/vpn-vless) and OpenVPN (bin/vpn-openvpn).
# Only for the profiles the host has. They hold keys and passwords, so they are in no
# repository: vpn_profiles copies them out of the password store.
# shellcheck shell=sh

# Where the profiles are on the host: openvpn/NAME.ovpn with NAME.auth or NAME.pass
# beside it, and mihomo/servers.yaml.
vpn_dir=${XDG_CONFIG_HOME:-$HOME/.config}/dotfiles/vpn

# The directory is a copy of the store's vpn/ tree: vpn/openvpn/work.ovpn there is
# openvpn/work.ovpn here, and what the store no longer has is removed. Without gopass,
# without a store or without anything under vpn/ the directory is left as it is, for
# profiles put there by hand.
vpn_profiles() {
  vpn_gopass=$HOME/.local/bin/gopass
  [ -x "$vpn_gopass" ] || return 0
  # gopass says "not found" in words and still exits with 0.
  vpn_entries=$("$vpn_gopass" ls --flat vpn 2>/dev/null | grep '^vpn/[A-Za-z0-9_.-][A-Za-z0-9_./-]*$' | grep -v '\.\.') || return 0

  log 'Copying the VPN profiles out of the password store'
  for vpn_entry in $vpn_entries; do
    vpn_file=$vpn_dir/${vpn_entry#vpn/}
    (umask 077; mkdir -p "${vpn_file%/*}") || return
    vpn_new=$(mktemp "$vpn_file.XXXXXXXX") || return
    if ! "$vpn_gopass" show -n "$vpn_entry" > "$vpn_new" || [ ! -s "$vpn_new" ]; then
      rm -f "$vpn_new"
      log "The password store did not give $vpn_entry; the profiles here stay as they were."
      return 0
    fi
    if cmp -s "$vpn_new" "$vpn_file"; then rm -f "$vpn_new"; else mv -f "$vpn_new" "$vpn_file" || return; fi
  done
  # Only after every entry came: a store that could not be read removes nothing.
  find "$vpn_dir" -type f | while IFS= read -r vpn_file; do
    printf '%s\n' "$vpn_entries" | grep -qxF "vpn/${vpn_file#"$vpn_dir"/}" || rm -f "$vpn_file"
  done
}

debian_vpn() {
  if [ -f "$vpn_dir/mihomo/servers.yaml" ]; then vpn_vless || return; fi
  for vpn_ovpn in "$vpn_dir"/openvpn/*.ovpn; do
    [ -f "$vpn_ovpn" ] || continue
    vpn_openvpn
    return
  done
}

# mihomo, and yq to merge its config.
vpn_vless() {
  vpn_arch=$(dpkg --print-architecture) || return
  case $vpn_arch in
    amd64) vpn_mihomo_sha=8451100836c9eda194331c2babfad490b2faf30cebc1a04b0e76fd8ac2d35d10
           vpn_yq_sha=129534601871538efe0ba4c5e62a34fb1d5f469bcb975c4fddeb467d82974973 ;;
    arm64) vpn_mihomo_sha=9dd862e28b46ff7d775f169cceebc28deccaa0a9e804237d421cd2571e0caba0
           vpn_yq_sha=89f69310b61b68d1245065a1241d1fc843f7a36cd6103ffd77ad987613bd1b67 ;;
    *) log "mihomo: no pinned release for $vpn_arch"; return 1 ;;
  esac
  vpn_binary mihomo -v v1.19.32 "$vpn_mihomo_sha" \
    "https://github.com/MetaCubeX/mihomo/releases/download/v1.19.32/mihomo-linux-$vpn_arch-v1.19.32.gz" &&
    vpn_binary yq --version v4.54.3 "$vpn_yq_sha" \
      "https://github.com/mikefarah/yq/releases/download/v4.54.3/yq_linux_$vpn_arch" || return

  # TUN needs the capability, and a new binary loses it.
  if ! /usr/sbin/getcap "$HOME/.local/bin/mihomo" | grep -q cap_net_admin; then
    admin /usr/sbin/setcap cap_net_admin,cap_net_bind_service+ep "$HOME/.local/bin/mihomo" || return
  fi
  link config/systemd/mihomo.service "$HOME/.config/systemd/user/mihomo.service" &&
    user_systemctl daemon-reload
}

# vpn_binary NAME VERSION-FLAG VERSION SHA256 URL: a release binary into ~/.local/bin.
vpn_binary() {
  vpn_bin=$HOME/.local/bin/$1
  if "$vpn_bin" "$2" 2>/dev/null | grep -qwF -- "$3"; then return 0; fi
  log "Installing $1 $3"
  mkdir -p "$HOME/.local/bin" || return
  vpn_tmp=$(mktemp -d "$HOME/.local/bin/.$1.XXXXXXXX") || return
  if fetch "$5" "$vpn_tmp/download" "$4" &&
    case $5 in
      *.gz) gunzip -c "$vpn_tmp/download" > "$vpn_tmp/$1" ;;
      *) mv "$vpn_tmp/download" "$vpn_tmp/$1" ;;
    esac &&
    chmod 755 "$vpn_tmp/$1" && mv -f "$vpn_tmp/$1" "$vpn_bin"; then
    rm -rf "$vpn_tmp"
    return 0
  fi
  rm -rf "$vpn_tmp"
  return 1
}

# NAME.ovpn becomes /etc/openvpn/client/NAME.conf, with NAME.auth (login) or NAME.pass
# (key passphrase) beside it.
vpn_openvpn() {
  admin apt-get install -y --no-install-recommends openvpn openvpn-systemd-resolved || return
  for vpn_ovpn in "$vpn_dir"/openvpn/*.ovpn; do
    [ -f "$vpn_ovpn" ] || continue
    vpn_name=${vpn_ovpn##*/}
    vpn_name=${vpn_name%.ovpn}
    case $vpn_name in
      ''|*[!A-Za-z0-9_.-]*) log "OpenVPN: $vpn_ovpn skipped, its name needs letters, digits, . _ - only"; continue ;;
    esac
    vpn_conf=$(mktemp) || return
    if ! {
      grep -vE '^[[:space:]]*(auth-user-pass|askpass)([[:space:]]|$)' "$vpn_ovpn" || [ "$?" = 1 ]
    } > "$vpn_conf"; then rm -f "$vpn_conf"; return 1; fi
    for vpn_secret in auth:auth-user-pass pass:askpass; do
      vpn_file=$vpn_dir/openvpn/$vpn_name.${vpn_secret%%:*}
      [ -f "$vpn_file" ] || continue
      if ! admin install -D -m 600 "$vpn_file" "/etc/openvpn/client/${vpn_file##*/}"; then
        rm -f "$vpn_conf"
        return 1
      fi
      printf '%s /etc/openvpn/client/%s\n' "${vpn_secret#*:}" "${vpn_file##*/}" >> "$vpn_conf"
    done
    cat >> "$vpn_conf" <<'CONF'

# install: the server's DNS to systemd-resolved, for the names behind the tunnel
script-security 2
up /etc/openvpn/update-systemd-resolved
up-restart
down /etc/openvpn/update-systemd-resolved
down-pre
CONF
    if ! admin cmp -s "$vpn_conf" "/etc/openvpn/client/$vpn_name.conf"; then
      log "Installing the OpenVPN profile $vpn_name"
      admin install -D -m 600 "$vpn_conf" "/etc/openvpn/client/$vpn_name.conf" || { rm -f "$vpn_conf"; return 1; }
    fi
    rm -f "$vpn_conf"
  done
}
