import subprocess
import tarfile
import unittest

import test_install as fixture

REPO = fixture.REPO

GOPASS = "#!/bin/sh\necho 'gopass %s (3753adc9) go1.26.0 linux arm64'\n"


class GopassInstallTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    tool = fixture.InstallerTest.tool
    stub = fixture.InstallerTest.stub

    def shell(self, script):
        return subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                              capture_output=True, text=True, timeout=10)

    def program(self, path, version):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(GOPASS % version)
        path.chmod(0o755)

    # fetch is replaced by a copy of a local archive; what it was asked for is printed.
    INSTALL = '''
. ./lib/install.sh
. ./lib/install-gopass.sh
fetch() { echo "fetch $1"; cp "$ARCHIVE" "$2"; }
install_gopass
'''

    def release(self, version):
        self.program(self.home / "release/gopass", version)
        archive = self.home / "release/gopass.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(self.home / "release/gopass", arcname="gopass")
        self.env["ARCHIVE"] = str(archive)

    def test_the_pinned_release_replaces_an_older_gopass(self):
        installed = self.home / ".local/bin/gopass"
        self.program(installed, "1.17.4")
        self.release("1.17.5")
        result = self.shell(self.INSTALL)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"^fetch https://github.com/gopasspw/gopass/releases/download/v1\.17\.5/gopass-1\.17\.5-[\w-]+\.tar\.gz\n$")
        self.assertEqual(installed.read_text(), GOPASS % "1.17.5")
        self.assertEqual([p.name for p in installed.parent.iterdir()], ["gopass"])

    def test_gopass_at_the_pinned_version_is_kept(self):
        self.program(self.home / ".local/bin/gopass", "1.17.5")
        self.release("1.17.5")
        self.assertEqual(self.shell(self.INSTALL).stdout, "")

    def test_an_archive_with_another_version_is_refused(self):
        self.release("1.17.0")
        result = self.shell(self.INSTALL)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.home / ".local/bin/gopass").exists())
        self.assertEqual(list((self.home / ".local/bin").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
