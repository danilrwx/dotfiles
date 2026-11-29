import os
import socket
import subprocess
import unittest

import test_install as fixture

REPO = fixture.REPO


class HostTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    stub = fixture.InstallerTest.stub

    def tool(self, name, body):
        script = self.stubs / name
        script.write_text("#!/bin/sh\n" + body + "\n")
        script.chmod(0o755)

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

    def test_podman_uses_only_the_agent_directory_and_named_home_volume(self):
        # UNIX socket paths have a narrow OS limit, so use a short link name
        # to create the socket in the test home.
        sock_dir = self.home / ".local/state/dotfiles/ssh-agent"
        sock_dir.mkdir(parents=True)
        short_dir = self.root / "agent"
        short_dir.symlink_to(sock_dir, target_is_directory=True)
        with socket.socket(socket.AF_UNIX) as agent:
            agent.bind(str(short_dir / "agent.sock"))
            calls = self.root / "podman-calls"
            self.tool("podman", 'printf "%s\\n" "$@" >> "$PODMAN_CALLS"')
            self.tool("systemctl", '[ "$*" = "--user start ssh-agent.socket" ]')
            env = dict(self.env, PODMAN_CALLS=str(calls), SSH_AUTH_SOCK="/wrong/ssh-agent")
            for action in ("build", "create", "enter", "rm"):
                subprocess.run([REPO / "dev/podman", action], env=env, text=True,
                               capture_output=True, check=True)
            args = calls.read_text().splitlines()
            self.assertIn("--userns=keep-id", args)
            self.assertIn(f"UID={os.getuid()}", args)
            self.assertIn(f"{sock_dir}:/run/dotfiles-host-agent:ro", args)
            self.assertIn("SSH_AUTH_SOCK=/run/dotfiles-host-agent/agent.sock", args)
            self.assertEqual(len([item for item in args if item.startswith("dev-home:/home/")]), 1)
            self.assertNotIn("/wrong/ssh-agent", args)
            self.assertEqual(args[-4:], ["rm", "--ignore", "--force", "dev"])
