import os
from pathlib import Path
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]


class PowerProfileTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="dotfiles-power-")
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.bin = root / "home with spaces/dotfiles/bin"
        self.bin.mkdir(parents=True)
        self.stubs = root / "stubs"
        self.stubs.mkdir()
        self.profile = root / "platform_profile"
        self.calls = root / "calls"
        self.env = dict(os.environ, HOME=str(self.bin.parent.parent),
                        PATH=f"{self.stubs}:/usr/bin:/bin", CALLS=str(self.calls),
                        PROFILE_FILE=str(self.profile), SELECTED="performance", XDG_CURRENT_DESKTOP="labwc")
        # Point the copy at disposable sysfs data. The installed script uses
        # the fixed kernel path even when launched with a custom environment.
        source = (REPO / "bin/x-power").read_text()
        self.script(self.bin / "x-power", source.split("\n", 1)[1].replace(
            "profile_file=/sys/firmware/acpi/platform_profile", 'profile_file="$PROFILE_FILE"'))
        self.script(self.bin / "x-menu", '''
cat >/dev/null
case $1 in ctl) echo power ;; power) echo "$SELECTED" ;; esac
''')
        self.script(self.stubs / "foot", '''
echo terminal >> "$CALLS"
[ "$1" = -- ] || exit 91
shift
exec "$@"
''')
        self.script(self.stubs / "doas", '''
printf 'doas %s\n' "$*" >> "$CALLS"
exec "$@"
''')
        self.script(self.stubs / "notify-send", 'printf "notify %s\n" "$*" >> "$CALLS"')

    def script(self, path, body):
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o755)

    def run_menu(self, **env):
        return subprocess.run([REPO / "bin/x-settings"], env=self.env | env,
                              input="\n", capture_output=True, text=True, timeout=10)

    def test_kernel_profile_is_applied_after_opening_terminal(self):
        self.profile.write_text("balanced\n")
        self.profile.with_name("platform_profile_choices").write_text("low-power balanced performance\n")
        result = self.run_menu()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.profile.read_text(), "performance\n")
        self.assertEqual(self.calls.read_text().splitlines(), [
            "terminal",
            f"doas /usr/bin/tee {self.profile}",
            "notify -a fnkeys -r 9912 -t 1500 Power profile performance",
        ])

    def test_bspwm_runs_the_profile_command_in_xterm(self):
        terminal = Path(self.env["HOME"]) / ".config/bspwm/terminal"
        terminal.parent.mkdir(parents=True)
        self.script(terminal, '[ "$1" = -e ] || exit 91\nshift\nexec "$@"')
        self.profile.write_text("balanced\n")
        self.profile.with_name("platform_profile_choices").write_text("balanced performance\n")
        result = self.run_menu(XDG_CURRENT_DESKTOP="bspwm", XDG_SESSION_TYPE="x11")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.profile.read_text(), "performance\n")
        self.assertEqual(self.calls.read_text().splitlines()[0], f"doas /usr/bin/tee {self.profile}")

    def test_current_profile_does_not_open_terminal(self):
        self.profile.write_text("balanced\n")
        self.profile.with_name("platform_profile_choices").write_text("balanced performance\n")
        result = self.run_menu(SELECTED="balanced")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.calls.exists())

    def test_running_daemon_keeps_control_of_kernel_profile(self):
        self.profile.write_text("balanced\n")
        self.profile.with_name("platform_profile_choices").write_text("balanced performance\n")
        self.script(self.stubs / "systemctl", '[ "$*" = "-q is-active power-profiles-daemon.service" ]')
        self.script(self.stubs / "powerprofilesctl", '''
case $1 in
    get) echo balanced ;;
    list) printf '  performance:\n* balanced:\n' ;;
    set) [ "$2" = performance ] ;;
esac
''')
        result = self.run_menu()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.profile.read_text(), "balanced\n")
        self.assertEqual(self.calls.read_text().splitlines()[:2], [
            "terminal", "doas powerprofilesctl set performance",
        ])
