import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class DesktopScriptsTest(unittest.TestCase):
    """The menu scripts against stub tools: every stub appends its call to $CALLS."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="dotfiles-desktop-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.home = self.root / "home with spaces"
        self.bin = self.home / "dotfiles/bin"
        self.bin.mkdir(parents=True)
        for script in (REPO / "bin").iterdir():
            (self.bin / script.name).symlink_to(script)
        self.stubs = self.root / "stubs"
        self.stubs.mkdir()
        self.calls = self.root / "calls"
        self.env = dict(os.environ, HOME=str(self.home), PATH=f"{self.stubs}:/usr/bin:/bin",
                        CALLS=str(self.calls), STATE=str(self.root / "state"),
                        XDG_SESSION_TYPE="wayland", WAYLAND_DISPLAY="wayland-test")
        # The scripts look under the test home, whatever the shell running the tests has set.
        for name in ("XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
            self.env.pop(name, None)
        self.stub("notify-send")

    def stub(self, name, body=""):
        path = self.stubs / name
        path.write_text('#!/bin/sh\nprintf "%s\\n" "${0##*/} $*" >> "$CALLS"\n' + body + "\n")
        path.chmod(0o755)

    def menu(self, body):
        """Replace bin/x-menu: BODY prints the picked line."""
        menu = self.bin / "x-menu"
        menu.unlink()
        menu.write_text("#!/bin/sh\ncat > \"$CALLS.menu\"\n" + body + "\n")
        menu.chmod(0o755)

    def run_script(self, name, *args, **env):
        return subprocess.run([str(self.bin / name), *args], env=self.env | env, input="",
                              capture_output=True, text=True, timeout=10)

    def trace(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def test_theme_files_match_their_templates(self):
        result = subprocess.run([str(REPO / "config/themes/build"), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fnkeys_change_the_level_and_show_it(self):
        self.stub("wpctl", 'case $1 in get-volume) echo "Volume: 0.45$MUTED" ;; esac')
        self.stub("brightnessctl", '[ "$1" != -m ] || echo "intel,backlight,120,47%,255"')
        self.assertEqual(self.run_script("x-fnkeys", "vol-up").returncode, 0)
        self.assertEqual(self.trace(), [
            "wpctl set-mute @DEFAULT_AUDIO_SINK@ 0",
            "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 2%+",
            "wpctl get-volume @DEFAULT_AUDIO_SINK@",
            "notify-send -a fnkeys -r 9913 -t 1000 -h int:value:45 45%",
        ])
        self.calls.unlink()
        self.run_script("x-fnkeys", "mic", MUTED=" [MUTED]")
        self.assertEqual(self.trace()[0], "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle")
        self.assertEqual(self.trace()[-1], "notify-send -a fnkeys -r 9912 -t 1500 Microphone muted")
        self.calls.unlink()
        self.run_script("x-fnkeys", "bright-down")
        self.assertEqual(self.trace()[0], "brightnessctl -q set 2%-")
        self.assertEqual(self.trace()[-1], "notify-send -a fnkeys -r 9913 -t 1000 -h int:value:47 47%")
        self.assertEqual(self.run_script("x-fnkeys", "bogus").returncode, 1)

    def bluetooth(self, pick, **env):
        self.stub("bluetoothctl", r'''
case "$*" in
  show) echo "	Powered: yes" ;;
  devices) printf 'Device AA:BB:CC:00:00:01 Headphones One\nDevice AA:BB:CC:00:00:02 Mouse\n' ;;
  "devices Connected") echo "Device AA:BB:CC:00:00:01 Headphones One" ;;
  "info AA:BB:CC:00:00:01") printf '\tPaired: yes\n\tConnected: yes\n' ;;
  "info AA:BB:CC:00:00:02") printf '\tPaired: %s\n\tConnected: no\n' "${PAIRED:-yes}" ;;
  *pair*) [ "${PAIRING:-ok}" = ok ] ;;
esac
''')
        self.stub("foot")
        self.menu(f"echo '{pick}'")
        result = self.run_script("bt", **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [line for line in self.trace() if not line.startswith("bluetoothctl info")
                and line not in ("bluetoothctl show", "bluetoothctl devices", "bluetoothctl devices Connected")]

    def test_bluetooth_lists_devices_and_toggles_the_picked_one(self):
        calls = self.bluetooth("* AA:BB:CC:00:00:01 Headphones One")
        self.assertEqual(Path(str(self.calls) + ".menu").read_text().splitlines(), [
            "* AA:BB:CC:00:00:01 Headphones One", "AA:BB:CC:00:00:02 Mouse", "action: power off", "action: scan"])
        self.assertEqual(calls, ["bluetoothctl disconnect AA:BB:CC:00:00:01",
                                 "notify-send -a x-ctl -r 9912 -t 1500 Bluetooth disconnected Headphones One"])
        self.calls.unlink()
        self.assertEqual(self.bluetooth("AA:BB:CC:00:00:02 Mouse"), [
            "bluetoothctl connect AA:BB:CC:00:00:02",
            "notify-send -a x-ctl -r 9912 -t 1500 Bluetooth connected Mouse"])

    def test_bluetooth_pairs_a_new_device_or_opens_a_terminal(self):
        self.assertEqual(self.bluetooth("AA:BB:CC:00:00:02 Mouse", PAIRED="no"), [
            "bluetoothctl --agent NoInputNoOutput --timeout 20 pair AA:BB:CC:00:00:02",
            "bluetoothctl trust AA:BB:CC:00:00:02",
            "bluetoothctl connect AA:BB:CC:00:00:02",
            "notify-send -a x-ctl -r 9912 -t 1500 Bluetooth paired and connected Mouse"])
        self.calls.unlink()
        calls = self.bluetooth("AA:BB:CC:00:00:02 Mouse", PAIRED="no", PAIRING="refused")
        self.assertEqual(calls[-1], "foot --app-id x-ctl --title Bluetooth: Mouse bluetoothctl")

    def drives(self, mountpoint):
        devices = {"blockdevices": [
            {"name": "/dev/nvme0n1", "type": "disk", "rm": False, "hotplug": False, "fstype": None},
            {"name": "/dev/sdb", "type": "disk", "rm": True, "hotplug": True, "fstype": None, "children": [
                {"name": "/dev/sdb1", "pkname": "/dev/sdb", "type": "part", "rm": True, "hotplug": True,
                 "size": "32G", "label": "STICK", "fstype": "vfat", "mountpoint": mountpoint}]}]}
        (self.root / "lsblk.json").write_text(json.dumps(devices))
        self.stub("lsblk", f'cat "{self.root}/lsblk.json"')
        self.stub("udisksctl", '[ "$1" != mount ] || echo "Mounted /dev/sdb1 at /media/danil/STICK"')
        self.menu("head -1 \"$CALLS.menu\"")
        result = self.run_script("x-drives")
        self.assertEqual(result.returncode, 0, result.stderr)
        return [line for line in self.trace() if not line.startswith("lsblk")]

    def test_drives_mount_and_safely_remove(self):
        self.assertEqual(self.drives(None), [
            "udisksctl mount --no-user-interaction -b /dev/sdb1",
            "notify-send -a drives STICK /media/danil/STICK"])
        self.assertEqual(Path(str(self.calls) + ".menu").read_text(), "mount /dev/sdb1 32G STICK \n")
        self.calls.unlink()
        self.assertEqual(self.drives("/media/danil/STICK"), [
            "udisksctl unmount --no-user-interaction -b /dev/sdb1",
            "udisksctl power-off --no-user-interaction -b /dev/sdb",
            "notify-send -a drives STICK unmounted, can be pulled out"])

    def openvpn(self, *args):
        """openvpn-client units as a file holding the connected profile's name."""
        profiles = self.home / ".config/dotfiles/vpn/openvpn"
        profiles.mkdir(parents=True, exist_ok=True)
        installed = self.root / "client"
        installed.mkdir(exist_ok=True)
        for name in ("home", "work"):
            (profiles / f"{name}.ovpn").touch()
            (installed / f"{name}.conf").touch()
        self.stub("systemctl", r'''
case "$*" in
  list-units*) [ ! -s "$STATE" ] || echo "openvpn-client@$(cat "$STATE").service loaded active running OpenVPN" ;;
  show*) [ ! -s "$STATE" ] || echo "Initialization Sequence Completed" ;;
  is-active*) [ -s "$STATE" ] ;;
esac
''')
        self.stub("doas", r'''
unit=${3#openvpn-client@}
case $2 in start) printf '%s' "${unit%.service}" > "$STATE" ;; stop) : > "$STATE" ;; esac
''')
        return self.run_script("vpn-openvpn", *args, OPENVPN_CLIENT_DIR=str(installed))

    def test_openvpn_connects_one_profile_at_a_time(self):
        self.assertEqual(self.openvpn("status").stdout, "off\n")
        self.assertEqual(self.openvpn("list").stdout, "home\nwork\n")
        self.assertEqual(self.openvpn("on", "work").returncode, 0)
        self.assertEqual(self.openvpn("status").stdout, "work\n")
        self.assertEqual(self.openvpn("list").stdout, "work\nhome\n")
        self.assertEqual(self.openvpn("on", "home").returncode, 0)
        self.assertEqual(self.openvpn("off").returncode, 0)
        self.assertEqual(self.openvpn("status").stdout, "off\n")
        self.assertEqual([line for line in self.trace() if line.startswith("doas")], [
            "doas /usr/bin/systemctl start openvpn-client@work.service",
            "doas /usr/bin/systemctl stop openvpn-client@work.service",
            "doas /usr/bin/systemctl start openvpn-client@home.service",
            "doas /usr/bin/systemctl stop openvpn-client@home.service",
        ])
        missing = self.openvpn("on", "nope")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("no profile", missing.stderr)

    def vless(self, *args, **env):
        self.stub("systemctl")
        self.stub("gsettings")
        self.stub("curl", r'''
case "$*" in
  *"GET"*"/configs"*) echo "{\"tun\":{\"enable\":${TUN:-false}},\"mode\":\"rule\"}" ;;
  *"GET"*"/proxies/PROXY"*) echo '{"now":"Server One","all":["Server Two","Server One"]}' ;;
esac
[ "${API:-up}" = up ]
''')
        return self.run_script("vpn-vless", *args, **env)

    def test_vless_reports_and_switches_through_the_api(self):
        self.assertEqual(self.vless("status", API="down").stdout, "off\n")
        self.assertEqual(self.vless("status").stdout, "proxy rule Server One\n")
        self.assertEqual(self.vless("status", TUN="true").stdout, "tun rule Server One\n")
        self.assertEqual(self.vless("profile").stdout, "Server One\nServer Two\n")
        self.calls.unlink()
        self.assertEqual(self.vless("on", "proxy").returncode, 0)
        calls = self.trace()
        self.assertEqual(calls[0], "systemctl --user start mihomo.service")
        self.assertIn("gsettings set org.gnome.system.proxy mode manual", calls)
        self.assertIn("gsettings set org.gnome.system.proxy.socks port 7890", calls)
        self.assertTrue(any("-X DELETE" in line and line.endswith("/connections") for line in calls))
        self.calls.unlink()
        failed = self.vless("on", "tun")
        self.assertEqual(failed.returncode, 1)
        self.assertIn("TUN did not come up", failed.stderr)
        self.assertIn("systemctl --user stop mihomo.service", self.trace())
        self.calls.unlink()
        self.assertEqual(self.vless("off").returncode, 0)
        self.assertEqual(self.trace(), ["gsettings set org.gnome.system.proxy mode none",
                                        "systemctl --user stop mihomo.service"])

    def test_vless_build_merges_the_hosts_servers_and_keeps_the_config_private(self):
        yq = self.home / ".local/bin/yq"
        yq.parent.mkdir(parents=True)
        yq.write_text('#!/bin/sh\nprintf "secret: %s\\nfiles: %s %s\\n" "$SECRET" "$3" "$4"\n')
        yq.chmod(0o755)
        self.assertEqual(self.run_script("vpn-vless", "build").returncode, 0)
        config = self.home / ".config/mihomo/config.yaml"
        secret = (self.home / ".config/mihomo/secret").read_text().strip()
        self.assertGreaterEqual(len(secret), 32)
        self.assertEqual(config.read_text().splitlines(), [
            f"secret: {secret}",
            f"files: {self.home}/dotfiles/config/mihomo/base.yaml {self.home}/.config/dotfiles/vpn/mihomo/desktop.yaml"])
        self.assertEqual(config.stat().st_mode & 0o077, 0)
        self.assertEqual(self.run_script("vpn-vless", "build").returncode, 0)
        self.assertEqual((self.home / ".config/mihomo/secret").read_text().strip(), secret)


if __name__ == "__main__":
    unittest.main()
