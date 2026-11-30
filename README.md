# dotfiles

Debian 13 (Trixie) with Labwc, macOS with its built-in desktop, and a console
setup for OpenBSD.

```sh
git clone https://github.com/danilrwx/dotfiles ~/dotfiles
cd ~/dotfiles
./install host
```

`host` detects your OS. It sets up Labwc and the SSH agent on Debian, and the
SSH agent and Terminal profile on macOS. On OpenBSD it installs Bash, Git,
Vim and fzf and links the user configs. OpenBSD already includes tmux and SSH.

After pulling updates, run `./install configs` to refresh your user configs
without sudo. If Labwc is already managed by these dotfiles, this also refreshes
its config and reloads the running session. Run `./install` to see the commands.

## Development

```sh
./install dev
```

On macOS and Debian this installs Homebrew if needed and applies the same
[`Brewfile`](Brewfile). Run it as your user. On Debian, `apt` handles the
desktop and system services. Homebrew is only needed for native development.
Open a new login shell to pick up its tools. To upgrade an existing set of
tools, run `brew bundle install --file=Brewfile` from this checkout.

Use `./install dev --private` to also initialize the private submodule with a
loaded SSH key or a key file.

## macOS

`./install dev` also installs Kitty on macOS. Open it from Applications.

On macOS, `./install host` applies the preferences and writes
`~/Library/Application Support/dotfiles/Pastel.terminal`. Import that file
from Terminal → Settings → Profiles. The profile uses Iosevka and the Foot
palette. Open a new terminal after the installer restarts the agent, then
load existing keys with `ssh-add -c`. Use `./install host --remove-agent`
to stop and archive the managed LaunchAgent.

## Labwc

Debian uses greetd with tuigreet and the package's Labwc session. Reboot after
the first desktop installation. The installer applies Firefox policies to
Firefox ESR from the Debian archive.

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
Color Emoji as a fallback. New Foot windows pick up the selected theme.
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
