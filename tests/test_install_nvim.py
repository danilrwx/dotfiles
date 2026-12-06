import io
import json
import subprocess
import tarfile
import unittest

import test_install as fixture

REPO = fixture.REPO


class NvimInstallTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    stub = fixture.InstallerTest.stub
    tool = fixture.InstallerTest.tool

    # GitHub's answer is $RELEASE, the archive $ARCHIVE; what was downloaded is printed.
    INSTALL = '''
. ./lib/install.sh
. ./lib/install-nvim.sh
uname() { case $1 in -s) echo Linux ;; -m) echo x86_64 ;; esac; }
curl() { cat "$RELEASE"; }
fetch() { echo "fetch $1 $3"; cp "$ARCHIVE" "$2"; }
install_nvim
'''

    def release(self, tag):
        made = self.home / f"release-{tag}"
        made.mkdir()
        (made / "release.json").write_text(json.dumps({
            "tag_name": tag,
            "assets": [
                {"name": "nvim-linux-arm64.tar.gz", "digest": "sha256:arm"},
                {"name": "nvim-linux-x86_64.tar.gz", "digest": "sha256:intel"},
            ],
        }))
        archive = made / "nvim.tar.gz"
        program = f"#!/bin/sh\necho NVIM {tag}\n".encode()
        with tarfile.open(archive, "w:gz") as tar:
            info = tarfile.TarInfo("nvim-linux-x86_64/bin/nvim")
            info.size = len(program)
            info.mode = 0o755
            tar.addfile(info, io.BytesIO(program))
        self.env["RELEASE"] = str(made / "release.json")
        self.env["ARCHIVE"] = str(archive)

    def install(self):
        return subprocess.run(["sh", "-ec", self.INSTALL], cwd=REPO, env=self.env,
                              capture_output=True, text=True, timeout=10)

    def test_the_latest_release_is_installed_and_replaced_by_a_newer_one(self):
        opt = self.home / ".local/opt/nvim"
        nvim = self.home / ".local/bin/nvim"

        self.release("v0.12.6")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("fetch https://github.com/neovim/neovim/releases/download/v0.12.6/"
                      "nvim-linux-x86_64.tar.gz intel", result.stdout)
        self.assertEqual(nvim.resolve(), opt / "v0.12.6/bin/nvim")

        # The same release again: nothing is downloaded.
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("fetch", result.stdout)

        # A newer one: the link moves, the one it replaced stays for an nvim still open.
        self.release("v0.12.7")
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(nvim.resolve(), opt / "v0.12.7/bin/nvim")
        self.assertTrue((opt / "v0.12.6").is_dir())

        # And goes with the next.
        self.release("v0.13.0")
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(sorted(p.name for p in opt.iterdir()), ["v0.12.7", "v0.13.0"])

    def test_without_github_an_installed_nvim_stays(self):
        self.release("v0.12.7")
        self.assertEqual(self.install().returncode, 0)
        self.env["RELEASE"] = str(self.home / "missing.json")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("the installed one stays", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
