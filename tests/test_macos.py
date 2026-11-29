from pathlib import Path
import plistlib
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

    def test_darwin_config_uses_the_root_zsh_and_vim_files(self):
        self.tool("uname", "echo Darwin")
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        for name in (".zprofile", ".zshrc"):
            (self.home / name).symlink_to(self.home / "dotfiles" / name)
        self.shell("./install --configs")
        for name in (".zprofile", ".zshrc", ".vimrc"):
            self.assertEqual((self.home / name).readlink(), self.home / "dotfiles" / name)
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertFalse((self.home / ".local/state/dotfiles/backups").exists())

    def test_launch_agent_lint_restart_empty_agent_and_removal(self):
        calls = self.root / "mac-calls"
        state = self.root / "launchd-state"
        self.tool("uname", "echo Darwin")
        self.tool("plutil", 'printf "%s\\n" "plutil $*" >> "$MAC_CALLS"')
        self.tool("launchctl", r'''
printf '%s\n' "launchctl $*" >> "$MAC_CALLS"
case $1 in
    getenv) if [ -f "$LAUNCHD_STATE" ]; then printf '%s\n' "$HOME/fixed.sock"; fi ;;
    bootout) rm -f "$LAUNCHD_STATE"; exit 3 ;;
    bootstrap) : > "$LAUNCHD_STATE" ;;
esac
''')
        self.tool("ssh-add", '[ "$SSH_AUTH_SOCK" = "$HOME/fixed.sock" ] || exit 2; exit 1')
        env = dict(MAC_CALLS=str(calls), LAUNCHD_STATE=str(state))
        command = ". ./lib/install.sh; . ./lib/install-host-ssh.sh; . ./lib/install-host-macos.sh; macos_agent"
        self.shell(command, **env)
        agent = self.home / "Library/LaunchAgents/com.openssh.ssh-agent-fixed.plist"
        data = plistlib.loads(agent.read_bytes())
        self.assertEqual(data["ProgramArguments"], ["/usr/bin/ssh-agent", "-l"])
        self.assertTrue(data["EnableTransactions"] and data["RunAtLoad"])
        self.assertEqual(data["Sockets"]["Listeners"]["SecureSocketWithKey"], "SSH_AUTH_SOCK_FIXED")
        self.assertEqual(data["EnvironmentVariables"], {
            "DISPLAY": "0", "SSH_ASKPASS": str(self.home / "dotfiles/bin/x-askpass"),
        })
        trace = calls.read_text()
        self.assertLess(trace.index("plutil -lint"), trace.index("launchctl bootout"))
        self.assertLess(trace.index("launchctl bootout"), trace.index("launchctl bootstrap"))
        self.shell(command, **env)
        self.assertEqual(calls.read_text().count("launchctl bootstrap"), 1)
        self.shell("./install --macos --remove-agent", **env)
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
        self.assertIn("killall Dock SystemUIServer", trace)
        privileged = [line for line in trace.splitlines() if line.startswith("sudo ")]
        self.assertEqual(len(privileged), 3)
        self.assertTrue(all(line.startswith("sudo /usr/bin/defaults write /Library/") for line in privileged[:2]))
        self.assertEqual(privileged[2], "sudo /usr/bin/mdutil -a -i off")
        self.shell(command, MAC_CALLS=str(calls), MAC_VERSION="26.4")
        self.assertIn("defaults write NSGlobalDomain NSConvolutionOverride1 -float 0", calls.read_text())

    def test_touch_id_preserves_existing_pam_lines(self):
        template = self.root / "sudo_local.template"
        template.write_text("# local sudo policy\n# auth sufficient pam_tid.so\nauth optional pam_permit.so\n")
        helper = self.root / "macos.sh"
        helper.write_text((test_host.REPO / "lib/install-host-macos.sh").read_text().replace(
            "mac_pam=/etc/pam.d/sudo_local", 'mac_pam="$MAC_PAM"'))
        command = r'''
. "$MAC_HELPER"
put() { cp "$3" "$1"; echo changed; }
macos_touch_id
'''
        config = self.root / "sudo_local"
        env = dict(MAC_PAM=str(config), MAC_HELPER=str(helper))
        self.assertEqual(self.shell(command, **env).stdout, "changed\n")
        self.assertEqual(config.read_text(), "# local sudo policy\nauth sufficient pam_tid.so\nauth optional pam_permit.so\n")
        self.assertEqual(self.shell(command, **env).stdout, "")

    def test_askpass_passes_prompt_to_osascript_and_preserves_denial(self):
        self.tool("uname", "echo Darwin")
        script = self.root / "applescript"
        self.tool("osascript", 'printf "%s\\n" "$@" > "$MAC_SCRIPT.args"; cat > "$MAC_SCRIPT"; exit 1')
        result = subprocess.run([test_host.REPO / "bin/x-askpass", 'Allow "key"?'],
                                env=self.env | {"MAC_SCRIPT": str(script), "SSH_ASKPASS_PROMPT": "confirm"},
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(Path(str(script) + ".args").read_text().splitlines(), ["-", "confirm", 'Allow "key"?'])
        self.assertIn('default button "Нет" cancel button "Нет" giving up after 15', script.read_text())
        self.assertIn("with hidden answer", script.read_text())

    def test_terminal_profile_uses_foot_palette(self):
        self.shell(". ./lib/install.sh; . ./lib/install-host-macos.sh; macos_terminal")
        terminal = self.home / "Library/Application Support/dotfiles/Pastel.terminal"
        profile = plistlib.loads(terminal.read_bytes())
        self.assertEqual(profile["name"], "Pastel")
        self.assertEqual(len([key for key in profile if key.startswith("ANSI")]), 16)
        black = plistlib.loads(profile["BackgroundColor"])["$objects"][1]
        self.assertEqual(black["NSRGB"], b"0.000000000 0.000000000 0.000000000\x00")
        self.assertEqual(plistlib.loads(profile["Font"])["$objects"][2], "Iosevka-Regular")
        original_mtime = terminal.stat().st_mtime_ns
        self.shell(". ./lib/install.sh; . ./lib/install-host-macos.sh; macos_terminal")
        self.assertEqual(terminal.stat().st_mtime_ns, original_mtime)
