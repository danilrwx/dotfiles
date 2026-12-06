from pathlib import Path
import os
import plistlib
import shlex
import shutil
import subprocess
import time
import unittest

import test_host


class MacOSTest(unittest.TestCase):
    setUp = test_host.HostTest.setUp
    stub = test_host.HostTest.stub
    tool = test_host.HostTest.tool

    def shell(self, script, **extra_env):
        return subprocess.run(["sh", "-ec", script], cwd=test_host.REPO,
                              env=self.env | extra_env, text=True, capture_output=True, check=True)

    def darwin(self):
        """macOS as --configs sees it. Terminal's profiles go to a log of calls."""
        self.terminal_calls = self.root / "terminal-calls"
        self.env["TERMINAL_CALLS"] = str(self.terminal_calls)
        self.tool("uname", "echo Darwin")
        self.tool("osascript", 'printf "%s\\n" "osascript $*" >> "$TERMINAL_CALLS"')
        self.tool("defaults", """
if [ "$1" = read ]; then [ -z "${MAC_APPEARANCE:-}" ] || echo "$MAC_APPEARANCE"; exit; fi
printf '%s\\n' "defaults $*" >> "$TERMINAL_CALLS"
""")
        self.tool("pgrep", "exit 1")

    def test_darwin_config_uses_the_root_zsh_vim_and_tmux_files(self):
        self.darwin()
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        for name in (".zprofile", ".zshrc"):
            (self.home / name).symlink_to(self.home / "dotfiles" / name)
        self.shell("./install --configs")
        for name in (".zprofile", ".zshrc", ".vimrc", ".tmux.conf"):
            self.assertEqual((self.home / name).readlink(), self.home / "dotfiles" / name)
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertFalse((self.home / ".local/state/dotfiles/backups").exists())

    def test_configs_initializes_missing_allowed_signers(self):
        self.darwin()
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

    def test_the_vm_is_started_by_launchd_and_not_from_a_terminal(self):
        calls = self.root / "mac-calls"
        state = self.root / "vm-state"
        self.tool("uname", "echo Darwin")
        # plutil as it is on macOS: -replace KEY -string VALUE FILE, and a number in
        # KEY does not replace that element of a list but puts a new one before it.
        self.tool("plutil", r"""
printf '%s\n' "plutil $*" >> "$MAC_CALLS"
[ "$1" = -replace ] || exit 0
[ "$3" = -string ] || exit 1
python3 -c '
from pathlib import Path
import plistlib, sys
key, value, file = sys.argv[1], sys.argv[2], Path(sys.argv[3])
plist = plistlib.loads(file.read_bytes())
*parents, last = key.split(".")
node = plist
for part in parents:
    node = node[int(part)] if isinstance(node, list) else node[part]
if isinstance(node, list):
    node.insert(int(last), value)
else:
    node[last] = value
file.write_bytes(plistlib.dumps(plist))
' "$2" "$4" "$5"
""")
        # launchd: loaded once bootstrapped; kickstart is what brings the VM up.
        self.tool("launchctl", r"""
printf '%s\n' "launchctl $*" >> "$MAC_CALLS"
case $1 in
    print) [ -f "$VM_STATE.loaded" ] ;;
    bootout) rm -f "$VM_STATE.loaded" ;;
    bootstrap) : > "$VM_STATE.loaded" ;;
    kickstart) [ -n "${VM_BROKEN:-}" ] || echo Running > "$VM_STATE" ;;
esac
""")
        env = dict(MAC_CALLS=str(calls), VM_STATE=str(state))
        command = ". ./lib/install.sh; . ./lib/install-host-ssh.sh; . ./lib/install-host-macos.sh; macos_vm_agent"
        self.shell(command, **env)
        agent = self.home / "Library/LaunchAgents/dotfiles.vm.plist"
        data = plistlib.loads(agent.read_bytes())
        self.assertEqual(data["Label"], "dotfiles.vm")
        # A line of shell that finds the home by itself: nothing is filled in.
        self.assertEqual(data["ProgramArguments"],
                         ["/bin/sh", "-c", 'exec "$HOME/.local/opt/lima/bin/limactl" start default --foreground'])
        # The VM forwards the agent of whoever starts it: the fixed socket.
        self.assertEqual(data["EnvironmentVariables"]["SSH_AUTH_SOCK"],
                         str(self.home / ".local/state/dotfiles/ssh-agent/agent.sock"))
        self.assertTrue(data["RunAtLoad"])
        self.assertNotIn("KeepAlive", data)
        # Again: nothing has changed, so a VM that runs is not touched.
        self.shell(command, **env)
        self.assertEqual(calls.read_text().count("launchctl bootstrap"), 1)

        # vm/vm start asks launchd, and limactl is only asked how the VM is.
        limactl = self.home / ".local/opt/lima/bin/limactl"
        limactl.parent.mkdir(parents=True)
        limactl.write_text('#!/bin/sh\nprintf \'%s\\n\' "limactl $*" >> "$MAC_CALLS"\n'
                           'case $1 in list) cat "$VM_STATE" 2>/dev/null || echo Stopped ;; esac\n')
        limactl.chmod(0o755)
        calls.write_text("")
        self.shell("./vm/vm start", **env)
        trace = calls.read_text().splitlines()
        self.assertIn(f"launchctl kickstart gui/{os.getuid()}/dotfiles.vm", trace)
        self.assertEqual([line for line in trace if line.startswith("limactl") and not line.startswith("limactl list")], [])

        # A job that ends without the VM: said in seconds, not after three minutes.
        state.unlink()
        failed = subprocess.run(["./vm/vm", "start"], cwd=test_host.REPO, env=self.env | env | {"VM_BROKEN": "1"},
                                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("launchd could not start it", failed.stderr)

        # Without the agent, as before: here starts it.
        state.write_text("")
        state.unlink()
        (self.root / "vm-state.loaded").unlink()
        calls.write_text("")
        self.shell("./vm/vm start", **env)
        self.assertIn("limactl start --tty=false default", calls.read_text().splitlines())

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
        self.assertIn("defaults write NSGlobalDomain AppleActionOnDoubleClick -string Fill", trace)
        self.assertIn("defaults write com.apple.WindowManager EnableTiledWindowMargins -bool false", trace)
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
install_iosevka() { echo font; }
macos_host
'''
        self.assertEqual(self.shell(command).stdout.splitlines(), ["ssh", "agent", "defaults", "font"])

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

    def asked(self, system, sockets, prompt="Allow use of key danil@mac?\nKey fingerprint SHA256:abc.", **env):
        """What the dialog is given when the agent asks, with these sockets open on the machine."""
        self.tool("uname", f"echo {system}")
        self.tool("lsof", sockets)
        # The script calls lsof by its full path on macOS; here that path is the stand-in.
        script = self.root / "x-askpass"
        script.write_text((test_host.REPO / "bin/x-askpass").read_text().replace("/usr/sbin/lsof", str(self.stubs / "lsof")))
        script.chmod(0o755)
        self.tool("ss", sockets)
        # The shared connection is alive, and the machine behind it answers what it is asked.
        self.tool("ssh", r'''
[ "$1 $2" = "-S /Users/danil/.lima/default/ssh.sock" ] || [ "$1 $2" = "-S $HOME/.ssh/box-server-abc" ] || exit 1
case "$3" in
  -O) exit 0 ;;
  -o) case "${THERE:-knows}" in
        knows) [ "$4 $5" = "BatchMode=yes machine" ] && case $6 in *"ss -Hxp"*) echo "git push origin master" ;; esac ;;
        silent) ;;
        hangs) sleep 30 ;;
      esac ;;
esac
''')
        self.tool("ps", r'''
case "$*" in
  *" 700") echo "ssh git@github.com git-receive-pack 'danilrwx/box.git'" ;;
  *" 800") echo "ssh: /Users/danil/.lima/default/ssh.sock [mux]                          " ;;
  *" 801") echo "ssh: $HOME/.ssh/box-server-abc [mux]" ;;
  *" 900") echo "some other program" ;;
esac
''')
        shown = self.root / "shown"
        self.tool("osascript", 'cat > /dev/null; printf "%s" "$3" > "$SHOWN"; echo yes')
        self.tool("dialog", 'printf "%s" "$1" > "$SHOWN"')
        subprocess.run([script, prompt], check=True, capture_output=True, text=True,
                       env=self.env | {"SHOWN": str(shown), "SSH_ASKPASS_PROMPT": "confirm",
                                       "X_ASKPASS_DIALOG": str(self.stubs / "dialog")} | env)
        return shown.read_text()

    def test_askpass_says_who_asks_for_the_key_on_macos(self):
        # As lsof prints it on a Mac. The script holds what it inherited from the agent: the listening socket and two
        # accepted ones, all under the socket's path. An ssh that git started and the shared connection to the VM
        # point at the accepted ones. What the script has as its output, and sockets between others, do not count.
        shown = self.asked("Darwin", r'''cat <<EOF
COMMAND     PID  USER   FD   TYPE             DEVICE SIZE/OFF NODE NAME
ssh-agent   600 danil    3u  unix 0x9a103d002a5d0775      0t0      /Users/danil/.local/state/dotfiles/ssh-agent/agent.sock
ssh-agent   600 danil    4u  unix 0x4cf994427074e40e      0t0      /Users/danil/.local/state/dotfiles/ssh-agent/agent.sock
bash      $X_ASKPASS_PID danil    1u  unix 0xaaa1000000000001      0t0      ->0xccc9000000000009
bash      $X_ASKPASS_PID danil    3u  unix 0x9a103d002a5d0775      0t0      /Users/danil/.local/state/dotfiles/ssh-agent/agent.sock
bash      $X_ASKPASS_PID danil    4u  unix 0x4cf994427074e40e      0t0      /Users/danil/.local/state/dotfiles/ssh-agent/agent.sock
bash      $X_ASKPASS_PID danil    5u  unix 0x5df994427074e40f      0t0      /Users/danil/.local/state/dotfiles/ssh-agent/agent.sock
ssh         700 danil    3u  unix 0xc9ab516407c65504      0t0      ->0x4cf994427074e40e
ssh         800 danil    9u  unix 0xd9ab516407c65505      0t0      ->0x5df994427074e40f
other       900 danil    4u  unix 0xccc9000000000009      0t0      ->0xaaa1000000000001
other       900 danil    7u  unix 0xddd1000000000001      0t0      ->0xddd2000000000002
EOF''')
        self.assertEqual(shown.splitlines(), [
            "Allow use of key danil@mac?", "Key fingerprint SHA256:abc.", "", "Asked by:",
            "ssh git@github.com git-receive-pack 'danilrwx/box.git'",
            "git push origin master", "  on the machine behind /Users/danil/.lima/default/ssh.sock"])

    def test_askpass_says_who_asks_for_the_key_on_linux(self):
        shown = self.asked("Linux", r'''cat <<EOF
u_str LISTEN 0 128 /run/user/1000/openssh_agent 5000 * 0 users:(("ss",pid=41,fd=3),("x-askpass",pid=$X_ASKPASS_PID,fd=3))
u_str ESTAB 0 0 /run/user/1000/openssh_agent 5001 * 6001 users:(("ss",pid=41,fd=4),("x-askpass",pid=$X_ASKPASS_PID,fd=4))
u_str ESTAB 0 0 * 6001 * 5001 users:(("ssh",pid=700,fd=3))
u_str ESTAB 0 0 * 5002 * 6002 users:(("x-askpass",pid=$X_ASKPASS_PID,fd=1))
u_str ESTAB 0 0 * 6002 * 5002 users:(("other",pid=900,fd=4))
EOF''')
        self.assertEqual(shown.splitlines()[2:], ["", "Asked by:", "ssh git@github.com git-receive-pack 'danilrwx/box.git'"])

    MUX = r'''cat <<EOF
u_str ESTAB 0 0 /run/user/1000/openssh_agent 5001 * 6001 users:(("x-askpass",pid=$X_ASKPASS_PID,fd=4))
u_str ESTAB 0 0 * 6001 * 5001 users:(("ssh",pid=801,fd=3))
EOF'''

    def test_askpass_asks_the_machine_which_program_wants_the_key(self):
        behind = "  on the machine behind ~/.ssh/box-server-abc"
        self.assertEqual(self.asked("Linux", self.MUX).splitlines()[3:], ["Asked by:", "git push origin master", behind])
        # A machine that cannot say, or does not answer in time, is still named, and the question is not held up.
        self.assertEqual(self.asked("Linux", self.MUX, THERE="silent").splitlines()[4:], ["a program", behind])
        began = time.monotonic()
        self.assertEqual(self.asked("Linux", self.MUX, THERE="hangs").splitlines()[4:], ["a program", behind])
        self.assertLess(time.monotonic() - began, 6)

    def test_askpass_adds_nothing_when_it_cannot_tell_or_was_not_asked_that(self):
        question = "Allow use of key danil@mac?\nKey fingerprint SHA256:abc."
        self.assertEqual(self.asked("Darwin", "exit 1"), question)
        self.assertEqual(self.asked("Linux", "true"), question)

    def test_kitty_is_pastel_when_light_and_foot_pastel_when_dark(self):
        self.darwin()
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        kitty = self.home / ".config/kitty"
        kitty.mkdir(parents=True)
        dark = kitty / "dark-theme.auto.conf"
        dark.write_text("# existing color scheme\n")

        self.shell("./install --configs")

        self.assertEqual((kitty / "kitty.conf").readlink(), self.home / "dotfiles/config/kitty/kitty.conf")
        light = kitty / "light-theme.auto.conf"
        self.assertIn("background #000000", dark.read_text())
        self.assertIn("background #f7f7f7", light.read_text())
        self.assertIn("foreground #000000", light.read_text())
        self.assertIn("cursor #000000\ncursor_text_color #f7f7f7", light.read_text())
        self.assertIn("selection_background #dbe4f0", light.read_text())
        for theme in (dark, light):
            self.assertEqual(sum(line.startswith("color") for line in theme.read_text().splitlines()), 16)
        archive, = (self.home / ".local/state/dotfiles/backups").iterdir()
        self.assertEqual((archive / str(dark).lstrip("/")).read_text(), "# existing color scheme\n")
        original_mtime = dark.stat().st_mtime_ns
        self.shell("./install --configs")
        self.assertEqual(dark.stat().st_mtime_ns, original_mtime)

    def test_terminal_gets_both_palettes_and_opens_in_the_current_appearance(self):
        self.darwin()
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        repo = self.home / "dotfiles"
        script = "osascript -l JavaScript lib/terminal-profile.js"
        profiles = [f"{script} Dotfiles Light {repo}/config/themes/light/pastel-light.ini Iosevka 16 1.04",
                    f"{script} Dotfiles Dark {repo}/config/foot/pastel.ini Iosevka 16 1.04"]
        for appearance, default in (("", "Dotfiles Light"), ("Dark", "Dotfiles Dark")):
            self.terminal_calls.unlink(missing_ok=True)
            self.shell("./install --configs", MAC_APPEARANCE=appearance)
            self.assertEqual(self.terminal_calls.read_text().splitlines(), profiles + [
                f"defaults write com.apple.Terminal Default Window Settings -string {default}",
                f"defaults write com.apple.Terminal Startup Window Settings -string {default}"])
