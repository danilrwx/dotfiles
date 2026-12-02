# dotfiles

Hosts stay close to their defaults: macOS with its built-in desktop, Debian 13
(Trixie) with Labwc for the browser and everyday tools, and a console setup for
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
6. `./vm/vm setup`, then `./vm/vm work`. In the VM, sign in to the agents and
   CLIs (`claude`, `codex login`, `gh auth login`, `glab auth login`) and clone
   repositories into `~/w`.

`./install` detects your OS. It sets up Labwc and the SSH agent on Debian, and
the SSH agent, user preferences, Kitty and Lima on macOS. On OpenBSD
it installs Bash, Git, Vim and fzf and links the user configs. OpenBSD already
includes tmux and SSH. In the development VM, it installs the development tools.

After pulling updates, run `./install --configs` to refresh your user configs
without sudo. If Labwc is already managed by these dotfiles, this also refreshes
its config and reloads the running session. `./install --private` initializes
the private submodule with a loaded SSH key or a key file. See
`./install --help` for options.

Git signs commits and tags with `~/.ssh/id_ed25519.pub`. New shells load the
matching key into the agent with confirmation on every use
([`bin/ssh-agent-key`](bin/ssh-agent-key)). With that public key in place,
`./install --configs` initializes `~/.ssh/allowed_signers` for local verification.
If you already maintain that file, add new signing keys there as needed.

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
Firefox gets the same policies, preferences and theme as on Debian; its
profile appears on first launch, so run `./install --configs` once after that.
Type is dictation in Russian that stays on the machine; turn off its Dock icon
in its settings to keep it out of Command-Tab.
Kitty uses Iosevka, Option as
Alt, and follows the system appearance with themes generated from the Foot
palettes ([`pastel.ini`](config/foot/pastel.ini) and
[`light/foot.ini`](config/themes/light/foot.ini)). Re-run `./install --configs`
after editing either palette.

Open a new terminal after the installer restarts the agent, then
load existing keys with `ssh-add -c`. Use `./install --remove-agent`
to stop and archive the managed LaunchAgent.

Two settings are left to do by hand in System Settings:

- **Spotlight**: keep only Applications in the search results, and add the
  home folder under Search Privacy.
- **Keyboard → Keyboard Shortcuts → Modifier Keys**: Caps Lock as Control,
  set separately for each keyboard.

## Labwc

Debian uses greetd with tuigreet and the package's Labwc session. Reboot after
the first desktop installation. The installer applies Firefox policies to
Firefox ESR from the Debian archive. On amd64 it also installs
[Type](https://gigatype.app) for dictation; its package lets the logged-in user
read the keyboards (for the push-to-talk key) and type through ydotool.

- **Super+Return** opens Foot. **Super+D** opens the launcher.
- **Super+1…5** switches workspaces. Add **Shift** to move a window.
- **Super+B** opens Firefox bookmarks and **Super+S** opens search.
- **Super+I** shows the status card and calendar.
- **Super+X** opens quick settings. Power profile changes open Foot and prompt
  through `doas` (or `sudo` when `doas` is unavailable).
- **Print** or **Super+Shift+S** copies a selected screenshot. Images on the
  clipboard are also saved for the [development VM](vm/README.md).
- **Super+Shift+T** toggles the light and dark themes. The selection survives
  logout, including Labwc's solid background.

The shared terminal palette is [`config/foot/pastel.ini`](config/foot/pastel.ini).
The other theme files (dunst, GTK, Labwc, the menu, the light Vim and Firefox themes)
are filled from [`config/themes/templates`](config/themes/templates) with each theme's
palette and its `colors` file: after changing a color, run `config/themes/build`.
Foot uses Iosevka at 16 pixels on a 1× display and 32 pixels at 2×, with Noto
Color Emoji as a fallback. New Foot windows pick up the selected theme.
The root [`.vimrc`](.vimrc) uses native Vim features and works without plugins
([notes](config/vim/README.md)).
Set per-machine display options in `~/.config/dotfiles/outputs.sh`.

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

With the private submodule in place, `./install` on the Debian host also sets
up the VPN clients behind **Super+X**:

- **VLESS** ([`bin/vpn-vless`](bin/vpn-vless)), when
  `private/config/mihomo/desktop.yaml` exists: pinned mihomo and yq in
  `~/.local/bin`, the capability for the TUN mode, and the user service.
- **OpenVPN** ([`bin/vpn-openvpn`](bin/vpn-openvpn)), for each
  `private/config/openvpn/NAME.ovpn`: the packages, the profile in
  `/etc/openvpn/client`, and `doas` rules that start and stop its unit without
  a password.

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
installer and scripts in `bin/` run without Python.
GitHub Actions runs the same checks on every push
([`checks.yml`](.github/workflows/checks.yml)).

```sh
python3 -m unittest discover -s tests -v
for script in install lib/install*.sh; do sh -n "$script" || exit; done
shellcheck -x -S warning install vm/vm lib/install*.sh
config/themes/build --check
```
