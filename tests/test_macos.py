from pathlib import Path
import plistlib
import shlex
import shutil
import subprocess
import unittest

import test_host


class MacOSTest(unittest.TestCase):
    setUp = test_host.HostTest.setUp
    stub = test_host.HostTest.stub
    tool = test_host.HostTest.tool

    def shell(self, script, **extra_env):
        return subprocess.run(["sh", "-ec", script], cwd=test_host.REPO,
                              env=self.env | extra_env, text=True, capture_output=True, check=True)

    def test_darwin_config_uses_the_root_zsh_vim_and_tmux_files(self):
        self.tool("uname", "echo Darwin")
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        for name in (".zprofile", ".zshrc"):
            (self.home / name).symlink_to(self.home / "dotfiles" / name)
        self.shell("./install --configs")
        for name in (".zprofile", ".zshrc", ".vimrc", ".tmux.conf"):
            self.assertEqual((self.home / name).readlink(), self.home / "dotfiles" / name)
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertFalse((self.home / ".local/state/dotfiles/backups").exists())

    def test_configs_initializes_missing_allowed_signers(self):
        self.tool("uname", "echo Darwin")
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        self.tool("git", f'exec {shlex.quote(shutil.which("git"))} "$@"')
        ssh_dir = self.home / ".ssh"
        ssh_dir.mkdir()
        key = ssh_dir / "id_ed25519"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)

        self.shell("./install --configs")
        signers = ssh_dir / "allowed_signers"
        key_fields = key.with_suffix(".pub").read_text().split()[:2]
        email = self.shell("git config --file .gitconfig --get user.email").stdout.strip()
        self.assertEqual(signers.read_text(), " ".join([email, *key_fields]) + "\n")
        self.assertEqual(signers.stat().st_mode & 0o777, 0o600)

        custom = "# managed locally\n"
        signers.write_text(custom)
        self.shell("./install --configs")
        self.assertEqual(signers.read_text(), custom)

    def test_launch_agent_lint_restart_empty_agent_and_removal(self):
        calls = self.root / "mac-calls"
        state = self.root / "launchd-state"
        self.tool("uname", "echo Darwin")
        self.tool("plutil", r'''
printf '%s\n' "plutil $*" >> "$MAC_CALLS"
[ "$1" = -replace ] || exit 0
[ "$3" = -string ] || exit 1
python3 - "$2" "$4" "$5" <<'PY'
from pathlib import Path
import plistlib
import sys

key, value, file = sys.argv[1], sys.argv[2], Path(sys.argv[3])
plist = plistlib.loads(file.read_bytes())
*parents, last = key.split(".")
node = plist
for part in parents:
    node = node[part]
node[last] = value
file.write_bytes(plistlib.dumps(plist))
PY
''')
        self.tool("launchctl", r'''
printf '%s\n' "launchctl $*" >> "$MAC_CALLS"
case $1 in
    bootout) rm -f "$LAUNCHD_STATE"; exit 3 ;;
    bootstrap) : > "$LAUNCHD_STATE" ;;
esac
''')
        self.tool("ssh-add", '[ -f "$LAUNCHD_STATE" ] && [ "$SSH_AUTH_SOCK" = "$HOME/.local/state/dotfiles/ssh-agent/agent.sock" ] || exit 2; exit 1')
        env = dict(MAC_CALLS=str(calls), LAUNCHD_STATE=str(state))
        command = ". ./lib/install.sh; . ./lib/install-host-ssh.sh; . ./lib/install-host-macos.sh; macos_agent"
        self.shell(command, **env)
        agent = self.home / "Library/LaunchAgents/com.openssh.ssh-agent-fixed.plist"
        data = plistlib.loads(agent.read_bytes())
        self.assertEqual(data["ProgramArguments"], ["/usr/bin/ssh-agent", "-l"])
        self.assertTrue(data["EnableTransactions"] and data["RunAtLoad"])
        self.assertEqual(data["Sockets"]["Listeners"], {
            "SockPathName": str(self.home / ".local/state/dotfiles/ssh-agent/agent.sock"), "SockPathMode": 0o600,
        })
        self.assertEqual(data["EnvironmentVariables"], {
            "DISPLAY": "0", "SSH_ASKPASS": str(self.home / "dotfiles/bin/x-askpass"),
        })
        trace = calls.read_text()
        self.assertLess(trace.index("plutil -lint"), trace.index("launchctl bootout"))
        self.assertLess(trace.index("launchctl bootout"), trace.index("launchctl bootstrap"))
        self.shell(command, **env)
        self.assertEqual(calls.read_text().count("launchctl bootstrap"), 1)
        self.shell("./install --remove-agent", **env)
        self.assertFalse(agent.exists())
        archives = (self.home / ".local/state/dotfiles/backups").glob("*")
        self.assertTrue(any((backup / str(agent).lstrip("/")).exists() for backup in archives))

    def test_defaults_use_sudo_for_diagnostics_and_spotlight_only(self):
        calls = self.root / "defaults-calls"
        for cmd in ("defaults", "sudo", "killall"):
            self.tool(cmd, 'printf "%s\\n" "${0##*/} $*" >> "$MAC_CALLS"')
        self.tool("sw_vers", 'printf "%s\\n" "$MAC_VERSION"')
        command = ". ./lib/install.sh; . ./lib/install-host-macos.sh; macos_defaults"
        self.shell(command, MAC_CALLS=str(calls), MAC_VERSION="26.3")
        trace = calls.read_text()
        self.assertNotIn("NSConvolutionOverride1", trace)
        self.assertIn("defaults -currentHost write com.apple.coreservices.useractivityd ", trace)
        self.assertIn("defaults write com.apple.dock show-recents -bool false", trace)
        self.assertIn("defaults write com.apple.dock autohide -bool true", trace)
        self.assertNotIn("AppleInterfaceStyle", trace)
        self.assertIn("defaults write com.apple.screencapture target-screenshot -string clipboard", trace)
        self.assertIn("defaults write com.apple.finder ShowPathbar -bool true", trace)
        self.assertIn("killall Dock Finder SystemUIServer screencaptureui", trace)
        privileged = [line for line in trace.splitlines() if line.startswith("sudo ")]
        self.assertEqual(len(privileged), 3)
        self.assertTrue(all(line.startswith("sudo /usr/bin/defaults write /Library/") for line in privileged[:2]))
        self.assertEqual(privileged[2], "sudo /usr/bin/mdutil -a -i on")
        for version in ("26.4", "27.0"):
            calls.write_text("")
            self.shell(command, MAC_CALLS=str(calls), MAC_VERSION=version)
            self.assertIn("defaults write NSGlobalDomain NSConvolutionOverride1 -float 1", calls.read_text())

    def test_macos_host_only_runs_the_configured_steps(self):
        command = '''
. ./lib/install-host-macos.sh
ssh_confirm_config() { echo ssh; }
macos_agent() { echo agent; }
macos_defaults() { echo defaults; }
macos_clip_watch() { echo clip-watch; }
install_iosevka() { echo font; }
macos_host
'''
        self.assertEqual(self.shell(command).stdout.splitlines(), ["ssh", "agent", "defaults", "clip-watch", "font"])

    def test_askpass_passes_prompt_to_osascript_and_preserves_denial(self):
        self.tool("uname", "echo Darwin")
        script = self.root / "applescript"
        self.tool("osascript", 'printf "%s\\n" "$@" > "$MAC_SCRIPT.args"; cat > "$MAC_SCRIPT"; exit 1')
        result = subprocess.run([test_host.REPO / "bin/x-askpass", 'Allow "key"?'],
                                env=self.env | {"MAC_SCRIPT": str(script), "SSH_ASKPASS_PROMPT": "confirm"},
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(Path(str(script) + ".args").read_text().splitlines(), ["-", "confirm", 'Allow "key"?'])
        self.assertIn('default button "Да" cancel button "Нет" giving up after 15', script.read_text())
        self.assertIn('if gave up of dialogResult or button returned of dialogResult is not "Да" then error number -128', script.read_text())
        self.assertIn("with hidden answer", script.read_text())

    def test_kitty_uses_foot_palettes_for_both_appearances(self):
        self.tool("uname", "echo Darwin")
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        kitty = self.home / ".config/kitty"
        kitty.mkdir(parents=True)
        dark = kitty / "dark-theme.auto.conf"
        dark.write_text("# existing color scheme\n")

        self.shell("./install --configs")

        self.assertEqual((kitty / "kitty.conf").readlink(), self.home / "dotfiles/config/kitty/kitty.conf")
        light = kitty / "light-theme.auto.conf"
        self.assertIn("background #000000", dark.read_text())
        self.assertIn("background #ffffff", light.read_text())
        self.assertIn("cursor #33322e\ncursor_text_color #ffffff", light.read_text())
        self.assertIn("selection_background #d6d6d6", light.read_text())
        for theme in (dark, light):
            self.assertEqual(sum(line.startswith("color") for line in theme.read_text().splitlines()), 16)
        archive, = (self.home / ".local/state/dotfiles/backups").iterdir()
        self.assertEqual((archive / str(dark).lstrip("/")).read_text(), "# existing color scheme\n")
        original_mtime = dark.stat().st_mtime_ns
        self.shell("./install --configs")
        self.assertEqual(dark.stat().st_mtime_ns, original_mtime)
