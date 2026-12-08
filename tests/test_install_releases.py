import subprocess
import tarfile
import unittest

import test_install as fixture


RELEASES = {
    "box": ("0.3.0", "box v{}", r"danilrwx/box/releases/download/v0\.3\.0/box_\w+\.tar\.gz"),
    "gopass": ("1.17.5", "gopass {} (3753adc9) go1.26.0 linux arm64",
               r"gopasspw/gopass/releases/download/v1\.17\.5/gopass-1\.17\.5-[\w-]+\.tar\.gz"),
}
INSTALL = '''
. ./lib/install.sh
. "./lib/install-$APP.sh"
fetch() { echo "fetch $1"; cp "$ARCHIVE" "$2"; }
install_"$APP"
'''


class ReleaseInstallTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    stub = fixture.InstallerTest.stub

    def install(self, app, home, archive):
        return subprocess.run(
            ["sh", "-ec", INSTALL], cwd=fixture.REPO,
            env=self.env | {"APP": app, "HOME": str(home), "ARCHIVE": str(archive)},
            capture_output=True, text=True, timeout=10,
        )

    def program(self, path, app, version):
        path.parent.mkdir(parents=True, exist_ok=True)
        banner = RELEASES[app][1].format(version)
        path.write_text(f"#!/bin/sh\necho '{banner}'\n")
        path.chmod(0o755)
        return path

    def release(self, app, version):
        executable = self.program(self.root / "release" / app, app, version)
        archive = self.root / f"{app}.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(executable, arcname=app)
        return archive

    def test_pinned_release_replaces_an_older_binary(self):
        for app, (version, _, url_pattern) in RELEASES.items():
            with self.subTest(app=app):
                home = self.home / app
                installed = self.program(home / ".local/bin" / app, app, "0.0.0")
                result = self.install(app, home, self.release(app, version))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertRegex(result.stdout, rf"^fetch https://github\.com/{url_pattern}\n$")
                self.assertEqual(installed.read_bytes(), (self.root / "release" / app).read_bytes())
                self.assertEqual(list(installed.parent.iterdir()), [installed])

    def test_binary_at_the_pinned_version_is_kept(self):
        for app, (version, _, _) in RELEASES.items():
            with self.subTest(app=app):
                home = self.home / app
                self.program(home / ".local/bin" / app, app, version)
                result = self.install(app, home, self.root / "no-download.tar.gz")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_archive_with_another_version_is_refused(self):
        for app in RELEASES:
            with self.subTest(app=app):
                home = self.home / app
                result = self.install(app, home, self.release(app, "0.0.0"))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(list((home / ".local/bin").iterdir()), [])
