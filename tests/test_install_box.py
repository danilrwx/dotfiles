import subprocess
import tarfile
import unittest

import test_install as fixture

REPO = fixture.REPO

BOX = "#!/bin/sh\necho 'box v%s'\n"


class BoxInstallTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    tool = fixture.InstallerTest.tool
    stub = fixture.InstallerTest.stub

    def shell(self, script):
        return subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                              capture_output=True, text=True, timeout=10)

    def program(self, path, version):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(BOX % version)
        path.chmod(0o755)

    # fetch is replaced by a copy of a local archive; what it was asked for is printed.
    INSTALL = '''
. ./lib/install.sh
. ./lib/install-box.sh
fetch() { echo "fetch $1"; cp "$ARCHIVE" "$2"; }
install_box
'''

    def release(self, version):
        self.program(self.home / "release/box", version)
        archive = self.home / "release/box.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(self.home / "release/box", arcname="box")
        self.env["ARCHIVE"] = str(archive)

    def test_the_pinned_release_replaces_an_older_box(self):
        installed = self.home / ".local/bin/box"
        self.program(installed, "0.2.0")
        self.release("0.2.1")
        result = self.shell(self.INSTALL)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"^fetch https://github.com/danilrwx/box/releases/download/v0\.2\.1/box_\w+\.tar\.gz\n$")
        self.assertEqual(installed.read_text(), BOX % "0.2.1")
        self.assertEqual([p.name for p in installed.parent.iterdir()], ["box"])

    def test_box_at_the_pinned_version_is_kept(self):
        self.program(self.home / ".local/bin/box", "0.2.1")
        self.release("0.2.1")
        self.assertEqual(self.shell(self.INSTALL).stdout, "")

    def test_an_archive_with_another_version_is_refused(self):
        self.release("0.1.0")
        result = self.shell(self.INSTALL)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.home / ".local/bin/box").exists())
        self.assertEqual(list((self.home / ".local/bin").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
