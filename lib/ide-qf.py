"""Persistent quickfix lists for shell navigation and native Vim batch edits."""

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from uuid import uuid4


CHECKOUT = Path(__file__).resolve().parents[1]
HISTORY_LIMIT = 10
USAGE = "usage: qf [next | prev | colder | cnewer | cfilter TEXT | cdo EX | cfdo EX]"


class QuickfixError(Exception):
    pass


class History:
    def __init__(self, root):
        home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
        self.path = Path(home) / "dotfiles" / "quickfix.sqlite3"
        self.key = os.fsencode(root)

    def read(self):
        if not self.path.exists():
            return None
        with closing(sqlite3.connect(self.path)) as db:
            if not db.execute("select 1 from sqlite_master where type='table' and name='history'").fetchone():
                return None
            return self._record(db)

    def write(self, expected, history):
        previous_umask = os.umask(0o077)
        try:
            self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("begin immediate")
                db.execute("create table if not exists history (worktree blob primary key, record text not null)")
                if self._record(db) != expected:
                    raise QuickfixError("list changed in another shell. Run qf again.")
                db.execute("insert into history values (?, ?) on conflict(worktree) do update set record=excluded.record",
                           (self.key, json.dumps(history)))
        finally:
            os.umask(previous_umask)

    def _record(self, db):
        row = db.execute("select record from history where worktree=?", (self.key,)).fetchone()
        return row[0] if row else None


def add_list(history, entries, files, source, search):
    lists = history["lists"][:history["active"] + 1]
    lists.append({"id": uuid4().hex, "entries": entries, "files": files, "source": source,
                  "search": search, "position": 0})
    lists = lists[-HISTORY_LIMIT:]
    return {"lists": lists, "active": len(lists) - 1}


def text(value):
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in str(value))


def summary(root, active):
    position = active["position"] + 1
    return f'{text(active["source"])} | {text(root)} | {position}/{len(active["entries"])}'


def stale(path, search):
    return QuickfixError(f"{text(path)} changed or disappeared. Run {text(search)} again.")


def file_stamp(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def snapshot(path, search):
    try:
        # A file replaced with a pipe must not block quickfix.
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as file:
            info = os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise stale(path, search)
            content = file.read()
        stamp = file_stamp(info)
        if file_stamp(path.stat()) != stamp:
            raise stale(path, search)
    except OSError as error:
        raise stale(path, search) from error
    return content, stamp + [hashlib.sha256(content).hexdigest()]


def matches(stream):
    data = stream.read()
    start = 0
    while start < len(data):
        try:
            path_end = data.index(b"\0", start)
            line_end = data.index(b"\0", path_end + 1)
            end = data.index(b"\n", line_end + 1)
            path = data[start:path_end]
            line = int(data[path_end + 1:line_end])
            column_end = data.find(b"\0", line_end + 1, end)
            column = int(data[line_end + 1:column_end]) if column_end != -1 else None
            if not path or line < 1 or (column is not None and column < 1):
                raise ValueError
        except ValueError as error:
            raise QuickfixError("invalid Git search result") from error
        content_start = (column_end if column is not None else line_end) + 1
        yield os.fsdecode(path), line, column, data[content_start:end]
        start = end + 1


def save(root, pattern, query, start_file):
    options = ["s", "--qf", *([] if pattern == "-F" else ["-E"])]
    if query.startswith("-"):
        options.append("--")
    source = shlex.join([*options, query])
    started = Path(start_file).stat().st_mtime_ns
    entries, files = [], {}
    previous = None
    for path, line, column, content in matches(sys.stdin.buffer):
        if path != previous:
            data, fingerprint = snapshot(root / path, source)
            if fingerprint[3] > started or fingerprint[4] > started:
                raise stale(root / path, source)
            lines = data.split(b"\n")
            files[path] = fingerprint
            previous = path
        if line > len(lines) or lines[line - 1] != content:
            raise stale(root / path, source)
        entry = {"path": path, "line": line, "text": content.decode("utf-8", "replace")}
        if column is not None:
            entry["column"] = column
        entries.append(entry)
    if not entries:
        raise QuickfixError("no matches")

    store = History(root)
    expected = store.read()
    history = json.loads(expected) if expected is not None else {"active": -1, "lists": []}
    history = add_list(history, entries, files, source, source)
    store.write(expected, history)
    print(summary(root, history["lists"][-1]))


def verify_files(root, active, files):
    for path in files:
        _, current = snapshot(root / path, active["search"])
        if current != active["files"][path]:
            raise stale(root / path, active["search"])


def select(active):
    entries = active["entries"]
    labels = []
    for index, entry in enumerate(entries):
        mark = ">" if index == active["position"] else " "
        location = f'{entry["path"]}:{entry["line"]}'
        if "column" in entry:
            location += f':{entry["column"]}'
        labels.append(f'{mark} {text(location)}: {text(entry["text"])}')
    picker = subprocess.run(["pick", "qf"], input="\n".join(labels) + "\n",
                            text=True, stdout=subprocess.PIPE)
    if picker.returncode:
        return None
    answer = picker.stdout.strip()
    if not answer.isascii() or not answer.isdecimal() or len(answer) > 9:
        raise QuickfixError("invalid picker selection")
    index = int(answer) - 1
    if not 0 <= index < len(entries):
        raise QuickfixError("invalid picker selection")
    return index


def batch(root, active, operation, ex):
    vim = shutil.which("vim")
    if vim is None:
        raise QuickfixError(f"{operation} requires Vim")
    version = subprocess.run([vim, "--version"], capture_output=True)
    if not version.stdout.startswith(b"VIM - Vi IMproved") or b"+quickfix" not in version.stdout:
        raise QuickfixError(f"{operation} requires Vim with quickfix support")
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise QuickfixError(f"{operation} requires an interactive terminal")

    verify_files(root, active, active["files"])
    entries = active["entries"]
    items = [{"filename": str(root / entry["path"]), "lnum": entry["line"],
              "col": entry.get("column", 0), "text": entry["text"]} for entry in entries]
    if operation == "cdo":
        count = "1 entry" if len(entries) == 1 else f"{len(entries)} entries"
    else:
        total = len(active["files"])
        count = "1 file" if total == 1 else f"{total} files"
    request = {
        "root": str(root), "files": active["files"], "search": active["search"],
        "list_id": active["id"], "items": items, "position": active["position"] + 1,
        "title": summary(root, active),
        "command": f"{operation} {ex}", "count": count,
    }
    print(f'qf: {count}. In Vim, :QfApply runs :{text(request["command"])}', flush=True)
    with tempfile.TemporaryDirectory(prefix="dotfiles-qf.") as directory:
        path = Path(directory) / "request.json"
        path.write_text(json.dumps(request), encoding="utf-8")
        env = os.environ | {"DOTFILES_QF_REQUEST": str(path),
                            "DOTFILES_QF_PYTHON": sys.executable,
                            "DOTFILES_QF_HELPER": str(Path(__file__).resolve())}
        return subprocess.call([vim, "-N", "-u", "NONE", "-i", "NONE", "-n",
                                "-S", str(CHECKOUT / "config/vim/qf.vim")], env=env)


def browse(root, arguments):
    command = arguments[0] if arguments else ""
    if arguments and not (
        (command in {"next", "prev", "colder", "cnewer"} and len(arguments) == 1)
        or (command in {"cfilter", "cdo", "cfdo"} and len(arguments) == 2 and arguments[1])
    ):
        raise QuickfixError(USAGE)

    store = History(root)
    expected = store.read()
    if expected is None:
        raise QuickfixError("no list for this worktree. Run s --qf QUERY.")
    history = json.loads(expected)
    slot = history["active"]
    active = history["lists"][slot]
    if command in {"colder", "cnewer"}:
        slot += -1 if command == "colder" else 1
        if not 0 <= slot < len(history["lists"]):
            raise QuickfixError(f"no {'older' if command == 'colder' else 'newer'} list")
        history["active"] = slot
        store.write(expected, history)
        print(summary(root, history["lists"][slot]))
        return 0
    if command == "cfilter":
        query = arguments[1]
        entries = [entry for entry in active["entries"] if query in entry["path"] or query in entry["text"]]
        if not entries:
            raise QuickfixError("no matches")
        files = {entry["path"]: active["files"][entry["path"]] for entry in entries}
        source = f'{active["source"]} | {shlex.join(arguments)}'
        history = add_list(history, entries, files, source, active["search"])
        store.write(expected, history)
        print(summary(root, history["lists"][-1]))
        return 0
    if command in {"cdo", "cfdo"}:
        return batch(root, active, command, arguments[1])

    if command:
        index = active["position"] + (1 if command == "next" else -1)
        if not 0 <= index < len(active["entries"]):
            raise QuickfixError(f"{'last' if command == 'next' else 'first'} entry")
    else:
        print(summary(root, active), file=sys.stderr)
        index = select(active)
        if index is None:
            return 1
    if store.read() != expected:
        raise QuickfixError("list changed in another shell. Run qf again.")
    entry = active["entries"][index]
    verify_files(root, active, [entry["path"]])
    status = subprocess.call([str(CHECKOUT / "lib/ide-edit"), str(root / entry["path"]),
                              str(entry["line"]), str(root)])
    if status == 0:
        if index != active["position"]:
            active["position"] = index
            store.write(expected, history)
        print(summary(root, active), file=sys.stderr)
    return status


def check_request(path, filename=None):
    request = json.loads(Path(path).read_text(encoding="utf-8"))
    root = Path(request["root"])
    if filename is None:
        record = History(root).read()
        if record is None:
            raise QuickfixError("list changed in another shell. Run qf again.")
        history = json.loads(record)
        if history["lists"][history["active"]]["id"] != request["list_id"]:
            raise QuickfixError("active list changed in another shell. Run qf again.")
        paths = request["files"]
    else:
        paths = [str(Path(filename).relative_to(root))]
    verify_files(root, request, paths)


def main():
    action, path, *args = sys.argv[1:]
    if action == "save":
        save(Path(path), *args)
    elif action == "check":
        check_request(path, *args)
    else:
        return browse(Path(path), args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (QuickfixError, OSError, sqlite3.Error) as error:
        print(f"qf: {error}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
