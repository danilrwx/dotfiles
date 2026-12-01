# Helpers shared by every installer in lib/. POSIX sh has no local variables, so each
# function prefixes its own with its name.
# shellcheck shell=sh

# Where this run archives the files it replaces; backup() creates it on first use.
BACKUP_DIR=

log() { printf '\033[0;31m%s\033[0m\n' "$*"; }

# fetch URL FILE CHECKSUM: download URL to FILE and keep it only when its SHA-256 matches
# CHECKSUM (SHA-1 for a checksum written as sha1:...). Without a checksum nothing is downloaded.
fetch() {
  fetch_url=$1
  fetch_file=$2
  fetch_want=$3
  fetch_bits=256
  case "$fetch_want" in sha1:*) fetch_bits=1; fetch_want=${fetch_want#sha1:} ;; esac
  fetch_want=$(printf '%s' "$fetch_want" | tr -d '[:space:]')
  if [ -z "$fetch_want" ]; then
    log "$fetch_url: no checksum to verify it against, not downloaded"
    return 1
  fi

  if ! curl -fsSL -o "$fetch_file" --retry 3 --retry-delay 2 "$fetch_url"; then
    log "$fetch_url: download failed"
    rm -f "$fetch_file"
    return 1
  fi

  # Linux has sha256sum and sha1sum; macOS has shasum.
  if command -v "sha${fetch_bits}sum" >/dev/null; then
    fetch_sum=$("sha${fetch_bits}sum" "$fetch_file" | awk '{print $1}')
  else
    fetch_sum=$(shasum -a "$fetch_bits" "$fetch_file" | awk '{print $1}')
  fi
  if [ "$fetch_sum" = "$fetch_want" ]; then return 0; fi

  log "$fetch_url: sha$fetch_bits is $fetch_sum, want $fetch_want"
  rm -f "$fetch_file"
  return 1
}

# unpack ARCHIVE DIRECTORY: extract a tar.gz, tar.xz or zip into DIRECTORY. An archive with
# absolute paths or ".." in its names could write outside DIRECTORY and is refused.
unpack() {
  unpack_archive=$1
  unpack_dir=$2

  case "$unpack_archive" in
    *.tar.gz|*.tgz) unpack_names=$(tar -tzf "$unpack_archive") ;;
    *.tar.xz) unpack_names=$(tar -tJf "$unpack_archive") ;;
    *.zip) unpack_names=$(unzip -Z1 "$unpack_archive") ;;
    *) log "$unpack_archive: not a tar.gz, tar.xz or zip"; return 1 ;;
  esac || return
  if unpack_bad=$(printf '%s\n' "$unpack_names" | grep -E '^/|(^|/)\.\.(/|$)'); then
    log "$unpack_archive: $unpack_bad"
    return 1
  fi

  case "$unpack_archive" in
    *.zip) unzip -q "$unpack_archive" -d "$unpack_dir" ;;
    *.tar.xz) mkdir -p "$unpack_dir" && tar -xJf "$unpack_archive" -C "$unpack_dir" ;;
    *) mkdir -p "$unpack_dir" && tar -xzf "$unpack_archive" -C "$unpack_dir" ;;
  esac
}

# present PATH: something is at PATH, a symlink to a missing target included.
present() { [ -e "$1" ] || [ -L "$1" ]; }

# backup PATH [root]: move PATH into this run's archive, under its full original path, so
# nothing the installer replaces is lost. With "root", for system files, PATH is copied
# as root and stays in place.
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

  # A path archived twice in one run gets a numbered name.
  while present "$backup_dst"; do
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

# backup_existing PATH: archive whatever is at PATH; nothing to do when PATH is free.
backup_existing() {
  if present "$1"; then backup "$1"; fi
}

# same_file NEW CURRENT: CURRENT is a file of its own, not a symlink, with NEW's contents.
same_file() { [ ! -L "$2" ] && cmp -s "$1" "$2"; }

# replace_file NEW PATH: move NEW to PATH, archiving what was there. NEW does not outlive
# a failure.
replace_file() {
  if backup_existing "$2" && mv "$1" "$2"; then return 0; fi
  rm -f "$1"
  return 1
}

# update_file NEW PATH: replace_file, unless PATH already has NEW's contents; NEW is
# consumed either way. For files generated into a temporary file first.
update_file() {
  if same_file "$1" "$2"; then
    rm -f "$1"
  else
    replace_file "$1" "$2"
  fi
}

# link SOURCE DESTINATION: make DESTINATION a symlink to SOURCE, a path in this repository
# unless absolute. Whatever was at DESTINATION is archived first, and so is a
# DESTINATION.bak left by older versions of this installer.
link() {
  link_src=$1
  link_dst=$2
  case "$link_src" in /*) ;; *) link_src=$HOME/dotfiles/$link_src ;; esac
  [ -e "$link_src" ] || { log "Missing config source: $link_src"; return 1; }

  backup_existing "$link_dst.bak" || return
  if links_to "$link_dst" "$link_src"; then return 0; fi

  mkdir -p "$(dirname "$link_dst")" || return
  backup_existing "$link_dst" || return
  # -h and -T replace DESTINATION itself rather than follow it when it is a directory.
  case ${platform:-} in
    openbsd|macos) ln -sh -- "$link_src" "$link_dst" ;;
    *) ln -sT -- "$link_src" "$link_dst" ;;
  esac
}

# links_to LINK TARGET: LINK is a symlink to TARGET, directly or through other links.
links_to() {
  [ -L "$1" ] || return 1
  if [ "$(readlink "$1")" = "$2" ]; then return 0; fi
  links_to_end=$(readlink -f "$1" 2>/dev/null) || return 1
  [ -n "$links_to_end" ] && [ "$links_to_end" = "$(readlink -f "$2" 2>/dev/null)" ]
}

# put PATH [MODE] [SOURCE]: install a system file as root, by default from the same path
# under etc/ in this repository. The file it replaces is copied to the archive.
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

# systemctl --user needs the user's runtime directory; a shell without a session has none.
user_systemctl() {
  [ -n "${XDG_RUNTIME_DIR:-}" ] || return

  systemctl --user "$@"
}

# Archives of earlier installer versions move into the current run's archive.
migrate_backups() {
  for old_archive in "${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/retired" "$HOME/.local/state/dotfiles-x11"; do
    backup_existing "$old_archive" || return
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
