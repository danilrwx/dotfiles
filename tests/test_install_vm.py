import subprocess
import unittest

import test_install as fixture

REPO = fixture.REPO


class VMInstallTest(unittest.TestCase):
    setUp = fixture.InstallerTest.setUp
    tool = fixture.InstallerTest.tool
    stub = fixture.InstallerTest.stub

    def shell(self, script, check=True):
        return subprocess.run(["sh", "-ec", script], cwd=REPO, env=self.env,
                              capture_output=True, text=True, check=check, timeout=10)

    def test_lima_and_kitty_are_kept_when_installed(self):
        lima = self.home / ".local/opt/lima"
        lima.mkdir(parents=True)
        (lima / ".version").write_text("2.3.0\n")
        kitty = self.home / "Applications/kitty.app/Contents/MacOS/kitty"
        kitty.parent.mkdir(parents=True)
        kitty.write_text("#!/bin/sh\nexit 0\n")
        kitty.chmod(0o755)
        self.shell(". ./lib/install.sh; . ./lib/install-lima.sh; . ./lib/install-apps-macos.sh; install_lima; install_kitty")
        self.assertFalse(self.calls.exists())

    def test_firefox_on_macos_gets_the_policies_and_its_profiles_our_settings(self):
        app = self.home / "Applications/Firefox.app"
        app.mkdir(parents=True)
        profile = self.home / "Library/Application Support/Firefox/Profiles/abc.default"
        profile.mkdir(parents=True)
        (profile / "prefs.js").write_text("")
        dotfiles = self.home / "dotfiles/config/firefox"
        chrome = profile / "chrome"
        chrome.mkdir()
        (chrome / "userChrome.css").symlink_to(dotfiles / "chrome/userChrome.css")
        custom = chrome / "userContent.css"
        custom.write_text("/* custom styles */\n")
        fresh = profile.with_name("fresh.default")
        fresh.mkdir()
        script = ". ./lib/install.sh; . ./lib/install-base-configs.sh; . ./lib/install-apps-macos.sh; install_firefox"
        self.shell(script)
        self.shell(script)

        self.assertFalse(self.calls.exists())
        policies = app / "Contents/Resources/distribution/policies.json"
        self.assertEqual(policies.read_bytes(), (REPO / "etc/firefox/policies/policies.json").read_bytes())
        self.assertEqual((profile / "user.js").readlink(), dotfiles / "user.js")
        self.assertFalse((chrome / "userChrome.css").is_symlink())
        self.assertEqual(custom.read_text(), "/* custom styles */\n")
        self.assertFalse((fresh / "user.js").exists())

    def test_type_is_installed_on_amd64_once(self):
        self.tool("dpkg-query", 'printf %s "$TYPE_NOW"')
        script = r'''
. ./lib/install.sh
. ./lib/install-host-debian.sh
dpkg() { echo "$ARCH"; }
fetch() { echo "fetch ${1##*/}"; : > "$2"; }
admin() { echo "admin $1 $2 $3 $4 ${5##*/}"; }
debian_type
'''
        for arch, now, expected in (
            ("arm64", "", []),
            ("amd64", "4.0.0", []),
            ("amd64", "", ["fetch Type-3.1.1-linux-amd64.deb",
                           "admin apt-get install -y --no-install-recommends gigatype.deb"]),
        ):
            with self.subTest(arch=arch, now=now):
                self.env.update(ARCH=arch, TYPE_NOW=now)
                calls = [line for line in self.shell(script).stdout.splitlines() if not line.startswith("\x1b")]
                self.assertEqual(calls, expected)

    def test_debian_host_gets_qemu_for_its_architecture_and_the_kvm_group(self):
        script = r'''
. ./lib/install.sh
. ./lib/install-lima.sh
dpkg() { echo "$ARCH"; }
id() { case $1 in -un) echo danil ;; -nG) echo "$GROUPS_NOW" ;; esac; }
admin() { printf 'admin %s\n' "$*"; }
install_lima() { echo lima; }
debian_lima
'''
        for arch, groups, expected in (
            ("arm64", "danil sudo", ["admin apt-get install -y --no-install-recommends qemu-system-arm qemu-efi-aarch64 qemu-utils",
                                    "admin usermod -a -G kvm danil", "lima"]),
            ("amd64", "danil kvm", ["admin apt-get install -y --no-install-recommends qemu-system-x86 qemu-utils", "lima"]),
        ):
            with self.subTest(arch=arch):
                self.env.update(ARCH=arch, GROUPS_NOW=groups)
                calls = [line for line in self.shell(script).stdout.splitlines() if not line.startswith("\x1b")]
                self.assertEqual(calls, expected)

    GUEST = r'''
. ./lib/install.sh
. ./lib/install-base.sh
. ./lib/install-vm.sh
id() { echo 1000; }
admin() { printf 'admin %s\n' "$*"; }
base_configs() { echo configs; }
ssh_vm_config() { echo ssh; }
debian_doas() { echo "doas.conf $*"; }
install_scip_tags() { echo scip; }
install_d8() { echo d8; }
go() {
  case $1 in
    install) printf 'go install %s\n' "$2" ;;
    version) printf '\tmod\tmodule\t%s\n' "$INSTALLED" ;;
  esac
}
npm() { printf 'npm %s\n' "$*"; }
vm_guest
'''

    def test_guest_installs_debian_packages_then_pinned_tools_and_agents(self):
        calls = self.shell(self.GUEST).stdout.splitlines()
        self.assertEqual(calls[:2], ["admin apt-get update", calls[1]])
        packages = calls[2].split()
        self.assertTrue({"golang-go", "kubectl", "gh", "glab", "bpftool", "foot-terminfo"}.issubset(packages))
        self.assertNotIn("yq", packages)
        self.assertIn("opendoas", packages)
        self.assertEqual(calls[3:6], ["doas.conf nopass", "configs", "ssh"])
        installs = [line.split()[-1] for line in calls if line.startswith("go install")]
        self.assertIn("helm.sh/helm/v3/cmd/helm@v3.22.1", installs)
        self.assertTrue(all("@v" in tool for tool in installs))
        self.assertEqual([line for line in calls if line.startswith("npm")], [
            f"npm config set prefix {self.home}/.local/opt/npm",
            "npm install --global @anthropic-ai/claude-code",
            "npm install --global @openai/codex",
        ])
        self.assertTrue((self.home / "w").is_dir())
        self.assertFalse(self.calls.exists())

    D8 = r'''
. ./lib/install.sh
. ./lib/install-vm.sh
dpkg() { echo "$ARCH"; }
fetch() { echo "fetch ${1##*/} $3"; mkdir -p "$HOME/pack/linux-amd64/bin"; printf '#!/bin/sh\necho "d8 version %s"\n' "$SERVED" > "$HOME/pack/linux-amd64/bin/d8"; chmod +x "$HOME/pack/linux-amd64/bin/d8"; tar -C "$HOME/pack" -czf "$2" linux-amd64; }
git() { echo "git $*"; [ "$BUILD" = works ] && mkdir -p "$8"; }
go() { echo "go $1 $(printf '%s ' "$@" | grep -o 'Version=[^ ]*')"; [ "$BUILD" = works ] && printf '#!/bin/sh\necho "d8 version v0.34.11"\n' > "$3" && chmod +x "$3"; }
install_d8
'''

    def test_d8_comes_from_its_release_where_there_is_one(self):
        self.env |= {"ARCH": "amd64", "SERVED": "v0.34.11", "BUILD": "no"}
        out = self.shell(self.D8).stdout
        self.assertIn("fetch d8-v0.34.11-linux-amd64.tar.gz 6ab06a5c625288a15ce11983326f8ad328b6bd713dce29207f2bf5e92c834c9b\n", out)
        d8 = self.home / ".local/bin/d8"
        self.assertIn("v0.34.11", subprocess.run([d8, "--version"], capture_output=True, text=True).stdout)
        self.assertEqual([p.name for p in d8.parent.iterdir()], ["d8"])
        # Installed at this version: nothing is fetched again.
        self.assertNotIn("fetch", self.shell(self.D8).stdout)
        # An archive that holds another version is refused.
        d8.unlink()
        self.env["SERVED"] = "v0.1.0"
        self.assertNotEqual(self.shell(self.D8, check=False).returncode, 0)
        self.assertFalse(d8.exists())

    def test_d8_is_built_where_there_is_no_release_and_left_out_when_it_cannot_be(self):
        self.env |= {"ARCH": "arm64", "SERVED": "", "BUILD": "works"}
        out = self.shell(self.D8).stdout
        self.assertIn("git clone -q --depth 1 --branch v0.34.11 https://github.com/deckhouse/deckhouse-cli", out)
        self.assertIn("go build Version=v0.34.11", out)
        d8 = self.home / ".local/bin/d8"
        self.assertTrue(d8.exists())
        d8.unlink()
        self.env["BUILD"] = "fails"
        result = self.shell(self.D8)
        self.assertIn("left out", result.stdout)
        self.assertFalse(d8.exists())
        self.assertEqual(list(d8.parent.iterdir()), [])

    def test_guest_skips_tools_already_at_the_pinned_version(self):
        bin_dir = self.home / "go/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "helm").write_text("")
        (bin_dir / "helm").chmod(0o755)
        self.env["INSTALLED"] = "v3.22.1"
        installs = [line for line in self.shell(self.GUEST).stdout.splitlines() if line.startswith("go install")]
        self.assertNotIn("go install helm.sh/helm/v3/cmd/helm@v3.22.1", installs)
        self.assertIn("go install mvdan.cc/gofumpt@v0.12.0", installs)

    def test_guest_refuses_root(self):
        result = self.shell(". ./lib/install.sh; . ./lib/install-vm.sh; id() { echo 0; }; vm_guest", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("as your user", result.stdout)

    def test_private_submodule_uses_agent_without_key_files(self):
        script = r'''
. ./lib/install.sh
. ./lib/install-base-configs.sh
git() {
  case "$*" in
    "-C private symbolic-ref -q HEAD") return 0 ;;
    *) printf '%s\n' "$*" ;;
  esac
}
init_private
'''
        self.tool("ssh-add", '[ "$1" = -l ]')
        self.assertEqual(self.shell(script).stdout.splitlines(), [
            "submodule update --init --recursive --merge",
        ])
        self.assertFalse((self.home / ".ssh").exists())
