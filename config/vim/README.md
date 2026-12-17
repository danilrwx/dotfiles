# Vim without LSP

The only editor here: the root [`.vimrc`](../../.vimrc), linked to `~/.vimrc` by
`./install`, for recent Vim 9.1/9.2, focused on C and Zig, with occasional
Go reading. No ALE, plugin manager, external plugins or language servers.

Open files and run project searches from the [shell](../../README.md#work-from-the-shell).
Use `/` and `?` to search within the current Vim buffer.

Vim stores swap files and write backups under `~/.local/state/vim/`, or under
`$XDG_STATE_HOME/vim/` when set.

## OpenBSD

Use package Vim rather than the base system's vi (nvi). On OpenBSD-current the
terminal Vim build is the default flavour:

```sh
doas pkg_add vim--
```

Use packages for your installed OpenBSD release. Install `zig` for Zig builds
or `go` for Go builds.

## Tags and Go navigation

For optional SCIP navigation, run `DOTFILES_INSTALL_SCIP_TAGS=1 ./install` in the
development VM to install `scip-tags`, `scip-go` and the Vim integration.
Run `scip-tags-update` from the project root or use `:Tags` (Space Shift-T)
in Vim. Vim reports when indexing starts
and finishes. Check `:messages` for the result and any errors. For Go modules
the command builds a SCIP index. Other languages can supply an `index.scip`
in the project root.
Vim also reads existing `tags` files up the current file's directory tree.

Ctrl-] jumps to the indexed definition, Ctrl-T returns, and Space t selects
among matching names. `:ScipTagsReferences` puts indexed references in quickfix.
For Go, `gd` also jumps to the indexed definition.

The installed SCIP integration supports definitions and references. For
type-checked Go implementations, an optional `gopls` binary can run a one-shot
query from the shell. Use the interface or method's line and byte column
in the saved source file. The same position works with `gopls definition`.
[Go navigation commands](https://go.dev/gopls/features/navigation)

```sh
gopls implementation 'path/to/file.go:27:8'
```

## Display

Vim starts with syntax highlighting off and absolute line numbers in the normal
text color. Enable syntax highlighting in the current session with `:syntax enable`.

## Review changes

Run `git-review mr`, `git-review pr`, or `git-review branch` from the repository
to pick a target in fzf. The MR and PR pickers show up to 100 open requests.
The branch picker lists branches directly from `origin` and fetches the selected
branch before opening Vim. The default base is the default branch on `origin`.
Pass an explicit target with `git-review mr 123`, `git-review pr 123`, or
`git-review branch feature origin/main` to skip the picker.

The script requires Vim and Python 3, plus jq and either `glab` or `gh` for
MR or PR review. All three commands review changes from `origin`.

Vim opens the unified diff. Use `]c` and `[c` to move between hunks and Enter
to open the source in a split. `:ReviewLocations` opens the location list
and `:ReviewDiff` returns to the patch. A worktree with local changes is kept
when Vim exits.

Press `c` on a source line in the diff to open a comment buffer, then save it
with `:write`. Saved comments are available when you reopen the same diff.
`:ReviewDrafts` shows their directory. For MR and PR reviews, `:ReviewUpload`
uploads saved comments as private drafts. Submit the review on GitLab or GitHub.
For branches, comments stay local.

## Keys and workflow

Command-line completion uses a vertical popup menu. Tab opens it; Up/Down select a match.

| Key | Action |
|---|---|
| Space b | List buffers, then choose with `:buffer` |
| Space t | Choose a matching tag for the word under the cursor |
| Space Shift-T | Generate/update the project's tags file |
| Ctrl-] / Ctrl-T | Jump to tag / return |
| gd / Ctrl-] in Go | Go to the indexed definition |
| gc, gcc | Comment a motion or selection, a line |
| % | Also jumps between if/endif-style pairs and tags |
| Ctrl-L | Clear search highlighting |
| Space dd | Copy path:line, when a clipboard tool is available |

- Native autocomplete suggests words/tags, not types or project API members.
  Ctrl-N / Ctrl-P also trigger word completion. In C, Ctrl-X Ctrl-O uses Vim's
  built-in `ccomplete`, based on includes/tags; it is not compiler-accurate.
- Go: `gq` uses the bundled gofmt integration.
- `:cnext` / `:cprevious` navigate quickfix results. Use `:cfile` to load a
  compatible result file from a shell command, or `:colder` / `:cnewer` to
  switch between quickfix lists.
- Indentation uses Vim's bundled filetype settings. Markdown wraps at word boundaries.
- Plain yanks also copy through `bin/clip`. In Box the text reaches the host
  clipboard through the terminal (OSC 52).
- In playbook.sh, Enter sends a line/selection to tmux. The target is
  `g:playbook_target` or `{last}`.
