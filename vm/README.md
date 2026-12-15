# Development VM

All development happens in a Debian 13 VM: the toolchains, Kubernetes tools,
Claude Code and Codex. The host keeps its default setup. The VM sees only
two things from the host: the exchange directory and the SSH agent.

```sh
./vm/vm setup   # create the VM, copy the dotfiles into it, run ./install there
box             # work in it: tmux session "work" in ~/w
./vm/vm start   # bring it up, when it is not
./vm/vm stop    # stop it; the disk stays
./vm/vm rm      # remove the VM and its disk, home included
```

The VM's life is this script's, not box's: box leads to a machine that runs and
does not start one. On macOS the VM is started by launchd, at login and when
`vm/vm start` asks for it (`./install` puts the agent there): a VM started from
a terminal window belongs to the window, and Terminal takes it along when the
window is closed. Its log is `~/Library/Logs/dotfiles-vm.log`.

## Getting in

[box](https://github.com/danilrwx/box) opens the session, and for its length
connects the VM to the host: what is copied in the VM lands on the host
clipboard, Ctrl+V in an agent pastes the image that is on it, and the files,
variables and secrets named below are in the VM. The target is described once,
on the host, in `~/.config/box/config.yaml`:

```yaml
targets:
  vm:
    type: lima
    dir: ~/w
    sync:                                   # kept the same in the VM
      - ~/.ssh/config.d/work.conf
    env:                                    # in the VM's shells while the session is open
      - name: EXAMPLE_API_KEY
        command: gopass show -o api/example
      - name: EXAMPLE_URL
        value: https://example.org
    secrets:                                # a file in the VM's memory, gone with the session
      - path: ~/.netrc
        command: gopass show -n work/netrc
```

The first `box` of the day asks for the password store's passphrase; see
[Secrets](../README.md#secrets). In the VM, `.bashrc` loads the variables
before each command and drops them once the session is gone. A program that
was already running keeps the copy it started with.

`./vm/vm work` and `./vm/vm shell` still open a session without box: the VM
then has no clipboard images, no variables and no secrets.

[Lima](https://lima-vm.io) runs the VM from [`lima.yaml`](lima.yaml): Debian's
cloud image with Debian's kernel, eight CPUs, 10 GiB of memory and a 100 GiB
disk. It uses Apple's Virtualization.framework on macOS and QEMU with KVM on
Linux. `./install` installs Lima from its release archive into
`~/.local/opt/lima`; on Debian it also installs QEMU and adds you to the `kvm`
group (log in again once). `vm/vm` is the same on every host; `vm/lima` is its
backend. OpenBSD has none: from there, use `ssh -A` into a VM on another
machine. Its forwarded agent and OSC 52 work the same way.

## Inside the VM

The VM is one more Debian machine with its own clone of the dotfiles in
`~/dotfiles`. The first `setup` copies the host checkout there, with its
history and uncommitted changes but without the private submodule. After that,
update it like any other host:

```sh
cd ~/dotfiles && git pull && ./install --configs
./install --private   # the private submodule, through the forwarded agent
```

`./install` in the VM installs the development packages from Debian (Go,
Clang, libbpf, kubectl, gh, glab and more), golangci-lint, helm and
the other Go tools at pinned versions with `go install`, and Claude Code and
Codex from npm. Update Debian, its kernel included, with `apt`. For a Go tool,
raise its version in [`lib/install-vm.sh`](../lib/install-vm.sh) and rerun
`./install`.

Keep repositories under `~/w`.

## Proxy

The VM has mihomo and the same [`vpn-vless`](../bin/vpn-vless) as the Debian
host. Only the servers are missing: they hold keys, so box brings them from the
password store for the length of a session. In the target on the host:

```yaml
    secrets:
      - path: ~/.config/dotfiles/vpn/mihomo/servers.yaml
        command: gopass show -n vpn/mihomo/servers.yaml
```

Then, in the VM:

```sh
vpn-vless on proxy       # programs started from the shells here go through it
vpn-vless profile        # the servers; vpn-vless profile NAME chooses one
vpn-vless mode rule      # Russia and the local networks direct; global: everything
vpn-vless status
vpn-vless off
```

A shell learns of the proxy before its next prompt, so in another pane press
Enter once. A program that is already running keeps what it started with:
start the agent after `on`. mihomo itself keeps running when the session ends,
with the keys in its memory, so that agents left working stay connected; it
cannot be started again until the next session brings the servers.

## SSH agent

The VM uses the host agent: Git signs commits and talks to GitHub with the key
on the host, which never enters the VM. The agent asks to confirm every use of
the key. It stays usable without manual steps:

- The host agent listens on `~/.local/state/dotfiles/ssh-agent/agent.sock`
  on macOS and Debian alike, so every shell, tmux and the VM find it, also
  after a restart.
- On the Mac, every new zsh and every `vm/vm` command run
  [`bin/ssh-agent-key`](../bin/ssh-agent-key): when the agent has no keys, it
  loads `~/.ssh/id_ed25519` with confirmation. The first time, `ssh-add` asks
  for the passphrase and keeps it in the Keychain.
- In the VM, each SSH login with a forwarded agent updates
  `~/.local/state/dotfiles/ssh-agent/forwarded.sock`, so existing tmux panes
  can use the new socket. When the connection that supplied the socket closes,
  a new SSH login with agent forwarding refreshes the link.

## SSH hosts

`./install` opens `~/.ssh/config` with `Include ~/.ssh/config.d/*.conf`, on the
host and in the VM. A list of hosts that a tool writes goes there as a file of
its own, and nothing else in the configuration changes. To have the same hosts
in the VM, list the file under `sync` in the box target
([Getting in](#getting-in)).

## Files and clipboard

`~/vm-exchange` on the host is `/mnt/exchange` in the VM.

- **Text into the VM:** paste in the terminal.
- **Text out of the VM:** yank in Vim, copy in tmux (mouse or `y`) or pipe
  to `clip`. It reaches the host clipboard through the terminal (OSC 52),
  when the host terminal allows it. Otherwise use the host terminal’s selection.
- **Screenshots and images into the VM:** a screenshot goes to the clipboard
  as usual: Cmd+Shift+4 (or 3, or 5) on the Mac, Print on bspwm. With the VM
  open through [`box`](https://github.com/danilrwx/box), applications that read
  images via `xclip` or `wl-paste` can paste from the host clipboard. In remote
  Codex, save the screenshot in `~/vm-exchange` on the host and pass its
  `/mnt/exchange/...` path in the VM.
