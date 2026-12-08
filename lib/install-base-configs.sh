# Configs every machine gets: Git, Vim, tmux, the shell; Kitty on macOS; Firefox where it runs.
# shellcheck shell=sh

base_configs() {
  log "Linking configs"
  for f in .gitconfig .gitignore_global .vimrc .tmux.conf; do
    link "$f" "$HOME/$f" || return
  done
  git_allowed_signers || return
  ssh_known_github || return
  if [ "${platform:-}" = macos ]; then
    link .zprofile "$HOME/.zprofile" && link .zshrc "$HOME/.zshrc" && kitty_configs && firefox_configs
    return
  fi

  for f in .profile .bash_profile .bashrc; do
    link "$f" "$HOME/$f" || return
  done
  link config/mutt "$HOME/.config/mutt" || return
  htop_monochrome || return

  if [ -x /usr/bin/fdfind ]; then link /usr/bin/fdfind "$HOME/.local/bin/fd" || return; fi
}

# allowed_signers, so Git can verify our own signatures. Written once, then yours.
git_allowed_signers() (
  signers=$HOME/.ssh/allowed_signers
  [ -d "$HOME/.ssh" ] || return 0
  if present "$signers"; then return 0; fi

  signing_key=$(git config --file .gitconfig --path --get user.signingkey) || return
  [ -r "$signing_key" ] || return 0
  principal=$(git config --file .gitconfig --get user.email) || return
  ssh-keygen -l -f "$signing_key" >/dev/null || return
  signer=$(awk -v principal="$principal" 'NR == 1 && NF >= 2 { print principal, $1, $2 }' "$signing_key") || return
  [ -n "$signer" ] || return 1

  signers_tmp=$(mktemp "$HOME/.ssh/.allowed_signers.XXXXXXXX") || return
  trap 'rm -f "$signers_tmp"' 0
  printf '%s\n' "$signer" > "$signers_tmp" || return
  ln "$signers_tmp" "$signers" || [ -f "$signers" ]
)

# htop in its monochrome scheme: no colours of its own, like Vim's theme, so a terminal
# theme of any colours leaves its header and the selected row readable. htop rewrites
# its htoprc, so the file stays htop's and only this one setting is put in it.
htop_monochrome() (
  htoprc=$HOME/.config/htop/htoprc
  if [ ! -e "$htoprc" ]; then
    mkdir -p "${htoprc%/*}" || return
    printf 'config_reader_min_version=3\ncolor_scheme=1\n' > "$htoprc"
    return
  fi
  grep -qx 'color_scheme=1' "$htoprc" && return 0
  htoprc_tmp=$(mktemp "$htoprc.XXXXXXXX") || return
  trap 'rm -f "$htoprc_tmp"' 0
  awk '/^color_scheme=/ { if (!done) print "color_scheme=1"; done = 1; next } { print }
    END { if (!done) print "color_scheme=1" }' "$htoprc" > "$htoprc_tmp" || return
  mv -f "$htoprc_tmp" "$htoprc"
)

# GitHub's host keys (api.github.com/meta): no fingerprint question on first use.
ssh_known_github() {
  known_hosts=$HOME/.ssh/known_hosts
  [ -d "$HOME/.ssh" ] || return 0
  while read -r known_key; do
    if ssh-keygen -F github.com -f "$known_hosts" 2>/dev/null | grep -qF " $known_key"; then continue; fi
    printf 'github.com %s\n' "$known_key" >> "$known_hosts" || return
  done <<'KEYS'
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl
ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTYAAAAIbmlzdHAyNTYAAABBBEmKSENjQEezOmxkZMy7opKgwFB9nkt5YRrYMjNuG5N87uRgg6CLrbo5wAdT/y6v0mKV0U2w0WZ2YB/++Tpockg=
ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQCj7ndNxQowgcQnjshcLrqPEiiphnt+VTTvDP6mHBL9j1aNUkY4Ue1gvwnGLVlOhGeYrnZaMgRK6+PKCUXaDbC7qtbW8gIkhL7aGCsOr/C56SJMy/BCZfxd1nWzAOxSDPgVsmerOBYfNqltV9/hWCqBywINIR+5dIg6JTJ72pcEpEjcYgXkE2YEFXV1JHnsKgbLWNlhScqb2UmyRkQyytRLtL+38TGxkxCflmO+5Z8CSSNY7GidjMIZ7Q4zMjA2n1nGrlTDkzwDCsw+wqFPGQA179cnfGWOWRVruj16z6XyvxvjJwbz0wQZ75XK5tKSb7FNyeIEs4TT4jk+S4dhPeAUC5y+bDYirYgM4GC7uEnztnZyaVWQ7B381AK4Qdrwt51ZqExKbQpTUNn+EjqoTwvqNj4kqx5QUCI0ThS/YkOxJCXmPUWZbhjpCg56i+2aB6CmK2JGhn57K5mj0MNdBXA4/WnwH6XoPWJzK5Nyu2zB3nAZp+S5hpQs+p1vN1/wsjk=
KEYS
}

# Kitty follows the system appearance; its themes come from palettes written as Foot's.
# Light is soft pastel (config/themes/light/pastel-light.ini), dark the same as Foot's.
kitty_configs() {
  kitty_dir=${KITTY_CONFIG_DIRECTORY:-${XDG_CONFIG_HOME:-$HOME/.config}/kitty}
  mkdir -p "$kitty_dir" || return

  kitty_theme config/foot/pastel.ini "$kitty_dir/dark-theme.auto.conf" &&
    kitty_theme config/themes/light/pastel-light.ini "$kitty_dir/light-theme.auto.conf" &&
    link config/kitty/kitty.conf "$kitty_dir/kitty.conf"
}

# kitty_theme PALETTE FILE: a Foot [colors] section as a Kitty theme.
kitty_theme() {
  kitty_tmp=$(mktemp "${2%/*}/.theme.XXXXXXXX") || return
  if ! awk -F '[= ]+' '
    /^\[/ { colors = ($0 == "[colors]") }
    !colors { next }
    $1 == "foreground" || $1 == "background" { print $1, "#" $2 }
    $1 == "cursor" { print "cursor", "#" $3; print "cursor_text_color", "#" $2 }
    $1 ~ /^selection-(background|foreground)$/ { sub(/-/, "_", $1); print $1, "#" $2 }
    $1 ~ /^regular[0-7]$/ { print "color" substr($1, 8), "#" $2 }
    $1 ~ /^bright[0-7]$/ { print "color" (8 + substr($1, 7)), "#" $2 }
  ' "$1" > "$kitty_tmp"; then
    rm -f "$kitty_tmp"
    return 1
  fi
  update_file "$kitty_tmp" "$2"
}

# The private submodule, over SSH: needs a key in the agent or on disk.
init_private() {
  if ! ssh-add -l >/dev/null 2>&1 &&
    ! find "$HOME/.ssh" -maxdepth 1 -type f -name 'id_*' ! -name '*.pub' 2>/dev/null | grep -q .; then
    log 'No loaded SSH agent keys or private key files. Could not initialize the private submodule.'
    return 1
  fi

  git submodule update --init --recursive --merge || return
  if ! git -C private symbolic-ref -q HEAD >/dev/null; then
    git -C private checkout -q master || return
  fi
}

# The Firefox profiles that have been opened at least once.
firefox_profiles() {
  for firefox_profile in "$HOME"/.config/mozilla/firefox/* "$HOME"/.mozilla/firefox/* \
    "$HOME/Library/Application Support/Firefox/Profiles"/*; do
    [ ! -f "$firefox_profile/prefs.js" ] || printf '%s\n' "$firefox_profile"
  done
}

# Link our preferences and remove the former stylesheet links in every profile.
firefox_configs() {
  while IFS= read -r firefox_profile; do
    [ -n "$firefox_profile" ] || continue
    link config/firefox/user.js "$firefox_profile/user.js" || return
    for firefox_css in userChrome.css userContent.css; do
      firefox_stylesheet=$firefox_profile/chrome/$firefox_css
      if links_to "$firefox_stylesheet" "$HOME/dotfiles/config/firefox/chrome/$firefox_css"; then
        rm -f -- "$firefox_stylesheet" || return
      fi
    done
  done <<PROFILES
$(firefox_profiles)
PROFILES
}
