# shellcheck shell=bash
# Read a short reply from the terminal. Esc and Ctrl-D cancel without Enter.
read_reply() {
  local char
  reply=
  printf '%s' "$1" >&2
  while IFS= read -rsn 1 char; do
    case $char in
      '') printf '\n' >&2; return 0 ;;
      $'\e'|$'\004') break ;;
      $'\177'|$'\b')
        if [[ -n $reply ]]; then
          reply=${reply%?}
          printf '\b \b' >&2
        fi ;;
      [[:cntrl:]]) ;;
      *) reply+=$char; printf '%s' "$char" >&2 ;;
    esac
  done
  printf '\n' >&2
  return 1
}
