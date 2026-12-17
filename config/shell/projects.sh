# shellcheck shell=bash
# Sourced by the interactive Bash and Zsh configs.

# Return to the current worktree root from a subdirectory, or run the picker.
_dotfiles_worktree_root_or() {
  local root origin
  if root=$(git rev-parse --show-toplevel 2>/dev/null) && ! [ . -ef "$root" ]; then
    origin=$(pwd -P) || return
    cd -- "$root" || return
    "$HOME/dotfiles/lib/ide-remember" directory "$root" "$origin" || :
  else
    "$@"
  fi
}

# The executable handles picking, opening and creating worktrees.
wt() {
  if [ "$#" -eq 0 ]; then
    _dotfiles_worktree_root_or command wt
  else
    command wt "$@"
  fi
}

_dotfiles_pick_directory() {
  local target root
  {
    IFS= read -r -d '' target && IFS= read -r -d '' root
  } < <("$HOME/dotfiles/lib/ide-directory") || return
  cd -- "$target" || return
  "$HOME/dotfiles/lib/ide-remember" directory "$root" "$target" || :
}

# Return to the worktree root, or pick a directory from there.
z() {
  if [ "$#" -ne 0 ]; then
    printf 'Usage: z\n' >&2
    return 2
  fi
  _dotfiles_worktree_root_or _dotfiles_pick_directory
}
