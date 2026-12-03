import subprocess
import tarfile
import unittest

import test_install as fixture

REPO = fixture.REPO


class ChatInstallTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    tool = fixture.InstallerTest.tool
    stub = fixture.InstallerTest.stub

    # The release is a local archive; what was asked of the network is printed.
    INSTALL = '''
. ./lib/install.sh
. ./lib/install-chat.sh
curl() { for o in linux darwin openbsd; do for a in amd64 arm64 armv7; do echo "abc  loop-tui_${o}_$a.tar.gz"; done; done; }
fetch() { echo "fetch $1 $3"; cp "$ARCHIVE" "$2"; }
install_loop
'''

    def shell(self):
        return subprocess.run(["sh", "-ec", self.INSTALL], cwd=REPO, env=self.env,
                              capture_output=True, text=True, timeout=10)

    def release(self, *names):
        made = self.home / "release"
        made.mkdir()
        archive = made / "loop-tui.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            for name in names:
                (made / name).write_text("#!/bin/sh\n")
                tar.add(made / name, arcname=name)
        self.env["ARCHIVE"] = str(archive)

    def test_the_latest_release_is_installed_once_and_then_left_to_update_itself(self):
        self.release("loop", "loopd")
        result = self.shell()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"^fetch https://github.com/danilrwx/loop-tui/releases/latest/download/loop-tui_\w+\.tar\.gz abc\n$")
        bin = self.home / ".local/bin"
        self.assertEqual(sorted(p.name for p in bin.iterdir()), ["loop", "loopd"])
        self.assertTrue((bin / "loop").stat().st_mode & 0o100)

        self.assertEqual(self.shell().stdout, "")

    def test_notifications_are_set_up_by_loop_itself_where_there_are_none(self):
        bin = self.home / ".local/bin"
        bin.mkdir(parents=True)
        (bin / "loop").write_text('#!/bin/sh\necho "$@"\nmkdir -p "$HOME/.config/systemd/user"\n'
                                  ': > "$HOME/.config/systemd/user/loop-tui-notifications.service"\n')
        (bin / "loop").chmod(0o755)
        self.tool("systemctl", 'echo "systemctl $*"')
        script = ". ./lib/install.sh; . ./lib/install-chat.sh; loop_notifications; loop_notifications"
        result = subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        # Once: the unit by loop itself, then where its notify-send is looked for.
        self.assertEqual(result.stdout.splitlines(), [
            f"--install-notification-service {bin}/loopd",
            "systemctl --user daemon-reload",
            "systemctl --user try-restart loop-tui-notifications.service"])
        path = self.home / ".config/systemd/user/loop-tui-notifications.service.d/path.conf"
        self.assertEqual(path.read_text(), "[Service]\nEnvironment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin\n")

    def test_an_archive_without_a_program_is_refused(self):
        self.release("loop")
        result = self.shell()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list((self.home / ".local/bin").glob(".*")), [])


if __name__ == "__main__":
    unittest.main()
