# dotfiles

A thin host on macOS, Debian or OpenBSD. Debian 13 (Trixie) and OpenBSD use a
small Labwc desktop. Development runs in a shared Alpine guest.

```sh
git clone https://github.com/danilrwx/dotfiles ~/dotfiles
cd ~/dotfiles
./install                      # base packages and user configs
./install --desktop            # base and Labwc on Debian or OpenBSD
./install --desktop --host     # add the host SSH agent and development launcher
./install --macos              # macOS host with built-in zsh and Terminal
./install --dev                # development tools inside Alpine
./install --configs            # user configs only
./install --desktop --configs  # also apply Labwc configs and reload the session
```

The installer uses your account and elevates individual system operations with
`sudo` or `doas`. Network and login shell settings come from the host.
The Ubuntu laptop and Alpine desktop profiles are available at
[`ffe0aa1`](https://github.com/danilrwx/dotfiles/tree/ffe0aa1). Already configured
machines can stay on that revision.

Development runs in the same [Alpine environment](dev/README.md) on each host.
The guest has a separate home. SSH keys stay on the host, with confirmations
handled by its SSH agent.

On macOS, install Apple's `container` separately. `--macos` applies the macOS
preferences and writes
`~/Library/Application Support/dotfiles/Pastel.terminal`. Import that file
from Terminal → Settings → Profiles. The profile uses Iosevka and the Foot
palette. Open a new terminal after the installer restarts the agent, then
load existing keys with `ssh-add -c`. Use `./install --macos --remove-agent`
to stop and archive the managed LaunchAgent.

## Labwc

Debian uses greetd with tuigreet and the package's Labwc session. OpenBSD uses
ReGreet on ttyC4. Reboot after the first desktop installation. Debian keeps
Firefox policies and uses Firefox ESR from the Debian archive.

- **Super+Return** opens Foot. **Super+D** opens the launcher.
- **Super+1…5** switches workspaces. Add **Shift** to move a window.
- **Super+B** opens Firefox bookmarks and **Super+S** opens search.
- **Super+I** shows the status card and calendar.
- **Super+X** opens quick settings. Power profile changes open Foot and prompt
  through `doas` (or `sudo` when `doas` is unavailable).
- **Print** or **Super+Shift+S** copies a selected screenshot.
- **Super+Shift+T** toggles the light and dark themes. The selection survives
  logout, including Labwc's solid background.

The shared terminal palette is [`config/foot/pastel.ini`](config/foot/pastel.ini).
Foot uses Iosevka at 16 pixels on a 1× display and 32 pixels at 2×, with Noto
Color Emoji as a fallback. On Debian, new Foot windows pick up the selected
theme. On OpenBSD, the theme also updates in open windows.
The root [`.vimrc`](.vimrc) uses native Vim features and works without plugins.
Set per-machine display options in `~/.config/dotfiles/outputs.sh`.

On a Debian machine with ACPI platform profiles and no power-profile daemon, an
optional single-user `doas` rule can limit the power menu to the kernel profile:

```text
permit danil as root cmd /usr/bin/tee args /sys/firmware/acpi/platform_profile
```

## Backups and restore

Before replacing user files, the installer moves them into
`~/.local/state/dotfiles/backups/YYYYmmdd-HHMMSS.XXXXXX/`, or under
`$XDG_STATE_HOME` if set. System files are copied there. Each backup keeps
the original absolute path under its timestamped directory, for example
`home/danil/.bashrc` or `etc/greetd/config.toml`.

Move the installed symlink aside before restoring a user file. Restore system
files with `sudo cp -p` or `doas cp -p` from the archive.

## Checks

The tests use Python. The installer and scripts in `bin/` run without it.

```sh
python3 -m unittest discover -s tests -v
for script in install lib/install*.sh; do sh -n "$script" || exit; done
shellcheck -S warning install
```
