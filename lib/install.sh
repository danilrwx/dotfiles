# Shared POSIX sh helpers for the base and development installers.
# shellcheck shell=sh
BACKUP_DIR=
log() { printf '\033[0;31m%s\033[0m\n' "$*"; }

fetch() {
  fetch_url=$1
  fetch_file=$2
  fetch_want=$3
  fetch_alg=sha256sum

  case "$fetch_want" in sha1:*) fetch_alg=sha1sum; fetch_want=${fetch_want#sha1:} ;; esac
  fetch_want=$(printf '%s' "$fetch_want" | tr -d '[:space:]')
  [ -n "$fetch_want" ] || { log "$fetch_url: no checksum to verify it against, not downloaded"; return 1; }
  curl -fsSL -o "$fetch_file" --retry 3 --retry-delay 2 "$fetch_url" ||
    { log "$fetch_url: download failed"; rm -f "$fetch_file"; return 1; }
  if command -v "$fetch_alg" >/dev/null; then
    fetch_sum=$("$fetch_alg" "$fetch_file" | awk '{print $1}')
  else
    fetch_bits=${fetch_alg#sha}
    fetch_sum=$(shasum -a "${fetch_bits%sum}" "$fetch_file" | awk '{print $1}')
  fi
  [ "$fetch_sum" = "$fetch_want" ] && return 0

  log "$fetch_url: ${fetch_alg%sum} is $fetch_sum, want $fetch_want"
  rm -f "$fetch_file"
  return 1
}

unpack() {
  unpack_a=$1
  unpack_dir=$2

  case "$unpack_a" in
  *.tar.gz|*.tgz) unpack_bad=$(tar -tzf "$unpack_a" | grep -E '^/|(^|/)\.\.(/|$)') && { log "$unpack_a: $unpack_bad"; return 1; }
                  mkdir -p "$unpack_dir" && tar -xzf "$unpack_a" -C "$unpack_dir" ;;
  *.tar.xz)       unpack_bad=$(tar -tJf "$unpack_a" | grep -E '^/|(^|/)\.\.(/|$)') && { log "$unpack_a: $unpack_bad"; return 1; }
                  mkdir -p "$unpack_dir" && tar -xJf "$unpack_a" -C "$unpack_dir" ;;
  *.zip)          unpack_bad=$(unzip -Z1 "$unpack_a" | grep -E '^/|(^|/)\.\.(/|$)') && { log "$unpack_a: $unpack_bad"; return 1; }
                  unzip -q "$unpack_a" -d "$unpack_dir" ;;
  *)              log "$unpack_a: not a tar.gz, tar.xz or zip"; return 1 ;;
  esac
}

backup() {
  backup_src=$1
  backup_mode=${2:-move}
  backup_n=0

  if [ -z "$BACKUP_DIR" ]; then
    (umask 077; mkdir -p "${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/backups") || return
    BACKUP_DIR=$(mktemp -d "${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/backups/$(date +%Y%m%d-%H%M%S).XXXXXX") || return
  fi

  backup_base=$BACKUP_DIR/${backup_src#/}
  backup_dst=$backup_base

  while [ -e "$backup_dst" ] || [ -L "$backup_dst" ]; do
    backup_n=$((backup_n + 1))
    backup_dst=$backup_base.$backup_n
  done
  mkdir -p "$(dirname "$backup_dst")" || return

  if [ "$backup_mode" = root ]; then
    admin cp -pPR "$backup_src" "$backup_dst" || return
  else
    mv -- "$backup_src" "$backup_dst" || return
  fi

  log "Archived $backup_src to $backup_dst"
}

link() {
  link_src=$1
  link_dst=$2

  case "$link_src" in /*) ;; *) link_src=$HOME/dotfiles/$link_src ;; esac

  [ -e "$link_src" ] || { log "Missing config source: $link_src"; return 1; }

  if [ -e "$link_dst.bak" ] || [ -L "$link_dst.bak" ]; then backup "$link_dst.bak" || return; fi

  if [ -L "$link_dst" ]; then
    if [ "$(readlink "$link_dst")" = "$link_src" ]; then return 0; fi
    link_resolved=$(readlink -f "$link_dst" 2>/dev/null) || link_resolved=
    if [ -n "$link_resolved" ] &&
      [ "$link_resolved" = "$(readlink -f "$link_src" 2>/dev/null)" ]; then return 0; fi
  fi
  mkdir -p "$(dirname "$link_dst")" || return

  if [ -e "$link_dst" ] || [ -L "$link_dst" ]; then backup "$link_dst" || return; fi
  case ${platform:-} in
    openbsd|macos) ln -sh -- "$link_src" "$link_dst" ;;
    *) ln -sT -- "$link_src" "$link_dst" ;;
  esac
}

put() {
  put_src=${3:-etc/${1#/etc/}}
  put_dst=$1

  if [ -r "$put_dst" ] && [ ! -L "$put_dst" ] && cmp -s "$put_src" "$put_dst"; then return 0; fi
  if admin test -d "$put_dst"; then
    log "Expected a system file at $put_dst"
    return 1
  fi
  if admin test -e "$put_dst" || admin test -L "$put_dst"; then backup "$put_dst" root || return; fi
  admin mkdir -p "${put_dst%/*}" || return
  put_tmp=$(admin mktemp "$put_dst.XXXXXXXX") || return
  if admin install -m "${2:-644}" "$put_src" "$put_tmp" && admin mv -f "$put_tmp" "$put_dst"; then
    return 0
  fi
  admin rm -f "$put_tmp"
  return 1
}

user_systemctl() {
  [ -n "${XDG_RUNTIME_DIR:-}" ] || return

  systemctl --user "$@"
}

migrate_backups() {
  for old_archive in "${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/retired" "$HOME/.local/state/dotfiles-x11"; do
    if [ -e "$old_archive" ] || [ -L "$old_archive" ]; then backup "$old_archive" || return; fi
  done

  return 0
}

# doas where it is the system's or already set up for this user (debian_doas writes
# /etc/doas.conf on the first run, which sudo carries out); sudo on macOS.
admin() {
  if [ "$(id -u)" -eq 0 ]; then "$@"
  elif [ "${platform:-}" = macos ]; then sudo "$@"
  elif [ "${platform:-}" = debian ]; then
    if command -v doas >/dev/null && admin_doas; then doas "$@"; else sudo "$@"; fi
  elif command -v doas >/dev/null; then doas "$@"
  else sudo "$@"
  fi
}

admin_doas() {
  case $(doas -C /etc/doas.conf true 2>/dev/null) in permit*) return 0 ;; esac
  return 1
}
