import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class ThemeTest(unittest.TestCase):
    def test_light_desktop_settings_are_applied_at_login(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / 'dotfiles').symlink_to(REPO)
            stubs = home / 'stubs'
            stubs.mkdir()
            calls = home / 'calls'
            for name in ('xsetroot', 'foot', 'pkill', 'gsettings', 'dunstctl', 'labwc', 'systemctl', 'systemd-run'):
                tool = stubs / name
                tool.write_text('#!/bin/sh\nprintf "%s\\n" "${0##*/} $*" >> "$CALLS"\n')
                tool.chmod(0o755)
            with (stubs / 'systemctl').open('a') as script:
                script.write('exit 5\n')  # The transient unit does not exist at the first login.
            env = dict(os.environ, HOME=str(home), PATH=f'{stubs}:/usr/bin:/bin',
                       CALLS=str(calls), XDG_DATA_HOME=str(home / 'data'),
                       XDG_STATE_HOME=str(home / 'state'),
                       XDG_CURRENT_DESKTOP='labwc', WAYLAND_DISPLAY='wayland-test')
            result = subprocess.run([REPO / 'bin/x-theme'], env=env, text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            before = calls.read_text()
            self.assertIn('color-scheme prefer-light', before)
            self.assertIn('--setenv=WAYLAND_DISPLAY=wayland-test swaybg --color #ffffff\n', before)
            self.assertIn('labwc --reconfigure', before)
            self.assertNotIn('foot ', before)
            self.assertNotIn('pkill -USR', before)
            result = subprocess.run([REPO / 'bin/x-theme', 'invalid'], env=env,
                                    text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(calls.read_text(), before)

    def test_toggle_and_reapply(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / 'dotfiles').symlink_to(REPO)
            for name in ('gsettings', 'dunstctl', 'pgrep'):
                (home / name).symlink_to('/bin/true')
            env = dict(HOME=str(home), PATH=f'{home}:/usr/bin:/bin')
            for args, expected in [(['dark'], 'dark'), ([], 'dark'), (['toggle'], 'light'),
                                   (['toggle'], 'dark'), (['light'], 'light')]:
                subprocess.run([REPO / 'bin/x-theme', *args], env=env, check=True)
                self.assertEqual((home / '.config/dotfiles/theme').readlink(),
                                 home / 'dotfiles/config/themes' / expected)
