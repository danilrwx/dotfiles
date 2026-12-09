# shellcheck shell=bash
list_worktrees() {
  local field path='' branch='' head='' unavailable=''
  local ref width=0 i padding
  common=$(git rev-parse --path-format=absolute --git-common-dir) || exit
  common=$(cd -P -- "$common" && pwd -P) || exit
  git worktree list --porcelain -z > "$tmp/worktrees" || exit
  main=''
  items=() labels=() branches=() priorities=() unavailable_branches=()
  while IFS= read -r -d '' field; do
    case $field in
      'worktree '*) path=${field#worktree }; main=${main:-$path} ;;
      'branch refs/heads/'*) branch=${field#branch refs/heads/} ;;
      'HEAD '*) head=${field#HEAD } ;;
      bare|prunable*) unavailable=1 ;;
      '')
        if [[ -z $unavailable && -d $path ]]; then
          path=$(cd -P -- "$path" && pwd -P) || exit
          items+=("$path")
          branches+=("$branch")
          if [[ -n $branch ]]; then
            priorities+=(0)
          else
            priorities+=(1)
          fi
          ref=${branch:-detached ${head:0:12}}
          labels+=("$ref")
          if (( ${#ref} > width )); then
            width=${#ref}
          fi
        elif [[ -n $branch ]]; then
          unavailable_branches+=("$branch")
        fi
        path='' branch='' head='' unavailable='' ;;
    esac
  done < "$tmp/worktrees"

  for ((i=0; i<${#labels[@]}; i++)); do
    ref=${labels[i]}
    printf -v padding '%*s' "$((width - ${#ref} + 2))" ''
    labels[i]=$ref$padding${items[i]}
  done
}
