vim.g.mapleader = " "

-- disable netrw: directories are opened by our Oil instead (see plugin/oil.lua)
vim.g.loaded_netrw = 1
vim.g.loaded_netrwPlugin = 1

-- One theme, config/vim/colors/paper.vim, the same as Vim's: no colours of its own, the
-- terminal's text on the terminal's ground, so it suits any terminal theme.
vim.o.termguicolors = false
vim.opt.runtimepath:prepend(vim.fn.expand("~/dotfiles/config/vim"))
vim.cmd.colorscheme("paper")
-- the end of a buffer blank: the theme has no colour to hide its ~ in
vim.opt.fillchars:append({ eob = " " })
-- a block in insert mode too, blinking there: a thin bar is lost on paper (mira.vim's)
vim.o.guicursor = "n-v-c-sm:block,i-ci-ve:block-blinkwait0-blinkoff500-blinkon500,r-cr-o:hor20,"
  .. "t:block-blinkon500-blinkoff500-TermCursor"

-- Vim's own packages too: scip-tags puts its plugin in ~/.vim/pack (lib/install-vm.sh).
vim.opt.packpath:append(vim.fn.expand("~/.vim"))

-- .h is C, not C++ (nvim's default)
vim.g.c_syntax_for_h = true

vim.o.autoindent = true
vim.o.expandtab = true
vim.o.tabstop = 2
vim.o.shiftwidth = 2
vim.o.softtabstop = 2
vim.o.smartindent = true

vim.o.number = true
vim.o.updatetime = 100
vim.o.signcolumn = "yes:1"
-- number then the git sign glyph tight against it (%s), no separate sign column
vim.o.statuscolumn = "%=%l%s"
vim.o.laststatus = 0

-- the language servers off for now: none starts by itself (plugin/lsp.lua)
vim.g.lsp_off = true

vim.o.completeopt = "menuone,noselect,noinsert,fuzzy,popup"
vim.o.winborder = "rounded"

vim.o.undofile = true
vim.o.undodir = vim.fn.stdpath("state") .. "/undo"
vim.fn.mkdir(vim.o.undodir, "p")

if vim.fn.executable("ugrep") == 1 then
  vim.o.grepprg = "ugrep -RInkj --tabs=1 --ignore-files --exclude='zz_generated*' --exclude-dir='generated'"
  vim.o.grepformat = "%f:%l:%c:%m,%f+%l+%c+%m,%-G%f|%l|%c|%m"
else
  vim.o.grepprg = "grep -RInH --exclude-dir=.git --exclude='*zz_generated*' --exclude-dir='generated'"
  vim.o.grepformat = "%f:%l:%m"
end

vim.filetype.add({ extension = { yaml = "helm", tpl = "helm" } })

-- ./tags is made by scip-tags (bin/scip-tags-update): :Tags. A buffer with a language
-- server jumps by it (Ctrl-] is the server's there); the tags serve where there is none.
vim.o.tags = "./tags;,tags"
vim.g.scip_tags_update_command = vim.fn.shellescape(vim.fn.expand("~/dotfiles/bin/scip-tags-update"))
vim.api.nvim_create_user_command("Tags", function()
  if vim.fn.exists(":ScipTagsUpdate") == 2 then
    vim.cmd("ScipTagsUpdate")
  else
    vim.cmd("!" .. vim.g.scip_tags_update_command)
  end
end, {})

vim.keymap.set("n", "<c-d>", "<c-d>zz")
vim.keymap.set("n", "<c-u>", "<c-u>zz")
vim.keymap.set("n", "<c-l>", "<cmd>nohlsearch<bar>diffupdate<bar>normal! <c-l><cr>")

vim.keymap.set("n", "-", "<cmd>Oil<cr>", { silent = true })

vim.keymap.set("n", "<A-q>", "<cmd>bd<cr>", { silent = true })
vim.keymap.set("n", "<S-l>", "<cmd>bn<cr>", { silent = true })
vim.keymap.set("n", "<S-h>", "<cmd>bp<cr>", { silent = true })
