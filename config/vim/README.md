# Vim without LSP

The only editor here: the root [`.vimrc`](../../.vimrc), linked to `~/.vimrc` by
`./install`, for recent Vim 9.1/9.2, focused on C and Zig, with occasional
Go reading. No ALE, plugin manager, external plugins or language servers.

Options are applied to the native Vim filetypes of the files you open. File
search uses fd and text search uses ugrep, with a grep fallback.

## OpenBSD

Use package Vim rather than the base system's vi (nvi). On OpenBSD-current the
terminal Vim build is the default flavour:

```sh
doas pkg_add vim-- fd
```

Use packages for your installed OpenBSD release; availability and versions can
vary with release and architecture. Text search uses `ugrep` when installed,
otherwise `grep`. Optional: `universal-ctags` for project navigation,
`zig` for Zig builds, and `go` for Go documentation/builds.
The OpenBSD Universal Ctags executable is named `uctags`:

```sh
uctags -R --languages=C,C++,Go,Zig --exclude=.git --exclude=build .
```

Run this explicitly from the project root and rerun when declarations change.
Vim searches for `tags` up the current file's directory tree.
OpenBSD's base ctags is a different implementation; do not assume it accepts `-R`.

## Project navigation

`./install` in the development VM installs `scip-tags`, `scip-go` and the `scip-tags` Vim package.
Run `:Tags` (Space Shift-T) to refresh `tags`. For Go modules the command builds a
SCIP index. Other languages can supply an `index.scip` in the project root.
Projects without a SCIP index can use Universal Ctags if it is installed.

Ctrl-] jumps to the indexed definition, Ctrl-T returns, and Space t selects
among matching names. `:ScipTagsReferences` puts indexed references in quickfix.
For Go, `gd` also jumps to the indexed definition. When there is no SCIP match
and `godef` is installed, Vim can query `godef` with the current buffer contents.

To install godef, build it with `config/vim/godef/go.mod`, which updates the analysis
dependency for Go 1.27 without changing upstream source:

```sh
cd ~/dotfiles/config/vim/godef
mkdir -p ~/.local/bin
GOWORK=off go build -mod=readonly -o ~/.local/bin/godef github.com/rogpeppe/godef
```

## Theme

One theme (`config/vim/colors/paper.vim`) with no colours of its own: the
terminal's text on the terminal's ground, so it suits any terminal theme, light or
dark. Keywords are bold, comments italic, the selection and the status line turned
over (reverse).

## Keys and workflow

Command-line completion uses a vertical popup menu. Tab opens it; Up/Down select a match.

| Key | Action |
|---|---|
| Space f / Space F | Fuzzy `:find`; type, Tab, Enter |
| Space b | List buffers, then choose with `:buffer` |
| Space / | Search pattern with ugrep/grep, results in quickfix |
| Space / in visual mode | Search the first selected line |
| Space ? | Search the word under the cursor |
| Space q | Toggle quickfix |
| Space m | `:make` using the current buffer's compiler settings |
| Space t | Choose a matching tag for the word under the cursor |
| Space Shift-T | Generate/update the project's tags file |
| Ctrl-] / Ctrl-T | Jump to tag / return |
| gd / Ctrl-] in Go | Go to the indexed definition |
| - | Browse the file's directory using netrw |
| Shift-H / Shift-L | Previous / next buffer |
| Alt-Q | Delete buffer |
| ]q / [q, ]l / [l | Next / previous quickfix, location list entry; ]Q / [Q, ]L / [L jump to the last / first |
| ]b / [b, ]a / [a, ]t / [t | Next / previous buffer, argument, matching tag |
| ] Space / [ Space | Add a blank line below / above |
| gc, gcc | Comment a motion or selection, a line |
| % | Also jumps between if/endif-style pairs and tags |
| Ctrl-L | Clear search highlighting |
| Space dd | Copy path:line, when a clipboard tool is available |
| K in Go | Best-effort `go doc` popup |

In the Go documentation popup, Ctrl-D/Ctrl-U scroll half a page and PageDown/PageUp
scroll a full page. Esc or q closes it. With Vim mouse support enabled, the scrollbar
also accepts mouse-wheel events.

- Native autocomplete suggests words/tags, not types or project API members.
  Ctrl-N / Ctrl-P also trigger word completion. In C, Ctrl-X Ctrl-O uses Vim's
  built-in `ccomplete`, based on includes/tags; it is not compiler-accurate.
- C: run from the project root, provide a Makefile, then `:make`.
- Zig: bundled Vim syntax/ftplugin/compiler support selects `zig build`.
  Use `:compiler zig_test` followed by `:make` to test the current file;
  `:compiler zig_build` restores project builds. Zig must be installed separately.
- Go: `:make` runs `go build`; `gq` uses the bundled gofmt integration.
- `:cnext` / `:cprevious` navigate build/search errors. The two share quickfix;
  `:colder` / `:cnewer` navigate earlier result lists.
- Syntax and indentation use Vim's bundled files. YAML/TPL intentionally remain
  Helm filetypes with YAML syntax; Markdown keeps conceal and word wrapping.
- Plain yanks also copy through wl-copy on Wayland or xclip on X11, if present.
  Yanks remain in Vim registers when those tools/displays are absent.
- In playbook.sh, Enter sends a line/selection to tmux. The target is
  `g:playbook_target` or `{last}`.

## Go documentation limits

`go doc` is a one-shot command, not a resident server. `:GoDoc os.Open` and
`:GoDoc strings.Builder.WriteString` work for standard library declarations.
`K` supplies the dotted expression at the cursor; `:GoDoc TypeName` looks in the
current file's package. Imported aliases and local variable types are not
resolved. For `cpu.Model`, explicitly supply the package/type, e.g.
`:GoDoc example.org/project/pkg CPU.Model`. The popup command accepts explicit package and symbol arguments as well.

No inline type errors, semantic rename, semantic references, code lens, signature
help or type-aware completion. Compiler/build errors appear only when requested.
