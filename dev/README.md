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
the binary. Version v0.34.9 runs on Alpine amd64. Upstream does not publish a
Linux arm64 binary for that release, and its source requires private modules.

## macOS

Run the Apple container system and build the guest with your Mac account
name and numeric IDs. The image comes with the temporary password
`change-me`. Change it inside the guest with `doas passwd "$(id -un)"`.

```sh
container system start
container build --tag dev --build-arg "USERNAME=$(id -un)" --build-arg "UID=$(id -u)" --build-arg "GID=$(id -g)" dev/image
container machine create -n dev --no-boot --home-mount none dev
container machine set -n dev home-mount=none
container machine run -n dev
```

Start the machine from a terminal with `SSH_AUTH_SOCK` pointing to your
confirmation-enabled agent. Restart the machine when the agent's socket path
changes. The agent socket is forwarded by Apple container. The guest has its
own home and uses OpenRC without a getty or SSH server. For a login shell and
the password reminder, run `container machine run -n dev bash -l`.

## Debian

```sh
./install --host
ssh-add -c
./dev/podman build
./dev/podman create
./dev/podman enter
```

Use a new login shell for `ssh-add` after setting up the host agent. The
rootless container uses the named `dev-home` volume and a read-only mount of
the agent's dedicated socket directory. The host directory stays in place
across logouts, so replacing the socket does not leave the guest bound to an
old socket inode. `./dev/podman rebuild` rebuilds the image and replaces the
container. `./dev/podman rm` removes the container. Both keep `dev-home`.

## OpenBSD vmd plan

Run `./install --host` for the host agent. The VM is planned for amd64, with
one vCPU and no shared directories. Convert the same image to a base disk
with d2vm, add a Linux kernel with `console=ttyS0`, and install sshd for SSH
access. Create per-machine qcow2 overlays with `vmctl create -b`.

```text
vm "dev" {
    owner danil
    memory 4G
    disk "/var/vmm/dev.qcow2"
    local interface
}
```

Add the guest address and `ForwardAgent yes` to the `Host dev` entry in
`~/.ssh/config` and enter with `ssh dev`. Private keys remain on OpenBSD.
