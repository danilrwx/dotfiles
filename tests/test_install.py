"""Exercise the actual install dispatcher in an isolated HOME, without a session."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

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

    def test_apply_and_repeat_are_idempotent(self):
        self.run_install("configs")
        self.assertEqual((self.home / ".vimrc").readlink(), self.home / "dotfiles/.vimrc")
        self.assertFalse((self.home / ".config/labwc").exists())
        self.assertFalse((self.home / ".config/foot").exists())
        self.assertFalse((self.home / ".config/dunst").exists())
        before = snapshot(self.home)
        self.assertEqual(before, snapshot(self.home))
        self.run_install("configs")
        self.assertEqual(before, snapshot(self.home))
        self.assertFalse((self.home / ".local/state/dotfiles/backups").exists())

    def test_foot_updates_color_syntax_when_supported(self):
        self.openbsd()
        labwc = self.home / ".config/labwc"
        labwc.parent.mkdir()
        labwc.symlink_to(self.home / "dotfiles/config/labwc")
        foot = self.stubs / "foot"
        foot.write_text("#!/bin/sh\nexit 1\n")
        foot.chmod(0o755)
        self.run_install("configs")
        config_dir = self.home / ".config/foot"
        self.assertTrue(config_dir.is_symlink())
        self.assertFalse(labwc.is_symlink())
        self.assertTrue((self.home / ".config/labwc/rc.xml").is_symlink())
        self.assertIn("include=~/.config/dotfiles/theme/foot.ini", (config_dir / "foot.ini").read_text())
        self.assertNotIn("[colors2]", (config_dir / "foot.ini").read_text())

        foot.write_text('#!/bin/sh\n[ "$*" = "--check-config --config /dev/null --override=initial-color-theme=dark" ]\n')
        self.run_install("configs")
        self.assertFalse(config_dir.is_symlink())
        rendered = (config_dir / "foot.ini").read_text()
        self.assertIn("[colors-dark]\n", rendered)
        self.assertIn("[colors-light]\n", rendered)
        self.assertIn("/theme/foot-modern.ini\n", rendered)
        self.assertNotIn("[colors2]", rendered)
        self.assertNotIn("[colors]", rendered)
        before = snapshot(self.home)
        self.run_install("configs")
        self.assertEqual(before, snapshot(self.home))

    def test_generated_foot_config_migrates_old_font_include(self):
        self.managed_labwc()
        foot = self.stubs / "foot"
        foot.write_text("#!/bin/sh\nexit 0\n")
        foot.chmod(0o755)
        config_dir = self.home / ".config/foot"
        config_dir.mkdir()
        config = config_dir / "foot.ini"
        old = "include=~/.config/foot/terminus.ini\n"
        config.write_text(old)
        font = config_dir / "terminus.ini"
        target = self.home / "dotfiles/config/foot/terminus.ini"
        font.symlink_to(target)

        self.run_install("configs")

        self.assertIn("font=Iosevka:pixelsize=16,Noto Color Emoji:pixelsize=18\n", config.read_text())
        self.assertNotIn("terminus.ini", config.read_text())
        self.assertFalse(font.is_symlink())
        archive, = (self.home / ".local/state/dotfiles/backups").iterdir()
        self.assertEqual((archive / str(config).lstrip("/")).read_text(), old)
        self.assertEqual((archive / str(font).lstrip("/")).readlink(), target)

    def test_retired_menu_override_preserves_user_files(self):
        self.managed_labwc()
        apps = self.home / ".local/share/applications"
        apps.mkdir(parents=True)
        managed = apps / "info.desktop"
        target = self.home / "dotfiles/config/applications/info.desktop"
        managed.symlink_to(target)
        custom = apps / "yad-icon-browser.desktop"
        custom.write_text("[Desktop Entry]\nName=My Icon Browser\n")

        self.run_install("configs")

        self.assertFalse(managed.is_symlink())
        self.assertEqual(custom.read_text(), "[Desktop Entry]\nName=My Icon Browser\n")
        archive, = (self.home / ".local/state/dotfiles/backups").iterdir()
        self.assertEqual((archive / str(managed).lstrip("/")).readlink(), target)
        before = snapshot(self.home)
        self.run_install("configs")
        self.assertEqual(snapshot(self.home), before)

    def test_retired_environment_links_and_askpass_export(self):
        self.managed_labwc()
        definitions = self.home / ".config/environment.d"
        definitions.mkdir(parents=True)
        sources = self.home / "dotfiles/config/environment.d"
        for name in ("hidpi.conf", "no-at-bridge.conf", "ssh-askpass.conf"):
            (definitions / name).symlink_to(sources / name)

        self.run_install("configs")
        archive, = (self.home / ".local/state/dotfiles/backups").iterdir()
        for name in ("hidpi.conf", "no-at-bridge.conf"):
            link = definitions / name
            self.assertFalse(link.is_symlink())
            self.assertEqual((archive / str(link).lstrip("/")).readlink(), sources / name)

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

        self.run_install("configs")

        self.assertEqual(config.readlink(), personal)
        self.assertFalse((self.home / ".config/foot").exists())

    def test_configs_reloads_managed_labwc(self):
        self.managed_labwc()
        self.env["LABWC_PID"] = "1"
        self.tool("labwc", '[ "$*" = "--reconfigure" ] && echo "reloaded Labwc"')
        self.assertIn("reloaded Labwc", self.run_install("configs").stdout)

    def test_openbsd_host_installs_base_desktop_and_host_roles(self):
        self.openbsd()
        self.tool("arch", "echo arm")
        self.tool("id", '''
case $1 in
  -u) echo 1000 ;;
  -un) echo test-user ;;
  -Gn) echo _seatd ;;
esac
''')
        self.tool("doas", r'''
printf '%s\n' "$*" >> "$INSTALL_CALLS"
case "$1" in
    pkg_add|rcctl|mkdir|install|mv) ;;
    test) exit 1 ;;
    mktemp) printf '%s\n' "$2.tmp" ;;
    *) exit 97 ;;
esac
''')
        calls = self.root / "install-calls"
        self.env["INSTALL_CALLS"] = str(calls)
        self.run_install("dev", expected=1)
        self.assertFalse(calls.exists())
        self.run_install("host")
        commands = calls.read_text().splitlines()
        base, desktop, host = [line for line in commands if line.startswith("pkg_add ")]
        self.assertTrue(base.startswith("pkg_add "))
        self.assertIn("vim--", base.split())
        self.assertNotIn("python%3", base.split())
        self.assertNotIn("fd", base.split())
        self.assertTrue(set(base.split()).isdisjoint({"cage", "firefox", "foot", "greetd", "labwc", "seatd"}))
        self.assertEqual((self.home / ".vimrc").readlink(), self.home / "dotfiles/.vimrc")
        self.assertTrue({"cage", "firefox", "foot", "greetd", "labwc", "seatd"}.issubset(desktop.split()))
        self.assertNotIn("python%3", desktop.split())
        self.assertEqual(host, "pkg_add zenity")
        self.assertIn("rcctl order seatd greetd", commands)
        self.assertTrue((self.home / ".config/labwc/rc.xml").is_symlink())
        self.assertIn("Include ~/.ssh/dotfiles-confirm.conf", (self.home / ".ssh/config").read_text())

    def test_conflicts_and_old_bak_are_preserved(self):
        (self.home / ".bashrc").write_text("old bash config\n")
        (self.home / ".bashrc.bak").write_text("older bash config\n")
        (self.home / ".vimrc").write_text("old Vim config\n")
        retired = self.home / ".config/nvim"
        retired.parent.mkdir()
        retired.symlink_to(self.home / "dotfiles/config/nvim")
        (self.home / ".config/htop").symlink_to("missing-htop-config")
        self.run_install("configs")
        runs = list((self.home / ".local/state/dotfiles/backups").iterdir())
        self.assertEqual(len(runs), 1)
        archive = runs[0] / str(self.home).lstrip("/")
        self.assertEqual((archive / ".bashrc").read_text(), "old bash config\n")
        self.assertEqual((archive / ".bashrc.bak").read_text(), "older bash config\n")
        self.assertEqual((archive / ".vimrc").read_text(), "old Vim config\n")
        self.assertEqual((self.home / ".vimrc").readlink(), self.home / "dotfiles/.vimrc")
        self.assertFalse(retired.is_symlink())
        self.assertEqual((archive / ".config/nvim").readlink(), self.home / "dotfiles/config/nvim")
        self.assertEqual(os.readlink(self.home / ".config/htop"), "missing-htop-config")
        first = snapshot(runs[0])
        (self.home / ".bashrc").unlink()
        (self.home / ".bashrc").write_text("second generation\n")
        self.run_install("configs")
        self.assertEqual(len(list(runs[0].parent.iterdir())), 2)
        self.assertEqual(first, snapshot(runs[0]))

    def test_legacy_archives_migrate_once(self):
        old = self.home / ".local/state/dotfiles/retired/previous"
        old.mkdir(parents=True)
        (old / "config").write_text("preserved\n")
        old_x11 = self.home / ".local/state/dotfiles-x11"
        old_x11.mkdir()
        (old_x11 / "link").symlink_to("missing-legacy-target")
        self.run_install("configs")
        self.assertFalse(old.exists())
        runs = list((self.home / ".local/state/dotfiles/backups").iterdir())
        self.assertEqual(len(runs), 1)
        archive = runs[0] / str(self.home).lstrip("/") / ".local/state"
        self.assertEqual((archive / "dotfiles/retired/previous/config").read_text(), "preserved\n")
        self.assertEqual(os.readlink(archive / "dotfiles-x11/link"), "missing-legacy-target")
        before = snapshot(self.home)
        self.run_install("configs")
        self.assertEqual(before, snapshot(self.home))

if __name__ == "__main__":
    unittest.main()
