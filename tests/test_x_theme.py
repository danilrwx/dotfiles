import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class ThemeTest(unittest.TestCase):
    def test_selection_toggle_and_invalid_argument(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / 'dotfiles').symlink_to(REPO)
            stubs = home / 'stubs'
            stubs.mkdir()
            calls = home / 'calls'
            for name in ('pkill', 'gsettings', 'dunstctl', 'labwc', 'systemctl', 'systemd-run'):
                tool = stubs / name
                tool.write_text('#!/bin/sh\nprintf "%s\\n" "${0##*/} $*" >> "$CALLS"\n')
                tool.chmod(0o755)
            with (stubs / 'systemctl').open('a') as script:
                script.write('exit 5\n')  # The transient unit does not exist on the first switch.
            foot = stubs / 'foot'
            foot.write_text('#!/bin/sh\n[ "$*" = "--check-config --config /dev/null --override=initial-color-theme=dark" ]\n')
            foot.chmod(0o755)
            env = dict(os.environ, HOME=str(home), PATH=f'{stubs}:/usr/bin:/bin',
                       CALLS=str(calls), XDG_DATA_HOME=str(home / 'data'),
                       XDG_STATE_HOME=str(home / 'state'),
                       XDG_CURRENT_DESKTOP='labwc', WAYLAND_DISPLAY='wayland-test')
            def run(mode):
                return subprocess.run([str(REPO / 'bin/x-theme'), mode], env=env,
                                      text=True, capture_output=True, timeout=10)
            theme = home / '.config/dotfiles/theme'
            self.assertEqual(run('light').returncode, 0)
            self.assertEqual((theme / 'name').read_text(), 'light\n')
            self.assertIn('pkill -USR2', calls.read_text())
            self.assertIn('color-scheme prefer-light', calls.read_text())
            self.assertIn('--setenv=WAYLAND_DISPLAY=wayland-test swaybg --color #b9a477\n',
                          calls.read_text())
            self.assertIn('labwc --reconfigure', calls.read_text())
            self.assertEqual(run('toggle').returncode, 0)
            self.assertEqual((theme / 'name').read_text(), 'dark\n')
            self.assertIn('pkill -USR1', calls.read_text())
            self.assertIn('--setenv=WAYLAND_DISPLAY=wayland-test swaybg --color #000000\n',
                          calls.read_text())
            self.assertFalse((home / 'state').exists())
            before = calls.read_text()
            self.assertEqual(run('invalid').returncode, 1)
            self.assertEqual(calls.read_text(), before)
            self.assertEqual((theme / 'name').read_text(), 'dark\n')

            foot.write_text('#!/bin/sh\nexit 1\n')
            calls.unlink()
            self.assertEqual(run('light').returncode, 0)
            self.assertEqual((theme / 'name').read_text(), 'light\n')
            self.assertNotIn('pkill -USR', calls.read_text())
            self.assertIn('swaybg --color #b9a477', calls.read_text())
