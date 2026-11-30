import subprocess
import unittest

import test_install as fixture

REPO = fixture.REPO


class NativeDevTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    tool = fixture.InstallerTest.tool
    stub = fixture.InstallerTest.stub
    run_install = fixture.InstallerTest.run_install

    def set_brew_stubs(self):
        self.tool("id", "echo 1000")
        self.tool("brew", r'''
[ -r Brewfile ] || exit 1
printf '%s\n' "$*"
''')

    def test_macos_dev_uses_the_shared_brewfile(self):
        self.set_brew_stubs()
        self.tool("uname", "echo Darwin")
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')
        self.stub("launchctl")
        self.stub("defaults")
        result = self.run_install("--dev")
        self.assertIn("bundle install --file=Brewfile --no-upgrade", result.stdout)
        self.assertTrue((self.home / ".zshrc").is_symlink())
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertEqual((self.home / ".config/k9s").readlink(), self.home / "dotfiles/dev/config/k9s")

    def test_debian_reuses_existing_brew_without_apt(self):
        self.set_brew_stubs()
        self.stub("apt-get")
        result = subprocess.run(
            ["sh", "-ec", ". ./lib/install.sh; . ./lib/install-dev-brew.sh; brew_dev debian"],
            cwd=REPO, env=self.env, text=True, capture_output=True, check=True,
        )
        self.assertEqual(result.stdout.splitlines(), ["bundle install --file=Brewfile --no-upgrade"])
        self.assertFalse(self.calls.exists())

    def test_private_submodule_uses_agent_without_key_files(self):
        script = r'''
. ./lib/install.sh
. ./lib/install-dev-brew.sh
ssh-add() { [ "$1" = -l ]; }
git() {
  case "$*" in
    "-C private symbolic-ref -q HEAD") return 0 ;;
    *) printf '%s\n' "$*" ;;
  esac
}
dev_private
'''
        result = subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(), [
            "submodule update --init --recursive --merge",
        ])
        self.assertFalse((self.home / ".ssh").exists())
