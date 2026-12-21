# dotfiles

Hosts stay close to their defaults: macOS with its built-in desktop, Debian 13
(Trixie) with bspwm on Xorg for the browser and everyday tools, and a console setup for
OpenBSD. All development, agents included, happens in a
[Debian development VM](vm/README.md).

From a fresh machine:

1. On macOS, install the Command Line Tools for Git: `xcode-select --install`.
2. Put the SSH key in place: `~/.ssh/id_ed25519` (mode 600) and
   `~/.ssh/id_ed25519.pub`.
3. Install the dotfiles:

   ```sh
   git clone https://github.com/danilrwx/dotfiles ~/dotfiles
   cd ~/dotfiles
   ./install
   git remote set-url origin git@github.com:danilrwx/dotfiles.git
   ```

4. Open a new terminal (Kitty on macOS). It loads the key into the agent and
   asks for its passphrase once; macOS keeps it in the Keychain.
5. `./install --private` for the private submodule.
6. `./vm/vm setup` creates the VM. Name it in `~/.config/box/config.yaml`
   ([the VM's README](vm/README.md#getting-in) has the file) and enter with
   `box`. In the VM, sign in to the agents and CLIs (`claude`, `codex login`,
   `gh auth login`, `glab auth login`) and clone repositories into `~/w`.
7. Set up the [password store](#secrets) for the keys the VM needs.

`./install` detects your OS. It sets up bspwm and the SSH agent on Debian, and
the SSH agent, user preferences, Kitty and Lima on macOS. On OpenBSD
it installs Bash, Git, Vim, Mutt and fzf and links the user configs. On the
DM250 (OpenBSD armv7), it uses release packages matching the installed system,
installs fzy, curl, Iosevka, mlterm and neofetch, and skips box and gopass
because their pinned releases lack armv7 binaries. OpenBSD already includes tmux and SSH.
In the development VM, it installs the development tools.

On the DM250, run `pomera` from the built-in console after signing in. It starts
mlterm-fb and attaches to the local tmux session on the `pomera` socket.
F12 or Ctrl+Space toggles English and Russian in tmux panes. The status line
shows EN or RU. Detach with Ctrl+B then D to return to the console.

Everywhere, the VM included, it also puts [telega](https://github.com/danilrwx/telega)
(Telegram) and [loop](https://github.com/danilrwx/loop-tui) (Loop) into `~/.local/bin`,
the latest release of each; they update themselves from then on. On the Debian
desktop `loopd` runs as a user service and notifies of mentions; it needs
a session from `loop --login`. tmux keeps both running in a session of their own:
**Ctrl+Alt+G** goes to Telegram and **Ctrl+Alt+U** to Loop, the same key or `q`
comes back, and the status line shows what they have unread, mentions blinking.

After pulling updates, run `./install --configs` to refresh your user configs
without sudo. If bspwm is already managed by these dotfiles, this also refreshes
its config and reloads the running session. `./install --private` initializes
the private submodule with a loaded SSH key or a key file. See
`./install --help` for options.

Git signs commits and tags with `~/.ssh/id_ed25519.pub`. New shells load the
matching key into the agent with confirmation on every use
([`bin/ssh-agent-key`](bin/ssh-agent-key)). With that public key in place,
`./install --configs` initializes `~/.ssh/allowed_signers` for local verification.
If you already maintain that file, add new signing keys there as needed.

## Work from the shell

Enter the development VM with `box` and use `cd` to reach the repository. Open
the task's worktree with `wt`, then use `v` and `s` to find files and search
their contents.

| Command | Action |
|---|---|
| `wt fix-receiver` | Open or focus the worktree for this exact local branch. If the branch is new, use the current HEAD and print its SHA. |
| `wt` | From a subdirectory, return to the current worktree root. From the root, pick an existing worktree. |
| `z` | Return to the worktree root from a subdirectory. At the root and outside Git, pick a directory. |
| `v` | Pick a file from the worktree, including saved untracked files that Git does not ignore. |
| `s 'a.b'` / `s -E 'a.b'` | Find literal text or an extended regular expression and open a selected match at its line. |
| `pane [command [args...]]` | Open a shell or run a command beside the current pane, in the same directory. For example, `pane codex` or `pane make test`. |

The worktree list puts branches first and detached worktrees last.
New worktrees go under `<main-checkout>.worktrees/` next to the main checkout.
Outside tmux, `wt` starts a shell in the selected worktree. Both `v` and
`s` use the current terminal. Run `pane v` or `pane s QUERY` to pick and
edit in a separate tmux pane.
The editor comes from `VISUAL`, then `EDITOR`, then `vi`. To open at a given
line, `s` and `qf` pass `+N` before the path. If your editor uses a different
syntax, set `VISUAL` or `EDITOR` to a wrapper that translates it.
Use separate worktrees for agents that edit in parallel.

`z` lists directories from the worktree root. Outside Git it lists Git
checkouts under the current directory, or under `~/w` when run from home.
When `z` or `wt` returns to the worktree root, the previous directory goes
to the top of the directory picker.

From a subdirectory, `v` and `s` list candidates from the worktree root.
Outside Git they start in the current directory. `s` skips `generated/` and
`zz_generated*`. Recent choices appear first, with the full list still
available to search. `pick` uses fzy if available, then fzf, then a numbered
menu. In fzy, use arrows or Ctrl-P/Ctrl-N to move, and Tab to fill the query
from the selected row. With fzf, `pick` uses your defaults, including Ctrl-F
and Ctrl-B to page through results in the VM's shell profile. Enter selects
and Esc cancels.

Bash binds Ctrl-R to history search, Ctrl-T to inserting a shell-quoted
path from the current directory, and Alt-C to opening the directory picker.
Inside Git, Alt-C searches from the worktree root wherever the shell is.
Ctrl-R starts with the current input as its query and puts the selected
command back on the editable line.

In tmux, `Prefix+Tab` searches tokens in the full scrollback of every pane on
the server. Enter copies the selection. Tab inserts it in the pane where
you opened the picker.

Run builds and tests from the shell with the project's usual commands,
such as `make` or `go test ./...`. See [Vim setup](config/vim/README.md)
for editing, tags and code review.

### Shell quickfix

```sh
s --qf old
qf
qf next
qf cfilter KVVM
qf colder
qf cnewer
qf cdo 's/old/new/gc'
qf cfdo '%s/old/new/gc'
```

`qf` opens a selected result at its line in your editor. Use `next` and
`prev` to move within the current list. `cfilter` creates a list by matching
literal text in the path or result. `colder` and `cnewer` restore a list and
its position. Each worktree keeps up to ten lists in
`$XDG_STATE_HOME/dotfiles/quickfix.sqlite3`
(default `~/.local/state/dotfiles/quickfix.sqlite3`). If a file changed since
the search, run `s --qf` again to get current line numbers.

`cdo` and `cfdo` open an interactive Vim with a copy of the active list.
Vim shows the prepared command and its entry or file count. Run `:QfApply`
to execute it, then use Vim's write commands if you want to save the changes.
Python 3 is required for shell quickfix. Vim is required for the batch edits.

## Layout

- `install`, `lib/`: the installer for every host and the development VM.
- `vm/`: the development VM launcher, its host backends and image.
- `bin/`: scripts on `PATH` everywhere.
- `config/`, `etc/`: user and system configuration.
- `private/`: the private submodule.

## macOS

The macOS installer uses the system SSH client, agent and clipboard tools, and
installs Kitty, Firefox ESR and [Type](https://gigatype.app) (in `~/Applications`) and Lima (in
`~/.local/opt/lima`) from their release archives when they are missing.
Firefox gets the same policies and preferences as on Debian; its
profile appears on first launch, so run `./install --configs` once after that.
Type is dictation in Russian that stays on the machine; turn off its Dock icon
in its settings to keep it out of Command-Tab.
Kitty uses Iosevka, Option as Alt, and pastel palettes for
[light](config/themes/light/pastel-light.ini) and
[dark](config/themes/dark/pastel-dark.ini) macOS appearances. Kitty switches
between them automatically. Re-run `./install --configs` after editing a palette.

Open a new terminal after the installer restarts the agent, then
load existing keys with `ssh-add -c`. Use `./install --remove-agent`
to stop and archive the managed LaunchAgent.

Two settings are left to do by hand in System Settings:

- **Spotlight**: keep only Applications in the search results, and add the
  home folder under Search Privacy.
- **Keyboard → Keyboard Shortcuts → Modifier Keys**: Caps Lock as Control,
  set separately for each keyboard.

## bspwm on Xorg

Debian desktops use greetd with tuigreet and start bspwm on Xorg. Run the full
`./install` once when switching from Labwc: `--configs` does not install Xorg or
change the login command. The installer does not purge existing packages. Reboot after
the first desktop installation. The installer applies Firefox policies to
Firefox ESR from the Debian archive. On amd64 it also installs
[Type](https://gigatype.app) for dictation; its package lets the logged-in user
read the keyboards (for the push-to-talk key) and type through ydotool.

- **Super+Return** opens xterm. **Super+D** opens the launcher.
- **Super+1…9/0** switches workspaces. Add **Shift** to move a window.
- **Super+H/J/K/L** focuses a neighbour. Add **Shift** to swap windows.
- **Super+F** toggles fullscreen, **Super+M** toggles monocle, **Super+Shift+Q** closes a window.
- **Super+Shift+X** locks the screen. **Super+Shift+E** logs out.
- **Super+I** shows the status card and calendar.
- **Super+X** opens quick settings. Power profile changes open xterm and prompt
  through `doas` (or `sudo` when `doas` is unavailable).
- **Print** or **Super+Shift+S** copies a selected screenshot. See
  [clipboard support in the development VM](vm/README.md#files-and-clipboard).

The desktop uses a light theme. The dunst, GTK and menu files are built
from [`config/themes/templates`](config/themes/templates) using the
[Foot palette](config/themes/light/foot.ini) and its companion `colors` file.
Run `config/themes/build` after changing a color.
xterm uses Iosevka at 12 points. The [Pomera profile](config/pomera/README.md) keeps its own keymap and hides the pointer.
The default editor is Vim, configured by [`.vimrc`](.vimrc) ([notes](config/vim/README.md)).
Set per-machine X11 display options (e.g. `xrandr`) in `~/.config/dotfiles/outputs.sh`.

Firefox loads bookmarks through its policies. Edit `private/bookmarks.json`, a
JSON array of Firefox bookmark entries. Set `Folder` to put an entry in a folder.

```json
[
  {"Title": "Example", "URL": "https://example.org/", "Placement": "menu", "Folder": "Work"}
]
```

Run `firefox-bookmarks` and restart Firefox. Merging bookmarks requires `jq`,
which the Debian installer already installs.

On a Debian machine with ACPI platform profiles and no power-profile daemon, an
optional single-user `doas` rule can limit the power menu to the kernel profile:

```text
permit danil as root cmd /usr/bin/tee args /sys/firmware/acpi/platform_profile
```

The installer writes `/etc/doas.conf` for your user and uses `doas` from then
on; on the host `sudo` is needed only for the first run, before that file
exists. An existing `/etc/doas.conf` is archived first. The VM has `doas` from
its first boot, and nothing here calls `sudo` in it. The package stays because
Lima's own scripts use it; at the prompt `sudo` only points to `doas`.

### VPN

`./install` on the Debian host also sets up the VPN clients behind **Super+X**,
for the profiles the host has in `~/.config/dotfiles/vpn`:

- **VLESS** ([`bin/vpn-vless`](bin/vpn-vless)), when `mihomo/servers.yaml` is
  there: pinned mihomo and yq in `~/.local/bin`, the capability for the TUN
  mode, and the user service.
- **OpenVPN** ([`bin/vpn-openvpn`](bin/vpn-openvpn)), for each
  `openvpn/NAME.ovpn`, with `NAME.auth` (login and password) or `NAME.pass`
  (the key's passphrase) beside it: the packages, the profile in
  `/etc/openvpn/client`, and `doas` rules that start and stop its unit without
  a password.

The profiles hold keys and passwords, so they come from the
[password store](#secrets): `./install` copies everything under `vpn/` there
into that directory, and removes what the store no longer has.

```sh
gopass insert -m vpn/openvpn/work.ovpn < work.ovpn
gopass insert -m vpn/openvpn/work.auth        # login, Enter, password, Ctrl+D
gopass insert -m vpn/mihomo/servers.yaml < servers.yaml
./install
```

With nothing under `vpn/` in the store the directory is left alone, for
profiles put there by hand.

`vpn-vless on proxy` starts a proxy on `127.0.0.1:7890`; shells pick its address
up before their next prompt and hand it to the programs they start, and
`vpn-vless off` takes it back. `on tun` sends everything through instead.
`profile` lists the servers or chooses one, `mode rule` keeps Russia and the
local networks direct. The config mihomo runs with holds the servers' keys and
is built in memory, not on the disk. The development VM has the same command;
see [its README](vm/README.md#proxy).

## Secrets

Keys and tokens live in [gopass](https://www.gopass.pw) on the hosts, encrypted
with age, and nowhere else: not in a repository in the clear, not in the VM.
[box](https://github.com/danilrwx/box) asks gopass for them when a session opens
and takes them away from the machine when it ends. `./install` puts both
programs in `~/.local/bin`; the VM does not get gopass.

The first host:

```sh
gopass setup --crypto age              # a key and its passphrase; the remote is a private repository
gopass config age.agent-enabled true   # ask for the passphrase once, not for every secret
gopass config age.agent-timeout 28800  # and again after eight idle hours
gopass insert api/example              # asks for the value; nothing is echoed
gopass sync
```

Copy `~/.config/gopass/age/identities` somewhere off the machine. That file
and the passphrase open the store, also with plain `age` if gopass is ever
gone; neither does without the other, and the passphrase is kept nowhere.

Another host gets a key of its own, and a host that already reads the store
lets it in:

```sh
gopass age identities keygen                    # on the new host: prints its age1... key
gopass clone --crypto age git@github.com:USER/STORE.git
gopass recipients add age1...                   # on the old host, then: gopass sync
gopass sync                                     # on the new host: it can read now
```

A secret reaches a machine through the target's `env` (a variable) or
`secrets` (a file) in `~/.config/box/config.yaml`, with gopass as the command;
see [the VM's README](vm/README.md#getting-in). That file names secrets and
holds none, but it exists on the host only: keep a copy.

## Mail

mutt, on Debian and OpenBSD, with a configuration that names no mailbox
(`config/mutt`). The mailboxes come from the environment, up to three, each by
its address and the password of the application; `mutt` here is a script that
starts the real one with them:

```sh
export MAIL_WORK_USER=me@example.org     # F2
export MAIL_HOME_USER=me@example.com     # F3
export MAIL_LISTS_USER=lists@example.com # F4
export MAIL_NAME='Given Family'
```

The addresses belong in `private/.profile`, not here. The passwords belong in
gopass, as `mail/work`, `mail/home` and `mail/lists`: on a host `mutt` takes
them from there, and a machine gets them from box for the length of a session,

```yaml
targets:
  vm:
    env:
      - name: MAIL_WORK_PASS
        command: gopass show -o mail/work
```

A mailbox that has no password on a machine is left out there, so each machine
reads only the mail it is given. The servers are Yandex's unless
`MAIL_<NAME>_IMAP` and `MAIL_<NAME>_SMTP` say otherwise. See `bin/mutt-accounts`.

## Backups and restore

Before replacing user files, the installer moves them into
`~/.local/state/dotfiles/backups/YYYYmmdd-HHMMSS.XXXXXX/`, or under
`$XDG_STATE_HOME` if set. System files are copied there. Each backup keeps
the original absolute path under its timestamped directory, for example
`home/danil/.bashrc` or `etc/greetd/config.toml`.

Move the installed symlink aside before restoring a user file. Restore system
files with `sudo cp -p` or `doas cp -p` from the archive.

## Checks

The tests use Python and expect Debian; run them in the development VM. The
installer runs without Python.
GitHub Actions runs the same checks on every push
([`checks.yml`](.github/workflows/checks.yml)).

```sh
python3 -m unittest discover -s tests -v
for script in install lib/install*.sh; do sh -n "$script" || exit; done
shellcheck -x -S warning install vm/vm lib/install*.sh
config/themes/build --check
```
