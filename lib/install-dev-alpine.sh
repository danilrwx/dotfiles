# Development packages and command-line tools in the Alpine guest.
# shellcheck shell=sh

alpine_dev_packages() {
  put /etc/apk/repositories.d/dotfiles-dev.list 644 dev/etc/apk/repositories.d/dotfiles-dev.list || return
  alpine_base build-base linux-headers bash-completion \
    go kubectl helm k9s sops crane github-cli glab go-task yq-go gopls delve golangci-lint \
    clang22 clang-extra-tools ctags nodejs npm shellcheck scdoc meson samurai bison flex vala \
    valgrind bear tokei git-filter-repo pkgconf gobject-introspection py3-pillow glslang \
    procps-ng bubblewrap libgcc libstdc++ ripgrep \
    'ginkgo~2.28.1' go-tools@edgetesting helm-ls@edgetesting
}

alpine_private() {
  if ! ssh-add -l >/dev/null 2>&1 &&
    ! find "$HOME/.ssh" -maxdepth 1 -type f -name 'id_*' ! -name '*.pub' 2>/dev/null | grep -q .; then
    log 'No loaded SSH agent keys or private key files. Could not initialize the private submodule.'
    return 1
  fi

  case $(git remote get-url origin 2>/dev/null) in
    https://github.com/danilrwx/dotfiles|https://github.com/danilrwx/dotfiles.git)
      git remote set-url origin git@github.com:danilrwx/dotfiles.git || return ;;
  esac
  git submodule update --init --recursive --merge || return
  if ! git -C private symbolic-ref -q HEAD >/dev/null; then
    git -C private checkout -q master || return
  fi
}

alpine_rtk() (
  rtk_bin=$HOME/.local/bin/rtk
  rtk_version=1.2.1
  if [ "$("$rtk_bin" --version 2>/dev/null)" = "rtk $rtk_version" ] &&
    "$rtk_bin" gain >/dev/null; then exit 0; fi

  case $(uname -m) in
    aarch64) rtk_arch=aarch64; rtk_sha=cae1a911eda9e898dbb90039436e9d53922b20afb1e3e4ae341f749eb62b7781 ;;
    x86_64) rtk_arch=x86_64; rtk_sha=75f64525711be935657a6b228d929c24bd9d1ab7d640ea374a8b913e5b5bac05 ;;
    *) exit 1 ;;
  esac
  rtk_tmp=$(mktemp -d "$HOME/.local/bin/.rtk.XXXXXXXX") || exit 1
  trap 'rm -rf "$rtk_tmp"' 0
  rtk_asset=rtk-$rtk_arch-unknown-linux-musl.tar.gz
  fetch "https://github.com/rtk-ai/rtk/releases/download/v$rtk_version/$rtk_asset" \
    "$rtk_tmp/$rtk_asset" "$rtk_sha" &&
    unpack "$rtk_tmp/$rtk_asset" "$rtk_tmp/x" &&
    [ "$("$rtk_tmp/x/rtk" --version)" = "rtk $rtk_version" ] &&
    "$rtk_tmp/x/rtk" gain >/dev/null &&
    mv -f "$rtk_tmp/x/rtk" "$rtk_bin"
)

alpine_claude() (
  claude_version=2.1.332
  claude_bin=$HOME/.local/bin/claude
  case $("$claude_bin" --version 2>/dev/null) in "$claude_version "*) exit 0 ;; esac
  case $(uname -m) in
    aarch64) claude_arch=arm64; claude_sha=122dd3751257a9e769d8c08b19d16e45f3e86c43a09e18d7182fc01c81143246 ;;
    x86_64) claude_arch=x64; claude_sha=81f466623d672aed9504ad29b8bb2f240b24f3cc05c255054649250720a1900f ;;
    *) exit 1 ;;
  esac
  claude_tmp=$(mktemp "$HOME/.local/bin/.claude.XXXXXXXX") || exit 1
  trap 'rm -f "$claude_tmp"' 0
  fetch "https://downloads.claude.ai/claude-code-releases/$claude_version/linux-$claude_arch-musl/claude" \
    "$claude_tmp" "$claude_sha" && chmod 755 "$claude_tmp" || exit 1
  case $("$claude_tmp" --version) in "$claude_version "*) mv -f "$claude_tmp" "$claude_bin" ;; *) exit 1 ;; esac
)

alpine_agent_config() {
  agent=$1
  agent_file=$2
  agent_source=/dev/null
  if [ -e "$agent_file" ] || [ -L "$agent_file" ]; then agent_source=$agent_file; fi
  mkdir -p "${agent_file%/*}" || return
  agent_tmp=$(mktemp "$agent_file.XXXXXXXX") || return
  agent_hook=$(jq -nr --arg path "$HOME/.local/bin/rtk" '$path | @sh') || return
  if jq -es --arg agent "$agent" --arg cmd "$agent_hook hook $agent" '
    if length == 1 then .[0] elif length == 0 then {} else error("expected one JSON object") end
    | if type != "object" then error("expected a JSON object") else . end
    | if $agent == "claude" then .env.USE_BUILTIN_RIPGREP = "0" else . end
    | .hooks.PreToolUse |= (. // [] | if any(.[];
        .matcher == "Bash" and any(.hooks[]?; .command == $cmd or .command == ("rtk hook " + $agent)))
      then . else . + [{"matcher":"Bash","hooks":[{"type":"command","command":$cmd}]}] end)
  ' "$agent_source" > "$agent_tmp"; then
    if cmp -s "$agent_tmp" "$agent_file"; then rm -f "$agent_tmp"; return 0; fi
    if { [ "$agent_source" = /dev/null ] || backup "$agent_file"; } && mv "$agent_tmp" "$agent_file"; then return 0; fi
  fi
  rm -f "$agent_tmp"
  return 1
}

alpine_d8() (
  d8_bin=$HOME/.local/bin/d8
  d8_version=v0.34.9
  if "$d8_bin" --version >/dev/null 2>&1; then exit 0; fi
  case $(uname -m) in
    x86_64)
      d8_tmp=$(mktemp -d "$HOME/.local/bin/.d8.XXXXXXXX") || exit 1
      trap 'rm -rf "$d8_tmp"' 0
      fetch "https://raw.githubusercontent.com/deckhouse/deckhouse-cli/$d8_version/tools/install.sh" \
        "$d8_tmp/install.sh" 56f9e3d8798756d77c8ef24e68cc9a73a6f6376550c7ea47f7fcba646d82653d &&
        VERSION=$d8_version INSTALL_DIR=$d8_tmp UNATTENDED=yes sh "$d8_tmp/install.sh" &&
        "$d8_tmp/d8" --version && mv -f "$d8_tmp/d8" "$d8_bin" ;;
    aarch64)
      log 'd8: Deckhouse publishes no Linux arm64 binary for this release, and its source requires private modules.'
      exit 0 ;;
    *) exit 1 ;;
  esac
)

alpine_dev() {
  mkdir -p "$HOME/.local/bin" "$HOME/go/bin" "$HOME/.local/share/completions" || return
  link dev/config/k9s "$HOME/.config/k9s" || return
  dev_status=0

  log 'Installing Go tools unavailable from apk'
  GOTOOLCHAIN=local GOBIN=$HOME/go/bin go install github.com/matryer/moq@latest || dev_status=1
  GOTOOLCHAIN=local GOBIN=$HOME/go/bin go install mvdan.cc/gofumpt@latest || dev_status=1
  (cd dev/godef && GOWORK=off GOTOOLCHAIN=local go build -mod=readonly -o "$HOME/go/bin/godef" github.com/rogpeppe/godef) || dev_status=1
  fzf --bash > "$HOME/.local/share/completions/fzf.bash" || dev_status=1
  kubectl completion bash > "$HOME/.local/share/completions/kubectl.bash" || dev_status=1

  if [ "$("$HOME/.local/bin/codex" --version 2>/dev/null)" != 'codex-cli 0.172.0' ]; then
    npm install --global --prefix "$HOME/.local" @openai/codex@0.172.0 &&
      "$HOME/.local/bin/codex" --version || dev_status=1
  fi
  alpine_claude || dev_status=1
  if alpine_rtk; then
    alpine_agent_config claude "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" || dev_status=1
    alpine_agent_config codex "${CODEX_HOME:-$HOME/.codex}/hooks.json" || dev_status=1
  else
    log 'Could not install RTK.'
    dev_status=1
  fi
  alpine_d8 || dev_status=1
  return "$dev_status"
}
