# shellcheck shell=bash
# Shared by the shell navigation commands. Menus display labels and return
# positions. Paths and line numbers stay in the caller's arrays.
ide_bin=$(cd -P -- "${BASH_SOURCE[0]%/*}/../bin" && pwd -P) || exit
# shellcheck source=lib/ide-input.sh
. "$ide_bin/../lib/ide-input.sh"

die() {
  printf '%s: %s\n' "${0##*/}" "$*" >&2
  exit 1
}

scope() {
  if root=$(git rev-parse --show-toplevel 2>/dev/null); then
    in_git=1
    root=$(cd -P -- "$root" && pwd -P) || exit
  else
    in_git=
    root=$(pwd -P) || exit
  fi
}

scratch() {
  tmp=$(mktemp -d "${TMPDIR:-/tmp}/dotfiles-ide.XXXXXXXX") || exit
  trap 'rm -rf -- "$tmp"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  trap 'exit 129' HUP
}

history_file=${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/ide-recent

remember() (
  local LC_ALL=C kind=$1 context item
  printf -v context '%q' "$2"
  printf -v item '%q' "$3"
  umask 077
  mkdir -p -- "${history_file%/*}" &&
    printf '%s\t%s\t%s\t%s\n' "$kind" "$context" "$item" "$(date +%s)" >> "$history_file"
)

menu_order() {
  local LC_ALL=C i context
  printf -v context '%q' "$2"
  {
    if [[ ${#priorities[@]} -eq 0 ]]; then
      printf '0\t%q\n' "${items[@]}"
    else
      for ((i=0; i<${#items[@]}; i++)); do
        printf '%s\t%q\n' "${priorities[i]:-0}" "${items[i]}"
      done
    fi
  } | IDE_RECENT_KIND=$1 IDE_RECENT_CONTEXT=$context awk -F '\t' '
    FILENAME != "-" {
      if ($1 == ENVIRON["IDE_RECENT_KIND"] && $2 == ENVIRON["IDE_RECENT_CONTEXT"])
        recent[$3] = NR
      next
    }
    { print $1, recent[$2] + 0, FNR - 1 }
  ' "$3" - | sort -k1,1n -k2,2nr -k3,3n
}

choose() {
  local kind=$1 context=$2 prompt=$3 history=/dev/null index label number
  local -a order=() display=()
  [[ ${#items[@]} -gt 0 ]] || return 1
  [[ ! -r $history_file ]] || history=$history_file
  if type mapfile >/dev/null 2>&1; then
    mapfile -t order < <(menu_order "$kind" "$context" "$history" | awk '{print $3}')
  else
    while read -r _ _ index; do
      order+=("$index")
    done < <(menu_order "$kind" "$context" "$history")
  fi
  for index in "${order[@]}"; do
    label=${labels[index]:-${items[index]}}
    # Keep control characters out of terminals and the line-based picker.
    if [[ $label == *[[:cntrl:]]* ]]; then
      printf -v label '%q' "$label"
    fi
    display+=("$label")
  done
  number=$(printf '%s\n' "${display[@]}" | pick "$prompt") || return 1
  [[ $number =~ ^[1-9][0-9]{0,8}$ ]] && ((number <= ${#order[@]})) || return 1
  selected=${order[number-1]}
}

# tmux expands formats in -c. For a shell command, quote each argument for
# the shell tmux uses. Paths, including literal semicolons, remain arguments.
tmux_cwd() {
  local dir=${1%/}
  printf '%s/\n' "${dir//#/##}"
}

shell_command() {
  local arg
  printf 'exec'
  for arg; do
    printf " '%s'" "${arg//\'/\'\\\'\'}"
  done
}

split_command() {
  local dir=$1
  shift
  if [[ $# -eq 0 ]]; then
    tmux split-window -t "$TMUX_PANE" -c "$(tmux_cwd "$dir")"
  else
    tmux split-window -t "$TMUX_PANE" -c "$(tmux_cwd "$dir")" "$(shell_command "$@")"
  fi
}
