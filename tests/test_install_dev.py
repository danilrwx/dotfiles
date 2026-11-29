import json
import subprocess

import unittest

import test_install as fixture

REPO = fixture.REPO


class AlpineDevTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    stub = fixture.InstallerTest.stub

    def test_alpine_prefers_apk_and_excludes_host_tools(self):
        script = r'''
. ./lib/install-base-alpine.sh
. ./lib/install-dev-alpine.sh
admin() { printf '%s\n' "$*"; }
put() { printf '%s\n' "$*"; }
alpine_dev_packages
'''
        result = subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                                capture_output=True, text=True, check=True)
        repo, command = result.stdout.splitlines()
        self.assertIn("/etc/apk/repositories.d/dotfiles-dev.list", repo)
        packages = set(command.split()[2:])
        self.assertTrue({"go", "kubectl", "github-cli", "yq-go", "procps-ng", "bubblewrap",
                         "ginkgo~2.28.1", "go-tools@edgetesting", "helm-ls@edgetesting"} <= packages)
        self.assertTrue({"docker", "openvpn", "qemu", "firefox", "rust", "cargo", "sudo"}
                        .isdisjoint(packages))

    def test_agent_settings_merge_preserves_other_hooks_and_backs_up_once(self):
        config = self.home / ".claude/settings.json"
        config.parent.mkdir()
        original = {
            "env": {"EXISTING": "yes"},
            "hooks": {"PreToolUse": [{"matcher": "Read", "hooks": []}]},
        }
        config.write_text(json.dumps(original))
        script = r'''
. ./lib/install.sh
. ./lib/install-base-alpine.sh
. ./lib/install-dev-alpine.sh
alpine_agent_config claude "$HOME/.claude/settings.json"
'''
        for _ in range(2):
            subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                           capture_output=True, text=True, check=True)
        data = json.loads(config.read_text())
        self.assertEqual(data["env"], original["env"] | {"USE_BUILTIN_RIPGREP": "0"})
        self.assertEqual(data["hooks"]["PreToolUse"][0], original["hooks"]["PreToolUse"][0])
        self.assertEqual(len(data["hooks"]["PreToolUse"]), 2)
        self.assertIn(" hook claude", data["hooks"]["PreToolUse"][1]["hooks"][0]["command"])
        archives = list((self.home / ".local/state/dotfiles/backups").glob("*"))
        self.assertEqual(len(archives), 1)
        self.assertEqual(json.loads((archives[0] / str(config).lstrip("/")).read_text()), original)

    def test_private_submodule_uses_forwarded_agent_without_key_files(self):
        script = r'''
. ./lib/install.sh
. ./lib/install-dev-alpine.sh
ssh-add() { [ "$1" = -l ]; }
git() {
  case "$*" in
    "remote get-url origin") echo https://github.com/danilrwx/dotfiles.git ;;
    "-C private symbolic-ref -q HEAD") return 0 ;;
    *) printf '%s\n' "$*" ;;
  esac
}
alpine_private
'''
        result = subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(), [
            "remote set-url origin git@github.com:danilrwx/dotfiles.git",
            "submodule update --init --recursive --merge",
        ])
        self.assertFalse((self.home / ".ssh").exists())
