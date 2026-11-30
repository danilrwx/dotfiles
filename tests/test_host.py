import subprocess
import unittest

import test_install as fixture

REPO = fixture.REPO


class HostTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    stub = fixture.InstallerTest.stub
    tool = fixture.InstallerTest.tool

    def test_ssh_config_keeps_user_settings_and_is_idempotent(self):
        config = self.home / ".ssh/config"
        config.parent.mkdir()
        previous = "Host workstation\n    HostName workstation.example\n"
        config.write_text(previous)
        script = r'''
. ./lib/install.sh
. ./lib/install-host-ssh.sh
ssh_confirm_config
'''
        for _ in range(2):
            subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                           text=True, capture_output=True, check=True)
        self.assertEqual(config.read_text(), "Include ~/.ssh/dotfiles-confirm.conf\n" + previous)
        self.assertEqual((config.parent / "dotfiles-confirm.conf").read_text(), "AddKeysToAgent confirm\n")
        backups = list((self.home / ".local/state/dotfiles/backups").glob("*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / str(config).lstrip("/")).read_text(), previous)
