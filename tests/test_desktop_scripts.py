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

    def test_the_agent_link_finds_the_agent_that_is_still_alive(self):
        import socket
        tmp = self.root / "tmp"
        link = self.home / ".local/state/dotfiles/ssh-agent/forwarded.sock"
        socks = []
        for name in "ssh-gone/agent.1", "ssh-alive/agent.2", "ssh-newer/agent.3":
            path = tmp / name
            path.parent.mkdir(parents=True)
            sock = socket.socket(socket.AF_UNIX)
            sock.bind(str(path))
            socks.append(sock)
            self.addCleanup(sock.close)
        os.utime(tmp / "ssh-alive/agent.2", (1000, 1000))
        os.utime(tmp / "ssh-newer/agent.3", (2000, 2000))
        # ssh-add answers for the two that are alive, the newer one empty.
        self.stub("ssh-add", 'case $SSH_AUTH_SOCK in *gone*) exit 2 ;; *newer*) exit 1 ;; esac')
        link.parent.mkdir(parents=True)
        link.symlink_to(tmp / "ssh-gone/agent.0")  # where the last login pointed it
        run = lambda: self.run_script("agent-link", AGENT_LINK_TMP=str(tmp))
        self.assertEqual(run().returncode, 0)
        self.assertEqual(link.readlink(), tmp / "ssh-newer/agent.3")
        # A link that is alive is left alone.
        link.unlink()
        link.symlink_to(tmp / "ssh-alive/agent.2")
        self.assertEqual(run().returncode, 0)
        self.assertEqual(link.readlink(), tmp / "ssh-alive/agent.2")
        # Nobody answers: said by the exit code, and the link is not touched.
        self.stub("ssh-add", "exit 2")
        link.unlink()
        link.symlink_to(tmp / "nowhere")
        self.assertEqual(run().returncode, 1)
        self.assertEqual(link.readlink(), tmp / "nowhere")

    def bookmarks(self, *args, **env):
        self.stub("wmenu")
        return self.run_script("bookmarks", *args, BOOKMARKS=str(self.home / "private/bookmarks"), **env)

    def opened(self):
        """What went to the browser: it is started in the background, so it may take a moment."""
        import time
        for _ in range(50):
            calls = [line for line in self.trace() if line.startswith(("xdg-open ", "firefox-esr "))]
            if calls:
                return calls
            time.sleep(0.05)
        return []

    def test_bookmarks_come_from_a_file_and_open_in_the_default_browser(self):
        store = self.home / "private/bookmarks"
        store.parent.mkdir(parents=True)
        store.write_text("# mine\n\nhttps://man.openbsd.org/style.9   OpenBSD style(9) #openbsd\n"
                         "https://example.org/a?b=1&c=2\n"
                         "https://man.openbsd.org/style.9\tthe same again\n")
        self.stub("xdg-open")
        self.menu("printf 'OpenBSD style(9) #openbsd\\thttps://man.openbsd.org/style.9\\n'")
        self.assertEqual(self.bookmarks().returncode, 0)
        self.assertEqual(self.opened(), ["xdg-open https://man.openbsd.org/style.9"])
        # One line per address, and one without a title is listed by the address itself.
        listed = Path(f"{self.calls}.menu").read_text().splitlines()
        self.assertEqual(listed, ["https://example.org/a?b=1&c=2\thttps://example.org/a?b=1&c=2",
                                  "OpenBSD style(9) #openbsd\thttps://man.openbsd.org/style.9"])

    def test_what_is_typed_and_is_not_a_bookmark_is_an_address_or_a_search(self):
        self.stub("xdg-open")
        self.menu("echo 'openbsd pledge'")
        self.assertEqual(self.bookmarks().returncode, 0)
        self.assertEqual(self.opened(), ["xdg-open https://duckduckgo.com/?q=openbsd%20pledge"])

    def test_a_bookmark_opens_in_a_window_of_its_own_when_the_browser_is_firefox(self):
        store = self.home / "private/bookmarks"
        store.parent.mkdir(parents=True)
        store.write_text("https://example.org/ Example\n")
        self.stub("xdg-open")
        self.stub("xdg-settings", "echo firefox-esr.desktop")
        self.stub("firefox-esr")
        self.menu("printf 'Example\\thttps://example.org/\\n'")
        self.assertEqual(self.bookmarks("window").returncode, 0)
        self.assertEqual(self.opened(), ["firefox-esr --new-window https://example.org/"])

    def test_a_bookmark_is_added_from_the_clipboard_once(self):
        store = self.home / "private/bookmarks"
        store.parent.mkdir(parents=True)
        store.write_text("https://example.org/ Example")
        self.stub("wl-paste", "echo https://marc.info/?l=openbsd-tech")
        self.menu("echo 'tech@ archive #openbsd'")
        self.assertEqual(self.bookmarks("add").returncode, 0)
        self.assertEqual(store.read_text(), "https://example.org/ Example\n"
                                            "https://marc.info/?l=openbsd-tech\ttech@ archive #openbsd\n")
        self.assertEqual(self.bookmarks("add").returncode, 0)
        self.assertEqual(store.read_text().count("marc.info"), 1)
        self.assertIn("notify-send -a bookmarks Bookmarks already there: https://marc.info/?l=openbsd-tech", self.trace())
        # Given on the command line, nothing is asked; and what is not an address is not added.
        self.assertEqual(self.bookmarks("add", "https://openbsd.org/", "OpenBSD").returncode, 0)
        self.assertTrue(store.read_text().endswith("https://openbsd.org/\tOpenBSD\n"))
        self.assertNotEqual(self.bookmarks("add", "just words").returncode, 0)
        self.assertEqual(len(store.read_text().splitlines()), 3)

    def test_firefox_bookmarks_are_imported_once_with_folders_as_tags(self):
        exported = self.root / "bookmarks.html"
        exported.write_text("""<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
    <DT><H3 PERSONAL_TOOLBAR_FOLDER="true">Bookmarks Toolbar</H3>
    <DL><p>
        <DT><A HREF="https://example.org/?a=1&amp;b=2" ADD_DATE="1">Tom &amp; Jerry</A>
        <DT><H3>Work Stuff</H3>
        <DL><p>
            <DT><A HREF="https://fox.example/" ADD_DATE="1">GitLab</A>
            <DT><A HREF="place:sort=8">Most Visited</A>
        </DL><p>
    </DL><p>
</DL>
""")
        store = self.home / "private/bookmarks"
        store.parent.mkdir(parents=True)
        store.write_text("https://fox.example/ already mine\n")
        self.assertEqual(self.bookmarks("import", str(exported)).returncode, 0)
        self.assertEqual(store.read_text(), "https://fox.example/ already mine\n"
                                            "https://example.org/?a=1&b=2\tTom & Jerry\n")
        store.write_text("")
        self.assertEqual(self.bookmarks("import", str(exported)).returncode, 0)
        self.assertEqual(store.read_text(), "https://example.org/?a=1&b=2\tTom & Jerry\n"
                                            "https://fox.example/\tGitLab #work-stuff\n")
        self.assertEqual(self.bookmarks("import", str(exported)).returncode, 0)
        self.assertEqual(len(store.read_text().splitlines()), 2)

    def test_a_search_goes_to_the_default_browser(self):
        self.stub("xdg-open")
        self.assertEqual(self.run_script("web-search", "openbsd", "pledge").returncode, 0)
        self.assertEqual(self.opened(), ["xdg-open https://duckduckgo.com/?q=openbsd%20pledge"])

    def test_spotlight_gets_a_link_per_bookmark(self):
        store = self.home / "private/bookmarks"
        store.parent.mkdir(parents=True)
        store.write_text("https://example.org/?a=1&b=2 Docs: a/b #work\nhttps://example.net/ Docs: a/b #work\nhttps://openbsd.org/\n")
        spot = self.home / "Bookmarks"
        spot.mkdir()
        (spot / "gone.webloc").write_text("stale")
        (spot / "notes.txt").write_text("mine")
        self.assertEqual(self.bookmarks("spotlight").returncode, 0)
        self.assertEqual(sorted(p.name for p in spot.iterdir()),
                         ["Docs- a-b #work (2).webloc", "Docs- a-b #work.webloc", "https---openbsd.org-.webloc", "notes.txt"])
        import plistlib
        urls = sorted(plistlib.loads(p.read_bytes())["URL"] for p in spot.glob("*.webloc"))
        self.assertEqual(urls, ["https://example.net/", "https://example.org/?a=1&b=2", "https://openbsd.org/"])

    def test_bookmarks_go_into_the_policies_of_firefox(self):
        store = self.home / "private/bookmarks"
        store.parent.mkdir(parents=True)
        base = REPO / "etc/firefox/policies/policies.json"
        out = self.root / "policies.json"
        env = dict(BOOKMARKS_POLICIES=str(base), BOOKMARKS_FIREFOX=str(out))
        self.assertEqual(self.bookmarks("firefox", **env).returncode, 0)
        self.assertEqual(out.read_bytes(), base.read_bytes())

        store.write_text('# mine\nhttps://example.org/?a=1&b=2\tTom \\ "Jerry" #cats #old\nhttps://example.net/\n')
        self.assertEqual(self.bookmarks("add", "https://openbsd.org/", "OpenBSD", **env).returncode, 0)
        made = json.loads(out.read_text())["policies"]
        self.assertEqual(made.pop("Bookmarks"), [
            {"Title": 'Tom \\ "Jerry"', "URL": "https://example.org/?a=1&b=2", "Placement": "menu", "Folder": "cats"},
            {"Title": "https://example.net/", "URL": "https://example.net/", "Placement": "menu"},
            {"Title": "OpenBSD", "URL": "https://openbsd.org/", "Placement": "menu"},
        ])
        self.assertEqual(made, json.loads(base.read_text())["policies"])

    def test_bookmarks_travel_with_the_repository_they_are_in(self):
        git = {"GIT_CONFIG_GLOBAL": str(self.root / "gitconfig")}
        (self.root / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.org\n[init]\n\tdefaultBranch = master\n")
        def g(*argv, cwd=None):
            subprocess.run(["git", *argv], cwd=cwd, env=self.env | git, check=True, capture_output=True)
        remote = self.root / "remote.git"
        g("init", "-q", "--bare", str(remote))
        private = self.home / "private"
        g("clone", "-q", str(remote), str(private))
        (private / "other").write_text("not ours to commit\n")
        (private / "bookmarks").write_text("https://example.org/ Example\n")
        g("add", "bookmarks", cwd=private); g("commit", "-q", "-m", "first", cwd=private); g("push", "-q", "-u", "origin", "master", cwd=private)
        # Another computer adds one.
        other = self.root / "other"
        g("clone", "-q", str(remote), str(other))
        (other / "bookmarks").write_text("https://example.org/ Example\nhttps://example.net/ From elsewhere\n")
        g("commit", "-q", "-am", "elsewhere", cwd=other); g("push", "-q", cwd=other)
        with (private / "bookmarks").open("a") as out:
            out.write("https://openbsd.org/ OpenBSD\n")
        done = self.bookmarks("sync", **git)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((private / "bookmarks").read_text(),
                         "https://example.org/ Example\nhttps://example.net/ From elsewhere\nhttps://openbsd.org/ OpenBSD\n")
        shown = subprocess.run(["git", "-C", str(remote), "show", "--stat", "--format=%s", "HEAD"], capture_output=True, text=True).stdout
        self.assertIn("bookmarks: from", shown)
        self.assertNotIn("other", shown)


if __name__ == "__main__":
    unittest.main()
