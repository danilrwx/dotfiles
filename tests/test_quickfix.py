import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import time
import unittest

REPO = Path(__file__).resolve().parents[1]


class Quickfix(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.home = self.directory / "home"
        self.home.mkdir()
        self.tools = self.directory / "tools"
        self.tools.mkdir()
        self.root = self.directory / "worktree : main"
        self.root.mkdir()
        self.file = self.root / "KVVM : source.txt"
        self.other = self.root / "other.txt"
        self.env = {
            "HOME": str(self.home),
            "PATH": f"{self.tools}:{REPO / 'bin'}:/usr/bin:/bin",
            "XDG_STATE_HOME": str(self.directory / "state"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "HISTFILE": "/dev/null",
            "TERM": "xterm-256color",
            "EDITOR": "vi",
            "MENU": str(self.directory / "menu"),
            "OPENED": str(self.directory / "opened"),
        }
        self.tool("pick", 'if [ -n "$PICK_REAL" ]; then exec "$PICK_REAL" "$@"; fi\n'
                  'cat > "$MENU"\n[ "$PICK" != escape ] || exit 1\nprintf "%s\\n" "${PICK:-1}"\n')
        self.tool("vi", 'printf "%s\\n" "$@" > "$OPENED"\n')
        self.git("init", "-qb", "main")
        self.file.write_text("first old keep\nold spare\nthird old keep\n")
        self.other.write_text("old KVVM\n")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "base")

    def tool(self, name, body):
        path = self.tools / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env, text=True).strip()

    def run_ide(self, *args, cwd=None, status=0, **env):
        # Each invocation runs in a fresh shell, with state outside the checkout.
        result = subprocess.run(["bash", "-c", 'exec "$@"', "bash", *args], cwd=cwd or self.root,
                                env=self.env | env, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def last_open(self, file, line):
        self.assertEqual(Path(self.env["OPENED"]).read_text().splitlines(), [f"+{line}", str(file)])

    def test_navigation_list_history_and_linked_worktree(self):
        linked = self.directory / "linked"
        self.git("worktree", "add", "-qb", "linked", str(linked))
        linked_file = linked / self.file.name
        linked_file.write_text("linked old\nonly linked\n")
        nested = self.root / "nested"
        nested.mkdir()
        saved = self.run_ide("s", "--qf", "old", cwd=nested)
        self.assertIn(f"s --qf old | {self.root} | 1/4", saved.stdout)
        self.run_ide("qf", cwd=nested, PICK="2")
        self.assertIn("KVVM : source.txt:1:7: first old keep",
                      Path(self.env["MENU"]).read_text())
        self.last_open(self.file, 2)
        self.run_ide("qf", "next")
        self.last_open(self.file, 3)
        self.run_ide("qf", "prev")
        self.last_open(self.file, 2)

        filtered = self.run_ide("qf", "cfilter", "KVVM")
        self.assertIn("cfilter KVVM", filtered.stdout)
        self.assertIn("1/4", filtered.stdout)
        self.run_ide("qf", "next")
        self.run_ide("qf", "next")
        self.last_open(self.file, 3)
        self.run_ide("qf", "next")
        self.last_open(self.other, 1)
        self.run_ide("qf", "next", status=1)
        self.assertIn("2/4", self.run_ide("qf", "colder").stdout)
        self.last_open(self.other, 1)
        self.assertIn("4/4", self.run_ide("qf", "cnewer").stdout)
        self.run_ide("qf", "cnewer", status=1)
        self.run_ide("qf", "colder")
        self.run_ide("qf", "cfilter", "old spare")
        self.assertIn("no newer list", self.run_ide("qf", "cnewer", status=1).stderr)

        self.run_ide("s", "--qf", "old", cwd=linked)
        self.run_ide("qf", cwd=linked)
        self.last_open(linked_file, 1)
        self.assertIn("first entry", self.run_ide("qf", "prev", cwd=linked, status=1).stderr)
        self.run_ide("qf")
        self.last_open(self.file, 2)

    def test_no_matches_escape_and_stale_files_keep_position(self):
        self.run_ide("s", "--qf", "old")
        self.run_ide("qf", PICK="2")
        self.assertIn("no matches", self.run_ide("s", "--qf", "absent", status=1).stderr)
        self.run_ide("s", "--qf", "-E", "[", status=2)
        self.assertIn("no matches", self.run_ide("qf", "cfilter", "absent", status=1).stderr)
        opened = Path(self.env["OPENED"])
        opened.unlink()
        self.assertIn("2/4", self.run_ide("qf", PICK="escape", status=1).stderr)
        self.assertFalse(opened.exists())
        self.file.write_text(self.file.read_text() + "unmatched edit\n")
        result = self.run_ide("qf", "next", status=1)
        self.assertIn("changed or disappeared", result.stderr)
        self.assertIn("Run s --qf old again", result.stderr)
        self.assertFalse(opened.exists())
        self.file.unlink()
        self.assertIn("changed or disappeared", self.run_ide("qf", status=1).stderr)
        self.assertIn("2/4", self.run_ide("qf", PICK="escape", status=1).stderr)
        self.run_ide("qf", PICK="4")
        self.last_open(self.other, 1)
        self.tool("vim", "exit 127\n")
        self.assertIn("requires Vim", self.run_ide("qf", "cdo", "s/old/new/gc", status=1).stderr)

    def test_short_history(self):
        for number in range(12):
            self.file.write_text(f"old {number}\n")
            self.run_ide("s", "--qf", f"old {number}")
        for number in range(10, 1, -1):
            self.assertIn(f"s --qf 'old {number}'", self.run_ide("qf", "colder").stdout)
        self.assertIn("no older list", self.run_ide("qf", "colder", status=1).stderr)

    @unittest.skipUnless(shutil.which("tmux") and shutil.which("fzf"), "requires tmux and fzf")
    def test_escape_from_real_picker(self):
        socket = self.directory / "escape.sock"
        self.run_ide("s", "--qf", "old")
        self.run_ide("qf", PICK="2")
        opened = Path(self.env["OPENED"])
        opened.unlink()

        def tmux(*args, check=True):
            result = subprocess.run(["tmux", "-S", str(socket), *args], cwd=self.root, env=self.env,
                                    capture_output=True, text=True, timeout=5)
            if check:
                self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        def wait_for(prompt, *, at_end=False):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                output = tmux("capture-pane", "-pt", "escape")
                matched = output.endswith(prompt) if at_end else prompt in output
                if matched:
                    return
                time.sleep(0.05)
            self.fail(f"{prompt!r} missing in pane: {output}")

        self.addCleanup(tmux, "kill-server", check=False)
        tmux("-f", "/dev/null", "new-session", "-ds", "escape", "-x", "140", "-y", "35",
             "PS1='qf-test> ' exec bash --noprofile --norc -i")
        wait_for("qf-test>", at_end=True)
        picker = shlex.quote(str(REPO / "bin/pick"))
        tmux("send-keys", "-t", "escape", "-l", f"PICK_REAL={picker} qf")
        tmux("send-keys", "-t", "escape", "Enter")
        wait_for("qf>")
        tmux("send-keys", "-t", "escape", "Escape")
        wait_for("qf-test>", at_end=True)
        self.assertFalse(opened.exists())
        self.assertIn("2/4", self.run_ide("qf", PICK="escape", status=1).stderr)

    @unittest.skipUnless(shutil.which("tmux") and shutil.which("vim"), "requires tmux and Vim")
    def test_native_batch_edits_and_stale_check_in_vim(self):
        socket = self.directory / "qf.sock"
        original = self.file.read_text()

        def tmux(*args, check=True):
            result = subprocess.run(["tmux", "-S", str(socket), *args], cwd=self.root, env=self.env,
                                    capture_output=True, text=True, timeout=5)
            if check:
                self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        def send(command):
            tmux("send-keys", "-t", "qf", "-l", command)
            tmux("send-keys", "-t", "qf", "Enter")

        def wait_for(needle, *, at_end=False):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                output = tmux("capture-pane", "-p", "-S", "-30", "-t", "qf")
                matched = output.endswith(needle) if at_end else needle in output
                if matched:
                    return
                time.sleep(0.05)
            self.fail(f"{needle!r} missing in pane: {output}")

        def launch(operation, ex):
            self.run_ide("s", "--qf", "old")
            self.run_ide("qf", "cfilter", "keep")
            send(shlex.join(["qf", operation, ex]))
            wait_for(f"Run :QfApply to execute :{operation}")

        self.addCleanup(tmux, "kill-server", check=False)
        tmux("-f", "/dev/null", "new-session", "-ds", "qf", "-x", "140", "-y", "35",
             "PS1='qf-test> ' exec bash --noprofile --norc -i")
        wait_for("qf-test>", at_end=True)
        launch("cdo", "s/old/new/gc")
        self.assertEqual(self.file.read_text(), original)
        wait_for("2 entries")
        send(":QfApply")
        wait_for("replace with new")
        tmux("send-keys", "-t", "qf", "y")
        tmux("send-keys", "-t", "qf", "y")
        wait_for("third new keep")
        self.assertEqual(self.file.read_text(), original)
        send(":wq")
        wait_for("qf-test>", at_end=True)
        self.assertEqual(self.file.read_text(), "first new keep\nold spare\nthird new keep\n")
        self.assertEqual(self.other.read_text(), "old KVVM\n")

        self.file.write_text(original)
        launch("cfdo", "%s/old/new/gc")
        wait_for("1 file")
        send(":QfApply")
        wait_for("replace with new")
        tmux("send-keys", "-t", "qf", "a")
        wait_for("3 substitutions on 3 lines")
        self.assertEqual(self.file.read_text(), original)
        self.assertNotIn("Pattern not found", tmux("capture-pane", "-pt", "qf"))
        send(":wq")
        wait_for("qf-test>", at_end=True)
        self.assertEqual(self.file.read_text(), "first new keep\nnew spare\nthird new keep\n")
        self.assertEqual(self.other.read_text(), "old KVVM\n")

        self.file.write_text(original)
        launch("cdo", "s/old/new/gc")
        self.file.write_text("concurrent change\n" + original)
        send(":QfApply")
        wait_for("changed or disappeared")
        send(":qa!")
        wait_for("qf-test>", at_end=True)
        self.assertEqual(self.file.read_text(), "concurrent change\n" + original)

        self.file.write_text(original)
        launch("cdo", "s/old/new/gc")
        self.run_ide("qf", "colder")
        send(":QfApply")
        wait_for("active list changed in another shell")
        send(":qa!")
        wait_for("qf-test>", at_end=True)
        self.assertEqual(self.file.read_text(), original)
