# shellcheck shell=bash
# Bash Readline widgets. Selecting a history entry or path only edits the line.

_dotfiles_history_widget() {
  local event entry index command query
  local -a events=() labels=()
  # fc keeps multiline commands intact. Keep event numbers separate from
  # their display text and retrieve the selected command with fc -ln.
  while IFS= read -r -d '' event && IFS= read -r -d '' entry; do
    events+=("$event")
    if [[ $entry == *[[:cntrl:]]* ]]; then
      printf -v entry '%q' "$entry"
    fi
    labels+=("$entry")
  done < <(
    builtin fc -lr -2147483648 2>/dev/null | awk '
      function emit() {
        if (event && !seen[entry]++) printf "%s%c%s%c", event, 0, entry, 0
      }
      /^[0-9]+\t[ *]/ {
        emit()
        event = $1
        entry = $0
        sub(/^[0-9]+\t[ *]/, "", entry)
        next
      }
      { entry = entry "\n" $0 }
      END { emit() }
    '
  )
  [[ ${#events[@]} -gt 0 ]] || return
  query=${READLINE_LINE//$'\n'/ }
  index=$(printf '%s\n' "${labels[@]}" | pick history "$query") || return
  [[ $index =~ ^[1-9][0-9]{0,8}$ ]] && ((index <= ${#events[@]})) || return
  event=${events[index-1]}
  command=$(builtin fc -ln "$event" "$event") || return
  READLINE_LINE=${command:2}
  READLINE_POINT=0x7fffffff
}

_dotfiles_path_widget() {
  local path quoted
  IFS= read -r -d '' path < <(
    # shellcheck source=lib/ide.sh
    . "$HOME/dotfiles/lib/ide.sh"
    scope
    scratch
    cwd=$(pwd -P) || exit
    prune=(-name .git)
    if [[ . -ef $HOME ]]; then
      # These caches can dwarf the actual files under HOME. Starting the
      # picker inside a cache still searches that directory normally.
      prune+=(-o -path './.cache' -o -path './.local/share/containers'
              -o -path './go/pkg/mod' -o -path './go/pkg/sumdb')
    fi
    if [[ $OSTYPE == linux* ]]; then
      # Use directory entry types in find and follow symlinks only to test
      # their targets. Keep the symlink paths in the menu.
      paths=(-xtype f -o -xtype d)
      output=(-printf '%P\0')
    else
      paths=(-type f -o -type d -o -type l)
      output=(-print0)
    fi
    find . \( "${prune[@]}" \) -prune -o ! -name . \( "${paths[@]}" \) "${output[@]}" \
      > "$tmp/paths" 2> "$tmp/find-errors"
    if [[ ! -s $tmp/paths ]]; then
      cat "$tmp/find-errors" >&2
      exit 1
    fi
    if [[ $OSTYPE == linux* ]]; then
      mapfile -d '' -t labels < "$tmp/paths"
      items=("${labels[@]/#/${cwd%/}/}")
    else
      items=() labels=()
      while IFS= read -r -d '' entry; do
        [[ -f $entry || -d $entry ]] || continue
        items+=("${cwd%/}/${entry#./}")
        labels+=("${entry#./}")
      done < "$tmp/paths"
    fi
    choose file "$root" path || exit
    entry=${labels[selected]}
    [[ $entry != -* ]] || entry=./$entry
    printf '%s\0' "$entry"
  ) || return
  printf -v quoted '%q ' "$path"
  READLINE_LINE=${READLINE_LINE:0:READLINE_POINT}$quoted${READLINE_LINE:READLINE_POINT}
  READLINE_POINT=$((READLINE_POINT + ${#quoted}))
}

_dotfiles_directory_widget() {
  _dotfiles_pick_directory || :
  _dotfiles_saved_line=$READLINE_LINE
  _dotfiles_saved_point=$READLINE_POINT
  READLINE_LINE=
  READLINE_POINT=0
}

_dotfiles_restore_line() {
  [[ -v _dotfiles_saved_line ]] || return
  READLINE_LINE=$_dotfiles_saved_line
  READLINE_POINT=$_dotfiles_saved_point
  unset _dotfiles_saved_line _dotfiles_saved_point
}

# The interactive Bash config uses the emacs keymap.
bind -m emacs-standard -x '"\C-r": _dotfiles_history_widget'
bind -m emacs-standard -x '"\C-t": _dotfiles_path_widget'
# Submit a blank line so Bash expands the prompt for the new directory, then
# restore the command buffer. The CSI sequences are internal to this macro.
bind -m emacs-standard -x '"\e[9000~": _dotfiles_directory_widget'
bind -m emacs-standard -x '"\e[9001~": _dotfiles_restore_line'
bind -m emacs-standard '"\ec": "\e[9000~\C-m\e[9001~"'
