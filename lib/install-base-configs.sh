# User configuration shared by the base profiles.
# shellcheck shell=sh

base_configs() {
  log "Linking configs"

  retire_link .vimrc experiments/vim/vimrc || return
  for f in .gitconfig .gitignore_global .vimrc .tmux.conf; do
    link "$f" "$HOME/$f" || return
  done
  git_allowed_signers || return
  if [ "$platform" = macos ]; then
    link .zprofile "$HOME/.zprofile" && link .zshrc "$HOME/.zshrc" && kitty_configs
    return
  fi

  for f in .profile .bash_profile .bashrc; do
    link "$f" "$HOME/$f" || return
  done
  retire_link .zprofile .zprofile || return
  retire_link .zshrc .zshrc || return
  retire_link .config/maki config/maki || return

  retire_link .config/htop config/htop || return
  retire_link .config/nvim config/nvim || return
  link config/ctags "$HOME/.config/ctags" || return
  if [ -f /etc/dotfiles/dev-vm ]; then link config/k9s "$HOME/.config/k9s" || return; fi

  if [ -x /usr/bin/fdfind ]; then link /usr/bin/fdfind "$HOME/.local/bin/fd" || return; fi
}

git_allowed_signers() (
  signers=$HOME/.ssh/allowed_signers
  [ -d "$HOME/.ssh" ] || return 0
  if [ -e "$signers" ] || [ -L "$signers" ]; then return 0; fi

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

kitty_configs() {
  kitty_dir=${KITTY_CONFIG_DIRECTORY:-${XDG_CONFIG_HOME:-$HOME/.config}/kitty}
  if [ -L "$kitty_dir" ]; then backup "$kitty_dir" || return; fi
  mkdir -p "$kitty_dir" || return
  for kitty_theme in dark light; do
    case $kitty_theme in
      dark) kitty_palette=config/foot/pastel.ini ;;
      light) kitty_palette=config/themes/light/foot.ini ;;
    esac
    kitty_file=$kitty_dir/$kitty_theme-theme.auto.conf
    kitty_tmp=$(mktemp "$kitty_dir/.theme.XXXXXXXX") || return
    if ! awk -F '[= ]+' '
      /^\[/ { colors = ($0 == "[colors]") }
      !colors { next }
      $1 == "foreground" || $1 == "background" { print $1, "#" $2 }
      $1 == "cursor" { print "cursor", "#" $3; print "cursor_text_color", "#" $2 }
      $1 ~ /^selection-(background|foreground)$/ { sub(/-/, "_", $1); print $1, "#" $2 }
      $1 ~ /^regular[0-7]$/ { print "color" substr($1, 8), "#" $2 }
      $1 ~ /^bright[0-7]$/ { print "color" (8 + substr($1, 7)), "#" $2 }
    ' "$kitty_palette" > "$kitty_tmp"; then
      rm -f "$kitty_tmp"
      return 1
    fi
    if [ ! -L "$kitty_file" ] && cmp -s "$kitty_tmp" "$kitty_file"; then
      rm -f "$kitty_tmp"
      continue
    fi
    if [ -e "$kitty_file" ] || [ -L "$kitty_file" ]; then
      backup "$kitty_file" || { rm -f "$kitty_tmp"; return 1; }
    fi
    mv "$kitty_tmp" "$kitty_file" || { rm -f "$kitty_tmp"; return 1; }
  done
  link config/kitty/kitty.conf "$kitty_dir/kitty.conf"
}

# The private submodule over SSH, through a loaded or forwarded agent or a key file.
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
