# User configuration shared by the base profiles.
# shellcheck shell=sh

base_configs() {
  log "Linking configs"

  retire_link .vimrc experiments/vim/vimrc || return
  for f in .gitconfig .gitignore_global .vimrc; do
    link "$f" "$HOME/$f" || return
  done
  if [ "$platform" = macos ]; then
    link .zprofile "$HOME/.zprofile" && link .zshrc "$HOME/.zshrc"
    return
  fi

  for f in .profile .tmux.conf .bash_profile .bashrc; do
    link "$f" "$HOME/$f" || return
  done
  retire_link .zprofile .zprofile || return
  retire_link .zshrc .zshrc || return
  retire_link .config/maki config/maki || return

  retire_link .config/htop config/htop || return
  retire_link .config/nvim config/nvim || return
  link config/ctags "$HOME/.config/ctags" || return

  if [ -x /usr/bin/fdfind ]; then link /usr/bin/fdfind "$HOME/.local/bin/fd" || return; fi
}
