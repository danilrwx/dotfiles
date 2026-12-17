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
                        XDG_CURRENT_DESKTOP="labwc", XDG_SESSION_TYPE="wayland", WAYLAND_DISPLAY="wayland-test")
        # The scripts look under the test home, whatever the shell running the tests has set.
        for name in ("XDG_CONFIG_HOME", "XDG_STATE_HOME"):
            self.env.pop(name, None)
        self.run_dir = self.root / "run"
        self.env["XDG_RUNTIME_DIR"] = str(self.run_dir)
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

    def bspwm(self):
        self.env.update(XDG_CURRENT_DESKTOP="bspwm", XDG_SESSION_TYPE="x11", DISPLAY=":1", WAYLAND_DISPLAY="")

    def test_bspwm_lock_requests_the_session_locker(self):
        self.bspwm()
        self.stub("loginctl", "exit 7")
        self.stub("swaylock")
        self.assertEqual(self.run_script("x-lock").returncode, 7)
        self.assertEqual(self.trace(), ["loginctl lock-session"])

    def test_clip_uses_the_session_clipboard_when_both_displays_are_set(self):
        self.stub("wl-copy")
        self.stub("xclip")
        self.assertEqual(self.run_script("clip", "-t", "image/png", DISPLAY=":1").returncode, 0)
        self.bspwm()
        result = self.run_script("clip", "--desktop", "-t", "image/png", WAYLAND_DISPLAY="wayland-test")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.trace(), ["wl-copy -t image/png", "xclip -selection clipboard -i -t image/png"])

    def test_pomera_theme_menu_and_toggle(self):
        (self.home / "dotfiles/config").symlink_to(REPO / "config")
        themes = self.home / "dotfiles/config/pomera/themes"
        active = self.home / ".config/dotfiles/theme"
        active.parent.mkdir(parents=True)
        active.symlink_to(themes / "light")
        for tool in ("pgrep", "labwc", "dunstctl"):
            self.stub(tool)
        self.menu('case $1 in ctl) echo theme ;; theme) echo dark ;; esac')
        result = self.run_script("x-settings")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(active.readlink(), themes / "dark")
        self.assertIn("dunstctl reload", self.trace())
        self.assertIn("labwc --reconfigure", self.trace())
        result = self.run_script("x-theme", "toggle")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(active.readlink(), themes / "light")

    def test_theme_files_match_their_templates(self):
        result = subprocess.run([str(REPO / "config/themes/build"), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fnkeys_change_the_level_and_show_it(self):
        self.stub("wpctl", 'case $1 in get-volume) echo "Volume: 0.45$MUTED" ;; esac')
        self.stub("brightnessctl", '[ "$1" != -m ] || echo "intel,backlight,120,47%,255"')
        self.assertEqual(self.run_script("x-media-keys", "vol-up").returncode, 0)
        self.assertEqual(self.trace(), [
            "wpctl set-mute @DEFAULT_AUDIO_SINK@ 0",
            "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 2%+",
            "wpctl get-volume @DEFAULT_AUDIO_SINK@",
            "notify-send -a fnkeys -r 9913 -t 1000 -h int:value:45 45%",
        ])
        self.calls.unlink()
        self.run_script("x-media-keys", "mic", MUTED=" [MUTED]")
        self.assertEqual(self.trace()[0], "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle")
        self.assertEqual(self.trace()[-1], "notify-send -a fnkeys -r 9912 -t 1500 Microphone muted")
        self.calls.unlink()
        self.run_script("x-media-keys", "bright-down")
        self.assertEqual(self.trace()[0], "brightnessctl -q set 2%-")
        self.assertEqual(self.trace()[-1], "notify-send -a fnkeys -r 9913 -t 1000 -h int:value:47 47%")
        self.assertEqual(self.run_script("x-media-keys", "bogus").returncode, 1)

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
        result = self.run_script("x-bluetooth", **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [line for line in self.trace() if not line.startswith("bluetoothctl info")
                and line not in ("bluetoothctl show", "bluetoothctl devices", "bluetoothctl devices Connected")]

    def test_bluetooth_lists_devices_and_toggles_the_picked_one(self):
        calls = self.bluetooth("* AA:BB:CC:00:00:01 Headphones One")
        self.assertEqual(Path(str(self.calls) + ".menu").read_text().splitlines(), [
            "* AA:BB:CC:00:00:01 Headphones One", "AA:BB:CC:00:00:02 Mouse", "action: power off", "action: scan"])
        self.assertEqual(calls, ["bluetoothctl disconnect AA:BB:CC:00:00:01",
                                 "notify-send -a x-settings -r 9912 -t 1500 Bluetooth disconnected Headphones One"])
        self.calls.unlink()
        self.assertEqual(self.bluetooth("AA:BB:CC:00:00:02 Mouse"), [
            "bluetoothctl connect AA:BB:CC:00:00:02",
            "notify-send -a x-settings -r 9912 -t 1500 Bluetooth connected Mouse"])

    def test_bluetooth_pairs_a_new_device_or_opens_a_terminal(self):
        self.assertEqual(self.bluetooth("AA:BB:CC:00:00:02 Mouse", PAIRED="no"), [
            "bluetoothctl --agent NoInputNoOutput --timeout 20 pair AA:BB:CC:00:00:02",
            "bluetoothctl trust AA:BB:CC:00:00:02",
            "bluetoothctl connect AA:BB:CC:00:00:02",
            "notify-send -a x-settings -r 9912 -t 1500 Bluetooth paired and connected Mouse"])
        self.calls.unlink()
        calls = self.bluetooth("AA:BB:CC:00:00:02 Mouse", PAIRED="no", PAIRING="refused")
        self.assertEqual(calls[-1], "foot --app-id x-settings --title Bluetooth: Mouse bluetoothctl")

    def test_bspwm_bluetooth_pairing_uses_xterm_options(self):
        self.bspwm()
        self.stub("terminal", '[ "$#" = 4 ]')
        terminal = self.home / ".config/bspwm/terminal"
        terminal.parent.mkdir(parents=True)
        terminal.symlink_to(self.stubs / "terminal")
        calls = self.bluetooth("AA:BB:CC:00:00:02 Mouse", PAIRED="no", PAIRING="refused")
        self.assertEqual(calls[-1], "terminal -title Bluetooth: Mouse -e bluetoothctl")

    def drives(self, mountpoint, label="STICK"):
        devices = {"blockdevices": [
            {"name": "/dev/nvme0n1", "type": "disk", "rm": False, "hotplug": False, "fstype": None},
            {"name": "/dev/sdb", "type": "disk", "rm": True, "hotplug": True, "fstype": None, "children": [
                {"name": "/dev/sdb1", "pkname": "/dev/sdb", "type": "part", "rm": True, "hotplug": True,
                 "size": "32G", "label": label, "fstype": "vfat", "mountpoint": mountpoint}]}]}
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
        self.assertEqual(self.drives("/media/danil/STICK", label=r"STICK\Work"), [
            "udisksctl unmount --no-user-interaction -b /dev/sdb1",
            "udisksctl power-off --no-user-interaction -b /dev/sdb",
            r"notify-send -a drives STICK\Work unmounted, can be pulled out"])

    def test_sound_menu_passes_the_id_of_the_selected_device(self):
        devices = [
            {"type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"},
             "metadata": [{"key": "default.audio.sink", "value": {"name": "speaker"}}]},
        ]
        for node_id, name, label in ((12, "speaker", "Speakers"), (34, "headset", "USB\tHeadset")):
            devices.append({"type": "PipeWire:Interface:Node", "id": node_id,
                            "info": {"props": {"media.class": "Audio/Sink", "node.name": name, "node.nick": label}}})
        dump = self.root / "pw-dump.json"
        dump.write_text(json.dumps(devices))
        self.stub("pw-dump", f'cat "{dump}"')
        self.stub("wpctl")
        self.menu('case "$1" in ctl) echo output ;; output) sed -n "2p" "$CALLS.menu" ;; esac')
        result = self.run_script("x-settings")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(str(self.calls) + ".menu").read_text().splitlines(),
                         ["* Speakers", "  USB\tHeadset"])
        self.assertIn("wpctl set-default 34", self.trace())
        self.assertIn("notify-send -a fnkeys -r 9912 -t 1500 Sound output USB\tHeadset", self.trace())

    def test_headset_menu_switches_profiles_with_a_pipe_in_the_name(self):
        headset = {
            "type": "PipeWire:Interface:Device",
            "id": 23,
            "info": {
                "props": {"device.api": "bluez5", "device.description": "Headset | USB"},
                "params": {"EnumProfile": [
                    {"name": "a2dp-sink", "priority": 20, "index": 1},
                    {"name": "a2dp-sink-sbc_xq", "priority": 10, "index": 0},
                    {"name": "headset-head-unit", "priority": 10, "index": 2},
                    {"name": "headset-head-unit-msbc", "priority": 20, "index": 3},
                ]},
            },
        }
        dump = self.root / "pw-dump.json"
        self.stub("pw-dump", f'cat "{dump}"')
        self.stub("wpctl")
        self.menu("echo headset")
        for current, index, mode in [
            ("headset-head-unit", 0, "headphones"),
            ("a2dp-sink", 3, "handsfree"),
        ]:
            with self.subTest(current=current):
                headset["info"]["params"]["Profile"] = [{"name": current}]
                dump.write_text(json.dumps([headset]))
                self.calls.unlink(missing_ok=True)
                result = self.run_script("x-settings")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"wpctl set-profile 23 {index}", self.trace())
                self.assertIn(f"notify-send -a fnkeys -r 9912 -t 1500 Headset Headset | USB: {mode}", self.trace())

    def test_menu_uses_the_generated_light_colors(self):
        (self.home / "dotfiles/config").symlink_to(REPO / "config", target_is_directory=True)
        self.stub("wmenu")
        result = self.run_script("x-menu", "test")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-N ffffff -n 000000 -S d6d6d6 -s 000000 -M d6d6d6 -m 000000", self.trace()[-1])

    def test_bspwm_menu_passes_rows_and_colors_to_dmenu(self):
        self.bspwm()
        (self.home / "dotfiles/config").symlink_to(REPO / "config", target_is_directory=True)
        self.stub("dmenu", "exit 1")
        result = self.run_script("x-menu", "pick one", "15")
        self.assertEqual(result.returncode, 1)
        self.assertIn("dmenu -i -p pick one -l 15", self.trace()[0])
        self.assertIn("-nb #ffffff -nf #000000 -sb #d6d6d6 -sf #000000", self.trace()[0])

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
        # Shells learn of the proxy from this file, and a program started from one uses it.
        proxy_env = self.run_dir / "mihomo/proxy.env"
        told = subprocess.run(["sh", "-c", '. "$1"; echo "$HTTPS_PROXY $https_proxy $ALL_PROXY $NO_PROXY"', "sh", str(proxy_env)],
                              text=True, capture_output=True, check=True).stdout
        self.assertEqual(told, "http://127.0.0.1:7890 http://127.0.0.1:7890 http://127.0.0.1:7890 localhost,127.0.0.0/8,::1\n")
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
        self.assertFalse(proxy_env.exists())

    def test_vless_proxy_needs_no_desktop(self):
        """In the VM there is no gsettings: the file for the shells is the whole of it."""
        self.vless("status")
        (self.stubs / "gsettings").unlink()
        self.assertEqual(self.run_script("vpn-vless", "on", "proxy").returncode, 0)
        proxy_env = self.run_dir / "mihomo/proxy.env"
        self.assertIn("export HTTPS_PROXY=http://127.0.0.1:7890\n", proxy_env.read_text())
        self.assertEqual(self.run_script("vpn-vless", "off").returncode, 0)
        self.assertFalse(proxy_env.exists())
        self.assertFalse(any("gsettings" in line for line in self.trace()))

    def test_bashrc_follows_the_proxy_file(self):
        hook = (REPO / ".bashrc").read_text()
        hook = hook[hook.index("_proxy_env() {"):hook.index('PROMPT_COMMAND="_proxy_env;')]
        proxy_env = self.run_dir / "mihomo/proxy.env"
        proxy_env.parent.mkdir(parents=True)
        script = hook + f'''
show() {{ echo "${{HTTPS_PROXY-none}} ${{no_proxy-none}}"; }}
_proxy_env; show
echo "export HTTPS_PROXY=http://127.0.0.1:7890 no_proxy=localhost" > "{proxy_env}"
_proxy_env; show
false; _proxy_env; echo "rc=$?"
rm "{proxy_env}"
_proxy_env; show
'''
        out = subprocess.run(["bash", "-c", script], env=self.env, text=True, capture_output=True, check=True).stdout
        self.assertEqual(out.splitlines(), ["none none", "http://127.0.0.1:7890 localhost", "rc=1", "none none"])

    def test_vless_build_merges_the_machines_servers_and_keeps_the_config_in_memory(self):
        yq = self.home / ".local/bin/yq"
        yq.parent.mkdir(parents=True)
        yq.write_text('#!/bin/sh\nprintf "secret: %s\\nfiles: %s %s\\n" "$SECRET" "$3" "$4"\n')
        yq.chmod(0o755)
        # Without servers there is nothing to run, and that is said.
        missing = self.run_script("vpn-vless", "build")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("no servers at", missing.stderr)
        servers = self.home / ".config/dotfiles/vpn/mihomo/servers.yaml"
        servers.parent.mkdir(parents=True)
        servers.write_text("proxies: []\n")
        self.assertEqual(self.run_script("vpn-vless", "build").returncode, 0)
        config = self.run_dir / "mihomo/config.yaml"
        self.assertFalse((self.home / ".config/mihomo/config.yaml").exists())
        secret = (self.home / ".config/mihomo/secret").read_text().strip()
        self.assertGreaterEqual(len(secret), 32)
        self.assertEqual(config.read_text().splitlines(), [
            f"secret: {secret}",
            f"files: {self.home}/dotfiles/config/mihomo/base.yaml {self.home}/.config/dotfiles/vpn/mihomo/servers.yaml"])
        self.assertEqual(config.stat().st_mode & 0o077, 0)
        self.assertEqual(self.run_script("vpn-vless", "build").returncode, 0)
        self.assertEqual((self.home / ".config/mihomo/secret").read_text().strip(), secret)

    def chat(self, *args, **env):
        return self.run_script("tmux-chat", *args, XDG_RUNTIME_DIR=str(self.root / "run"), **env)

    def messengers(self):
        for name in "telega", "loop":
            program = self.home / ".local/bin" / name
            program.parent.mkdir(parents=True, exist_ok=True)
            program.write_text("#!/bin/sh\n")
            program.chmod(0o755)

    def test_the_status_line_counts_what_the_messengers_have_unread(self):
        chat = self.root / "run/chat"
        chat.mkdir(parents=True)
        status = lambda: self.chat("status").stdout
        # Not installed: not a word. Installed and not running: a question.
        self.assertEqual(status(), "")
        self.messengers()
        self.assertEqual(status(), " tg ? loop ?")
        (chat / "telega").write_text("3 1\n")
        (chat / "loop").write_text("5 0\n")
        self.assertEqual(status(), " tg 3 #[blink]@1#[noblink] loop 5")
        (chat / "loop").write_text("0 0\n")
        self.assertEqual(status(), " tg 3 #[blink]@1#[noblink]")
        # A file nobody writes any more is a program that is gone.
        old = (chat / "telega").stat().st_mtime - 600
        os.utime(chat / "telega", (old, old))
        self.assertEqual(status(), " tg ?")

    def test_the_messengers_run_in_a_session_of_their_own_and_a_key_goes_there(self):
        self.stub("tmux", '''case $1 in
  has-session) [ -n "$WINDOWS" ] ;;
  list-windows) printf '%s\\n' $WINDOWS ;;
  display-message) echo /tmp/socket ;;
esac''')
        self.messengers()
        run = self.root / "run"
        # A non-interactive login must still pass box's tools to both programs.
        login = lambda name: f"""exec "${{SHELL:-/bin/sh}}" -lc 'export PATH="$HOME/.local/bin:$PATH"; exec "$0"' '{self.home}/.local/bin/{name}'"""
        self.assertEqual(self.chat("start", WINDOWS="").returncode, 0)
        self.assertIn(f"tmux new-session -d -s chat -n telega -e TUI_CHAT_STATUS_FILE={run}/chat/telega -e TELEGA_REACTIONS=emoji -e TUI_QUIT_COMMAND={self.home}/dotfiles/bin/tmux-chat back " + login("telega"),
                      self.trace())
        self.assertIn("tmux set-option -t =chat: status off", self.trace())
        # Only what is missing is started.
        self.calls.unlink()
        self.assertEqual(self.chat("start", WINDOWS="telega").returncode, 0)
        self.assertEqual([line for line in self.trace() if "new-" in line],
                         [f"tmux new-window -d -t =chat: -n loop -e TUI_CHAT_STATUS_FILE={run}/chat/loop -e TELEGA_REACTIONS=emoji -e TUI_QUIT_COMMAND={self.home}/dotfiles/bin/tmux-chat back " + login("loop")])

        both = dict(WINDOWS="telega loop")
        # From anywhere else: that client is switched to the messenger.
        self.assertEqual(self.chat("toggle", "loop", "main", "vim", "/dev/pts/1", **both).returncode, 0)
        self.assertEqual(self.trace()[-2:], [
            "tmux select-window -t =chat:loop",
            "tmux switch-client -c /dev/pts/1 -t =chat:"])
        # There: the other key changes the program, the same one goes back, and so does q.
        self.assertEqual(self.chat("toggle", "telega", "chat", "loop", "/dev/pts/2", **both).returncode, 0)
        self.assertEqual(self.trace()[-1], "tmux select-window -t =chat:telega")
        self.assertEqual(self.chat("toggle", "telega", "chat", "telega", "/dev/pts/2", **both).returncode, 0)
        self.assertEqual(self.trace()[-1], "tmux switch-client -c /dev/pts/2 -l")
        self.assertEqual(self.chat("back").returncode, 0)
        self.assertEqual(self.trace()[-1], "tmux switch-client -l")

    def test_mutt_is_given_the_mailboxes_that_have_a_password(self):
        env = dict(MAIL_WORK_USER="me@example.org", MAIL_WORK_PASS="secret one",
                   MAIL_HOME_USER="home@ya.ru",  # no password: not for this machine
                   MAIL_LISTS_USER="lists@ya.ru", MAIL_LISTS_PASS="secret two",
                   MAIL_LISTS_IMAP="imap.example.net", MAIL_LISTS_SMTP="smtp.example.net:587",
                   MAIL_NAME="Somebody")
        made = self.run_script("mutt-accounts", **env)
        self.assertEqual(made.returncode, 0, made.stderr)
        text = made.stdout
        # The passwords are named, never written.
        self.assertNotIn("secret", text)
        self.assertIn("""account-hook 'imaps://me%40example.org@imap.yandex.ru' 'set imap_user="me@example.org" imap_pass="$MAIL_WORK_PASS"'""", text)
        self.assertIn('macro index,pager <f2> "<change-folder>imaps://me%40example.org@imap.yandex.ru/INBOX<enter>"', text)
        self.assertIn('macro index,pager <f4> "<change-folder>imaps://lists%40ya.ru@imap.example.net/INBOX<enter>"', text)
        self.assertIn('smtp_url="smtps://lists%40ya.ru@smtp.example.net:587" smtp_pass="$MAIL_LISTS_PASS"', text)
        self.assertNotIn("home", text)
        self.assertIn('set realname="$MAIL_NAME"', text)
        # mutt opens the first of them, and only that one is set at the start.
        start = [line for line in text.splitlines() if line.startswith("set folder=")]
        self.assertEqual(len(start), 1)
        self.assertIn("me%40example.org", start[0])

        # What is not an address or a host does not get into mutt's own language.
        for bad in dict(MAIL_WORK_USER='me"; push q@x'), dict(MAIL_WORK_USER="nobody"), dict(MAIL_WORK_IMAP="host' x"):
            made = self.run_script("mutt-accounts", **(env | bad))
            self.assertNotIn("# work", made.stdout)
            self.assertIn("MAIL_WORK", made.stderr)
            self.assertIn("# lists", made.stdout)

    def test_mutt_takes_missing_passwords_from_the_store_and_runs_the_real_one(self):
        self.stub("gopass", 'case $3 in mail/home) echo from-the-store ;; *) exit 1 ;; esac')
        real = self.root / "realbin"
        real.mkdir()
        (real / "mutt").write_text('#!/bin/sh\necho "args: $*"\necho "work: ${MAIL_WORK_PASS:-}"\n'
                                   'echo "home: ${MAIL_HOME_PASS:-}"\necho "lists: ${MAIL_LISTS_PASS:-none}"\n')
        (real / "mutt").chmod(0o755)
        path = f"{self.bin}:{real}:{self.env['PATH']}"
        ran = self.run_script("mutt", "-R", PATH=path, MAIL_WORK_USER="me@example.org", MAIL_WORK_PASS="from-box",
                              MAIL_HOME_USER="home@ya.ru", MAIL_LISTS_USER="lists@ya.ru")
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(ran.stdout.splitlines(), ["args: -R", "work: from-box", "home: from-the-store", "lists: none"])
        self.assertEqual((self.home / ".cache/mutt").stat().st_mode & 0o077, 0)
        # Asked only for the one that had none.
        self.assertEqual([line for line in self.trace() if line.startswith("gopass")],
                         ["gopass show -o mail/home", "gopass show -o mail/lists"])

    def test_bookmarks_go_into_the_policies_of_firefox(self):
        store = self.home / "private/bookmarks.json"
        store.parent.mkdir(parents=True)
        base = REPO / "etc/firefox/policies/policies.json"
        out = self.root / "policies.json"
        env = dict(BOOKMARKS_POLICIES=str(base), BOOKMARKS_FIREFOX=str(out), BOOKMARKS=str(store))
        self.assertEqual(self.run_script("firefox-bookmarks", **env).returncode, 0)
        self.assertEqual(out.read_bytes(), base.read_bytes())

        bookmarks = [
            {"Title": 'Tom \\ "Jerry"', "URL": "https://example.org/?a=1&b=2", "Placement": "menu", "Folder": "cats"},
            {"Title": "https://example.net/", "URL": "https://example.net/", "Placement": "menu"},
            {"Title": "Русский заголовок", "URL": "https://example.test/", "Placement": "menu", "Folder": "папка"},
        ]
        store.write_text(json.dumps(bookmarks, ensure_ascii=False))
        self.assertEqual(self.run_script("firefox-bookmarks", **env).returncode, 0)
        made = json.loads(out.read_text())["policies"]
        self.assertEqual(made.pop("Bookmarks"), bookmarks)
        self.assertEqual(made, json.loads(base.read_text())["policies"])

        previous = out.read_bytes()
        for invalid in ("[", "{}", "[] []"):
            with self.subTest(invalid=invalid):
                store.write_text(invalid)
                self.assertNotEqual(self.run_script("firefox-bookmarks", **env).returncode, 0)
                self.assertEqual(out.read_bytes(), previous)

    def test_bookmark_conversion_is_required_before_replacing_existing_policies(self):
        private = self.home / "dotfiles/private"
        private.mkdir(parents=True)
        (private / "bookmarks").write_text("https://example.org/ Example\n")
        base = REPO / "etc/firefox/policies/policies.json"
        out = self.root / "policies.json"
        out.write_text('{"policies":{"Bookmarks":[]}}\n')
        previous = out.read_bytes()
        result = self.run_script("firefox-bookmarks", BOOKMARKS_POLICIES=str(base), BOOKMARKS_FIREFOX=str(out))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("private/bookmarks.json", result.stderr)
        self.assertEqual(out.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
