# The Debian development VM (vm/vm): Debian packages first, then pinned Go tools and the agents.
# shellcheck shell=sh

vm_guest() {
  if [ "$(id -u)" -eq 0 ]; then
    log 'Run ./install in the VM as your user.'
    return 1
  fi
  debian_base &&
    admin apt-get install -y --no-install-recommends \
      build-essential pkg-config golang-go delve ginkgo clang llvm linux-libc-dev \
      bpftool libbpf-dev libelf-dev zlib1g-dev \
      kubectl gh glab ripgrep shellcheck python3 nodejs npm bubblewrap foot-terminfo opendoas || return
  debian_doas nopass || return
  base_configs &&
    ssh_vm_config &&
    mkdir -p "$HOME/w" &&
    vm_go_tools &&
    install_scip_tags &&
    install_d8 &&
    vm_agents
}

# Go installs these into ~/go/bin. GOTOOLCHAIN=auto fetches the Go release a tool needs.
vm_go_tools() {
  while read -r vm_bin vm_tool; do
    if [ -x "$HOME/go/bin/$vm_bin" ] && go version -m "$HOME/go/bin/$vm_bin" |
      awk -v want="${vm_tool##*@}" '$1 == "mod" { found = $3 == want } END { exit !found }'; then
      continue
    fi
    log "Installing $vm_tool"
    GOFLAGS=-p=2 go install "$vm_tool" || return
  done <<'TOOLS'
gopls golang.org/x/tools/gopls@v0.24.0
gofumpt mvdan.cc/gofumpt@v0.12.0
golangci-lint github.com/golangci/golangci-lint/v2/cmd/golangci-lint@v2.15.0
crane github.com/google/go-containerregistry/cmd/crane@v0.22.1
task github.com/go-task/task/v3/cmd/task@v3.54.0
yq github.com/mikefarah/yq/v4@v4.54.3
helm helm.sh/helm/v3/cmd/helm@v3.22.1
k9s github.com/derailed/k9s@v0.51.0
TOOLS
}

# Claude Code and Codex from npm. Global packages live in ~/.local/opt/npm, so the agents
# can update themselves without root. Not ~/.local itself: ~/.local/bin/claude is where
# Claude Code's own installer puts it, and it would see two installations.
vm_agents() {
  vm_npm=$HOME/.local/opt/npm
  if [ "$(npm config get prefix)" != "$vm_npm" ]; then
    npm config set prefix "$vm_npm" || return
  fi
  for vm_agent in @anthropic-ai/claude-code @openai/codex; do
    [ ! -d "$vm_npm/lib/node_modules/$vm_agent" ] || continue
    npm install --global "$vm_agent" || return
  done
}

# scip_has BINARY VERSION: the Go program there was built from that version of its module.
scip_has() {
  [ -x "$1" ] && go version -m "$1" 2>/dev/null | awk -v want="$2" '$1 == "mod" { found = $3 == want } END { exit !found }'
}

install_scip_tags() (
  scip_tags_module=github.com/danilrwx/scip-tags
  scip_tags_version=v0.0.0-20261206052313-933e956f9880
  scip_go_version=v0.2.10
  scip_bin=$HOME/.local/bin
  scip_plugin=$HOME/.vim/pack/dotfiles/start/scip-tags/plugin
  # Left alone only at the versions named here: a newer pin reaches a VM that has an
  # older build, and the Vim plugin comes from the same version as the converter.
  if scip_has "$scip_bin/scip-tags" "$scip_tags_version" && scip_has "$scip_bin/scip-go" "$scip_go_version" &&
    cmp -s "$(go env GOMODCACHE)/$scip_tags_module@$scip_tags_version/vim/scip-tags.vim" "$scip_plugin/scip-tags.vim"; then
    return 0
  fi
  log "Installing scip-tags $scip_tags_version"
  mkdir -p "$scip_bin" "$scip_plugin" || return
  GOBIN="$scip_bin" go install "$scip_tags_module/cmd/scip-tags@$scip_tags_version" || return
  GOBIN="$scip_bin" go install "github.com/scip-code/scip-go/cmd/scip-go@$scip_go_version" || return
  scip_cache=$(go env GOMODCACHE) || return
  install -m 644 "$scip_cache/$scip_tags_module@$scip_tags_version/vim/scip-tags.vim" "$scip_plugin/scip-tags.vim"
)

# d8, the Deckhouse CLI, into ~/.local/bin. It is released for amd64 only; elsewhere it is
# built from the same tag. The build needs modules that are not public, so it works where
# the private part has set up access to them, and where it does not, d8 is left out and
# the rest goes on.
install_d8() (
  d8_version=v0.34.11
  d8_bin=$HOME/.local/bin/d8
  case $("$d8_bin" --version 2>/dev/null) in *"$d8_version"*) return 0 ;; esac
  log "Installing d8 $d8_version"
  mkdir -p "$HOME/.local/bin" || return
  d8_tmp=$(mktemp -d "$HOME/.local/bin/.d8.XXXXXXXX") || return
  trap 'rm -rf "$d8_tmp"' 0

  if [ "$(dpkg --print-architecture)" = amd64 ]; then
    fetch "https://github.com/deckhouse/deckhouse-cli/releases/download/$d8_version/d8-$d8_version-linux-amd64.tar.gz" \
      "$d8_tmp/d8.tar.gz" 6ab06a5c625288a15ce11983326f8ad328b6bd713dce29207f2bf5e92c834c9b &&
      unpack "$d8_tmp/d8.tar.gz" "$d8_tmp/d8" &&
      mv -f "$d8_tmp/d8/linux-amd64/bin/d8" "$d8_tmp/built" || return
  elif ! {
    git clone -q --depth 1 --branch "$d8_version" https://github.com/deckhouse/deckhouse-cli "$d8_tmp/src" &&
      (cd "$d8_tmp/src" && CGO_ENABLED=0 GOTOOLCHAIN=auto go build -o "$d8_tmp/built" \
        -ldflags "-s -w -X github.com/deckhouse/deckhouse-cli/internal/version.Version=$d8_version" \
        -tags 'clionly dfrunsecurity dfrunnetwork dfrunmount dfssh containers_image_openpgp' ./cmd/d8/)
  }; then
    log "d8 has no release for this architecture and did not build from source; left out."
    return 0
  fi

  case $("$d8_tmp/built" --version) in *"$d8_version"*) ;; *) return 1 ;; esac
  mv -f "$d8_tmp/built" "$d8_bin"
)
