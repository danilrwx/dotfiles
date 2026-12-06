# Neovim — plugin-free config

A hand-rolled Neovim setup with **no plugin manager and no third-party plugins**.
Everything below (fuzzy picker, git signs, git helper, file manager, sessions,
completion) is native Lua on top of built-in Neovim + a few external CLIs. Fast
to start, nothing to lock or break on update.

It grows with what the machine has: a module whose tool is missing (a language
server, git, tmux, scip-tags) stays off without a word. Neovim itself is the latest
release, from GitHub on Linux (`lib/install-nvim.sh`, each `./install`), the package
on OpenBSD; where there is none, `$EDITOR` is Vim with `.vimrc`.

`<leader>` is <kbd>Space</kbd>.

## Requirements

| Tool | Used for |
|------|----------|
| `git`, `bash` | git signs, git helper, blame |
| `ugrep` (or `grep`) | live grep picker and `:Grepq` (ugrep preferred, falls back to grep) |
| `fd` (optional) | `<leader>F` file list (falls back to `git ls-files`; `fdfind` on Ubuntu, `install` links it as `fd`) |
| `gh` / `glab` (optional) | open PR/MR for a commit (GitHub / GitLab) |
| `tmux` (optional) | playbook runner |
| `go`, `golangci-lint` (optional) | `:Lint` (golangci-lint, else `go vet`) |
| `scip-tags` (optional) | Ctrl-] by the index, `:Tags` (the VM has it, `lib/install-vm.sh`) |
| language servers | `gopls`, `clangd`, `helm-ls`, `golangci-lint-langserver` — auto-skipped if the binary is absent |

## Layout

```
init.lua            options, leader, the paper theme, global maps, grepprg, undo, :Tags
plugin/             feature modules, auto-sourced on start
  picker.lua          fuzzy picker keymaps/commands (Files/Grep/Buffers/…)
  git.lua             git helper keymaps/commands (log/blame/status/PR)
  gitsigns.lua        native git signs + hunk actions
  lsp.lua             enable servers, completion, code lens, format-on-save
  diagnostics.lua     workspace diagnostics picker, :Lint -> quickfix
  quickfix.lua        :Grepq / quickfix toggle
  oil.lua             file manager (edit the dir like a buffer)
  session.lua         auto save/restore per-cwd sessions
  playbook.lua        run playbook.sh lines in the pane below (tmux)
  clipboard.lua       yank mirroring to bin/clip (desktop, or OSC 52 over ssh)
  tags.lua            Ctrl-]: scip-tags, then the language server, then tags files
  syntax.lua          Vim's syntax files, never treesitter
  markdown.lua        markdown by Vim's syntax, concealed
  hover.lua           LSP hover markdown by the same syntax
  editing.lua         flash the yank, back to the last place in a file
lua/                engine code (picker/*, git.lua, session.lua)
lsp/                per-server configs (mostly vendored from nvim-lspconfig)
```

## Keymaps

### General / editing

| Key | Action |
|-----|--------|
| `<C-d>` / `<C-u>` | half-page down/up, centred (`zz`) |
| `<C-l>` | clear search highlight |
| `-` | open Oil in the current file's directory |

### Buffers & windows

| Key | Action |
|-----|--------|
| `<S-l>` / `<S-h>` | next / previous buffer |
| `<A-q>` | delete current buffer |
| `<leader>b` | buffer picker (`<C-d>` deletes in-list) |

### Files & search (picker)

| Key | Action |
|-----|--------|
| `<leader>f` | git-tracked files (`git ls-files`) |
| `<leader>F` | all files (`fd`, else git) |
| `<leader>/` | live grep (normal); in visual mode greps the selection |
| `<leader>?` | live grep the word under the cursor |
| `<leader>'` | resume last picker (query + list position restored) |
| `<leader>"` | resume the picker before that |

### In-picker keys

| Key | Action |
|-----|--------|
| `<C-n>`/`<Down>`, `<C-p>`/`<Up>` | move selection |
| `<C-g>` | jump to top |
| `<CR>` | open |
| `<C-s>` / `<C-v>` / `<C-t>` | open in split / vsplit / tab |
| `<C-x>` | mark row (multi-select) |
| `<Tab>` | send results (or marks) to quickfix |
| `<C-f>` / `<C-b>` | page down / up |
| `<A-f>` / `<A-b>` | scroll the preview |
| `<C-/>` | toggle preview pane |
| `<C-o>` | previous picker (history) |
| `<Esc>` / `<C-c>` | close |
| `<C-d>` | delete (buffers / sessions pickers) |
| `<A-g>` | live grep: toggle grep-pattern / file-filter mode |
| `<A-r>` | live grep: toggle regex (ERE) / fixed-string |

### Git — signs & hunks (`gitsigns.lua`)

| Key | Action |
|-----|--------|
| `]c` / `[c` | next / previous hunk (native `]c`/`[c` in diff mode) |
| `ghp` | preview hunk (inline float) |
| `ghs` / `ghS` | stage hunk / stage whole buffer |
| `ghu` / `ghU` | undo hunk (revert in buffer) / reset buffer to index |
| `ghd` / `ghD` | diff split vs index / vs HEAD (`q` closes) |
| `ih` | hunk text object (`dih`, `yih`, `Vih`) |

### Git — history & blame (`git.lua`)

| Key | Action |
|-----|--------|
| `<leader>gc` | repo log picker (preview commit diff) |
| `<leader>gs` | status picker (`<C-s>` stage / `<C-u>` unstage) |
| `<leader>gf` | current file's commit history (picker) |
| `<leader>gl` | current file's full log with patches (fugitive-style, in a tab) |
| `<leader>gh` | changed hunks across the repo (picker) |
| `ghb` | detailed blame float for the current line |
| `ghB` | toggle full-file blame annotations |
| `gho` | open the PR/MR for the line's commit (browser) |

In blame floats / git log buffers: `<CR>` opens the commit under the cursor,
`o` opens its PR/MR, `q`/`<Esc>` closes.

Current-line blame is always on (subtle right-aligned virtual text); toggle with
`:GitLineBlameToggle`.

### LSP

Uses Neovim's **built-in** LSP defaults, plus two added maps (`grf` format,
`grc` run the code lens under the cursor):

| Key | Action |
|-----|--------|
| `K` | hover |
| `grn` | rename |
| `gra` | code action (normal & visual) |
| `grr` | references |
| `gri` | implementation |
| `grt` | type definition |
| `gO` | document symbols |
| `<C-s>` (insert) | signature help |
| `grf` | format buffer (added; also runs on save for Go) |
| `grc` | run the code lens under the cursor (e.g. gopls "go generate") |
| `[d` / `]d` | previous / next diagnostic |

Completion is native (`vim.lsp.completion`, autotrigger) with
`completeopt=menuone,noselect,noinsert,fuzzy,popup`.

### Diagnostics & quickfix

| Key | Action |
|-----|--------|
| `<leader>D` | workspace LSP diagnostics picker (all buffers) |
| `<leader>q` | toggle the quickfix window |

`<leader>D` (= `:Picker diagnostics`) is the workspace LSP diagnostics list
`:Picker! diagnostics` scopes it to the
current buffer. Separately, `:Lint` runs the project linter
(`golangci-lint run ./...`, else `go vet ./...`) into the quickfix — that covers
files you haven't opened, which the LSP doesn't report.

### Oil (file manager)

Open with `-`. Edit the directory listing like a normal buffer, then `:w` to
apply (creates/deletes/renames/copies; asks to confirm).

| Key | Action |
|-----|--------|
| `<CR>` | open file / enter directory |
| `-` | go up a directory |
| `cc` / `S` | rename the entry on the current line |
| `:w` | apply the pending changes |

### Playbook

In a `playbook.sh` buffer, `<CR>` sends the current line (or the visual
selection) to the pane below and runs it. The target is `vim.g.playbook_target`
(default `{last}`).

### Sessions

Auto-saved per cwd on exit, auto-restored on a bare `nvim` (no file args).

| Key | Action |
|-----|--------|
| `<leader>s` | session picker (`<C-d>` deletes) |

Commands: `:SessionSave`, `:SessionRestore`, `:SessionDelete`.

### Clipboard

Every yank is mirrored to the clipboard through `bin/clip`: on a desktop by its tool, over ssh (box, the VM) by tmux and the terminal, OSC 52. `<leader>dd` copies `path:line` of the current position.

## Commands

Every picker is opened by one command — `:Picker {name}` (Tab-completes), so a
forgotten picker is one `<Tab>` away:

```
:Picker <Tab>   files  gfiles  buffers  livegrep  git_hunks  git_commits
                git_status  git_file_history  diagnostics  sessions
:Picker livegrep foo   " opens live grep seeded with "foo"
```

Other commands:

| Command | Action |
|---------|--------|
| `:Picker {name}` | open a picker by name (see above) |
| `:Lint` | run the project linter (golangci-lint / go vet) into the quickfix |
| `:GitFileLog` | current file's full log with patches (in a tab) |
| `:GitBlame` / `:GitBlameLine` / `:GitLineBlameToggle` / `:GitOpenPR` | blame / PR |
| `:Grepq {pattern}` | grep into quickfix (uses `grepprg`) |
| `:Session{Save,Restore,Delete}` | sessions |
| `:Oil [dir]` | file manager |
| `:Tags` | make `./tags` by scip-tags (`bin/scip-tags-update`) |

## Highlighting

No treesitter: Vim's syntax files, the same as in Vim, and LSP semantic tokens
dropped. The one theme is Vim's too (`config/vim/colors/paper.vim`, built from
`config/themes/templates/vim.vim`): no colours of its own, the terminal's text on
its ground, so it suits any terminal theme; the words of the language bold,
comments and the preprocessor italic, the rest plain, selections turned over.

## Tags

Ctrl-] asks the scip-tags index first (`./tags`, made by `:Tags`): exact, into the
dependencies in Go's module cache, and with no server to wait for. Where it has
nothing, the language server answers, then plain tags files. The plugin comes with
scip-tags into `~/.vim/pack`, which nvim reads as well.

## Notes

- `.h` opens as C.
- No statusline (`laststatus=0`) and no bufferline — deliberately minimal. The
  line number column doubles as the git-sign column (`statuscolumn`).
- Git signs diff the **live buffer** against the index, so they update before you
  save. Symlinks are skipped (git blames the target, not the followed content).
