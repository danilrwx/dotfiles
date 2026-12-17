# Helpers for every installer. sh has no locals, so variables carry their function's name.
# shellcheck shell=sh

# This run's archive; backup creates it on first use.
BACKUP_DIR=

log() { printf '\033[0;31m%s\033[0m\n' "$*"; }

# fetch URL FILE SHA256: download, and keep the file only if the checksum matches.
# "sha1:..." for SHA-1. No checksum, no download.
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

  # Linux has sha256sum, OpenBSD sha256, macOS shasum.
  if command -v "sha${fetch_bits}sum" >/dev/null; then
    fetch_sum=$("sha${fetch_bits}sum" "$fetch_file" | awk '{print $1}')
  elif command -v "sha${fetch_bits}" >/dev/null; then
    fetch_sum=$("sha${fetch_bits}" -q "$fetch_file")
  else
    fetch_sum=$(shasum -a "$fetch_bits" "$fetch_file" | awk '{print $1}')
  fi
  if [ "$fetch_sum" = "$fetch_want" ]; then return 0; fi

  log "$fetch_url: sha$fetch_bits is $fetch_sum, want $fetch_want"
  rm -f "$fetch_file"
  return 1
}

# unpack ARCHIVE DIRECTORY: tar.gz, tar.xz or zip. Archives that would write outside
# DIRECTORY (absolute paths, "..") are refused.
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

# install_release_binary NAME URL SHA256 VERSION READ_VERSION: install an archive
# with NAME at its root into ~/.local/bin. READ_VERSION takes the binary's path.
install_release_binary() (
  release_bin_dir=$HOME/.local/bin
  mkdir -p "$release_bin_dir" || return
  release_tmp=$(mktemp -d "$release_bin_dir/.$1.XXXXXXXX") || return
  trap 'rm -rf "$release_tmp"' 0

  fetch "$2" "$release_tmp/release.tar.gz" "$3" &&
    unpack "$release_tmp/release.tar.gz" "$release_tmp/unpacked" &&
    [ "$("$5" "$release_tmp/unpacked/$1")" = "$4" ] || return

  # Rename on the same filesystem to replace the executable without writing over it.
  mv -f "$release_tmp/unpacked/$1" "$release_bin_dir/$1"
)

# Something is there, a dangling symlink included.
present() { [ -e "$1" ] || [ -L "$1" ]; }

# backup PATH [root]: move PATH into the archive, keeping its full path, so nothing is
# lost. "root" copies a system file instead and leaves it in place.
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

  # Archived twice in one run: number it.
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

# Archive whatever is there, if anything.
backup_existing() {
  if present "$1"; then backup "$1"; fi
}

# same_file NEW CURRENT: CURRENT is a real file with the same contents.
same_file() { [ ! -L "$2" ] && cmp -s "$1" "$2"; }

# replace_file NEW PATH: archive what was there, move NEW in. NEW never lingers.
replace_file() {
  if backup_existing "$2" && mv "$1" "$2"; then return 0; fi
  rm -f "$1"
  return 1
}

# update_file NEW PATH: replace_file, but only when the contents differ.
update_file() {
  if same_file "$1" "$2"; then
    rm -f "$1"
  else
    replace_file "$1" "$2"
  fi
}

# link SOURCE DESTINATION: symlink DESTINATION to SOURCE (a repository path unless
# absolute). What was there is archived.
link() {
  link_src=$1
  link_dst=$2
  case "$link_src" in /*) ;; *) link_src=$HOME/dotfiles/$link_src ;; esac
  [ -e "$link_src" ] || { log "Missing config source: $link_src"; return 1; }

  if links_to "$link_dst" "$link_src"; then return 0; fi

  mkdir -p "$(dirname "$link_dst")" || return
  backup_existing "$link_dst" || return
  # -h and -T: replace the destination itself, do not descend into a directory.
  case ${platform:-} in
    openbsd|macos) ln -sh -- "$link_src" "$link_dst" ;;
    *) ln -sT -- "$link_src" "$link_dst" ;;
  esac
}

# links_to LINK TARGET: directly or through other links.
links_to() {
  [ -L "$1" ] || return 1
  if [ "$(readlink "$1")" = "$2" ]; then return 0; fi
  links_to_end=$(readlink -f "$1" 2>/dev/null) || return 1
  [ -n "$links_to_end" ] && [ "$links_to_end" = "$(readlink -f "$2" 2>/dev/null)" ]
}

# put PATH [MODE] [SOURCE]: install a system file as root, by default from etc/ here.
# The old one is copied to the archive.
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

# No runtime directory, no user systemd.
user_systemctl() {
  [ -n "${XDG_RUNTIME_DIR:-}" ] || return

  systemctl --user "$@"
}

# Run as root: doas once it lets us in (debian_doas sets it up), sudo before that and on macOS.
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
