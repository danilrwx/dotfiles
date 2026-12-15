from pathlib import Path
import subprocess
import unittest

import test_install as fixture

REPO = fixture.REPO

class ProfileTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    stub = fixture.InstallerTest.stub
    run_install = fixture.InstallerTest.run_install

    def test_help_shows_options_without_changes(self):
        before = fixture.snapshot(self.home)
        for args in (("-h",), ("--help",)):
            output = self.run_install(*args).stdout
            for option in ("--configs", "--private", "--remove-agent"):
                self.assertIn(f"  ./install {option} ", output)
        self.assertEqual(before, fixture.snapshot(self.home))

    def test_invalid_commands_fail_before_changes(self):
        before = fixture.snapshot(self.home)
        for args in (("--check",), ("host",), ("--dev",), ("--configs", "--private")):
            result = self.run_install(*args, expected=1)
            self.assertIn("Unknown option or combination", result.stderr)
        self.assertEqual(before, fixture.snapshot(self.home))

    def test_fetch_preserves_callers_variables_and_checks_hash(self):
        source = self.root / "asset"
        source.write_text("expected contents\n")
        curl = self.stubs / "curl"
        curl.write_text('#!/bin/sh\ncp "$ASSET" "$3"\n')
        curl.chmod(0o755)
        target = self.root / "download"
        script = '''. "$LIB"
src=caller-src; dst=caller-dst; file=caller-file
checksum=$(sha256sum "$ASSET" | cut -d ' ' -f 1)
fetch https://example.org/asset "$TARGET" "$checksum" || exit 1
cmp "$ASSET" "$TARGET" || exit 2
fetch https://example.org/asset "$TARGET" invalid && exit 3
[ ! -e "$TARGET" ] || exit 4
[ "$src:$dst:$file" = caller-src:caller-dst:caller-file ]
'''
        env = dict(self.env, ASSET=str(source), TARGET=str(target),
                   LIB=str(REPO / "lib/install.sh"))
        result = subprocess.run(["sh", "-c", script], env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_debian_keeps_desktop_and_development_separate(self):
        script = r'''
. ./lib/install-base.sh
. ./lib/install-desktop-debian.sh
dpkg() { echo arm64; }
admin() { printf '%s\n' "$*"; }
put() { printf '%s\n' "$*"; }
backup() { :; }
install_iosevka() { :; }
jq() { :; }
debian_base && debian_desktop
'''
        fixture.InstallerTest.tool(self, "xdg-mime", "exit 0")
        result = subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                                capture_output=True, text=True, check=True, timeout=10)
        calls = result.stdout.splitlines()
        self.assertEqual(calls[0], "apt-get update")
        self.assertIn("--no-install-recommends", calls[1])
        self.assertIn("openssh-client", calls[1].split())
        self.assertTrue({"greetd", "tuigreet", "xserver-xorg", "xinit", "xauth", "bspwm", "sxhkd",
                         "xterm", "suckless-tools", "xclip", "maim", "xss-lock", "i3lock", "firefox-esr", "upower"}
                        .issubset(calls[2].split()))
        self.assertTrue({"polkitd", "iwd", "docker.io", "golang", "power-profiles-daemon"}
                        .isdisjoint(result.stdout.split()))
        self.assertTrue({"labwc", "foot", "wmenu", "wl-clipboard", "swaylock", "xdg-desktop-portal-wlr"}
                        .isdisjoint(calls[2].split()))
        self.assertIn("/usr/local/bin/dotfiles-startx 755 etc/greetd/debian-startx", calls)
        self.assertIn("/etc/greetd/config.toml 644 etc/greetd/debian.toml", calls)
        self.assertIn("systemctl enable --force greetd", calls)
        # Enabled is not enough: without this a system installed with no desktop boots to a console.
        self.assertIn("systemctl set-default graphical.target", calls)
        # Firefox reads its policies through a link to the file bin/firefox-bookmarks keeps.
        made = Path(self.env["HOME"]) / ".local/state/dotfiles/firefox-policies.json"
        self.assertIn(f"ln -sfn {made} /etc/firefox/policies/policies.json", calls)
        self.assertEqual(made.read_bytes(), (REPO / "etc/firefox/policies/policies.json").read_bytes())

    def test_debian_xsession(self):
        config = (REPO / "etc/greetd/debian.toml").read_text()
        self.assertIn("--cmd /usr/local/bin/dotfiles-startx", config)
        self.assertNotIn("wayland-sessions", config)
        fixture.InstallerTest.tool(self, "startx", 'echo "$XDG_SESSION_TYPE $XDG_CURRENT_DESKTOP $*"')
        for args in ([], ["bspwm"]):
            run = subprocess.run([REPO / "etc/greetd/debian-startx", *args], env=self.env,
                                 check=True, capture_output=True, text=True)
            self.assertEqual(run.stdout.strip(), "x11 bspwm /usr/bin/env bspwm -- -nolisten tcp")

    def test_pomera_installs_bspwm_without_other_host_services(self):
        script = """
. ./lib/install-pomera.sh
admin() { printf '%s\\n' "$*"; }
put() { printf '%s\\n' "$*"; }
install_iosevka() { printf 'iosevka %s\\n' "$1"; }
pomera_coexistence() { echo "coexistence $1"; }
pomera_host && pomera_login
"""
        result = subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                                capture_output=True, text=True, check=True, timeout=10)
        calls = result.stdout.splitlines()
        self.assertTrue({"greetd", "tuigreet", "libgtk-3-bin",
                         "dunst", "alsa-utils", "mutt", "bspwm", "sxhkd", "xterm", "xinit",
                         "xserver-xorg-core", "xserver-xorg-input-libinput"}
                        .issubset(calls[1].split()))
        self.assertTrue({"gopass", "openvpn", "mihomo", "anicli-ru", "firefox-esr", "pipewire-audio",
                         "xdg-desktop-portal-wlr", "xserver-xorg", "fbterm", "labwc", "foot",
                         "wl-clipboard", "wmenu", "xwayland"}.isdisjoint(calls[1].split()))
        self.assertEqual(calls[2], f"iosevka {self.home}/.local/share/fonts")
        self.assertEqual(calls[3], "coexistence /lib/firmware/brcm/brcmfmac43430-sdio.txt")
        self.assertEqual(calls[4:], ["/usr/local/bin/pomera-startx 755 etc/greetd/pomera-startx",
                                     "/etc/greetd/config.toml 644 etc/greetd/pomera.toml",
                                     "systemctl enable --force greetd", "systemctl set-default graphical.target"])

    def test_pomera_coexistence_only_patches_stock_nvram_once(self):
        nvram = self.root / "nvram"
        script = """
. ./lib/install.sh
. ./lib/install-pomera.sh
admin() { "$@"; }
sha256sum() {
  if [ "$(cat "$1")" = stock ]; then
    echo f7ab3c146da63cd41ab3bc3b07b748704b606372b36930652eef3a1507ae8d99
  else
    command sha256sum "$1"
  fi
}
pomera_coexistence "$1"
"""
        def apply():
            subprocess.run(["sh", "-ec", script, "sh", nvram], cwd=REPO, env=self.env, check=True)

        apply()
        self.assertFalse(nvram.exists())
        target = self.root / "shared"
        target.write_text("stock")
        nvram.symlink_to(target)
        apply()
        self.assertTrue(nvram.is_symlink())
        nvram.unlink()
        nvram.write_text("btc_mode=0")
        apply()
        self.assertEqual(nvram.read_text(), "btc_mode=0")
        nvram.write_text("stock")
        apply()
        apply()
        self.assertEqual(nvram.read_text().splitlines(),
                         ["stock", "btc_mode=1", "btc_params8=0x4e20", "btc_params1=0x7530"])
        backups = list(self.home.rglob("nvram"))
        self.assertEqual([p.read_text() for p in backups], ["stock"])

    def test_pomera_greeter_starts_bspwm(self):
        config = (REPO / "etc/greetd/pomera.toml").read_text()
        for option in ("--cmd /usr/local/bin/pomera-startx",
                       "--xsessions /usr/share/xsessions", "--xsession-wrapper /usr/local/bin/pomera-startx"):
            self.assertIn(option, config)
        self.assertNotIn("wayland-sessions", config)
        self.assertNotIn("labwc", config)
        fixture.InstallerTest.tool(self, "startx", 'printf "%s\\n" "$*"')
        for args in ([], ["bspwm"]):
            result = subprocess.run([REPO / "etc/greetd/pomera-startx", *args], env=self.env,
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), "/usr/bin/env bspwm -- -nolisten tcp -nocursor")
        for script in ("etc/greetd/pomera-startx", "config/pomera/bspwm/bspwmrc",
                       "config/pomera/bspwm/terminal"):
            path = REPO / script
            self.assertTrue(path.stat().st_mode & 0o111)
            subprocess.run(["sh", "-n", path], check=True)

    def test_posix_syntax(self):
        for script in [REPO / "install", *sorted((REPO / "lib").glob("install*.sh"))]:
            with self.subTest(script=script.name):
                result = subprocess.run(["sh", "-n", str(script)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
