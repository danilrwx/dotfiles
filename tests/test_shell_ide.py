import os
from pathlib import Path
import pty
import select
import shlex
import shutil
import subprocess
import tempfile
import time
import unittest

REPO = Path(__file__).resolve().parents[1]


class ShellIDE(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.home = self.directory / "home"
        self.home.mkdir()
        (self.home / "dotfiles").symlink_to(REPO)
        self.tools = self.directory / "tools"
        self.tools.mkdir()
        self.state = self.directory / "state"
        self.menu = self.directory / "menu"
        self.opened = self.directory / "opened"
        self.checkout = self.directory / "checkout : #{session_name};"
        self.checkout.mkdir()
        self.file = "-odd : 'name';"
        self.env = {
            "HOME": str(self.home),
            "PATH": f"{self.tools}:{REPO / 'bin'}:/usr/bin:/bin",
            "XDG_STATE_HOME": str(self.state),
            "GIT_CONFIG_NOSYSTEM": "1",
            "LC_ALL": "C.UTF-8",
            "TERM": "xterm-256color",
            "EDITOR": str(self.tools / "test-editor"),
            "IDE_MENU": str(self.menu),
            "IDE_OPENED": str(self.opened),
        }
        self.tool("pick", 'cat > "$IDE_MENU"; [ "$IDE_PICK" != cancel ] || exit 1\n'
                  'if [ -z "$IDE_PICK" ]; then echo 1; else\n'
                  '  awk -v needle="$IDE_PICK" \'index($0, needle) {print NR; exit}\' "$IDE_MENU"\nfi\n')
        self.tool("test-editor", 'printf "%s\\n" "$@" > "$IDE_OPENED"\n')
        self.git("init", "-q", "-b", "main")
        (self.checkout / self.file).write_text("first\nliteral a.b main\n")
        (self.checkout / "deleted").touch()
        (self.checkout / ".gitignore").write_text("ignored*\n")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "commit", "-qm", "base")

    def tool(self, name, body):
        path = self.tools / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)
        return path

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.checkout,
                                       env=self.env, text=True).strip()

    def run_ide(self, *args, cwd=None, status=0, **env):
        result = subprocess.run(args, cwd=cwd or self.checkout, env=self.env | env,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def test_file_search_and_recent_outside_tmux(self):
        other = self.directory / "linked"
        self.git("worktree", "add", "-qb", "linked", str(other))
        (other / self.file).write_text("first\nsecond\nliteral a.b other\n")
        (self.checkout / "new : untracked").write_text("literal a.b untracked\n")
        (self.checkout / "ignored : untracked").write_text("literal a.b ignored\n")
        (self.checkout / "zz_generated_test").write_text("literal a.b generated\n")
        (self.checkout / "generated").mkdir()
        (self.checkout / "generated" / "data").write_text("literal a.b generated\n")
        (self.checkout / "deleted").unlink()
        (self.checkout / "subdir").mkdir()
        self.run_ide("s", "a.b", cwd=self.checkout / "subdir", IDE_PICK="new : untracked")
        self.assertEqual(self.opened.read_text().splitlines(),
                         ["+1", str(self.checkout / "new : untracked")])
        self.assertNotRegex(self.menu.read_text(), "ignored|generated|other")
        self.run_ide("v", IDE_PICK="new : untracked")
        self.assertTrue(self.menu.read_text().startswith("new : untracked\n"))
        self.assertNotRegex(self.menu.read_text(), "ignored|deleted")
        self.run_ide("s", "-E", "a.b", cwd=other, IDE_PICK="literal a.b other")
        self.assertEqual(self.opened.read_text().splitlines(), ["+3", str(other / self.file)])
        recent = self.state / "dotfiles" / "ide-recent"
        snapshot = recent.read_bytes()
        self.opened.unlink()
        self.run_ide("v", status=1, IDE_PICK="cancel")
        self.run_ide("s", "no such match", status=1)
        self.run_ide("s", "-E", "[", status=2)
        self.assertFalse(self.opened.exists())
        self.assertEqual(recent.read_bytes(), snapshot)
        # Even a launcher named vim receives only its configured arguments,
        # the line and the path.
        visual = self.tool("vim", 'printf "%s\\n" VISUAL "$@" > "$IDE_OPENED"\n')
        self.run_ide("s", "literal a.b main", VISUAL=f"{visual} --custom")
        self.assertEqual(self.opened.read_text().splitlines(),
                         ["VISUAL", "--custom", "+2", str(self.checkout / self.file)])
        self.opened.unlink()
        self.assertIn("usage: v", self.run_ide("v", "--", self.file, status=1).stderr)
        self.assertFalse(self.opened.exists())
        plain = self.directory / "plain"
        plain.mkdir()
        (plain / self.file).write_text("first\nplain match\n")
        self.run_ide("s", "plain match", cwd=plain)
        self.assertEqual(self.opened.read_text().splitlines(), ["+2", str(plain / self.file)])

    def test_directory_navigation(self):
        linked = self.directory / "linked"
        self.git("worktree", "add", "-qb", "linked", str(linked))
        origin = linked / "ignored : empty"
        other = linked / "different : empty"
        origin.mkdir()
        other.mkdir()
        (self.checkout / "main : empty").mkdir()
        (self.checkout / ".hidden directory").mkdir()
        nested_checkout = self.checkout / "nested checkout"
        nested_checkout.mkdir()
        self.git("init", "-q", cwd=nested_checkout)
        (self.checkout / "directory symlink").symlink_to(nested_checkout, target_is_directory=True)
        run = '. "$HOME/dotfiles/config/shell/projects.sh"; "$1" && pwd -P'
        for shell in ("bash", "zsh"):
            if not shutil.which(shell):
                continue
            with self.subTest(shell=shell):
                result = self.run_ide(shell, "-c", run, shell, "wt", cwd=origin)
                self.assertEqual(result.stdout.strip(), str(linked))
                self.assertFalse(self.menu.exists())
                result = self.run_ide(shell, "-c", run, shell, "z", cwd=other)
                self.assertEqual(result.stdout.strip(), str(linked))
                self.assertFalse(self.menu.exists())
                result = self.run_ide(shell, "-c", run, shell, "z", cwd=linked)
                self.assertEqual(result.stdout.strip(), str(other))
                self.assertEqual(self.menu.read_text().splitlines()[0], "./different : empty")
                recent = self.state / "dotfiles" / "ide-recent"
                snapshot = recent.read_bytes()
                self.run_ide(shell, "-c", run, shell, "z", cwd=linked, IDE_PICK="cancel", status=1)
                self.assertEqual(recent.read_bytes(), snapshot)
                self.run_ide(shell, "-c", run, shell, "z", IDE_PICK="main : empty")
                main_menu = self.menu.read_text()
                self.assertIn("./.hidden directory", main_menu)
                self.assertNotRegex(main_menu, "ignored : empty|nested checkout|directory symlink")
                self.menu.unlink()
        plain = self.directory / "plain"
        plain.mkdir()
        nested = self.directory / "project group" / "nested checkout"
        nested.mkdir(parents=True)
        self.git("init", "-q", cwd=nested)
        result = self.run_ide("bash", "-c", run, "bash", "z", cwd=self.directory, IDE_PICK="linked")
        self.assertEqual(result.stdout.strip(), str(linked))
        self.assertCountEqual(self.menu.read_text().splitlines(),
                              [f"./{self.checkout.name}", "./linked", "./project group/nested checkout"])
        result = self.run_ide("bash", "-c", run, "bash", "z", cwd=self.directory)
        self.assertEqual(result.stdout.strip(), str(linked))
        self.assertEqual(self.menu.read_text().splitlines()[0], "./linked")
        self.menu.unlink()
        self.run_ide("bash", "-c", run, "bash", "z", cwd=plain, status=1)
        self.assertFalse(self.menu.exists())

    def test_home_directory_picker_uses_workspace(self):
        cache_checkout = self.home / ".cache" / "unrelated checkout"
        cache_checkout.mkdir(parents=True)
        self.git("init", "-q", cwd=cache_checkout)
        run = '. "$HOME/dotfiles/config/shell/projects.sh"; z && pwd -P'
        self.run_ide("bash", "-c", run, cwd=self.home, status=1)
        self.assertFalse(self.menu.exists())

        workspace = self.home / "w"
        project = workspace / "team" / "source : checkout"
        project.mkdir(parents=True)
        self.git("init", "-q", cwd=project)
        result = self.run_ide("bash", "-c", run, cwd=self.home)
        self.assertEqual(result.stdout.strip(), str(project))
        self.assertEqual(self.menu.read_text().splitlines(), ["./team/source : checkout"])
        self.assertIn(str(workspace), (self.state / "dotfiles" / "ide-recent").read_text())

    def test_worktree_picker_keeps_detached_last(self):
        linked = self.directory / "linked"
        first = self.directory / "detached first"
        second = self.directory / "detached second"
        branch = "feature/align-worktree-paths"
        self.git("worktree", "add", "-qb", branch, str(linked))
        for path in (first, second):
            self.git("worktree", "add", "-q", "--detach", str(path), "HEAD")
        context = self.git("rev-parse", "--path-format=absolute", "--git-common-dir")
        remember = '. "$1"; remember worktree "$2" "$3"'
        for path in (self.checkout, linked, first, second):
            self.run_ide("bash", "-c", remember, "bash", str(REPO / "lib/ide.sh"), context, str(path))

        self.run_ide("wt", IDE_PICK="cancel", status=1)
        detached = f"detached {self.git('rev-parse', 'HEAD')[:12]}"
        width = len(branch)
        self.assertEqual(self.menu.read_text().splitlines(),
                         [f"{branch:<{width}}  {linked}", f"{'main':<{width}}  {self.checkout}",
                          f"{detached:<{width}}  {second}", f"{detached:<{width}}  {first}"])

    @unittest.skipUnless(shutil.which("tmux") and shutil.which("vim"), "requires tmux and Vim")
    def test_worktree_editor_and_agent_panes(self):
        socket = self.directory / "socket"
        tmux = ["tmux", "-S", str(socket)]

        def call(*args, check=True):
            result = subprocess.run([*tmux, *args], env=self.env, cwd=self.checkout,
                                    capture_output=True, text=True, timeout=10)
            if check:
                self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        def wait_for(probe, condition):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                value = probe()
                if condition(value):
                    return value
                time.sleep(0.05)
            self.fail(f"Timed out with {value!r}")

        def send(target, *args):
            call("send-keys", "-t", target, "-l", "--", shlex.join(args))
            call("send-keys", "-t", target, "Enter")

        def capture(target):
            return call("capture-pane", "-p", "-t", target, "-S", "-30")

        vim_args = f"vim -Nu {REPO / '.vimrc'} -i NONE -n"
        (self.home / ".bash_profile").write_text('. "$HOME/.bashrc"\n')
        (self.home / ".bashrc").write_text(
            'export HISTFILE=/dev/null IDE_STARTUP=loaded\ncodex() { printf "AGENT:%s:%s\\n" "$IDE_STARTUP" "$PWD"; read -r; }\n'
            'claude() { printf "CLAUDE:%s:%s\\n" "$IDE_STARTUP" "$PWD"; read -r; }\n'
            f'export PATH={shlex.quote(self.env["PATH"])}\n'
            f'. {shlex.quote(str(REPO / "config/shell/projects.sh"))}\n'
            f'export VISUAL={shlex.quote(vim_args)}\nPS1="ide> "\n')
        (self.checkout / self.file).write_text("dirty in main\n")
        self.git("branch", "existing;")
        self.git("tag", "existing;")
        self.addCleanup(call, "kill-server", check=False)
        call("-f", "/dev/null", "new-session", "-d", "-s", "ide", "-x", "140", "-y", "52")
        origin = call("display-message", "-pt", "ide", "#{pane_id}")
        wait_for(lambda: capture(origin), lambda x: "ide>" in x)
        send(origin, "wt", "fix-receiver")
        linked = self.checkout.with_name(self.checkout.name + ".worktrees") / "fix-receiver"
        work = wait_for(lambda: call("display-message", "-pt", "ide", "#{pane_id}"),
                        lambda pane: pane != origin)
        self.assertIn(self.git("rev-parse", "HEAD"), capture(origin))
        self.assertEqual((self.checkout / self.file).read_text(), "dirty in main\n")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD", cwd=linked), "fix-receiver")
        window = call("display-message", "-pt", work, "#{window_id}")
        nested = linked / "nested : directory"
        nested.mkdir()
        send(work, "cd", str(nested))
        wait_for(lambda: call("display-message", "-pt", work, "#{pane_current_path}"),
                 lambda cwd: cwd == str(nested))
        send(work, "wt")
        wait_for(lambda: call("display-message", "-pt", work, "#{pane_current_path}"),
                 lambda cwd: cwd == str(linked))
        self.assertEqual(call("display-message", "-pt", "ide", "#{window_id}"), window)
        self.assertFalse(self.menu.exists())
        call("rename-window", "-t", window, "renamed")
        call("move-window", "-s", window, "-t", "ide:8")
        call("select-window", "-t", "ide:0")
        send(origin, "wt", "fix-receiver")
        wait_for(lambda: call("display-message", "-pt", "ide", "#{window_id}"),
                 lambda active: active == window)
        self.assertEqual(len(call("list-windows").splitlines()), 2)
        call("new-session", "-d", "-s", "other",
             "-c", str(self.checkout).replace("#", "##") + "/")
        other_shell = call("display-message", "-pt", "other", "#{pane_id}")
        wait_for(lambda: capture(other_shell), lambda x: x.endswith("ide>"))
        send(other_shell, "wt", "fix-receiver")
        wait_for(lambda: call("display-message", "-pt", "other", "#{window_id}"),
                 lambda active: active == window)
        self.assertEqual(call("list-windows", "-t", "other", "-F", "#{window_id}").splitlines().count(window),
                         1)
        collision = linked.with_name("occupied")
        collision.mkdir()
        send(work, "wt", "occupied")
        wait_for(lambda: capture(work), lambda x: "worktree path already exists" in x)
        self.assertEqual(len(call("list-windows").splitlines()), 2)

        saved = linked / "empty : directory" / "saved : file"
        saved.parent.mkdir()
        saved.write_text("one\nneedle a.b\n")
        send(work, "pane", "env", "IDE_PICK=saved : file", "v")
        vim = wait_for(lambda: call("display-message", "-pt", window, "#{pane_id}"),
                       lambda pane: pane != work)
        wait_for(lambda: capture(vim), lambda x: "needle a.b" in x)
        recent = self.state / "dotfiles" / "ide-recent"
        wait_for(recent.read_text, lambda x: "saved" in x)
        send(work, "env", "IDE_PICK=cancel", "v")
        wait_for(lambda: self.menu.read_text().splitlines(),
                 lambda rows: rows and rows[0] == "empty : directory/saved : file")
        call("send-keys", "-t", vim, "-l", ":q")
        call("send-keys", "-t", vim, "Enter")
        wait_for(lambda: call("list-panes", "-t", window), lambda x: len(x.splitlines()) == 1)
        self.assertEqual(recent.read_text().count("saved"), 1)
        send(work, "s", "a.b")
        wait_for(lambda: capture(work), lambda x: "needle a.b" in x)
        self.assertEqual(len(call("list-panes", "-t", window).splitlines()), 1)
        # The saved file wins through history. Check Vim's actual cursor and file.
        call("send-keys", "-t", work, "-l", ':echo expand("%:t") . ":" . line(".")')
        call("send-keys", "-t", work, "Enter")
        wait_for(lambda: capture(work), lambda x: "saved : file:2" in x)
        call("send-keys", "-t", work, "-l", ":q")
        call("send-keys", "-t", work, "Enter")
        wait_for(lambda: capture(work), lambda x: x.endswith("ide>"))
        send(work, "pane", "codex")
        agent = wait_for(lambda: call("display-message", "-pt", window, "#{pane_id}"),
                         lambda pane: pane != work)
        wait_for(lambda: capture(agent), lambda x: f"AGENT:loaded:{linked}" in x)
        send(work, "pane", "claude")
        claude = wait_for(lambda: call("display-message", "-pt", window, "#{pane_id}"),
                          lambda pane: pane not in (work, agent))
        wait_for(lambda: capture(claude), lambda x: f"CLAUDE:loaded:{linked}" in x)
        send(origin, "wt", "existing;")
        wait_for(lambda: (linked.with_name("existing;") / ".git").exists(), bool)
        second = linked.with_name("existing;")
        self.assertEqual(self.git("symbolic-ref", "HEAD", cwd=second), "refs/heads/existing;")
        wait_for(lambda: call("display-message", "-pt", "ide", "#{pane_current_path}"),
                 lambda cwd: cwd == str(second))
        other = call("display-message", "-pt", "ide", "#{pane_id}")
        wait_for(lambda: capture(other), lambda x: x.endswith("ide>"))
        (second / self.file).write_text("first\nsecond worktree only\n")
        send(other, "pane", "s", "second worktree only")
        opened = wait_for(lambda: call("display-message", "-pt", "ide", "#{pane_id}"),
                          lambda pane: pane != other)
        wait_for(lambda: capture(opened), lambda x: "second worktree only" in x)
        self.assertNotIn("saved : file", self.menu.read_text())
        send(other, "pane")
        shell = wait_for(lambda: call("display-message", "-pt", "ide", "#{pane_id}"),
                         lambda pane: pane not in (other, opened))
        wait_for(lambda: capture(shell), lambda x: x.endswith("ide>"))
        self.assertEqual(call("display-message", "-pt", shell, "#{pane_current_path}"), str(second))
        send(shell, "pane", "codex")
        agent = wait_for(lambda: call("display-message", "-pt", "ide", "#{pane_id}"),
                         lambda pane: pane not in (other, opened, shell))
        wait_for(lambda: capture(agent), lambda x: f"AGENT:loaded:{second}" in x)
        argument = "flag with spaces : 'quotes';"
        send(shell, "pane", "bash", "-c", 'printf "COMMAND:%s:%s\\n" "$(pwd -P)" "$1"; read -r',
             "bash", argument)
        command = wait_for(lambda: call("display-message", "-pt", "ide", "#{pane_id}"),
                           lambda pane: pane not in (other, opened, shell, agent))
        wait_for(lambda: capture(command), lambda x: f"COMMAND:{second}:{argument}" in x)
        send(origin, "wt")
        first_row = wait_for(lambda: self.menu.read_text().splitlines(),
                             lambda x: x and x[0].startswith("existing; "))[0]
        self.assertEqual(first_row.split(maxsplit=1), ["existing;", str(second)])

    @unittest.skipUnless(shutil.which("tmux"), "requires tmux")
    def test_tmux_extract_searches_older_output_in_other_sessions(self):
        socket = self.directory / "extract.sock"
        branch = "fix/vm/branch-from-old-scrollback"
        env = self.env | {"IDE_PICK": branch}
        self.tool("fzf", 'cat > "$IDE_MENU"\n'
                  'grep -Fxq -- "$IDE_PICK" "$IDE_MENU" || exit 1\n'
                  'printf "%s\\n%s\\n" "${IDE_KEY:-enter}" "$IDE_PICK"\n')
        history = self.tool("branch-history",
                            f'printf "  %s\\n" {shlex.quote(branch)}\n'
                            'i=0; while [ "$i" -lt 400 ]; do\n'
                            '  printf "another branch history line %s\\n" "$i"\n'
                            '  i=$((i + 1))\ndone\nread -r keep_open\n')

        def tmux(*args, check=True):
            result = subprocess.run(["tmux", "-S", str(socket), *args], env=env,
                                    capture_output=True, text=True, timeout=5)
            if check:
                self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        self.addCleanup(tmux, "kill-server", check=False)
        tmux("-f", "/dev/null", "new-session", "-ds", "elsewhere", "-x", "100", "-y", "24",
             str(history))
        tmux("new-session", "-ds", "picker", "exec bash --noprofile --norc -i")
        deadline = time.monotonic() + 5
        while int(tmux("display-message", "-pt", "elsewhere", "#{history_size}")) <= 200:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        self.assertNotIn(branch, tmux("capture-pane", "-pS", "-200", "-t", "elsewhere"))
        tmux("send-keys", "-t", "picker", "-l", "tmux-extract")
        tmux("send-keys", "-t", "picker", "Enter")
        deadline = time.monotonic() + 5
        while tmux("show-buffer", check=False) != branch:
            self.assertLess(time.monotonic(), deadline, tmux("capture-pane", "-pt", "picker"))
            time.sleep(0.05)
        self.assertEqual(self.menu.read_text().splitlines().count(branch), 1)

        tmux("send-keys", "-t", "picker", "-l", "IDE_KEY=tab tmux-extract")
        tmux("send-keys", "-t", "picker", "Enter")
        deadline = time.monotonic() + 5
        while not tmux("capture-pane", "-pt", "picker").endswith(branch):
            self.assertLess(time.monotonic(), deadline, tmux("capture-pane", "-pt", "picker"))
            time.sleep(0.05)

    @unittest.skipUnless(shutil.which("tmux"), "requires tmux")
    def test_bash_picker_key_bindings(self):
        socket = self.directory / "keys.sock"
        captured = self.directory / "line"
        query = self.directory / "query"
        executed = self.directory / "executed"
        destination = self.checkout / "chosen : directory"
        sibling = self.checkout / "other : directory"
        destination.mkdir()
        sibling.mkdir()
        self.tool("pick", r'''
printf "%s\n" "${2-}" > "$QUERY"
cat > "$IDE_MENU"
case $1 in history) key=EXECUTED ;; path) key=-odd ;; directory) key=${DIRECTORY_CHOICE:-chosen} ;; esac
awk -v key="$key" 'index($0, key) { print NR; exit }' "$IDE_MENU"
''')
        rc = self.home / "keys.bash"
        rc.write_text(r'''
. "$HOME/dotfiles/config/shell/projects.sh"
. "$HOME/dotfiles/config/shell/key-bindings.bash"
PS1='\w keys> '
save_line() { printf "%s\n" "$READLINE_LINE" > "$CAPTURED"; }
bind -x '"\C-x\C-p": save_line'
history -s $'touch "$EXECUTED"\necho entire command'
''')
        env = self.env | {"CAPTURED": str(captured), "QUERY": str(query),
                          "EXECUTED": str(executed), "HISTFILE": "/dev/null"}

        def tmux(*args, check=True):
            result = subprocess.run(["tmux", "-S", str(socket), *args], env=env, cwd=self.checkout,
                                    capture_output=True, text=True, timeout=5)
            if check:
                self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        def wait_for(probe, condition):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                value = probe()
                if condition(value):
                    return value
                time.sleep(0.05)
            self.fail(f"Timed out with {value!r} in {tmux('capture-pane', '-pt', 'keys')!r}")

        def keys(*values):
            tmux("send-keys", "-t", "keys", *values)

        def literal(value):
            tmux("send-keys", "-t", "keys", "-l", value)

        def line():
            captured.unlink(missing_ok=True)
            keys("C-x", "C-p")
            wait_for(captured.exists, bool)
            return captured.read_text()

        self.addCleanup(tmux, "kill-server", check=False)
        tmux("-f", "/dev/null", "new-session", "-ds", "keys", "-x", "140", "-y", "35",
             f"exec /usr/bin/bash --noprofile --rcfile {shlex.quote(str(rc))} -i")
        wait_for(lambda: tmux("capture-pane", "-pt", "keys"), lambda x: x.endswith("keys>"))
        literal("touch ")
        keys("C-r")
        self.assertEqual(line(), 'touch "$EXECUTED"\necho entire command\n')
        self.assertEqual(query.read_text(), "touch \n")
        self.assertFalse(executed.exists())

        keys("C-c")
        literal("ls ")
        keys("C-t")
        expected = subprocess.check_output(["bash", "-c", 'printf "%q " "$1"', "bash", "./" + self.file],
                                           env=env, text=True)
        self.assertEqual(line(), "ls " + expected + "\n")

        keys("C-c")
        literal("echo я tail")
        keys("Left", "Left", "Left", "Left", "C-t")
        self.assertEqual(line(), "echo я " + expected + "tail\n")

        keys("C-c")
        literal("echo keep")
        keys("M-c")
        wait_for(lambda: tmux("display-message", "-pt", "keys", "#{pane_current_path}"),
                 lambda cwd: cwd == str(destination))
        wait_for(lambda: tmux("capture-pane", "-pt", "keys"),
                 lambda x: x.endswith("chosen : directory keys> echo keep"))
        self.assertEqual(line(), "echo keep\n")

        nested = destination / "nested"
        nested.mkdir()
        keys("C-c")
        literal("cd nested; export DIRECTORY_CHOICE=other")
        keys("Enter")
        wait_for(lambda: tmux("display-message", "-pt", "keys", "#{pane_current_path}"),
                 lambda cwd: cwd == str(nested))
        literal("echo keep again")
        keys("M-c")
        wait_for(lambda: tmux("display-message", "-pt", "keys", "#{pane_current_path}"),
                 lambda cwd: cwd == str(sibling))
        self.assertEqual(line(), "echo keep again\n")
        self.assertIn("./other : directory", self.menu.read_text())
        menu = self.menu.read_bytes()
        keys("C-c")
        literal("z")
        keys("Enter")
        wait_for(lambda: tmux("display-message", "-pt", "keys", "#{pane_current_path}"),
                 lambda cwd: cwd == str(self.checkout))
        self.assertEqual(self.menu.read_bytes(), menu)
        keys("M-c")
        wait_for(lambda: tmux("display-message", "-pt", "keys", "#{pane_current_path}"),
                 lambda cwd: cwd == str(sibling))
        self.assertEqual(self.menu.read_text().splitlines()[0], "./other : directory")

    def test_pick_keeps_fzf_defaults(self):
        path = self.directory / "fzf-path"
        path.mkdir()
        (path / "bash").symlink_to(shutil.which("bash"))
        fzf = path / "fzf"
        fzf.write_text('#!/bin/sh\nprintf "%s\\n" "$FZF_DEFAULT_OPTS" "$FZF_DEFAULT_OPTS_FILE" "$@" > "$IDE_MENU"\n'
                       'while IFS= read -r row; do selected=$row; done\nprintf "%s\\n" "$selected"\n')
        fzf.chmod(0o755)
        defaults = "--bind ctrl-f:page-down,ctrl-b:page-up"
        defaults_file = str(self.directory / "fzf.defaults")
        result = subprocess.run([REPO / "bin/pick"], input="first\nsecond\n", text=True,
                                capture_output=True, check=True, timeout=5,
                                env=self.env | {"PATH": str(path), "FZF_DEFAULT_OPTS": defaults,
                                                "FZF_DEFAULT_OPTS_FILE": defaults_file})
        self.assertEqual(result.stdout.strip(), "2")
        options = self.menu.read_text().splitlines()
        self.assertEqual(options[:2], [defaults, defaults_file])
        self.assertIn("--no-print-query", options)
        self.assertIn("--bind=enter:accept,esc:abort", options)

    def test_ctrl_t_from_home_skips_caches_and_keeps_paths(self):
        for directory in (".cache", ".local/share/containers", "go/pkg/mod"):
            (self.home / directory).mkdir(parents=True)
            (self.home / directory / "cache-entry").touch()
        (self.home / ".config").mkdir()
        (self.home / ".config" / "local : settings").touch()
        (self.home / "link to settings").symlink_to(".config/local : settings")
        (self.home / "dangling link").symlink_to("missing")
        command = r'''
. "$HOME/dotfiles/config/shell/key-bindings.bash" 2>/dev/null
READLINE_LINE='ls '
READLINE_POINT=3
_dotfiles_path_widget
printf '%s\n' "$READLINE_LINE"
'''
        result = self.run_ide("bash", "-c", command, cwd=self.home, IDE_PICK="link to settings")
        self.assertEqual(result.stdout, "ls link\\ to\\ settings \n")
        menu = self.menu.read_text().splitlines()
        self.assertIn(".config/local : settings", menu)
        self.assertNotIn("dangling link", menu)
        self.assertFalse(any("cache-entry" in path for path in menu))
        result = self.run_ide("bash", "-c", command, cwd=self.home / ".cache", IDE_PICK="cache-entry")
        self.assertEqual(result.stdout, "ls cache-entry \n")

    def test_picker_without_fuzzy_tools(self):
        # The pipe supplies candidates. The child still has a controlling
        # terminal for the numbered fallback, as it would under tmux or SSH.
        path = self.directory / "fallback"
        path.mkdir()
        (path / "bash").symlink_to(shutil.which("bash"))
        for keys, expected in ((b"2\n", b"\n2\r\n"), (b"\x1b", None)):
            pid, fd = pty.fork()
            if pid == 0:
                script = 'printf "first\\nsecond\\n" | "$1"'
                os.execve("/bin/bash", ["bash", "-c", script, "bash", str(REPO / "bin/pick")],
                          self.env | {"PATH": str(path)})
            output = b""
            deadline = time.monotonic() + 5
            try:
                while b"cancel)> " not in output and time.monotonic() < deadline:
                    if select.select([fd], [], [], 0.1)[0]:
                        output += os.read(fd, 4096)
                self.assertIn(b"cancel)> ", output)
                os.write(fd, keys)
                while time.monotonic() < deadline:
                    if select.select([fd], [], [], 0.1)[0]:
                        try:
                            output += os.read(fd, 4096)
                        except OSError:
                            break
                done, status = os.waitpid(pid, os.WNOHANG)
                self.assertEqual(done, pid, output)
                pid = None
                self.assertEqual(os.waitstatus_to_exitcode(status), 0 if expected else 1)
                if expected:
                    self.assertTrue(output.endswith(expected), output)
            finally:
                os.close(fd)
                if pid:
                    os.kill(pid, 9)
                    os.waitpid(pid, 0)
