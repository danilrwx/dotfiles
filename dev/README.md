# Alpine development environment

Use Alpine 3.24 with its matching `main` and `community` repositories enabled.
Clone this repository into `~/dotfiles` in the guest and run:

```sh
cd ~/dotfiles
./install --dev
```

Go, Kubernetes tools, Node, compilers and language servers come from apk.
`go-tools` (goimports) and `helm-ls` (the `helm_ls` command) use the tagged
`edge/testing` repository. Ginkgo is pinned to the 2.28.1 series.

Moq and gofumpt use `go install`. The local module in `godef/` pins the export
data reader. RTK uses pinned musl release archives on both architectures.
Codex comes from its npm package, and Claude Code from its native musl release.
The installer registers the RTK Bash hooks and configures Claude to use the
packaged ripgrep. Review and trust the Codex hook in the agent when prompted.

`./install --dev --private` also initializes the private submodule, provided
`ssh-add -l` can see a loaded key or a key file is present. The private installer
is a separate step. Run the profile in a terminal so `doas` can prompt for apk.

On amd64, d8 uses the Deckhouse installer and is smoke-tested before replacing
the binary. Upstream does not publish Linux arm64 for the pinned d8 release,
and the current source build requires private modules.
