"""Exercise the actual install dispatcher in an isolated HOME, without a session."""
import hashlib
import os
import re
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

REPO = Path(__file__).resolve().parents[1]

def snapshot(root):
    result = {}
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = Path(parent) / name
            info = path.lstat()
            content = None
            if path.is_symlink():
                content = os.readlink(path)
            elif stat.S_ISREG(info.st_mode):
                content = hashlib.sha256(path.read_bytes()).hexdigest()
            result[str(path.relative_to(root))] = (info.st_mode, info.st_mtime_ns, content)
    return result

class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dotfiles-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / "home with spaces"
        self.home.mkdir()
        (self.home / "dotfiles").symlink_to(REPO, target_is_directory=True)
        self.stubs = self.root / "stubs"
        self.stubs.mkdir()
        self.calls = self.root / "forbidden-calls"
        for name in ("sudo", "curl", "wget", "git", "go", "npm", "apt", "vim", "gsettings", "labwc"):
            self.stub(name)
        systemctl = self.stubs / "systemctl"
        systemctl.write_text('#!/bin/sh\nprintf "%s\\n" "$0 $*" >> "$FORBIDDEN_CALLS"\nexit 97\n')
        systemctl.chmod(0o755)
        self.env = dict(os.environ)
        for name in ("DISPLAY", "WAYLAND_DISPLAY", "LABWC_PID", "TMUX", "DBUS_SESSION_BUS_ADDRESS", "XDG_RUNTIME_DIR"):
            self.env.pop(name, None)
        self.env.update(HOME=str(self.home), PATH=f"{self.stubs}:/usr/local/bin:/usr/bin:/bin",
                        XDG_STATE_HOME=str(self.home / ".local/state"),
                        XDG_CONFIG_HOME=str(self.home / ".config"),
                        XDG_CACHE_HOME=str(self.home / ".cache"),
                        XDG_DATA_HOME=str(self.home / ".local/share"),
                        FORBIDDEN_CALLS=str(self.calls))

    def stub(self, name):
        script = self.stubs / name
        script.write_text('#!/bin/sh\nprintf "%s\\n" "$0 $*" >> "$FORBIDDEN_CALLS"\nexit 97\n')
        script.chmod(0o755)

    def run_install(self, *args, expected=0):
        proc = subprocess.run([str(REPO / "install"), *args], env=self.env,
                              text=True, capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        self.assertFalse(self.calls.exists(), self.calls.read_text() if self.calls.exists() else "")
        return proc

    def tool(self, name, body):
        script = self.stubs / name
        script.write_text("#!/bin/sh\n" + body + "\n")
        script.chmod(0o755)

    def openbsd(self):
        self.tool("uname", "echo OpenBSD")
        self.tool("ln", '[ "$1" != "-sh" ] || { shift; set -- -s "$@"; }; exec /bin/ln "$@"')

    def managed_labwc(self):
        self.openbsd()
        labwc = self.home / ".config/labwc"
        labwc.mkdir(parents=True)
        (labwc / "rc.xml").symlink_to(self.home / "dotfiles/config/labwc/rc.xml")

    def test_pomera_desktop_refresh(self):
        script = """
        set -e
        platform=debian
        pomera=1
        . ./lib/install.sh
        . ./lib/install-pomera.sh
        . ./lib/install-session.sh
        desktop_configs
        desktop_configs
        """
        subprocess.run(["sh", "-c", script], cwd=REPO, env=self.env, check=True)
        config = self.home / ".config"
        for destination, source in {
            "foot": "foot",
            "dunst/dunstrc": "dunst/dunstrc",
            "dotfiles/theme": "pomera/themes/light",
            "labwc/autostart": "pomera/autostart",
            "labwc/environment": "pomera/environment",
            "mpv/mpv.conf": "pomera/mpv.conf",
        }.items():
            self.assertEqual((config / destination).readlink(), self.home / "dotfiles/config" / source)
        rc = config / "labwc/rc.xml"
        self.assertEqual(rc.readlink(), self.home / ".local/share/dotfiles/pomera/rc.xml")
        tree = ET.parse(rc)
        for key in "hjkl":
            self.assertIsNone(tree.find(f"keyboard/keybind[@key='W-S-{key}']"))
            action = tree.find(f"keyboard/keybind[@key='W-{key}']/action")
            self.assertEqual(action.get("name"), "SnapToEdge")
        self.assertEqual({a.get("direction") for a in tree.findall(".//action[@name='SnapToEdge']")},
                         {"left", "right", "up", "down"})
        palette = config / "dunst/dunstrc.d/theme.conf"
        self.assertEqual(palette.readlink(), config / "dotfiles/theme/dunst.conf")
        self.assertTrue(palette.samefile(REPO / "config/pomera/themes/light/dunst.conf"))
        theme = config / "dotfiles/theme"
        theme.unlink()
        theme.symlink_to(self.home / "dotfiles/config/pomera/themes/dark")
        subprocess.run(["sh", "-c", script], cwd=REPO, env=self.env, check=True)
        self.assertTrue(palette.samefile(REPO / "config/pomera/themes/dark/dunst.conf"))
        frame = self.home / ".local/share/themes/Dotfiles/openbox-3/themerc"
        self.assertTrue(frame.samefile(theme / "labwc-themerc"))
        environment = (config / "labwc/environment").read_text()
        self.assertIn("grp:rwin_toggle", environment)
        self.assertIn("XCURSOR_THEME=Pomera", environment)
        self.assertNotIn("altwin:menu_win", environment)
        startup = (config / "labwc/autostart").read_text()
        self.assertIn("foot -m &", startup)
        self.assertIn("dunst &", startup)
        self.assertNotIn("labwc -e", startup)
        self.assertNotIn("xdg-desktop-portal", startup)
        self.assertIn("ao=alsa", (config / "mpv/mpv.conf").read_text())
        for path in ("xdg-desktop-portal", "gtk-3.0"):
            self.assertFalse((config / path).exists())
        self.assertFalse(self.calls.exists())

    def test_apply_and_repeat_are_idempotent(self):
        self.run_install("--configs")
        self.assertEqual((self.home / ".vimrc").readlink(), self.home / "dotfiles/.vimrc")
        self.assertFalse((self.home / ".config/labwc").exists())
        self.assertFalse((self.home / ".config/foot").exists())
        self.assertFalse((self.home / ".config/dunst").exists())
        before = snapshot(self.home)
        self.assertEqual(before, snapshot(self.home))
        self.run_install("--configs")
        self.assertEqual(before, snapshot(self.home))
        self.assertFalse((self.home / ".local/state/dotfiles/backups").exists())

    def test_foot_uses_the_package_config_and_reuses_the_link(self):
        self.managed_labwc()
        self.stub("foot")
        self.run_install("--configs")
        config_dir = self.home / ".config/foot"
        self.assertEqual(config_dir.readlink(), self.home / "dotfiles/config/foot")
        self.assertTrue((self.home / ".config/labwc/rc.xml").is_symlink())
        self.assertIn("include=~/.config/dotfiles/theme/foot.ini", (config_dir / "foot.ini").read_text())
        before = snapshot(self.home)
        self.run_install("--configs")
        self.assertEqual(before, snapshot(self.home))
        self.assertFalse(self.calls.exists())

    def test_foot_install_archives_a_previous_generated_config(self):
        self.managed_labwc()
        theme = self.home / ".config/dotfiles/theme"
        theme.parent.mkdir()
        old_theme = self.home / "dotfiles/config/themes/dark"
        theme.symlink_to(old_theme, target_is_directory=True)
        config_dir = self.home / ".config/foot"
        config_dir.mkdir(parents=True)
        config = config_dir / "foot.ini"
        old = "include=~/.config/dotfiles/theme/foot-modern.ini\n[colors-dark]\nbackground=000000\n"
        config.write_text(old)

        self.run_install("--configs")

        self.assertEqual(theme.readlink(), self.home / "dotfiles/config/themes/light")
        self.assertEqual(config_dir.readlink(), self.home / "dotfiles/config/foot")
        self.assertIn("font=Iosevka:pixelsize=16,Noto Color Emoji:pixelsize=18\n", config.read_text())
        archive, = (self.home / ".local/state/dotfiles/backups").iterdir()
        self.assertEqual((archive / str(theme).lstrip("/")).readlink(), old_theme)
        self.assertEqual((archive / str(config).lstrip("/")).read_text(), old)

    def test_profile_exports_askpass(self):
        self.managed_labwc()
        definitions = self.home / ".config/environment.d"
        definitions.mkdir(parents=True)
        (definitions / "ssh-askpass.conf").symlink_to(
            self.home / "dotfiles/config/environment.d/ssh-askpass.conf")
        self.run_install("--configs")

        script = r'''
. "$HOME/.profile"
exec sh -c '[ "$SSH_ASKPASS_REQUIRE" = prefer ] &&
  [ "$SSH_ASKPASS" = "$HOME/dotfiles/bin/x-askpass" ]'
'''
        env = dict(self.env, SSH_ASKPASS="", SSH_ASKPASS_REQUIRE="")
        result = subprocess.run(["sh", "-c", script], env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_configs_leaves_unmanaged_labwc_alone(self):
        self.openbsd()
        labwc = self.home / ".config/labwc"
        labwc.mkdir(parents=True)
        personal = labwc / "personal.xml"
        personal.write_text("<labwc_config/>\n")
        config = labwc / "rc.xml"
        config.symlink_to(personal)
        self.env["LABWC_PID"] = "1"

        self.run_install("--configs")

        self.assertEqual(config.readlink(), personal)
        self.assertFalse((self.home / ".config/foot").exists())

    def test_configs_reloads_managed_labwc(self):
        self.managed_labwc()
        self.env["LABWC_PID"] = "1"
        self.tool("labwc", '[ "$*" = "--reconfigure" ] && echo "reloaded Labwc"')
        self.assertIn("reloaded Labwc", self.run_install("--configs").stdout)

    def test_openbsd_host_installs_only_console_packages(self):
        self.openbsd()
        self.tool("id", "echo 1000")
        self.tool("doas", r'''
printf '%s\n' "$*" >> "$INSTALL_CALLS"
[ "$1" = pkg_add ]
''')
        calls = self.root / "install-calls"
        self.env["INSTALL_CALLS"] = str(calls)
        self.run_install("--remove-agent", expected=1)
        self.assertFalse(calls.exists())
        # box and gopass are already there at the pinned versions: nothing is downloaded.
        version = re.search(r"box_version=(\S+)", (REPO / "lib/install-box.sh").read_text()).group(1)
        box = self.home / ".local/bin/box"
        box.parent.mkdir(parents=True)
        box.write_text(f"#!/bin/sh\necho 'box v{version}'\n")
        box.chmod(0o755)
        version = re.search(r"gopass_version=(\S+)", (REPO / "lib/install-gopass.sh").read_text()).group(1)
        gopass = self.home / ".local/bin/gopass"
        gopass.write_text(f"#!/bin/sh\necho 'gopass {version} (abc) go1.26.0 openbsd amd64'\n")
        gopass.chmod(0o755)
        # telega and loop too: they update themselves, the installer leaves them be.
        for name in "telega", "loop":
            (self.home / ".local/bin" / name).write_text("#!/bin/sh\n")
            (self.home / ".local/bin" / name).chmod(0o755)
        self.run_install()
        self.assertEqual(calls.read_text().splitlines(), ["pkg_add bash git vim-- fzf mutt--"])
        self.assertEqual((self.home / ".vimrc").readlink(), self.home / "dotfiles/.vimrc")
        self.assertTrue((self.home / ".tmux.conf").is_symlink())
        self.assertEqual((self.home / ".config/mutt").readlink(), self.home / "dotfiles/config/mutt")
        self.assertFalse((self.home / ".config/labwc").exists())
        self.assertFalse((self.home / ".ssh").exists())

    def test_openbsd_armv7_uses_release_packages_without_box_or_gopass(self):
        self.openbsd()
        self.tool("uname", 'case "$1" in -m) echo armv7;; -r) echo 7.9;; *) echo OpenBSD;; esac')
        self.tool("id", "echo 1000")
        self.tool("doas", 'echo "$*" >> "$HOME/calls"')
        for name in "telega", "loop":
            program = self.home / ".local/bin" / name
            program.parent.mkdir(parents=True, exist_ok=True)
            program.touch(mode=0o755)
        self.run_install()
        self.assertEqual((self.home / "calls").read_text().splitlines(), [
            "env PKG_PATH=https://cdn.openbsd.org/pub/OpenBSD/7.9/packages/arm/ pkg_add bash git vim-- fzy mutt-- curl iosevka mlterm neofetch"
        ])
        self.assertTrue((self.home / ".tmux.conf").is_symlink())

        for name in "main", "aafont", "color":
            self.assertEqual((self.home / ".mlterm" / name).readlink(),
                             self.home / "dotfiles/config/pomera/mlterm" / name)

    def test_conflicts_are_preserved(self):
        (self.home / ".bashrc").write_text("old bash config\n")
        (self.home / ".vimrc").write_text("old Vim config\n")
        self.run_install("--configs")
        runs = list((self.home / ".local/state/dotfiles/backups").iterdir())
        self.assertEqual(len(runs), 1)
        archive = runs[0] / str(self.home).lstrip("/")
        self.assertEqual((archive / ".bashrc").read_text(), "old bash config\n")
        self.assertEqual((archive / ".vimrc").read_text(), "old Vim config\n")
        self.assertEqual((self.home / ".vimrc").readlink(), self.home / "dotfiles/.vimrc")
        first = snapshot(runs[0])
        (self.home / ".bashrc").unlink()
        (self.home / ".bashrc").write_text("second generation\n")
        self.run_install("--configs")
        self.assertEqual(len(list(runs[0].parent.iterdir())), 2)
        self.assertEqual(first, snapshot(runs[0]))
