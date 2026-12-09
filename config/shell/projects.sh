# shellcheck shell=bash
# Sourced by the interactive Bash and Zsh configs.

# A shell function can change the caller's directory. The executable handles
# picking, opening and creating worktrees.
wt() {
  local prefix root origin
  if [ "$#" -eq 0 ] && prefix=$(git rev-parse --show-prefix 2>/dev/null) && [ -n "$prefix" ]; then
    root=$(git rev-parse --show-toplevel) || return
    origin=$(pwd -P) || return
    cd -- "$root" || return
    "$HOME/dotfiles/lib/ide-remember" directory "$root" "$origin" || :
  else
    command wt "$@"
  fi
}

# Pick a directory and change to it in this shell.
z() {
  local target root
  if [ "$#" -ne 0 ]; then
    printf 'Usage: z\n' >&2
    return 2
  fi
  {
    IFS= read -r -d '' target && IFS= read -r -d '' root
  } < <("$HOME/dotfiles/lib/ide-directory") || return
  cd -- "$target" || return
  "$HOME/dotfiles/lib/ide-remember" directory "$root" "$target" || :
}
