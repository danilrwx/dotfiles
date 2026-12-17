"""Map unified diff lines to source positions and upload saved review drafts."""

import ast
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit


HUNK = re.compile(rb"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def patch_path(line):
    path = line[4:].rstrip(b"\n").removesuffix(b"\t")
    if path.startswith(b'"'):
        path = ast.literal_eval((b"b" + path).decode("ascii"))
    return None if path == b"/dev/null" else os.fsdecode(path[2:])


def prepare(directory, kind, number, head):
    positions, locations = {}, []
    old_path = new_path = None
    old_line = new_line = 0
    in_hunk = False
    first_change = False
    with (directory / "changes.diff").open("rb") as patch:
        for index, line in enumerate(patch, 1):
            if line.startswith(b"diff --git "):
                old_path = new_path = None
                in_hunk = False
                continue
            hunk = HUNK.match(line)
            if hunk:
                old_line, new_line = map(int, hunk.groups())
                in_hunk = first_change = True
                heading = line.decode(errors="replace").strip()
                continue
            if not in_hunk:
                if line.startswith(b"--- "):
                    old_path = patch_path(line)
                elif line.startswith(b"+++ "):
                    new_path = patch_path(line)
                continue
            prefix = line[:1]
            if prefix not in (b" ", b"-", b"+"):
                continue
            positions[index] = {
                "old_path": old_path,
                "new_path": new_path,
                "old_line": old_line if prefix != b"+" else None,
                "new_line": new_line if prefix != b"-" else None,
                "worktree_line": max(1, new_line),
            }
            if first_change and prefix != b" " and new_path:
                locations.append({"filename": new_path, "lnum": max(1, new_line), "text": heading})
                first_change = False
            old_line += prefix != b"+"
            new_line += prefix != b"-"
    metadata = json.loads((directory / "remote.json").read_text())
    review = {"kind": kind, "number": number, "head": head, "remote": metadata, "positions": positions}
    (directory / "review.json").write_text(json.dumps(review))
    (directory / "locations.json").write_text(json.dumps(locations))


def api(cli, host, endpoint, payload=None):
    command = [cli, "api", "--hostname", host, endpoint]
    if payload is None:
        return json.loads(subprocess.check_output(command))
    subprocess.run(
        [*command, "--method", "POST", "--input", "-"],
        input=json.dumps(payload).encode(),
        stdout=subprocess.DEVNULL,
        check=True,
    )


def upload(directory, review_file):
    review = json.loads(review_file.read_text())
    if review["kind"] == "branch":
        raise ValueError(f"Branch comments are local. Drafts: {directory}")
    drafts = []
    for path in sorted(directory.glob("*.md"), key=lambda note: int(note.stem)):
        if path.with_suffix(".uploaded").exists():
            continue
        body = path.read_text().strip()
        if body:
            drafts.append((path, review["positions"][path.stem], body))
    if not drafts:
        print("No saved drafts to upload.")
        return

    remote = review["remote"]
    number = review["number"]
    host = urlsplit(remote.get("web_url") or remote["url"]).netloc
    if review["kind"] == "mr":
        project = remote["target_project_id"]
        endpoint = f"projects/{project}/merge_requests/{number}"
        refs = remote["diff_refs"]
        if api("glab", host, endpoint)["diff_refs"] != refs:
            raise ValueError("The MR diff changed. Open the latest version before uploading.")
        for path, anchor, body in drafts:
            position = {key: anchor[key] for key in ("old_line", "new_line") if anchor[key] is not None}
            position["old_path"] = anchor["old_path"] or anchor["new_path"]
            position["new_path"] = anchor["new_path"] or anchor["old_path"]
            api("glab", host, endpoint + "/draft_notes", {
                "note": body,
                "position": {**refs, "position_type": "text", **position},
            })
            path.with_suffix(".uploaded").touch()
    else:
        project = urlsplit(remote["url"]).path.split("/pull/")[0].strip("/")
        endpoint = f"repos/{project}/pulls/{number}"
        current = api("gh", host, endpoint)
        if current["head"]["sha"] != review["head"] or current["base"]["ref"] != remote["baseRefName"]:
            raise ValueError("The PR changed. Open the latest version before uploading.")
        comments = []
        for _, anchor, body in drafts:
            comments.append({
                "path": anchor["new_path"] or anchor["old_path"],
                "line": anchor["new_line"] or anchor["old_line"],
                "side": "RIGHT" if anchor["new_line"] is not None else "LEFT",
                "body": body,
            })
        api("gh", host, endpoint + "/reviews", {"commit_id": review["head"], "comments": comments})
        for path, _, _ in drafts:
            path.with_suffix(".uploaded").touch()
    print(f"Uploaded {len(drafts)} draft(s). Submit the review on the forge when ready.")


if __name__ == "__main__":
    try:
        if sys.argv[1] == "prepare":
            prepare(Path(sys.argv[2]), *sys.argv[3:])
        else:
            directory = Path(sys.argv[2])
            with (directory / "upload.lock").open("a") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise ValueError("An upload is already in progress.") from None
                upload(directory, Path(sys.argv[3]))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Review: {error}")
