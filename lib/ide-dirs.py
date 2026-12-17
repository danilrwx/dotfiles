"""List directories within a worktree, or worktree roots outside Git."""
import os
import sys


inside = bool(sys.argv[1])
pending = [b'.']
while pending:
    path = pending.pop()
    if path != b'.' and os.path.exists(path + b'/.git'):
        if not inside:
            sys.stdout.buffer.write(path + b'\0')
        continue
    if inside:
        sys.stdout.buffer.write(path + b'\0')
    try:
        with os.scandir(path) as entries:
            children = [entry.path for entry in entries
                        if entry.name != b'.git' and entry.is_dir(follow_symlinks=False)]
    except (PermissionError, FileNotFoundError, NotADirectoryError):
        continue
    # Bash sorts the trailing slash as part of each */ match.
    pending.extend(sorted(children, key=lambda child: child + b'/', reverse=True))
