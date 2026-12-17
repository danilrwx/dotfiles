# shellcheck shell=bash
walk_directories() {
  local directory=$1 child
  if [[ $directory != . && -e $directory/.git ]]; then
    [[ -n $in_git ]] || printf '%s\0' "$directory"
    return
  fi
  [[ -z $in_git ]] || printf '%s\0' "$directory"
  for child in "$directory"/*/; do
    child=${child%/}
    [[ ${child##*/} == .git || -L $child ]] && continue
    walk_directories "$child"
  done
}

list_directories() {
  local directory
  (
    cd -- "$root" || exit
    if command -v python3 >/dev/null 2>&1; then
      exec python3 -IS "$ide_bin/../lib/ide-dirs.py" "$in_git"
    fi
    unset GLOBIGNORE
    set +f
    shopt -u failglob
    shopt -s dotglob nullglob
    walk_directories .
  ) > "$tmp/dirs" || return
  items=() labels=()
  while IFS= read -r -d '' directory; do
    if [[ $directory == . ]]; then
      items+=("$root")
    else
      items+=("${root%/}/${directory#./}")
    fi
    labels+=("$directory")
  done < "$tmp/dirs"
}
