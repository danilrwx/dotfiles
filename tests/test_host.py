import stat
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
        ours = "Include ~/.ssh/dotfiles-confirm.conf\nInclude ~/.ssh/config.d/*.conf\n"
        self.assertEqual(config.read_text(), ours + previous)
        self.assertEqual(stat.S_IMODE((config.parent / "config.d").stat().st_mode), 0o700)
        self.assertEqual((config.parent / "dotfiles-confirm.conf").read_text(), "AddKeysToAgent confirm\n")
        backups = list((self.home / ".local/state/dotfiles/backups").glob("*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / str(config).lstrip("/")).read_text(), previous)

    def test_ssh_config_from_before_config_d_gets_the_line_in_its_place(self):
        config = self.home / ".ssh/config"
        config.parent.mkdir()
        rest = "Include ~/.ssh/other\nHost workstation\n    HostName workstation.example\n"
        config.write_text("Include ~/.ssh/dotfiles-confirm.conf\n" + rest)
        script = '. ./lib/install.sh; . ./lib/install-host-ssh.sh; ssh_confirm_config'
        subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env, text=True, capture_output=True, check=True)
        ours = "Include ~/.ssh/dotfiles-confirm.conf\nInclude ~/.ssh/config.d/*.conf\n"
        self.assertEqual(config.read_text(), ours + rest)

    def test_the_vm_reads_config_d_and_nothing_else_of_ours(self):
        script = '. ./lib/install.sh; . ./lib/install-host-ssh.sh; ssh_vm_config; ssh_vm_config'
        subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env, text=True, capture_output=True, check=True)
        self.assertEqual((self.home / ".ssh/config").read_text(), "Include ~/.ssh/config.d/*.conf\n")
        self.assertFalse((self.home / ".ssh/dotfiles-confirm.conf").exists())
        self.assertFalse((self.home / ".local/state/dotfiles/backups").exists())

    def shell(self, script, **env):
        return subprocess.run(["sh", "-ec", script], cwd=self.home / "dotfiles", env=self.env | env,
                              text=True, capture_output=True, check=True, timeout=10)

    def checkout(self):
        """A checkout of our own: the real one may or may not have the private submodule."""
        repo = self.root / "repo"
        if not repo.exists():
            repo.mkdir()
            for name in ("lib", "config", "bin"):
                (repo / name).symlink_to(REPO / name)
            (self.home / "dotfiles").unlink()
            (self.home / "dotfiles").symlink_to(repo)
        return repo

    def private_repo(self):
        """A checkout whose private submodule has VPN profiles."""
        repo = self.checkout()
        vpn = repo / "private/config/openvpn"
        vpn.mkdir(parents=True)
        (vpn / "work.ovpn").write_text("client\nauth-user-pass\nremote vpn.example 1194\n")
        (vpn / "work.auth").write_text("user\nsecret\n")
        (vpn / "bad name.ovpn").write_text("client\n")
        return repo

    def test_admin_prefers_doas_on_debian_once_it_permits_the_user(self):
        script = r'''
. ./lib/install.sh
platform=debian
sudo() { echo "sudo $*"; }
doas() { if [ "$1" = -C ]; then echo "$DOAS_ANSWER"; else echo "doas $*"; fi; }
admin apt-get update
'''
        for answer, expected in (("permit", "doas"), ("permit nopass", "doas"), ("deny", "sudo"), ("", "sudo")):
            with self.subTest(answer=answer):
                self.assertEqual(self.shell(script, DOAS_ANSWER=answer).stdout, f"{expected} apt-get update\n")

    def test_doas_conf_permits_the_user_and_the_openvpn_units(self):
        self.private_repo()
        script = r'''
. ./lib/install.sh
. ./lib/install-base.sh
id() { echo danil; }
doas() { [ "$1" = -C ] && [ -s "$2" ]; }
put() { echo "put $1 $2"; cat "$3"; }
debian_doas $MODE
'''
        host = self.shell(script, MODE="persist vpn").stdout.splitlines()
        self.assertEqual(host[0], "put /etc/doas.conf 644")
        self.assertEqual(host[2:], [
            "permit persist danil",
            "permit nopass danil cmd /usr/bin/systemctl args start openvpn-client@work.service",
            "permit nopass danil cmd /usr/bin/systemctl args stop openvpn-client@work.service",
        ])
        self.assertEqual(self.shell(script, MODE="nopass").stdout.splitlines()[2:], ["permit nopass danil"])

    def test_vpn_clients_are_installed_only_for_private_profiles(self):
        script = r'''
. ./lib/install.sh
. ./lib/install-vpn.sh
admin() {
  printf 'admin %s\n' "$*"
  case $1 in
    cmp) return 1 ;;
    install) if [ "$6" = "$CONF" ]; then cat "$5"; fi ;;
  esac
}
dpkg() { echo arm64; }
vpn_binary() { echo "binary $1 $3 ${5##*/}"; }
user_systemctl() { echo "systemctl $*"; }
debian_vpn
'''
        self.checkout()
        self.assertEqual(self.shell(script).stdout, "")

        repo = self.private_repo()
        calls = self.shell(script, CONF="/etc/openvpn/client/work.conf").stdout
        self.assertIn("admin apt-get install -y --no-install-recommends openvpn openvpn-systemd-resolved\n", calls)
        self.assertIn("admin install -D -m 600 private/config/openvpn/work.auth /etc/openvpn/client/work.auth\n", calls)
        self.assertIn("client\nremote vpn.example 1194\nauth-user-pass /etc/openvpn/client/work.auth\n", calls)
        self.assertIn("up /etc/openvpn/update-systemd-resolved\n", calls)
        self.assertNotIn("bad name.conf", calls)
        self.assertNotIn("mihomo", calls)

        (repo / "private/config/mihomo").mkdir()
        (repo / "private/config/mihomo/desktop.yaml").write_text("proxies: []\n")
        calls = self.shell(script, CONF="").stdout.splitlines()
        self.assertEqual(calls[:2], ["binary mihomo v1.19.32 mihomo-linux-arm64-v1.19.32.gz",
                                     "binary yq v4.54.3 yq_linux_arm64"])
        self.assertIn(f"admin /usr/sbin/setcap cap_net_admin,cap_net_bind_service+ep {self.home}/.local/bin/mihomo", calls)
        self.assertIn("systemctl daemon-reload", calls)
        unit = self.home / ".config/systemd/user/mihomo.service"
        self.assertEqual(unit.readlink(), self.home / "dotfiles/config/systemd/mihomo.service")
