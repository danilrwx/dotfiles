# shellcheck shell=bash
list_directories() {
  local directory ignored
  local -a checkout=()
  if [[ -z $in_git && ${1-} == projects ]]; then
    (cd -- "$root" && find . -name .git -prune -o -type d \
      -exec test -e '{}/.git' \; -print0 -prune) > "$tmp/dirs" || return
  else
    # Prune nested checkouts. Outside Git, offer their roots to v new.
    [[ -n $in_git ]] || checkout=(-print0)
    (cd -- "$root" && find . -type d \( -name .git -prune -o \
      ! -name . -exec test -e '{}/.git' \; -prune "${checkout[@]}" -o -print0 \)) \
      > "$tmp/dirs" || return
  fi
  if [[ ${1-} == visible && -n $in_git ]]; then
    git -C "$root" check-ignore --no-index -z --stdin < "$tmp/dirs" > "$tmp/ignored"
    case $? in 0|1) ;; *) return 1 ;; esac
    # Both lists follow find's order.
    exec 3< "$tmp/ignored"
  else
    exec 3</dev/null
  fi
  IFS= read -r -d '' ignored <&3 || :
  items=() labels=()
  while IFS= read -r -d '' directory; do
    if [[ $directory == "$ignored" ]]; then
      IFS= read -r -d '' ignored <&3 || :
      continue
    fi
    if [[ $directory == . ]]; then
      items+=("$root")
    else
      items+=("${root%/}/${directory#./}")
    fi
    labels+=("$directory")
  done < "$tmp/dirs"
  exec 3<&-
}
