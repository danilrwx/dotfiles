# shellcheck shell=bash
editor_args() {
  local spec=${VISUAL:-${EDITOR:-vi}} executable
  if executable=$(type -P -- "$spec"); then
    editor=("$executable")
  else
    read -r -a editor <<< "$spec"
    [[ ${#editor[@]} -gt 0 ]] && executable=$(type -P -- "${editor[0]}") ||
      die "editor unavailable: $spec"
  fi
  [[ $executable = /* ]] || executable=$PWD/$executable
  editor[0]=$executable
}

open_file() {
  local file=$1 line=$2 mode=$3
  shift 3
  "$ide_bin/../lib/ide-edit" "$file" "$line" "$root" "$mode" "$@"
}
