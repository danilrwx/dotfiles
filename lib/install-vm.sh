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

install_scip_tags() (
  scip_tags_module=github.com/danilrwx/scip-tags
  scip_tags_version=v0.0.0-20261124002656-09dfaf9e76fa
  scip_bin=$HOME/.local/bin
  scip_plugin=$HOME/.vim/pack/dotfiles/start/scip-tags/plugin
  [ ! -x "$scip_bin/scip-tags" ] || [ ! -x "$scip_bin/scip-go" ] || [ ! -f "$scip_plugin/scip-tags.vim" ] || return 0
  mkdir -p "$scip_bin" "$scip_plugin" || return
  GOBIN="$scip_bin" go install "$scip_tags_module/cmd/scip-tags@$scip_tags_version" || return
  GOBIN="$scip_bin" go install github.com/scip-code/scip-go/cmd/scip-go@v0.2.10 || return
  scip_cache=$(go env GOMODCACHE) || return
  install -m 644 "$scip_cache/$scip_tags_module@$scip_tags_version/vim/scip-tags.vim" "$scip_plugin/scip-tags.vim"
)
